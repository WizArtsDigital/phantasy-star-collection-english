def nem_dec(data):
    pos=0
    hdr=(data[0]<<8)|data[1]; pos=2
    xor=bool(hdr&0x8000); ntiles=hdr&0x7fff
    # code table
    table={}  # (code,len)->(pal,count)
    pal=0
    while True:
        b=data[pos]; pos+=1
        if b==0xFF: break
        if b&0x80:
            pal=b&0xF; continue
        count=((b>>4)&7)+1; length=b&0xF
        code=data[pos]; pos+=1
        table[(length,code)]=(pal,count)
    # bitstream
    out=bytearray(); bits=0; nb=0
    def getbits(n):
        nonlocal bits,nb,pos
        while nb<n:
            bits=(bits<<8)|data[pos]; pos+=1; nb+=8
        v=(bits>>(nb-n))&((1<<n)-1); nb-=n
        return v
    total=ntiles*64  # nibbles... each tile 32 bytes = 64 nibbles
    nibbles=[]
    while len(nibbles)<total:
        # try code lengths 1..8
        found=False
        for L in range(1,9):
            while nb<L:
                bits=(bits<<8)|data[pos]; pos+=1; nb+=8
            code=(bits>>(nb-L))&((1<<L)-1)
            if (L,code) in table:
                nb-=L; p,c=table[(L,code)]; nibbles.extend([p]*c); found=True; break
        if not found:
            # inline: 6 bits 111111 then 3 bits count-1, 4 bits value
            v=getbits(6)
            assert v==0x3F,(hex(v),len(nibbles))
            c=getbits(3)+1; p=getbits(4); nibbles.extend([p]*c)
    nibbles=nibbles[:total]
    out=bytearray()
    for i in range(0,total,2): out.append((nibbles[i]<<4)|nibbles[i+1])
    if xor:
        # XOR each 32-bit row with previous row within tile? (XOR mode: each long XORed with previous long)
        prev=0
        for i in range(0,len(out),4):
            v=int.from_bytes(out[i:i+4],'big')^prev; out[i:i+4]=v.to_bytes(4,'big'); prev=v
    return bytes(out),ntiles,pos
if __name__=='__main__':
    import sys
    for f in sys.argv[1:]:
        d=open(f,'rb').read(); o,n,p=nem_dec(d); print(f,'tiles',n,'used',p,'of',len(d))
        open(f+'.dec','wb').write(o)
