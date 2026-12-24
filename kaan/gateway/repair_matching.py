"""Evidence for alignment repairs on motors that follow line throughput.

Only a complete, single-line day can supply an operating point. A frozen
load fit identifies sensitive loads. Require repeated direct comparisons
at each operating point before any payment, even if unadjusted power fell.
"""
from __future__ import annotations

import math
from statistics import fmean, stdev

from ..site import DAY
from . import measurement, repair_history


def count(day, hour, units, line, sample):
    """Join a counter message to the same production minutes as its meter."""
    if not hasattr(day, "matched_minutes"):  # day opened by an earlier gateway
        return
    if sample is None:
        if units or hour in day.matched_hours:
            day.match_invalid = True
        return
    minutes = sample[2]
    if not minutes:
        if units:
            day.match_invalid = True
        return
    if (hour % 60 or hour in day.matched_hours or not isinstance(line,str)
            or not line.strip() or day.match_line not in (None,line)
            or not math.isfinite(units) or units <= 0):
        day.match_invalid = True
        return
    day.match_line = line
    day.matched_hours.add(hour)
    day.matched_minutes += minutes
    day.matched_units += units


def point(g, a):
    if (getattr(g, "match_invalid", True) or not g.match_line or a in g.incomplete
            or g.matched_minutes < 120 or g.prod_minutes != g.matched_minutes
            or g.prod_min[a] != g.prod_minutes or g.matched_units != g.units):
        return None
    rate = g.matched_units/g.matched_minutes
    kw = float(g.prod_kw[a])/g.prod_minutes
    if not (math.isfinite(rate) and rate > 0 and math.isfinite(kw) and kw > 0):
        return None
    return (rate, kw, g.match_line)


def _fit(points):
    x, y, _ = zip(*points)
    center, mean = fmean(x), fmean(y)
    spread = sum((v-center)**2 for v in x)
    if max(x)-min(x) < .1*center or not spread:
        return None
    slope = sum((v-center)*(p-mean) for v,p in zip(x,y))/spread
    residual = sum((p-mean-slope*(v-center))**2 for v,p in zip(x,y))
    total = sum((p-mean)**2 for p in y)
    if (slope <= 0 or not total or residual > .15*total
            or slope*center > 1.05*mean):
        return None
    sigma = math.sqrt(residual/(len(x)-2))
    return dict(center=center, mean_kw=mean, slope=slope, sigma=sigma, spread=spread,
                lo=min(x), hi=max(x), n=len(x), line=points[0][2])


def calibrate(points):
    """Require a clear positive response reproducible in both baseline halves."""
    if (len(points)<14 or any(p is None for p in points)
            or len({p[2] for p in points}) != 1):
        return None
    mid = len(points)//2
    fit = _fit(points)
    if not fit:
        return None
    for half in (points[:mid], points[mid:]):
        trial = _fit(half)
        if trial is None or abs(trial["slope"]-fit["slope"]) > .25*fit["slope"]:
            return None
    fit["points"] = points
    return fit


def prepare(m, points):
    """Ignore incomplete days when enough complete days remain for a fit.

    If a strong output response is visible but the baseline is inadequate,
    an apparent reduction in raw kW alone is unsafe.
    """
    complete = [p for p in points if p is not None]
    fit = calibrate(complete)
    if fit:
        m.update(load_fit=fit, load_samples=[])
    elif len(complete) >= 7 and _fit(complete):
        m.update(load_baseline_insufficient=True, unverified_alignment=True)


def observe(m, g, day):
    """Save only observed hours. Never predict outside the baseline range."""
    fit = m["load_fit"]
    a = m["asset"]
    p = point(g,a)
    if not p or p[2]!=fit["line"] or not fit["lo"] <= p[0] <= fit["hi"]:
        m["unmatched_days"] = m.get("unmatched_days",0)+1
        return None
    rate, kw, line = p
    dx = rate-fit["center"]
    expected = fit["mean_kw"] + fit["slope"]*dx
    margin = 2*fit["sigma"]*math.sqrt(1/fit["n"] + dx*dx/fit["spread"])
    minutes = float(g.prod_min[a])
    # Keep negative residuals. A single good day cannot erase high usage.
    hours = minutes/60
    balance = (expected-margin-kw-m.get("drift_kw",0.))*hours - m.get("matched_debit_kwh",0.)
    m["matched_debit_kwh"] = max(0.,-balance)
    bound = max(0.,balance/hours)
    return dict(day=day, line=line, rate=rate, baseline_rate=fit["center"],
                baseline_days=fit["n"], slope=fit["slope"], expected_kw=expected,
                margin_kw=margin, loaded_kw=kw, minutes=minutes,
                remaining_debit_kwh=m["matched_debit_kwh"], max_kw=bound)


def _eligible_for_history(m):
    """A higher configured drift must not open a more generous route."""
    if not m.get("drift_kw"):
        return True
    # An order that would have qualified for the original short comparison
    # absent a bias allowance cannot switch to a long comparison because
    # the allowance made its calculated credit nonpositive.
    shadow = dict(m, drift_kw=0.)
    balance = 0.
    shadow["load_samples"] = []
    for x in m["load_samples"]:
        hours = x["minutes"]/60
        balance = min(0.,balance)+(x["expected_kw"]-x["margin_kw"]-x["loaded_kw"])*hours
        shadow["load_samples"].append(dict(x,max_kw=max(0.,balance/hours)))
    return controlled(shadow) is None


def settle(m, g, day, asset_id, tariff):
    """Keep a single payment path for output-sensitive motors."""
    if m.get("history_closed") or day <= m.get("last_load_day", m["day0"]):
        return []
    m["last_load_day"] = day
    m["delta"] = 0.
    x = observe(m, g, day)
    if x:
        x["tariff"] = float(tariff)
    if "controlled_day" in m:
        if not x or m.get("load_overlap") or x["rate"] not in m["controlled_levels"]:
            return []
        samples = [x]
    else:
        if x:
            m["load_samples"].append(x)
        if len(m["post"]) < 20:
            return []
        levels = controlled(m) if not m.get("history_pending") else None
        if not levels:
            if ("history_before" in m and not m["kwh"] and not m.get("load_overlap")
                    and not m.get("unmatched_days") and len(m["load_samples"])==len(m["post"])
                    and (m.get("history_pending") or _eligible_for_history(m))
                    and m.get("noise_review",{}).get("reason") in
                    ("timing","daily_budget","overlap","uncertainty","persistent","gradual")):
                m["history_pending"] = True
                if len(m["post"]) == repair_history.WINDOW:
                    return repair_history.finish(m,day,asset_id)
                return []
            m.pop("history_pending",None)
            m["unverified_alignment"] = True
            return []
        m.pop("history_before",None)
        del m["pending_alignment"]
        m["controlled_day"] = day
        m["controlled_levels"] = levels
        samples = m["load_samples"]

    entries = []
    for x in samples:
        level = m["controlled_levels"][x["rate"]]
        # Do not keep paying the initial allowance after the drop disappears.
        current = level["min_before_kw"] - x["loaded_kw"] - level["dispersion_kw"]
        kw = min(x["max_kw"], level["floor_kw"], current)
        if kw <= 1e-8:
            continue
        kwh = kw*x["minutes"]/60
        entries.append(dict(asset_id=asset_id, cause=m["cause"], alert_id=m["alert_id"],
                            t_start=x["day"]*DAY, t_end=(x["day"]+1)*DAY,
                            kw_metered=kw, minutes=x["minutes"], kwh_saved=kwh,
                            rupees_saved=kwh*x["tariff"],
                            method=("replicated production levels, work-date step with serial uncertainty"
                                    if "work_date_test" in level else
                                    "replicated production levels, conservative metered separation"),
                            evidence=dict(matched_trial=dict(x, **level), confirmed_day=m["controlled_day"],
                                          confirmation_days=20, ack_by=m["by"], ack_t=m["t"])))
        m["delta"] = kw
    return entries


def controlled(m):
    """Verify previously uncredited work only under repeatable operating points.

    Require complete overlap at every follow-up rate and replicated runs
    in both halves. Use the smallest separation at each rate after a
    dispersion allowance. Never backfill unmatched hours or prior payments.
    """
    samples = m.get("load_samples",[])
    if (len(samples)!=20 or m["kwh"] or m.get("unmatched_days")
            or m.get("load_overlap") or len(m["post"])!=20):
        return None
    rates = {x["rate"] for x in samples}
    if len(rates)<2 or max(rates)-min(rates)<.1*m["load_fit"]["center"]:
        return None
    certified = {}
    points = m["load_fit"]["points"]
    for rate in rates:
        before = [p[1] for p in points if p[0]==rate]
        after = [x["loaded_kw"] for x in samples if x["rate"]==rate]
        if (min(len(before),len(after)) < 4
                or any(not any(p[0]==rate for p in half)
                       for half in (points[:len(points)//2],points[len(points)//2:]))
                or any(not any(x["rate"]==rate for x in half)
                       for half in (samples[:10],samples[10:]))):
            return None
        gap = min(before)-max(after)
        drift = m.get("drift_kw",0.)
        guard = 2*max(stdev(before),stdev(after))+drift
        certified[rate] = dict(min_before_kw=min(before),max_after_kw=max(after),
                               pre_count=len(before),post_count=len(after),
                               dispersion_kw=guard, drift_kw=drift, gap_kw=gap, floor_kw=gap-guard)
    if any(x["max_kw"] <= 1e-8 for x in samples):
        m["noise_review"] = {"reason": "daily_budget"}
        return None
    # Choose the test before applying the drift allowance. Otherwise adding
    # uncertainty could switch an order to a more generous estimator.
    strict = all(level["floor_kw"] + level["drift_kw"] > 1e-8
                 for level in certified.values())
    if strict and any(level["floor_kw"] <= 1e-8 for level in certified.values()):
        m["noise_review"] = {"reason": "uncertainty"}
        return None
    return measurement.review(m, certified, strict)
