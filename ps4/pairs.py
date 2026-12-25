import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import sys; sys.path.insert(0,_os.path.dirname(_os.path.abspath(__file__)))
from merge import merged
from collections import Counter
ARGS={0xF2:1,0xF4:1,0xF5:2,0xF6:2,0xF9:1,0xFA:2}
F4ARGS=[1]   # the TALK tree (JP 18 = US 31+32) gives $F4 two arguments (portrait, side)
def tokens(m):
    """yield ('ctl',bytes) or ('run',bytes of printable codes)"""
    i=0; run=bytearray()
    while i<len(m):
        b=m[i]
        if b>=0xF0:
            if run: yield ('run',bytes(run)); run=bytearray()
            n=ARGS.get(b,0)
            if b==0xF4: n=F4ARGS[0]
            if b==0xF2:
                sub=m[i+1]; n=1+(2 if sub==0 else 1 if sub in (3,4,0xB) else 0)
            yield ('ctl',m[i:i+1+n]); i+=1+n
        else:
            run.append(b); i+=1
    if run: yield ('run',bytes(run))
def pair_run(r):
    ps=[]
    for k in range(0,len(r),2):
        a=r[k]; b=r[k+1] if k+1<len(r) else 0
        ps.append((a,b))
    return ps
if __name__=='__main__':
    m=merged()
    cnt=Counter(); total=0; ctl=Counter()
    for j,msgs in m.items():
        for msg in msgs:
            for kind,t in tokens(msg):
                if kind=='run':
                    for p in pair_run(t): cnt[p]+=1; total+=1
                else: ctl[t[0]]+=1
    print('distinct pairs',len(cnt),'total pairs',total)
    print('controls',{hex(k):v for k,v in ctl.items()})
    # coverage by top-N
    acc=0
    for n,(p,c) in enumerate(cnt.most_common()):
        acc+=c
        if n+1 in (100,210,500,1000,1458): print('top',n+1,'cover %.3f'%(acc/total))
    print(cnt.most_common(30))
    # how many pairs would overflow 1458
    print('pairs beyond 1458:',sum(c for p,c in cnt.most_common()[1458:]))

def titlecase_codes(b):
    """US dialogue-charset bytes: UPPERCASE words -> Title Case (A-Z = 1..26, a-z = 27..52)."""
    # only all-uppercase text (name tables) is title-cased; mixed-case text such as the item
    # descriptions ("Restores 20 HP") is left alone so HP/TP/ATK keep their capitals.
    if any(27<=c<=52 for c in b): return bytes(b)
    out=bytearray(); start=True
    for c in b:
        if 1<=c<=26:
            out.append(c if start else c+26); start=False
        elif 27<=c<=52:
            out.append(c); start=False
        else:
            out.append(c); start = c in (0,0x3C,0xFC,0xFD,0xFF,0x36,0x3D,0x3E) or c>=0xF0  # space, hyphen, newline/page/end, quotes
    return bytes(out)
