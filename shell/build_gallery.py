import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
#!/usr/bin/env python3
"""Art gallery (ILL_DATA.BIN/.IDX): the ten character-profile pages and the comic page, relettered in English.
Pictures are triples of streams tiles / palette (514) / map (u16 64,56 then 2 pages of 64x56 u32 entries)."""
import os,struct,sys,json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from shellfmt import is_lz,unpack,nearest,enc,dec,cells
HERE=os.path.dirname(os.path.abspath(__file__)); DISC=paths.DISC
T=[json.loads(l) for l in open(HERE+'/gallery_text.jsonl',encoding='utf8') if l.strip()]
SANS=HERE+'/fonts/DejaVuSansCondensed.ttf'; BOLD=SANS.replace('.ttf','-Bold.ttf'); COMIC=HERE+'/fonts/ComicNeue-Bold.ttf'
F=lambda p,s:ImageFont.truetype(p,s)
I=open(DISC+'ILL_DATA.IDX','rb').read(); V=list(struct.unpack('>%dI'%(len(I)//4),I)); B=bytearray(open(DISC+'ILL_DATA.BIN','rb').read())
KS={0:0,44:192,45:195,46:198,47:201,48:204,49:207,50:210,51:213,62:248,63:251}   # picture number -> first stream
def stream(k): return bytes(B[V[2*k]*2048:V[2*k]*2048+V[2*k+1]])
def palette(x):
    v=np.frombuffer(x[2:],'>u2').astype(int); return np.stack([v&31,v>>5&31,v>>10&31],1)*255//31
def load(k):
    t=unpack(stream(k)); m=unpack(stream(k+2)); P=palette(unpack(stream(k+1))); e=np.frombuffer(m[4:],'>u4').reshape(2,56,64)
    E=np.concatenate([e[0],e[1]],1)[:,:80]; A=np.frombuffer(t[2:],'u1'); A=A[:len(A)//64*64].reshape(-1,8,8)
    return t,m,P,E,cells(A,E).reshape(56,80,8,8).swapaxes(1,2).reshape(448,640).copy()
def save(k,t,m,E,old,new,log):
    global B,V
    for mode in(0,2,1):
        b0,v0=bytes(B),list(V); l=[]
        try: _save(k,t,m,E,old,new,l,mode); log+=l; return
        except AssertionError as x: B[:]=b0; V[:]=v0; err=x
    raise err
def _save(k,t,m,E,old,new,log,mode):
    """keep every untouched tile where it is (some are shown mirrored; a redrawn cell never is); reuse the tiles only the redrawn cells used"""
    ob=old.reshape(56,8,80,8).swapaxes(1,2).reshape(-1,64); nb=new.reshape(56,8,80,8).swapaxes(1,2).reshape(-1,64)
    ch=(ob!=nb).any(1); ent=E.reshape(-1).copy(); num=(ent&0x7fff)//2; A=np.frombuffer(t[2:],'u1').copy(); n=len(A)//64
    full=np.frombuffer(m[4:],'>u4').reshape(2,56,64); other=set(((full[1][:,16:].reshape(-1)&0x7fff)//2).tolist())
    keep=set(num[~ch].tolist())|other; free=[i for i in sorted(set(num[ch].tolist())) if i not in keep]
    have={A[i*64:i*64+64].tobytes():i for i in num[~ch].tolist()}; pool=set(free); todo=[]
    for c in np.where(ch)[0]:                       # a cell keeps its own tile number when it can: the map stays compressible
        q=nb[c].tobytes(); i=int(num[c])
        if (mode==0 or mode==2 and c%80>=43) and q in have: ent[c]=(int(ent[c])&0x3fff8000)|have[q]*2
        elif i in pool: pool.discard(i); A[i*64:i*64+64]=nb[c]; ent[c]=int(ent[c])&0x3fffffff; have.setdefault(q,i)
        elif q in have: ent[c]=(int(ent[c])&0x3fff8000)|have[q]*2
        else: todo.append(c)
    for c in todo:
        q=nb[c].tobytes()
        if q not in have:
            if pool: i=min(pool); pool.discard(i); A[i*64:i*64+64]=nb[c]
            else: i=len(A)//64; A=np.concatenate([A,nb[c]])     # grow: the largest picture on the disc has 2624 tiles
            have[q]=i
        ent[c]=(int(ent[c])&0x3fff8000)|have[q]*2
    for i in pool: A[i*64:i*64+64]=0
    f=full.copy(); g=ent.reshape(56,80); f[0]=g[:,:64]; f[1][:,:16]=g[:,64:]
    for j,raw in((k,HD(t,A)),(k+2,m[:4]+f.tobytes())):
        o,s=V[2*j]*2048,V[2*j+1]; c=enc(raw) if is_lz(stream(j)) else raw; cap=(s+2047)//2048*2048
        if is_lz(stream(j)): assert dec(c)[0]==raw
        assert len(c)<=cap,('stream too long',j,len(c),cap); B[o:o+cap]=c.ljust(cap,b'\0'); V[2*j+1]=max(len(c),s) if len(c)<=s else len(c)
        log.append((j,len(c),s))
def HD(t,A):
    n0=(len(t)-2)//64; h=struct.unpack('>H',t[:2])[0]; assert h in(n0*2,n0),(h,n0); assert len(A)//64<=2600
    return struct.pack('>H',h//n0*(len(A)//64))+A.tobytes()
def blit(ix,P,box,img):
    x0,y0,x1,y1=box; ix[y0:y1,x0:x1]=nearest(np.asarray(img).astype(int),P,1)
def wrap(d,t,f,w):
    out=[]; cur=''
    for word in t.split():
        z=(cur+' '+word).strip()
        if d.textlength(z,font=f)<=w: cur=z
        else: out.append(cur); cur=word
    return out+[cur]
def panel(ix,P,box,blocks,top=15):
    x0,y0,x1,y1=box; w,h=x1-x0,y1-y0
    for s in range(top,9,-1):
        im=Image.new('RGB',(w,h),(255,255,255)); d=ImageDraw.Draw(im); y=6; f,fb=F(SANS,s),F(BOLD,s); lh=s+3
        for b in blocks:
            d.text((9,y),b['name'],(0,0,0),fb); y+=lh+1
            for q in b['facts']: d.text((9,y),q,(0,0,0),f); y+=lh
            y+=5
            for q in wrap(d,b['text'],f,w-17): d.text((9,y),q,(0,0,0),f); y+=lh
            y+=8
        if y-8<=h-3: blit(ix,P,box,im); return s
    raise SystemExit(('text too long',blocks[0]['name'],y,h))
def erase(ix,P,box):
    x0,y0,x1,y1=box; r=ix[y0:y1,x0:x1]; c=P[r].reshape(-1,3); v,n=np.unique(r,return_counts=True); v=v[P[v].sum(1)>560] if (P[v].sum(1)>560).any() else v
    n=[(r==q).sum() for q in v]; ix[y0:y1,x0:x1]=v[int(np.argmax(n))]
def letter(ix,P,a):
    x0,y0,x1,y1=a['box']; 
    if a.get('fill'): c=np.array(a['fill'])
    else: erase(ix,P,a['box']); c=P[ix[y0,x0]]
    im=Image.new('RGB',(x1-x0,y1-y0),tuple(int(v) for v in c)); d=ImageDraw.Draw(im); f=F(COMIC,a['size']); L=a['t'].split('|'); lh=a.get('lh',a['size']); y=(y1-y0-lh*len(L))/2+lh/2
    for q in L: d.text(((x1-x0)/2,y),q,tuple(a.get('ink',(30,30,60))),f,anchor='mm'); y+=lh
    new=np.asarray(im).astype(int); ch=abs(new-c).max(2)>24; r=ix[y0:y1,x0:x1]
    if a.get('fill'): r[:]=nearest(new,P,1)
    else: r[ch]=nearest(new,P,1)[ch]
if __name__=='__main__':
    out=paths.OUT+'shell'; os.makedirs(out,exist_ok=True); prev=[]
    for e in T:
        k=KS[e['pic']]; t,m,P,E,ix=load(k); old=ix.copy(); log=[]
        for b in e.get('erase',[]): erase(ix,P,b)
        base=ix.copy()
        for top in(15,13,12,11):                    # biggest type whose streams still fit their sectors
            ix=base.copy(); s=panel(ix,P,e['box'],e['blocks'],top) if 'blocks' in e else 0
            for a in e.get('letter',[]): letter(ix,P,a)
            try: save(k,t,m,E,old,ix,log); break
            except AssertionError as x: err=x
        else: raise err
        t2,m2,_,_,chk=load(k); assert (chk==ix).all(); print(e['pic'],'font',s,log)
        prev.append(Image.fromarray(P[chk].astype('u1')))
    open(out+'/ILL_DATA.BIN','wb').write(B); open(out+'/ILL_DATA.IDX','wb').write(struct.pack('>%dI'%len(V),*V))
