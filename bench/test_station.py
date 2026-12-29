"""Hardware-free regression suite. All recordings go to disposable temporary directories."""
import csv, io, json, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from bench_core import Trial, sim, parse, powered, read_csv, next_read, N
import station,upload

def packet(i,w=1.44):
    return f'KAAN,{i},12.000,{w*1000/12:.3f},{w:.6f},10'

class Bench(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(dir=station.HOME)
        self.addCleanup(temp.cleanup)
        self.home=Path(temp.name)
        self.clock=100.
        c=patch('time.monotonic',side_effect=lambda:self.clock)
        c.start()
        self.addCleanup(c.stop)

    def make(self,kind='both',source='Rehearsal'):
        t=Trial(source,kind,1.44,'Asha',self.home)
        self.addCleanup(t.finish,'cleanup')
        return t

    def trial(self,kind,wh):
        t=self.make(kind)
        for i in range(N):
            t.step(sim(i,kind,1.44))
            if i==178:self.assertEqual(t.status(),'waiting')
            if i==179:self.assertEqual(t.status(),'open')
            if i==239 and kind in ('both','done','restart'):
                t.ack()
                self.assertFalse(t.engine.ledger.rows)
        res=t.result
        self.assertEqual(res['review'],'Expected pattern')
        self.assertAlmostEqual(res['estimate_Wh'],wh)
        self.assertEqual(len(read_csv(t.dest/'readings.csv')),960)
        self.assertTrue(t.engine.ledger.verify()['ok'])
        self.assertEqual(json.loads((t.dest/'result.json').read_text())['status'],'COMPLETE')
        return res

    def test_done_and_stop(self):
        r=self.trial('both',.24)
        self.assertAlmostEqual(r['break_Wh'],.12)
        self.assertEqual(r['done_sec'],240)
        self.assertEqual(r['bench_only_rows'][0]['asset_id'],'FAN1')

    def test_no_action(self):
        self.assertAlmostEqual(self.trial('left',0)['break_Wh'],.36)
    def test_stop_only(self):self.trial('stop',0)
    def test_done_only(self):self.trial('done',0)
    def test_restart(self):self.trial('restart',.024)
    def test_compare_two_recordings(self):
        from compare_breaks import compare
        from datetime import datetime, timedelta, timezone
        # Disposable mock packets and mock timestamps for the reader only.
        epoch=datetime(2020,1,1,tzinfo=timezone.utc)
        def fixture(kind,offset):
            def timestamp():
                return (epoch+timedelta(seconds=offset+elapsed)).isoformat()
            elapsed=0
            with patch('bench_core.stamp',side_effect=timestamp):
                t=self.make(kind,'USB')
                for i in range(N):
                    elapsed=i+1
                    w=sim(i,kind,1.44)
                    t.record(packet(i,w))
                    t.step(w)
                    if kind=='both' and i==239:t.ack()
            return t.dest
        left=fixture('left',0)
        both=fixture('both',1800)
        result=compare(left,both)
        self.assertAlmostEqual(result['observed_difference_Wh'],.24)
        self.assertAlmostEqual(result['estimate_minus_difference_Wh'],0)
        from report_session import report
        control=fixture('stop',3600)
        summary=report(left,both,control)
        self.assertEqual(summary['trials']['both']['first_sustained_off_index'],300)
        self.assertEqual(summary['trials']['stop']['ledger_rows'],0)
        self.assertAlmostEqual(summary['stop_only_difference_Wh'],.24)
        with self.assertRaises(ValueError):report(left,both,fixture('stop',2100))
        with self.assertRaises(ValueError):compare(both,left)
        with self.assertRaises(ValueError):compare(self.make('left').dest,both)
        with self.assertRaises(ValueError):compare(left,fixture('both',120))
        raw=both/'serial.txt'
        raw.write_text(raw.read_text().replace('OPERATOR DONE 240s','OPERATOR DONE 241s'))
        with self.assertRaises(ValueError):compare(left,both)
    def test_fan1_nameplate_rehearsals(self):
        # Synthetic constant 12 V x 180 mA. No physical meter claim.
        from review import check_run
        for kind, used, estimate in [('both',.18,.36),('left',.54,0),
                                    ('stop',.18,0),('done',.54,0),('restart',.504,.036)]:
            with self.subTest(kind=kind):
                t=Trial('Rehearsal',kind,2.16,'Simulation',self.home)
                self.addCleanup(t.finish,'cleanup')
                for i in range(N):
                    t.step(sim(i,kind,2.16))
                    if i==239 and kind in ('both','done','restart'):t.ack()
                status,r=check_run(t.dest)
                self.assertEqual(status,'MATCH')
                self.assertEqual(r['source'],'Rehearsal')
                self.assertEqual(r['review'],'Expected pattern')
                self.assertAlmostEqual(r['break_Wh'],used)
                self.assertAlmostEqual(r['estimate_Wh'],estimate)
                self.assertTrue(t.engine.ledger.verify()['ok'])
    def test_ack_window(self):
        t=self.make()
        with self.assertRaises(ValueError):t.ack()
        for _ in range(240):t.step(1.44)
        t.ack()
        with self.assertRaises(ValueError):t.ack()
    def test_blank_name(self):
        with self.assertRaises(ValueError):Trial('USB','both',1.4,' ',self.home)
    def test_cancelled(self):
        t=self.make()
        t.step(1)
        self.assertIsNone(t.finish('cancelled')['estimate_Wh'])
        self.assertIsNone(t.result['break_Wh'])
    def test_all_protocols(self):
        p=parse('12.00 V   120.0 mA  1.44 W')
        k=parse('K,42,42000,12,0.120,1.44')
        self.assertEqual(p[2:5],k[2:5])
        self.assertEqual(k[2:5],parse(packet(42))[2:5])
        with self.assertRaises(ValueError):powered(p)
        self.assertIsNone(parse('startup'))
    def test_bad_packet(self):
        for line in ['KAAN,ERR,NO_SENSOR','INA219 NOT FOUND','KAAN,3,12,120,1.440,9',
                     'KAAN,3,12,-6,0,10','KAAN,3,13.3,120,1.5,10','KAAN,3,12,120,nan,10',
                     'KAAN,3,0,0,0,10','KAAN,3,9,120,1.08,10','KAAN,3,12,0,2,10']:
            with self.subTest(line=line), self.assertRaises(ValueError):powered(parse(line))
    def test_seq(self):
        for i in [0,5,7]:
            with self.assertRaises(ValueError):next_read(parse(packet(5)),parse(packet(i)))
    def test_replay_gap(self):
        file=self.home/'test.csv'
        file.write_text('second,watts\n0,1\n2,1\n')
        with self.assertRaises(ValueError):read_csv(file)

    def usb(self):
        app=station.Station(self.home)
        with patch('station.ports',return_value={'COM1':'Mock'}),patch('station.serial.Serial'),patch('threading.Thread.start'):
            app.connect('COM1',1.44)
        self.addCleanup(app.close)
        return app
    def push(self,app,w=1.44):
        self.clock+=1
        app.feed(packet(app.samples,w),self.clock)
    def test_shop(self):
        a=self.usb()
        for _ in range(5): self.push(a,0)
        self.assertTrue(a.capture('off',0)['within'])
        for _ in range(5): self.push(a)
        self.assertTrue(a.capture('pair',120)['within'])
        self.assertFalse(a.capture('pair',100)['within'])
        with self.assertRaises(ValueError):a.capture('pair',0)
        a.workout()
        for _ in range(300):self.push(a)
        self.assertEqual(a.endurance['phase'],'switch off')
        for _ in range(10):
            for w in [0]*3+[1.44]*3:self.push(a,w)
        self.assertEqual(a.endurance['phase'],'complete')
        self.assertEqual(a.endurance['cycles'],10)

    def warm(self):
        a=self.usb()
        for _ in range(59):self.push(a)
        self.assertFalse(a.ready())
        self.push(a)
        self.assertTrue(a.ready())
        a.start('USB','both',1.44,'Asha')
        return a
    def test_mock_usb_full(self):
        a=self.warm()
        for i in range(N):
            self.push(a,sim(i,'both',1.44))
            if i==239:a.command({'cmd':'ack'})
        self.assertAlmostEqual(a.trial.result['estimate_Wh'],.24)
        self.assertEqual(len(a.history()),1)
        self.assertEqual(len((a.trial.dest/'serial.txt').read_text().splitlines()),961)
    def test_usb_loss(self):
        a=self.warm()
        for _ in range(5):self.push(a)
        a.close('Cable lost')
        self.assertIsNone(a.trial.result['estimate_Wh'])
        self.assertFalse(a.history())
    def test_gap_after_credit(self):
        a=self.warm()
        for i in range(904):
            self.push(a,sim(i,'both',1.44))
            if i==239:a.trial.ack()
        self.assertTrue(a.trial.engine.ledger.rows)
        a.close('sequence gap')
        self.assertFalse(a.trial.result['bench_only_rows'])
        self.assertIsNone(a.trial.result['estimate_Wh'])
    def test_timing(self):
        a=self.warm()
        self.push(a)
        self.clock+=4
        with self.assertRaises(ValueError):self.push(a)
    def test_sensor_restart(self):
        a=self.warm()
        with self.assertRaises(ValueError):a.feed('KAAN,READY',self.clock)
    def test_summary(self):
        from review import check_run
        a=self.warm()
        for i in range(N):
            self.push(a,sim(i,'both',1.44))
            if i==239:a.trial.ack()
        dest=a.trial.dest
        self.assertEqual(check_run(dest)[0],'MATCH')
        path=dest/'readings.csv'
        path.write_text(path.read_text().replace('1.44','1.43',1))
        with self.assertRaises(ValueError):check_run(dest)
    def test_timeout(self):
        a=self.warm()
        def empty(**kwargs):
            self.clock+=11
            return b''
        a.link.read_until.side_effect=empty
        a.reader(a.link)
        self.assertFalse(a.link)
        self.assertEqual(a.trial.result['status'],'INVALID')
    def test_manifest(self):
        upload.verify()

if __name__=='__main__':unittest.main()
