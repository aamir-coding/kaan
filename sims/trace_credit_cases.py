"""Replay representative errors and save the meter evidence for inspection."""
from sims import sim_b_factories as sim
from kaan.gateway.engine import Engine
from kaan.site import default_site,DAY
from unittest.mock import patch
import numpy as np
import json
from pathlib import Path
def trace(seed,case):
    e=Engine(default_site())
    with patch.object(sim,'Engine',return_value=e):
        r=sim.run_factory((seed,case))
    m=next(m for m in e.measures if m.get('staging'))
    rows=[row for row in e.ledger.rows
          if sim.BASE_DAYS*DAY <= row['t_start'] < (sim.BASE_DAYS+sim.KAAN_DAYS)*DAY]
    z=[dict(row['evidence'], minutes=row['minutes'], kw=row['kw_metered'], kwh=row['kwh_saved'],
            asset=row['asset_id']) for row in rows if row['cause']=='after_shift']
    leak=[row['evidence'] for row in rows if row['cause']=='leak_repair']
    return dict(seed=seed, case=case, ledger_error_pct=100*(r['ledger_kwh']/r['true_kwh']-1),
                compressor_error_kwh=r['comp_ledger_kwh']-r['comp_true_kwh'],
                shift_error_kwh=r['by_cause']['after_shift']-r['process_true_kwh']['after_shift'],
                alignment_error_kwh=r['by_cause']['alignment_fix']-r['process_true_kwh']['alignment_fix'],
                days_matched=sum(row.get('matched_output_rate') is not None for row in leak),
                baseline_fit=m['staging']['output_fit'], mean_remaining_min=float(np.mean([x["remaining_point_min"] for x in z])),
                stop_evidence=z,
                repairs=[dict(day=row["t_start"]//DAY,kwh=row["kwh_saved"],**row["evidence"])
                         for row in rows if row["cause"]=="alignment_fix"],
                baseline_durations=[d for durations in e.baseline_overruns.values() for d in durations],
                pre_profiles=[getattr(e.days[d],'compressor_profile',None) for d in range(3,17)],
                post=[dict(day=rr["t_start"]//DAY,kwh=rr["kwh_saved"],**rr['evidence']) for rr in rows if rr['cause']=='leak_repair'])
if __name__=='__main__':
    for seed,case in [(2038,'conservative'),(2015,'moderate'),(3023,'conservative'),(2017,'conservative'),
                      (1026,'conservative'),(2002,'conservative'),(3029,'conservative'),(1010,'moderate'),
                      (9032,'moderate'),(9026,'moderate'),(9034,'moderate'),(7015,'moderate')]:
        t=trace(seed,case)
        print(seed, *(t[k] for k in ['ledger_error_pct','compressor_error_kwh','shift_error_kwh','alignment_error_kwh','days_matched','baseline_fit']),flush=True)
        Path(f'docs/verification/case_{seed}.json').write_text(json.dumps(t,indent=2),encoding='utf8')
