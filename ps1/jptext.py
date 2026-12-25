"""Parse psrp's text1.inc (JP PS1 script, in ROM order) -> list of (label, addr, bytes). Verified against the ROM."""
import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import re
DIS=paths.PSRP
T={}; R={}
for line in open(DIS+'Japanese.tbl',encoding='utf-8'):
    line=line.rstrip('\n')
    if '=' in line and not line.startswith(';'):
        k,v=line.split('=',1); T[int(k,16)]=v; R[v]=int(k,16)
toks=sorted(R,key=len,reverse=True)
def enc(s):
    out=bytearray(); i=0
    while i<len(s):
        for t in toks:
            if s.startswith(t,i): out.append(R[t]); i+=len(t); break
        else: raise ValueError('cannot encode %r at %d in %r'%(s[i],i,s))
    return bytes(out)
def dec(b): return ''.join(T.get(c,'[%02X]'%c) for c in b)

def parse():
    msgs=[]; cur=None
    for line in open(DIS+'text/text1.inc',encoding='utf-8'):
        s=line.strip()
        m=re.match(r'^([A-Za-z_][A-Za-z0-9_]*):',s)
        if m:
            cur=[m.group(1),bytearray()]; msgs.append(cur); continue
        m=re.match(r'^\.stringmap script "(.*)"',s)
        if m and cur: cur[1]+=enc(m.group(1)); continue
        if cur and s and not s.startswith(('.',';')):
            try: cur[1]+=enc(s)
            except ValueError: pass
    # first entry is ScriptLookup table (341 words)
    return msgs

if __name__=='__main__':
    J=open(paths.DISC+'PS1/PS.COM','rb').read()
    msgs=parse()
    addr=0x835c; out=[]
    for lab,b in msgs:
        if lab=='ScriptLookup': continue
        if lab=='ItemTextTable': break
        if not b: continue
        if lab=='textEndingEnd': b=b[:-1]
        f=J.find(bytes(b),addr,0xbd94)
        assert f>=0 and f-addr<8, (lab,hex(addr),dec(b))
        if f!=addr:
            pl,pa,pb=out[-1]; out[-1]=(pl,pa,pb+J[addr:f]); print('  extended',pl,'by',J[addr:f].hex())
            addr=f
        out.append((lab,addr,bytes(b))); addr+=len(b)
    print(len(out),'messages, end',hex(addr))
    import json
    json.dump([(l,a,b.hex()) for l,a,b in out],open(paths.OUT+'ps1/jp_msgs.json','w'))
