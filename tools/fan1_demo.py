"""Validate recorded hardware captures, replay five simulated gateway trials, export demo data."""
import json
import statistics
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'bench'))
from bench_core import Trial, sim, N, parse, next_read
from diagnostic.transient_review import decode
from review import check_run

def packets(lines):
    rows = []
    prev = None
    for line in lines:
        p = parse(line)
        if not p or p[0] != 'KAAN':
            raise ValueError('Unexpected packet')
        next_read(prev, p)
        prev = p
        rows.append(p[1:5])
    return rows

def export(dest):
    dest.mkdir(parents=True, exist_ok=False)
    old = ROOT/'hardware/sessions/2026-12-28'
    new = ROOT/'hardware/sessions/2026-12-29'
    usb = packets((new/'usb-only.txt').read_text().splitlines())
    times = json.loads((new/'timestamps.json').read_text())
    ts = list(map(datetime.fromisoformat, times))
    assert len(usb) == len(ts) == 30 and (usb[0][0],usb[-1][0]) == (30,59)
    assert all(.9 < (b-a).total_seconds() < 1.1 for a,b in zip(ts,ts[1:]))
    switch = packets((old/'first-switch.csv').read_text().splitlines()[1:])
    assert len(switch)==94 and switch[0][0]==84 and switch[-1][0]==177
    fast = [decode(l) for l in (old/'startup-kd3.txt').read_bytes().splitlines()]
    assert len(fast)==1200 and all(seq==18517+i and ms==185188+i*10 and not f
        for i,(seq,ms,v,ma,f) in enumerate(fast))
    assert [i for i,r in enumerate(fast) if r[2]<10.8]==list(range(100,106))
    def mean(lo,hi):
        chunk = [row for row in switch if lo<=row[0]<=hi]
        return [statistics.mean(x) for x in list(zip(*chunk))[1:]]
    on,off = mean(154,168),mean(170,177)
    facts = dict(usb=usb,times=times,switch=switch,fast=fast,on=on,off=off,
        drop_W=on[2]-off[2], steady_Wh=on[2]*15/3600,
        startup_drop_percent=100*(1-fast[105][2]/fast[99][2]),trials={})
    for kind, consumed, credit in [('both',.18,.36),('left',.54,0),('stop',.18,0),
                                  ('done',.54,0),('restart',.504,.036)]:
        t = Trial('Rehearsal',kind,2.16,'Simulation',dest)
        for i in range(N):
            t.step(sim(i,kind,2.16))
            if i==239 and kind in ('both','done','restart'):
                t.ack()
        status,r = check_run(t.dest)
        assert status=='MATCH' and r['source']=='Rehearsal' and t.engine.ledger.verify()['ok']
        assert abs(r['estimate_Wh']-credit)<1e-8 and abs(r['break_Wh']-consumed)<1e-8
        facts['trials'][kind] = {k:r[k] for k in ('source','elapsed_s','done_sec',
            'break_Wh','estimate_Wh','events','bench_only_rows','review')}
    (dest/'evidence.json').write_text(json.dumps(facts,indent=2)+'\n',encoding='utf8')
    print('USB',len(usb),'Powered',len(switch),'Fast',len(fast),'ON',on,'OFF',off)
    print('Wh in steady window',facts['steady_Wh'],'five rehearsals matched')

if __name__=='__main__':
    export(Path(sys.argv[1]))
