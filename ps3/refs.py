"""Locate every US script-offset reference site in the US ROM, then find the same site in the JP ROM.

Sites come from ps3.asm:
  * dc.w loc_X-GameScript[2]   (NPC tables, small code tables, entry headers inside the script itself)
  * code immediates: move.w #loc-GameScript, ...  / move.l #loc-GameScript, d0 / cmpi.w #loc-GameScript2
For each site we know the US file offset of the 16-bit (or 32-bit) word.  The JP ROM has the same code and
tables with different immediates and slightly shifted addresses; we find the JP site by matching the bytes
around the US site with the reference word(s) wildcarded.
"""
import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import re, json, struct
US=open(paths.PS3_US,'rb').read(); JP=open(paths.DISC+'PS3/PS3IMAGE.BIN','rb').read()
GS_US=0x25F0A; GS_JP=0x25F0C; GS2_US=0x303C0
ASM=paths.PS3DIS+'ps3.asm'

def find_jp(us_off, width, extra_mask=(), ctx=14, window=0x1800):
    """return JP offset of the word at us_off (width bytes), or None"""
    lo=max(0,us_off-ctx); hi=min(len(US),us_off+width+ctx)
    pat=bytearray(US[lo:hi]); mask=bytearray(len(pat))
    mask[us_off-lo:us_off-lo+width]=b'\1'*width
    for a,w in extra_mask:
        if lo<=a<hi: mask[a-lo:a-lo+w]=b'\1'*w
    # wildcard anything that looks like a 32-bit ROM address (code moved between versions)
    for i in range(0,len(pat)-3):
        if (lo+i)%2==0:
            v=struct.unpack('>I',pat[i:i+4])[0]
            if 0x100<=v<0xC0000: mask[i:i+4]=b'\1'*4
    rx=b''.join(b'.' if m else re.escape(bytes([c])) for c,m in zip(pat,mask))
    jlo=max(0,us_off-window); jhi=min(len(JP),us_off+window)
    hits=[m.start()+ (us_off-lo) for m in re.finditer(rx,JP[jlo:jhi],re.S)]
    hits=[h+jlo for h in hits]
    if len(hits)==1: return hits[0]
    if len(hits)>1:
        # prefer the closest
        hits.sort(key=lambda h:abs(h-us_off)); return hits[0]
    return None

if __name__=='__main__':
    import sys
    tabs=json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'us_tables.json')))
    out=[]
    ALL=[(k+2*i,2) for ln,vals,k in tabs if k>=0 for i in range(len(vals))]
    for ln,vals,k in tabs:
        if k<0: continue
        if GS_US<=k<0x31200: continue   # entry headers inside the script: handled with the script itself
        width=2*len(vals)
        j=find_jp(k,width,extra_mask=ALL)
        for i,v in enumerate(vals):
            out.append(dict(kind='table',line=ln,us=k+2*i,jp=(j+2*i) if j is not None else None,val=v))
    json.dump(out,open(paths.OUT+'ps3/table_sites.json','w'))
    miss=[o for o in out if o['jp'] is None]
    print(len(out),'table words,',len(miss),'unmatched', [(hex(o['us']),o['line']) for o in miss][:20])
