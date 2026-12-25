"""Raw dialogue-font strings that sit after the 14 event trees in chunk 2
(WinTiles_PlayerNothingMsg .. loc_1FEAC8).  Parses both the JP (revision=0) and
US blocks of ps4.asm into {label: bytes}."""
import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import re
DIS=paths.PS4DIS
CH={' ':0,'.':0x35,"'":0x36,',':0x37,':':0x39,'!':0x3A,'?':0x3B,'-':0x3C,'%':0x3F}
def enc_text(s):
    out=bytearray()
    for c in s:
        if 'A'<=c<='Z': out.append(ord(c)-64)
        elif 'a'<=c<='z': out.append(ord(c)-96+26)
        elif '0'<=c<='9': out.append(0x40+ord(c)-48)
        elif c in CH: out.append(CH[c])
        elif c=='\x85' or c=='…': out.append(0x38)
        elif c in '\x91\x92‘’': out.append(0x36)
        elif c in '\x93“': out.append(0x3D)
        elif c in '\x94”': out.append(0x3E)
        else: raise ValueError('char %r'%c)
    return bytes(out)
def parse_block(lines):
    labels={}; order=[]; cur=None
    for ln in lines:
        ln=ln.split(';')[0].rstrip()
        if not ln.strip(): continue
        m=re.match(r'^([A-Za-z_][A-Za-z_0-9]*):',ln)
        if m:
            cur=m.group(1); labels[cur]=bytearray(); order.append(cur); continue
        t=ln.strip()
        if t=='even':
            if len(labels[cur])%2: labels[cur].append(0)
            continue
        m=re.match(r'^dc\.(b|w)\s+(.*)$',t)
        if not m: raise ValueError(ln)
        w=m.group(1); args=m.group(2)
        # split on commas outside quotes
        parts=[]; buf=''; q=False
        for c in args:
            if c=='"': q=not q
            if c==',' and not q: parts.append(buf); buf=''
            else: buf+=c
        parts.append(buf)
        for p in parts:
            p=p.strip()
            if p.startswith('"'):
                labels[cur]+=enc_text(p[1:-1])
            elif p.startswith('$'):
                v=int(p[1:],16)
                labels[cur]+= v.to_bytes(2,'big') if w=='w' else bytes([v])
            else:
                labels[cur]+= int(p).to_bytes(2 if w=='w' else 1,'big')
    return order,{k:bytes(v) for k,v in labels.items()}
def load():
    src=open(DIS+'ps4.asm',encoding='latin-1').read().split('\n')
    idx=[i for i,l in enumerate(src) if l.startswith('WinTiles_PlayerNothingMsg:')]
    ends=[i for i,l in enumerate(src) if l.startswith('CreditTextNames:')]
    jp=parse_block(src[idx[0]:ends[0]])
    us=parse_block(src[idx[1]:ends[1]])
    return jp,us
if __name__=='__main__':
    (jo,jp),(uo,us)=load()
    print(jo==uo, jo)
    jb=b''.join(jp[k] for k in jo); print('jp total',len(jb),'us total',sum(len(us[k]) for k in uo))
    import struct
    DISC=paths.DISC
    bind=open(DISC+'PS4/PS4BIND.BIN','rb').read()
    i=bind.find(jb); print('jp block found at',hex(i))
    for k in jo: print(k,len(jp[k]),len(us[k]),us[k].count(b'\xff'))
