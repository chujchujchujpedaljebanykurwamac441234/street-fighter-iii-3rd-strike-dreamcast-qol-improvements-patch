"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v26 = v25 + no HANDICAP in
VERSUS (handicap stays at its default, stage select unchanged).
Screen after both players picked characters = screen state 7/8 of 0x8CE55026 (table 0x8CCBCC34):
init 0x8CB324A4 creates sprite objects via 0x8CB653A8 (slot 135/136 = 1P/2P HANDICAP boxes,
137 = STAGE SELECT box) and text objects 0x8CB6EAB4 (handler 0x8CB6EA50: type 0 = handicap stars
from 0x8CE569F8[2*0x8CE56A1D + p], type 1 = stage name 0x8CE56A06).
Per-player sub-state 0x8CE5501A[4p+2] (table 0x8CCBCC5C): 0 handicap 0x8CB326F2 (input
0x8CB3292C, A -> 2 = stage select, or 1 = wait if the other player already has it), 1 wait,
2 stage select, 3 done. Players run in order 1P, 2P every frame -> 1P gets stage select.
  0x8CB326F8  bsr handicap input -> nop          0x8CB32706  bt (no A) -> nop  (always confirm)
  0x8CB3270A  jsr confirm sound  -> nop          0x8CB32510 / 0x8CB3252C  jsr create box 135/136 -> nop
  0x8CB6EA72  text handler type 0 (stars) -> skip drawing
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v25 as v25

VERSION = 26
BASE = base.BASE

def build(o):
    o, labels = v25.build(o)
    o = bytearray(o)
    def put16(a, old, new):
        k = a - BASE
        assert struct.unpack('<H', o[k:k + 2])[0] == old, 'unexpected %08X' % a
        o[k:k + 2] = struct.pack('<H', new)
    put16(0x8CB326F8, 0xB118, 0x0009)
    put16(0x8CB32706, 0x8934, 0x0009)
    put16(0x8CB3270A, 0x420B, 0x0009)
    put16(0x8CB32510, 0x4D0B, 0x0009)
    put16(0x8CB3252C, 0x4D0B, 0x0009)
    put16(0x8CB6EA72, 0x8903, 0x8900 | ((0x8CB6EAAA - (0x8CB6EA72 + 4)) // 2))
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
