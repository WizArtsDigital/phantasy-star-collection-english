import sys
from PIL import Image
def render(data, start, ntiles, cols=64, h=16, out='/tmp/t.png', scale=2):
    tb=h*4  # bytes per tile (4bpp, 8 wide)
    rows=(ntiles+cols-1)//cols
    im=Image.new('L',(cols*8,rows*h),0)
    px=im.load()
    for t in range(ntiles):
        base=start+t*tb
        if base+tb>len(data): break
        tx=(t%cols)*8; ty=(t//cols)*h
        for y in range(h):
            for x in range(4):
                b=data[base+y*4+x]
                px[tx+x*2,ty+y]=(b>>4)*17
                px[tx+x*2+1,ty+y]=(b&15)*17
    im=im.resize((im.width*scale,im.height*scale),Image.NEAREST)
    im.save(out)
if __name__=='__main__':
    d=open(sys.argv[1],'rb').read()
    render(d,int(sys.argv[2],16),int(sys.argv[3]),int(sys.argv[4]) if len(sys.argv)>4 else 64,int(sys.argv[5]) if len(sys.argv)>5 else 16,sys.argv[6] if len(sys.argv)>6 else '/tmp/t.png')
