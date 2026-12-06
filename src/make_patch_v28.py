"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v28 = v27 + the remaining
HANDICAP graphics removed from the VERSUS stage screen (HW v27: frames + '1P/2P HANDICAP' labels
were still shown). Init 0x8CB324A4 also creates sprite objects 91/92/93 (sprites 28-30) and
120/121/122 (sprites 32-34); 120+p gets state 5 on the player's handicap confirm and 122 on the
stage confirm -> 91/92 + 120/121 = player handicap boxes, 93/122 = STAGE SELECT box (kept).
  jsr create object at 0x8CB3255E (91), 0x8CB32578 (92), 0x8CB325AC (120), 0x8CB325C8 (121) -> nop
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v27 as v27

VERSION = 28
BASE = base.BASE

def build(o):
    o, labels = v27.build(o)
    o = bytearray(o)
    for a, slot in ((0x8CB3255E, 91), (0x8CB32578, 92), (0x8CB325AC, 120), (0x8CB325C8, 121)):
        k = a - BASE
        assert struct.unpack('<HH', o[k:k + 4]) == (0x4D0B, 0xE400 | slot), 'unexpected %08X' % a
        o[k:k + 2] = struct.pack('<H', 0x0009)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
