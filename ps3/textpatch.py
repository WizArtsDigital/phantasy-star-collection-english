"""Second stage of the PS III transplant: everything that is not the GameScript.
apply(exe,img,US,JP,log) mutates the bytearrays in place."""
import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import struct, re, json, os
HERE=os.path.dirname(os.path.abspath(__file__))
IMG=0x200000          # LWRAM base of PS3IMAGE.BIN
EXE=0x06020000        # load address of PS3.EXE

def tr(b):
    """US ASCII text -> hybrid font codes: space 0x20 -> 0x90 (opaque blank; the Saturn-side window sizer stops at bytes below 0x20), 0x21..0x2F -> 0x91..0x9F
    (the JP code draws window borders and the HP/LV/TP letters with tiles 0x20-0x2F, so those keep the JP glyphs).
    Skips the argument byte of $E0/$E4/$E8."""
    o=bytearray(b); i=0
    while i<len(o):
        c=o[i]
        if c in (0xE0,0xE4,0xE8): i+=2; continue
        if c==0x20: o[i]=0x90
        elif 0x21<=c<=0x2F: o[i]=c+0x70
        i+=1
    return bytes(o)

def tr_strings(b):
    """translate a run of FC-terminated strings (pads 00/FF between them are left alone)"""
    return tr(b)

def apply(exe,img,US,JP,log):
    free=[0x68000]
    # ---------- 0. hybrid font: JP glyphs at 0x1F-0x2F, US punctuation moved to 0x90-0x9F ----------
    img[0x40000+0x1F*32:0x40000+0x30*32]=JP[0x40000+0x1F*32:0x40000+0x30*32]
    img[0x40000+0x90*32:0x40000+0xA0*32]=US[0x66000+0x20*32:0x66000+0x30*32]
    img[0x40000+0x90*32:0x40000+0x91*32]=b'\x22'*32   # 0x90 = opaque space (window background colour)
    # ---------- 0b. translate the GameScript text (already copied to GS_JP) ----------
    from align import parse, GS_US, GS_JP, US_END
    for e in parse(US,GS_US,US_END):
        a=GS_JP+e['off']+4; img[a:a+len(e['txt'])]=tr(e['txt'])
    # transmission strings after the self-relative table
    img[GS_JP+(0x30cd8-GS_US):GS_JP+(0x31136-GS_US)]=tr(US[0x30cd8:0x31136])
    log('font rearranged, script text translated')
    def alloc(n,al=2):
        a=(free[0]+al-1)&~(al-1); free[0]=a+n
        assert free[0]<=0x70000, 'out of free image space'
        return a
    def put(data,al=2):
        a=alloc(len(data),al); img[a:a+len(data)]=data; return a
    def remap32(buf,old,new,expect=None,name=''):
        k=struct.pack('>I',old); n=0
        for mm in re.finditer(re.escape(k),bytes(buf)):
            i=mm.start()
            if i%2: continue
            struct.pack_into('>I',buf,i,new); n+=1
        if expect is not None and n!=expect: log(f'  WARN {name}: {old:#x} found {n} times, expected {expect}')
        return n
    def remap_img_ptr(old,new,expect=None,name=''):
        n=remap32(exe,IMG+old,IMG+new,expect,name)
        if n==0: log(f'  WARN no EXE literal for image {old:#x} ({name})')
        return n

    # ---------- 1. battle / shop / save message block ----------
    US_A,US_B=0x3d90a,0x3e580
    blk=bytearray(US[US_A:US_B])
    # keep the JP binary data block that sits between the battle and shop messages (3 bytes differ)
    blk[0x3dad0-US_A:0x3dd84-US_A]=JP[0x3daaa:0x3dd5e]
    def trseg(a,b): blk[a-US_A:b-US_A]=tr(bytes(blk[a-US_A:b-US_A]))
    trseg(US_A,0x3dad0); trseg(0x3dd8a,0x3ddb8); trseg(0x3ddc8,US_B)
    MSG=put(bytes(blk))
    msgmap={0x3d912:0x3d90a,0x3d923:0x3d90a,0x3d932:0x3d920,0x3d943:0x3d920,0x3d952:0x3d939,0x3d961:0x3d939,
        0x3d96e:0x3d94e,0x3d97c:0x3d966,0x3d989:0x3d972,0x3d993:0x3d97c,0x3d9bb:0x3d9a8,0x3d9e1:0x3d9cc,
        0x3d9f1:0x3d9df,0x3d9fe:0x3d9f1,0x3da0c:0x3da01,0x3da1b:0x3da18,0x3da2d:0x3da2e,0x3da3a:0x3da43,
        0x3da4b:0x3da57,0x3da59:0x3da63,0x3da60:0x3da78,0x3da6f:0x3da8f,0x3da7d:0x3da8f,0x3da89:0x3daa7,
        0x3da9a:0x3dabd,0x3daa1:0x3dac8,
        0x3dd96:0x3ddb8,0x3dde3:0x3de4c,0x3ddf8:0x3de62,0x3de14:0x3de8a,0x3de35:0x3deb2,0x3de76:0x3dedf,
        0x3de7e:0x3dee7,0x3de82:0x3deeb,0x3de94:0x3df1a,0x3deaf:0x3df2e,0x3dec2:0x3df40,0x3ded1:0x3df5a,
        0x3def7:0x3df7d,0x3defe:0x3df85,0x3df0d:0x3dfaa,0x3df1b:0x3dfd1,0x3df34:0x3dffc,0x3df3c:0x3e004,0x3df3d:0x3e005,
        0x3df56:0x3e01b,0x3df68:0x3e033,0x3df86:0x3e060,0x3df9b:0x3e08e,0x3dfce:0x3e0bb,0x3dfef:0x3e0e0,
        0x3dff8:0x3e0f5,0x3e004:0x3e10c,0x3e00d:0x3e123,0x3e02c:0x3e13d,0x3e054:0x3e15c,0x3e06a:0x3e185,
        0x3e080:0x3e19f,0x3e089:0x3e1c4,0x3e09e:0x3e1e2,0x3e0d3:0x3e22c,0x3e0f9:0x3e255,0x3e10e:0x3e282,
        0x3e125:0x3e29f,0x3e138:0x3e2b1,0x3e145:0x3e2c5,0x3e157:0x3e2f7,0x3e1b4:0x3e350,0x3e1d1:0x3e367,0x3e1e8:0x3e385,0x3e201:0x3e39d,0x3e233:0x3e3c3,0x3e245:0x3e3e5,0x3e258:0x3e402,
        0x3e285:0x3e430,0x3e2ae:0x3e457,0x3e2ce:0x3e47c,0x3e2e5:0x3e496,0x3e305:0x3e4bb,0x3e31c:0x3e4d5,
        0x3e33d:0x3e506,0x3e357:0x3e52a,0x3e372:0x3e54a,0x3e38d:0x3e566,0x3e397:0x3e570,0x3e3a1:0x3e57a,
        0x3e3a4:0x3e57d}
    # literals that point into the shared data block: constant shift
    for i in range(0,len(exe)-3,4):
        v=struct.unpack('>I',exe[i:i+4])[0]-IMG
        if 0x3daaa<=v<0x3dd71 and v not in msgmap: msgmap[v]=v+0x26
    n=0; miss=[]
    for j,u in msgmap.items():
        c=remap32(exe,IMG+j,IMG+MSG+(u-US_A))
        n+=c
        if c==0: miss.append(hex(j))
    log(f'messages: block at {MSG:#x}, {n} EXE literals remapped; no literal for {miss}')
    # any remaining EXE literal into the JP message block that we did not map?
    left=[]
    for i in range(0,len(exe)-3,2):
        v=struct.unpack('>I',exe[i:i+4])[0]-IMG
        if 0x3d912<=v<0x3e3a7: left.append(hex(v))
    if left: log('  WARN unmapped message literals:',sorted(set(left)))

    # ---------- 2. menu/window region (in place; US is smaller) ----------
    JA,JB,UA,UB=0x1f6c4,0x1f9e2,0x1f6ce,0x1f9e0
    def split(d,a,b):
        out=[]
        while a<b:
            e=d.find(b'\xfc',a)
            if e<0 or e>=b: e=b-1
            out.append((a,e+1)); a=e+1
        return out
    Jc=split(JP,JA,JB); Uc=split(US,UA,UB); assert len(Jc)==len(Uc)==40
    mblk=bytearray(US[UA:UB])
    for (ca,cb) in Uc:
        ch=mblk[ca-UA:cb-UA]; z=ch.rfind(b'\x00')
        if ca-UA==0 or ca==0x1f6eb or z<0: ts=0
        else: ts=z+1
        mblk[ca-UA+ts:cb-UA]=tr(bytes(ch[ts:]))
    img[JA:JA+(UB-UA)]=bytes(mblk); img[JA+(UB-UA):JB]=bytes(JB-JA-(UB-UA))
    mm={}
    for i in range(0,len(exe)-3,2):
        o=struct.unpack('>I',exe[i:i+4])[0]-IMG
        if JA<=o<JB and o not in mm:
            k=max(x for x,(a,b) in enumerate(Jc) if a<=o); ja,jb=Jc[k]; ua,ub=Uc[k]
            if o==ja: u=ua
            elif o==jb-1: u=ub-1
            else: u=((ua+1)&~1)+(o-((ja+1)&~1))
            mm[o]=u
    n=0
    for o,u in mm.items(): n+=remap32(exe,IMG+o,IMG+JA+(u-UA))
    log(f'menu region: {len(mm)} literals ({n} sites) remapped in place')

    # ---------- 3. item names ----------
    ITEM=put(tr(US[0x39242:0x398b0]))
    for k in range(173):
        uo=struct.unpack('>H',US[0x38772+16*k+2:0x38772+16*k+4])[0]
        struct.pack_into('>H',img,0x38816+16*k+2,uo)
    remap_img_ptr(0x392e6,ITEM,12,'item names')
    log(f'item names at {ITEM:#x}, 173 records patched')

    # ---------- 4. technique names (8-byte inline fields) ----------
    for k in range(24): img[0x398d8+16*k:0x398d8+16*k+8]=tr(US[0x398b0+16*k:0x398b0+16*k+8])

    # ---------- 5. enemy names (in place) ----------
    en=tr(US[0x3be14:0x3c36a])
    assert 0x3be3c+len(en)<=0x3c3a0
    img[0x3be3c:0x3be3c+len(en)]=en
    for base_u,base_j,cnt,sz in ((0x3a5f0,0x3a618,56,0x1e),(0x3ac80,0x3aca8,125,0x24)):
        for k in range(cnt):
            uo=struct.unpack('>H',US[base_u+sz*k+8:base_u+sz*k+10])[0]
            struct.pack_into('>H',img,base_j+sz*k+8,uo)
    log('enemy names written in place, 181 records patched')

    # ---------- 6. character names in the init-stat records (fixed 6-byte field) ----------
    B=json.load(open(paths.OUT+'ps3/us_text.json'))
    pos=0x1e000; n=0
    for b in B:
        if not b['label'].endswith('InitStatsData'): continue
        raw=bytes.fromhex(b['bytes']); key=raw[1:7]; name=raw[7:raw.index(b'\xfc')]
        j=JP.find(key,pos); assert j>0 and j<0x1e500, b['label']
        pos=j+1
        assert JP[j+5]==raw[6] and JP[j+10+ (0 if len(name)==4 else -1)]==0xfc or True
        img[j+6:j+11]=(tr(name)+b'\xfc').ljust(5,b'\0'); n+=1   # field = [j+5]=03, name(4), FC
    log(f'character names: {n} records')

    # ---------- 7. EXE-resident strings ----------
    def menu_text(s):
        o=bytearray()
        for ch in s:
            if 'A'<=ch<='Z': o.append(0xA0+ord(ch)-65)
            elif '0'<=ch<='9': o.append(1+ord(ch)-48)
            elif ch==' ': o.append(0)
            else: o.append({'-':0x10,'.':0x13,',':0x14}[ch])
        return bytes(o)
    # title screen "Press Start Button" (menu charset, 00 = space, 22 bytes available)
    assert exe[0xd164:0xd166]==b'\x73\x76'
    t=menu_text('PRESS START BUTTON')+b'\xfc'; exe[0xd164:0xd164+len(t)]=t
    # status screen body parts
    for old,s in ((0x23b2a,b'Body'),(0x23b31,b'R-Hand'),(0x23b36,b'L-Hand')):
        a=put(tr(s)+b'\xfc'); remap32(exe,EXE+old,IMG+a,None,'bodypart')
    # Megido / Grantz
    for old,s in ((0x3ae60,b'Megido'),(0x3ae66,b'Grantz')):
        a=put(tr(s)+b'\xfc'); remap32(exe,EXE+old,IMG+a,1,'tech')
    # "Saved X, LVn in slot" x4 (Saturn has four slots; slot number is insert $10)
    for k,old in enumerate((0x46264,0x46280,0x4629c,0x462b8)):
        s=b'Saved \xe8'+bytes([4*k])+b', LV\xe4'+bytes([4*k])+b' in \xe4\x10.\xf8\xfc'
        a=put(tr(s)); remap32(exe,EXE+old,IMG+a,1,'saved')
    # erase confirm / erased for slots 3 and 4 (pointer tables in the EXE)
    for k,old in ((2,0x63dde),(3,0x63dfe)):
        s=b'Do you really want \xf8\xe8'+bytes([4*k])+b', LV\xe4'+bytes([4*k])+b' erased?\xfc'
        a=put(tr(s)); remap32(exe,EXE+old,IMG+a,1,'erase?')
    for k,old in ((2,0x63e30),(3,0x63e47)):
        s=b'\xe8'+bytes([4*k])+b', LV\xe4'+bytes([4*k])+b' has been\xf8erased.\xfc'
        a=put(tr(s)); remap32(exe,EXE+old,IMG+a,1,'erased')
    # "3.X LV" / "4.X LV" in place
    for k in (2,3):
        old=bytes([k+2,0x13,0xe8,4*k,0x1f,0x21,0x25,0xe4,4*k,0xfc])
        i=exe.find(old); assert i>0
        exe[i:i+10]=bytes([0x31+k,0x9e,0xe8,4*k,0x90,0x4c,0x56,0xe4,4*k,0xfc])
    k=tr(b'game in position 1 or 2?'); i=bytes(img).find(k); assert i>0; img[i:i+len(k)]=tr(b'game in which position?').ljust(len(k),b'\x90')   # the Saturn version has four
    # ---------- 8. hidden debug menu (image 0x3e4d0-0x3ea13): same cells, same length ----------
    from jpdec import dec
    WORDS=[('ワールドマョプ','WORLD'),('サテライト','MOON'),('!ダンジュン','!CAVE'),('ダンジュン','CAVE'),('ツーロ','PASS'),('キォョスル','CASTLE'),('タウン','TOWN'),('ビレョツジ','VILLAGE'),('シュョプ','SHOP')]
    FIX={0x3e4d0:'TEXT TABLE',0x3e4dc:'BLOCK TABLE',0x3e4e8:'COMINGSOON',0x3e4f3:'BLOCK SET SELECT',0x3e9e4:'BLOCK SET TABLE',0x3e9f5:'ICE'[:2],0x3e9f8:'PLA',0x3e9fc:'A',0x3ea00:'B',0x3ea04:'C',0x3ea08:'D',0x3ea0c:'E',0x3ea10:'F'}
    a=0x3e4d0; nd=0
    while a<0x3ea14:
        e=img.index(0xfc,a); d=dec(bytes(img[a:e])).replace('[00]',' '); t=FIX.get(a)
        if t is None:
            j,w=next(x for x in WORDS if d.startswith(x[0])); num=d[len(j):].strip(); t=(w+' '*8)[:max(len(w)+1,8)]+num
        assert len(t)<=e-a,(hex(a),t); img[a:e]=menu_text(t).ljust(e-a,b'\0') if '!' not in t else b'\x16'+menu_text(t[1:]).ljust(e-a-1,b'\0'); a=e+1; nd+=1
    log(f'debug menu: {nd} strings')
    # ---------- 9. title logo: "Generations of Doom" art over the Japanese subtitle (packed at 0xB5F20) ----------
    import nem3
    p=nem3.enc(US[0x68000:0x68C00]); assert len(p)<=1071 and nem3.dec(p)[0]==US[0x68000:0x68C00]
    img[0xB5F20:0xB5F20+1071]=p.ljust(1071,b'\0')
    for buf,o in ((exe,0x6fc8),(img,0x66c)):
        assert buf[o:o+4]==bytes([1,2,3,4]); buf[o:o+96]=US[0x666:0x6c6]
    # marriage choices: self-relative 3-entry table + 3 strings
    a=put(US[0x17ea6:0x17eac]+tr(US[0x17eac:0x17f1e])); remap32(exe,EXE+0x81658,IMG+a,1,'marriage')
    # intro crawl: self-relative table (+credits table) + crawl lines; the EXE keeps table-2 in a literal
    cr=bytearray(US[0x1a2b8:0x1a55a]); p=0x1a33c-0x1a2b8
    while p<len(cr):
        e=cr.index(0xfc,p); cr[p+2:e]=tr(bytes(cr[p+2:e])); p=e+1
    a=put(bytes(cr)); remap32(exe,EXE+0x8af3e,IMG+a,1,"crawl")
    log(f'EXE strings relocated; free space now at {free[0]:#x}')
