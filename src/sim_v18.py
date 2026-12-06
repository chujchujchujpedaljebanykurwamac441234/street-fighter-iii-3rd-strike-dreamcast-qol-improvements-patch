"""v18 diag: does the pause item draw (type 0 row 0) also draw the 3 stat lines?"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
sys.argv = sys.argv[:1]
from sh4sim import CPU
import make_patch_v18 as mp
ram0 = bytearray(open(os.path.join(HERE, 'dumps', 'pause_ram.bin'), 'rb').read())
orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
new, L = mp.build(orig)
ram = bytearray(ram0)
for i in range(len(orig)):
    if orig[i] != new[i]: ram[0x10000 + i] = new[i]
c = CPU(); c.load(0x8C000000, ram); c.log = []
c.stubs[0x8CD62AE0] = lambda c: c.log.append(('TXT', c.R[4], c.R[5], c.R[6], c.cstr(c.R[7], 0)))
c.stubs[0x8CB3635E] = lambda c: c.log.append(('CELL', c.R[4], c.R[5], c.cstr(c.R[7], 0)))
objs = [0x8CE6B4C0 + k * 0x680 for k in range(200)]
objs = [o for o in objs if c.rb(o) and c.r16(o + 8) == 10]
o = objs[0]
for mode in (0, 1, 5):
    for typ, row in ((0, 0), (0, 1)):
        c.wb(0x8CE569F4, mode); c.wb(o + 4, typ); c.w16(o + 0x392, row); c.wb(o + 0x214, 0); c.w16(o + 0x390, 0)
        c.w16(o + 102, 20); c.w16(o + 106, 12); c.w16(o + 0x38E, 0); c.wb(0x8CE56926, 1)
        for i in range(4): c.wb(0x8CE568A8 + i, 0)
        c.log = []; c.call(0x8CB55B20, r4=o)
        print(mode, typ, row, c.log)
