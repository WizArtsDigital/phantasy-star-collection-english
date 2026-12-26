# warp through PS III scenes using the game's own door records; montage
import socket,sys,re
from PIL import Image
def q(*a,n='a'):
    s=socket.socket(socket.AF_UNIX); s.connect('/tmp/rig_%s.sock'%n); f=s.makefile('rw'); f.write(' '.join(a)+'\n'); f.flush(); return f.read().strip()
D='/home/claude/ps3d/dis/'; C={}
for l in open(D+'ps3.constants.asm'):
    m=re.match(r'SceneID_(\w+)\s*=\s*\$?([0-9A-Fa-f]+)',l)
    if m: C[m[1]]=int(m[2],16)
L=open(D+'ps3.asm').read().split('\n'); doors={}
for i in range(63000,70000):
    m=re.match(r'\s*dc\.w\s+SceneID_(\w+)\s*$',L[i])
    if m:
        a=re.findall(r'\$([0-9A-F]+)',L[i+1]); b=re.findall(r'\$([0-9A-F]+)',L[i+2])
        if len(a)==2 and len(b)>=2 and m[1] in C: doors.setdefault(m[1],(C[m[1]],a,b))
if __name__=='__main__':
    names=sys.argv[2].split(',') if sys.argv[2]!='all' else sorted(doors,key=lambda n:doors[n][0])[int(sys.argv[5]):int(sys.argv[6])]
    steps=sys.argv[3]; out=[]
    for n in names:
        i,a,b=doors[n]; q('load','armed'); q('wr','2fd024','%04x'%i); q('wr','2fd04a',a[0].zfill(4)+a[1].zfill(4)+b[2].zfill(2)+b[3].zfill(2)); q('wr','2fd009','00'); q('wr','2fd005','10'); q('play','/tmp/look/s.png','4',steps); out.append(Image.open('/tmp/look/s.png').copy())
    w,h=out[0].size; c=int(sys.argv[4]); o=Image.new('RGB',(w*c,h*-(-len(out)//c)))
    for k,m in enumerate(out): o.paste(m,(k%c*w,k//c*h))
    o.thumbnail((2400,2400)); o.save(sys.argv[1]); print(len(doors),names)
