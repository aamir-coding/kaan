"""Re-run the copied engine on saved one-second power traces. No changes to original evidence."""
from bench_core import *
import tempfile

def check_run(d):
    r=json.loads((d/'result.json').read_text(encoding='utf8'))
    if r.get('source')=='USB inspection':
        return 'INSPECTION (manual review)',r
    require(r.get('status')=='COMPLETE','Incomplete or invalid recording')
    values=read_csv(d/'readings.csv')
    if r['source']=='USB':
        samples=[]
        last=None
        for line in (d/'serial.txt').read_text(encoding='utf8').splitlines():
            text=line.partition(' ')[2]
            if text.startswith('OPERATOR DONE '):continue
            pkt=parse(text)
            if pkt is None: continue
            next_read(last,pkt)
            samples.append(powered(pkt))
            last=pkt
        require(samples==values,'Raw USB readings differ from CSV')
    with tempfile.TemporaryDirectory(dir=d.parent) as temp:
        t=Trial('Replay',r['trial'],r['rated_W'],r['operator'],Path(temp))
        try:
            for i,w in enumerate(values,1):
                t.step(w)
                if i==r['done_sec']:t.ack()
            for key in ('estimate_Wh','break_Wh','bench_only_rows','review','done_sec'):
                require(t.result[key]==r[key],key+' does not match')
        finally:
            t.finish('end of review')
    return 'MATCH',r

def review(root=RUNS):
    root.mkdir(exist_ok=True)
    dest=root/('review-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.csv')
    with dest.open('x',newline='',encoding='utf-8-sig') as stream:
        writer=csv.writer(stream)
        writer.writerow(['Folder','Recalculation','Source','Trial','Done second','Break Wh','Estimated Wh','Pattern'])
        for d in sorted(root.iterdir()):
            if not d.is_dir(): continue
            try: status,r=check_run(d)
            except Exception as e:
                status,r='REVIEW: '+str(e),{}
            name=d.name if d.name[0].isdigit() else 'Folder '+d.name
            print(name,status)
            writer.writerow([name,status]+[r.get(k,'') for k in ('source','trial','done_sec','break_Wh','estimate_Wh','review')])
    print('Saved:',dest)
    print('MATCH checks arithmetic and file consistency only. It does not authenticate the meter, person or measurement.')
if __name__=='__main__':review()
