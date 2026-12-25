import sys,struct,capstone as c
exe=open(sys.argv[1],"rb").read(); base=int(sys.argv[2],16); start=int(sys.argv[3],16); n=int(sys.argv[4])
md=c.Cs(c.CS_ARCH_SH,c.CS_MODE_SH2|c.CS_MODE_BIG_ENDIAN); md.skipdata=True
off=start
for ins in md.disasm(exe[start:start+n*2],base+start):
    s=f"{ins.address:08x} {ins.bytes.hex():6} {ins.mnemonic} {ins.op_str}"
    # resolve PC-relative literal loads
    if ins.mnemonic=="mov.l" and "@(" in ins.op_str and "pc" in ins.op_str:
        disp=int(ins.op_str.split("@(")[1].split(",")[0],0)
        addr=((ins.address+4)&~3)+disp
        o=addr-base
        if 0<=o<len(exe)-3: s+=f"   ; ={struct.unpack('>I',exe[o:o+4])[0]:#010x}"
    print(s)
