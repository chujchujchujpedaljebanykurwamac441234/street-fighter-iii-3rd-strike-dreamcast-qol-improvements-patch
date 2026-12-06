"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v17 = v6 (-1 frame input lag,
v4 menus) + 240p from boot (v12 selector + v14 init) + no VMU warning screen (v16).
NO early render (v11/v13 code): on HW it caused slowdown in super animations, v6 does not.
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v6 as v6

VERSION = 17

def build(o):
    o, labels = v6.build(o)
    o = bytearray(o)
    def patch(a, old, new):
        k = a - base.BASE
        old = struct.pack('<%dH' % len(old), *old); new = struct.pack('<%dH' % len(new), *new)
        assert bytes(o[k:k + len(old)]) == old, '%08X: %s' % (a, o[k:k + len(old)].hex())
        o[k:k + len(new)] = new
    # v12: boot video selector default mode 4 (240p); Start+X / Start+Y still work
    patch(0x8CB28F18, (0x6250, 0xE602, 0x622C, 0x3263, 0x8D01, 0x674D, 0x2560),
                      (0xE204, 0xE602, 0x2520, 0x0009, 0x0009, 0x674D, 0x0009))
    # v14: game init sets 240p (0x10 / PAL 0x12) and mode byte 4 instead of 480i
    patch(0x8CB11396, (0xED02,), (0xED04,))
    patch(0x8CB1142A, (0xE43A,), (0xE412,))
    patch(0x8CB1142C, (0xE438,), (0xE410,))
    # v16: VMU warning screen 0x8CB34E20 substate 0 -> done path
    patch(0x8CB34E54, (0xE305, 0x2430), (0xA000 | ((0x8CB34EE8 - 0x8CB34E58) // 2), 0x0009))
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
