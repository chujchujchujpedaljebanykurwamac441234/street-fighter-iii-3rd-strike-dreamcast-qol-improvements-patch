"""
SF3 3rd Strike DC - v119 = v118 + START held only HOLD = 20 frames (~1/3 s) opens the pause menu / TRAINING MENU, every mode.

User 2026-12-13: holding START ~1 s (v82, 60 frames) is too long; about 1/3 s.
The v82 value 60 is an immediate in the assembled payload (keep_old would bring the old words back if the sources were just
re-formatted), so it is changed in place after install:
- HEDGE: cmp/eq #60,r0 (x3: done, reached, release after done)  -> #HOLD
- PCHK: mov #59,r0 (offer the pause again next frame)             -> #HOLD-1
- PRS4 (training, v82) and PRS6 (frozen, v92): mov #60,r0 (counted as done) -> #HOLD
A short START (TAP, v98 character switch) is now a release within 1..19 frames.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v82 as v82
import make_patch_v118 as v118
import pay

VERSION = 119
BASE = base.BASE
HOLD = 20
OLD = v82.HOLD

def imm(o, L, name, end, old, new, count):
    """replace halfword opcode old -> new in the payload from label `name` to label `end`"""
    a, b = L[name], L[end]; assert 0 < b - a < 0x400
    i0 = pay.PSRC + 0x80 - BASE + a - pay.PDST
    hits = [i0 + k for k in range(0, b - a, 2) if struct.unpack_from('<H', o, i0 + k)[0] == old]
    assert len(hits) == count, (name, hex(old), len(hits))
    for i in hits: struct.pack_into('<H', o, i, new)

def build(o):
    o, labels = v118.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 21, n
    ok = set(pay.OK)
    o = bytearray(o)
    imm(o, L, 'HEDGE', 'q2h_PAD', 0x8800 | OLD, 0x8800 | HOLD, 3)
    imm(o, L, 'PCHK', 'q2c_end', 0xE000 | OLD - 1, 0xE000 | HOLD - 1, 1)
    imm(o, L, 'PRS4', 'q2t_400', 0xE000 | OLD, 0xE000 | HOLD, 1)
    imm(o, L, 'p6_fz', 'p6_q', 0xE000 | OLD, 0xE000 | HOLD, 1)
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
