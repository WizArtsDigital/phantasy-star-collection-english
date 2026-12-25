def kos_dec(data,pos,maxout=1<<20):
    out=bytearray()
    desc=data[pos]|(data[pos+1]<<8); pos+=2; nb=16
    def bit():
        nonlocal desc,nb,pos
        b=desc&1; desc>>=1; nb-=1
        if nb==0:
            desc=data[pos]|(data[pos+1]<<8); pos+=2; nb=16
        return b
    while len(out)<maxout:
        if bit(): out.append(data[pos]); pos+=1; continue
        if bit():
            lo=data[pos]; hi=data[pos+1]; pos+=2
            off=(((hi&0xF8)<<5)|lo)-0x2000; cnt=hi&7
            if cnt==0:
                c=data[pos]; pos+=1
                if c==0: return bytes(out),pos,True
                if c==1: continue
                cnt=c+1
            else: cnt+=1
        else:
            cnt=(bit()<<1); cnt|=bit(); cnt+=2; off=data[pos]-0x100; pos+=1
        if -off>len(out): return bytes(out),pos,False
        for _ in range(cnt): out.append(out[off])
    return bytes(out),pos,False
