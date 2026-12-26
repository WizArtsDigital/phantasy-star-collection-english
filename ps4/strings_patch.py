"""Replace the Japanese window/menu strings in chunk 3 (VDP2 0x25E5F800) with the US ones.
The strings form the tail of chunk 3 (from the first WinTiles string to the end), so the tail is
rebuilt sequentially and every pointer into it is remapped."""
import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import json,struct,bisect
from collections import Counter
TITLE1=["The long, long struggle of","ancient times had ended...","The victor sacrificed","the vanquished to heaven.",
"Four bells tolled.","Four torches were lit.","And the world went on","for thousands of years...",""]
TITLE2=["The Algo solar system,","somewhere in space...","","Once a brilliant","civilization flourished","here. Its people devoted",
"themselves to art and","science, and life was","prosperous and good.","","Then disaster struck.","The system-wide manager,",
"'Mother Brain,' was","destroyed, and so was the","first planet, Parma.","Over 90% of the people","died, and the advanced",
"culture was lost.","","Society declined until","only a few scattered","groups even remembered","that better times had",
"once existed.","A thousand years passed.","","At last, civilization is","rising again across Algo.","People once more dream of",
"an easier life, and old","knowledge is rediscovered.","But just as things look","brighter, beyond a door",
"long thought closed,","a dark and very ancient","evil stirs..."]
assert all(len(l)<=26 for l in TITLE1+TITLE2) and len(TITLE2)<=36, (max(map(len,TITLE2)),len(TITLE2))
def us_text(t):
    from merge import enc
    return enc(t.replace('%','<3F>').replace('"','<3D>'))
WINCH={' ':0,'-':0x31,'!':0x32,'?':0x33,':':0x34,'.':0x53,"'":0x54,',':0x55}
WINCH['_']=0x7f
def win_text(t):
    out=bytearray()
    for c in t:
        if 'A'<=c<='Z': out.append(ord(c)-64)
        elif 'a'<=c<='z': out.append(ord(c)-96+56)
        elif '0'<=c<='9': out.append(27+ord(c)-48)
        else: out.append(WINCH[c])
    return bytes(out)
# single-line rewrites, each within the JP cell budget (JP windows for these are one line high)
ONE_LINE={
 'loc_2AA098':"Pack is full!", 'loc_2AA132':" drop?", 'loc_2AA14C':" dropped.", 'loc_2AA162':" locked!|!!",
 'loc_2AA1D2':"Too dangerous here!", 'loc_2AA28C':"Don't waste it here!", 'loc_2AA2AA':"Don't waste it here!",
 'loc_2AA304':" macro reset. OK?", 'loc_2AA334':" macro set. OK?", 'loc_2AA356':"Need a party!",
 'WinTiles_DeadString':" is near death...", 'WinTiles_PerishString':"The party fell...", 'loc_2AA470':"Only you!",
 'loc_2AA522':"Can't save here.", 'loc_2AA638':"<fd>Buttons changed.", 'loc_2AA75A':"Drop an item.",
 'loc_2AA776':"You may need this.", 'loc_2AA796':"Really drop it?", 'loc_2AA7FC':"Give up?",
 'loc_2AA84A':" can't use Tech", 'loc_2AA876':" nears death.", 'loc_2AA896':"You feel lighter.",
 'loc_2AAA06':" has no Skill", 'loc_2AAA26':"No uses left", 'loc_2AAA60':" it is.",
}
def apply(final, ents, bind_orig, DISC, encode_dia, log=print):
    r=json.load(open(paths.OUT+'ps4/strings.json'))
    idx0=open(DISC+'PS4/PS4BIND.IDX','rb').read()
    v0=struct.unpack('>%dI'%(len(idx0)//4), idx0); ents0=[(v0[i]*2048,v0[i+1]) for i in range(0,len(v0),2)]
    starts=[e[0] for e in ents0]
    # --- locate in the ORIGINAL bind (positions are unchanged in `final` for chunks not relocated... chunk 3 not moved yet)
    L=[]
    for lab,line,jp,us,kind in r:
        jb=bytes.fromhex(jp); hits=[]
        i=bind_orig.find(jb)
        while i>=0: hits.append(i); i=bind_orig.find(jb,i+1)
        ub=bytes.fromhex(us)
        if lab in ONE_LINE:   # JP window is one line; the US text has a newline the JP code cannot show
            t=ONE_LINE[lab]; ub=bytearray()
            for part in t.split('|'):
                if part.startswith('<fd>'): ub+=b'\xfd'; part=part[4:]
                ub+=win_text(part)+jb[-1:]
            ub=bytes(ub)
        if lab=='loc_2AE1AE': ub=ub.replace(b'\xfc',b'\xfb\xfb')   # buy/sell: JP uses FB FB between the two
        if lab=='loc_2A9F1A': ub=win_text(' - erase')+b'\xfc'+win_text('this file?')+b'\xfe'      # follows '1:LV 1' in the same window
        if lab=='TitleText': ub=b'\xff'.join(us_text(l) for l in TITLE1)+b'\xff'
        if lab=='TitleText2': ub=b'\xff'.join(us_text(l) for l in TITLE2)+b'\xff'*(46-len(TITLE2)+1)
        if kind=='dia':
            from pairs import titlecase_codes
            if not lab.startswith('TitleText'): ub=titlecase_codes(ub)
            ub=encode_dia(ub)
        if not hits and jb.count(b'\xff')>1:
            # several messages under one label, with alignment bytes between them: place each one by itself
            js=[x+b'\xff' for x in jb.split(b'\xff')[:-1]]; us_=[x+b'\xff' for x in ub.split(b'\xff')[:-1]]; p=bind_orig.find(js[0]); assert p>=0 and bind_orig.find(js[0],p+1)<0,lab
            for k,(a,b) in enumerate(zip(js,us_)):
                q=bind_orig.find(a,p); assert 0<=q-p<=1 or k==0 and q==p,(lab,k,q-p); p=q+len(a)
                if a!=b: L.append((lab+('#%d'%k if k else ''),line,a,b,[(q,bisect.bisect_right(starts,q)-1)]))
            log('split into separate messages:',lab); continue
        L.append((lab,line,jb,ub,[(h,bisect.bisect_right(starts,h)-1) for h in hits]))
    blockchunk={}
    for lab,line,jb,ub,cand in L:
        if len(cand)==1: blockchunk.setdefault(line,Counter())[cand[0][1]]+=1
    located=[]  # (chunk, rel, jb, ub, lab)
    lastrel={}
    for lab,line,jb,ub,cand in L:
        pref=blockchunk.get(line,Counter()).most_common(1)
        c=[x for x in cand if pref and x[1]==pref[0][0]] or cand
        if len(c)>1:
            # pick the candidate closest after the previous string of the same block
            prev=lastrel.get(line)
            if prev is not None:
                after=[x for x in c if x[0]>=prev]
                c=[min(after or c,key=lambda x:abs(x[0]-prev))]
            else: c=c[:1]
        if not c: log('string not found:',lab); continue
        off,n=c[0]; rel=off-ents0[n][0]
        lastrel[line]=off+len(jb)
        located.append((n,rel,jb,ub,lab))
    # ---------------- chunk 6: window font + Title art table + its long strings ----------------
    N6=6; B6=0x002C0000
    o6,s6=ents[N6]; c6=bytearray(final[o6:o6+s6])
    tail=bytearray()
    def add6(data):
        nonlocal tail
        while (len(c6)+len(tail))%4: tail.append(0)
        a=B6+len(c6)+len(tail); tail+=data; return a
    usfont=open(paths.PS4DIS+'graphics/font/Font nemesis.bin','rb').read()
    fontaddr=add6(usfont)
    # Title_ArtPtrs: 00c8 ptr 00d1 ptr 00dc ptr 0680 ptr 07c0 ptr ffff
    tbl_rel=0xEE8
    assert c6[tbl_rel:tbl_rel+2]==b'\x00\xc8' and c6[tbl_rel+30:tbl_rel+32]==b'\xff\xff', c6[tbl_rel:tbl_rel+32].hex()
    newtbl=bytes(c6[tbl_rel:tbl_rel+30])+struct.pack('>HI',0x0681,fontaddr)+b'\xff\xff'
    tbladdr=add6(newtbl)
    # long strings of chunk 6 -> tail
    remap6={B6+tbl_rel:tbladdr}
    for n,rel,jb,ub,lab in located:
        if n==N6 and len(ub)>len(jb):
            remap6[B6+rel]=add6(ub); log('chunk6 string relocated:',lab)
    # ---------------- chunk 3 tail rebuild ----------------
    N=3; BASE=0x25E5F800
    o3,s3=ents[N]
    c3=bytearray(final[o3:o3+s3])
    pass
    items=sorted([(rel,jb,ub,lab) for n,rel,jb,ub,lab in located if n==N])
    R0=min(rel for rel,jb,ub,lab in items if rel>0x1a000)   # ProfessionNameData (0x19650) handled in place
    newtail=bytearray(); offmap={}
    pos=R0; k=0
    bystart={rel:(jb,ub,lab) for rel,jb,ub,lab in items if rel>=R0}
    # VDP2 above 0x25E7E000 is used by the game (field and battle), so chunk 3 must stay below 0x1E800 bytes.
    # Field-only strings that do not fit are moved to the end of chunk 6 (LWRAM, field data).
    MOVE3={'InventoryDescriptions2'}; moved3={}
    while pos<s3:
        if pos in bystart:
            jb,ub,lab=bystart[pos]
            if lab in MOVE3:
                moved3[BASE+pos]=add6(ub); log('chunk3 string moved to chunk 6:',lab,len(ub))
                for d in range(len(jb)): offmap[pos+d]=len(newtail)
                pos+=len(jb); continue
            for d in range(len(jb)): offmap[pos+d]=len(newtail)+min(d,len(ub)-1)
            newtail+=ub
            if len(newtail)&1: newtail.append(0)
            pos+=len(jb)
        else:
            offmap[pos]=len(newtail); newtail.append(c3[pos]); pos+=1
    offmap[s3]=len(newtail)
    # in-place strings below R0 (must fit)
    for rel,jb,ub,lab in items:
        if rel<R0:
            if len(ub)<=len(jb): c3[rel:rel+len(ub)]=ub; c3[rel+len(ub):rel+len(jb)]=bytes(len(jb)-len(ub))
            else: log('chunk3 in-place string too long:',lab)
    newc3=bytes(c3[:R0])+bytes(newtail)
    log('chunk3 tail: %d -> %d bytes, chunk %d -> %d (VDP2 limit %d)'%(s3-R0,len(newtail),s3,len(newc3),0x80000-0x5F800))
    assert len(newc3)<=0x1E800, len(newc3)
    # ---------------- pointer remap ----------------
    lo=BASE+R0; hi=BASE+s3
    def remap_buf(buf):
        n=0
        for i in range(0,len(buf)-3,2):
            V=struct.unpack('>I',buf[i:i+4])[0]
            if V in moved3: buf[i:i+4]=struct.pack('>I',moved3[V]); n+=1
            elif lo<=V<hi:
                buf[i:i+4]=struct.pack('>I',BASE+R0+offmap[V-BASE]); n+=1
        return n
    total=0
    newc3=bytearray(newc3); total+=remap_buf(newc3)
    for n in list(range(0,3))+list(range(4,78))+[456,457,462]:
        o,s=ents[n]; b=bytearray(final[o:o+s]); k=remap_buf(b)
        if k: final[o:o+s]=b; total+=k
    log('chunk3 pointers remapped:',total)
    # (chunk 3 is placed below, after the relocated battle strings are appended to it)
    # ---------------- other chunks: in place when they fit, else relocated ----------------
    # load bases: 456 = battle text (HWRAM 0x06019000, 4768 free bytes up to PS4.EXE at 0x0601D000),
    # 462 = enemy/skill names, loaded per battle to VDP2 0x25E6B66C (found in a battle memory dump),
    # 11/38 = field overlays at 0x060D0000 (slot >= 30148 bytes, so they can simply grow).
    BASEN={456:0x06019000,462:0x25E6B66C,11:0x060D0000,38:0x060D0000}
    stats=Counter(); greloc={}   # old absolute address -> new absolute address
    ext={}                       # chunk -> bytearray of appended data
    def place(dst, data):
        if dst in (456,462):
            # Battle-only text. Chunk 462 (enemy/skill names) is loaded for each battle into VDP2 VRAM at
            # 0x25E6B66C, on top of chunk 3's field graphics (which the field reloads afterwards); the VRAM
            # right after it is not touched by the battle, so the long strings are appended to chunk 462.
            # (The HWRAM slot below PS4.EXE is zeroed by the battle, the VRAM top is used by it, and LWRAM
            # 0x2D2000+ holds battle code.)
            dst=462
        o,s=ents[dst]; e=ext.setdefault(dst,bytearray())
        while (s+len(e))%4: e.append(0)
        a=BASEN[dst]+s+len(e); e+=data; return a
    # chunk 456 (battle text): the JP code reaches several of these by adjacency (+2 after a one-glyph
    # particle, lists scanned across labels), so the whole string area is rebuilt as ONE block in the
    # original order and appended to chunk 462 (loaded for every battle).
    def hs(t): return win_text(t).replace(b'\x7f',b'\x57')+b'\xff'
    FIX456={'loc_27E5B0': lambda ub: b'\x00'+ub,                       # JP prints '<name>' first -> 'Alys Victory!'
            'loc_27E798': lambda ub: b'\x00\xff'+ub,                    # JP: 'を' FF text  (code prints +0 then +2)
            'loc_27E7AA': lambda ub: b'\x00\xff'+win_text('Want to discard?')+b'\xff',
            'loc_27E7C6': lambda ub: b'\x00\xff'+ub,
            # Level-up lines: the JP code writes the number at the FIRST blank cell (the US code skips to the gap
            # after "is").  Use the invisible tile $6D7 (code $57) for the inner spaces so the first real blank is
            # the number column: "Strength is 1 UP", "Max HP is  3 UP".
            'loc_27E7FE': lambda ub: hs('Strength_is   UP'), 'loc_27E810': lambda ub: hs('Mental_is   UP'),
            'loc_27E820': lambda ub: hs('Agility_is   UP'),  'loc_27E830': lambda ub: hs('Dexterity_is   UP'),
            'loc_27E842': lambda ub: hs('Max_HP_is    UP'),  'loc_27E852': lambda ub: hs('Max_TP_is    UP')}
    o456,s456=ents[456]; c456=bytes(final[o456:o456+s456])
    rows=sorted((rel,jb,ub,lab) for n,rel,jb,ub,lab in located if n==456)
    blk=bytearray(); pos=rows[0][0]; new456={}
    for rel,jb,ub,lab in rows:
        if rel>pos: blk+=c456[pos:rel]            # unlabeled bytes between strings, kept verbatim
        if rel%2==0 and len(blk)%2: blk.append(0)  # keep the JP 'even' alignment of the label
        if lab in FIX456: ub=FIX456[lab](ub)
        new456[lab]=(BASEN[456]+rel, len(blk)); blk+=ub; pos=rel+len(jb)
    a456=place(462,bytes(blk))
    for lab,(olda,off) in new456.items(): greloc.setdefault(456,{})[olda]=a456+off
    stats[('block',456)]=len(rows)
    for n,rel,jb,ub,lab in located:
        if n==N or n==38 or n==456 or lab.startswith(('Ippo','GakiChan')): continue
        o,s=ents[n]
        if bytes(final[o+rel:o+rel+len(jb)])!=jb: stats[('mismatch',n)]+=1; continue
        if len(ub)<=len(jb):
            final[o+rel:o+rel+len(ub)]=ub; final[o+rel+len(ub):o+rel+len(jb)]=bytes(len(jb)-len(ub)); stats[('inplace',n)]+=1
        elif n in BASEN:
            dst=456 if n==462 else n
            greloc.setdefault(n,{})[BASEN[n]+rel]=place(dst,ub); stats[('relocated',n)]+=1
        else: stats[('toolong',n)]+=1; log('toolong',n,lab)
    # chunk 38: the guild texts are the chunk tail (rel 0xF14..), indexed by a word table at 0xF04
    o38,s38=ents[38]; c38=bytearray(final[o38:o38+s38])
    g38=sorted((rel,jb,ub,lab) for n,rel,jb,ub,lab in located if n==38)
    R=g38[0][0]; assert R==0xF14 and c38[0xF04:0xF06]==b'\x00\x10'
    tail38=bytearray(); newrel={}
    for rel,jb,ub,lab in g38:
        assert bytes(c38[rel:rel+len(jb)])==jb
        if len(tail38)&1: tail38.append(0)
        newrel[rel]=R+len(tail38); tail38+=ub
    for k,(rel,jb,ub,lab) in enumerate(g38[:8]):
        c38[0xF04+2*k:0xF06+2*k]=struct.pack('>H',newrel[rel]-0xF04)
    greloc.setdefault(38,{})[0x060D0000+g38[8][0]]=0x060D0000+newrel[g38[8][0]]   # GuildText_ListingPending (literal)
    newc38=bytes(c38[:R])+bytes(tail38)
    assert len(ext.get(38,b''))==0
    # apply the relocations: remap exact literals everywhere, then re-place grown chunks at the end of the file
    # overlays 7..77 all load at 0x060D0000, so a literal is only meaningful inside its own overlay:
    # remap 11's and 38's addresses only inside those chunks; 456/462 addresses everywhere except overlays.
    def greloc_buf(buf,table):
        k=0
        for i in range(0,len(buf)-3,2):
            V=struct.unpack('>I',buf[i:i+4])[0]
            if V in table: buf[i:i+4]=struct.pack('>I',table[V]); k+=1
        return k
    gl={}; gl.update(greloc.get(456,{})); gl.update(greloc.get(462,{}))
    kk=0
    for n in range(len(ents)):
        if n in (3,38): continue
        table=greloc.get(n,{}) if 7<=n<=77 else gl
        if not table: continue
        o,s=ents[n]; b=bytearray(final[o:o+s]); k=greloc_buf(b,table)
        if k: final[o:o+s]=b; kk+=k
    newc38=bytearray(newc38); kk+=greloc_buf(newc38,greloc.get(38,{}))
    # chunk 458 = LZSS-compressed battle code (PS4.EXE stream method 1, decompressed to LWRAM 0x2C7420):
    # it holds the enemy-name / enemy-skill-name window code -> decode, remap, re-encode
    import lzss1
    o,s=ents[458]; d458,_=lzss1.dec(bytes(final[o:o+s])); d458=bytearray(d458)
    k=greloc_buf(d458,gl); kk+=k
    newc458=lzss1.enc(bytes(d458))
    assert lzss1.dec(newc458)[0]==bytes(d458) and len(newc458)<=0x2B7B00-0x2A4000
    log('chunk 458 (compressed battle code): literals patched',k,'size',s,'->',len(newc458))
    log('other chunks:',dict(stats),'relocation literals patched:',kk,'ext sizes',{k:len(v) for k,v in ext.items()})
    assert ents[456][1]+len(ext.get(456,b''))<=0x4000, 'chunk 456 overflow'
    assert len(newc3)<=0x1E800, len(newc3)
    log('chunk 3 final size',len(newc3),'of',0x1E800)
    for n,data in list(ext.items())+[(38,None),(N,None),(458,None)]:
        o,s=ents[n]
        newc=newc38 if n==38 else bytes(newc3) if n==N else newc458 if n==458 else bytes(final[o:o+s])+bytes(data)
        nextsec=(len(final)+2047)//2048
        final+=bytes(nextsec*2048-len(final))
        ents[n][0]=len(final); ents[n][1]=len(newc)
        final+=newc; final+=bytes((-len(final))%2048)
    # ---------------- Tornado Dagger name offset (battle code, chunk 457) ----------------
    # From ItemID $50 on, the item-name lookup adds a constant: JP ItemName_TorndDagger-InventoryNames+2 = 0x2DD.
    # The US table (as rebuilt above, even-padded) puts TorndDagger at +0x330 (US code: +815+1).
    o,s=ents[457]
    for off in (0x23538,0x29498):
        assert bytes(final[o+off:o+off+4])==b'\x00\x00\x02\xdd', final[o+off:o+off+4].hex()
        final[o+off:o+off+4]=b'\x00\x00\x03\x30'
    log('Tornado Dagger offset constant patched (2 sites)')
    # JP battle code steps through the COMD/MACR/RUN and ATTAC/OPTIN/RUN lists with JP entry lengths
    # (add #8 / add #6 and add #6 / add #7); the US lists are 7/7 and 6/6 bytes.
    for off,old,new in ((0x203a8,b'\x72\x08',b'\x72\x07'),(0x203d8,b'\x72\x06',b'\x72\x07'),(0x2081c,b'\x72\x07',b'\x72\x06')):
        assert bytes(final[o+off:o+off+2])==old, (hex(off),final[o+off:o+off+2].hex())
        final[o+off:o+off+2]=new
    # EXP number column after "Each got": JP draws it at $FFFF08A0, US at $FFFF08A8 (4 cells further right)
    for off in (0x26c64,0x26c80):
        assert bytes(final[o+off:o+off+4])==b'\x00\x2f\x08\xa0'
        final[o+off:o+off+4]=b'\x00\x2f\x08\xa8'
    log('battle menu list strides + EXP column patched')
    # JP-only: after a level-up "Technique <name>" the battle code appends window tile $E6AD (JP '!')
    # by scanning back over blanks; the US font has no '!' there and the US text ends in "has been mastered!",
    # so write a blank tile ($E680) instead ("Tsu8" bug).
    assert bytes(final[o+0x2a500:o+0x2a504])==b'\x00\x00\xe6\xad'
    final[o+0x2a500:o+0x2a504]=b'\x00\x00\xe6\x80'
    log('level-up tech name trailing tile patched')
    c6=bytearray(final[o6:o6+s6])     # take it now: with the in-place strings and every pointer remap applied above
    newc6=bytes(c6)+bytes(tail)
    cnt=0
    def remap6_buf(buf):
        nonlocal cnt
        for i in range(0,len(buf)-3,2):
            V=struct.unpack('>I',buf[i:i+4])[0]
            if V in remap6: buf[i:i+4]=struct.pack('>I',remap6[V]); cnt+=1
    newc6=bytearray(newc6); remap6_buf(newc6)
    for n in list(range(0,3))+list(range(4,6))+list(range(7,78))+[457]:
        o,s=ents[n]; b=bytearray(final[o:o+s]); before=cnt; remap6_buf(b)
        if cnt!=before: final[o:o+s]=b
    log('chunk6 pointers remapped:',cnt,'new size',len(newc6))
    nextsec=(len(final)+2047)//2048
    final+=bytes(nextsec*2048-len(final))
    ents[N6][0]=len(final); ents[N6][1]=len(newc6)
    final+=newc6; final+=bytes((-len(final))%2048)
    return located
