"""No hardware needed. Never substitute these synthetic fixtures for a lab run."""
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import csv
import tempfile
import json
from pathlib import Path
import io
import contextlib
import bench


class Check(unittest.TestCase):
    def setUp(self):
        self.w = [2.4]*300+[0.0]*660

    def test_held(self):
        self.assertAlmostEqual(bench.replay(self.w,2.4,240,"Asha")["estimate_Wh"],.4)

    def test_done_without_stop(self):
        self.assertEqual(bench.replay([2.4]*960,2.4,240,"Asha")["estimate_Wh"],0)

    def test_stop_without_done(self):
        self.assertEqual(bench.replay(self.w,2.4)["estimate_Wh"],0)

    def test_early_restart(self):
        self.w[360:] = [2.4]*600
        self.assertAlmostEqual(bench.replay(self.w,2.4,240,"Asha")["estimate_Wh"],.04)

    def test_no_operator(self):
        with self.assertRaises(ValueError):
            bench.replay(self.w,2.4,240," ")

    def test_meter_off(self):
        for line in [b"K,1,1000,0,0,0", b"ERROR", b"K,1,1000,12,-0.5,1", b"K,1,1000,12,0,nan"]:
            with self.assertRaises(ValueError):
                bench.frame(line)

    def test_gaps(self):
        for name in ("SYNTHETIC_gap.csv","SYNTHETIC_short.csv"):
            with self.assertRaises(ValueError):
                bench.parse_csv(Path("examples")/name)

    def test_large_motor(self):
        self.assertAlmostEqual(bench.replay([13000.]*300+[0.]*660,15000,240,"Asha")["estimate_Wh"],2166.666667)

    def usb(self, gap):
        def line():
            i = len(seen)
            seen.append(i)
            w = self.w[i]
            return f"K,{i+int(gap and i>=400)},{i*1000},12,{w/12},{w}\n".encode()
        seen = []
        hit = [False]
        def key():
            hit[0] = True
            return "d"
        with tempfile.TemporaryDirectory() as temp, patch("serial.Serial") as port, \
             patch("time.monotonic",side_effect=lambda:float(len(seen))), \
             patch("msvcrt.kbhit",side_effect=lambda:len(seen)==240 and not hit[0]), \
             patch("msvcrt.getwch",side_effect=key), contextlib.redirect_stdout(io.StringIO()):
            port.return_value.__enter__.return_value.readline.side_effect = line
            return bench.read_serial(SimpleNamespace(port="TEST",rated_w=2.4,by="Asha",probe=False),Path(temp))

    @unittest.skipUnless(__import__("os").name=="nt","Windows USB console")
    def test_mock_usb(self):
        self.assertAlmostEqual(self.usb(False)["estimate_Wh"],.4)

    @unittest.skipUnless(__import__("os").name=="nt","Windows USB console")
    def test_mock_usb_gap(self):
        with self.assertRaises(ValueError):
            self.usb(True)


if __name__ == "__main__":
    unittest.main()
