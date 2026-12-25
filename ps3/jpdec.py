"""Decode JP PS3 text bytes (font tile indices) to readable kana."""
HIRA="あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをんっぃぅぇぉゃゅょ"
KATA="アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲンッァィゥェォャュョ"
T={}
for i,ch in enumerate(HIRA): T[0x30+i]=ch
for i,ch in enumerate(KATA): T[0x67+i]=ch
for i in range(10): T[1+i]=str(i)
T.update({0x0B:'©',0x0C:'S',0x0D:'E',0x0E:'G',0x0F:'A',0x10:'ー',0x11:'「',0x12:'」',0x13:'.',0x14:',',0x15:'?',0x16:'!',0x17:'※',0x18:'月',0x19:'日',0x1A:'<',0x1B:'>',0x1C:'..',0x1D:'/',0x1E:'~',0x1F:' ',0x20:' ',0x21:'H',0x22:'L',0x23:'M',0x24:'P',0x25:'T',0x26:'V',0x66:'ー'})
for i in range(26): T[0xA0+i]=chr(65+i)
DAK={'か':'が','き':'ぎ','く':'ぐ','け':'げ','こ':'ご','さ':'ざ','し':'じ','す':'ず','せ':'ぜ','そ':'ぞ','た':'だ','ち':'ぢ','つ':'づ','て':'で','と':'ど','は':'ば','ひ':'び','ふ':'ぶ','へ':'べ','ほ':'ぼ',
     'カ':'ガ','キ':'ギ','ク':'グ','ケ':'ゲ','コ':'ゴ','サ':'ザ','シ':'ジ','ス':'ズ','セ':'ゼ','ソ':'ゾ','タ':'ダ','チ':'ヂ','ツ':'ヅ','テ':'デ','ト':'ド','ハ':'バ','ヒ':'ビ','フ':'ブ','ヘ':'ベ','ホ':'ボ','ウ':'ヴ'}
HAN={'は':'ぱ','ひ':'ぴ','ふ':'ぷ','へ':'ぺ','ほ':'ぽ','ハ':'パ','ヒ':'ピ','フ':'プ','ヘ':'ペ','ホ':'ポ'}
CTRL={0xFC:'{END}',0xF8:'{NL}',0xEC:'{PG}',0xE0:'{E0}',0xE4:'{N}',0xE8:'{S}',0xFF:'{FF}'}
def dec(b):
    out=[]; i=0
    while i<len(b):
        c=b[i]
        if c==0xF4 and i+1<len(b):
            ch=T.get(b[i+1],'?'); out.append(DAK.get(ch,ch+'゛')); i+=2; continue
        if c==0xF0 and i+1<len(b):
            ch=T.get(b[i+1],'?'); out.append(HAN.get(ch,ch+'゜')); i+=2; continue
        if c in (0xE0,0xE4,0xE8) and i+1<len(b):
            out.append('%s%02x'%(CTRL[c],b[i+1])); i+=2; continue
        if c in CTRL: out.append(CTRL[c]); i+=1; continue
        if c in T: out.append(T[c])
        else: out.append('[%02X]'%c)
        i+=1
    return ''.join(out)
