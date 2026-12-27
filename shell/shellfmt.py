"""Formats used by the collection's own menus (SELECT/TITLE/BU_DATA/MOVIE/ART.BIN) and the gallery (ILL_DATA).
A file is a chain of [u32 length][data], 4-aligned. Data starting 01 + u24 size is LZSS (same as PS4.EXE method 1).
tiles:   u16 count*2, then 8x8 8bpp tiles.  map: u16 w,h then u32 entries (tile*2).  palette: 2 bytes, 256 BGR555.
sprites: u16 n, then n * (u16 flags, u16 w, u16 h, pixels; 8bpp if flags & 0x400 else 4bpp)."""
import struct, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'ps4'))
from lzss1 import dec, enc
import numpy as np
def is_lz(x):
    z=x[1]<<16|x[2]<<8|x[3]; return x[0]==1 and len(x) not in (36,514,516) and len(x)*.85<z<len(x)*40
def unpack(x): return dec(x)[0] if is_lz(x) else bytes(x)
def chain(d):
    out=[];p=0
    while p<len(d)-8:
        n=struct.unpack('>I',d[p:p+4])[0]
        if not 0<n<=len(d)-p-4: break
        out.append((p+4,n)); p+=4+n; p=(p+3)&~3
    return out
def put(buf,slot,raw):
    """Write raw back into a slot without moving anything else."""
    o,n=slot; lz=is_lz(buf[o:o+n]); c=enc(raw) if lz else raw
    if lz: assert dec(c)[0]==raw
    assert len(c)<=n,('does not fit',len(c),n)
    buf[o:o+len(c)]=c            # leftover bytes stay; the decoder stops at the output size
    return len(c),n
def pal(x):
    v=np.frombuffer(x[2:514],'>u2').astype(int); return np.stack([(v&31),(v>>5&31),(v>>10&31)],1)*255//31
def cells(T,E):
    """the 8x8 cells a map shows: entry bits 0-14 tile*2, bit 30 mirrors left-right, bit 31 upside down"""
    E=np.asarray(E).astype('u4').reshape(-1); c=T[(E&0x7fff)//2].copy(); h=(E>>30&1)>0; v=E>>31>0
    c[h]=c[h][:,:,::-1]; c[v]=c[v][:,::-1]; return c
def get_screen(t,m):
    w,h=struct.unpack('>HH',m[:4]); e=np.frombuffer(m[4:4+4*w*h],'>u4')
    T=np.frombuffer(t[2:],'u1'); T=T[:len(T)//64*64].reshape(-1,8,8)
    return cells(T,e).reshape(h,w,8,8).swapaxes(1,2).reshape(h*8,w*8).copy()
def make_screen(ix,t0,m0):
    """index image -> (tiles, map) with the original stream sizes"""
    h,w=ix.shape[0]//8,ix.shape[1]//8; b=ix.reshape(h,8,w,8).swapaxes(1,2).reshape(-1,64)
    seen={};tiles=[];ent=[]
    for q in b:
        k=q.tobytes()
        if k not in seen: seen[k]=len(tiles); tiles.append(k)
        ent.append(seen[k]*2)
    cap=(len(t0)-2)//64; assert len(tiles)<=cap,(len(tiles),cap)
    t=t0[:2]+b''.join(tiles); t+=bytes(len(t0)-len(t)); return t,m0[:4]+struct.pack('>%dI'%len(ent),*ent)
def get_sprites(x):
    n=struct.unpack('>H',x[:2])[0];p=2;out=[]
    for _ in range(n):
        f,w,h=struct.unpack('>HHH',x[p:p+6]);p+=6; assert f&0x400
        out.append([f,np.frombuffer(x[p:p+w*h],'u1').reshape(h,w).copy()]);p+=w*h
    return out
def make_sprites(l): return struct.pack('>H',len(l))+b''.join(struct.pack('>HHH',f,a.shape[1],a.shape[0])+a.tobytes() for f,a in l)
def nearest(rgb,P,lo=0):
    d=((rgb.reshape(-1,1,3).astype(int)-P[None,lo:].astype(int))**2*np.array([3,6,2])).sum(2); return (d.argmin(1)+lo).reshape(rgb.shape[:-1]).astype('u1')
