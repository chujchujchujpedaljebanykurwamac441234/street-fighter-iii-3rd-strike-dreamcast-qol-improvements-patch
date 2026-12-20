"""
SF3 3rd Strike DC - v108 = v107 + the CAPCOM logo comes right after the memory-card auto-load at power-on.

User 2026-12-12: after the first VMU loading screen nothing happens for a while unless a button is pressed.
Boot task 0x8CB14438 (object 0x8CE1782C), state @9 (fn 0x8CB14470): 2 = wait for the auto-load (0x8CE17C78 + 7 = 0), then
@9 = 3 with timer @14 = 0x00F0 (literal 0x8CB14532); state 3 counts it down (240 frames of black, about 4-5 s) or ends at an
attack / START button on either pad (0x07F0), then scene 1 (CAPCOM logo, attract).
- the literal 0x8CB14532: 0x00F0 -> 0x0001 (only reader 0x8CB1452A).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v80 as v80
import make_patch_v107 as v107

VERSION = 108
BASE = base.BASE

def build(o):
    o, labels = v107.build(o)
    prev = o
    o = bytearray(o); ok = set()
    put16, put32 = v60.patcher(o, ok)
    put16(0x8CB14532, 0x00F0, 0x0001)
    v43.check_refs(prev, o, ok)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
