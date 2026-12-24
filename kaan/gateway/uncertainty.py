"""Separate point estimates from the amount supportable by noisy samples.

One estimated standard error is a reporting allowance, not a confidence
guarantee. Repeated daily observations may be correlated. Never fit this
allowance to simulated outcomes.
"""
from __future__ import annotations

import math
import statistics


def overrun(completed, elapsed, fallback):
    """Expected remaining minutes, conditional on having lasted this long."""
    sample = [d - elapsed for d in completed if d > elapsed]
    if len(completed) < 3:
        # With no usable history the existing commissioning default is a cap.
        return max(0., fallback - elapsed), 0., 0
    if len(sample) < 3:
        return 0., 0., len(sample)
    return statistics.fmean(sample), statistics.stdev(sample) / math.sqrt(len(sample)), len(sample)


def repair(pre, post):
    """Guard the estimated baseline. Post-fix hours use metered consumption."""
    before = statistics.fmean(pre)
    after = statistics.fmean(post)
    v0 = statistics.variance(pre) if len(pre) > 1 else 0.
    return before - after, math.sqrt(v0 / len(pre))
