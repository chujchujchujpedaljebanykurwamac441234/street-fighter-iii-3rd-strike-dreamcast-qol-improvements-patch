import sh4dis as s, sys, struct
def refs_to(T):
    T=set(T); out=[]
    for a in range(s.BASE+0xB01000,s.BASE+len(s.d)-1,2):
        op=s.w16(a)
        if op>>12 in (0xA,0xB):
            disp=op&0xFFF
            if disp&0x800: disp-=0x1000
            t=a+4+disp*2
            if t in T: out.append((a,'bsr' if op>>12==0xB else 'bra',t))
        if op&0xFF00 in (0x8900,0x8B00,0x8D00,0x8F00):
            disp=op&0xFF
            if disp&0x80: disp-=0x100
            t=a+4+disp*2
            if t in T: out.append((a,'bcond',t))
    d=s.d
    for i in range(0xB01000,len(d)-3,4):
        v=struct.unpack('<I',d[i:i+4])[0]
        if v in T: out.append((s.BASE+i,'ptr',v))
    return out
if __name__=='__main__':
    for r in refs_to([int(x,16) for x in sys.argv[1:]]): print('%08X %s -> %08X'%r)
