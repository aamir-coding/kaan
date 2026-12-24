"""Non-posting sensitivity tests for relaxing the power-only safeguard.

Look only at orders that had an old strong signal, expired without any
credit under the persistence rule, and would newly qualify. A single
ineffective order newly accepted would violate the excess constraint.
"""
import json
from pathlib import Path

import numpy as np

from sims.check_alignment_window import N, SEED, gate, persistence


def study(seed, rho):
    rng = np.random.default_rng(seed)
    # Draw the extension separately so the original observations are unchanged.
    z = np.column_stack([rng.standard_normal((N,38)),rng.standard_normal((N,14))])
    for j in range(1,52):
        z[:,j] = rho*z[:,j-1] + np.sqrt(1-rho**2)*z[:,j]
    meter = 16*(1+.01*z)
    for effect in ([0.,.005,.01,.015] if (seed,rho)==(SEED,.5) else [0.]):
        a = meter[:,17::-1]
        b = meter[:,18:38]*(1-effect)
        y = meter[:,38:]*(1-effect)
        # Compute both alternative screens before the costlier sequential test.
        relaxed = gate(a,b,2) & ~gate(a,b,2.5)
        for j in range(0,20,5):
            relaxed &= gate(a,b[:,j:j+5],0)
        r = np.maximum(0,persistence(a,y))
        penalty = np.sqrt((1+r)/(1-r))
        extended = (gate(a[:,7:14],y[:,:7],1.5) & gate(a[:,:7],y[:,7:],1.5)
                    & gate(a,y,4*penalty) & gate(a,b,1.5))
        ix = np.flatnonzero(relaxed | extended)
        a,b = a[ix],b[ix]
        old,passed = np.zeros((2,len(ix)),bool)
        if len(ix):
            for d in range(5,21):
                part = b[:,:d]
                hit = gate(a,part,4,floor=d<10)
                allowed = persistence(a,part)<=1/np.sqrt(d+16)
                if d>=10:
                    j = d//2
                    allowed |= (gate(a[:,9:],part[:,:j],1.5) & gate(a[:,:9],part[:,j:],1.5)
                                & gate(a,part,3.5))
                old |= hit
                passed |= hit & allowed
            passed |= old & gate(a,b,2.5) & gate(a,b[:,:10],0) & gate(a,b[:,10:],0)
            passed |= gate(a,b[:,:14],3) & gate(a[:,7:14],b[:,:7],1.5) & gate(a[:,:7],b[:,7:14],1.5)
        rejected = old & ~passed
        yield dict(seed=seed,rho=rho,effect=effect,n=N,
                   relaxed_indices=ix[rejected & relaxed[ix]].tolist(),
                   extended_indices=ix[rejected & extended[ix]].tolist())


def main():
    rows = [r for seed in (SEED,SEED+1,SEED+2) for rho in (0.,.5,.8) for r in study(seed,rho)]
    for r in rows:
        print(r["seed"],r["rho"],r["effect"],len(r["relaxed_indices"]),len(r["extended_indices"]))
    path = Path(__file__).with_name("results")/"power_only_alternatives.json"
    path.write_text(json.dumps(rows,indent=2),encoding="utf8")


if __name__=="__main__":
    main()
