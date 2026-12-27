"""Client for the headless rig, kept alive as a small server so steps can span shell calls."""
import subprocess,sys,os,struct,socket,threading
from PIL import Image
B=dict(R=0x8000,L=0x4000,D=0x2000,U=0x1000,S=0x800,A=0x400,C=0x200,B=0x100,X=0x40,Y=0x20,Z=0x10,N=0)
class Rig:
    def __init__(s,iso,bup,*x):
        s.raw='/tmp/rig_%s.raw'%os.path.basename(bup); s.p=subprocess.Popen(['/home/claude/emu/rig','/home/claude/emu/ipl.bin',iso,bup,*x],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=open('/tmp/rig.err','w'),text=True,bufsize=1); assert s.p.stdout.readline().strip()=='ready'
    def c(s,x): s.p.stdin.write(x+'\n'); s.p.stdin.flush(); return s.p.stdout.readline().strip()
    def run(s,b,n): return s.c('run %x %d'%(sum(B[k] for k in b),n))
    def shot(s):
        s.c('shot %s'%s.raw); d=open(s.raw,'rb').read(); w,h=struct.unpack('<II',d[:8]); return Image.frombuffer('RGBX',(w,h),d[8:8+w*h*4],'raw','RGBX',0,1).convert('RGB')
    def play(s,script):
        """'A' tap; 'A20' hold 20; '.60' wait 60; '*3A' repeat; '!' screenshot"""
        out=[]
        for t in script.split():
            rep=1
            if t[0]=='*': i=1; 
            if t[0]=='*':
                while t[i].isdigit(): i+=1
                rep=int(t[1:i]); t=t[i:]
            for _ in range(rep):
                if t=='!': out.append(s.shot())
                elif t[0]=='.': s.run('N',int(t[1:]))
                elif t[0]=='[': s.c('rec /tmp/cap/'+t[1:])
                elif t==']': s.c('rec off')
                elif t[0]=='>': s.c('save '+t[1:])
                elif t[0]=='<': r=s.c('load '+t[1:]); assert r=='ok',(t,r)
                else:
                    k=t.rstrip('0123456789'); n=t[len(k):]; s.run(k,int(n) if n else 4); s.run('N',8)
        return out
def sheet(ims,path,cols=4,w=400):
    if not ims: return
    r=[i.resize((w,int(w*.72))) for i in ims]; h=r[0].height; o=Image.new('RGB',(cols*w if len(r)>=cols else len(r)*w,-(-len(r)//cols)*h))
    for n,i in enumerate(r): o.paste(i,(n%cols*w,n//cols*h))
    o.save(path)
if __name__=='__main__':       # server
    name,iso,bup=sys.argv[1:4]; r=Rig(iso,bup,*sys.argv[4:]); sk='/tmp/rig_%s.sock'%name
    if os.path.exists(sk): os.unlink(sk)
    s=socket.socket(socket.AF_UNIX); s.bind(sk); s.listen(4)
    while 1:
        k,_=s.accept(); f=k.makefile('rw'); q=f.readline().rstrip('\n')
        try:
            if q.startswith('play '): _,p,c,scr=q.split(' ',3); a=r.play(scr); sheet(a,p,int(c)); f.write('%d shots\n'%len(a))
            else: f.write(r.c(q)+'\n')
        except Exception as e: f.write('ERR %r\n'%e)
        f.flush(); f.close(); k.close()
