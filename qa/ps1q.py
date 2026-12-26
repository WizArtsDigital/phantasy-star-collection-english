import sys,re; from maps4 import q
from PIL import Image
J=open('/home/claude/ps1/us.sms','rb').read()
def A(c): return '%x'%(0x6067F70+c-0xC000)
def w(c,h): q('wr',A(c),h,n='p')
def r(c,n): return q('rd',A(c),'%x'%n,n='p')
doors={}
for m in re.finditer(rb'(?=\x0c([\x01-\x20])([\x01-\xb6])([\x00-\x40]))',J[0x7000*0:0x40000]):
    doors.setdefault(m[2][0],[]).append((m.start(),m[1][0],m[3][0]))
def room(rm,scene,spr,st='c0'):
    q('load',st,n='p'); w(0xC4E0,'0f27'); w(0xC29E,'%02x'%scene); w(0xC2DB,'%02x%02x'%(rm,spr)); w(0xC29D,'00'); w(0xC202,'0c')
if __name__=='__main__':
    for k in sorted(doors)[:12]: print(hex(k),[(hex(a),b,c) for a,b,c in doors[k]])
    print(len(doors))
    room(2,16,1) ; print(q('play','/tmp/look/p.png','5','.300 ! A8 .200 ! A8 .200 ! A8 .200 ! A8 .200 !',n='p'))
