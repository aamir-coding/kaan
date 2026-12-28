"""KAAN one-asset verification and demo. No actuator, factory DB or network service here."""
from collections import deque
import csv, datetime, json, math, re, statistics, time
from pathlib import Path
import sys
# Import the same KAAN engine used by the factory twin.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kaan.site import Asset, Site
from kaan.gateway.engine import Engine, operator_name

HOME = Path(__file__).resolve().parent
RUNS = HOME / 'runs'
N = 960
TRIALS = {'both':'Done + stop', 'left':'Left running', 'stop':'Stop only',
          'done':'Done only', 'restart':'Early restart'}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def number(x, low, high, msg='Value outside expected range'):
    n = float(x)
    require(math.isfinite(n) and low <= n <= high, msg)
    return n

def stamp():
    return datetime.datetime.now().astimezone().isoformat(timespec='milliseconds')

def folder(root, label):
    dest = root/(datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'_'+label)
    dest.mkdir(parents=True)
    return dest

def save(dest, data):
    """Keep the previous result intact while Windows releases short file locks."""
    payload=json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)
    target=dest/'result.json'
    # A new staging name avoids reusing a file that a sync client still has open.
    staging=dest/f'result-{time.time_ns()}.tmp'
    with staging.open('x',encoding='utf8') as stream:
        stream.write(payload)
    # Keep the wait bounded even when monotonic time is mocked by the bench.
    for delay in (0, .025, .05, .1, .2, .4, .6):
        if delay:
            time.sleep(delay)
        try:
            staging.replace(target)
            return
        except OSError as exc:
            if not isinstance(exc,PermissionError) and getattr(exc,'winerror',None) not in (5,32,33):
                raise
            last=exc
    raise PermissionError(
        f'Could not update {target}. Close file viewers and use a writable local folder '
        f'outside OneDrive. Unsaved snapshot kept at {staging}.'
    ) from last

def parse(line):
    """Return (format, sequence, volts, mA, watts, device millis), or None for startup chatter."""
    t = line.strip()
    if t.startswith(('KAAN,ERR','ERROR','INA219 NOT FOUND')):
        raise ValueError('Board reports '+t[:88])
    if t.startswith('KAAN,READY') or t=='INA219 found':
        return None
    if t.startswith(('KAAN,','K,')):
        parts = t.split(',')
        require(len(parts)==6, 'Malformed sensor packet')
        tag,i,a,b,c,d=parts
        seq=int(i)
        require(seq>=0,'Negative sequence')
        if tag=='KAAN':
            require(int(d)==10,'Incomplete sampling window (expected 10)')
            v,ma,w,ms=float(a),float(b),float(c),None
        else:
            ms,v,ma,w=int(a),float(b),float(c)*1000,float(d)
    else:
        m=re.fullmatch(r'([+\-\d.]+)\s*V\s+([+\-\d.]+)\s*mA\s+([+\-\d.]+)\s*W',t)
        if not m:
            return None
        tag,seq,ms='Shop',None,None
        v,ma,w=map(float,m.groups())
    number(v,0,13.2,'Voltage outside 0 to 13.2 V')
    number(ma,-5,1000,'Check current direction or range')
    number(w,-.07,13.3,'Power outside measurement range')
    require(abs(w-v*ma/1000)<=max(.015,abs(w)*.08),'Inconsistent watts and current. Check units.')
    return tag,seq,v,ma,w,ms

def next_read(previous, current):
    if previous is None:
        return
    require(current[0]==previous[0], 'Changed serial format')
    if current[1] is not None:
        require(current[1]==previous[1]+1, 'Gap or board restart in sequence')
    if current[5] is not None:
        require(950<=current[5]-previous[5]<=1050, 'Board timing fault')

def powered(pkt):
    require(pkt[0] in ('K','KAAN'), 'Shop readings are for checks only. Install KAAN_Fan.')
    require(10.8<=pkt[2]<=13.2,'12 V supply outside 10.8 to 13.2 V')
    require(pkt[3]>=-5,'Negative current')
    return max(0,pkt[4])

def sim(second,trial,rated):
    on = (trial in ('left','done') or second<300 or (trial=='restart' and second>=360))
    return rated if on else 0.

def read_csv(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        rows=csv.reader(f,strict=True)
        require(next(rows,None)==['second','watts'], 'Expected header second,watts')
        result=[]
        for i,row in enumerate(rows):
            require(len(row)==2 and row[0]==str(i) and i<N, 'Missing, duplicate or extra second '+str(i))
            result.append(number(row[1],0,13.3,'Invalid fan watts'))
        require(len(result)==N,'Replay requires 960 consecutive seconds')
        return result

class Trial:
    def __init__(self,source,trial,rated,by,root=RUNS,origin=''):
        require(source in ('USB','Rehearsal','Replay') and trial in TRIALS,'Unknown trial')
        self.rated=number(rated,.01,12,'Check fan rating')
        self.by=operator_name(by)
        self.source,self.trial=source,trial
        self.engine=Engine(Site(id='bench',name='KAAN bench',baseline_days=0,
            shifts=[(0,60)],breaks=[(0,15)],assets=[Asset('FAN1','Fan bench','fan',self.rated/1000,'DC')]))
        self.ws=[]
        self.done_at=None
        self.start=stamp()
        self.origin=origin
        self.dest=folder(root,source+'_'+trial)
        self.raw=(self.dest/'serial.txt').open('x',encoding='utf8',buffering=1)
        self.file=(self.dest/'readings.csv').open('x',encoding='ascii',newline='',buffering=1)
        self.writer=csv.writer(self.file)
        self.writer.writerow(['second','watts'])
        self.events=[]
        self.result=None
        save(self.dest,dict(status='INCOMPLETE',source=source,started=self.start,trial=trial,
                            estimate_Wh=None,operator=by,rated_W=self.rated))

    def record(self,s):
        self.raw.write(stamp()+' '+s.rstrip()+'\n')

    def step(self,w):
        i=len(self.ws)
        require(not self.result and i<N,'Trial already closed')
        w=number(w,0,13.3)
        self.writer.writerow([i,w])
        self.ws.append(w)
        if len(self.ws)%60==0:
            self.engine.ingest_energy_block(i//60,[[sum(self.ws[-60:])/60000]])
            self.events.append([i+1,'Minute closed',self.status()])
        if len(self.ws)==N:
            self.finish()

    def status(self):
        return self.engine.alerts[0]['status'] if self.engine.alerts else 'waiting'

    def ack(self):
        require(not self.result and self.status()=='open' and self.done_at is None and len(self.ws)<900,
                'Done requires an open alert during the break')
        self.engine.ack_alert(self.engine.alerts[0]['id'],self.by)
        self.done_at=len(self.ws)
        self.events.append([self.done_at,'Done',self.by])
        self.record('OPERATOR DONE '+str(self.done_at)+'s '+self.by)

    def finish(self,error=None):
        if self.result is not None:
            return self.result
        ok=not error and len(self.ws)==N
        self.file.close()
        self.raw.close()
        rows=self.engine.ledger.rows if ok else []
        saved=round(1000*sum(x['kwh_saved'] for x in rows),8) if ok else None
        review='Incomplete'
        if ok:
            mins=[sum(self.ws[i:i+60])/60 > .05*self.rated for i in range(0,900,60)]
            held=all(mins)
            stopped=all(mins[:4]) and not any(mins[6:]) and not held
            expected={'both':stopped and saved>0 and self.done_at is not None,
                      'stop':stopped and saved==0 and self.done_at is None,
                      'left':held and saved==0 and self.done_at is None,
                      'done':held and saved==0 and self.done_at is not None,
                      'restart':any(not x for x in mins[4:7]) and all(mins[7:]) and saved>0
                       and self.done_at is not None and rows[0]['t_end']<15}
            review='Expected pattern' if expected[self.trial] else 'Check timing or behavior'
        obj=dict(status='COMPLETE' if ok else 'INVALID',reason=error,source=self.source,
                 trial=self.trial,origin=self.origin,started=self.start,ended=stamp(),elapsed_s=len(self.ws),
                 operator=self.by,done_sec=self.done_at,rated_W=self.rated,threshold_W=.05*self.rated,
                 break_Wh=round(sum(self.ws[:900])/3600,9) if ok else None,estimate_Wh=saved,
                 review=review,events=self.events,bench_only_rows=rows,
                 scope='Isolated 15-minute break, baseline disabled. Ignore illustrative cost and CO2 fields.')
        save(self.dest,obj)
        self.result=obj
        return obj
