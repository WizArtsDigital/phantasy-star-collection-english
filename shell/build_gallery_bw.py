#!/usr/bin/env python3
"""Art gallery, black-and-white pages (magazine profiles, the making-of comic, storyboards, enemy sheets) in English.
Runs after build_gallery.py on out/ILL_DATA.*. A picture is a pair of streams: tiles / map; colours 1 (paper) to 31 (ink)."""
import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import sys
import build_gallery as G
from build_gallery import *
OUT=paths.OUT+'shell/'; G.B=bytearray(open(OUT+'ILL_DATA.BIN','rb').read()); G.V=list(struct.unpack('>%dI'%(len(I)//4),open(OUT+'ILL_DATA.IDX','rb').read()))
SIZE=len(G.B); LEV=6; PREV=os.environ.get('PSC_PREVIEW')          # a folder to save page previews in
def bw(k):
    t=unpack(G.stream(k)); m=unpack(G.stream(k+1)); e=np.frombuffer(m[4:],'>u4').reshape(2,56,64)
    E=np.concatenate([e[0],e[1]],1)[:,:80]; A=np.frombuffer(t[2:],'u1'); A=A[:len(A)//64*64].reshape(-1,8,8)
    return t,m,E,cells(A,E).reshape(56,80,8,8).swapaxes(1,2).reshape(448,640).copy()
def fit(text,w,h,top,face,centre,lo=7):
    """largest size at which the wrapped text fits its box"""
    d=ImageDraw.Draw(Image.new('L',(8,8)))
    for s in range(top,lo-1,-1):
        f=F(face,s); lh=s+(1 if s<10 else 2); L=[]; bad=False
        for p in text.split('|'):
            q=wrap(d,p,f,w) if p.strip() else ['']
            L+=[('    ' if p.startswith('    ') and i==0 else '')+v for i,v in enumerate(q)] if q else ['']
        while L and not L[0]: L=L[1:]
        if any(d.textlength(v,font=f)>w for v in L): bad=True
        H=sum(lh if v else lh//2 for v in L)
        if not bad and H<=h: return f,lh,L,H,s
    return None
def paper(r):
    v,n=np.unique(r[r<8],return_counts=True); return int(v[n.argmax()]) if len(v) else 1
def put(ix,box,flags,text,log):
    x0,y0,x1,y1=[int(round(v)) for v in box]; x0,y0=max(0,x0),max(0,y0); x1,y1=min(640,x1),min(448,y1); r=ix[y0:y1,x0:x1]
    fl=flags.split(); f0=''.join(z for z in fl if not z[1:].isdigit()); top=next((int(z[1:]) for z in fl if z[0]=='s' and z[1:].isdigit()),12)
    bg,ink=(31,1) if 'i' in f0 else (paper(r),31)
    if 'k' not in f0: r[:]=bg
    if not text.strip(): return
    face=COMIC if 'm' in f0 else BOLD if 'b' in f0 else SANS; w,h=x1-x0,y1-y0; z=fit(text,w,h,top,face,0)
    for g,lo in((0,7),(3,7),(3,6),(6,6)):                    # small captions may lean a little over the box they replace
        X0,Y0,X1,Y1=max(0,x0-g),max(0,y0-g),min(640,x1+g),min(448,y1+g); z=z or fit(text,X1-X0,Y1-Y0,top if g==0 else 8,face,0,lo)
        if z: break
    if not z: log.append(('DOES NOT FIT',text[:40],w,h)); return
    x0,y0,x1,y1=X0,Y0,X1,Y1; w,h=x1-x0,y1-y0; r=ix[y0:y1,x0:x1]
    f,lh,L,H,s=z; im=Image.new('L',(w,h),0); d=ImageDraw.Draw(im); c='c' in f0; y=(h-H)/2 if c else 0
    for v in L:
        if v: d.text((w/2 if c else 0,y+lh/2),v,255,f,anchor='mm' if c else 'lm')
        y+=lh if v else lh//2
    a=np.round(np.asarray(im)/255*(LEV-1))/(LEV-1); q=np.round(bg+(ink-bg)*a).astype('u1'); r[a>0]=q[a>0]
    log.append((s,text[:24]))
def find(a,p):
    """best place of patch p in picture a (normalised correlation)"""
    w=np.lib.stride_tricks.sliding_window_view(a.astype('f4'),p.shape); q=p.astype('f4')-p.mean(); w=w-w.mean((2,3),keepdims=True)
    m=(w*q).sum((2,3))/np.sqrt(np.maximum((w*w).sum((2,3))*(q*q).sum(),1e-6)); y,x=np.unravel_index(m.argmax(),m.shape); return float(m[y,x]),int(x),int(y)
def footer(ix,tpl):
    """'Consumer R&D No. 1' plate and the form's little headings, the same on every storyboard sheet"""
    for name,(p,text,fl,g) in tpl.items():
        y0=390 if name=='plate' else 0; v,x,y=find(ix[y0:] if y0 else ix[:48],p); y+=y0
        if v>.45: put(ix,(x+g[0],y+g[1],x+p.shape[1]+g[2],y+p.shape[0]+g[3]),fl,text,[])
        else: print('   no',name,round(v,2))
def frame(old):
    """profile pages: the black surround, and the white caption panels beside the scanned page"""
    from scipy import ndimage as N
    k=(old==33)|(old==0); k=np.pad(k,1,constant_values=True); s=N.binary_opening(k,np.ones((4,24)))|N.binary_opening(k,np.ones((24,4)))
    l,_=N.label(s); fr=(l==l[0,0])[1:-1,1:-1]; l,n=N.label(~fr); o=N.find_objects(l); a=[(l[q]==i+1).sum() for i,q in enumerate(o)]
    pg=int(np.argmax(a)) if a else -1; return fr,[q for i,q in enumerate(o) if i!=pg and a[i]>1500 and a[i]>.97*l[q].size]
PROFILES=range(106,131,2)
SHEETS=[330]+list(range(336,344,2))+list(range(346,366,2))+[401,403]
def main():
    pages={}; cur=None
    for l in open(HERE+'/gallery_bw.txt',encoding='utf8'):
        l=l.rstrip('\n')
        if not l or l[0]=='#': continue
        if l[0]=='@': k,ox,oy,s,xo=l[1:].split(); cur=(float(ox),float(oy),float(s),float(xo)); K=int(k); pages.setdefault(K,[]); continue
        a,text=l.split('|',1); a=a.split(' ',1); b=[float(v) for v in a[0].split(',')]; ox,oy,s,xo=cur
        pages[K].append((((b[0]-xo)/s+ox,b[1]/s+oy,(b[2]-xo)/s+ox,b[3]/s+oy),a[1].strip() if len(a)>1 else '',text))
    ref=bw(336)[3]; C=lambda x0,y0,x1,y1:ref[y0:y1,x0:x1].copy()
    tpl={'plate':(C(333,409,424,421),'CONSUMER R&D DEPT. 1','cib s8',(1,1,-1,-1)),'title':(C(187,24,212,31),'TITLE','s7',(0,-1,0,1)),'sec':(C(320,26,328,33),'s','s7',(0,-1,0,1)),'name':(C(364,23,372,37),'by','s7',(-1,2,4,-2))}
    only=[int(v) for v in sys.argv[1:]]; worst=[]
    for k in sorted(set(pages)|set(SHEETS)):
        if only and k not in only: continue
        t,m,E,ix=bw(k); old=ix.copy(); log=[]
        if k in PROFILES:                                   # wipe each caption panel we letter, so no Japanese is left at its edges
            fr,pan=frame(old)
            for q in pan:
                if any(q[0].start<=(y0+y1)/2<q[0].stop and q[1].start<=(x0+x1)/2<q[1].stop and t for (x0,y0,x1,y1),_,t in pages.get(k,[])): ix[q]=1
        for box,fl,text in pages.get(k,[]): put(ix,box,fl,text,log)
        if k in PROFILES: 
            lost=int(((ix>12)&(ix<32)&fr&(ix!=old)).sum()); ix[fr]=old[fr]; print('  panels',[(q[1].start,q[0].start,q[1].stop,q[0].stop) for q in pan],'ink over the surround',lost)
        if k in SHEETS: footer(ix,tpl)
        bad=[l for l in log if l[0]=='DOES NOT FIT']; PREV and Image.fromarray((255-np.minimum(ix,31)*8).astype('u1')).save(PREV+'/%d.png'%k)
        out=[]
        for lev in (31,8,4,2):                              # fewer greys until the streams fit their sectors
            jx=ix
            if lev<31: ch=ix!=old; jx=ix.copy(); q=1+np.round((np.minimum(ix,31)-1)/30*(lev-1))/(lev-1)*30; jx[ch]=q.astype('u1')[ch]
            try: save2(k,t,m,E,old,jx,out); break
            except AssertionError as x: err=x
        else: print(k,'FAILED',err); continue
        assert (bw(k)[3]==jx).all()
        print(k,'greys',lev,out,bad)
    assert len(G.B)==SIZE; open(OUT+'ILL_DATA.BIN','wb').write(G.B); open(OUT+'ILL_DATA.IDX','wb').write(struct.pack('>%dI'%len(G.V),*G.V))
def save2(k,t,m,E,old,new,log):
    """the profile pages keep the palette between tiles and map; here the map comes directly after the tiles"""
    b0,v0=bytes(G.B),list(G.V); V=G.V; r=(V[2*k+2],V[2*k+3])
    # view the pair as a triple: borrow the next slot number for the map
    s4=(V[2*k+4],V[2*k+5]) ; V[2*k+4],V[2*k+5]=r
    try:
        for mode in(0,2,1):
            bb,vv=bytes(G.B),list(V); l=[]
            try: G._save(k,t,m,E,old,new,l,mode); log+=l; V[2*k+2],V[2*k+3]=V[2*k+4],V[2*k+5]; V[2*k+4],V[2*k+5]=s4; return
            except AssertionError as x: G.B[:]=bb; V[:]=vv; err=x
        raise err
    except AssertionError: G.B[:]=b0; V[:]=v0; raise
if __name__=='__main__': main()
