"""Conservative checks for a step at a known maintenance date.

Only daily observations enter the test. Hourly samples from one operating
day do not multiply the number of independent observations.
"""
from __future__ import annotations

import math
from statistics import fmean, stdev

from .uncertainty import lag_one


def mean_variance(positions, rho):
    """Variance of an equally weighted mean for unit AR(1) variance.

    Preserve actual day spacing between repeated levels. Two visits on
    adjacent days carry more covariance than two a week apart.
    """
    n = len(positions)
    return (n + 2*sum(rho**(x-y) for i,x in enumerate(positions)
                      for y in positions[:i])) / (n*n)


def contrast(before, after):
    """Return the observed step and the size of natural within-run steps."""
    # The pre-work series here is chronological. The repair day itself
    # is excluded, hence compare with two-day movements as well as daily ones.
    def rms(k):
        changes = [(x-y)**2 for part in (before,after)
                   for x,y in zip(part[k:],part[:-k])]
        return math.sqrt(fmean(changes))

    lag = lag_one(before,after)
    return dict(lag_one=lag, step_kw=before[-1]-after[0],
                change_rms_kw=max(rms(1),rms(2)))


def diagnose(pre, post):
    """Power-only review for the operator. Does not authorize any credit."""
    if len(pre)<5 or len(post)<5:
        return None
    before = pre[::-1]
    evidence = contrast(before,post)
    rho = max(0.,evidence["lag_one"])
    sd_pre, sd_post = stdev(pre), stdev(post)
    n_pre, n_post = len(pre), len(post)
    def effective(n):
        # Equivalent O(n) expression for consecutive eligible observations.
        return n*n/(n+2*sum((n-k)*rho**k for k in range(1,n)))
    a,b = effective(n_pre),effective(n_post)
    se = math.hypot(sd_pre/math.sqrt(a),sd_post/math.sqrt(b))
    return dict(**evidence, pre_effective=a, post_effective=b,
                mean_drop_kw=fmean(pre)-fmean(post), adjusted_se_kw=se)


def review(m, groups, strict):
    """One review at expiry. Only positive, replicated meter gaps qualify.

    Retain the earlier daily budgets, matched levels, and no-overlap checks.
    A persistent offset alone cannot satisfy the work-date change test.
    """
    fit = m["load_fit"]
    samples = m["load_samples"]
    points = fit["points"][::-1]
    before = [(r,kw) for r,kw,_ in points]
    after = [(x["rate"],x["loaded_kw"]) for x in samples]
    def residuals(series):
        return [kw-fit["mean_kw"]-fit["slope"]*(r-fit["center"]) for r,kw in series]

    pre,post = residuals(before),residuals(after)
    # No secondary release across a gap. Still apply the timing veto to
    # previously eligible strict orders, so gaps cannot bypass it.
    uninterrupted = m.get("continuous_pre") and all(
        x["day"]==m["day0"]+j for j,x in enumerate(samples,1))
    if not strict and not uninterrupted:
        m["noise_review"] = {"reason": "gap"}
        return None
    drift = m.get("drift_kw",0.)
    evidence = contrast(pre,post)
    m["noise_review"] = evidence
    # A smooth trend can have entirely disjoint levels on the two sides.
    # Require at least half the typical matched drop at the work boundary,
    # above the scale of ordinary changes, even for the old strict test.
    matched = fmean(fmean(kw for r,kw in before if r==rate) -
                    fmean(kw for r,kw in after if r==rate) for rate in groups)
    evidence["matched_drop_kw"] = matched
    if strict:
        if evidence["step_kw"]-drift <= max(evidence["change_rms_kw"],.5*(matched-drift)):
            evidence["reason"] = "gradual"
            return None
        # A smooth excursion can look large in kW when the rate changes.
        # Compare proportional fluctuations on the same fitted load curve.
        # This stronger check only vetoes credit. It never sets the amount.
        if fit["mean_kw"] + fit["slope"]*(fit["lo"]-fit["center"]) <= 0:
            evidence["reason"] = "invalid_prediction"
            return None
        def relative(series):
            return [kw / (fit["mean_kw"] + fit["slope"]*(r-fit["center"])) - 1
                    for r,kw in series]
        change = contrast(relative(before),relative(after))
        level = fit["mean_kw"] + fit["slope"]*(after[0][0]-fit["center"])
        evidence.update(relative_step=change["step_kw"],
                        relative_rms=change["change_rms_kw"])
        if change["step_kw"] - drift/level <= 4*change["change_rms_kw"]:
            evidence["reason"] = "persistent"
            return None
        evidence["reason"] = "original"
        for level in groups.values():
            level["boundary_check"] = dict(evidence)
        return groups
    if any(level["gap_kw"]<=drift+1e-8 for level in groups.values()):
        evidence["reason"] = "overlap"
        return None
    # Use the larger of the two within-period lag estimates and a positive
    # stress assumption. A short quiet window cannot claim iid precision.
    rho = max(.5, lag_one(pre), lag_one(post))
    evidence["stress_rho"] = rho
    jump_budget = evidence["step_kw"] - 5*evidence["change_rms_kw"] - drift
    evidence["step_margin_kw"] = jump_budget
    if jump_budget <= 1e-8:
        evidence["reason"] = "timing"
        return None

    certified = {}
    for rate,level in groups.items():
        ia = [i for i,(r,_) in enumerate(before) if r==rate]
        ib = [i for i,(r,_) in enumerate(after) if r==rate]
        a = [before[i][1] for i in ia]
        b = [after[i][1] for i in ib]
        halves = []
        for first in (True,False):
            left = [before[i][1] for i in ia if (i<len(before)//2)==first]
            right = [after[i][1] for i in ib if (i<len(after)//2)==first]
            if min(len(left),len(right))<2:
                evidence["reason"] = "replication"
                return None
            halves.append(fmean(left)-fmean(right))
        va,vb = mean_variance(ia,rho), mean_variance(ib,rho)
        se = math.hypot(max(stdev(a),fit["sigma"])*math.sqrt(va),
                        max(stdev(b),fit["sigma"])*math.sqrt(vb))
        margin = fmean(a)-fmean(b)-3*se-drift
        # The worst observed pair already bounds every repeat. Do not
        # discount it again after the mean and timing allowances.
        floor = min(level["gap_kw"]-drift, margin, jump_budget, min(halves)-drift)
        if floor<=1e-8:
            evidence["reason"] = "uncertainty"
            return None
        certified[rate] = dict(level, floor_kw=floor, dispersion_kw=drift,
                               adjusted_se_kw=se, pre_effective=1/va, post_effective=1/vb,
                               half_drops_kw=halves, lower_drop_kw=margin,
                               work_date_test=dict(evidence))
    evidence["reason"] = "supported"
    return certified
