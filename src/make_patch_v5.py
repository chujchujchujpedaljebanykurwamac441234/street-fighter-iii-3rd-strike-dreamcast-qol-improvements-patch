"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v4 + DIAGNOSTIC lag logger (v5).

Not a release build. Logs a timeline of input / game loop / render / flip events into a
32 KB ring buffer at 0x8CEE4000 (see v5_src.py); read it from a Deecy save state with
lag_report.py.
Hooks (all checked against original bytes):
  pool 0x8CB11548 vblank callback 0x8CB11A3C      -> WVBL
  pool 0x8CB1126C main loop top call 0x8CD55D46   -> W_LOOP
  pool 0x8CB1125C frame end 0x8CD5A50E            -> W_FEND
  pool 0x8CD5A660 pdExecPeripheralServer          -> W_PD
  pool 0x8CD5A648 Kamui 0x8CD75340                -> W_KR
  pool 0x8CD5A65C Kamui 0x8CD74E00                -> W_KB
  0x8CD90C3A STARTRENDER write  (pool 0x8CD90CAC -> SRS, bra -> jmp @r1)
  0x8CD906A2 FLIP (buffer state := 7), jmp via pad word 0x8CD90738 -> SFL
Code: unreferenced function 0x8CC3427C..0x8CC34642.
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v4 as v4
import v5_src

VERSION = 5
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
    def p32(v): return struct.pack('<I', v)
    expect(CODE_LO, 'e6 2f d6 2f c6 2f')
    expect(CODE_HI - 4, '0b 00 f6 6e')
    pools = {0x8CB11548: 0x8CB11A3C, 0x8CB1126C: 0x8CD55D46, 0x8CB1125C: 0x8CD5A50E,
             0x8CD5A660: 0x8CD564F2, 0x8CD5A648: 0x8CD75340, 0x8CD5A65C: 0x8CD74E00,
             0x8CD90CAC: 0xA05F8014}
    for p, v in pools.items(): assert o[off(p):off(p) + 4] == p32(v), 'pool %08X' % p
    expect(0x8CD90C3A, '1c d1 e2 23 05 a0 22 21')   # mov.l ..,r1 / mov.l r14,@r3 / bra / mov.l r2,@r1
    expect(0x8CD906A2, '53 6c 32 d0 08 4c b6 0c')   # mov r5,r12 / mov.l ..,r0 / shll2 r12 / mov.l r11,@(r0,r12)
    expect(0x8CD90738, '09 00 09 00')               # alignment padding (unreachable)
    put(CODE_LO, b'\x09\x00' * ((CODE_HI - CODE_LO) // 2))
    blobs, l5 = assemble({CODE_LO: v5_src.SRC})
    data = blobs[CODE_LO]
    assert CODE_LO + len(data) <= CODE_HI, 'code too big: %d' % len(data)
    put(CODE_LO, data)
    for p, name in ((0x8CB11548, 'WVBL'), (0x8CB1126C, 'W_LOOP'), (0x8CB1125C, 'W_FEND'),
                    (0x8CD5A660, 'W_PD'), (0x8CD5A648, 'W_KR'), (0x8CD5A65C, 'W_KB'),
                    (0x8CD90CAC, 'SRS')):
        put(p, p32(l5[name]))
    put(0x8CD90C3E, struct.pack('<HH', 0x412B, 0x0009))          # jmp @r1 / nop
    # mov.l @(0x8CD90738),r0 / jmp @r0 / nop / nop
    disp = (0x8CD90738 - ((0x8CD906A2 & ~3) + 4)) // 4
    put(0x8CD906A2, struct.pack('<HHHH', 0xD000 | disp, 0x402B, 0x0009, 0x0009))
    put(0x8CD90738, p32(l5['SFL']))
    labels.update(l5)
    print('logger code %08X..%08X (%d bytes, free %d)' % (CODE_LO, CODE_LO + len(data), len(data),
                                                         CODE_HI - CODE_LO - len(data)))
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
