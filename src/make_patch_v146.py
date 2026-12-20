"""
SF3 3rd Strike DC - v146 = v145 + no position reset in REPLAY either.

User 2026-12-16: the position reset still works in REPLAY, where it makes no sense; switch it off there as in RECORDING (v139).
- MAPR (v139) tested A1F 0x8CE56A1F == 1; now A1F != 0 (1 RECORDING, 2 recording end, 3 REPLAY) -> no direction, so
  START + direction there = plain START (REPLAY: restart the replay, v129; hold = menu). FREE PRACTICE (A1F 0) unchanged.
  Two instructions of MAPR: cmp/eq #1,r0 -> tst r0,r0; bt -> bf.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v140 as v140
import make_patch_v145 as v145
import pay

VERSION = 146
BASE = base.BASE

def build(o):
    o, labels = v145.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    a = L['MAPR']
    v140.pins16(o, L, a + 4, 0x8801, 0x2008)            # cmp/eq #1,r0 -> tst r0,r0
    i = pay.PSRC + 0x80 - BASE + a + 6 - pay.PDST
    w = struct.unpack_from('<H', o, i)[0]
    assert w >> 8 == 0x89, '%04X' % w
    v140.pins16(o, L, a + 6, w, 0x8B00 | (w & 0xFF))    # bt -> bf
    v43.check_refs(prev, o, set(pay.OK))
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
