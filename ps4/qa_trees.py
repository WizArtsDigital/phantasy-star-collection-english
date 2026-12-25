"""Automated QA for the 26 merged dialogue trees.

For every tree and slot, compare the control-code skeleton of the Japanese
message with the English message we encode in its place.  Portrait ids ($F4),
event checks ($FA), event triggers ($F6), name/number inserts ($F2) and so on
must match slot for slot; a mismatch means either the US message was put in
the wrong slot or a control code was mis-tokenised (the "pirth Valley" bug:
tree 18 gives $F4 two arguments, so the second one was swallowed as text).
"""
import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import sys; sys.path.insert(0,_os.path.dirname(_os.path.abspath(__file__)))
from merge import merged, raw_msgs, D
import pairs

def skel(m, f4args):
    pairs.F4ARGS[0]=f4args
    out=[]
    for k,t in pairs.tokens(m):
        if k!='ctl' or t[0] in (0xFC,0xFD): continue
        out.append(t.hex())
    pairs.F4ARGS[0]=1
    return out

def main():
    m=merged(verbose=False)
    bad=0; total=0
    for j in sorted(m):
        jp=raw_msgs(D+f'ja/dialogue {j}.bin')
        f4=2 if j==18 else 1
        for i,jm in enumerate(jp):
            total+=1
            em=m[j][i] if i<len(m[j]) else b''
            sj=skel(jm,f4); se=skel(em,f4)
            if sj!=se:
                bad+=1
                print(f'tree {j:2d} slot {i:#04x}: JP {sj}  EN {se}')
    print(f'{total} slots checked, {bad} control-code mismatches')
    return bad

if __name__=='__main__':
    sys.exit(1 if main() else 0)
