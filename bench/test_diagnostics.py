"""Run from the repo root with python bench/test_diagnostics.py."""
import binascii
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import unittest
from diagnostic.capture_kd1 import decode, summarize
from diagnostic.gain_review import analyze
from diagnostic import transient_review
from bench_core import save

def sample(n=5, ms=500, shunt=200, bus=24002, flags=0, stage=0, rc=0):
    msg=f'KD1,{n},{ms},{stage},{rc},14747,{bus},{shunt},{flags}'.encode()
    return msg+b'*'+f'{binascii.crc_hqx(msg, 65535):04X}'.encode()

class Checks(unittest.TestCase):
    def test_real_startup_and_replay(self):
        root=Path(__file__).resolve().parents[1]/'hardware/sessions/2026-12-28'
        lines=(root/'startup-kd3.txt').read_bytes().splitlines()
        data=[transient_review.decode(line) for line in lines]
        self.assertEqual(len(data),1200)
        for i,(seq,ms,v,ma,flags) in enumerate(data):
            self.assertEqual((seq,ms,flags),(18517+i,185188+10*i,0))
        self.assertEqual([i for i,item in enumerate(data) if item[2]<10.8],list(range(100,106)))
        self.assertEqual(min(x[2] for x in data),2.56)
        html=(root/'startup.html').read_text(encoding='utf8')
        points,_=json.JSONDecoder().raw_decode(html.split('const d=',1)[1])
        self.assertEqual(points,[[round(v,3),ma] for _,_,v,ma,_ in data])
        with self.assertRaises(ValueError):
            transient_review.decode(lines[0]+b'0')

    def test_range_records(self):
        root=Path(__file__).resolve().parents[1]/'hardware/sessions/2026-12-28'
        for name in ('range-usb','range-usb-repeat','range-off'):
            raw=(root/(name+'.txt')).read_bytes().splitlines()
            self.assertEqual(analyze(raw),json.loads((root/(name+'.json')).read_text()))
            for invalid in (raw[1:],raw[:8]+raw[9:],raw[:-1]+[raw[-1]+b'x']):
                with self.assertRaises(ValueError):
                    analyze(invalid)
        self.assertEqual(summarize((root/'original-off.txt').read_bytes().splitlines())['flags'],
                         {'NEGATIVE_MA':100})

    def test_signed_shunt(self):
        item=decode(b'KD1,2378,237818,0,0,14747,1642,65470,1*DE4B')
        self.assertEqual(item[2],['NEGATIVE_MA'])
        self.assertAlmostEqual(item[3]['indicated_mA'],-6.6)
        self.assertAlmostEqual(item[3]['V'],.82)
        self.assertAlmostEqual(decode(sample())[3]['V'],12.)
    def test_missing_data(self):
        summary=summarize([sample(),b'partial',sample(9,900,stage=3,rc=2)])
        self.assertEqual(summary['frames'],2)
        self.assertEqual(summary['converted'],1)
        self.assertEqual(summary['malformed'],1)
        self.assertEqual(summary['discontinuities'],1)
        self.assertEqual(summary['intervals_outside_90_110_ms'],1)
        self.assertEqual(summary['flags'],{'I2C_3_2':1})
    def test_corrupted_and_not_ready(self):
        with self.assertRaises(ValueError):
            decode(sample().replace(b',500,',b',501,'))
        self.assertIsNone(decode(sample(bus=24000,flags=8))[3])
        self.assertIsNone(decode(sample(bus=24003,flags=16))[3])
    def test_file_lock_retry(self):
        with TemporaryDirectory(dir=Path(__file__).resolve().parent) as folder:
            root=Path(folder)
            save(root,{'test':1})
            real=Path.replace
            attempts=[]
            def replace(src,dst):
                attempts.append(src)
                if len(attempts)==1:
                    raise PermissionError('locked')
                return real(src,dst)
            with patch.object(Path,'replace',replace):
                save(root,{'test':2})
            self.assertEqual(len(attempts),2)
            self.assertEqual(json.loads((root/'result.json').read_text()),{'test':2})
    def test_permanent_lock(self):
        with TemporaryDirectory(dir=Path(__file__).resolve().parent) as folder:
            root=Path(folder)
            save(root,{'test':1})
            with patch.object(Path,'replace',side_effect=PermissionError('locked')),patch('time.sleep'):
                with self.assertRaises(PermissionError):
                    save(root,{'test':2})
            self.assertEqual(json.loads((root/'result.json').read_text()),{'test':1})
            self.assertEqual(json.loads(next(root.glob('*.tmp')).read_text()),{'test':2})

if __name__=='__main__':
    unittest.main()
