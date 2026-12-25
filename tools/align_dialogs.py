"""Align US dialog entries to JP dialogs per block. US split long dialogs into several entries;
each JP dialog corresponds to 1..4 consecutive US entries. Alignment by control-code pattern."""
import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import struct
SEM = {0xBB, 0xBC, 0xBD, 0xBE, 0xBF, 0xC0, 0xC2}   # codes that carry structure (names, items, numbers, clears)
def entries(rom, p, end):
    cnt = rom[p]; lens = list(rom[p + 1:p + cnt]); a = p + cnt; out = []
    for L in lens: out.append(rom[a:a + L]); a += L
    out.append(rom[a:end]); return out
def sig(d): return [c for c in d if c in SEM]
def lcs(a, b):
    m = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a)):
        for j in range(len(b)):
            m[i + 1][j + 1] = m[i][j] + 1 if a[i] == b[j] else max(m[i][j + 1], m[i + 1][j])
    return m[-1][-1]
def term(d): return d[-1] if d else None
def ended(d): return bool(d) and d[-1] >= 0xC4      # the decoder stops at any code >= C4
def sim(j, u, k):
    sj, su = sig(j), sig(u)
    s = 2 * lcs(sj, su) - abs(len(sj) - len(su))
    s += 3 if ended(j) == ended(u) else -3
    if term(j) == 0xC2 or term(u) == 0xC2: s += 1 if term(j) == term(u) else -1
    return s - 1.5 * (k - 1)
def lower_start(d):
    return bool(d) and 0x25 <= d[0] < 0x3f          # starts with a lowercase letter: mid-sentence continuation
def align_block(J, U, maxk=4):
    n, m = len(J), len(U); NEG = -1e9
    # hard rules: a merge group may not contain a terminated entry except as its last piece,
    # and an entry followed by a mid-sentence entry must be merged with it
    def ok(j, k):
        grp = U[j - k:j]
        return not any(ended(e) for e in grp[:-1])
    def bonus(j, k):
        grp = U[j - k:j]; b = 0
        b += 4 * sum(1 for e in grp[1:] if lower_start(e))                 # merged a mid-sentence piece: good
        if j < m and lower_start(U[j]) and not ended(grp[-1]): b -= 4      # left a mid-sentence piece behind: bad
        return b
    dp = [[NEG] * (m + 1) for _ in range(n + 1)]; bk = [[0] * (m + 1) for _ in range(n + 1)]; dp[0][0] = 0
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            for k in range(1, min(maxk, j) + 1):
                if dp[i - 1][j - k] == NEG or not ok(j, k): continue
                v = dp[i - 1][j - k] + sim(J[i - 1], b"".join(U[j - k:j]), k) + bonus(j, k)
                if v > dp[i][j]: dp[i][j] = v; bk[i][j] = k
    assert dp[n][m] > NEG, "cannot align"
    out = []; i, j = n, m
    while i:
        k = bk[i][j]; out.append(b"".join(U[j - k:j])); i -= 1; j -= k
    return out[::-1]
def aligned_blocks(jp, us, JP_TBL=0x189da, US_TBL=0x18be2, JP_END=0x20000, US_END=0x236b2):
    jd = [struct.unpack(">I", jp[JP_TBL + 4 * i:JP_TBL + 4 * i + 4])[0] for i in range(26)] + [JP_END]
    ud = [struct.unpack(">I", us[US_TBL + 4 * i:US_TBL + 4 * i + 4])[0] for i in range(26)] + [US_END]
    res = []
    for i in range(26):
        J = entries(jp, jd[i], jd[i + 1]); U = entries(us, ud[i], ud[i + 1])
        res.append(align_block(J, U) if len(U) != len(J) else U)
    return res
if __name__ == "__main__":
    jp = open(paths.DISC+"PS2/PS2IMAGE.BIN", "rb").read(); us = open(paths.PS2_US, "rb").read()
    def dec(b):
        o = ''
        for c in b:
            if 0x0b <= c < 0x25: o += chr(c - 0x0b + 65)
            elif 0x25 <= c < 0x3f: o += chr(c - 0x25 + 97)
            elif c == 0: o += ' '
            elif c == 0xc1: o += '/'
            elif c >= 0xbb: o += '<%02X>' % c
            else: o += '.'
        return o
    for bi, blk in enumerate(aligned_blocks(jp, us)):
        for k, d in enumerate(blk):
            if len(d) > 255: print(f"block {bi} dialog {k+1} merged ({len(d)}B): {dec(d)[:110]}")
