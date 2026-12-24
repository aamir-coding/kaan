"""Separate point estimates from the amount supportable by noisy samples.

One estimated standard error is a reporting allowance, not a confidence
guarantee. Repeated daily observations may be correlated. Never fit this
allowance to simulated outcomes.
"""
from __future__ import annotations

import math
import statistics


def overrun(completed, elapsed, fallback, *, typical=None, profile=None, evidence=None):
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
    # Compare like-for-like residual lives. A large observed tail still
    # gets the existing upper bound. For unusually short histories the
    # subtraction of an uncertainty allowance can compound sampling error.
    if profile:
        survivors = [(int(d)-elapsed, count) for d, count in profile["minutes"].items()
                     if int(d) > elapsed]
        count = sum(c for _, c in survivors)
        if count >= 30:
            independent = sum(d*c for d, c in survivors) / count
            if deciles[-1] + elapsed > 2 * median:
                if evidence is not None:
                    evidence.update(duration_ceiling_min=independent, local_p90_min=deciles[-1]+elapsed,
                                    profile_source=profile["source"], profile_survivors=count,
                                    before_ceiling_min=credit)
                credit = min(credit, independent)
            elif (profile.get("allow_restoration") is True and median >= typical
                  and point < independent <= deciles[-1]):
                # A shorter local median is evidence that this site clears
                # sooner. Do not override that with the external mean.
                # Use only the discrepancy beyond a conservative tolerance.
                # Both samples have uncertainty. Restore at most one SE of
                # the local allowance, never extrapolate beyond its mean.
                variance = sum(c*(d-independent)**2 for d,c in survivors)/(count-1)
                combined = math.hypot(se, math.sqrt(variance/count))
                restore = min(se, point-credit, max(0., independent-point-2.5*combined))
                if restore > 0:
                    if evidence is not None:
                        evidence.update(profile_mean_min=independent, combined_se_min=combined,
                                        profile_source=profile["source"], profile_survivors=count,
                                        local_p90_min=deciles[-1]+elapsed,
                                        before_restore_min=credit, restored_min=restore)
                    credit += restore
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


def lag_one(pre, post=None):
    """Pooled adjacent-day dependence, without crossing the work order.

    Center each eligible series separately. A genuine step between two
    constant levels must not itself look like correlated noise.
    """
    cross = total = 0.
    for data in ((pre,) if post is None else (pre, post)):
        avg = statistics.fmean(data)
        residual = [v - avg for v in data]
        cross += sum(x*y for x,y in zip(residual,residual[1:]))
        total += sum(x*x for x in residual)
    return cross/total if total > 1e-20 else 0.


def _supported(a, b, multiple):
    drop, baseline_se = repair(a, b)
    se = math.hypot(baseline_se, statistics.stdev(b) / math.sqrt(len(b)))
    return drop > multiple*se and statistics.median(a) > statistics.median(b)


def _persistent(pre, post, evidence):
    """Require replication across two disjoint periods when daily lows cluster."""
    lag = lag_one(pre, post)
    # A screening heuristic, not a significance test. Each series loses
    # one adjacent pair at its boundary. Never lower the original hurdle.
    flag = lag > 1/math.sqrt(len(pre)+len(post)-2)
    if evidence is not None:
        evidence.update(lag_one=lag, split_required=flag)
    if not flag:
        return True
    if min(len(pre),len(post)) < 10:
        return False
    # Baseline newest first, follow-up oldest first.
    i,j = len(pre)//2, len(post)//2
    return (_supported(pre[i:],post[:j],1.5) and _supported(pre[:i],post[j:],1.5)
            and _supported(pre,post,3.5))


def _strong_drop(pre, post):
    """Require multiple eligible days and a sustained local change before posting."""
    if min(len(pre), len(post)) < 5:
        return False
    drop, baseline_se = repair(pre, post)
    # Before two five-day blocks are available, a quiet first week can
    # make a transient dip look unusually precise. Do not assume the
    # historical day-to-day variation disappeared at the work order.
    variance = statistics.variance(post)
    if len(post) < 10:
        variance = max(variance, statistics.variance(pre))
    se = math.sqrt(baseline_se**2 + variance/len(post))
    # Rechecking after each new day creates multiple chances to accept
    # a noise excursion. Use a four-SE screen, not a claimed confidence level.
    return drop > 4*se and statistics.median(pre) > statistics.median(post)


def alignment_confirmed(pre, post, evidence=None):
    """Require replication for persistent readings, with one final review."""
    if _strong_drop(pre, post) and _persistent(pre,post,evidence):
        return True
    # A serially correlated, genuine step can miss the initial split if
    # one short baseline block was atypical. At expiry compare both halves
    # to the entire locked baseline. This can only confirm work that met
    # the original four-SE test during the same 20 eligible days.
    if len(post) != 20 or len(pre) < 5:
        return False
    if not (_supported(pre,post,2.5) and _supported(pre,post[:10],0)
            and _supported(pre,post[10:],0)):
        return False
    for end in range(5,21):
        if _strong_drop(pre,post[:end]):
            if evidence is not None:
                evidence.update(final_review=True, original_hit_day=end,
                                lag_one=lag_one(pre,post), split_required=True)
            return True
    return False


def sustained_small_drop(pre, post):
    """One planned look after two blocks of seven eligible days.

    The most recent pre days are stored first. Use disjoint baseline and
    follow-up weeks so a single lucky week cannot confirm a weak signal.
    """
    if len(pre) < 14 or len(post) != 14:
        return None
    # This route already requires two disjoint baseline and follow-up
    # weeks. Applying another split to the same readings suppresses
    # genuine small repairs without adding new meter evidence.
    if not (_supported(pre, post, 3)
            and _supported(pre[7:14], post[:7], 1.5)
            and _supported(pre[:7], post[7:], 1.5)):
        return None
    proof = {"lag_one": lag_one(pre,post), "split_required": True}
    drop, baseline_se = repair(pre, post)
    se = math.hypot(baseline_se, statistics.stdev(post)/math.sqrt(len(post)))
    return {**proof, "review_days": len(post), "mean_drop_kw": drop, "combined_se_kw": se,
            "limit_kw": drop - 2*se}


def reconcile_limited(measure, day, pending_kwh):
    """One reconciliation on the 18th eligible day, only for limited work.

    Use fresh days to test whether the original cap is sustained. Allocate
    unused capacity only to previously withheld metered intervals. Neither
    an unconfirmed repair nor a missing day can earn credit here.
    """
    pre, post = measure["before_days"], measure["post"]
    limited = measure["limited_alignment"]
    held = measure.get("alignment_holdback")
    if len(post) != 18 or not held or limited.get("reconciled_day") is not None:
        return []
    if "limited_hours" not in measure or measure.get("shortfall_kwh", 0.) > 0:
        return []
    lag = lag_one(pre, post)
    if lag > 0 or limited.get("lag_one", 1.) > 0:
        return []
    # The weekly contrasts used 14 baseline readings. Require a third
    # contrast with four other baseline days and four fresh follow-up days.
    # Also check the new week against the complete baseline so a single
    # unusually high baseline block cannot authorize a release.
    if (len(pre) < 18 or not _supported(pre[14:18], post[14:], 2)
            or not _supported(pre,post[14:],1.5) or not _supported(pre,post,3)):
        return []
    drop, baseline_se = repair(pre,post)
    se = math.hypot(baseline_se, statistics.stdev(post)/math.sqrt(len(post)))
    cap = min(limited["limit_kw"], drop-2*se)
    capacity = cap*measure["limited_hours"]-measure["kwh"]-pending_kwh
    withheld = sum(r["kwh_saved"] for r in held)
    if capacity <= 1e-8 or withheld <= 1e-8:
        return []
    fraction = min(1., capacity/withheld)
    limited["reconciled_day"] = day
    rows = []
    for item in held:
        proof = dict(item["evidence"], reconciliation_day=day, reconciliation_lag=lag,
                     reconciliation_limit_kw=cap, reconciliation_hours=measure["limited_hours"],
                     third_block_drop_kw=repair(pre[14:18],post[14:])[0],
                     release_fraction=fraction)
        extra = dict(item, evidence=proof, method=item["method"]+" after follow-up review")
        for unit in ("kw_metered","kwh_saved","rupees_saved"):
            extra[unit] = item[unit]*fraction
            item[unit] -= extra[unit]
        item["evidence"]["partial_kw"] += extra["kw_metered"]
        rows.append(extra)
    if fraction == 1.:
        measure.pop("alignment_holdback")
    return rows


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

