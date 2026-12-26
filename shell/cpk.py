"""Sega FILM (.CPK) container: parse and rebuild, leaving the chunk order, timing and audio untouched."""
import struct
def parse(d):
    assert d[:4]==b'FILM'; hl=struct.unpack('>I',d[4:8])[0]; p=16; tab=None
    while p<hl:
        t,l=d[p:p+4],struct.unpack('>I',d[p+4:p+8])[0]
        if t==b'STAB': tab=p
        p+=l
    base,n=struct.unpack('>II',d[tab+8:tab+16]); e=[list(struct.unpack('>4I',d[tab+16+16*i:tab+32+16*i])) for i in range(n)]
    return hl,tab,base,e,[d[hl+o:hl+o+s] for o,s,_,_ in e]
def build(d,chunks):
    hl,tab,base,e,_=parse(d); h=bytearray(d[:hl]); out=bytearray()
    for i,c in enumerate(chunks):
        struct.pack_into('>II',h,tab+16+16*i,len(out),len(c)); out+=c; out+=bytes(-len(out)%4)
    r=bytes(h)+bytes(out); assert len(r)<=len(d),(len(r),len(d)); return r+bytes(len(d)-len(r))
