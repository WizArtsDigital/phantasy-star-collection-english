"""Message-offset tables (dc.w x-GameScript) that live inside code: the recompiled PS3.EXE carries its own copies.
For every such table in the US ROM: predict the JP bytes from the script alignment, find that exact pattern in PS3.EXE
and in the JP image, and write the US offsets there."""
import json,re,struct,os
HERE=os.path.dirname(os.path.abspath(__file__))
# single words, placed by their position next to the tables found by pattern
ONE={('exe',0x1764c):0x7ee4c,('exe',0x19abc):0x8948e,('exe',0x19b58):0x8952a,('img',0x1764c):0x174e0,('img',0x19abc):0x19952,('img',0x19b58):0x199ee}
def tables(US,maxus=0x3f000):
    d=sorted(json.load(open(HERE+'/us_dcw_sites.json')),key=lambda x:x['us']); out=[]
    for x in d:
        if out and x['us']-out[-1][-1]['us']<=8 and x['line']-out[-1][-1]['line']<=6: out[-1].append(x)
        else: out.append([x])
    return out
def run(exe0,img0,exe,img,US,JP,U,J,m,X_US,X_JP,log=print):
    inv={}
    for ji,ui in m.items(): inv.setdefault(U[ui]['off'],[]).append(J[ji]['off'])
    uo={e['off'] for e in U}; rep=[]
    for t in tables(US):
        a,b=t[0]['us'],t[-1]['us']+2; pat=b''; p=a; ok=True; unk=0
        for x in t:
            pat+=re.escape(US[p:x['us']]); g=x['val']+(X_US if x['gs2'] else 0); c=inv.get(g)
            if not c: pat+=b'(..)'; unk+=1
            else: pat+=b'('+b'|'.join(re.escape(struct.pack('>H',v-(X_JP if x['gs2'] else 0)&0xffff)) for v in c)+b')'
            p=x['us']+2
        n=len(t); r=dict(us=a,n=n,line=t[0]['line'],unk=unk)
        for name,src,dst in(('exe',exe0,exe),('img',img0,img)):
            hits=[q for q in re.finditer(pat,src,re.S) if q.start()%2==0]
            r[name]=[q.start() for q in hits]
            hits=[q for q in hits if n>1 or q.start()==ONE.get((name,a))] if a<0x20000 else hits
            if len(hits)==1 and ((n-unk)>=2 or a in{k[1] for k in ONE}):
                q=hits[0]
                for i,x in enumerate(t): dst[q.start(i+1):q.start(i+1)+2]=struct.pack('>H',x['val'])
                r[name+'_done']=1
        rep.append(r)
    return rep
