"""Find literal-pool words in an SH-2 binary: targets of mov.l/mov.w @(disp,PC)."""
import struct,sys
def literal_targets(exe, base):
    lits=set()
    for i in range(0,len(exe)-1,2):
        op=struct.unpack(">H",exe[i:i+2])[0]
        if (op&0xF000)==0xD000:   # mov.l @(disp*4,pc),rn  -> target = (pc+4 & ~3) + disp*4
            disp=op&0xFF; tgt=((base+i+4)&~3)+disp*4-base
            if 0<=tgt<len(exe)-3: lits.add(tgt)
    return lits
if __name__=="__main__":
    exe=open(sys.argv[1],"rb").read(); base=int(sys.argv[2],16)
    print(len(literal_targets(exe,base)))
