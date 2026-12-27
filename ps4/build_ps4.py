import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import sys, struct, hashlib, os, re
sys.path.insert(0,_os.path.dirname(_os.path.abspath(__file__)))
from merge import merged, raw_msgs
from pairs import tokens, pair_run
from kosenc import kos_enc
from kos2 import kos_dec
from collections import Counter
DIS=paths.PS4DIS
DISC=paths.DISC
OUT=paths.OUT+'ps4/'
os.makedirs(OUT,exist_ok=True)
NSINGLE=210; NKANJI=1248
JPFONT_OFF=0xa9b80; KANJI_OFF=0xba490

m=merged()
# fix conflicts: prefer non-space message (handled: cands[0] - ensure non-blank first)
import json as _json
from pairs import titlecase_codes
def dia_bytes(x):
    ub=bytes.fromhex(x[3])
    return ub if x[0].startswith('TitleText') else titlecase_codes(ub)
DIA_STRINGS=[dia_bytes(x) for x in _json.load(open(paths.OUT+'ps4/strings.json')) if x[4]=='dia']
# staff names in the ending: JP bytes (to find them) and US names, straight from the disassembly source
def credit_names():
    A=open(DIS+'ps4.asm',encoding='latin1').read().split('\n'); at=[i for i,l in enumerate(A) if l.startswith('CreditTextNames:')]; r=[]
    for i in at:
        b=bytearray(); i+=1
        while not A[i].strip().startswith(('even','charset')):
            for q,h in re.findall(r'"([^"]*)"|\$([0-9A-F]{2})\b',A[i]): b+=us_text(q) if q else bytes([int(h,16)])
            i+=1
        r.append(bytes(b))
    return r
from strings_patch import us_text
CRED_JP,CRED_US=credit_names(); assert CRED_JP.count(b'\xff')==CRED_US.count(b'\xff'),(CRED_JP.count(b'\xff'),CRED_US.count(b'\xff'))
DIA_STRINGS+=CRED_US.split(b'\xff')[:-1]
import tail2
(TAIL_ORDER,TAIL_JP),(_,TAIL_US)=tail2.load()
TAIL_MSGS=[x for k in TAIL_ORDER for x in TAIL_US[k].rstrip(b'\x00').split(b'\xff') if x]
cnt=Counter()
for msg in TAIL_MSGS:
    for kind,t in tokens(msg):
        if kind=='run':
            for p in pair_run(t): cnt[p]+=1
for msg in DIA_STRINGS:
    for kind,t in tokens(msg):
        if kind=='run':
            for p in pair_run(t): cnt[p]+=1
import pairs as _pairs
for j,msgs in m.items():
    _pairs.F4ARGS[0]=2 if j==18 else 1
    for msg in msgs:
        for kind,t in tokens(msg):
            if kind=='run':
                for p in pair_run(t): cnt[p]+=1
_pairs.F4ARGS[0]=1
ranked=[p for p,c in cnt.most_common()]
assert len(ranked)<=NSINGLE+NKANJI, len(ranked)
# The JP code tests three yes/no messages by their LAST text byte (0xAB = JP '!'):
# Event_ChazHouse (tree 6 msg 0x31), Event_PenguinOwner (tree 10 msg 0x12), Event_PayingGirlsBail (tree 6 msg 0x51).
# Make sure their final pair encodes to a byte sequence ending in 0xAB: single code 0xAB = ('!',' '),
# and kanji indices 0x0AB/0x1AB/0x2AB (codes E0AB/E1AB/E2AB) for any (x,'!') final pair.
def swap_to(p, pos):
    i=ranked.index(p); ranked[i],ranked[pos]=ranked[pos],ranked[i]
swap_to((0x3A,0),0xAB)
# Runtime-inserted numbers (inn price, shop sell price) come from DecimalVRAMOffset3 in the
# resident code: one byte per digit, JP dialogue-font codes 0x51..0x5A.  Reserve those ten
# 1-byte codes for (' ', digit) glyphs so "20 meseta" renders as " 2 0 meseta" instead of garbage.
for d in range(10):
    p=(0,0x40+d)
    if p not in ranked: ranked.append(p)
    swap_to(p,0x51+d)
BANG_MSGS=[(6,0x31),(10,0x12),(6,0x51)]
# Kanji glyph indices whose low code byte would be F0..FF are never used: the game counts messages by
# scanning for raw $FF bytes (GetDialogueByID, and $FA jumps are RELATIVE skips of $FF terminators), and
# other loops stop on $FC/$FD/$FE, so a 2-byte code like E0FF would split a message in two.  The JP kanji
# table never uses those low bytes either.
KIDX=[k for k in range(NKANJI) if (k&0xff)<0xF0]
assert len(ranked)<=NSINGLE+len(KIDX), len(ranked)
bang_slots=[NSINGLE+KIDX.index(0x0AB),NSINGLE+KIDX.index(0x1AB),NSINGLE+KIDX.index(0x2AB)]
for j,i in BANG_MSGS:
    runs=[t for k,t in tokens(m[j][i]) if k=='run']
    last=pair_run(runs[-1])[-1]
    if last[1]!=0x3A and last!=(0x3A,0):
        print('bang message',j,hex(i),'does not end with ! in the US either; left alone'); continue
    if last!=(0x3A,0):
        pos=ranked.index(last)
        if pos not in bang_slots:
            tgt=[b for b in bang_slots if ranked[b] not in [pair_run([t for k,t in tokens(m[a][b2]) if k=='run'][-1])[-1] for a,b2 in BANG_MSGS]][0]
            swap_to(last,tgt)
    print('bang message',j,hex(i),'final pair',last,'code index',ranked.index(last))
code={}
for i,p in enumerate(ranked):
    if i<NSINGLE: code[p]=bytes([i])
    else:
        k=KIDX[i-NSINGLE]; code[p]=bytes([0xE0|(k>>8), k&0xff])
assert all(c[-1]<0xF0 for c in code.values()), 'pair code with control-range byte'
# fonts
usf=open(DIS+'graphics/font/Dialogue Font.bin','rb').read()
def glyph(c):
    return usf[c*16:c*16+16] if c*16+16<=len(usf) else bytes(16)
def pairglyph(a,b):
    ga,gb=glyph(a),glyph(b)
    return ga[:8]+gb[:8]+ga[8:]+gb[8:]
font=bytearray(NSINGLE*32); kanji=bytearray(NKANJI*32)
for i,p in enumerate(ranked):
    g=pairglyph(*p)
    if i<NSINGLE: font[i*32:i*32+32]=g
    else: k=KIDX[i-NSINGLE]; kanji[k*32:k*32+32]=g
def encode_msg(msg):
    # JP renderer auto-wraps after 16 cells and (unlike US) does not swallow a
    # following $FC, so a full 16-cell line followed by $FC would skip a line.
    out=bytearray(); cells=0
    toks=list(tokens(msg))
    for n,(kind,t) in enumerate(toks):
        if kind=='run':
            ps=pair_run(t)
            for p in ps: out+=code[p]
            if cells is not None: cells+=len(ps)
        else:
            c=t[0]
            if c==0xFC:
                if cells is not None and cells>0 and cells%16==0:
                    cells=0; continue
                cells=0
            elif c in (0xFD,0xFF): cells=0
            elif c==0xF2: cells=None
            out+=t
    return bytes(out)
streams={}
report=[]
for j,msgs in m.items():
    _pairs.F4ARGS[0]=2 if j==18 else 1
    raw=b''.join(encode_msg(x)+b'\xff' for x in msgs)
    _pairs.F4ARGS[0]=1
    comp=kos_enc(raw)
    o,p,t=kos_dec(comp,0,70000); assert o==raw
    assert raw.count(0xFF)==len(msgs), ('stray $FF inside tree',j)
    jp=open(DIS+f'script/ja/dialogue {j}.bin','rb').read()
    jpdec,_,_=kos_dec(jp,0,70000)
    streams[j]=(comp,raw)
    report.append((j,len(jpdec),len(raw),len(jp),len(comp)))
for r in report: print('tree %2d  dec jp %5d en %5d   comp jp %5d en %5d'%r)
print('max dec',max(r[2] for r in report),'single codes cover %.3f'%(sum(cnt[p] for p in ranked[:NSINGLE])/sum(cnt.values())))
# ---- patch PS4BIND ----
bind=bytearray(open(DISC+'PS4/PS4BIND.BIN','rb').read())
idx=bytearray(open(DISC+'PS4/PS4BIND.IDX','rb').read())
v=list(struct.unpack('>%dI'%(len(idx)//4), idx))
ents=[[v[i]*2048,v[i+1]] for i in range(0,len(v),2)]
# locate JP streams by exact bytes
jpbytes={j:open(DIS+f'script/ja/dialogue {j}.bin','rb').read() for j in m}
# trim trailing padding for search: use the compressed length actually consumed
jpexact={}
for j,b in jpbytes.items():
    o,p,t=kos_dec(b,0,70000); jpexact[j]=b[:p]
occ=[]
for j,b in jpexact.items():
    i=bind.find(b)
    while i>=0:
        occ.append((i,j)); i=bind.find(b,i+1)
occ.sort()
print('occurrences',len(occ))
import bisect
starts=[e[0] for e in ents]
bychunk={}
for pos,j in occ:
    n=bisect.bisect_right(starts,pos)-1
    bychunk.setdefault(n,[]).append((pos-ents[n][0],j))
newbind=bytearray(bind)
appended=bytearray()
nextsec=(len(bind)+2047)//2048
skipped=[]
BASE=0x2d8000
for n,lst in sorted(bychunk.items()):
    off,sz=ents[n]
    chunk=bytes(bind[off:off+sz])
    if len(lst)>1:
        skipped.append((n,len(lst))); continue
    rel,j=lst[0]
    comp,raw=streams[j]
    oldlen=len(jpexact[j])
    ptr=struct.pack('>I',BASE+rel)
    hits=[k.start() for k in re.finditer(re.escape(ptr),chunk)]
    if len(hits)!=1:
        skipped.append((n,'ptr',len(hits))); continue
    tail=chunk[rel+oldlen:]
    if not tail.strip(b'\x00') and False:
        pass
    # place new stream at end of chunk (4-byte aligned), zero old slot, fix pointer
    nc=bytearray(chunk)
    nc[rel:rel+oldlen]=bytes(oldlen)
    while len(nc)%4: nc.append(0)
    newoff=len(nc); nc+=comp
    nc[hits[0]:hits[0]+4]=struct.pack('>I',BASE+newoff)
    newchunk=bytes(nc)
    nxt=starts[n+1] if n+1<len(starts) else len(bind)
    if off+len(newchunk)<=nxt:
        newbind[off:off+len(newchunk)]=newchunk
        ents[n][1]=len(newchunk)
    else:
        pad=(-len(appended))%2048
        appended+=bytes(pad)
        sec=nextsec+len(appended)//2048
        appended+=newchunk
        ents[n][0]=sec*2048; ents[n][1]=len(newchunk)
print('skipped',skipped)
final=bytes(newbind)
final+=bytes((-len(final))%2048)
assert len(final)==nextsec*2048
final+=bytes(appended)
final+=bytes((-len(final))%2048)
final=bytearray(final)
# fonts
assert bytes(final[JPFONT_OFF:JPFONT_OFF+NSINGLE*32])==open(DIS+'graphics/font/Dialogue Font Jap.bin','rb').read()
final[JPFONT_OFF:JPFONT_OFF+NSINGLE*32]=font
assert bytes(final[KANJI_OFF:KANJI_OFF+NKANJI*32])==open(DIS+'graphics/font/Kanji Table.bin','rb').read()
final[KANJI_OFF:KANJI_OFF+NKANJI*32]=kanji
# ---- chunk 2: the 14 event trees. They live in VDP2 VRAM at 0x25E54000 (47104 bytes available
# before chunk 3 at 0x25E5F800). The English set is bigger, so the largest trees go into the unused
# tail of the kanji table in chunk 4 (VDP2 0x25E11000 + 0x4C90 + used*32 .. +0x9C00).
C2BASE=0x25E54000; C2CAP=0x5F800-0x54000
C4BASE=0x25E11000; KANJI_REL=KANJI_OFF-ents[4][0]
used_k=KIDX[len(ranked)-NSINGLE-1]+1
free_lo=KANJI_REL+used_k*32; free_lo=(free_lo+3)&~3; free_hi=KANJI_REL+NKANJI*32
off2,sz2=ents[2]
c2=bytes(bind[off2:off2+sz2])
old_offsets=sorted(bychunk[2])  # (rel, tree)
items=[(rel,j,streams[j][0]) for rel,j in old_offsets]
# pick trees for chunk 4 tail: largest first while they fit
tail=[]; room=free_hi-free_lo
total=sum(len(c)+4 for _,_,c in items)
EXTRA=sum(len(encode_msg(x))+1 for k in TAIL_ORDER for x in TAIL_US[k].rstrip(b'\x00').split(b'\xff')[:-1])+4*len(TAIL_ORDER)+64
if total+EXTRA>C2CAP:
    # smallest subset (by count, then by size) whose total fits the kanji tail and leaves chunk 2 within its cap
    import itertools
    best=None
    for r in range(1,len(items)+1):
        for sub in itertools.combinations(items,r):
            sz=sum(len(c)+4 for _,_,c in sub)
            if sz<=room and total-sz+EXTRA<=C2CAP and (best is None or sz<best[0]): best=(sz,sub)
        if best: break
    assert best, ('event trees do not fit', total, C2CAP, room)
    tail=[(rel,j) for rel,j,_ in best[1]]
remap={}
c4=bytearray(final[ents[4][0]:ents[4][0]+ents[4][1]])
pos=free_lo
for rel,j in tail:
    comp=streams[j][0]
    c4[pos:pos+len(comp)]=comp; remap[C2BASE+rel]=C4BASE+pos; pos+=len(comp); pos=(pos+3)&~3
assert pos<=free_hi
final[ents[4][0]:ents[4][0]+ents[4][1]]=c4
newc2=bytearray()
for rel,j,comp in items:
    if (rel,j) in tail: continue
    while len(newc2)%4: newc2.append(0)
    remap[C2BASE+rel]=C2BASE+len(newc2); newc2+=comp
# raw dialogue-font strings that followed the trees (WinTiles_PlayerNothingMsg ..): re-encode, append, remap
TAILBASE=0x25E5F3D0; o=0
for k in TAIL_ORDER:
    while len(newc2)%4: newc2.append(0)
    remap[TAILBASE+o]=C2BASE+len(newc2); o+=len(TAIL_JP[k])
    msgs=TAIL_US[k].rstrip(b'\x00').split(b'\xff')
    assert msgs[-1]==b''
    for x in msgs[:-1]: newc2+=encode_msg(x)+b'\xff'
assert o==0x290
print('chunk2 new size',len(newc2),'cap',C2CAP,'trees in kanji tail',[j for _,j in tail],'tail used',pos-free_lo,'of',free_hi-free_lo)
assert len(newc2)<=C2CAP
patched=0
for n in list(range(0,3))+list(range(5,78)):
    o,s=ents[n]
    if n==2: continue
    c=bytearray(final[o:o+s]); changed=False
    for i in range(0,len(c)-3,2):
        L=struct.unpack('>I',c[i:i+4])[0]
        if L in remap and remap[L]!=L:
            c[i:i+4]=struct.pack('>I',remap[L]); changed=True; patched+=1
    if changed: final[o:o+s]=c
print('literals patched',patched)
final[off2:off2+sz2]=bytes(sz2)
final[off2:off2+len(newc2)]=newc2
ents[2][1]=len(newc2)
import strings_patch
strings_patch.apply(final, ents, bind, DISC, encode_msg)
CRED=b''.join(encode_msg(x)+b'\xff' for x in CRED_US.split(b'\xff')[:-1])
at=bind.find(CRED_JP); assert at>=0 and bind.find(CRED_JP,at+1)<0
cn=bisect.bisect_right(starts,at)-1; rel=at-starts[cn]; print('staff names: chunk',cn,'at',hex(rel),'jp',len(CRED_JP),'en',len(CRED))
q=bytes(final[ents[cn][0]:ents[cn][0]+ents[cn][1]]).find(CRED_JP); assert q>=0 and len(CRED)<=len(CRED_JP),(q,len(CRED),len(CRED_JP))
final[ents[cn][0]+q:ents[cn][0]+q+len(CRED_JP)]=CRED+bytes(len(CRED_JP)-len(CRED))
# compact: rewrite every chunk in index order (sector aligned) so grown/moved chunks sit where the
# originals were instead of at the end of a 22 MB file (shorter CD seeks, smaller patch)
packed=bytearray(); newents=[]
for a,s in ents:
    newents.append([len(packed),s]); packed+=bytes(final[a:a+s]); packed+=bytes((-len(packed))%2048)
final=packed; ents=newents
open(OUT+'PS4BIND.BIN','wb').write(final)
newidx=b''.join(struct.pack('>II',a//2048,s) for a,s in ents)
open(OUT+'PS4BIND.IDX','wb').write(newidx)
print('new bind size',len(final),'old',len(bind))
import json
json.dump({'%d,%d'%p:c.hex() for p,c in code.items()},open(OUT+'paircodes.json','w'))

# ---- PS4.EXE: battle setup copies chunk 462 (enemy/skill names) from its VDP1 staging copy to VDP2 with a
# fixed length 0x99B0, which would drop the strings appended to chunk 462.  Replace that memcpy with a direct
# CD load of chunk 462 (IDX size) to the same VDP2 address: loader(r4=0x1CE, r5=0x25E6B66C).
exe=bytearray(open(DISC+'PS4.EXE','rb').read())
assert exe[0x4ec:0x4f4]==bytes.fromhex('d414d515d615480b') and exe[0x548:0x54c]==bytes.fromhex('000099b0')
exe[0x4ec:0x4f4]=bytes.fromhex('d514d4160009490b'); exe[0x548:0x54c]=bytes.fromhex('000001ce')
open(OUT+'PS4.EXE','wb').write(exe)
print('PS4.EXE patched: battle loads chunk 462 from CD')
