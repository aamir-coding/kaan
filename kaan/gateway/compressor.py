"""Leak repair estimates for a metered lead / trim compressor pair.

Use only motor readings and the shift calendar. The trim machine must be seen
starting near lead saturation before the repair. The model assumes comparable
incremental kW per unit of air and stable pressure and break demand.
"""
from __future__ import annotations

import numpy as np

from ..site import BREAK, DAY, PROD, WEEK

MIN_BREAK = 20
MIN_TRIM = 10
# Design guard for unresolved variation in break demand. This is a minimum
# reportable change in lead input power, not a meter accuracy specification.
MIN_CHANGE = .01


def readings(eng, day, start=0):
    t = np.arange(max(day * DAY, start), (day + 1) * DAY)
    return t, eng.site.week_mode[t % WEEK], eng.ring[np.ix_(t % len(eng.ring), eng.comp)].astype(float)


def profile(mode, kw, rated, threshold):
    """Summarise a complete day. Only learn from simultaneous valid meters."""
    lead, trim = kw.T
    running = lead > threshold[0]
    trim_on = trim > threshold[1]
    quiet = (mode == BREAK) & running & ~trim_on
    if quiet.sum() < MIN_BREAK:
        return None
    prod = mode == PROD
    both = prod & trim_on
    alone = prod & running & ~trim_on
    full = float(rated[0])
    samples = int(both.sum())
    # Reject rotation or load sharing instead of treating it as staging.
    if samples and np.mean(lead[both] >= 0.9 * rated[0]) < 0.95:
        return None
    if samples >= MIN_TRIM:
        full = float(np.median(lead[both]))
    if not 0.9 * rated[0] <= full <= 1.1 * rated[0]:
        return None
    return {"full": full, "quiet": float(np.median(lead[quiet])) / full,
            "alone": int(alone.sum()), "samples": samples,
            "trim_low": float(np.quantile(trim[both], .05)) if samples >= MIN_TRIM else None}


def output_adjustment(observed):
    """Model residual break demand only with repeatable metered evidence.

    A site with no production counter, insufficient range, missing data or
    weak association keeps the unadjusted break comparison.
    """
    if len(observed) < 7 or any(not p.get("rate") for p in observed):
        return None
    x = np.array([p["rate"] for p in observed])
    y = np.array([p["quiet"] for p in observed])
    center = float(np.median(x))
    if np.ptp(x) < .05 * center or np.ptp(y) < 1e-6:
        return None
    slope, _ = np.polyfit(x, y, 1)
    # Guard against a single influential production day, or an implausibly
    # large effect of output on demand during breaks.
    if not 0 < slope * center < float(np.median(y)) or np.corrcoef(x, y)[0, 1] < .8:
        return None
    for i in range(len(x)):
        u, v = np.delete(x, i), np.delete(y, i)
        if np.ptp(u) < 1e-9 or np.ptp(v) < 1e-9 or np.corrcoef(u, v)[0, 1] < .7:
            return None
    return {"center": center, "slope": float(slope), "lo": float(x.min()), "hi": float(x.max())}


def correction(fit, rate):
    if not fit or not rate or not np.isfinite(rate) or rate <= 0:
        return 0.
    # Never extrapolate beyond pre-maintenance output.
    return float(fit["slope"] * (np.clip(rate, fit["lo"], fit["hi"]) - fit["center"]))


def calibrate(days, rated_trim, unload_fraction):
    """Require repeated observations of both states and a plausible trim idle load."""
    observed = [p for p in days if p is not None]
    low = [p["trim_low"] for p in observed if p["trim_low"] is not None]
    if len(observed) < 3 or len(low) < 2 or sum(p["alone"] for p in observed) < 60:
        return None
    floor = float(np.median(low))
    if not .15 * rated_trim <= floor <= .50 * rated_trim:
        return None
    # Only the minutes with established staging give us a measured
    # full-load denominator. Nameplate days can distort the output slope.
    measured = [p for p in observed if p["trim_low"] is not None]
    reference = measured if len(measured) >= 7 else observed
    fit = output_adjustment(reference) if len(measured) >= 7 else None
    quiet = np.array([p["quiet"] - correction(fit, p.get("rate")) for p in reference])
    level = float(np.median(quiet))
    mad = float(np.median(abs(quiet - level)))
    return {"output_fit": fit, "before": level, "days": len(reference), "noise": max(3 * 1.4826 * mad, MIN_CHANGE),
            "trim_kw": min(floor, unload_fraction * rated_trim), "trim_days": len(low),
            "unload": unload_fraction, "recent": []}


def continuation(mode, kw, threshold, delta, max_minutes, before_kw):
    """A continuous lead-only run spanning midnight into a scheduled rest day.

    Use yesterday's supported reduction only until the first stop, trim
    start, load change or morning boundary. Never fill an off interval.
    """
    lead, trim = kw.T
    n = min(len(lead), max_minutes)
    if not n or delta <= 0 or np.any((mode == BREAK) | (mode == PROD)):
        return None
    valid = ((lead[:n] > threshold[0]) & (trim[:n] <= threshold[1]) &
             (lead[:n] < before_kw) & np.isfinite(trim[:n]))
    prefix = int(np.logical_and.accumulate(valid).sum())
    if not prefix:
        return None
    return np.minimum(delta, before_kw - lead[:prefix])


def normalized_break(model, p, rate):
    """Match pre/post observations at an output supported by both periods.

    The pre-repair fit is frozen. Once seven measured post days support
    their own stable relationship, compare the two fitted lines inside
    their common output range. No prediction outside either range.
    """
    fit = model.get("output_fit")
    adjustment = correction(fit, rate)
    measured = p["trim_low"] is not None
    recent = model.setdefault("break_history", [])
    recent.append({"quiet": p["quiet"], "rate": rate, "measured": measured})
    del recent[:-14]
    # Keep old checkpoints usable. Only new eligible observations may
    # extend the output comparison.
    history = (model["recent"] + [p["quiet"] - adjustment])[-7:]
    model["recent"] = history
    matched = None
    quiet = p["quiet"] - adjustment
    reliable = [r for r in recent if r["measured"]]
    if fit and measured and rate and len(reliable) >= 7:
        post_fit = output_adjustment(reliable)
        if post_fit:
            lo = max(fit["lo"], post_fit["lo"])
            hi = min(fit["hi"], post_fit["hi"])
            if hi > lo:
                matched = float(np.clip(fit["center"], lo, hi))
                shift = correction(fit, matched) - correction(post_fit, matched)
                # Express the post-repair measurement on the original
                # scale, with the pre-repair level fixed at fit.center.
                def normalize(r):
                    return r["quiet"] - correction(post_fit, r["rate"]) - shift
                quiet = normalize(reliable[-1])
                history = [normalize(r) for r in reliable[-7:]]
    return quiet, float(np.median(history)), matched


def estimate(model, mode, kw, rated, threshold, rate=None):
    """Add the measured break drop back to each running minute, exactly once.

    Only a previously observed staging transition can earn the trim fixed
    draw. A running trim has already paid that draw. Do not extrapolate above
    combined capacity, into off minutes, or across a missing quiet period.
    """
    p = profile(mode, kw, rated, threshold)
    if p is None:
        return None
    quiet, post, matched = normalized_break(model, p, rate)
    adjustment = p["quiet"] - quiet
    drop = model["before"] - max(post, model["unload"])
    # Apply the floor to existing checkpoints as well as newly calibrated sites.
    noise = max(MIN_CHANGE, model["noise"])
    signal = min(drop, model["before"] - quiet)
    if signal <= noise:
        return None
    # A marginal change needs corroboration from the preceding eligible day.
    # Never backfill the first day or multiply a lone outlier by a full shift.
    if signal < 2 * noise and (len(model["recent"]) < 2 or
                               model["before"] - model["recent"][-2] <= noise):
        return None
    delta = drop * p["full"]
    lead, trim = kw.T
    running = lead > threshold[0]
    trim_on = trim > threshold[1]
    crossing = running & ~trim_on & (mode == PROD) & (lead + delta > p["full"])
    # Equivalent variable load, excluding the trim's fixed overhead.
    spare = np.maximum(0., p["full"] - lead)
    trim_spare = np.where(trim_on, np.maximum(0., rated[1] - trim), rated[1] - model["trim_kw"])
    available = spare + np.where((mode == PROD) | trim_on, trim_spare, 0.)
    variable = np.where(running, np.minimum(delta, available), 0.)
    fixed = crossing * model["trim_kw"]
    return variable + fixed, {"lead_full_kw": p["full"], "before_fraction": model["before"],
                              "output_adjustment": adjustment, "matched_output_rate": matched, "post_fraction": post, "noise_fraction": noise,
                              "break_drop_kw": delta, "days_before": model["days"],
                              "days_after": len(model["recent"]), "trim_days_before": model["trim_days"],
                              "trim_fixed_kw": model["trim_kw"], "avoided_trim_min": int(crossing.sum()),
                              "trim_fixed_kwh": float(fixed.sum()) / 60,
                              "variable_kwh": float(variable.sum()) / 60,
                              "running_min": int(running.sum())}
