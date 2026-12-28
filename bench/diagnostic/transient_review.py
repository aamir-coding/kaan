"""FAN1 KD3. Interprets raw 100 Hz diagnostic data. No control or ledger input."""
import binascii
from collections import Counter
import statistics
import re

def decode(line):
    body,crc=line.strip().rsplit(b'*',1)
    if not re.fullmatch(b'[A-F0-9]{4}',crc) or int(crc,16)!=binascii.crc_hqx(body,65535):
        raise ValueError('Bad CRC')
    tag,*fields=body.split(b',')
    if tag!=b'KD3':
        raise ValueError('Expected KD3')
    seq,ms,stage,rc,cfg,bus,raw,flags=map(int,fields)
    if stage or rc or cfg!=0x299b or not 0<=bus<=65535 or bus&3!=2 or not 0<=raw<=65535:
        raise ValueError('Bad conversion or configuration')
    count=raw if raw<32768 else raw-65536
    if flags&~64!=((count < -50) | ((count >= 7500)<<1) | (((bus>>3)>3300)<<2)):
        raise ValueError('Unexpected flags')
    return seq,ms,(bus>>3)*.004,count/10,flags

def summarize(data):
    if not data:raise ValueError('No readings')
    _,_,v,i,flags=zip(*data)
    return dict(n=len(data),timing=sum(b[0]!=a[0]+1 or not 8<=b[1]-a[1]<=12 for a,b in zip(data,data[1:])),
                flags=dict(Counter(str(f) for f in flags if f)),low=sum(x<10.8 for x in v),
                V=[min(v),round(statistics.mean(v),6),max(v)],mA=[min(i),round(statistics.mean(i),6),max(i)])

if __name__=='__main__':
    import sys
    from pathlib import Path
    data=[decode(x) for x in Path(sys.argv[1]).read_bytes().splitlines()]
    print(summarize(data))
