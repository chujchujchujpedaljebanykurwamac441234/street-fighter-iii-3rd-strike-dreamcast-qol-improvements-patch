"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v15 = v14 + no logo screen.
Logo screen (mark.pzz) = state machine 0x8CB34F30 (substate 0x8CE54F95: 0 load+fade setup,
1 wait 10, 2 logo intro anim until draw(0) returns 0, 3 wait fade, 4 show 0x100 frames,
5 fade out, 6 next screen 0x8CB3E42C(0x258)). In 240p from boot (v14) it was shown stretched.
v15: logo draw fn 0x8CB3511A (only called by this screen) -> rts / r0 = 0 (nothing drawn,
intro done at once) and the show time constant 0x8CB35002 (only used at 0x8CB34FC2) 0x100 -> 1.
Fades/sequence untouched, so the screen is just a short black pause.
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v14 as v14
import make_patch_v11 as v11

VERSION = 15

def build(o):
    o, labels = v14.build(o)
    o = bytearray(o)
    def patch(a, old, new):
        k = a - base.BASE
        assert bytes(o[k:k + len(old)]) == old, '%08X: %s' % (a, o[k:k + len(old)].hex())
        o[k:k + len(new)] = new
    patch(0x8CB3511A, struct.pack('<HH', 0x2FE6, 0xC720), struct.pack('<HH', 0x000B, 0xE000))  # rts / mov #0,r0
    patch(0x8CB35002, struct.pack('<H', 0x0100), struct.pack('<H', 0x0001))
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = '15 diag' if v11.LOG else VERSION
    base.build = build
    base.main()
