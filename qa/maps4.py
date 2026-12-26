import re,sys
sys.path.insert(0,'/home/claude/emu')
from PIL import Image
import socket
def q(*a,n='a'):
    s=socket.socket(socket.AF_UNIX); s.connect('/tmp/rig_%s.sock'%n); f=s.makefile('rw'); f.write(' '.join(a)+'\n'); f.flush(); return f.read().strip()
D='/home/claude/ps4d/ps4disasm-master/'; C={}
for l in open(D+'ps4.constants.asm',encoding='latin-1'):
    m=re.match(r'MapID_(\w+)\s*=.*;\s*\$([0-9A-F]+)',l)
    if m: C[m[1]]=int(m[2],16)
L=open(D+'ps4.asm',encoding='latin-1').read().split('\n'); T={}
for i in range(180000,len(L)-1):
    m=re.match(r'\s*dc\.w\s+MapID_(\w+)\s*$',L[i])
    if m and m[1] in C:
        b=re.match(r'\s*dc\.b\s+\$([0-9A-F]+), \$([0-9A-F]+), \$([0-9A-F]+), \$([0-9A-F]+)',L[i+1])
        if b: T.setdefault(m[1],[C[m[1]]]+[int(x,16) for x in b.groups()])
def warp(n,st='p4',mul=2):
    i,x,y,f,a=T[n]; q('load',st); q('wr','2fec28','%04x'%i); q('wr','2fec44','%04x%04x%04x%04x'%(f,a,x*mul,y*mul)); q('wr','2fec20','0000'); q('wr','2fef00','0008')
if __name__=='__main__':
    names=sys.argv[2].split(',') if sys.argv[2]!='all' else sorted(T,key=lambda n:T[n][0])[int(sys.argv[5]):int(sys.argv[6])]
    out=[]
    for n in names: warp(n); q('play','/tmp/look/s.png','4',sys.argv[3]); out.append(Image.open('/tmp/look/s.png').copy())
    w,h=out[0].size; c=int(sys.argv[4]); o=Image.new('RGB',(w*c,h*-(-len(out)//c)))
    for k,m in enumerate(out): o.paste(m,(k%c*w,k//c*h))
    o.thumbnail((2400,2400)); o.save(sys.argv[1]); print(len(C),len(T),names)
