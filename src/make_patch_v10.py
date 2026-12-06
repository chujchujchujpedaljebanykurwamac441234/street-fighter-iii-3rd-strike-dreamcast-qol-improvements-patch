"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v10 = v6 + early render
start with a one-time phase resync (see v10_src.py; v9 had the resync wait in the wrong place). -1 more frame of display lag vs v6.
  0x8CD9101E (TA-end handler) -> jmp TAW via pad word 0x8CD910B0
  pool 0x8CD5A65C (frame end -> Kamui 0x8CD74E00) -> W_SYNC (extra vblank wait when RESYNC)
`python make_patch_v9.py log` = diagnostic variant with the v5 logger (folder "v9 diag").
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v6 as v6
import v10_src as v9_src, v5_src

VERSION = 10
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
    org = 0x8CC34340
    for a in range(org, CODE_HI, 2): assert o[off(a):off(a) + 2] == b'\x09\x00', '%08X not free' % a
    expect(0x8CD9101E, '1e d3 0f d1 32 60 1b d7')
    expect(0x8CD910B0, '09 00 09 00')
    assert g32(0x8CB1126C) == labels['W_TOP']
    assert g32(0x8CD5A65C) == 0x8CD74E00
    srcs = {org: v9_src.src(LOG)}
    ext = {'W_TOP': labels['W_TOP']}
    if LOG:
        org2 = org + 0x150
        pools = {0x8CB11548: 'WVBL', 0x8CB1125C: 'W_FEND', 0x8CD5A660: 'W_PD'}
        tg = {p: g32(p) for p in pools}
        core = v5_src.SRC_CORE.replace('0x8CB11A3C', '0x%08X' % tg[0x8CB11548])
        # freeze the log 400 entries after the first resync (STOP word 0x8CEE3FE4)
        core = core.replace('''    .word 0x440E            ; ldc r4,sr
    mov.l K_IDX,r2''', '''    .word 0x440E            ; ldc r4,sr
    mov.l K_STOP,r2
    mov.l @r2,r3
    tst r3,r3
    bt lg_go
    mov #1,r4
    cmp/eq r4,r3
    bt lg_skip
    add #-1,r3
    mov.l r3,@r2
lg_go:
    mov.l K_IDX,r2''', 1)
        core = core.replace('''    mov.l r3,@r2
    mov.l @r15+,r4
    .word 0x440E''', '''    mov.l r3,@r2
lg_skip:
    mov.l @r15+,r4
    .word 0x440E''', 1)
        core = core.replace("K_F0:  .long 0x000000F0", "K_F0:  .long 0x000000F0\nK_STOP: .long 0x8CEE3FE4")
        assert 'lg_skip:' in core and 'K_STOP: .long' in core
        srcs[org2] = core \
            + v5_src.wrapper('W_LOOP', 4, labels['W_TOP'], v5_src.FD9C) \
            + v5_src.wrapper('W_FEND', 6, tg[0x8CB1125C], v5_src.FD9C) \
            + v5_src.wrapper('W_PD', 8, tg[0x8CD5A660], v5_src.PD)
        pools[0x8CB1126C] = 'W_LOOP'
    blobs, l9 = assemble(srcs, extra_labels=ext)
    if LOG:                                   # second pass: logger right after the v9 code
        end = (org + len(blobs[org]) + 3) & ~3
        srcs = {org: srcs[org], end: srcs[org2]}; org2 = end
        blobs, l9 = assemble(srcs, extra_labels=ext)
    assert org + len(blobs[org]) <= (org2 if LOG else CODE_HI), 'v9 code too big'
    for a, b in blobs.items():
        assert a + len(b) <= CODE_HI, 'does not fit'
        put(a, b)
    put(0x8CD910B0, p32(l9['TAW']))
    disp = (0x8CD910B0 - ((0x8CD9101E & ~3) + 4)) // 4
    put(0x8CD9101E, struct.pack('<HHH', 0xD000 | disp, 0x402B, 0x0009))
    put(0x8CD5A65C, p32(l9['W_SYNC']))
    if LOG:
        for p, n in pools.items(): put(p, p32(l9[n]))
        expect(0x8CD90C3A, '1c d1 e2 23 05 a0 22 21')
        expect(0x8CD906A2, '53 6c 32 d0 08 4c b6 0c')
        put(0x8CD90CAC, p32(l9['SRS']))
        put(0x8CD90C3E, struct.pack('<HH', 0x412B, 0x0009))
        d2 = (0x8CD90738 - ((0x8CD906A2 & ~3) + 4)) // 4
        put(0x8CD906A2, struct.pack('<HHHH', 0xD000 | d2, 0x402B, 0x0009, 0x0009))
        put(0x8CD90738, p32(l9['SFL']))
    for a, b in blobs.items(): print('blob %08X..%08X' % (a, a + len(b)))
    labels.update(l9)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = '10 diag' if LOG else VERSION
    base.build = build
    base.main()
