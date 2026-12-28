"""USB-only KD2 analysis. Keep the original signs, readbacks and firmware flags."""
import binascii
import collections
import re
import statistics
from pathlib import Path

def analyze(lines):
    groups=collections.defaultdict(list)
    last=None
    for line in lines:
        body,crc=line.strip().rsplit(b'*',1)
        if not re.fullmatch(b'[A-F0-9]{4}',crc) or int(crc,16)!=binascii.crc_hqx(body,65535):
            raise ValueError('Bad CRC')
        tag,*fields=body.split(b',')
        if tag!=b'KD2':
            raise ValueError('Not KD2')
        seq,ms,stage,rc,cfg,bus,raw,flags=map(int,fields)
        if last and (seq!=last[0]+1 or not 90<=ms-last[1]<=110):
            raise ValueError('Sequence or timing')
        last=seq,ms
        expected=(0x21eb if seq&4 else 0x219b) | ((seq&3)<<11)
        if stage or rc or cfg!=expected or not 0<=bus<=65535 or bus&3!=2 or not 0<=raw<=65535:
            raise ValueError('Bad conversion or configuration')
        count=raw if raw<32768 else raw-65536
        if flags!=((count < -50) | ((count > 10000)<<1) | (((bus>>3)>3300)<<2)):
            raise ValueError('Inconsistent flags or missed deadline')
        groups[cfg].append((count,(bus>>3)*.004,flags))
    if len(groups)!=8 or len(set(map(len,groups.values())))!=1:
        raise ValueError('Need complete sets of eight conversions')
    rows=[]
    for cfg,pts in sorted(groups.items()):
        x,v,mask=zip(*pts)
        rows.append(dict(config=hex(cfg),range_mV=40<<((cfg>>11)&3),
            averages=32 if cfg&0x40 else 1,n=len(x),mean_V=round(statistics.mean(v),6),
            mean_mA=round(statistics.mean(x)/10,5),sd_mA=round(statistics.pstdev(x)/10,5),
            min_mA=min(x)/10,max_mA=max(x)/10,flagged=sum(m!=0 for m in mask)))
    return rows

if __name__=='__main__':
    import sys
    for row in analyze(Path(sys.argv[1]).read_bytes().splitlines()):
        print(row)
