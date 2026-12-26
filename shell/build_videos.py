import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
#!/usr/bin/env python3
"""English captions on the four Japanese TV commercials (A-D.CPK).
Each caption covers the Japanese line it translates.  Only the key-frame groups that carry a caption are re-encoded;
all other frames, the timing table and the sound are copied unchanged, and the file size stays the same."""
import os,subprocess,sys,tempfile,struct
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from cpk import parse,build
HERE=os.path.dirname(os.path.abspath(__file__)); DISC=paths.DISC
FONT=HERE+'/fonts/DejaVuSansCondensed-Bold.ttf'
# file: (first frame, last frame, y top, y bottom, text, font size)
C={'A':[(173,202,182,203,'For Master System and Mark III - 6,000 yen',14),(203,238,182,203,'For Master System and Mark III',14)],
   'B':[(94,105,108,129,'Let\'s break up this party and pick new members.',12),(106,140,184,206,'6 megabits, with battery-backed saves',14),(167,203,96,128,'PHANTASY STAR II',18),(174,203,187,207,'For the Mega Drive',14)],
   'C':[(27,66,186,207,'Double campaign to celebrate the launch!',14),(67,113,186,207,'Dream prize giveaway!  Speed-clear contest!',14),(114,145,186,207,'See magazines for details.',14),(153,193,140,156,'PHANTASY STAR III',12),(165,193,186,207,'Successors of Time',15)],
   'D':[(419,446,26,46,'"Find the Roots!" campaign now on',14)]}
W,H=320,224
def frames(p):
    r=subprocess.run(['ffmpeg','-v','error','-f','film_cpk','-i',p,'-an','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True).stdout
    return np.frombuffer(r,'u1').reshape(-1,H,W,3)
def caption(a,caps):
    im=Image.fromarray(a); d=ImageDraw.Draw(im)
    for _,_,y0,y1,t,s in caps:
        while 1:
            f=ImageFont.truetype(FONT,s); w=d.textlength(t,font=f)
            if w<=286: break
            s-=1
        b=im.crop((0,y0,W,y1)); x0=0 if y0 in(96,186,187) else int(min(160-w/2-10,20)) ; box=(x0,y0,W-x0,y1)
        im.paste(Image.blend(im.crop(box),Image.new('RGB',(box[2]-box[0],y1-y0),(0,0,0)),.98),box[:2]); d.text((W/2,(y0+y1)/2),t,(255,255,255),f,anchor='mm')
    return np.asarray(im)
def align(x):
    """The Saturn decoder reads longwords: every strip and every chunk inside it must be a multiple of 4 bytes."""
    o=bytearray(x[:12]); p=12
    for _ in range(x[8]<<8|x[9]):
        sid,sl=struct.unpack('>HH',x[p:p+4]); s=bytearray(x[p:p+12]); e=p+sl; p+=12
        while p+4<=e:
            cid,cl=struct.unpack('>HH',x[p:p+4]); c=x[p+4:p+cl]; c+=bytes(-len(c)%4); s+=struct.pack('>HH',cid,len(c)+4)+c; p+=cl
        p=e; s[2:4]=struct.pack('>H',len(s)); o+=s
    return bytes(o)
def encode(fr,q):
    with tempfile.NamedTemporaryFile(suffix='.cpk') as o:
        subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','15','-i','-','-c:v','cinepak','-q:v',str(q),'-g','15','-max_strips','2','-min_strips','2','-f','film_cpk',o.name],input=fr.tobytes(),check=True)
        d=open(o.name,'rb').read()
    _,_,_,e,c=parse(d); out=[]
    for x,(_,_,i1,_) in zip(c,e):
        x=bytearray(align(x)); n=len(x)-8; x[1:4]=bytes([n>>16,n>>8&255,n&255]); out.append((bytes(x),i1>>31))
    return out
if __name__=='__main__':
    os.makedirs(paths.OUT+'shell',exist_ok=True)
    for f,caps in C.items():
        if len(sys.argv)>1 and f not in sys.argv[1:]: continue
        p=DISC+f+'.CPK'; d=open(p,'rb').read(); hl,tab,_,e,ch=parse(d); vi=[i for i,x in enumerate(e) if x[2]!=0xffffffff]; F=frames(p)
        assert len(F)==len(vi),(len(F),len(vi)); key=[n for n,i in enumerate(vi) if not e[i][2]>>31]+[len(vi)]
        groups=[(a,b) for a,b in zip(key,key[1:]) if any(c[0]<b and c[1]>=a for c in caps)]
        runs=[]
        for a,b in groups:
            if runs and runs[-1][1]==a: runs[-1][1]=b
            else: runs.append([a,b])
        dd=bytearray(d); newc=list(ch); tot=[0,0]; mx=max(len(ch[i]) for i in vi)
        for a,b in runs:
            S=np.stack([caption(F[n],[c for c in caps if c[0]<=n<=c[1]]) for n in range(a,b)]); old=sum(len(ch[vi[n]]) for n in range(a,b))
            for q in (1,1.5,2,2.5,3,4,5,6,8,10,14):
                enc=encode(S,q); new=sum(len(x) for x,_ in enc)
                if new<=old and max(len(x) for x,_ in enc)<=mx: break
            else: raise SystemExit('cannot fit')
            assert len(enc)==b-a
            for n,(x,inter) in zip(range(a,b),enc):
                i=vi[n]; newc[i]=x; struct.pack_into('>I',dd,tab+16+16*i+8,(e[i][2]&0x7fffffff)|inter<<31)
            tot[0]+=new; tot[1]+=old; print(f,'frames',a,b,'q',q,new,old,flush=True)
        r=build(bytes(dd),newc); open(paths.OUT+'shell/%s.CPK'%f,'wb').write(r); assert len(r)==len(d)
