import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import sys
def kos_enc(data):
    out=bytearray(); bits=[]; pend=bytearray()
    def push(b):
        nonlocal bits,pend
        bits.append(b)
        if len(bits)==16:
            w=0
            for i,bb in enumerate(bits): w|=bb<<i
            out.append(w&0xff); out.append(w>>8); out.extend(pend); bits=[]; pend=bytearray()
    n=len(data); i=0
    # hash of 3-byte sequences
    from collections import defaultdict
    table=defaultdict(list)
    def find(i):
        best=(0,0)
        if i+2>n: return best
        key=data[i:i+3]
        for j in reversed(table.get(key,[])):
            if i-j>0x2000: break
            l=0
            while i+l<n and l<256 and data[j+l]==data[i+l]: l+=1
            if l>best[0]: best=(l,i-j)
            if l==256: break
        # also length-2 matches within 256
        if best[0]<2:
            for j in range(i-1,max(-1,i-256),-1):
                if i+1<n and data[j]==data[i] and data[j+1]==data[i+1]: return (2,i-j)
        return best
    while i<n:
        l,d=find(i)
        if l>=2:
            if l<=5 and d<=256:
                push(0);push(0); c=l-2; push((c>>1)&1); push(c&1); pend.append((-d)&0xff)
            elif l<=9:
                push(0);push(1); off=(-d)&0x1fff; pend.append(off&0xff); pend.append(((off>>5)&0xf8)|(l-2))
            else:
                push(0);push(1); off=(-d)&0x1fff; pend.append(off&0xff); pend.append((off>>5)&0xf8); pend.append(l-1)
            for k in range(l):
                if i+k+2<n: table[data[i+k:i+k+3]].append(i+k)
            i+=l
        else:
            push(1); pend.append(data[i])
            if i+2<n: table[data[i:i+3]].append(i)
            i+=1
    push(0);push(1); pend.extend(b'\x00\xf0\x00')
    if bits or pend:
        w=0
        for k,bb in enumerate(bits): w|=bb<<k
        out.append(w&0xff); out.append(w>>8); out.extend(pend)
    while len(out)%16: out.append(0)
    return bytes(out)
if __name__=='__main__':
    sys.path.insert(0,_os.path.dirname(_os.path.abspath(__file__)))
    from kos2 import kos_dec
    import glob
    for f in sorted(glob.glob(paths.PS4DIS+'script/ja/*.bin'))[:5]:
        d=open(f,'rb').read(); o,p,t=kos_dec(d,0,70000)
        e=kos_enc(o); o2,p2,t2=kos_dec(e,0,70000)
        print(f.split('/')[-1], len(d), len(e), o==o2, t2)
