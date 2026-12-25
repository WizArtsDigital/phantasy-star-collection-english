"""Decoder/encoder for the PS4.EXE stream method 1 (LZSS, 4 KB ring, 12-bit absolute ring
position, count = nibble+2).  Header: 01 + 24-bit big-endian output size."""
import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
def dec(data):
    assert data[0]==1
    size=(data[1]<<16)|(data[2]<<8)|data[3]
    ring=bytearray(4096); wp=0; out=bytearray(); i=4
    flags=0; nbits=0
    while len(out)<size:
        if nbits==0:
            flags=data[i]; i+=1; nbits=8
        bit=flags&1; flags>>=1; nbits-=1
        if bit:
            b=data[i]; i+=1
            ring[wp]=b; wp=(wp+1)&0xFFF; out.append(b)
        else:
            b1=data[i]; b2=data[i+1]; i+=2
            cnt=(b1>>4)+2; rp=((b1&15)<<8)|b2
            for _ in range(cnt):
                b=ring[rp]; rp=(rp+1)&0xFFF
                ring[wp]=b; wp=(wp+1)&0xFFF; out.append(b)
                if len(out)>=size: break
    return bytes(out),i
def enc(raw):
    """Greedy LZSS matching the decoder above (ring semantics == plain history for distance<=4096)."""
    n=len(raw); out=bytearray([1,(n>>16)&255,(n>>8)&255,n&255]); outref=[out]
    i=0; items=[]
    # simple hash of 3-byte prefixes -> positions
    from collections import defaultdict
    idx=defaultdict(list)
    def flush(items):
        nonlocal out
        f=0
        for k,(isl,_) in enumerate(items): f|=(isl<<k)
        out.append(f)
        for isl,pay in items: out+=pay
    while i<n:
        best=0; bpos=0
        if i+2<n:
            for p in reversed(idx.get(raw[i:i+3],[])[-64:]):
                if i-p>4096: break
                L=0
                while L<17 and i+L<n and raw[p+L]==raw[i+L]: L+=1
                if L>best: best=L; bpos=p
                if best==17: break
        if best>=3:
            # ring position of source = bpos mod 4096 (write pointer == i mod 4096)
            rp=bpos&0xFFF
            items.append((0,bytes([((best-2)<<4)|(rp>>8), rp&255])))
            for k in range(best):
                if i+k+2<n: idx[raw[i+k:i+k+3]].append(i+k)
            i+=best
        else:
            items.append((1,bytes([raw[i]])))
            if i+2<n: idx[raw[i:i+3]].append(i)
            i+=1
        if len(items)==8: flush(items); items=[]
    if items:
        while len(items)<8: items.append((1,b''))   # padding bits never consumed
        flush(items)
    return bytes(out)
if __name__=='__main__':
    import sys,struct
    sys.path.insert(0,_os.path.dirname(_os.path.abspath(__file__)))
    import locate_strings as LS
    o,s=LS.ents[458]; c=LS.bind[o:o+s]
    d,used=dec(c); print('dec',len(d),'used',used,'of',s)
    lo=open(sys.argv[1],'rb').read()
    print('matches RAM at 0x2C7420:', lo[0xC7420:0xC7420+len(d)]==d)
    e=enc(d); d2,_=dec(e); print('re-enc size',len(e),'roundtrip',d2==d)
