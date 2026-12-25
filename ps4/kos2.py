def kos_dec(data,pos,maxout=1<<20,fulladd=2,inladd=2,longadd=1,eager=True):
    out=bytearray()
    desc=data[pos]|(data[pos+1]<<8); pos+=2; nb=16
    def bit():
        nonlocal desc,nb,pos
        if not eager and nb==0:
            desc=data[pos]|(data[pos+1]<<8); pos+=2; nb=16
        b=desc&1; desc>>=1; nb-=1
        if eager and nb==0:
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
                cnt=c+longadd
            else: cnt+=fulladd
        else:
            cnt=(bit()<<1); cnt|=bit(); cnt+=inladd; off=data[pos]-0x100; pos+=1
        if -off>len(out): return bytes(out),pos,False
        for _ in range(cnt): out.append(out[off])
    return bytes(out),pos,False
tbl={0:' ',0xfc:'\\n',0xfd:'<FD>',0xff:'<END>\n',0x35:'!',0x3b:'.',0x3a:',',0x36:"'",0x37:'?',0x38:'-',0x39:'"'}
def dec(o):
    s='';i=0
    while i<len(o):
        b=o[i]
        if b==0xfa: s+='<FA %02x %02x>'%(o[i+1],o[i+2]); i+=3; continue
        if 1<=b<=0x1a: s+=chr(64+b)
        elif 0x1b<=b<=0x34: s+=chr(96+b-0x1a)
        elif b in tbl: s+=tbl[b]
        else: s+='<%02x>'%b
        i+=1
    return s
