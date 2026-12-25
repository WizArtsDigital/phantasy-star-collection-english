"""Walk ps4.asm, track `if revision=0 ... else ... endif` blocks that contain only data (dc.b/dc.w/labels),
and emit for each label present in both branches: (label, jp_bytes, us_bytes).  Strings in dc.b are
mapped through the active charset (charset directives / include wincharset)."""
import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import re,sys,json
A=paths.PS4DIS
lines=open(A+'ps4.asm',encoding='latin-1').read().split('\n')
WIN={}
def load_charset(cs,lo,hi,base):
    for c in range(ord(lo),ord(hi)+1): cs[chr(c)]=base+c-ord(lo)
def apply_charset_line(cs,l):
    m=re.match(r"\s*charset\s*(.*)",l)
    if not m: return False
    args=m.group(1).strip()
    if not args: cs.clear(); return True
    toks=re.findall(r"'(.)'|\$([0-9A-Fa-f]+)|(\d+)",args)
    vals=[]
    for q,h,d in toks:
        if q!='' : vals.append(('c',q))
        elif h!='': vals.append(('n',int(h,16)))
        else: vals.append(('n',int(d)))
    if len(vals)==3 and vals[0][0]=='c' and vals[1][0]=='c': load_charset(cs,vals[0][1],vals[1][1],vals[2][1])
    elif len(vals)==2:
        k=vals[0][1] if vals[0][0]=='c' else chr(vals[0][1]); cs[k]=vals[1][1]
    return True
wincs={}
diacs={}
for l in open(A+'script/charset.asm',encoding='latin-1'):
    apply_charset_line(diacs,l)
for l in open(A+'general/tables/wincharset.asm',encoding='latin-1'):
    apply_charset_line(wincs,l)
def parse_dcb(l,cs):
    body=l.split('dc.b',1)[1]
    out=bytearray(); i=0
    while i<len(body):
        c=body[i]
        if c=='"':
            j=i+1; s=''
            while True:
                if body[j]=='"':
                    if j+1<len(body) and body[j+1]=='"': s+='"'; j+=2; continue
                    break
                s+=body[j]; j+=1
            for ch in s:
                if cs: 
                    if ch not in cs: raise KeyError(ch)
                    out.append(cs[ch])
                else: out.append(ord(ch))
            i=j+1
        elif c=='$':
            m=re.match(r'\$([0-9A-Fa-f]+)',body[i:]); out.append(int(m.group(1),16)); i+=len(m.group(0))
        elif c.isdigit():
            m=re.match(r'(\d+)',body[i:]); out.append(int(m.group(1))); i+=len(m.group(0))
        elif c in ' \t,': i+=1
        elif c==';': break
        else: raise ValueError((l,c))
    return bytes(out)
cs={}  # current charset state (for the US branch parsing we track within the file linearly)
results=[]
i=0; n=len(lines)
def is_data(l):
    s=l.strip()
    return (s=='' or s.startswith(';') or s.startswith('dc.b') or s.startswith('dc.w') or s.startswith('dc.l') or s=='even' or
            re.match(r'^[A-Za-z_][\w]*:\s*(;.*)?$',s) or re.match(r'^[A-Za-z_][\w]*:\s*dc\.',s) or s.startswith('charset') or 'wincharset' in s or 'script/charset.asm' in s)
while i<n:
    if re.match(r'\s*if revision=0\s*$',lines[i]):
        # collect block
        depth=1; j=i+1; jp=[]; us=[]; cur=jp; ok=True; skipping=False
        while j<n and depth:
            s=lines[j].strip()
            if s.startswith('if bugfixes'):
                depth+=1; skipping=True; j+=1; continue
            if s.startswith('if '): depth+=1; ok=False
            elif s=='endif':
                depth-=1
                if depth>=1 and skipping is not None and depth==1: skipping=False; j+=1; continue
            elif s=='else':
                if depth==1: cur=us; j+=1; continue
                elif depth==2: skipping=False; j+=1; continue
            if depth and not skipping: cur.append(lines[j])
            j+=1
        if ok and jp and us and all(is_data(l) for l in jp+us):
            def labels(block,use_cs):
                d={}; lab=None; local=dict(cs) if use_cs else {}; kinds={}
                for l in block:
                    s=l.strip()
                    if 'wincharset' in s: local=dict(wincs); continue
                    if 'script/charset.asm' in s: local=dict(diacs); continue
                    if apply_charset_line(local,s): continue
                    m=re.match(r'^([A-Za-z_]\w*):\s*(.*)$',s)
                    if m: lab=m.group(1); d.setdefault(lab,bytearray()); kinds[lab]=('dia' if local==diacs else 'win'); s=m.group(2).strip()
                    if s.startswith('dc.b') and lab:
                        try: d[lab]+=parse_dcb(s,local if use_cs else {})
                        except Exception as e: d[lab]=None
                    elif s.startswith('dc.w') and lab:
                        for v in s.split('dc.w',1)[1].split(','):
                            v=v.strip().split(';')[0].strip()
                            try: d[lab]+=int(v.replace('$','0x'),0).to_bytes(2,'big')
                            except: d[lab]=None
                d['__kinds__']=kinds
                return d
            dj=labels(jp,False); du=labels(us,True); kinds=du.pop('__kinds__'); dj.pop('__kinds__',None)
            for lab in dj:
                if lab in du and dj[lab] is not None and du[lab] is not None and dj[lab]:
                    results.append((lab,i+1,bytes(dj[lab]).hex(),bytes(du[lab]).hex(),kinds.get(lab,'win')))
        # carry the US branch's charset state forward
        for l in us:
            t=l.strip()
            if 'wincharset' in t: cs=dict(wincs)
            elif 'script/charset.asm' in t: cs=dict(diacs)
            else: apply_charset_line(cs,t)
        i=j; continue
    else:
        s=lines[i].strip()
        if 'wincharset' in s: cs=dict(wincs)
        elif 'script/charset.asm' in s: cs=dict(diacs)
        else: apply_charset_line(cs,s)
    i+=1
json.dump(results,open(paths.OUT+'ps4/strings.json','w'),indent=0)
print(len(results))
for r in results[:40]: print(r[0],r[1],len(r[2])//2,len(r[3])//2)
