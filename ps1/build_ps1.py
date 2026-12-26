#!/usr/bin/env python3
"""Phantasy Star I (Saturn Collection PS.COM = JP SMS ROM) English build.
Keeps the JP ROM and its text engine; transplants the US font, dialogue (with the US 128-word
dictionary), system/battle messages, item/enemy/character names.
See README for the layout."""
import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import json, struct, re, os, sys
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import sms_rle, jptext
J=open(paths.DISC+'PS1/PS.COM','rb').read(); U=open(paths.PS1_US,'rb').read()
rom=bytearray(J)
MBANK=int(os.environ.get('MBANK','32'))      # bank holding system messages (PS1.EXE fills bank 12 with 0xC9 at start-up)
MB=MBANK*0x4000
if len(rom)<MB+0x4000: rom+=b'\xff'*(MB+0x4000-len(rom))
log=print

# ---------------- character codes ----------------
# JP code -> (top tile, bottom tile) via TileNumberLookup at 0x8000. We define: 00 space, 01-1A A-Z,
# 1B-24 digits, 25.. punctuation. 4F-58 stay the JP control codes.
PUNCT={',':(0x25,0xE5),';':(0x2D,0xE6),'.':(0x26,0xE7),'!':(0x28,0xE8),'?':(0x29,0xE9),'-':(0x2A,0xEA),"'":(0x27,0xEC),'"':(0x2C,0xEB)}
CTRL={0x60:0x54,0x61:0x55,0x62:0x56,0x63:0x57,0x65:0x58,0x5b:0x4F,0x5c:0x50,0x5d:0x51,0x5e:0x52}
def cv(b, allow_dict=True):
    if b>=0x80:
        if allow_dict: return b
        raise ValueError('dictionary code in non-dialogue text')
    c=chr(b)
    if c==' ': return 0
    if 'A'<=c<='Z': return 1+ord(c)-65
    if '0'<=c<='9': return 0x1B+ord(c)-48
    if c=='@': c="'"
    if c in PUNCT: return PUNCT[c][0]
    if b in CTRL: return CTRL[b]
    raise ValueError('unmapped byte %02x'%b)
def conv(bs, allow_dict=True): return bytes(cv(b,allow_dict) for b in bs)
def text(s):
    """English with JP-style tags -> codes (no dictionary)"""
    out=bytearray(); i=0
    tags={'<line>':0x54,'<wait more>':0x55,'<end>':0x56,'<delay>':0x57,'<wait>':0x58,'<player>':0x4F,'<monster>':0x50,'<item>':0x51,'<number>':0x52}
    while i<len(s):
        for t,c in tags.items():
            if s.startswith(t,i): out.append(c); i+=len(t); break
        else: out.append(cv(ord(s[i]),False)); i+=1
    return bytes(out)

# ---------------- 1. font ----------------
_v,_=sms_rle.decode(U,0x43ad8)       # US main font: 44 tiles C0-EB
_v=bytearray(_v); _q=bytearray(_v[0x2b*32:0x2c*32])
def _px(t,x,y): return sum(((t[y*4+p]>>(7-x))&1)<<p for p in range(4))
for y in range(8):                   # tile EC = single apostrophe: left half of the US double-quote glyph
    for x in range(3,8):
        for p in range(4): _q[y*4+p]=(_q[y*4+p]&~(1<<(7-x)))|(((1>>p)&1)<<(7-x))
usfont=sms_rle.encode(bytes(_v)+bytes(_q))
assert len(usfont)<=0x43ebe-0x43ad8
if not os.environ.get('KEEPJPFONT'):
    rom[0x43ad8:0x43ad8+len(usfont)]=usfont; rom[0x43ad8+len(usfont):0x43ebe]=b'\xff'*(0x43ebe-0x43ad8-len(usfont))
# TileNumberLookup
lk=bytearray(b'\xc0\xc0'*89)
for i in range(26): lk[2*(1+i)+1]=0xCB+i
for i in range(10): lk[2*(0x1B+i)+1]=0xC1+i
for ch,(code,tile) in PUNCT.items():
    if ch in "'\"": lk[2*code]=tile; lk[2*code+1]=0xC0   # quote marks sit in the upper tile
    else: lk[2*code+1]=tile
rom[0x8000:0x8000+len(lk)]=lk
rom[MB:MB+len(lk)]=lk   # _DrawLetter reads the lookup from $8000 of the paged bank, so the message bank needs a copy
log('font + lookup done')

# ---------------- 2. dialogue (bank 2) ----------------
up=[struct.unpack('<H',U[0x8000+2*i:0x8002+2*i])[0] for i in range(341)]+[0xb44e]
# entry 340 runs to the 'e' that ends "HURRY TO THE GOVERNOR!"
e340=U.index(b'e',0xb44e)+1
dlg=[]
for i in range(341):
    a=up[i]; b=up[i+1] if i<340 else e340
    dlg.append(conv(U[a:b]))
wtab=[struct.unpack('<H',U[0xba81+2*i:0xba83+2*i])[0] for i in range(128)]
words=[conv(U[v:U.index(b'e',v)],False)+b'\xff' for v in wtab]
pos=0x835c; ptrs=[]
for d in dlg:
    ptrs.append(pos); rom[pos:pos+len(d)]=d; pos+=len(d)
WORDTAB=(pos+0xff)&~0xff
assert WORDTAB>>8==(WORDTAB+255)>>8
wp=WORDTAB+256; wptr=[]
for w in words:
    wptr.append(wp); rom[wp:wp+len(w)]=w; wp+=len(w)
assert wp<=0xbd94, hex(wp)
for i,p in enumerate(wptr): struct.pack_into('<H',rom,WORDTAB+2*i,p)
for i,p in enumerate(ptrs): struct.pack_into('<H',rom,0x80b2+2*i,p)
rom[pos:WORDTAB]=b'\xff'*(WORDTAB-pos); rom[wp:0xbd94]=b'\xff'*(0xbd94-wp)
log(f'dialogue {pos-0x835c} bytes, word table at {WORDTAB:#x}, words end {wp:#x}')

# ---------------- 3. dictionary hook in TextBox20x6 ----------------
READ=0x3370; assert rom[READ:READ+3]==b'\x7e\xfe\x58'
DRAWLETTER=0x34fd; assert rom[DRAWLETTER:DRAWLETTER+4]==b'\xf3\xc5\xd5\xcf'
HOOK=0x000f; assert rom[HOOK:HOOK+0x29]==b'\xff'*0x29
TAIL=0x3545; assert rom[TAIL:TAIL+12]==bytes.fromhex('79b7c45135114e7d010112c9')     # end of _DrawLetter: wrap to the next line
h=bytearray()
# The line is 18 letters. _DrawLetter wraps by itself only when it sees an ordinary letter coming next, so a line that is
# full (b=0) next to a dictionary word has to be wrapped here.
h+=b'\x78\xb7\x20\x08'          # ld a,b; or a; jr nz,.go
h+=b'\x7e\xc6\x80\xfe\xd3'      # ld a,(hl); add a,$80; cp $d3   (carry: letter, insert or dictionary word)
h+=b'\xdc'+struct.pack('<H',TAIL)      # call c,TAIL
# .go
h+=b'\x7e\x87\x38\x06'          # ld a,(hl); add a,a; jr c,.dict
h+=b'\x7e\xfe\x58'              # ld a,(hl); cp $58
h+=b'\xc3'+struct.pack('<H',READ+3)   # jp _ReadData+3
# .dict
h+=b'\xe5\x6f'                  # push hl; ld l,a
h+=b'\x26'+bytes([WORDTAB>>8])  # ld h,>WORDTAB
h+=b'\x7e\x23\x66\x6f'          # ld a,(hl); inc hl; ld h,(hl); ld l,a
loop=len(h)
h+=b'\xcd'+struct.pack('<H',DRAWLETTER)  # call _DrawLetter
h+=b'\x7e\x3c'                  # ld a,(hl); inc a
h+=b'\x20'+bytes([(loop-(len(h)+2))&0xff])  # jr nz,.loop
h+=b'\xe1\x23'                  # pop hl; inc hl
h+=b'\x18'+bytes([(0-(len(h)+2))&0xff])     # jr HOOK
assert len(h)<=0x29, len(h)
rom[HOOK:HOOK+len(h)]=h
rom[READ:READ+3]=b'\xc3'+struct.pack('<H',HOOK)
log(f'dictionary hook: {len(h)} bytes at {HOOK:#x}')

# ---------------- 4. system messages -> bank 12 ----------------
# TextBox20x6 pages bank 12; DrawText20x6 (dialogue) pages bank 2 itself and skips that.
TB=0x3345; assert rom[TB:TB+5]==b'\x3e\x02\x32\xff\xff'; rom[TB+1]=MBANK
DT=0x59c5; assert rom[DT:DT+16]==b'\x3e\x02\x32\xff\xff\x11\xb0\x80\x19\x7e\x23\x66\x6f\xc3\x45\x33'
struct.pack_into('<H',rom,DT+14,TB+5)
NR=0x34b0; assert rom[NR:NR+5]==b'\x3e\x02\x32\xff\xff'; rom[NR+1]=MBANK   # ShowNarrativeText reads the message bank too
# item table copy for <item> inserts drawn from bank 12
rom[MB+0x3d95:MB+0x4000]=J[0xbd95:0xc000]
msgs=json.load(open(paths.OUT+'ps1/jp_msgs.json'))
jpidx=set(struct.unpack('<H',J[0x80b2+2*i:0x80b4+2*i])[0] for i in range(341))
sysm=[(l,a,bytes.fromhex(hx)) for l,a,hx in msgs if a not in jpidx]
from align_sys import pairs, us, expand
EN=json.load(open(HERE+'/sys_english.json')) if os.path.exists(HERE+'/sys_english.json') else {}
def us_text(j):
    return conv(expand(us[j][1]),False)
newaddr={}; p=MB+0x100
for i,j in pairs:
    l,a,b=sysm[i]
    if l in EN: t=text(EN[l])
    elif j is None: t=text('<wait>')   # unreferenced / dropped
    else: t=us_text(j)
    assert p+len(t)<=MB+0x3c00
    rom[p:p+len(t)]=t; newaddr[a]=0x8000+(p-MB); p+=len(t)
log(f'system messages: {len(pairs)} placed in bank 32, end {p:#x}')
# patch references: ld hl,imm sites in banks 0/1 (+bank 3) and the two monster-talk tables
sites=json.load(open(HERE+'/jp_sites.json'))
n=0
for l,a,b in sysm:
    k=bytes([0x21])+struct.pack('<H',a)
    for m in re.finditer(re.escape(k),J):
        s=m.start()
        if (s<0x8000 or 0xc000<=s<0x10000) and s not in (0x6b7c,):   # 0x6b7c: bank-3 dungeon table, not text
            struct.pack_into('<H',rom,s+1,newaddr[a]); n+=1
for tb,cnt in ((0x1af1,9),(0x1cda,10)):
    for i in range(cnt):
        a=struct.unpack('<H',J[tb+2*i:tb+2*i+2])[0]; struct.pack_into('<H',rom,tb+2*i,newaddr[a]); n+=1
log(f'  {n} references patched')

# ---------------- 5. names ----------------
# character names (4 x 4 bytes at 0x3331)
assert J[0x3331:0x3335]==jptext.enc('アリサ<wait>')
rom[0x3331:0x3341]=conv(b'ALISMYAUODINNOAH',False)
# item names: 8 bytes each, JP table at 0xbd94 (65 entries); US names at 0x7da3 ('e' = stop)
IT0=U.index(b'WOODCANE')-8
it=U[IT0:IT0+65*8]
en=bytearray()
for k in range(65):
    nm=it[8*k:8*k+8]
    en+=bytes(0x58 if c==0x65 else cv(c,False) for c in nm)
rom[0xbd95:0xbd95+len(en)]=en
rom[MB+0x3d95:MB+0x3d95+len(en)]=en
# enemy names: 8-byte field at +0 of each 32-byte enemy record, 74 records from 0xc69f (same layout in JP and US)
for k in range(74):
    a=0xc69f+0x20*k; nm=U[a:a+8]
    assert all(65<=c<=90 or c in (32,46,101,45) for c in nm), (k,nm)
    rom[a:a+8]=bytes(0x58 if c==0x65 else cv(c,False) for c in nm)
log('names done')

# ---------------- intro box (US "SPACE CENTURY 342, / CAMINEET ON PALMA", 20x5) ----------------
ib=U[0x4bef4:0x4bef4+200]
assert rom[0x45e1:0x45ec]==bytes.fromhex('36 03 21 02 bf 11 86 78 01 1e 05')
rom[MB+0x3c00:MB+0x3c00+200]=ib
rom[0x45e2]=MBANK; struct.pack_into('<H',rom,0x45e4,0xbc00); struct.pack_into('<H',rom,0x45ea,0x0528)
log(f'intro box transplanted to bank {MBANK}')

# ---------------- menu tilemaps (bank 27): US keeps the JP layout, so the whole block drops in ----------------
rom[0x6f40b:0x6fd63]=U[0x6f40b:0x6fd63]
log('menu tilemaps transplanted')

# ---------------- labels embedded in the code banks (US has identical layouts) ----------------
rom[0x3761:0x3761+12]=U[0x3639:0x3639+12]          # MST
rom[0x398d:0x398d+92]=U[0x3865:0x3865+92]          # ATTACK / DEFENSE / MAX HP / MAX MP

rom[0x3bf3:0x3bf3+216]=U[0x3ac4:0x3ac4+216]        # save-slot list
# Hapsby destinations (JP: Gashiko / Uzo / Skure), 5x8 box at 0xfeb2, text on rows 2,4,6
for r in range(1,7):
    nm={2:'GOT',4:'UZO',6:'SKU'}.get(r,'   ')
    for k in range(3): rom[0xfeb2+(r*5+1+k)*2]=0xC0 if nm[k]==' ' else 0xCB+ord(nm[k])-65

# ---------------- name entry screen ----------------
def ne_decode(R,p):
    out=[]
    while R[p]:
        a=R[p]; p+=1
        if a<0x80: out+=[R[p]]*a; p+=1
        elif a&0x40: out+=R[p:p+(a&63)]; p+=a&63
        else: out+=[(R[p]+k)&255 for k in range(a&63)]; p+=1
    return out,p+1
def ne_encode(t):
    # shortest encoding by dynamic programming
    n=len(t); best=[None]*(n+1); best[n]=(1,b'\0')
    for i in range(n-1,-1,-1):
        c=[]
        k=1
        while i+k<=n and k<=127 and t[i+k-1]==t[i]: c.append((bytes([k,t[i]]),i+k)); k+=1
        k=1
        while i+k<=n and k<=63 and t[i+k-1]==t[i]+k-1: c.append((bytes([0x80|k,t[i]]),i+k)); k+=1
        for k in range(1,min(63,n-i)+1): c.append((bytes([0xC0|k])+bytes(t[i:i+k]),i+k))
        b=min(c,key=lambda q:len(q[0])+best[q[1]][0]); best[i]=(len(b[0])+best[b[1]][0],b[0]+best[b[1]][1])
    return best[0][1]
NT,NV=0x4411,0x4497
grid,_e=ne_decode(J,NT); assert _e==NV,hex(_e)
ROW0=12; COL0=5                                    # first character cell; six rows, two apart; map starts at row 3
def cell(r,c): return (r-3)*32+c
for r in range(ROW0-1,ROW0+11):
    for c in range(3,29): grid[cell(r,c)]=0xC0
rows=['ABCDE   FGHIJ   KLMNO','PQRST   UVWXY   Z,.!?','01234   56789   -\'";.']
vals=bytearray(126)
for i,rw in enumerate(rows):
    for k,ch in enumerate(rw):
        if ch==' ': continue
        code=cv(ord(ch)); vals[i*21+k]=code
        top,bot=lk[2*code],lk[2*code+1]
        if top!=0xC0: grid[cell(ROW0+2*i-1,COL0+k)]=top
        grid[cell(ROW0+2*i,COL0+k)]=bot
for k,ch in enumerate('ADV RUB END'):
    if ch!=' ': grid[cell(ROW0+10,15+k)]=0xCB+ord(ch)-65
# control row: left block has no letters, so route it to the controls (first column wraps to END)
vals[105:126]=bytes([0x50]+[0x4E]*4+[0]*3)+J[NV+113:NV+126]
enc=ne_encode(grid); assert len(enc)<=NV-NT,len(enc)
rom[NT:NT+len(enc)]=enc; rom[NV:NV+126]=vals
t='INPUT YOUR NAME '
rom[0x43f1:0x4411]=b'\xc0'*16+bytes(0xC0 if c==' ' else 0xCB+ord(c)-65 for c in t)
# ---------------- window helpers: go back to the message bank instead of always bank 2 ----------------
BW,RC=0x3b8c,0x3bb5
assert rom[BW:BW+14]==bytes.fromhex('3e1b32ffffcd9a3b3e0232ffffc9'),rom[BW:BW+14].hex()
assert rom[RC:RC+6]==bytes.fromhex('3e1b32fffff3')
def wrap(target,fix): return bytes.fromhex('3affff f5 3e1b 32ffff cd')+struct.pack('<H',target)+b'\xf1\xc3'+struct.pack('<H',fix)
V=NT+len(enc); W=V+16; FX=W+13                    # free tail of the old kana tilemap (bank 1, always mapped)
code=wrap(0x3b9a,FX)+wrap(RC+5,FX)[:-3]+bytes([0xFE,MBANK,0x28,0x02,0x3E,0x02,0xBF,0x32,0xFF,0xFF,0xC9])   # cp a: callers (the money display) need carry clear
assert len(code)==40
rom[V:V+40]=code
# the closing lines of the ending are 25 letters wide: start them two columns further left than other story text
S=V+40
import re as _re
calls=[x.start() for x in _re.finditer(b'\\xcd\\xb0\\x34',bytes(rom[0x47c0:0x4900]))]; cs=0x47c0+calls[-1]
assert rom[0x34b5]==0x11 and rom[0x34b8]==0x01 and S+11<=NV
de=struct.unpack('<H',rom[0x34b6:0x34b8])[0]-4
rom[S:S+11]=bytes([0x3E,MBANK,0x32,0xFF,0xFF])+b'\x11'+struct.pack('<H',de)+b'\xc3\xb8\x34'; rom[cs+1:cs+3]=struct.pack('<H',S); log('ending text call at',hex(cs),[hex(0x47c0+c) for c in calls])
rom[BW:BW+3]=b'\xc3'+struct.pack('<H',V); rom[RC:RC+3]=b'\xc3'+struct.pack('<H',W)
log(f'name entry screen: tilemap {len(enc)} of {NV-NT} bytes')
if __name__=='__main__' and '-v' in sys.argv:
    inv={0xCB+i:chr(65+i) for i in range(26)}; inv.update({0xC1+i:str(i) for i in range(10)}); inv.update({0xC0:' ',0xF1:'+',0xF2:'-',0xE5:',',0xE7:'.',0xE8:'!',0xE9:'?',0xEA:'-',0xE6:';',0xEB:'"',0xEC:"'"})
    for r in range(0,len(grid),32): print(''.join(inv.get(x,'#') for x in grid[r:r+32]))
open(paths.OUT+'ps1/PS.COM','wb').write(rom)
log('wrote out/PS.COM')

# ---------------- PS1.EXE: skip the Saturn's own Japanese script patches ----------------
# 0x06023518 runs after PS.COM loads. Hiragana: overlays a Japanese script on bank 2 at 0x835c.
# Katakana: pokes bytes at 0xa80b/0xae4d/0xb2ad (inside dialogue). Both would corrupt the English text.
# Branch straight to the common tail at 0x06023544 (which also fills bank 12 with 0xC9, hence bank 32 for messages).
exe=bytearray(open(paths.DISC+'PS1.EXE','rb').read())
assert exe[0x3518:0x351e]==bytes.fromhex('4f22d1136110')
exe[0x351a:0x351e]=bytes.fromhex('a0130009')      # bra 0x06023544 ; nop
# kana setting = (choice+1)&1; force 0 (katakana path) so the hiragana-only runtime hooks never arm
assert exe[0x2d5e:0x2d62]==bytes.fromhex('7001c901')
exe[0x2d60:0x2d62]=bytes.fromhex('c900')         # and #0,r0
open(paths.OUT+'ps1/PS1.EXE','wb').write(exe)
log('wrote out/PS1.EXE (script patches skipped)')
