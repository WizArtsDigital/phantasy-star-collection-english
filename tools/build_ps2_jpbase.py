#!/usr/bin/env python3
"""
Phantasy Star II (Saturn Collection) English build, JP-base approach.

The Saturn PS2.EXE is a static recompilation of the JAPANESE 68K game; it reads the
Genesis ROM image (PS2IMAGE.BIN, loaded at LWRAM 0x00200000) as data only. So we keep
the JP ROM as the base (all graphics, maps, battle data, menus match the code) and
transplant only the English pieces from the US ROM:

  - font (compressed, 192 tiles)        US 0x29EB8 -> JP 0x26800 (same decompressor, US is smaller)
  - character code table                US 0x12BC8 -> JP 0x129C8 (same size)
  - item / technique / enemy name tables same-size overwrite, stats untouched
  - fixed window text (menus)           US 0x13B08.. -> JP 0x13908.. (same layout, +0x200)
  - the small text block before the dialog table (JP 0x188D2)
  - the whole dialog script (26 blocks + pointer table) copied into the dead 68K code area
    of the image (the Saturn never executes it) at DLG_NEW, pointers rebased, and the
    EXE pointers to the dialog table / direct dialogs redirected.

Image size and file sizes stay unchanged. Outputs: out/PS2.EXE, out/PS2IMAGE.BIN.
"""
import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import struct, sys, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
jp = open(paths.DISC+"PS2/PS2IMAGE.BIN", "rb").read()
us = open(paths.PS2_US, "rb").read()
exe = bytearray(open(paths.DISC+"PS2.EXE", "rb").read())
img = bytearray(jp)
LW = 0x00200000

def copy(dst, src, n, what):
    assert dst + n <= len(img) and src + n <= len(us)
    img[dst:dst + n] = us[src:src + n]
    print(f"  {what:28} US {src:#07x} -> JP {dst:#07x} ({n} bytes)")

print("in-place transplants:")
# font: US compressed font is 3501 bytes, JP slot is 3514 bytes
copy(0x26800, 0x29eb8, 3501, "font")
copy(0x129c8, 0x12bc8, 0x1a0, "character code table")
for i in range(128):   # items: 16-byte entries, 10-byte name
    copy(0x12b68 + 16 * i, 0x12d68 + 16 * i, 10, f"item name {i}") if i < 3 else img.__setitem__(slice(0x12b68 + 16 * i, 0x12b68 + 16 * i + 10), us[0x12d68 + 16 * i:0x12d68 + 16 * i + 10])
print("  ... (128 item names)")
for i in range(63):    # techniques: 8-byte entries, 5-byte name
    img[0x13368 + 8 * i:0x13368 + 8 * i + 5] = us[0x13568 + 8 * i:0x13568 + 8 * i + 5]
print("  ... (63 technique names)")
copy(0x17596, 0x1779e, 0x17a8c - 0x17596, "enemy names")
copy(0x13908, 0x13b08, 0x15400 - 0x13908, "window contents")   # the next template is 18 cells wide here, 20 in the US ROM: keep it
copy(0x15678, 0x15880, 3, "MST money label")   # the rest of that window stays JP: its tile codes differ
copy(0x188d2, 0x18ada, 0x108, "pre-table text block")

# ---- dialog script
JP_TBL, US_TBL = 0x189da, 0x18be2
US_TXT_END = 0x236b2            # first byte after the last US dialog block
DLG_NEW = 0x2000                # inside the dead 68K code area of the image
jd = [struct.unpack(">I", jp[JP_TBL + 4 * i:JP_TBL + 4 * i + 4])[0] for i in range(26)] + [0x20000]
ud = [struct.unpack(">I", us[US_TBL + 4 * i:US_TBL + 4 * i + 4])[0] for i in range(26)] + [US_TXT_END]

def entries(rom, p, end):
    """byte-stride block -> list of raw entries (the last one runs to the block end)"""
    cnt = rom[p]; lens = list(rom[p + 1:p + cnt]); a = p + cnt; out = []
    for L in lens: out.append(rom[a:a + L]); a += L
    out.append(rom[a:end]); return out

def merge_pieces(ents):
    """US splits long dialogs into 255-byte pieces; a piece that does not end in C4/C5 continues
    into the next entry. Merge them back into whole dialogs."""
    out, cur = [], b""
    for e in ents:
        cur += e
        if cur and cur[-1] in (0xC4, 0xC5): out.append(cur); cur = b""
    if cur: out.append(cur)
    return out

def word_block(dialogs):
    """block with 16-bit strides: [2n, len1 .. len(n-1)] then the texts"""
    n = len(dialogs)
    hdr = struct.pack(">H", 2 * n) + b"".join(struct.pack(">H", len(d)) for d in dialogs[:-1])
    return hdr + b"".join(dialogs), [len(hdr) + sum(len(d) for d in dialogs[:k]) for k in range(n)]

from align_dialogs import aligned_blocks
ALIGNED = aligned_blocks(jp, us)
# Two blocks are out of step with the text matching; the numbering here comes from the game code of both versions.
def _run(L, k):
    """US dialog starting at entry k (1-based) up to its end code"""
    o = b""
    while k <= len(L):
        o += L[k - 1]; k += 1
        if o and o[-1] >= 0xC4: break
    return o
_U = entries(us, ud[17], ud[18])                      # the Commander of Mota
ALIGNED[17][0:5] = [_U[0] + _U[1], _U[2], _U[3][:-1] + b"\xC3" + _U[4] + _U[5], _U[6] + _U[7], _U[8]]
_U = entries(us, ud[24], ud[25])                      # story events and the ending: same numbers, a few long ones moved
ALIGNED[24] = [_run(_U, {0x11: 0x39, 0x1d: 0x3b, 0x24: 0x3d, 0x29: 0x3f}[k]) if k in (0x11, 0x1d, 0x24, 0x29) else _U[k - 1]
               for k in range(1, 0x39)]
ALIGNED[24][0x1c] = ALIGNED[24][0x1c].replace(b"\xBB" + _U[0x3a][1:2], b"\xBB\x00" + _U[0x3a][1:2], 1)   # "Rolfand the rest": a space was missing
jp_counts, new_blocks, new_starts = [], [], []
for i in range(26):
    J = entries(jp, jd[i], jd[i + 1]); U = ALIGNED[i]
    assert len(U) == len(J), f"block {i}: {len(J)} JP dialogs vs {len(U)} aligned US dialogs"
    blk, starts = word_block(U); new_blocks.append(blk); new_starts.append(starts); jp_counts.append(len(J))
# lay out: 26 longs, then the blocks
pos = DLG_NEW + 4 * 26; blk_addr = []
for blk in new_blocks:
    pos = (pos + 3) & ~3                      # 16-bit strides are read with mov.w: blocks must be aligned
    blk_addr.append(pos); pos += len(blk)
assert pos < 0x10000, f"script does not fit: ends at {pos:#x}"
for i in range(26):
    struct.pack_into(">I", img, DLG_NEW + 4 * i, blk_addr[i])
    img[blk_addr[i]:blk_addr[i] + len(new_blocks[i])] = new_blocks[i]
print(f"dialog script: 26 blocks rebuilt with 16-bit strides at {DLG_NEW:#x}-{pos:#x} ({pos - DLG_NEW} bytes)")

# EXE: stride loop reads a byte; make it read a word (same-size opcode patch)
assert exe[0x18dec:0x18dee] == bytes.fromhex("6234") and exe[0x18df0:0x18df4] == bytes.fromhex("e0030124")
exe[0x18dec:0x18dee] = bytes.fromhex("6235")       # mov.w @r3+,r2
exe[0x18df0:0x18df4] = bytes.fromhex("e0020125")   # mov #2,r0 ; mov.w r2,@(r0,r1)
print("EXE: dialog stride loop patched to 16-bit strides (0x18dec/0x18df0)")

def jp_dialog_to_new(a):
    """a JP ROM address inside the dialog script -> same dialog (same block/index) in the new script"""
    if a == JP_TBL: return DLG_NEW
    b = max(k for k in range(26) if jd[k] <= a)
    J = entries(jp, jd[b], jd[b + 1]); cnt = jp[jd[b]]
    starts = [jd[b] + cnt]
    for L in jp[jd[b] + 1:jd[b] + cnt]: starts.append(starts[-1] + L)
    idx = max(k for k, s in enumerate(starts) if s <= a)
    off = a - starts[idx]
    if off: print(f"  NOTE {a:#x} points {off} bytes into JP dialog {b}/{idx + 1}; same offset used in the US text")
    return blk_addr[b] + new_starts[b][idx] + off

# ---- EXE pointer redirects
print("EXE redirects:")
from literals import literal_targets
LITS = literal_targets(bytes(exe), 0x06020000)     # only real literal-pool entries: a 4-byte window that
changed = 0                                        # straddles two opcodes can look like a pointer too
for o in sorted(LITS):
    v = struct.unpack(">I", exe[o:o + 4])[0]
    if LW + JP_TBL <= v < LW + 0x20000:
        new = LW + jp_dialog_to_new(v - LW)
        struct.pack_into(">I", exe, o, new); changed += 1
        print(f"  site {o:#07x}: {v:#010x} -> {new:#010x}")
print(f"{changed} EXE sites redirected")


# ---- name-entry screen: the JP routine drives a 19x6 kana grid; the US one a 17x4 Latin grid.
# Same code, different constants (found by diffing the 68K routines at JP 0x1638 / US 0x1662).
def patch(off, old, new, what):
    old = bytes.fromhex(old); new = bytes.fromhex(new)
    assert exe[off:off + len(old)] == old, f"{what}: unexpected bytes at {off:#x}: {exe[off:off+len(old)].hex()}"
    assert len(new) == len(old)
    exe[off:off + len(new)] = new
for o in (0x4c90, 0x4d48, 0x4db4, 0x4e10, 0x4e4e, 0x4f9c): patch(o, "e213", "e211", "grid width 19->17 (r2)")
for o in (0x4cfe, 0x4eae): patch(o, "e313", "e311", "grid width 19->17 (r3)")
patch(0x4d18, "e272", "e244", "cell count 114->68 (r2)")
for o in (0x4d5a, 0x4d76, 0x4efc): patch(o, "e372", "e344", "cell count 114->68 (r3)")
patch(0x4f10, "e25f", "e233", "right-edge default cell 95->51")
# cursor Y = row*24 + 0xB0 (was row*16 + 0xB0): rewrite the 12-instruction block in place
patch(0x4fe0, "42084208e0060125e2b0622ce006031d0008323ee0060125",
              "6323420842084308430032 3ce3b0633c323ce0060125 0009".replace(" ", ""), "cursor Y step 16->24")
# cursor X base 0xF8 -> 0x100
patch(0x501e, "e2f8622c", "e2014218", "cursor X base 0xF8->0x100")
patch(0x52e8, "00008553", "0000855f", "name-field blink sprite tile 0x553->0x55F (US cursor glyph)")
# the grid table embedded in the EXE (copied by the recompiler from ROM 0x11340) and the ROM copy
US_GRID = us[0x11496:0x11496 + 68]; JP_GRID = jp[0x11340:0x11340 + 114]
assert exe[0x19adc:0x19adc + 114] == JP_GRID
exe[0x19adc:0x19adc + 114] = US_GRID + bytes(114 - 68)
img[0x11340:0x11340 + 114] = US_GRID + bytes(114 - 68)
print("name-entry routine patched for the 17x4 Latin grid")

# ---- small text/code tables the recompiler embedded in the EXE (found by diffing JP vs US 68K)
for exe_off, jp_off, us_off, n, what in (
        (0x317bc, 0xe516, 0xe6b0, 92, "status-screen digit layout (meseta etc.)"),
        (0x3e262, 0x898a, 0x8b1a, 32, "default party names"),
        (0x18766, 0x10e18, 0x10fae, 50, "town names")):
    assert exe[exe_off:exe_off + n] == jp[jp_off:jp_off + n], what
    exe[exe_off:exe_off + n] = us[us_off:us_off + n]
    img[jp_off:jp_off + n] = us[us_off:us_off + n]
    print(f"  embedded table: {what}")

# ---- status, equipment and battle labels that the game draws over its window templates
SEP = {0xbe, 0xb9}; KEEP = {0x97, 0x98, 0x99, 0x9a, 0x9b, 0xb2, 0xb4, 0xb5, 0xa3, 0xa4, 0xa5, 0xa7, 0xa9, 0xab, 0xac, 0xae}
n_t = 0                                            # JP 0x15448.. = US 0x15650..: same cells, words differ
for x in range(0x15448, 0x15ab8):
    j, u = jp[x], us[x + 0x208]
    assert (j in SEP) == (u in SEP) or x < 0x15484, hex(x)
    if j in SEP and u in SEP: continue
    if 0x15678 <= x < 0x1567b or j in KEEP or j == u: continue           # numbers, HP/TP/LV/EXP cells and MST stay
    img[x] = u if (0x27 <= u <= 0x40 or u == 0x26) else j; n_t += 1
assert img[0x15b6c:0x15b70] == bytes.fromhex("492e512e"); img[0x15b6c:0x15b70] = b"\xb9" * 4      # shop list: plain border, like the US ROM
print(f"window templates: {n_t} cells")
JB = jp.index(bytes.fromhex("5b265b2636502c53"), 0x11200, 0x11400)
UB = us.index(bytes.fromhex("26262626") + bytes(0x27 + ord(c) - 65 for c in "WHO"), 0x11300, 0x11600)
b = bytearray(jp[JB:JB + 0x400])
def cp(o, n): b[o:o + n] = us[UB + o:UB + o + n]
cp(0, 8); cp(8, 16); cp(24, 8)                                           # WHO?  /  NEXT  /  ON?
for o in (32, 44): b[o:o + 8] = bytes.fromhex("707174756e6f7273")        # dead and poisoned icons (HP / LV cells stay)
assert b[56:62] == b"\xb9" * 6; b[56:68] = us[UB + 56:UB + 68]            # NEXT
for i in range(8):                                                       # jobs: 16-byte entries, 8 accent cells + 8 letters (the US ROM has only the letters)
    b[68 + 16 * i:84 + 16 * i] = b"\x26" * 8 + us[UB + 68 + 8 * i:UB + 76 + 8 * i]
GRID = 0x11340 - JB; assert GRID == 68 + 16 * 8                          # the name-entry grid starts right after the last job
st = bytes(b).index(bytes.fromhex("b9b9323cb9b93e4fb9b97d798fb93a2e"))
b[st:st + 16] = bytes.fromhex("70717475" "b9b96a6b" "b9b96c6d" "6e6f7273")  # dead, asleep, paralysed, poisoned
us_heal = us.index(bytes.fromhex("262626262e45414c262626264d495353"), 0x11400, 0x11700)
assert b[st + 20:st + 28] == bytes.fromhex("262626262c28422e"); b[st + 20:st + 36] = us[us_heal:us_heal + 16]
XB = bytes(exe).index(jp[JB:JB + 0x90]); assert exe[XB + st:XB + st + 36] == jp[JB + st:JB + st + 36]
for o, n in ((0, GRID), (st, 36)):
    exe[XB + o:XB + o + n] = b[o:o + n]; img[JB + o:JB + o + n] = b[o:o + n]
assert exe[0x19adc:0x19adc + 68] == US_GRID and img[0x11340:0x11340 + 68] == US_GRID
print("status labels, jobs, Heal/miss: EXE", hex(XB), "image", hex(JB))

# ---- the library's energy graph: the only picture that differs; its cell layout (above) is the US one, so the tiles must be too
GR = 0xf000                                                              # dead 68K code after the script; the slot at 0x34cd8 is 47 bytes short
assert pos <= GR and not [v for v in struct.unpack(f">{len(exe) // 4}I", exe) if LW + GR <= v < LW + GR + 1735]
img[GR:GR + 1735] = us[0x3838a:0x38a51]
for o in (0x35428, 0x35954): patch(o, "00234cd8", "%08x" % (LW + GR), "energy graph picture")

assert len(img) == len(jp) and len(exe) == 422832
open(paths.OUT+"ps2/PS2.EXE", "wb").write(exe)
open(paths.OUT+"ps2/PS2IMAGE.BIN", "wb").write(img)
print("wrote out/PS2.EXE, out/PS2IMAGE.BIN (JP-base English build)")
