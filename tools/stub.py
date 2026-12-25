"""Tiny SH-2 assembler for the loader stub appended to a game EXE.

stub(r4=name, r5=dest, r6=size)  ; same signature as the original load routine
    sts.l  pr,@-r15
    mov.l  L_work,r1      ; save work RAM that the bigger load will overwrite
    mov.l  L_save,r2
    mov.l  L_cnt,r3
 1: mov.l  @r1+,r0
    mov.l  r0,@r2
    add    #4,r2
    dt     r3
    bf     1b
    mov.l  L_size,r6      ; load the whole extended ROM image (ROM + gap + tiles)
    mov.l  L_load,r1
    jsr    @r1
    nop
    mov.l  L_save,r1      ; restore the work RAM
    mov.l  L_work,r2
    mov.l  L_cnt,r3
 2: mov.l  @r1+,r0
    mov.l  r0,@r2
    add    #4,r2
    dt     r3
    bf     2b
    lds.l  @r15+,pr
    rts
    nop
    <literal pool: L_work, L_save, L_cnt, L_size, L_load>
"""
import struct

def build_stub(stub_addr, load_fn, total_size, work_addr=0x002C0000, save_addr=0x002E0000, save_bytes=0x8000):
    assert save_bytes % 4 == 0
    lits = [work_addr, save_addr, save_bytes // 4, total_size, load_fn]
    L_WORK, L_SAVE, L_CNT, L_SIZE, L_LOAD = range(5)
    n_instr = 23
    pool_off = (n_instr * 2 + 3) & ~3

    def movl(lit_index, rn, pc_off):
        target = pool_off + 4 * lit_index
        base = (pc_off + 4) & ~3
        disp = (target - base) // 4
        assert 0 <= disp < 256 and (target - base) % 4 == 0, (lit_index, pc_off)
        return 0xD000 | (rn << 8) | disp

    def bf(target_off, pc_off):
        disp = (target_off - (pc_off + 4)) // 2
        assert -128 <= disp < 128
        return 0x8B00 | (disp & 0xFF)

    code = []
    def at(): return len(code) * 2
    code.append(0x4F22)                         # sts.l pr,@-r15
    code.append(movl(L_WORK, 1, at()))          # mov.l L_work,r1
    code.append(movl(L_SAVE, 2, at()))          # mov.l L_save,r2
    code.append(movl(L_CNT, 3, at()))           # mov.l L_cnt,r3
    loop1 = at()
    code.append(0x6016)                         # mov.l @r1+,r0
    code.append(0x2202)                         # mov.l r0,@r2
    code.append(0x7204)                         # add #4,r2
    code.append(0x4310)                         # dt r3
    code.append(bf(loop1, at()))                # bf loop1
    code.append(movl(L_SIZE, 6, at()))          # mov.l L_size,r6
    code.append(movl(L_LOAD, 1, at()))          # mov.l L_load,r1
    code.append(0x410B)                         # jsr @r1
    code.append(0x0009)                         # nop
    code.append(movl(L_SAVE, 1, at()))          # mov.l L_save,r1
    code.append(movl(L_WORK, 2, at()))          # mov.l L_work,r2
    code.append(movl(L_CNT, 3, at()))           # mov.l L_cnt,r3
    loop2 = at()
    code.append(0x6016)                         # mov.l @r1+,r0
    code.append(0x2202)                         # mov.l r0,@r2
    code.append(0x7204)                         # add #4,r2
    code.append(0x4310)                         # dt r3
    code.append(bf(loop2, at()))                # bf loop2
    code.append(0x4F26)                         # lds.l @r15+,pr
    code.append(0x000B)                         # rts
    code.append(0x0009)                         # nop
    assert len(code) == n_instr + 1 or len(code) == n_instr, len(code)
    out = bytearray()
    for w in code: out += struct.pack(">H", w)
    while len(out) < pool_off: out += b"\0\0"
    assert len(out) == pool_off, (len(out), pool_off)
    for v in lits: out += struct.pack(">I", v)
    return bytes(out)

if __name__ == "__main__":
    import capstone as c
    b = build_stub(0x060873B0, 0x06021500, 0xDF800)
    md = c.Cs(c.CS_ARCH_SH, c.CS_MODE_SH2 | c.CS_MODE_BIG_ENDIAN); md.skipdata = True
    for ins in md.disasm(b, 0x060873B0): print(f"{ins.address:08x} {ins.bytes.hex():6} {ins.mnemonic} {ins.op_str}")
    print(len(b), "bytes")
