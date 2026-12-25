import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
HERE=_os.path.dirname(_os.path.abspath(__file__))
import json,struct,re
import jptext
U=open(paths.PS1_US,'rb').read(); J=open(paths.DISC+'PS1/PS.COM','rb').read()
msgs=json.load(open(paths.OUT+'ps1/jp_msgs.json'))
jpidx=set(struct.unpack('<H',J[0x80b2+2*i:0x80b4+2*i])[0] for i in range(341))
sysm=[(l,a,bytes.fromhex(h)) for l,a,h in msgs if a not in jpidx]
tab=[struct.unpack('<H',U[0xba81+2*i:0xba83+2*i])[0] for i in range(128)]
words=[U[v:U.index(b'e',v)] for v in tab]
def expand(s):
    o=bytearray()
    for b in s:
        if b>=0x80: o+=words[b-0x80]
        else: o.append(b)
    return bytes(o)
blk=U[0x33100:0x33ff8]; start=blk.find(b'[ DODGES'); us=[]; i=start
while i<len(blk):
    j=i
    while j<len(blk) and blk[j] not in (0x62,0x63,0x65,0x64): j+=1
    if j>=len(blk): break
    us.append((0x33100+i,blk[i:j+1])); i=j+1
# story texts kept in bank 2 after the dialogue (US moved them there)
tail=U[0xb44e:0xba81]; i=U.index(b'e',0xb44e)+1-0xb44e
while i<len(tail):
    j=i
    while j<len(tail) and tail[j] not in (0x62,0x63,0x65,0x64): j+=1
    if j>=len(tail): break
    us.append((0xb44e+i,tail[i:j+1])); i=j+1
JF={0x4f:'P',0x50:'M',0x51:'I',0x52:'N',0x57:'c',0x58:'e',0x56:'b'}
UF={0x5b:'P',0x5c:'M',0x5d:'I',0x5e:'N',0x63:'c',0x65:'e',0x62:'b',0x64:'c'}
def feat(b,F): return ''.join(F.get(x,'') for x in b)
jf=[feat(m[2],JF) for m in sysm]; uf=[feat(m[1],UF) for m in us]
# manual overrides: JP index -> US index (or None)
OV=json.load(open(HERE+'/sys_overrides.json')) 
pairs=[]; i=0; j=0
while i<len(sysm) and j<len(us):
    if str(i) in OV:
        v=OV[str(i)]
        if v is None: pairs.append((i,None)); i+=1; continue
        pairs.append((i,v)); i+=1; j=v+1; continue
    if jf[i]==uf[j]: pairs.append((i,j)); i+=1; j+=1; continue
    # lookahead: skip JP?
    if i+1<len(sysm) and jf[i+1]==uf[j] and not (j+1<len(us) and jf[i]==uf[j+1]):
        pairs.append((i,None)); i+=1; continue
    if j+1<len(us) and jf[i]==uf[j+1]:
        pairs.append((i,j+1)); i+=1; j+=2; continue
    pairs.append((i,j)); i+=1; j+=1   # mismatch, pair anyway (flag)
while i<len(sysm): pairs.append((i,None)); i+=1
if __name__=='__main__':
    for i,j in pairs:
        l,a,b=sysm[i]
        flag='' if j is None or jf[i]==uf[j] else '!!'
        print('%3d %3s %2s %-34s %-44s | %s'%(i,j if j is not None else '-',flag,l[:34],jptext.dec(b)[:44],expand(us[j][1]).decode('latin1')[:70] if j is not None else ''))
