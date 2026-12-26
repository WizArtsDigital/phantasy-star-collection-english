"""Assemble a test ISO: original files, silent stand-ins for the music (exact sizes), patched files on top."""
import sys,os,struct,glob,zipfile
P='/home/claude/psc/'; D='/mnt/user-data/outputs/PhantasyStarSaturn/disc/'; X='/mnt/user-data/uploads/Desktop/PhantasyStarSaturn/test_build/disc_full/'
SZ=dict(l.split() for l in open('/home/claude/emu/adp_sizes.txt'))
F={}
for r,_,fs in os.walk(D):
    for f in fs: F[os.path.relpath(os.path.join(r,f),D)]=open(os.path.join(r,f),'rb').read()
for n,s in SZ.items(): F[n]=bytes(int(s))
for r,_,fs in os.walk(X):
    for f in fs: F[os.path.relpath(os.path.join(r,f),X)]=open(os.path.join(r,f),'rb').read()
F.pop('_about.txt',None)
if 'orig' not in sys.argv:
    for n,p in {'PS1/PS.COM':'ps1/out/PS.COM','PS1.EXE':'ps1/out/PS1.EXE','PS2.EXE':'out/PS2.EXE','PS2/PS2IMAGE.BIN':'out/PS2IMAGE.BIN','PS3.EXE':'ps3/out/PS3.EXE','PS3/PS3IMAGE.BIN':'ps3/out/PS3IMAGE.BIN','PS4.EXE':'ps4/out/PS4.EXE','PS4/PS4BIND.BIN':'ps4/out/PS4BIND.BIN','PS4/PS4BIND.IDX':'ps4/out/PS4BIND.IDX'}.items(): F[n]=open(P+p,'rb').read()
    for f in os.listdir(P+'shell/out'): F[f]=open(P+'shell/out/'+f,'rb').read()
def dt(): return bytes([98,2,28,0,0,0,36])
def rec(name,lba,size,d):
    n=name if isinstance(name,bytes) else name.encode(); l=33+len(n); l+=l%2
    return (bytes([l,0])+struct.pack('<I',lba)+struct.pack('>I',lba)+struct.pack('<I',size)+struct.pack('>I',size)+dt()+bytes([2 if d else 0,0,0])+struct.pack('<H',1)+struct.pack('>H',1)+bytes([len(n)])+n).ljust(l,b'\0')
dirs=sorted({n.split('/')[0] for n in F if '/' in n}); root=22; dl={d:root+2+i*4 for i,d in enumerate(dirs)}; lba=root+2+4*len(dirs)
order=[n for n in sorted(F)]; loc={}
for n in order: loc[n]=lba; lba+=(len(F[n])+2047)//2048
def mkdir(own,ents,size,par,psz):
    o=bytearray()
    for r in [rec(b'\0',own,size,1),rec(b'\1',par,psz,1)]+[rec(*e) for e in ents]:
        if len(o)%2048+len(r)>2048: o+=bytes(-len(o)%2048)
        o+=r
    assert len(o)<=size; return bytes(o).ljust(size,b'\0')
img=bytearray(lba*2048+150*2048)
def w(l,b): img[l*2048:l*2048+len(b)]=b
R=sorted([(d,dl[d],8192,1) for d in dirs]+[(n+';1',loc[n],len(F[n]),0) for n in F if '/' not in n])
w(root,mkdir(root,R,4096,root,4096))
for d in dirs: w(dl[d],mkdir(dl[d],sorted((n.split('/')[1]+';1',loc[n],len(F[n]),0) for n in F if n.startswith(d+'/')),8192,root,4096))
for n in F: w(loc[n],F[n])
def pt(e): 
    o=b''
    for n,l,p in [(b'\0',root,1)]+[(d.encode(),dl[d],1) for d in dirs]: o+=bytes([len(n),0])+struct.pack(e+'IH',l,p)+n+b'\0'*(len(n)%2)
    return o
both=lambda v:struct.pack('<I',v)+struct.pack('>I',v); b2=lambda v:struct.pack('<H',v)+struct.pack('>H',v)
s=lambda t,n:t.encode().ljust(n); L=len(pt('<')); T=len(img)//2048
pvd=b'\1CD001\1\0'+s('SEGA SEGASATURN',32)+s('PSC',32)+bytes(8)+both(T)+bytes(32)+b2(1)+b2(1)+b2(2048)+both(L)+struct.pack('<II',18,0)+struct.pack('>II',20,0)+rec(b'\0',root,4096,1)+s('PSC',128)+s('SEGA',128)*3+s('',37)*3+(b'1998022800000000'+b'\x24')*4+b'\1\0'
w(16,pvd.ljust(2048,b'\0')); w(17,b'\xffCD001\1'.ljust(2048,b'\0')); w(18,pt('<')); w(20,pt('>'))
ip=zipfile.ZipFile('/home/claude/ssp/v03.ssp').read('ip.bin'); w(0,ip)
open(sys.argv[1],'wb').write(img); print(len(F),'files',len(img)>>20,'MB')
