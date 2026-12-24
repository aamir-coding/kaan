"""One deferred comparison on long, repeated production histories."""
from __future__ import annotations

import math
from statistics import fmean, stdev

from .uncertainty import lag_one
from ..site import DAY

WINDOW = 120
BLOCK = 20


def freeze(m, days, day, asset, point):
    """Retain metered days available when work was recorded, never future data."""
    if day < WINDOW:
        return
    points = []
    for d in range(day-1, max(-1,day-181), -1):
        g = days.get(d)
        if g is None or asset in g.incomplete:
            return
        if not g.prod_minutes:
            if g.units:
                return
            continue
        p = point(g,asset)
        if p is None or p[2]!=m["load_fit"]["line"]:
            return
        points.append((p[0],p[1]))
        if len(points)==WINDOW:
            m["history_before"] = points[::-1]
            return


def weighted_variance(weights, rho):
    """Variance multiplier of a weighted mean under geometric correlation."""
    tail = total = 0.
    for w in weights:
        total += w*w + 2*w*tail
        tail = rho*(tail+w)
    return total


def evaluate(before, samples, drift):
    """Compare the two periods at the post-work mix in each disjoint block."""
    after = [(s["rate"],s["loaded_kw"]) for s in samples]
    levels = {r for r,_ in after}
    if len(before)!=WINDOW or len(after)!=WINDOW or len(levels)<2:
        return None
    # A single day must not dominate an interval. Require equal exposure
    # so that a day-level test supports the hours used in the settlement.
    if len({s["minutes"] for s in samples})!=1:
        return None
    means = {}
    weights = []
    changes = []
    for j in range(0,WINDOW,BLOCK):
        a,b = before[j:j+BLOCK],after[j:j+BLOCK]
        counts = {r:sum(v==r for v,_ in b) for r in levels}
        shares = {}
        change = 0.
        for rate in sorted(levels):
            left = [p for r,p in a if r==rate]
            right = [p for r,p in b if r==rate]
            if min(len(left),len(right))<2:
                return None
            shares[rate] = counts[rate]/(WINDOW*len(left))
            change += (fmean(left)-fmean(right))*counts[rate]/BLOCK
            means[j,rate] = fmean(left)
        weights.extend(shares.get(r,0.) for r,_ in a)
        changes.append(change-drift)
    if min(changes)<=0:
        return None
    # Estimate noise within each operating level, retaining chronology.
    def noise(period):
        center = {r:fmean(kw for level,kw in period if level==r) for r in set(r for r,_ in period)}
        if len(center)>WINDOW//2:
            return None
        z = [kw-center[r] for r,kw in period]
        return lag_one(z),math.sqrt(sum(v*v for v in z)/(len(z)-len(center)))
    a,b = noise(before),noise(after)
    if a is None or b is None:
        return None
    lag = max(0.,a[0],b[0])
    if lag>.6:
        return None
    rho = lag+2/math.sqrt(WINDOW)
    sigma = max(a[1],b[1])
    se = max(stdev(changes)/math.sqrt(len(changes)),
             sigma*math.sqrt(weighted_variance(weights,rho)
                             +weighted_variance([1/WINDOW]*WINDOW,rho)))
    margin = min(fmean(changes)-4*se, .5*min(changes))
    if margin<=1e-8:
        return None
    # Every adverse observation reduces its level's budget. Share the
    # remaining amount across its positive intervals at their own prices.
    raw = [means[(i//BLOCK)*BLOCK,r]-p-drift for i,(r,p) in enumerate(after)]
    factors = {}
    for rate in levels:
        values = [v for v,(r,_) in zip(raw,after) if r==rate]
        if sum(values)<=0:
            return None
        factors[rate] = min(sum(values),margin*len(values))/sum(max(0.,v) for v in values)
    proof = dict(block_drops_kw=changes, lag_one=lag, stress_rho=rho,
                 standard_error_kw=se, limit_kw=margin, drift_kw=drift,
                 baseline_days=WINDOW, block_days=BLOCK)
    allocations = [(means[(i//BLOCK)*BLOCK,r],max(0.,v)*factors[r])
                   for i,(v,(r,_)) in enumerate(zip(raw,after))]
    return proof,allocations


def finish(m, day, asset_id):
    """Take exactly one later look, only on a previously unpaid order."""
    before = m.pop("history_before")
    samples = m.pop("load_samples")
    m.pop("history_pending",None)
    m["history_closed"] = True
    review = evaluate(before,samples,m.get("drift_kw",0.))
    if not review:
        m["unverified_alignment"] = True
        return []
    proof,amounts = review
    m["history_evidence"] = proof
    m.pop("pending_alignment",None)
    rows = []
    for sample,(baseline,kw) in zip(samples,amounts,strict=True):
        if kw<=1e-8:
            continue
        kwh = kw*sample["minutes"]/60
        d = sample["day"]
        rows.append(dict(asset_id=asset_id,cause=m["cause"],alert_id=m["alert_id"],
                         t_start=d*DAY,t_end=(d+1)*DAY,kw_metered=kw,
                         minutes=sample["minutes"],kwh_saved=kwh,
                         rupees_saved=kwh*sample["tariff"],
                         method="six matched production blocks, one deferred review",
                         evidence=dict(history_review=proof, rate=sample["rate"],
                                       baseline_kw=baseline, loaded_kw=sample["loaded_kw"],
                                       line=sample["line"], confirmed_day=day,
                                       confirmation_days=WINDOW,ack_by=m["by"],ack_t=m["t"])))
    m["delta"] = sum(r["kw_metered"] for r in rows)/WINDOW
    return rows
