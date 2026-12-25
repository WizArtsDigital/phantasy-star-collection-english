#!/usr/bin/env python3
"""
Phantasy Star Collection (Saturn) pointer relocation tool.

The Saturn EXEs are native SH-2 ports that read game data straight out of the
original Mega Drive / Master System ROM, which the loader copies into LWRAM at
0x00200000. Every 32-bit word in the EXE that falls inside the ROM window is a
candidate pointer. For each one we find where the same data lives in the US ROM
and rewrite the pointer.

Usage:
  relocate.py <jp.exe> <jp.rom> <us.rom> <out.exe> [--report out.txt]
              [--tiles-from A-B --tiles-at ADDR ...]

--tiles-from/--tiles-at: a JP ROM range whose raw data no longer exists in the
US ROM (e.g. Nemesis-compressed tiles). Pointers into that range are redirected
to ADDR (an absolute LWRAM address) where the caller will place a copy of the JP
bytes. Prints the byte range so the caller can build the companion data file.
"""
import argparse, struct, sys
from collections import defaultdict

LWRAM = 0x00200000

def find_relocation(jp, us, off, min_sig=16, max_sig=96):
    """Return US offset for JP offset `off`, or None.

    Strategy: take a window around the JP offset (before and after), look for a
    unique match in the US ROM, and require the match to be stable when the
    window grows. Prefer the identity mapping when the data is unchanged.
    """
    # Identity: same bytes at same place with a healthy window
    w = 32
    a, b = max(0, off - w), min(len(jp), off + w)
    if jp[a:b] == us[a:b]:
        return off
    # Search with growing windows anchored at the offset
    best = None
    for sig in (min_sig, 24, 32, 48, 64, max_sig):
        s = jp[off:off + sig]
        if len(s) < sig:
            break
        pos = us.find(s)
        if pos < 0:
            return best  # data not present at all
        # uniqueness
        if us.find(s, pos + 1) >= 0:
            best = None  # ambiguous at this length; try a longer one
            continue
        # stable: check some bytes before the offset too, if available
        back = 8
        if off >= back and pos >= back and jp[off - back:off] != us[pos - back:pos]:
            # data starts here (e.g. table boundary) - still acceptable, but
            # flag by requiring a longer forward window to agree
            best = pos
            continue
        return pos
    return best

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exe"); ap.add_argument("jp_rom"); ap.add_argument("us_rom"); ap.add_argument("out_exe")
    ap.add_argument("--report")
    ap.add_argument("--tiles-from", action="append", default=[], help="JP range START-END (hex)")
    ap.add_argument("--tiles-at", action="append", default=[], help="LWRAM address for that range (hex)")
    ap.add_argument("--align", type=int, default=2, help="pointer site alignment to scan (2 or 4)")
    args = ap.parse_args()

    exe = bytearray(open(args.exe, "rb").read())
    jp = open(args.jp_rom, "rb").read()
    us = open(args.us_rom, "rb").read()
    tile_ranges = []
    for r, at in zip(args.tiles_from, args.tiles_at):
        a, b = (int(x, 16) for x in r.split("-"))
        tile_ranges.append((a, b, int(at, 16)))

    sites = defaultdict(list)
    for i in range(0, len(exe) - 3, args.align):
        v = struct.unpack(">I", exe[i:i + 4])[0]
        if LWRAM <= v < LWRAM + len(jp):
            sites[v - LWRAM].append(i)

    stats = defaultdict(int)
    lines = []
    for off in sorted(sites):
        # tile redirect?
        redirected = None
        for a, b, at in tile_ranges:
            if a <= off < b:
                redirected = at + (off - a)
        if redirected is not None:
            new_ptr = redirected; kind = "TILES"
        else:
            us_off = find_relocation(jp, us, off)
            if us_off is None:
                new_ptr = None; kind = "UNRESOLVED"
            elif us_off == off:
                new_ptr = LWRAM + off; kind = "same"
            else:
                new_ptr = LWRAM + us_off; kind = f"moved {us_off - off:+d}"
        stats[kind.split()[0]] += 1
        for site in sites[off]:
            if new_ptr is not None and new_ptr != LWRAM + off:
                struct.pack_into(">I", exe, site, new_ptr)
        lines.append(f"{off:#08x} -> {('%#010x' % new_ptr) if new_ptr else '????????'}  {kind:12} sites={','.join('%#x' % s for s in sites[off])}  jp={jp[off:off+8].hex()}")

    open(args.out_exe, "wb").write(exe)
    summary = f"pointers: {sum(stats.values())} unique targets | " + ", ".join(f"{k}={v}" for k, v in sorted(stats.items()))
    print(summary)
    if args.report:
        with open(args.report, "w") as f:
            f.write(summary + "\n\n" + "\n".join(lines) + "\n")
        print("report:", args.report)
    for a, b, at in tile_ranges:
        print(f"tile block: copy JP ROM {a:#x}-{b:#x} ({b-a} bytes) to LWRAM {at:#x}")

if __name__ == "__main__":
    main()
