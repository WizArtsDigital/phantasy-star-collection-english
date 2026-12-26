import sys,struct; from maps4 import q as Q
from PIL import Image
d=open('/home/claude/psc/us/ps2_us.md','rb').read()
def q(*a): return Q(*a,n='t')
W={};B={}
N=0
for m in range(200):
    a=0x27c0a+20*m
    if a>=0x28546: break
    p=struct.unpack('>I',d[a+14:a+18])[0]&0xffffff; N=m+1
    if not 0x20000<p<0xC0000: continue
    for k in range(200):
        r=d[p+6*k:p+6*k+6]
        if r[0]==0xff: break
        if r[2]==0: W.setdefault(r[3],(r[4],r[5]))
        else: B.setdefault((r[2],r[3],r[4],r[5]),(m,r[0],r[1]))
for i in range(0,(0x28600-0x28546)//3):
    r=d[0x28546+3*i:0x28549+3*i]; W.setdefault(r[0],(r[1],r[2]))
def warp(m,st='m0',y=None,x=None):
    if y is None: y,x=W[m]
    q('load',st); q('wr','2fc640','%04x%04x%04x'%(m,y*16,x*16)); q('wr','2ff734','ffff')
def bld(t,b1,b2,b3,st='m0'):
    q('load',st); q('wr','2ff760','%04x%04x%04x%04x'%(t,b1,b2,b3)); q('wr','2ff600','10')
def sweep(fn,items,steps,cols,n=4):
    out=[]
    for it in items:
        if isinstance(it,tuple): bld(*it)
        else: warp(it)
        q('play','/tmp/look/ts.png',str(n),steps); im=Image.open('/tmp/look/ts.png').convert('RGB'); out.append(im.resize((im.width//2,im.height//2)))
    w,h=out[0].size; o=Image.new('RGB',(w*cols,h*-(-len(out)//cols)))
    for k,i in enumerate(out): o.paste(i,(k%cols*w,k//cols*h))
    o.save(fn)
if __name__=='__main__':
    print(N,len(W),sorted(W)); print(len(B),sorted(B))
