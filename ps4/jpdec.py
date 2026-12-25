KANA=(' あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほま'
      'みむめもやゆよらりるれろわをんぁぃぅぇぉっゃゅょがぎぐげござじず'
      'ぜぞだぢづでどばびぶべぼぱぴぷぺぽ0123456789アイウエオ'
      'カキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユ'
      'ヨラリルレロワヲンァィゥェォッャュョガギグゲゴザジズゼゾダヂヅデ'
      'ドバビブベボパピプペポ！？「・：ー。、（／…ABCDEFGHIJ'
      'KLMNOPQRSTUVWXYZ」）')
assert len(KANA)==210
ARGS={0xF2:1,0xF4:1,0xF5:2,0xF6:2,0xF9:1,0xFA:2}
def jpdec(m):
    s='';i=0
    while i<len(m):
        b=m[i]
        if b<210: s+=KANA[b]; i+=1
        elif 0xE0<=b<=0xE4: s+='〓'; i+=2
        elif b==0xFC: s+='/'; i+=1
        elif b==0xFD: s+='|'; i+=1
        elif b==0xF4: s+='<P%d>'%m[i+1]; i+=2
        elif b==0xFA: s+='<FA%02x%02x>'%(m[i+1],m[i+2]); i+=3
        elif b>=0xF0:
            n=ARGS.get(b,0)
            if b==0xF2: sub=m[i+1]; n=1+(2 if sub==0 else 1 if sub in (3,4,0xB) else 0)
            s+='<%02x%s>'%(b,m[i+1:i+1+n].hex()); i+=1+n
        else: s+='<%02x>'%b; i+=1
    return s
if __name__=='__main__':
    import sys; sys.path.insert(0,'.')
    from merge import raw_msgs, D
    t=int(sys.argv[1]); a=int(sys.argv[2]); b=int(sys.argv[3])
    ms=raw_msgs(D+f'ja/dialogue {t}.bin')
    for i in range(a,min(b,len(ms))): print(i,jpdec(ms[i]))
