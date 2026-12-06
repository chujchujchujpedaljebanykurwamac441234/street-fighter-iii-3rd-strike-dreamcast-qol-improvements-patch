"""SH-4 little-endian (Dreamcast) disassembler with literal-pool annotation.
usage: python sh4dis.py START END [file]   (env SHBASE default 8C010000, SHFILE default work_sf3/files/1ST_READ.BIN)
also importable: refs(addr) -> pool addresses containing addr and the instructions loading them."""
import sys, struct, re, capstone, os
BASE=int(os.environ.get('SHBASE','8C010000'),16)
FILE=sys.argv[3] if (__name__=='__main__' and len(sys.argv) > 3) else os.environ.get('SHFILE', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'files', '1ST_READ.BIN'))
d=open(FILE,'rb').read()
def w32(a): o=a-BASE; return struct.unpack('<I',d[o:o+4])[0] if 0<=o<len(d)-3 else 0
def w16(a): o=a-BASE; return struct.unpack('<H',d[o:o+2])[0] if 0<=o<len(d)-1 else 0
def s(a):
    a &= 0x1FFFFFFF; a |= 0x80000000
    o=a-BASE
    if 0<=o<len(d):
        m=re.match(rb'[\x20-\x7e]{3,}',d[o:o+40])
        if m: return m.group().decode()
md=capstone.Cs(capstone.CS_ARCH_SH, capstone.CS_MODE_SH4|capstone.CS_MODE_LITTLE_ENDIAN)
def line(a):
    ins=list(md.disasm(d[a-BASE:a-BASE+2], a))
    if not ins: return '%08X  .word    %04X'%(a,w16(a))
    i=ins[0]; op=i.op_str; extra=''
    m=re.match(r'0x([0-9a-f]+),r\d+',op)
    if m and i.mnemonic in ('mov.l','mov.w'):
        la=int(m.group(1),16)
        if i.mnemonic=='mov.l':
            v=w32(la); extra=' ; =%08X'%v + (' "%s"'%s(v) if s(v) else '')
        else:
            v=w16(la); extra=' ; =%04X'%v
    return '%08X  %-8s %s%s'%(a,i.mnemonic,op,extra)
def dis(start,end):
    a=start
    while a<end: print(line(a)); a+=2
def pools(val):
    out=[]
    b=struct.pack('<I',val)
    i=d.find(b)
    while i>=0:
        if i%4==0: out.append(BASE+i)
        i=d.find(b,i+1)
    return out
def loaders(pool):
    """instructions mov.l @(disp,PC) that load from pool"""
    out=[]
    for a in range(max(BASE,pool-1024),pool,2):
        op=w16(a)
        if op>>12==0xD and ((a&~3)+4+(op&0xFF)*4)==pool: out.append(a)
    return out
def refs(val):
    for p in pools(val):
        print('pool %08X <- %s'%(p, ' '.join('%08X'%x for x in loaders(p))))
if __name__=='__main__':
    if sys.argv[1]=='refs':
        refs(int(sys.argv[2],16))
    else:
        dis(int(sys.argv[1],16), int(sys.argv[2],16))
