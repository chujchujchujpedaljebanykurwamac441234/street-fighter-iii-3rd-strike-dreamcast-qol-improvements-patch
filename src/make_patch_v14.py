"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v14 = v13 + 240p from the very
first frame. Game init 0x8CB1134E (non-VGA) set mode 56 = 0x38 (640x480i; PAL branch 58) via
0x8CB118CC and mode byte 0x8CE4FE00 = 2; the boot selector (v12 patch) switched to 240p only
later. v14: init uses 0x10 (= table 0x8CCB9B7C[4], 640x240 non-interlaced; PAL 0x12 = [12]) and
mode byte 4.
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v13 as v13
import make_patch_v12 as v12
import make_patch_v11 as v11

VERSION = 14

def build(o):
    o, labels = v12.build(o)
    o = bytearray(o)
    for a, old, new in ((0x8CB11396, 0xED02, 0xED04),    # mov #2,r13 -> #4 (mode byte)
                        (0x8CB1142A, 0xE43A, 0xE412),    # PAL: mov #58,r4 -> #0x12
                        (0x8CB1142C, 0xE438, 0xE410)):   # NTSC: mov #56,r4 -> #0x10
        k = a - base.BASE
        assert struct.unpack('<H', o[k:k + 2])[0] == old, '%08X' % a
        o[k:k + 2] = struct.pack('<H', new)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = '14 diag' if v11.LOG else VERSION
    base.build = build
    base.main()
