import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import sys; sys.path.insert(0,_os.path.dirname(_os.path.abspath(__file__)))
from kos2 import kos_dec
D=paths.PS4DIS+'script/'
PAIRS=[[1,2],[3,4],[5],[6,7],[8,9],[10,11],[12,13],[14],[15,16],[17],[18,19],[20,21],[22,23],[24,25],[26,27],[28,29],[30],[31,32],[33],[34],[35,36],[37,38],[39],[40,41],[42],[43]]
def raw_msgs(path):
    d=open(path,'rb').read(); o,p,t=kos_dec(d,0,70000)
    parts=o.split(b'\xff')
    if parts[-1]==b'': parts=parts[:-1]
    return parts
def blank(m): return m.strip(b'\x00')==b''
def sig(m):
    from pairs import tokens
    return tuple(t[:2] if t[0]==0xF4 else t for k,t in tokens(m) if k=='ctl')
CH={' ':0,'.':0x35,"'":0x36,',':0x37,':':0x39,'!':0x3A,'?':0x3B,'-':0x3C}
def enc(text):
    """US text codes from plain text; / = newline, | = page, <Pn> = portrait n"""
    out=bytearray(); i=0
    while i<len(text):
        c=text[i]
        if c=='/': out.append(0xFC)
        elif c=='|': out.append(0xFD)
        elif c=='<':
            k=text.index('>',i); tag=text[i+1:k]; i=k+1
            if tag[0]=='P': out+=bytes([0xF4,int(tag[1:])])
            elif tag.startswith('FA'): out+=bytes([0xFA,int(tag[2:4],16),int(tag[4:6],16)])
            else: out+=bytes.fromhex(tag)
            continue
        elif 'A'<=c<='Z': out.append(ord(c)-64)
        elif 'a'<=c<='z': out.append(ord(c)-96+26)
        elif '0'<=c<='9': out.append(0x40+ord(c)-48)
        else: out.append(CH[c])
        i+=1
    return bytes(out)
MANUAL={
 (4,14): enc("Huh? Parmanians, eh?/I've got nothing to sell you!"),
 (4,15): enc("<P1>Looks like the shop here/is closed..."),
 (4,16): enc("<P1>Whoa, nothing but junk./Is this supposed to be the stock?"),
 (4,17): enc("<P1>The owner's fast asleep./Let's not wake him, poor guy."),
 (4,18): enc("A Parmanian's come to/harass us!? Get out! Get out!"),
 (4,19): enc("<P1>This... looks like food, but.../I'd better not."),
 (4,20): enc("<P1>He's glaring at me.../Better not touch anything."),
 (4,21): enc("Waaah! A Parmanian!/A m-monster!|<P1>I'm not going to eat you."),
 (4,22): enc("........|<P1>Don't ignore me like that."),
 (10,58): enc("AW 2284. Monster attacks"),
 (10,59): enc("have swelled the ranks of those"),
 (10,60): enc("who call themselves 'Hunters.'"),
 (10,61): enc("In this world of Motavia,"),
 (10,62): enc("such hunters and their work"),
 (10,63): enc("were an everyday sight."),
 (10,64): b'',
 (10,65): enc("And so it was, this time too..."),
 (10,66): b'\x00',
 (20,12): enc("<P7>This machine needs/maintenance...|<P1>Too bad.../I wanted to ride the robot."),
}
# JP slot <- US (file, slot) copies for messages the US moved to another tree
COPY={(20,11):(29,221),(22,43):(22,58),(3,46):(6,46)}
def merged(verbose=True):
    out={}; extras=[]   # (tree, idx, msg) US messages with no JP slot
    missing=[]          # (tree, idx) JP slots with no US text
    for j,us in enumerate(PAIRS,1):
        lists=[raw_msgs(D+f'dialogue {u}.bin') for u in us]
        jp=raw_msgs(D+f'ja/dialogue {j}.bin')
        n=max(len(l) for l in lists)
        msgs=[]
        for i in range(n):
            cands=[l[i] for l in lists if i<len(l) and not blank(l[i])]
            msgs.append(cands[0] if cands else b'')
        for i in range(len(msgs)):
            if not blank(msgs[i]) and (i>=len(jp) or blank(jp[i])): extras.append((j,i,msgs[i]))
        for i in range(len(jp)):
            if not blank(jp[i]) and (i>=len(msgs) or blank(msgs[i])): missing.append((j,i))
        out[j]=msgs
    used=set()
    def core(sg): return tuple(t for t in sg if t[0] not in (0xFC,0xFD))
    for j,i in missing:
        if (j,i) in COPY:
            u,ui=COPY[(j,i)]
            while len(out[j])<=i: out[j].append(b'')
            out[j][i]=raw_msgs(D+f'dialogue {u}.bin')[ui]; continue
        if (j,i) in MANUAL: 
            while len(out[j])<=i: out[j].append(b'')
            out[j][i]=MANUAL[(j,i)]; continue
        jp=raw_msgs(D+f'ja/dialogue {j}.bin'); want=sig(jp[i]); best=None
        for scope in ('same','all'):
            for mode in ('exact','core'):
                c=[k for k,(tj,ti,m) in enumerate(extras) if k not in used and (scope=='all' or tj==j)
                   and (sig(m)==want if mode=='exact' else core(sig(m))==core(want) and len(core(want))>=1)]
                if len(c)==1: best=c[0]; break
            if best is not None: break
        if best is not None:
            tj,ti,m=extras[best]; used.add(best)
            while len(out[j])<=i: out[j].append(b'')
            out[j][i]=m
            if verbose: print('tree',j,'slot',i,'<- US tree',tj,'slot',ti,file=sys.stderr)
        elif verbose: print('tree',j,'slot',i,'NO MATCH sig',want[:8],file=sys.stderr)
    for (j,i),m in MANUAL.items():
        while len(out[j])<=i: out[j].append(b'')
        out[j][i]=m
    for j in out:
        jp=raw_msgs(D+f'ja/dialogue {j}.bin')
        while len(out[j])<len(jp): out[j].append(b'')
    return out
if __name__=='__main__':
    m=merged()
