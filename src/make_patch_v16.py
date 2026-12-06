"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v16 = v14 + no VMU warning
screen (the one shown stretched in 240p; v15 removed the wrong screen, mark.pzz - dropped).
Warning screen = state machine 0x8CB34E20 (boot sequence table 0x8CCB7B80; substate 0x8CE54F95:
0 fade start, 5 wait fade-in, 6 show 120 f, 7 up to 180 f or button, 8 fade out, else done:
substate 0, 0x8CB3E42C(0x24E), done flag 0x8CE54FE4 = 1). Fades come in pairs, so skipping
the screen keeps the fade state. v16: substate 0 -> bra to the done path (0x8CB34EE8).
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v14 as v14
import make_patch_v11 as v11

VERSION = 16

def build(o):
    o, labels = v14.build(o)
    o = bytearray(o)
    a = 0x8CB34E54; k = a - base.BASE
    assert bytes(o[k:k + 4]) == struct.pack('<HH', 0xE305, 0x2430), o[k:k + 4].hex()   # mov #5,r3 / mov.b r3,@r4
    disp = (0x8CB34EE8 - (a + 4)) // 2
    o[k:k + 4] = struct.pack('<HH', 0xA000 | disp, 0x0009)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = '16 diag' if v11.LOG else VERSION
    base.build = build
    base.main()
