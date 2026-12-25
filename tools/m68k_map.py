#!/usr/bin/env python3
"""
Derive a JP->US address map for Mega Drive ROM data by aligning the 68K code.

Every 32-bit absolute operand in the JP 68K code (a value < ROM size at an even
offset) is a candidate address. For each one we take the surrounding bytes as a
signature, with any other address-like words masked, and search the US ROM for
the same signature. Where it matches, the US word in the same position is the US
address for the same object. Votes are tallied so a single coincidental match
cannot win.
"""
import struct, sys
from collections import defaultdict, Counter

def is_addr(v, romlen): return 0x100 <= v < romlen

def masked(rom, a, b, romlen):
    """bytes rom[a:b] with 32-bit address-like words (at even offsets) zeroed."""
    out = bytearray(rom[a:b])
    for i in range(0, len(out) - 3, 2):
        v = struct.unpack(">I", out[i:i + 4])[0]
        if is_addr(v, romlen):
            out[i:i + 4] = b"\0\0\0\0"
    return bytes(out)

def build_map(jp, us, ctx_before=10, ctx_after=10, search_window=0x8000, code_end=None):
    code_end = code_end or len(jp)
    romlen = len(jp)
    # index US by masked "before" context keyed on position of the operand
    index = defaultdict(list)
    mus = masked(us, 0, len(us), romlen)
    for t in range(ctx_before, len(us) - 4 - ctx_after, 2):
        index[mus[t - ctx_before:t]].append(t)
    mjp = masked(jp, 0, len(jp), romlen)
    votes = defaultdict(Counter)
    for s in range(ctx_before, min(code_end, len(jp)) - 4 - ctx_after, 2):
        x = struct.unpack(">I", jp[s:s + 4])[0]
        if not is_addr(x, romlen):
            continue
        sig_before = mjp[s - ctx_before:s]
        sig_after = mjp[s + 4:s + 4 + ctx_after]
        if sig_before.count(0) > ctx_before // 2 and sig_after.count(0) > ctx_after // 2:
            continue
        found = []
        for t in index.get(sig_before, ()):
            if abs(t - s) > search_window: continue
            if mus[t + 4:t + 4 + ctx_after] != sig_after: continue
            y = struct.unpack(">I", us[t:t + 4])[0]
            if is_addr(y, romlen): found.append(y)
        if len(found) == 1:
            votes[x][found[0]] += 1
    result = {}
    for x, c in votes.items():
        y, n = c.most_common(1)[0]
        if len(c) == 1 or n >= 2 * c.most_common(2)[1][1]:
            result[x] = (y, n)
    return result

if __name__ == "__main__":
    jp = open(sys.argv[1], "rb").read(); us = open(sys.argv[2], "rb").read()
    code_end = int(sys.argv[3], 16) if len(sys.argv) > 3 else None
    m = build_map(jp, us, code_end=code_end)
    print(f"{len(m)} JP addresses mapped")
    for x in sorted(m):
        y, n = m[x]
        print(f"{x:#08x} -> {y:#08x}  ({y - x:+d})  votes={n}")
