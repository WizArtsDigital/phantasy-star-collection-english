"""English save-memory screens, menu buttons and prompts."""
import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from shellfmt import *
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter,binary_dilation
DISC=paths.DISC; OUT=paths.OUT+'shell/'; os.makedirs(OUT,exist_ok=True)
F=os.path.dirname(os.path.abspath(__file__))+'/fonts/'
def font(name,size): return ImageFont.truetype({'b':F+'DejaVuSansCondensed-Bold.ttf','l':F+'LiberationSansNarrow-Bold.ttf','c':F+'Carlito-Bold.ttf','ci':F+'Carlito-BoldItalic.ttf','s':F+'LiberationSerif-Bold.ttf','si':F+'LiberationSerif-BoldItalic.ttf'}[name],size)
def cover(shape,items):
    """antialiased coverage 0..1 for [(x,y,text,font,anchor)]; 1x rendering, so small letters stay crisp"""
    im=Image.new('L',(shape[1],shape[0])); d=ImageDraw.Draw(im)
    for x,y,t,f,a in items: d.text((x,y),t,255,f,anchor=a)
    return np.asarray(im)/255.
def shadowed(rgb,items,fg,sh,off=(1,1),outline=False,thick=False):
    c=cover(rgb.shape[:2],items); s=np.zeros_like(c)
    for dx in range(0 if not outline else -1,off[0]+1):
        for dy in range(0 if not outline else -1,off[1]+1):
            q=np.roll(np.roll(c,dy,0),dx,1); s=np.maximum(s,q)
    rgb=rgb*(1-s[...,None]*.9)+np.array(sh)*s[...,None]*.9
    return rgb*(1-c[...,None])+np.array(fg)*c[...,None]
BAYER=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16-.47
def clean(rgb,box,thr=26,grow=2):
    """remove lettering from a smooth gradient inside box; returns rgb and the mask of touched pixels"""
    x0,y0,x1,y1=box; a=rgb[y0:y1,x0:x1].astype(float); h,w=a.shape[:2]
    Y,X=np.mgrid[-1:1:h*1j,-1:1:w*1j]; B=np.stack([X**i*Y**j for i in range(6) for j in range(6-i)],-1).reshape(-1,21)
    ok=np.ones(h*w,bool); q=a.reshape(-1,3)
    for it in range(25):
        co=np.linalg.lstsq(B[ok],q[ok],rcond=None)[0]; e=abs(q-(B@co).clip(0,255)).max(1); ok=e<max(thr,90-it*6)
    m=binary_dilation(~ok.reshape(h,w),iterations=grow); W=(~m).astype(float)
    fill=np.zeros_like(a); wt=np.zeros((h,w))
    for s in (3,7,16,40):
        g=gaussian_filter(W,s); v=np.stack([gaussian_filter(a[...,c]*W,s) for c in range(3)],-1)/np.maximum(g,1e-6)[...,None]
        k=np.clip(g*6,0,1)*(1-wt); fill+=v*k[...,None]; wt+=k
    fill+=(B@co).reshape(a.shape).clip(0,255)*(1-wt)[...,None]
    a[m]=fill[m]; out=rgb.astype(float).copy(); out[y0:y1,x0:x1]=a
    M=np.zeros(rgb.shape[:2],bool); M[y0:y1,x0:x1]=m; return out,M
def requant(ix,rgb,new,mask,P):
    b=np.tile(BAYER,(ix.shape[0]//4+1,ix.shape[1]//4+1))[:ix.shape[0],:ix.shape[1],None]*6
    ch=mask|(abs(new-rgb).max(2)>3); r=nearest((new+b*mask[...,None]).clip(0,255),P); return np.where(ch,r,ix)
WHITE=(255,255,255); BLACK=(0,16,24)
def main():
    prev={}
    # ================= save-memory screens =================
    d=bytearray(open(DISC+'BU_DATA.BIN','rb').read()); S=chain(d); R=[unpack(d[o:o+n]) for o,n in S]
    big=font('b',14); mid=font('b',11); sm=font('b',10)
    def para(y,lines,f,step,x=160,a='ma'): return [(x,y+i*step,t,f,a) for i,t in enumerate(lines)]
    mm=['To open the Saturn memory','manager, hold L or R and','press the Reset button.']
    scr={0:[(para(44,['The system memory is not','ready to use. It has not','been formatted.'],big,18),WHITE,BLACK),(para(122,mm,big,19),WHITE,BLACK)],
         3:[(para(44,['The cartridge memory is not','ready to use. It has not','been formatted.'],big,18),WHITE,BLACK),(para(122,mm,big,19),WHITE,BLACK)]}
    for k,where in((6,'the cartridge'),(9,'the system memory')):
        purple=(120,70,190)
        scr[k]=[([(160,31,'To save this game you need',mid,'ma'),(100,46,'blocks of free memory.',mid,'la')],WHITE,purple),
                (para(66,['Use the Saturn memory manager to delete',f'other saves or copy them to {where},','then restart the game.'],sm,12),WHITE,BLACK),
                (para(108,['To open the memory manager, hold L or R','and press the Reset button.'],sm,12),WHITE,BLACK),
                (para(138,['You can also play without saving.','To start the game now, press Start.'],sm,12),WHITE,BLACK)]
    scr[12]=[([(160,36,'Choose where to save.',font('b',16),'ma')],WHITE,BLACK)]
    for k,groups in scr.items():
        P=pal(R[k+1]); ix=get_screen(R[k],R[k+2]); rgb=P[ix].astype(float)
        if k!=12: new,M=clean(rgb,(22,30,300,192))
        else:
            new,M=clean(rgb,(22,30,298,100)); 
            for r in range(4):                                  # game names in the table
                y0=108+r*20-2; b=(31,y0+1,147,y0+18); new,m2=clean(new,b,thr=20,grow=2); M|=m2
                groups.append(([(33,y0+9,'PHANTASY STAR',font('ci',13),'lm'),(145,y0+9,['I','II','III','IV'][r],font('si',13),'rm')],WHITE,(20,40,225)))
        prev[f'bu{k}_clean']=new.copy()
        for it,fg,sh in groups: new=shadowed(new,it,fg,sh,(1,1) if k in(6,9) else (1,2) if k!=12 else (1,1))
        q=requant(ix,rgb,new,M,P); t,m=make_screen(q,R[k],R[k+2]); print('BU',k,put(d,S[k],t),put(d,S[k+2],m)); prev[f'bu{k}']=P[q]
    P=pal(R[16]); sp=get_sprites(R[15]); prev['busp0']=[P[a] for _,a in sp]
    def button(a,box,lines,fnt,P,fg,sh,thr=24,lo=1,src=None):
        """replace lettering on a button face. The face is rebuilt column by column from its own clean rows."""
        rgb=P[a].astype(float); x0,y0,x1,y1=box; new=rgb.copy(); face=src(rgb[y0:y1,x0:x1]); new[y0:y1,x0:x1]=face
        new=shadowed(new,lines,fg,sh,(1,1)); ch=np.zeros(a.shape,bool); ch[y0:y1,x0:x1]=True
        return np.where(ch,nearest(new.clip(0,255),P,lo),a)
    flat=lambda r: np.broadcast_to(np.median(r.reshape(-1,3),0),r.shape).copy()
    for i,t in enumerate(['SYSTEM','SYSTEM','CARTRIDGE','CARTRIDGE']):
        on=i%2==0; a=sp[i][1]; box=(6,5,117,22)
        def face(r): 
            m=np.median(r.reshape(-1,3),0); return np.broadcast_to(m,r.shape).copy()
        sp[i][1]=button(a,box,[(61,14,t,font('b',13),'mm')],None,P,(255,255,240) if on else (150,148,120),(150,110,0) if on else (70,68,20),src=face)
    def label(w,h,items,fg,sh):
        rgb=np.zeros((h,w,3)); c=cover((h,w),items); s=np.zeros_like(c)
        for dx in(-1,0,1):
            for dy in(-1,0,1): s=np.maximum(s,np.roll(np.roll(c,dy,0),dx,1))
        out=np.zeros((h,w),'u1'); col=np.array(sh)*(1-c[...,None])+np.array(fg)*c[...,None]; n=nearest(col,P,1); on=(c>.35)|(s>.55); out[on]=n[on]; return out
    f=font('l',12)
    BL,W2=(20,30,220),(200,225,255); YE,DK=(250,225,90),(70,60,20)
    sp[4][1]=label(72,16,[(2,8,'Ready to save',font('l',11),'lm')],W2,BL)
    sp[5][1]=label(96,16,[(2,8,'Save data found',f,'lm')],W2,BL)
    sp[6][1]=label(136,16,[(1,8,'Need',f,'lm'),(62,8,'more blocks' if 0 else 'free blocks',f,'lm')],YE,DK)
    print('BU sprites',put(d,S[15],make_sprites(sp))); prev['busp']=[P[a] for _,a in sp]
    open(OUT+'BU_DATA.BIN','wb').write(d)
    # ================= prompts before a game starts =================
    d=bytearray(open(DISC+'SELECT.BIN','rb').read()); S=chain(d); R=[unpack(d[o:o+n]) for o,n in S]
    sp=get_sprites(R[3]); P=np.stack([(lambda v:((v&31)*255//31,(v>>5&31)*255//31,(v>>10&31)*255//31))(int(x)) for x in np.frombuffer(R[4][2:2+1024],'>u2')])
    PA,PB=P[:256],P[256:512]
    def relabel(a,box,items,P,fg,sh,thr,lo=0,grow=1,off=(1,1)):
        rgb=P[a].astype(float); new,M=clean(rgb,box,thr=thr,grow=grow); prev.setdefault('faces',[]).append(new.copy())
        new=shadowed(new,items,fg,sh,off); ch=abs(new-rgb).max(2)>3; ch|=M
        return np.where(ch,nearest(new.clip(0,255),P,lo),a)
    prev['sel0']=[PB[a] for _,a in sp[4:]]
    bi=lambda n: font('si',n); D1=(40,4,0); HL=(255,190,80)
    p5=sp[5][1]
    p5=relabel(p5,(12,12,92,24),[(52,18,'WALK SPEED',bi(11),'mm')],PB,D1,HL,30)
    p5=relabel(p5,(12,36,92,58),[(52,47,'NORMAL',bi(16),'mm')],PB,(24,0,0),(150,60,10),22)
    p5=relabel(p5,(12,64,92,86),[(52,75,'FAST',bi(16),'mm')],PB,(24,0,0),(150,60,10),22)
    sp[5][1]=p5
    for i,t in((8,'NORMAL'),(9,'FAST')): sp[i][1]=relabel(sp[i][1],(6,6,82,26),[(44,16,t,bi(16),'mm')],PB,D1,(255,200,90),30)
    for i in (4,6,7): sp[i][1][:]=0          # the kana question is skipped, see SELECT.OVR below
    print('SELECT sprites',put(d,S[3],make_sprites(sp))); prev['sel']=[PB[a] for _,a in sp[4:]]
    open(OUT+'SELECT.BIN','wb').write(d)
    # SELECT.OVR: Phantasy Star I goes straight to the game, as IV already does (its hiragana/katakana question is moot in English)
    o=bytearray(open(DISC+'SELECT.OVR','rb').read())
    assert o[0x438:0x452]==bytes.fromhex('88038d3de502490b64a3e0001f014b0be4096103d045400b641f'),o[0x438:0x452].hex()
    o[0x438:0x452]=bytes.fromhex('7001c802893be502490b64a3e0001f014b0be409d145410b640f')
    open(OUT+'SELECT.OVR','wb').write(o)
    # ================= option buttons =================
    d=bytearray(open(DISC+'TITLE.BIN','rb').read()); S=chain(d); R=[unpack(d[o:o+n]) for o,n in S]
    P=pal(R[9]); sp=get_sprites(R[8]); prev['tit0']=[P[a] for _,a in sp[4:]]
    st=np.stack([P[sp[i][1]] for i in range(4,8)]).astype(float); w=st[...,2]*2+st[...,1]      # the four faces differ only in lettering
    ex=np.stack([sp[i][1] for i in range(4,8)]); pick=w.argmax(0)[None]; face=np.take_along_axis(ex,pick,0)[0]
    base=face.copy(); y,x=np.mgrid[:face.shape[0],:face.shape[1]]; inner=(x>7)&(x<87)&(y>4)&(y<27); base[~inner]=ex[0][~inner]
    q=P[base].astype(float); q2,_=clean(q,(8,5,87,27),thr=26,grow=2); bad=(abs(q2-q).max(2)>22); q[bad]=q2[bad]; base=np.where(bad,nearest(q,P,1),base)
    for i,t in((4,'STEREO'),(5,'MONO'),(6,'MOVIE'),(7,'ART')):
        rgb=P[base].astype(float); new=rgb
        for o in((1,1),): new=shadowed(new,[(47,16,t,font('s',18),'mm')],(255,240,70),(140,128,0),o)
        ch=abs(new-rgb).max(2)>6; sp[i][1]=np.where(ch,nearest(new.clip(0,255),P,1),base)
    print('TITLE sprites',put(d,S[8],make_sprites(sp))); prev['tit']=[P[a] for _,a in sp]
    open(OUT+'TITLE.BIN','wb').write(d)
    return prev
if __name__=='__main__': main()
