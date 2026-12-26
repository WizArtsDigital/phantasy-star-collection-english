import sys; from ps1q import *
from PIL import Image,ImageDraw
import numpy as np
def rowimg(rm,label=None,setup=None,mx=5,st='c0'):
    d=[x for x in doors.get(rm,[]) if 0xea00<=x[0]<=0xf100]
    sc,sp=(d[0][1],d[0][2]) if d else (16,1)
    room(rm,sc,sp,st)
    if setup: setup()
    T=[]
    for part in range(mx):
        q('play','/tmp/look/pr.png','4',('.260 ! ' if part==0 else 'A8 .90 ! ')+'A8 .90 ! '*3,n='p')
        im=Image.open('/tmp/look/pr.png'); T+=[im.crop((k*400+100,205,k*400+300,268)).resize((170,54)) for k in range(4)]
        if all((np.asarray(t).max(2)<40).mean()<.45 for t in T[-2:]): break
    r=Image.new('RGB',(172*len(T)+40,62))
    for k,t in enumerate(T): r.paste(t,(40+k*172,0))
    ImageDraw.Draw(r).text((2,10),label or '%02x'%rm,fill=(255,255,0)); return r
def sheet(rows,fn):
    o=Image.new('RGB',(max(r.width for r in rows),62*len(rows)))
    for k,x in enumerate(rows): o.paste(x,(0,62*k))
    o.save(fn)
if __name__=='__main__':
    L=eval(sys.argv[1]); 
    for b in range(0,len(L),26): sheet([rowimg(r) for r in L[b:b+26]],'/tmp/ps1rooms/%s_%03d.png'%(sys.argv[2],b)); print(b,flush=True)
