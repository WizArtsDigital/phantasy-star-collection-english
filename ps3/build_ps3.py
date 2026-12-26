import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
#!/usr/bin/env python3
"""Phantasy Star III (Saturn Collection) English build, JP-base approach (same idea as PS II).

PS3.EXE is a recompile of the Japanese 68K game; PS3IMAGE.BIN is the Japanese ROM used as data.
We keep the JP image and transplant:
  * the US font block (0x66000-0x67800)
  * the whole US GameScript block, copied verbatim to the JP GameScript address, so every US
    script offset stays valid as-is
  * every reference to a script offset: NPC/code tables in the image (patched to the US value),
    16-bit literals in the EXE (JP offset -> offset of the aligned US entry)
"""
import json, struct, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from align import align, US, JP, GS_US, GS_JP, US_END, JP_END
HERE=os.path.dirname(os.path.abspath(__file__))
exe=bytearray(open(paths.DISC+'PS3.EXE','rb').read())
img=bytearray(JP)
log=print

# ---------------- script + font ----------------
US_BLOCK_END=0x31136           # end of the US script area (incl. the self-relative transmission table)
blk=US[GS_US:US_BLOCK_END]
assert GS_JP+len(blk) <= 0x311d0
img[GS_JP:GS_JP+len(blk)]=blk
img[GS_JP+len(blk):0x311d0]=bytes(0x311d0-(GS_JP+len(blk)))
log(f'script block: {len(blk)} bytes copied to {GS_JP:#x}')
# JP keeps its fonts at 0x40000-0x41800 (the US moved them to 0x66000 and put save/load text at 0x40000)
assert JP[0x40F60:0x41200]==US[0x66F60:0x67200]
img[0x40000:0x41800]=US[0x66000:0x67800]
img[0x40000+0x20*32:0x40000+0x21*32]=b'\x22'*32   # US space tile is colour 0 (transparent); JP windows need colour 2
log('font block US 0x66000-0x67800 copied to JP 0x40000')

J,U,m,anc,rep=align()
jo2i={e['off']:i for i,e in enumerate(J)}
def map_off(jv):
    """JP script offset -> new (US) offset"""
    i=jo2i.get(jv)
    if i is None: return None
    while i not in m and i>0: i-=1       # JP-only entry: fall back to the previous mapped entry
    return U[m[i]]['off']

# ---------------- image reference sites ----------------
sites=json.load(open(HERE+'/sites.json'))
# two US sites matched to one JP site: keep the one whose JP value maps to its US value, drop the other
byjp={}
for s in sites:
    if s['src']=='dcw' and s['jp'] is not None: byjp.setdefault(s['jp'],[]).append(s)
for a,lst in byjp.items():
    if len(lst)>1:
        good=[s for s in lst if map_off(s['jval'])==s['val']]
        keep=good[0] if good else lst[0]
        for s in lst:
            if s is not keep: s['jp']=None
n_img=0; unmatched=[]
for s in sites:
    if s['src']!='dcw': continue
    if s['jp'] is None: unmatched.append(s); continue
    a=s['jp']
    if s['width']==2:
        old=struct.unpack('>H',img[a:a+2])[0]
        assert old==s['jval']
        struct.pack_into('>H',img,a,s['val']); n_img+=1
log(f'image table words patched: {n_img}; unmatched: {len(unmatched)}')
# unmatched table words: look for the expected JP value near the US position
inv={}
for ji,ui in m.items(): inv.setdefault(U[ui]['off'],[]).append(J[ji]['off'])
fixed=0
for s in unmatched:
    cands=inv.get(s['val'],[])
    hits=[]
    for jv in cands:
        pat=struct.pack('>H',jv)
        for d in range(-0x600,0x600,2):
            a=s['us']+d
            if 0<=a<len(JP)-1 and JP[a:a+2]==pat: hits.append(a)
    hits=sorted(set(hits),key=lambda a:abs(a-s['us']))
    if hits and (len(hits)==1 or abs(hits[0]-s['us'])<0x40):
        struct.pack_into('>H',img,hits[0],s['val']); fixed+=1; s['jp']=hits[0]
    else:
        log(f'  UNRESOLVED table word US {s["us"]:#x} val {s["val"]:#x} line {s["line"]} cands {[hex(c) for c in cands]} hits {[hex(h) for h in hits][:4]}')
log(f'unmatched table words resolved by value search: {fixed}')

# ---------------- EXE literals ----------------
# JP script offsets referenced from code: immediates in the JP 68K code
R=set()
for pat in (rb'\x31\xfc(..)\xd0\x64', rb'\x3b\x7c(..)\x00\x26', rb'\x0c\x78(..)\xd0\x64'):
    for mm in re.finditer(pat,JP,re.S): R.add(struct.unpack('>H',mm.group(1))[0])
R|={0x45a6,0x45c4}      # stores reached through d0 (seen in the EXE)
R={v for v in R if v in jo2i}
# 32-bit literal pool words (targets of mov.l @(disp,pc)) - a 16-bit "instruction" inside one is data
pool32=set()
for i in range(0,len(exe)-1,2):
    op=struct.unpack('>H',exe[i:i+2])[0]
    if (op&0xF000)==0xD000:
        t=((i+4)&~3)+(op&0xFF)*4
        pool32.add(t); pool32.add(t+2)
def in_ptr_literal(i):
    # the low half of a 32-bit 0x06xxxxxx / 0x002xxxxx literal (function or ROM pointer) is not an instruction
    a=i&~3
    if a+4<=len(exe):
        v=struct.unpack('>I',exe[a:a+4])[0]
        if (v>>24)==0x06 or (v>>20)==0x002: return True
    return False
lits={}
for i in range(0,len(exe)-1,2):
    if in_ptr_literal(i): continue
    op=struct.unpack('>H',exe[i:i+2])[0]
    if (op&0xF000)==0x9000:
        t=i+4+(op&0xFF)*2
        if t<len(exe)-1: lits.setdefault(t,[]).append(i)
n_exe=0; perval={}
for t in sorted(lits):
    v=struct.unpack('>H',exe[t:t+2])[0]
    if v in R:
        nv=map_off(v); struct.pack_into('>H',exe,t,nv); n_exe+=1; perval.setdefault(v,[]).append(t)
log(f'EXE 16-bit literals patched: {n_exe} ({len(perval)} distinct offsets of {len(R)} referenced)')
missing=[hex(v) for v in R if v not in perval]
if missing: log('  referenced offsets with no EXE literal:',missing)

# ---------------- GameScript2 (endings) ----------------
X_JP=0xA75E; X_US=0x303C0-GS_US          # offset of GameScript2 from GameScript, JP / US
n32=0
for i in range(0,len(exe)-3,2):
    if struct.unpack('>I',exe[i:i+4])[0]==X_JP: struct.pack_into('>I',exe,i,X_US); n32+=1
log(f'GameScript2 delta literals: {n32} 32-bit sites {X_JP:#x} -> {X_US:#x}')
# gs2-relative immediates (JP code: 0x3b0 in cmpi/store, 0x106 in a store) -> US gs2-relative
gs2rel={}
for r in (0x3b0,0x106):
    nv=map_off(X_JP+r)
    if nv is not None: gs2rel[r]=nv-X_US
log('gs2-relative immediates:',{hex(k):hex(v) for k,v in gs2rel.items()})
for t,users_ in lits.items():
    v=struct.unpack('>H',exe[t:t+2])[0]
    if v in gs2rel:
        # only when the literal feeds a script_offset store/compare: a 0x2fd064 literal within 40 bytes
        near=any(struct.unpack('>I',exe[k:k+4])[0]==0x2fd064 for k in range(max(0,t-40),min(len(exe)-3,t+40),2))
        if near: struct.pack_into('>H',exe,t,gs2rel[v]); log(f'  gs2 literal at {t:#x}: {v:#x} -> {gs2rel[v]:#x}')

# ---------------- transmission table pointer (self-relative table after the script) ----------------
NEW_REL=GS_JP+(0x30C70-GS_US); cnt=0
for j,u in ((0x30E14,0x30C70),(0x30E2E,0x30C8E),(0x30E48,0x30CAC),(0x30E62,0x30CCA)):      # one table per ending
    assert JP[j-2:j]==b'\xff\xff' and US[u-2:u]==b'\xff\xff' or j==0x30E14, hex(j)
    for buf,base in ((exe,0x200000),(img,0)):
        for i in range(0,len(buf)-3,2):
            if struct.unpack('>I',buf[i:i+4])[0]==base+j: struct.pack_into('>I',buf,i,base+GS_JP+(u-GS_US)); cnt+=1
assert cnt>=8,cnt
log(f'transmission table pointer: {cnt} site(s) -> {NEW_REL:#x}')

# ---------------- offset tables inside code (EXE copies + image) ----------------
import tables_fix
for s in sites:                       # undo the address-guess matches in the code area; the exact matcher redoes them
    if s['src']=='dcw' and s['us']<0x20000 and s['jp'] is not None: img[s['jp']:s['jp']+2]=JP[s['jp']:s['jp']+2]
    if s['src']=='dcw' and 0x33d00<=s['us'] and s['jp'] is not None and (s['us']<0x34f00 or s['jp'] in(0x3eea2,0x3eea4)): img[s['jp']:s['jp']+2]=JP[s['jp']:s['jp']+2]
# map object lists: same records in both ROMs, shifted by 0x9A (0xA4 after the one record only the Japanese ROM has)
n_obj=0
for x in json.load(open(HERE+'/us_dcw_sites.json')):
    if 0x33d00<x['us']<0x34f00:
        q=x['us']+(0x9A if x['us']<0x34c7a else 0xA4); assert JP[q-6:q]==US[x['us']-6:x['us']],hex(x['us'])
        struct.pack_into('>H',img,q,x['val']); n_obj+=1
q=0x34d16; struct.pack_into('>H',img,q,map_off(struct.unpack('>H',JP[q:q+2])[0]))      # that extra record
log(f'map object messages placed by position: {n_obj}')
rep=tables_fix.run(open(paths.DISC+'PS3.EXE','rb').read(),JP,exe,img,US,JP,U,J,m,X_US,X_JP)
code=[r for r in rep if r['us']<0x20000]
assert all(r.get('exe_done') and r.get('img_done') for r in code),[r for r in code if not r.get('exe_done')]
log(f"offset tables inside code: {len(code)} fixed in the EXE and the image; other multi-word tables in EXE: {[hex(r['us']) for r in rep if r['us']>=0x20000 and r.get('exe_done')]}")

import textpatch
textpatch.apply(exe,img,US,JP,log)

open(paths.OUT+'ps3/PS3.EXE','wb').write(exe); open(paths.OUT+'ps3/PS3IMAGE.BIN','wb').write(img)
log('wrote out/PS3.EXE out/PS3IMAGE.BIN')
