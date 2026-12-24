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


def calibrate(days, rated_trim, unload_fraction):
    """Require repeated observations of both states and a plausible trim idle load."""
    observed = [p for p in days if p is not None]
    low = [p["trim_low"] for p in observed if p["trim_low"] is not None]
    if len(observed) < 3 or len(low) < 2 or sum(p["alone"] for p in observed) < 60:
        return None
    floor = float(np.median(low))
    if not .15 * rated_trim <= floor <= .50 * rated_trim:
        return None
    quiet = np.array([p["quiet"] for p in observed])
    level = float(np.median(quiet))
    mad = float(np.median(abs(quiet - level)))
    return {"before": level, "days": len(observed), "noise": max(3 * 1.4826 * mad, MIN_CHANGE),
            "trim_kw": min(floor, unload_fraction * rated_trim), "trim_days": len(low),
            "unload": unload_fraction, "recent": []}


def estimate(model, mode, kw, rated, threshold):
    """Add the measured break drop back to each running minute, exactly once.

    Only a previously observed staging transition can earn the trim fixed
    draw. A running trim has already paid that draw. Do not extrapolate above
    combined capacity, into off minutes, or across a missing quiet period.
    """
    p = profile(mode, kw, rated, threshold)
    if p is None:
        return None
    model["recent"] = (model["recent"] + [p["quiet"]])[-7:]
    post = float(np.median(model["recent"]))
    drop = model["before"] - max(post, model["unload"])
    # Apply the floor to existing checkpoints as well as newly calibrated sites.
    noise = max(MIN_CHANGE, model["noise"])
    signal = min(drop, model["before"] - p["quiet"])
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
                              "post_fraction": post, "noise_fraction": noise,
                              "break_drop_kw": delta, "days_before": model["days"],
                              "days_after": len(model["recent"]), "trim_days_before": model["trim_days"],
                              "trim_fixed_kw": model["trim_kw"], "avoided_trim_min": int(crossing.sum()),
                              "trim_fixed_kwh": float(fixed.sum()) / 60,
                              "variable_kwh": float(variable.sum()) / 60,
                              "running_min": int(running.sum())}
