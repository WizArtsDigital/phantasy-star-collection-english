import sys,struct,numpy as np; sys.path[:0]=['/home/claude/psc/shell','/home/claude/emu']
import build_gallery as G,build_gallery_bw as M
from maps4 import q
from PIL import Image
ref={}
ks=sorted(set(int(l[1:].split()[0]) for l in open('/home/claude/psc/shell/gallery_bw.txt',encoding='utf8') if l[0]=='@')|set(M.SHEETS))
G.B=bytearray(open('/home/claude/psc/shell/out/ILL_DATA.BIN','rb').read()); G.V=list(struct.unpack('>%dI'%(len(G.I)//4),open('/home/claude/psc/shell/out/ILL_DATA.IDX','rb').read()))
for p,k in G.KS.items():
    t,m,P,E,ix=G.load(k); ref['c%d'%k]=P[ix].astype(int)
for k in ks:
    a=M.bw(k)[3].astype(int); g=np.where(a==0,0,255-np.minimum(a-1,31)*8); ref['b%d'%k]=np.stack([g]*3,2)
small={k:v[4:330:12,4:636:12] for k,v in ref.items()}
print(len(ref)); seen={}
import os; os.makedirs('/tmp/pg',exist_ok=True)
q('load','g1',n='p')
for n in range(1,168):
    if n>1: q('play','/tmp/x.png','1','R8 .150',n='p')
    q('shot','/tmp/s.raw',n='p'); d=open('/tmp/s.raw','rb').read(); w,h=struct.unpack('<II',d[:8]); s=np.frombuffer(d[8:],'u1').reshape(h,w,4)[:,:,:3].astype(int)
    if h!=448: print(n,'size',w,h); continue
    b=min(small,key=lambda k:np.abs(small[k]-s[4:330:12,4:636:12]).mean()); v=np.abs(small[b]-s[4:330:12,4:636:12]).mean()
    if v>9: continue
    D=(np.abs(ref[b]-s).max(2)>45); D[336:,360:]=0; c=int(sum(D[y*8:y*8+8,x*8:x*8+8].sum()>3 for y in range(56) for x in range(80)))
    seen[b]=n; print(n,b,round(v,1),'bad cells',c); Image.fromarray(s.astype('u1')).save('/tmp/pg/%03d.png'%n)
print('never matched',sorted(set(ref)-set(seen)))
