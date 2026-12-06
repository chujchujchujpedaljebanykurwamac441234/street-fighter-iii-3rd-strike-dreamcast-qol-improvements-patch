import sys, struct
from lag_report import lz4_block
def load(p):
    d = open(p,'rb').read()
    if d[:8]==b'DEECYSAV':
        v,u,c = struct.unpack('<III', d[8:20]); d = lz4_block(d[20:20+c])
    i = d.find(bytes.fromhex('e62f01e3d62fc62f'))
    return d, i - (0x8CB11A3C-0x8C000000)
a, ba = load(sys.argv[1]); b, bb = load(sys.argv[2])
print('sizes', len(a), len(b), 'ram bases %X %X' % (ba, bb))
# non-RAM part (before RAM) - registers
print('pre-RAM diffs:')
n=0
for i in range(min(ba, bb)):
    if a[i]!=b[i]:
        n+=1
        if n<=60: print('  %06X %02X %02X' % (i, a[i], b[i]))
print('  total', n)
ra = a[ba:ba+0x1000000]; rb = b[bb:bb+0x1000000]
lo, hi = 0xE00000, 0xF40000   # game BSS + libs
runs=[]; i=lo
while i<hi:
    if ra[i]!=rb[i]:
        j=i
        while j<hi and ra[j]!=rb[j]: j+=1
        runs.append((i,j)); i=j
    else: i+=1
print('RAM diff runs in 8CE00000..8CF40000:', len(runs))
for s,e in runs[:400]:
    if e-s<=8: print('  %08X %s | %s' % (0x8C000000+s, ra[s:e].hex(), rb[s:e].hex()))
