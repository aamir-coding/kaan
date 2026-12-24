"""Separate point estimates from the amount supportable by noisy samples.

One estimated standard error is a reporting allowance, not a confidence
guarantee. Repeated daily observations may be correlated. Never fit this
allowance to simulated outcomes.
"""
from __future__ import annotations

import math
import statistics


def overrun(completed, elapsed, fallback, *, typical=None, evidence=None):
    """Conditional remaining-run estimate and the allowance used for credit.

    The optional commissioning median describes the total unassisted run,
    not the time left at the instant of a stop. Retain the history-only
    estimate for sites without a supported reference or for late stops.
    """
    sample = [d - elapsed for d in completed if d > elapsed]
    if len(completed) < 3:
        return max(0., fallback - elapsed), 0., 0
    n = len(sample)
    if n < 3:
        return 0., 0., n
    point = statistics.fmean(sample)
    se = statistics.stdev(sample) / math.sqrt(n)
    if n < 8 or not se:
        return point, se, n
    low, _, high = statistics.quantiles(sample, n=4, method="inclusive")
    limit = high + 1.5 * (high - low)
    excess = statistics.fmean(max(0., v - limit) for v in sample)
    reserve = max(se, excess)
    if typical is None or elapsed >= typical:
        return point, reserve, n
    # The surviving sample no longer represents the bulk of natural
    # durations when an intervention happens late.
    if (len(completed) - n) * 4 >= len(completed):
        return point, reserve, n
    deciles = statistics.quantiles(sample, n=10, method="inclusive")
    if not deciles[0] <= typical - elapsed <= deciles[-1]:
        return point, reserve, n

    # Scale the observed full-duration distribution to the commissioned
    # median. Its mean/median ratio preserves the site's observed skew.
    median = statistics.median(sample) + elapsed
    reference = typical * (point + elapsed) / median - elapsed
    base = max(0., point - reserve)
    # Do nothing inside a one-SE tolerance. Outside it, move to the near
    # edge by at most one SE, symmetrically. The original outlier guard
    # is in base. A supported adjustment may restore some of the allowance
    # but cannot credit more than the unadjusted observed mean.
    gap = reference - base
    step = min(se, max(0., abs(gap) - se))
    # Gradually admit marginal departures. A weak discrepancy shared
    # by many motors can otherwise move a whole shift in one direction.
    step *= step / se
    credit = max(0., min(point, base + math.copysign(step, gap)))
    if evidence is not None:
        evidence.update(typical_total_min=typical, median_total_min=median,
                        sample_se_min=se, unadjusted_min=base,
                        reference_remaining_min=reference, adjusted_min=credit)
    return point, point - credit, n


def repair(pre, post):
    """Guard the estimated baseline. Post-fix hours use metered consumption."""
    before = statistics.fmean(pre)
    after = statistics.fmean(post)
    v0 = statistics.variance(pre) if len(pre) > 1 else 0.
    return before - after, math.sqrt(v0 / len(pre))


def alignment_confirmed(pre, post):
    """Require multiple eligible days and a sustained local change before posting."""
    if min(len(pre), len(post)) < 5:
        return False
    drop, baseline_se = repair(pre, post)
    se = math.sqrt(baseline_se**2 + statistics.variance(post)/len(post))
    # Rechecking after each new day creates multiple chances to accept
    # a noise excursion. Use a four-SE screen, not a claimed confidence level.
    return drop > 4*se and statistics.median(pre) > statistics.median(post)


def alignment_offset(pre, post, reference, evidence):
    """Bound the correction to the average observed load drop, in kW.

    A reference describes *variation between repairs*, not the standard
    error of their mean. Never substitute reference savings for a meter.
    """
    if len(pre) < 5 or len(post) < 5:
        return 0.
    before = statistics.fmean(pre)
    observed, allowance = repair(pre, post)
    variance = allowance**2 + statistics.variance(post)/len(post)
    expected = reference["fraction"] * before
    spread = reference["sd"] * before
    evidence.update(reference=reference, observed_drop_kw=observed,
                    local_se_kw=math.sqrt(variance), valid_post_days=len(post))
    # A reference can support restoring the allowance only when the
    # measured change is within the typical range of comparable repairs.
    if (not allowance or observed <= allowance or expected-observed > 2*spread
            or observed-expected > 3*math.sqrt(variance + spread**2)):
        evidence["reference_supported"] = False
        return 0.
    weight = variance / (variance + spread**2)
    evidence.update(reference_supported=True, reference_weight=weight)
    # Retain the baseline allowance. An upward correction can at most
    # restore it. A downward correction is limited by local uncertainty.
    return max(-math.sqrt(variance), min(allowance, weight*(expected-observed)))


def alignment_balance(measure, hours, evidence):
    """Difference cumulative corrections so earlier days are counted once."""
    offset = alignment_offset(measure["before_days"], measure["post"],
                              measure["alignment_reference"], evidence)
    total = measure.get("alignment_hours", 0.) + hours
    previous = measure.get("offset_kwh", 0.)
    # Do not post a catch-up on an adverse day or exceed today's raw
    # metered drop. Unused positive corrections can wait for another day.
    _, allowance = repair(measure["before_days"], measure["post"])
    target = min(offset * total, previous + allowance * hours)
    measure.update(alignment_hours=total, offset_kwh=target)
    evidence.update(eligible_hours=total, offset_kw=offset,
                    previous_offset_kwh=previous, offset_change_kwh=target-previous)
    return target - previous

