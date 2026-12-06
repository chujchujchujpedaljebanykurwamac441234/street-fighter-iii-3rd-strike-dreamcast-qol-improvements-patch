"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v12 = v11 + 240p by default.
Boot video selector 0x8CB28F0A (called once at boot via 0x8CB28EDC with P1/P2 pad words; skipped
on VGA): mode byte 0x8CE4FE00 indexes table 0x8CCB9B7C (+8 PAL): 2 = 0x38 640x480i,
3 = 0x10000, 4 = 0x10 640x240 non-interlaced (240p). Original: mode = max(mode, 2), then
Start+X -> 2, Start+Y -> 3, Start+L -> 4. v12: mode = 4 by default; Start+X / Start+Y still work.
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v11 as v11

VERSION = 12

def build(o):
    o, labels = v11.build(o)
    o = bytearray(o)
    a = 0x8CB28F18 - base.BASE
    old = struct.pack('<7H', 0x6250, 0xE602, 0x622C, 0x3263, 0x8D01, 0x674D, 0x2560)
    assert bytes(o[a:a + 14]) == old, 'unexpected bytes at 8CB28F18: ' + o[a:a + 14].hex()
    # mov #4,r2 / mov #2,r6 / mov.b r2,@r5 / nop / nop / extu.w r4,r7 / nop
    o[a:a + 14] = struct.pack('<7H', 0xE204, 0xE602, 0x2520, 0x0009, 0x0009, 0x674D, 0x0009)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
