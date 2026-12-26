"""PS III's own flavour of Nemesis (68K routine at $D864): encoder and decoder.
header: u16 tile count, then groups of [0x80|code length, entry...] with entry = (run-1)<<4 | colour, ended by FF.
Codes are assigned in order; 1111 + 3-bit run + 4-bit colour is the inline form."""
import heapq
from collections import Counter

def dec(b,limit=None):
    n=(b[0]<<8|b[1])&0x7FFF; xor=b[0]>>7; p=2; tab=[]; c=b[p]; p+=1
    while c!=0xFF:
        L=c&15; c=b[p]; p+=1
        while c<0x80:
            tab+=[(L,c)]*(1<<(8-L)); c=b[p]; p+=1
    bits=int.from_bytes(b[p:p+n*32+64],'big'); tot=min(n*32+64,len(b)-p)*8; pos=0
    def peek(k): return (bits>>(tot-pos-k))&((1<<k)-1)
    nib=[]
    while len(nib)<n*64:
        v=peek(8)
        if v>=0xF0: pos+=4; e=peek(7); pos+=7
        else: L,e=tab[v]; pos+=L
        nib+=[e&15]*((e>>4)+1)
    o=bytearray(nib[i]<<4|nib[i+1] for i in range(0,n*64,2)); pr=0
    if xor:
        for i in range(0,len(o),4):
            pr^=int.from_bytes(o[i:i+4],'big'); o[i:i+4]=pr.to_bytes(4,'big')
    return bytes(o),p+(pos+7)//8

def _enc(t,xor):
    n=len(t)//32
    if xor:
        o=bytearray(t); pr=0
        for i in range(0,len(t),4):
            v=int.from_bytes(t[i:i+4],'big'); o[i:i+4]=(v^pr).to_bytes(4,'big'); pr=v
        t=bytes(o)
    nib=[x for c in t for x in(c>>4,c&15)]; runs=[]; i=0
    while i<len(nib):
        j=i
        while j<len(nib) and nib[j]==nib[i] and j-i<8: j+=1
        runs.append((j-i-1)<<4|nib[i]); i=j
    f=Counter(runs); best=None
    for k in range(1,len(f)+1):
        syms=[s for s,_ in f.most_common(k)]
        # package-merge, max length 8; the inline prefix takes 1/16 of the code space
        h=[(f[s],i,[s]) for i,s in enumerate(syms)]+[(sum(f[s] for s in f if s not in syms)+1,999,['X'])]
        items=sorted(h,key=lambda x:x[0]); L=Counter(); prev=[]
        for _ in range(8):
            m=sorted(items+[(a[0]+b[0],0,a[2]+b[2]) for a,b in zip(prev[::2],prev[1::2])],key=lambda x:x[0]); prev=m
        for a in prev[:2*len(items)-2]: L.update(a[2])
        if L['X']>4 or (k>1 and 0 in[L[s] for s in syms]): continue
        ls={s:max(1,L[s]) for s in syms}
        if sum(256>>v for v in ls.values())>240: continue
        size=sum(f[s]*(ls[s] if s in ls else 11) for s in f)+8*(k+len(set(ls.values())))
        if best is None or size<best[0]: best=(size,ls)
    ls=best[1]; hd=bytearray([n>>8|(0x80 if xor else 0),n&255]); code={}; c=0
    for L in range(1,9):
        g=sorted(s for s in ls if ls[s]==L)
        if g: hd.append(0x80|L)
        for s in g: hd.append(s); code[s]=(c>>(8-L),L); c+=256>>L
    hd.append(0xFF); v=0; nb=0
    for r in runs:
        x,L=code.get(r,(0xF<<7|r,11)); v=v<<L|x; nb+=L
    pad=-nb%8; return bytes(hd)+(v<<pad).to_bytes((nb+pad)//8,'big')+b'\0\0'
def enc(t): return min((_enc(t,x) for x in(0,1)),key=len)
