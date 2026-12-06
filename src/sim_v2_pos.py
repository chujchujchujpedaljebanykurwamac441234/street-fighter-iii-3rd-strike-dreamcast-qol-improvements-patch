import sys, os
sys.path.insert(0, '../tools'); sys.path.insert(0, '.')
from sh4sim import CPU
import make_patch_v2 as mp
ram = bytearray(open('dumps/bcfg_ram.bin', 'rb').read())
orig = open('files/1ST_READ.BIN', 'rb').read(); new, L = mp.build(orig)
for i in range(len(orig)):
    if orig[i] != new[i]: ram[0x10000 + i] = new[i]
c = CPU(); c.load(0x8C000000, ram)
out = []
for k in range(200):
    o = 0x8CE6B4C0 + k * 0x680
    if not (c.rb(o) and c.r16(o + 8) == 23): continue
    c.call(0x8CB5A30E, r4=o)
    g = c.r16(o + 0x96)
    c.wb(0x8CE5660E + g, 1); c.wb(0x8CE56726 + g, 1); c.w16(o + 38, 0)
    c.call(0x8CB5A0AC, r4=o)
    sx = lambda v: v - 65536 if v & 0x8000 else v
    out.append((c.r16(o + 0x38E), c.rb(o + 4), sx(c.r16(o + 70)), sx(c.r16(o + 106)), g))
for p, row, x, y, g in sorted(out): print('P%d row %2d g %3d x %4d y %4d' % (p + 1, row, g, x, y))
