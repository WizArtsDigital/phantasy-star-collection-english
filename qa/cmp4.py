import sys,threading; import maps4; from maps4 import q,T
from PIL import Image,ImageChops
import numpy as np
steps='.200 ! D16 .40 L16 .40 A12 .60 A12 .60 B12 .40 B12 .60 ! .2 ! .2 !'
def run(name,rig,party):
    i,x,y,f,a=T[name]; q('load','p4',n=rig)
    if party: q('wr','2ff430',party,n=rig) if 0 else None
    for ad,v in EXTRA: q('wr',ad,v,n=rig)
    q('wr','2fec28','%04x'%i,n=rig); q('wr','2fec44','%04x%04x%04x%04x'%(f,a,x*2,y*2),n=rig); q('wr','2fec20','0000',n=rig); q('wr','2fef00','0008',n=rig)
    p='/tmp/look/c_%s.png'%rig; q('play',p,'4',steps,n=rig); return Image.open(p).convert('RGB').copy()
EXTRA=[]
if __name__=='__main__':
    names=sorted(T,key=lambda n:T[n][0])[int(sys.argv[1]):int(sys.argv[2])]
    import json
    if len(sys.argv)>3: EXTRA+=[tuple(p.split('=')) for p in sys.argv[3].split(',')]
    for n in names:
        r={}
        th=[threading.Thread(target=lambda k=k:r.__setitem__(k,run(n,k,None))) for k in 'aj']
        [t.start() for t in th]; [t.join() for t in th]
        w,h=r['a'].size; W=w//4; out=[]
        for k in range(4):
            b=(k*W,0,k*W+W,h); d=np.asarray(ImageChops.difference(r['a'].crop(b),r['j'].crop(b))).max(2)>24
            out.append(int(d.sum()))
        print(n,*out,flush=True)
        if max(out)>60:
            o=Image.new('RGB',(w,h*2)); o.paste(r['a'],(0,0)); o.paste(r['j'],(0,h)); o.save('/tmp/cmp/%s.png'%n)
