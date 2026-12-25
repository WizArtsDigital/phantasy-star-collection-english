"""Align JP and US GameScript entries. Anchors come from the reference sites (sites.json); the gaps
between anchors are aligned by order, falling back to header-byte matching when the counts differ."""
import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import json, struct, difflib, collections
from refs import US, JP, GS_US, GS_JP
US_END=0x30C70   # US: start of the self-relative "transmission" table
JP_END=0x30E14   # JP: same table

def parse(d, base, end):
    ents=[]; i=base
    while i<end:
        alt=struct.unpack('>H',d[i:i+2])[0]; chk=d[i+2]; st=d[i+3]
        k=d.find(b'\xfc',i+4)
        ents.append(dict(off=i-base,alt=alt,chk=chk,st=st,txt=d[i+4:k],raw=d[i:k+1]))
        i=k+1
        if (i-base)%2: i+=1
    return ents

def anchors():
    sites=json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'sites.json')))
    pairs=collections.defaultdict(collections.Counter)
    for s in sites:
        if s.get('jval') is None or s['kind']!='gs': continue
        pairs[s['val']][s['jval']]+=1
    return pairs

def align():
    U=parse(US,GS_US,US_END); J=parse(JP,GS_JP,JP_END)
    uidx={e['off']:i for i,e in enumerate(U)}; jidx={e['off']:i for i,e in enumerate(J)}
    pairs=anchors()
    anc=[]
    for uo,c in pairs.items():
        jo,n=c.most_common(1)[0]
        if uo in uidx and jo in jidx: anc.append((jidx[jo],uidx[uo]))
    anc=sorted(set(anc))
    # longest strictly increasing subsequence on the US index -> consistent anchor chain
    import bisect
    tails=[]; prev=[-1]*len(anc); idx=[]
    for i,(a,b) in enumerate(anc):
        k=bisect.bisect_left([anc[t][1] for t in idx],b)
        if k==len(idx): idx.append(i)
        else: idx[k]=i
        prev[i]=idx[k-1] if k>0 else -1
    mono=[]; i=idx[-1] if idx else -1
    while i>=0: mono.append(anc[i]); i=prev[i]
    mono.reverse()
    mapping={}
    segs=[(-1,-1)]+mono+[(len(J),len(U))]
    report=[]
    for (a0,b0),(a1,b1) in zip(segs,segs[1:]):
        if a0>=0: mapping[a0]=b0
        js=list(range(a0+1,a1)); ustart=b0+1; uend=b1
        usl=list(range(ustart,uend))
        if len(js)==len(usl):
            for a,b in zip(js,usl): mapping[a]=b
        else:
            sm=difflib.SequenceMatcher(a=[(J[i]['chk'],J[i]['st']) for i in js],b=[(U[i]['chk'],U[i]['st']) for i in usl],autojunk=False)
            for tag,i1,i2,j1,j2 in sm.get_opcodes():
                if tag=='equal' or (tag=='replace' and i2-i1==j2-j1):
                    for a,b in zip(js[i1:i2],usl[j1:j2]): mapping[a]=b
                else:
                    report.append((tag,[hex(J[i]['off']) for i in js[i1:i2]],[(hex(U[i]['off']),U[i]['txt'][:24]) for i in usl[j1:j2]]))
    return J,U,mapping,mono,report

if __name__=='__main__':
    J,U,m,anc,rep=align()
    print(len(J),'JP entries',len(U),'US entries',len(anc),'anchors',len(m),'mapped')
    for r in rep: print(r)
    unm=[i for i in range(len(J)) if i not in m]
    print('unmapped JP entries',len(unm),[hex(J[i]['off']) for i in unm][:40])
    used=set(m.values()); print('unused US entries',[(hex(U[i]['off']),U[i]['txt'][:30]) for i in range(len(U)) if i not in used])
