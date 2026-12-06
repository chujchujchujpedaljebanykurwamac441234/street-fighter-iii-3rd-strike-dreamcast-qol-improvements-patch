import sh4dis as s, struct
d=s.d; B=s.BASE
lo,hi=B+0xB01000,B+len(d)
# collect all referenced targets
targets=set()
for a in range(lo,hi-1,2):
    op=s.w16(a)
    if op>>12 in (0xA,0xB):
        disp=op&0xFFF; disp-= 0x1000 if disp&0x800 else 0
        targets.add(a+4+disp*2)
    if op&0xFF00 in (0x8900,0x8B00,0x8D00,0x8F00):
        disp=op&0xFF; disp-=0x100 if disp&0x80 else 0
        targets.add(a+4+disp*2)
for i in range(0xB01000,len(d)-3,4):
    v=struct.unpack('<I',d[i:i+4])[0]
    if lo<=v<hi: targets.add(v)
# function starts: after rts+delay slot, skipping pool data, find first instr that looks like a prologue
res=[]
a=lo
while a<0x8CC40000:
    if s.w16(a)==0x000B:
        b=a+4
        # skip to next prologue within 0x60 bytes
        for c in range(b,b+0x80,2):
            op=s.w16(c)
            if op==0x4F22 or (op&0xFF0F)==0x2F06:  # sts.l pr,@-r15 / mov.l rX,@-r15
                if c not in targets and (c+0) not in targets:
                    # find end = next rts
                    e=c
                    while s.w16(e)!=0x000B and e<c+0x2000: e+=2
                    # ensure nothing targets inside
                    inner=[t for t in targets if c<t<=e]
                    res.append((c,e+4-c,len(inner)))
                break
            if c in targets: break
    a+=2
for c,n,k in res:
    if n>=120: print('%08X len %d inner-refs %d'%(c,n,k))
