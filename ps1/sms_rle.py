"""PS1 SMS 4-bit-plane RLE tile codec (LoadTiles4BitRLE)."""
def decode(d, off):
    """returns (vram_bytes, end_offset). Tiles are 32 bytes, 4 planes interleaved per row."""
    planes=[]; p=off
    for pl in range(4):
        out=bytearray()
        while True:
            h=d[p]; p+=1
            if h==0: break
            n=h&0x7f
            if h&0x80: out+=d[p:p+n]; p+=n
            else: out+=bytes([d[p]])*n; p+=1
        planes.append(out)
    n=max(len(x) for x in planes)
    vram=bytearray(n*4)
    for pl in range(4):
        for i,b in enumerate(planes[pl]): vram[i*4+pl]=b
    return bytes(vram), p

def encode(vram):
    """vram: 32*ntiles bytes; returns RLE stream"""
    out=bytearray()
    n=len(vram)//4
    for pl in range(4):
        s=bytes(vram[i*4+pl] for i in range(n))
        i=0
        while i<len(s):
            # run?
            j=i
            while j<len(s) and s[j]==s[i] and j-i<127: j+=1
            if j-i>=3:
                out.append(j-i); out.append(s[i]); i=j; continue
            # literal until a run of >=3 starts
            k=i
            while k<len(s) and k-i<127:
                if k+2<len(s) and s[k]==s[k+1]==s[k+2]: break
                k+=1
            out.append(0x80|(k-i)); out+=s[i:k]; i=k
        out.append(0)
    return bytes(out)

def tiles_png(vram, path, cols=16, scale=3, label0=0):
    from PIL import Image, ImageDraw
    n=len(vram)//32
    rows=(n+cols-1)//cols
    W=cols*(8*scale+20); H=rows*(8*scale+4)
    img=Image.new('RGB',(W,H),(255,255,255)); d=ImageDraw.Draw(img)
    for t in range(n):
        x0=(t%cols)*(8*scale+20)+18; y0=(t//cols)*(8*scale+4)
        d.text((x0-18,y0+6),'%02X'%(label0+t),fill=(0,0,0))
        for r in range(8):
            b0,b1,b2,b3=vram[t*32+r*4:t*32+r*4+4]
            for c in range(8):
                bit=7-c
                v=((b0>>bit)&1)|(((b1>>bit)&1)<<1)|(((b2>>bit)&1)<<2)|(((b3>>bit)&1)<<3)
                g=255-v*17
                d.rectangle([x0+c*scale,y0+r*scale,x0+c*scale+scale-1,y0+r*scale+scale-1],fill=(g,g,255 if v==0 else g))
    img.save(path)
