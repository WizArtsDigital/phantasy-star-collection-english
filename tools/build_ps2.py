#!/usr/bin/env python3
"""
Build the English PS2.EXE + PS2TILES.BIN for Phantasy Star Collection (Saturn).

Pointer relocation combines:
  1. direct data matching (JP bytes located in the US ROM)
  2. the 68K-code-derived JP->US address map (for text/script tables whose
     bytes differ between regions)
  3. neighborhood shift inference for the remainder, validated against the
     US bytes where the target is a pointer table
Graphics that the US ROM stores Nemesis-compressed are supplied raw from the JP
ROM, written into PS2IMAGE.BIN over the 68K code region (offset 0x1000+) that the
Saturn port never reads. Pointers into those regions are redirected to the copy.
File sizes stay identical to the originals so Sega Saturn Patcher keeps them in
place on the disc (relocated files/directories made the game's /PS2 directory
load fail with GFS_ERR_CDOPEN, Dec 2026).
"""
import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import struct, sys, bisect
sys.path.insert(0, "tools")
from literals import literal_targets
from m68k_map import build_map

LW = 0x00200000
EXE_BASE = 0x06020000
LOAD_FN = 0x06021500
TILES_AT = 0x00201000       # inside the ROM image: 68K code region the Saturn port never reads
MIN_TARGET = 0x12900        # ROM offsets below this are treated as constants, not pointers
# JP ROM ranges whose raw bytes are not present in the US ROM (compressed there)
TILE_BLOCKS = [(0x26d00, 0x27600), (0x367ba, 0x45000)]

jp = open(paths.DISC+"PS2/PS2IMAGE.BIN", "rb").read()
us = open(paths.PS2_US, "rb").read()
exe = bytearray(open(paths.DISC+"PS2.EXE", "rb").read())
romlen = len(jp)

# tile block layout inside PS2IMAGE.BIN at file offset TILES_AT-LW
tile_map = []; cur = TILES_AT; tiles = bytearray()
for a, b in TILE_BLOCKS:
    # keep every pointer into the block at the same alignment (mod 16) it had in the JP ROM:
    # the Saturn side copies tiles with longword accesses, and a 2-aligned source is an SH-2 address error
    while (cur - a) % 16: tiles += b"\0"; cur += 1
    tile_map.append((a, b, cur)); tiles += jp[a:b]; cur += b - a
while len(tiles) % 2048: tiles += b"\0"
image = bytearray(us)
image[TILES_AT - LW:TILES_AT - LW + len(tiles)] = tiles
assert len(image) == len(us) and TILES_AT - LW + len(tiles) < MIN_TARGET

def in_tiles(off):
    for a, b, at in tile_map:
        if a <= off < b: return at + (off - a)
    return None

# --- 1. pointer sites
lits = literal_targets(exe, EXE_BASE)
sites = {}
for i in range(0, len(exe) - 3, 2):
    v = struct.unpack(">I", exe[i:i + 4])[0]
    if LW + MIN_TARGET <= v < LW + romlen and (i in lits or i % 4 == 0):
        sites.setdefault(v - LW, []).append(i)
print(f"{len(sites)} unique ROM targets from {sum(map(len, sites.values()))} sites")

# --- 2. anchors
def data_match(off):
    w = 32
    a, b = max(0, off - w), min(romlen, off + w)
    if jp[a:b] == us[a:b]: return off
    for sig in (24, 32, 48, 64):
        s = jp[off:off + sig]; p = us.find(s)
        if p < 0: return None
        if us.find(s, p + 1) < 0: return p
    return None

data_anchors = {}
for off in sites:
    if in_tiles(off) is not None: continue
    m = data_match(off)
    if m is not None: data_anchors[off] = m
dkeys = sorted(data_anchors)
def data_shift_near(off):
    i = bisect.bisect_left(dkeys, off); out = set()
    if i > 0: out.add(data_anchors[dkeys[i - 1]] - dkeys[i - 1])
    if i < len(dkeys): out.add(data_anchors[dkeys[i]] - dkeys[i])
    return out

anchors = dict(data_anchors)
m68k = build_map(jp, us, code_end=0x45000)
kept = dropped = 0
for x, (y, n) in m68k.items():
    sh = y - x
    if in_tiles(x) is not None: continue           # US 68K points at compressed copy; useless
    if x in data_anchors:
        if data_anchors[x] != y and n < 3:          # trust data match over a weak 68K vote
            dropped += 1; continue
    elif sh == 0 and 0 not in data_shift_near(x):   # a constant that merely looks like an address
        dropped += 1; continue
    anchors[x] = y; kept += 1
print(f"anchors: {len(data_anchors)} from data, {kept} from 68K map ({dropped} 68K entries dropped as unreliable)")

# --- 3. piecewise shift inference
keys = sorted(anchors); shifts = [anchors[k] - k for k in keys]
def neighbors(off):
    i = bisect.bisect_left(keys, off); c = []
    if i > 0: c.append(shifts[i - 1])
    if i < len(keys): c.append(shifts[i])
    return list(dict.fromkeys(c))

def score_shift(off, sh, n=16):
    """how well JP[off:off+n] matches US[off+sh:...] when address-like words are translated"""
    if off + sh < 0 or off + sh + n > len(us): return -1
    good = 0
    for k in range(0, n, 2):
        jw = struct.unpack(">I", jp[off + k:off + k + 4])[0] if off + k + 4 <= romlen else None
        if jw is not None and 0x100 <= jw < romlen:
            uw = struct.unpack(">I", us[off + sh + k:off + sh + k + 4])[0]
            tgt = anchors.get(jw, jw + sh)
            good += 2 if uw == tgt else 0
        else:
            good += (jp[off + k:off + k + 2] == us[off + sh + k:off + sh + k + 2])
    return good

resolved, log = {}, []
for off in sorted(sites):
    t = in_tiles(off)
    if t is not None:
        resolved[off] = t; log.append((off, t, "tiles")); continue
    if off in anchors:
        resolved[off] = LW + anchors[off]; log.append((off, resolved[off], "anchor")); continue
    cands = neighbors(off)
    if not cands: log.append((off, None, "UNRESOLVED")); continue
    if len(cands) == 1:
        sh, how = cands[0], "neighbors agree"
    else:
        scored = sorted(((score_shift(off, c), c) for c in cands), reverse=True)
        sh = scored[0][1]
        how = f"best match score {scored[0][0]} vs {scored[1][0]} (options {cands})"
    resolved[off] = LW + off + sh; log.append((off, resolved[off], how))

# --- 4. patch pointers
# EXE offsets that look like ROM pointers but are not (found by bisecting in Ymir, Dec 2026):
NOT_POINTERS = {
    0x627ec,                      # 0x0023FFFF: ROM-end mask / limit constant
    0x53ff4, 0x54084,             # inside 16-bit jump-offset tables (00 10 00 1a 00 24 00 2e ...)
    0x636fc, 0x63704, 0x6370c,    # (period, increment) pitch table, values decrease uniformly
    0x6628c,                      # BGM stream descriptor: file size of BGM_9428.ADP (0x226D00 bytes)
    0x51098,                      # last 16-bit jump-table entry + a 'bra' opcode (patching it corrupts code)
    0x76b8, 0x3340c, 0x33428, 0x33444, 0x3398c, 0x50fd8,   # inside 16-bit data / jump-offset tables
}
for off in list(sites):
    sites[off] = [s for s in sites[off] if s not in NOT_POINTERS]
    if not sites[off]: del sites[off]
# optional bisection filter: env PS2_SITES="only:0x466c,0x4ac8" or "skip:0x466c,..." (EXE file offsets)
import os
_flt = os.environ.get("PS2_SITES", "")
_mode, _, _lst = _flt.partition(":")
_set = {int(x, 16) for x in _lst.split(",") if x}
changed = 0; skipped = []
for off, ss in sites.items():
    new = resolved.get(off)
    if new is None or new == LW + off: continue
    for s in ss:
        if (_mode == "only" and s not in _set) or (_mode == "skip" and s in _set):
            skipped.append(s); continue
        struct.pack_into(">I", exe, s, new); changed += 1
if _flt: print(f"bisect filter {_flt!r}: {len(skipped)} sites left at JP values")


open(paths.OUT+"ps2/PS2.EXE", "wb").write(exe)
open(paths.OUT+"ps2/PS2IMAGE.BIN", "wb").write(image)
with open(paths.OUT+"ps2/ps2_build_report.txt", "w") as f:
    f.write(f"PS2.EXE: {changed} pointer sites patched; file size unchanged ({len(exe)} bytes)\n")
    f.write(f"PS2IMAGE.BIN: US ROM ({len(us)} bytes) with raw JP tiles written over the unused 68K code at offset {TILES_AT-LW:#x} (LWRAM {TILES_AT:#x}); blocks: " + ", ".join(f"JP {a:#x}-{b:#x} -> {at:#x}" for a, b, at in tile_map) + "\n\n")
    for off, new, how in log:
        f.write(f"{off:#08x} -> {('%#010x' % new) if new else '????????':10}  {how:48} sites={','.join('%#x' % s for s in sites.get(off, []))}\n")
print(f"patched {changed} pointer sites; wrote out/PS2.EXE ({len(exe)} bytes), out/PS2IMAGE.BIN ({len(image)} bytes, tiles @ {TILES_AT:#x})")
for off, new, how in log:
    if how not in ("anchor", "tiles"):
        print(f"  {off:#08x} -> {('%#010x' % new) if new else '????????'}  {how}")
