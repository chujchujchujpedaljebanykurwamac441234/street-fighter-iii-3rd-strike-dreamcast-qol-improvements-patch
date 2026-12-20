"""
SF3 3rd Strike DC - v140 = v139 + the TRAINING life numbers sit on the life bars, at their outer ends.

User 2026-12-15 (screenshot): the HP numbers (v124, text row 5 under the bars, next to the timer) should be on the life bar
row at the outer ends: 1P left of its bar, 2P right of its bar.
Text grid (fn 0x8CB3635E) = 8 px cells on a 384 px screen (48 cells); the life bars are at y 16..23 = row 2, the 1P bar starts at
x ~28, the 2P bar ends at x ~355.
- HPD (v124) immediates in the payload: row 5 -> 2, 1P cells 18..20 -> 0..2, 2P cells 27..29 -> 45..47 (still right-aligned).
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v124 as v124
import make_patch_v139 as v139
import pay

VERSION = 140
BASE = base.BASE
ROW, X1, X2 = 2, 0, 45

def pins16(o, L, a, old, new):
    """change one instruction inside the payload (payload address a)"""
    i = pay.PSRC + 0x80 - BASE + a - pay.PDST
    assert struct.unpack_from('<H', o, i)[0] == old, '%08X = %04X' % (a, struct.unpack_from('<H', o, i)[0])
    struct.pack_into('<H', o, i, new)

def build(o):
    o, labels = v139.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    o = bytearray(o)
    x = L['h124_x']
    pins16(o, L, x - 8, 0xE400 | v124.X1, 0xE400 | X1)     # mov #X1,r4
    pins16(o, L, x - 2, 0xE400 | v124.X2, 0xE400 | X2)     # mov #X2,r4
    pins16(o, L, x, 0xE500 | v124.ROW, 0xE500 | ROW)       # mov #ROW,r5
    ok = set(pay.OK)
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
