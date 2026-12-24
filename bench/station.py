"""Shared controller for the local KAAN fan-bench browser UI."""
from bench_core import *
import threading, serial, serial.tools.list_ports

def ports():
    return {p.device:p.description for p in serial.tools.list_ports.comports()
            if re.fullmatch(r'COM[0-9]+',p.device,re.I)}

class Station:
    def __init__(self,root=RUNS):
        self.root=root
        root.mkdir(parents=True,exist_ok=True)
        self.lock=threading.RLock()
        self.link=None
        self.trial=None
        self.msg=''
        self.fault=''
        self.session=None
        self.port=''
        self.reset_sensor()

    def reset_sensor(self):
        self.recent=deque(maxlen=65)
        self.last=None
        self.live_at=time.monotonic()
        self.seq_at=None
        self.samples=0
        self.warm=0
        self.endurance=None
        self.packet_log=None
        self.last_text=''
        self.streak=0

    @property
    def running(self):
        return self.trial is not None and self.trial.result is None

    def connect(self,name,rated):
        require(not self.link and not self.running, 'Disconnect or finish the current trial first')
        require(name in ports(),'Select an available COM port')
        self.rated=number(rated,.01,12)
        self.trial=None
        self.reset_sensor()
        self.link=serial.Serial(name,115200,timeout=.3)
        self.port=name
        self.session=folder(self.root,'Inspection')
        self.packet_log=(self.session/'serial.txt').open('x',encoding='utf8',buffering=1)
        self.checks=dict(source='USB inspection',rated_W=self.rated,port=name,
                         opened=stamp(),off=[],pairs=[],voltage=[],issues=[])
        self.msg='Connected. Waiting for the first complete line.'
        self.fault=''
        save(self.session,self.checks)
        threading.Thread(target=self.reader,args=(self.link,),daemon=True).start()

    def close(self,reason=''):
        if self.link:
            if self.running:
                self.trial.finish(reason or 'USB disconnected')
            old,self.link=self.link,None
            try:
                old.close()
            except OSError:
                pass
            if self.packet_log:
                self.packet_log.close()
                self.checks.update(ended=stamp(),endurance=self.endurance,samples=self.samples)
                if reason:
                    self.checks['issues'].append([stamp(),reason])
                save(self.session,self.checks)
            self.msg='Disconnected. Inspection files saved.'
            self.port=''
        self.fault=reason

    def reader(self,link):
        buf=b''
        try:
            while self.link is link:
                data=link.read_until(b'\n',size=240)
                now=time.monotonic()
                with self.lock:
                    if self.link is not link:
                        return
                    if now-self.live_at>10:
                        raise ValueError('Ten seconds without a good reading. Check port, firmware and supply.')
                    buf+=data
                    require(len(buf)<500,'Malformed line. Check 115200 baud.')
                    if not buf.endswith(b'\n'):
                        continue
                    line=buf.decode('ascii','replace').strip()
                    buf=b''
                    self.feed(line,now)
        except Exception as exc:
            with self.lock:
                if self.link is link:
                    self.close(str(exc) or 'USB connection lost')

    def feed(self,line,now):
        self.last_text=line[:160]
        self.packet_log.write(stamp()+' '+line+'\n')
        if self.running:
            self.trial.record(line)
        try:
            pkt=parse(line)
            if pkt is None:
                require(not self.samples or not line.startswith(('KAAN,READY','INA219 found')),
                        'Board restarted')
                return
            next_read(self.last,pkt)
            if self.last:
                require(now-self.live_at<3.0,'Stream paused. Check USB timing.')
            if self.running:
                value=powered(pkt)
                if not self.trial.ws:
                    self.seq_at=now
                require(abs(now-self.seq_at-len(self.trial.ws))<2,'Timing drift. Keep laptop awake.')
                self.trial.step(value)
        except ValueError as exc:
            if self.running or self.samples:
                raise
            self.msg=str(exc)
            return
        self.live_at=now
        self.samples+=1
        self.last=pkt
        self.recent.append(pkt)
        self.msg='Receiving readings'
        _,_,v,ma,w,_=pkt
        on=10.8<=v<=13.2 and w>.05*self.rated and ma>0
        off=11.5<=v<=12.5 and abs(ma)<=2
        if on:
            if not self.warm:
                self.warm_start=now
            self.warm=int(now-self.warm_start)+1
        else:
            self.warm=0
        e=self.endurance
        if e and e['phase'] not in ('complete','failed'):
            phase=e['phase']
            if phase=='running':
                if not on:
                    e['phase']='failed'
                else:
                    e['seconds']=int(now-self.since)
                    if e['seconds']>=300:
                        e['phase']='switch off'
                        self.streak=0
            elif not 10.8<=v<=13.2:
                e['phase']='failed'
            else:
                matched=off if phase=='switch off' else on
                self.streak=self.streak+1 if matched else 0
                if self.streak>=3:
                    self.streak=0
                    if phase=='switch off':
                        e['phase']='switch on'
                    else:
                        e['cycles']+=1
                        e['phase']='complete' if e['cycles']==10 else 'switch off'
                    e['events'].append([stamp(),phase,v,ma,w])
            self.checks['endurance']=e
            if phase!=e['phase'] or self.samples%30==0:
                save(self.session,self.checks)

    def capture(self,kind,reference):
        require(self.link and not self.running and len(self.recent)>=5 and time.monotonic()-self.live_at<2,
                'Wait for five fresh readings')
        a=list(self.recent)[-5:]
        v,ma,w=[statistics.mean(r[i] for r in a) for i in (2,3,4)]
        record=dict(time=stamp(),volts=v,mA=ma,watts=w)
        if kind=='off':
            record['within']=all(11.5<=r[2]<=12.5 and abs(r[3])<=2 for r in a)
            self.checks['off'].append(record)
        else:
            require(all(10.8<=r[2]<=13.2 and r[3]>0 and r[4]>.05*self.rated for r in a),
                    'Wait for five steady ON readings')
            ref=number(reference,.001,1000,'Enter positive meter mA, not amps')
            error=100*abs(ma-ref)/ref
            record.update(meter_mA=ref,error_percent=error,within=error<=5+1e-10)
            self.checks['pairs'].append(record)
        save(self.session,self.checks)
        return record

    def workout(self):
        require(self.link and not self.running and self.warm>=5 and time.monotonic()-self.live_at<2,'Run steadily for five seconds first')
        require(not self.endurance, 'Reconnect for a separate endurance check')
        self.endurance=dict(phase='running',seconds=0,cycles=0,events=[])
        self.since=time.monotonic()
        self.checks['endurance']=self.endurance
        save(self.session,self.checks)

    def ready(self):
        return bool(self.link and self.last and self.last[0]!='Shop' and self.warm>=60
            and time.monotonic()-self.live_at<2 and len(self.recent)>=60 and
            (not self.endurance or self.endurance['phase']=='complete'))

    def history(self):
        items=[]
        for path in sorted(self.root.glob('*/result.json'),reverse=True):
            try:
                data=json.loads(path.read_text(encoding='utf8'))
                if data.get('status')=='COMPLETE' and data.get('source') in ('USB','Rehearsal'):
                    items.append(dict(name=path.parent.name,source=data['source'],trial=data['trial'],
                                 saved=data['estimate_Wh'],used=data['break_Wh'],review=data['review']))
            except (OSError,ValueError,KeyError):
                continue
        return items

    def start(self,source,trial,rated,by,origin=''):
        require(not self.running,'Finish or cancel the current trial')
        self.fault=''
        if source=='USB':
            require(self.ready(),'Connect KAAN_Fan and wait for 60 seconds continuously ON.')
            require(abs(self.rated-rated)<1e-8,'Rating changed. Disconnect and reconnect.')
        else:
            require(not self.link,'Disconnect USB in the app before rehearsal or replay')
        if source=='Replay':
            require(origin in {e['name'] for e in self.history()},'Select a completed original')
            directory=self.root/origin
            original=json.loads((directory/'result.json').read_text(encoding='utf8'))
            recorded=read_csv(directory/'readings.csv')
            trial,rated,by=original['trial'],original['rated_W'],original['operator']
            self.replay_done=original['done_sec']
            self.replay_data=recorded
        self.trial=Trial(source,trial,rated,by,self.root,origin if source=='Replay' else '')
        if source!='USB':
            threading.Thread(target=self.play,args=(self.trial,),daemon=True).start()

    def play(self,t):
        start=time.monotonic()
        try:
            for i in range(N):
                time.sleep(max(0,start+(i+1)*.05-time.monotonic()))
                with self.lock:
                    if t is not self.trial or t.result:
                        return
                    replay=t.source=='Replay'
                    w=self.replay_data[i] if replay else sim(i,t.trial,t.rated)
                    t.record(f'{t.source} {i} {w}')
                    t.step(w)
                    when=self.replay_done if replay else (240 if t.trial in ('both','done','restart') else None)
                    if i+1==when:
                        t.ack()
        except Exception as exc:
            with self.lock:
                t.finish(str(exc))

    def command(self,q):
        with self.lock:
            cmd=q['cmd']
            if cmd=='list':
                return dict(ports=ports(),history=self.history())
            if cmd=='connect':
                self.connect(q['port'],q['rated'])
            elif cmd=='disconnect':
                self.close()
            elif cmd in ('off','pair'):
                return self.capture(cmd,q.get('ref'))
            elif cmd=='workout':
                self.workout()
            elif cmd=='start':
                self.start(q['source'],q['trial'],q['rated'],q['by'],q.get('origin',''))
            elif cmd=='ack':
                require(self.running and self.trial.source=='USB','No live trial')
                self.trial.ack()
            elif cmd=='cancel':
                if self.running:
                    self.trial.finish('Cancelled by operator')
            elif cmd=='clear':
                require(not self.running,'Trial in progress')
                self.trial=None
                self.fault=''
            else:
                raise ValueError('Unknown operation')
            return {}

    def snapshot(self):
        with self.lock:
            t=self.trial
            return dict(port=self.port,ready=self.ready(),warm=self.warm if self.link else 0,
                session=self.session.name if self.session else '',msg=self.msg,fault=self.fault,
                stale=time.monotonic()-self.live_at>=2,packet=self.last if self.link else None,
                line=self.last_text if self.link else '',checks=self.checks if self.session else None,
                n=self.samples,trial=None if not t else dict(source=t.source,trial=t.trial,
                dest=t.dest.name,seconds=len(t.ws),by=t.by,done=t.done_at,status=t.status(),origin=t.origin,
                wh=sum(t.ws[:900])/3600,trace=t.ws,rated=t.rated,result=t.result))
