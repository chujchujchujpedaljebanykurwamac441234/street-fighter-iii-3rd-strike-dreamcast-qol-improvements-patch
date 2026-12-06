"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v8 = v6 + early render start (v7 with a working trigger, see v8_src.py).

Display lag -1 frame: render starts when the TA finishes the scene instead of at the next
vblank (see v7_src.py). Patch: 0x8CD9101E (TA-end handler entry) -> mov.l @(pad word
0x8CD910B0 := TAW),r0 / jmp @r0 / nop; TAW re-executes the 3 replaced instructions and
continues at 0x8CD91024. Code after the v6 code in 0x8CC3427C..0x8CC34642.
`python make_patch_v7.py log` builds the diagnostic variant (v5 logger on top, folder "v7 log").
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v6 as v6
import v8_src as v7_src, v5_src

VERSION = 8
BASE = base.BASE
CODE_HI = 0x8CC34642
LOG = len(sys.argv) > 1 and sys.argv[1] == 'log'

def build(o):
    o, labels = v6.build(o)
    o = bytearray(o)
    def off(a): return a - BASE
    def put(a, data): o[off(a):off(a) + len(data)] = data
    def expect(a, hexs):
        h = bytes.fromhex(hexs.replace(' ', ''))
        assert o[off(a):off(a) + len(h)] == h, 'unexpected bytes at %08X' % a
    p32 = lambda v: struct.pack('<I', v)
    g32 = lambda a: struct.unpack('<I', o[off(a):off(a) + 4])[0]
    org = (max(v for k, v in labels.items() if 0x8CC3427C <= v < CODE_HI) + 0x20 + 3) & ~3
    expect(0x8CD9101E, '1e d3 0f d1 32 60 1b d7')
    expect(0x8CD910B0, '09 00 09 00')
    for a in range(org, CODE_HI, 2): assert o[off(a):off(a) + 2] == b'\x09\x00', '%08X not free' % a
    if LOG:
        org2 = 0x8CC34340 + 0x100          # TAW_DIAG ~0x100 bytes, logger after it
        pools = {0x8CB11548: 'WVBL', 0x8CB1126C: 'W_LOOP', 0x8CB1125C: 'W_FEND', 0x8CD5A660: 'W_PD',
                 0x8CD5A648: 'W_KR', 0x8CD5A65C: 'W_KB'}
        tg = {p: g32(p) for p in pools}
        lsrc = v5_src.SRC_CORE.replace('0x8CB11A3C', '0x%08X' % tg[0x8CB11548])             + v5_src.wrapper('W_LOOP', 4, tg[0x8CB1126C], v5_src.FD9C)             + v5_src.wrapper('W_FEND', 6, tg[0x8CB1125C], v5_src.FD9C)             + v5_src.wrapper('W_PD', 8, tg[0x8CD5A660], v5_src.PD)             + v5_src.wrapper('W_KR', 10, tg[0x8CD5A648], v5_src.FD9C)             + v5_src.wrapper('W_KB', 12, tg[0x8CD5A65C], v5_src.FD9C)
        blobs, l7 = assemble({org: v7_src.SRC_DIAG, org2: lsrc})
        assert org + len(blobs[org]) <= org2
        assert org2 + len(blobs[org2]) <= CODE_HI, 'logger does not fit'
        for a, b in blobs.items(): put(a, b)
        l5 = l7
        for p, n in pools.items(): put(p, p32(l5[n]))
        expect(0x8CD90C3A, '1c d1 e2 23 05 a0 22 21')
        expect(0x8CD906A2, '53 6c 32 d0 08 4c b6 0c')
        put(0x8CD90CAC, p32(l5['SRS']))
        put(0x8CD90C3E, struct.pack('<HH', 0x412B, 0x0009))
        d2 = (0x8CD90738 - ((0x8CD906A2 & ~3) + 4)) // 4
        put(0x8CD906A2, struct.pack('<HHHH', 0xD000 | d2, 0x402B, 0x0009, 0x0009))
        put(0x8CD90738, p32(l5['SFL']))
        print('diag TAW %08X..%08X, logger %08X..%08X' % (org, org + len(blobs[org]), org2, org2 + len(blobs[org2])))
        data = blobs[org]
    else:
        blobs, l7 = assemble({org: v7_src.SRC})
        data = blobs[org]; assert org + len(data) <= CODE_HI
        put(org, data)
    put(0x8CD910B0, p32(l7['TAW']))
    disp = (0x8CD910B0 - ((0x8CD9101E & ~3) + 4)) // 4
    put(0x8CD9101E, struct.pack('<HHH', 0xD000 | disp, 0x402B, 0x0009))
    labels.update(l7)
    end = org + len(data)
    print('v8 code %08X..%08X' % (org, end))
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = '8 diag' if LOG else VERSION
    base.build = build
    base.main()
