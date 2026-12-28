"""Read-only KAAN KD1 sensor capture. No motor commands or savings estimates."""
import argparse
import binascii
import collections
import datetime
import json
from pathlib import Path
import re
import statistics
import time

FLAGS = {1:'NEGATIVE_MA', 2:'HIGH_MA', 4:'HIGH_BUS_V', 8:'NOT_READY',
         16:'OVERFLOW', 32:'CONFIG_MISMATCH', 64:'TIMING'}

def decode(line):
    body, crc = line.strip().rsplit(b'*', 1)
    if not re.fullmatch(b'[A-F0-9]{4}', crc) or binascii.crc_hqx(body, 65535) != int(crc,16):
        raise ValueError('CRC mismatch')
    tag, *fields = body.split(b',')
    if tag != b'KD1' or len(fields) != 8:
        raise ValueError('Expected KD1')
    seq, ms, stage, rc, config, bus, shunt, flags = map(int, fields)
    if (min(seq, ms, rc) < 0 or not 0 <= stage <= 5 or not 0 <= flags <= 127 or
            any(x < -1 or x > 65535 for x in (config, bus, shunt))):
        raise ValueError('Unexpected field')
    issues = [label for bit,label in FLAGS.items() if flags & bit]
    if stage or rc:
        issues.append(f'I2C_{stage}_{rc}')
    if config != 0x399B and 'CONFIG_MISMATCH' not in issues:
        issues.append('CONFIG_MISMATCH')
    values = None
    if not (stage or rc or flags & 24) and config == 0x399B and bus >= 0 and bus & 3 == 2 and shunt >= 0:
        mv = (shunt - 65536 if shunt >= 32768 else shunt) / 100
        values = {'V': (bus >> 3)*.004, 'shunt_mV': mv, 'indicated_mA': mv*10}
    return seq, ms, issues, values

def summarize(lines):
    last = None
    flags = collections.Counter()
    values = []
    seen = bad = gaps = timing = 0
    for line in lines:
        try:
            seq, ms, issues, data = decode(line)
        except ValueError:
            bad += 1
            continue
        seen += 1
        if last:
            gaps += seq != last[0]+1
            timing += not 90 <= ms-last[1] <= 110
        last = seq, ms
        flags.update(issues)
        if data is not None:
            values.append(data)
    stats = {}
    if values:
        for k in values[0]:
            x = [v[k] for v in values]
            stats[k] = dict(min=min(x), mean=round(statistics.mean(x),6), max=max(x))
    return dict(frames=seen, malformed=bad, discontinuities=gaps,
                intervals_outside_90_110_ms=timing, converted=len(values), flags=dict(flags), stats=stats)

def capture(port, count, folder):
    import serial
    from serial.tools.list_ports import comports
    if not any(p.device==port and (p.vid,p.pid)==(0x10C4,0xEA60) for p in comports()):
        raise SystemExit('Expected the CP210x device on the selected port.')
    folder.mkdir(exist_ok=False,parents=True)
    lines = []
    with serial.Serial(port=None,baudrate=115200,timeout=.4) as link, (folder/'frames.txt').open('xb') as raw:
        link.dtr = link.rts = False
        link.port = port
        link.open()
        time.sleep(.35)
        link.reset_input_buffer()
        deadline = time.monotonic()+count/10+6
        first = link.read_until(b'\n',size=200)
        (folder/'opening.bin').write_bytes(first)  # may be partial when joining a stream
        while len(lines)<count and time.monotonic()<deadline:
            line = link.read_until(b'\n',size=200)
            if line:
                lines.append(line)
                raw.write(line)
                if len(lines)%50==0:
                    raw.flush()
                    print('Received',len(lines),'frames',flush=True)
    return summarize(lines)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('port')
    p.add_argument('folder',type=Path)
    p.add_argument('--count',type=int,default=200,choices=range(10,1201),metavar='10..1200')
    args=p.parse_args()
    start=datetime.datetime.now().astimezone().isoformat(timespec='seconds')
    result=dict(started=start, requested=args.count, **capture(args.port,args.count,args.folder))
    text=json.dumps(result,indent=2)
    print(text)
    (args.folder/'summary.json').write_text(text+'\n',encoding='utf8')
    if result['frames']!=args.count or result['discontinuities'] or result['malformed'] or result['converted']!=args.count or result['flags'] or result['intervals_outside_90_110_ms']:
        print('REVIEW required. Diagnostics only. No credit, calibration or power clearance.')
