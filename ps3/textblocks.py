"""Extract every dc.b text block from ps3.asm (US) and locate it in the US ROM.
Output us_text.json: list of {label, line, us, bytes(hex), text, menu(bool)}"""
import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import re, json
ASM=paths.PS3DIS+'ps3.asm'
US=open(paths.PS3_US,'rb').read()

def enc(s, menu):
    out=bytearray()
    for ch in s:
        if menu:
            if 'A'<=ch<='Z': out.append(160+ord(ch)-65)
            elif '0'<=ch<='9': out.append(1+ord(ch)-48)
            elif ch=='-': out.append(0x10)
            elif ch=='.': out.append(0x13)
            elif ch==',': out.append(0x14)
            elif ch==' ': out.append(0x1F)
            else: out.append(ord(ch))
        else: out.append(ord(ch))
    return bytes(out)

def parse_dcb(args, menu):
    out=bytearray(); i=0; s=args
    while i<len(s):
        c=s[i]
        if c in ' \t,': i+=1; continue
        if c=='"':
            j=s.index('"',i+1); out+=enc(s[i+1:j],menu); i=j+1
        elif c=='$':
            m=re.match(r'\$([0-9A-Fa-f]+)',s[i:]); out.append(int(m.group(1),16)); i+=m.end()
        elif c.isdigit():
            m=re.match(r'(\d+)',s[i:]); out.append(int(m.group(1))&255); i+=m.end()
        elif c==';': break
        else:
            m=re.match(r"[A-Za-z_][\w]*",s[i:])
            if m: out.append(0); i+=m.end()   # symbolic byte (rare) - placeholder
            else: i+=1
    return bytes(out)

blocks=[]; label=None; lab_line=0; cur=bytearray(); menu=False; has_str=False
def flush():
    global cur,has_str
    if label and has_str and len(cur)>0:
        blocks.append(dict(label=label,line=lab_line,bytes=bytes(cur),menu=menu))
    cur=bytearray(); has_str=False
for n,line in enumerate(open(ASM,encoding='utf-8',errors='replace'),1):
    t=line.rstrip('\n')
    if t.startswith('\tcharset') or t.startswith('charset'):
        menu = "'A'" in t or (menu and not t.strip()=='charset')
        if t.strip()=='charset': menu=False
        continue
    m=re.match(r'^([A-Za-z_.][\w.]*):',t)
    if m:
        flush(); label=m.group(1); lab_line=n
        rest=t[m.end():].strip()
        if not rest: continue
        t='\t'+rest
    st=t.strip()
    if st.startswith('dc.b'):
        if '"' in st: has_str=True
        cur+=parse_dcb(st[4:],menu); continue
    if st=='' or st.startswith(';') or st.startswith('even') or st.startswith('align'): continue
    flush(); label=None
flush()

# locate
pos=0; found=0
for b in blocks:
    key=b['bytes'][:min(len(b['bytes']),24)]
    i=US.find(key,pos)
    if i<0: i=US.find(key)
    b['us']=i if i>=0 else None
    if i>=0: found+=1; pos=i
    b['text']=''.join(chr(c) if 32<=c<127 else '\\x%02x'%c for c in b['bytes'])
    b['bytes']=b['bytes'].hex()
json.dump(blocks,open(paths.OUT+'ps3/us_text.json','w'),indent=0)
print(len(blocks),'blocks,',found,'located')
for b in blocks:
    if b['us'] is None: print('MISSING',b['label'],b['line'],b['text'][:40])
