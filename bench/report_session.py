"""Read three original FAN1 runs and recompute the measured and ledger results."""
from datetime import datetime
import argparse
import json
from pathlib import Path
from statistics import mean

from bench_core import parse, require
from compare_breaks import physical_run, compare


def summarize(folder, scenario):
    start,end,result,watts=physical_run(folder,scenario)
    samples=[]
    for line in (folder/'serial.txt').read_text(encoding='utf8').splitlines():
        stamp,_,body=line.partition(' ')
        if body.startswith('OPERATOR DONE '):
            continue
        fmt,seq,v,ma,w,_=parse(body)
        require(fmt=='KAAN','Require the ten-conversion KAAN packet')
        samples.append((datetime.fromisoformat(stamp),seq,v,ma,w))
    require(len(samples)==960, 'Need 960 seconds including the closing minute')
    times,seq,volts,current,signed=zip(*samples)
    dt=[(b-a).total_seconds() for a,b in zip(times,times[1:])]
    require(all(t>0 for t in dt),'Receipt clock moved backwards')
    off=[11.5<=v<=12.5 and abs(i)<=2 for v,i in zip(volts,current)]
    on=[i>0 and w>result['threshold_W'] for i,w in zip(current,watts)]
    require(all(on[:240]),'Load not continuously on for comparison window')
    stop=next((j for j in range(958) if all(off[j:j+3])),None)
    if scenario=='left':
        require(all(on),'Baseline interrupted')
    else:
        require(stop is not None and stop<900 and all(off[stop:]),'No sustained stop with supply present')
    energy=sum(watts[:900])/3600
    require(abs(energy-result['break_Wh'])<=1e-8,'Break energy mismatch')
    alert=next((s for s,event,state in result['events'] if event=='Minute closed' and state=='open'),None)
    require(alert==180,'Review alert timing')
    return dict(started=start.isoformat(),ended=end.isoformat(),samples=len(samples),
                first_packet=seq[0],last_packet=seq[-1],
                min_interval_s=min(dt),max_interval_s=max(dt),
                bus_range_V=[min(volts),max(volts)],
                first_four_min_mean_W=round(mean(watts[:240]),7),
                alert_s=alert,done_s=result['done_sec'],
                first_sustained_off_index=stop,
                settled_off_mA=None if stop is None else round(mean(current[stop:900]),6),
                settled_off_V=None if stop is None else round(mean(volts[stop:900]),6),
                measured_Wh=round(energy,9),signed_Wh=round(sum(signed[:900])/3600,9),
                estimated_Wh=result['estimate_Wh'],ledger_rows=len(result['bench_only_rows']),
                per_minute_Wh=[round(sum(watts[m:m+60])/3600,9) for m in range(0,900,60)])


def report(left,both,stop):
    runs={k:summarize(p,k) for k,p in [('left',left),('both',both),('stop',stop)]}
    require(len({json.loads((p/'result.json').read_text(encoding='utf8'))['rated_W']
                 for p in (left,both,stop)})==1,'Different fan ratings')
    ordered=sorted((datetime.fromisoformat(r['started']),datetime.fromisoformat(r['ended']))
                   for r in runs.values())
    require(all(x[1]<=y[0] for x,y in zip(ordered,ordered[1:])),'Runs overlap')
    pair=compare(left,both)
    return dict(trials=runs,comparison=pair,
                stop_only_difference_Wh=round(runs['left']['measured_Wh']-runs['stop']['measured_Wh'],9),
                limits='Single fan and sensor. Difference between separate 15-minute windows. No independent calibration.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('left','both','stop'):
        parser.add_argument(name,type=Path)
    print(json.dumps(report(**vars(parser.parse_args())),indent=2))
