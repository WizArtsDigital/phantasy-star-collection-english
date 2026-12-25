import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import json,struct,bisect
from collections import Counter,defaultdict
r=json.load(open(paths.OUT+'ps4/strings.json'))
D=paths.DISC
bind=open(D+'PS4/PS4BIND.BIN','rb').read()
idx=open(D+'PS4/PS4BIND.IDX','rb').read()
v=struct.unpack('>%dI'%(len(idx)//4), idx); ents=[(v[i]*2048,v[i+1]) for i in range(0,len(v),2)]
starts=[e[0] for e in ents]
BASES={3:0x25E5F800,456:0x06019000,6:0x002C0000,4:0x25E11000,1:0x06052000,2:0x25E54000,5:0x060C8000,91:0x060CC000}
codefiles={'PS4.EXE':(open(D+'PS4.EXE','rb').read(),0x0601D000)}
for n in list(range(0,3))+list(range(5,78)):
    o,s=ents[n]; codefiles['chunk%d'%n]=(bind[o:o+s],BASES.get(n))
# index all 32-bit values in code files
lits=defaultdict(list)
for name,(d,b) in codefiles.items():
    for i in range(0,len(d)-3,2):
        lits[struct.unpack('>I',d[i:i+4])[0]].append((name,i))
def locate():
    out=[]
    for lab,line,jp,us,kind in r:
        jb=bytes.fromhex(jp); hits=[]
        i=bind.find(jb)
        while i>=0: hits.append(i); i=bind.find(jb,i+1)
        cand=[(h,bisect.bisect_right(starts,h)-1) for h in hits]
        out.append((lab,line,jb,bytes.fromhex(us),cand))
    return out
if __name__=='__main__':
    L=locate()
    # decide chunk per block (line) by majority
    blockchunk={}
    for lab,line,jb,ub,cand in L:
        if len(cand)==1: blockchunk.setdefault(line,Counter())[cand[0][1]]+=1
    stats=Counter()
    for lab,line,jb,ub,cand in L:
        if not cand: stats['notfound']+=1; continue
        pref=blockchunk.get(line,Counter()).most_common(1)
        if len(cand)>1 and pref:
            cand=[c for c in cand if c[1]==pref[0][0]] or cand
        if len(cand)!=1: stats['ambiguous']+=1; print('ambiguous',lab,cand); continue
        off,n=cand[0]; rel=off-ents[n][0]
        base=BASES.get(n)
        refs=lits.get(base+rel,[]) if base else []
        key=('chunk%d'%n, 'fits' if len(ub)<=len(jb) else 'longer', 'ref' if refs else 'noref')
        stats[key]+=1
        if len(ub)>len(jb) and not refs: print('longer-noref',lab,n,hex(rel),len(jb),len(ub))
    for k,vv in sorted(stats.items(),key=str): print(k,vv)
