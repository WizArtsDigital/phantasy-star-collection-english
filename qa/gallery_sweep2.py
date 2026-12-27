exec(open('gallery_sweep.py').read().split("q('load'")[0])
small={k:v for k,v in small.items() if k[0]=='c' and k!='c0'}
from collections import defaultdict
best=defaultdict(lambda:(999,0,0)); shots={}
def go(tag,N):
    for n in range(1,N+1):
        if n>1: q('play','/tmp/x.png','1','R8 .170',n='p')
        q('shot','/tmp/s.raw',n='p'); d=open('/tmp/s.raw','rb').read(); w,h=struct.unpack('<II',d[:8]); s=np.frombuffer(d[8:],'u1').reshape(h,w,4)[:,:,:3].astype(int)
        if h!=448: print(tag,n,w,h); continue
        x=s[4:330:12,4:636:12]
        for k in small:
            v=np.abs(small[k]-x).mean()
            if v<best[k][0]: D=(np.abs(ref[k]-s).max(2)>45); D[336:,360:]=0; best[k]=(v,tag,n,int(sum(D[a*8:a*8+8,b*8:b*8+8].sum()>3 for a in range(56) for b in range(80)))); shots[k]=s
for tag,nav in (('I',''),('II','R8 .200 '),('III','D8 .200 ')):
    q('play','/tmp/look/m_%s.png'%tag,'1','<menu D8 .60 A8 .260 R8 .60 A8 .400 .200 %sA8 .400 !'%nav,n='p'); go(tag,int(sys.argv[1]))
for k in best: print(k,best[k]); Image.fromarray(shots[k].astype('u1')).save('/tmp/pg/%s.png'%k)
