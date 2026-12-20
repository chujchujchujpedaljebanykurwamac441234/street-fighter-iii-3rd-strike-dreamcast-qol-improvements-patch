"""
SF3 3rd Strike DC - v127 = v126 + BUG FIX: v123's RP (start position choice state) and v124's HPB (life digits) were placed
inside v118's REPLAY HITSTOP bitmaps (BM = VAR+0x1010 .. VAR+0x1E10): a recording longer than ~32 s (frame 1920+ of 1P's
bitmap) overwrote the choice state / saved roles, and the life digits written every frame overwrote replay bits of frames
2176+. Both moved to free space after the bitmaps: RP -> VAR+0x1E40, HPB -> VAR+0x1E60 (literal pools patched in place).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v118 as v118
import make_patch_v123 as v123
import make_patch_v124 as v124
import make_patch_v126 as v126
import pay

VERSION = 127
BASE = base.BASE
RP = pay.VAR + 0x1E40
HPB = pay.VAR + 0x1E60
assert v118.BM + 2 * v118.BMSZ <= RP and HPB + 4 <= pay.VAR + 0x2000

def build(o):
    o, labels = v126.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 28, n
    ok = set(pay.OK)
    o = bytearray(o)
    for k in ('q123_RP', 'g123_RP', 'k123_RP', 'b123_RP'): v70.pconst(o, L, k, v123.RP, RP)
    v70.pconst(o, L, 'h124_B', v124.HPB, HPB)
    put16, put32 = v60.patcher(o, ok)
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
