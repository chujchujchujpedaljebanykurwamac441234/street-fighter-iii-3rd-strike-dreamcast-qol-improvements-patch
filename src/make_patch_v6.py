"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v6 = v4 + fresh pad read.

Input lag -1 frame (measured with the v5 logger, see v6_src.py). Based on v4 (no logger).
  pool 0x8CB1126C (main loop call 0x8CD55D46)   -> W_TOP
  0x8CB11BF2 (vblank callback tail)              -> mov.l (pool 0x8CB11CAC := TAIL),r0 / jmp @r0 / nop
Code: unreferenced function 0x8CC3427C..0x8CC34642 (also used by the v5 logger, which ran fine).
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v4 as v4
import v6_src

VERSION = 6
BASE = base.BASE
CODE_LO, CODE_HI = 0x8CC3427C, 0x8CC34642

def build(o):
    o, labels = v4.build(o)
    o = bytearray(o)
    def off(a): return a - BASE
    def put(a, data): o[off(a):off(a) + len(data)] = data
    def expect(a, hexs):
        h = bytes.fromhex(hexs.replace(' ', ''))
        assert o[off(a):off(a) + len(h)] == h, 'unexpected bytes at %08X' % a
    p32 = lambda v: struct.pack('<I', v)
    expect(CODE_LO, 'e6 2f d6 2f c6 2f')
    expect(CODE_HI - 4, '0b 00 f6 6e')
    expect(0x8CB11BF2, '2e d3 2e d2 2f d1 d1 23 0b 41 e1 22')
    expect(0x8CB11A74, '00 e4 43 6d d4 b0')
    expect(0x8CB11CAC, 'ee fd e4 8c')
    expect(0x8CB1126C, '46 5d d5 8c')
    put(CODE_LO, b'\x09\x00' * ((CODE_HI - CODE_LO) // 2))
    blobs, l6 = assemble({CODE_LO: v6_src.SRC})
    data = blobs[CODE_LO]
    assert CODE_LO + len(data) <= CODE_HI
    put(CODE_LO, data)
    put(0x8CB1126C, p32(l6['W_TOP']))
    put(0x8CB11CAC, p32(l6['TAIL']))
    # 0x8CB11BF2: mov.l @(0x8CB11CAC),r0 / jmp @r0 / nop  (rest up to 0x8CB11BFE unreachable)
    disp = (0x8CB11CAC - ((0x8CB11BF2 & ~3) + 4)) // 4
    put(0x8CB11BF2, struct.pack('<HHHHHH', 0xD000 | disp, 0x402B, 0x0009, 0x0009, 0x0009, 0x0009))
    labels.update(l6)
    print('v6 code %08X..%08X (%d bytes)' % (CODE_LO, CODE_LO + len(data), len(data)))
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
