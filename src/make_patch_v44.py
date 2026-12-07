"""
SF3 3rd Strike DC - v44 = v43 + keyboard key maps (KMAP, 2 ports x 16 bytes) saved on the VMU.

The system file STF3_3RD.SYS is 0x600 bytes = VMS header 0x80 + icon 0x200 + data 0x380 (BUS header
struct +104 data ptr, +108 size 0x380, builder 0x8CB473D0). The game copies only the 0x200-byte config block
(0x8CE18110 + 0x200 * [0x8CE56A1D], checksum at +0x1FC) into the data, so data +0x200..+0x37F is free.
Load: 0x8CB47316 reads the whole file into a 0x600 buffer [0x8CE6ACA8]; block = buffer + 0x280.

Save hook: pool 0x8CB47564 (only reader 0x8CB47444: checksum of the block, r12 = data buffer) -> KSAVE:
  original checksum, then data +0x200 = "KBD1", +0x204 = KMAP (32 bytes).
Load hook: pools 0x8CB148E0 / 0x8CB153D4 (checksum verify 0x8CB28A4A, 0 = ok) -> KLOAD:
  original verify; when ok and buffer +0x480 holds "KBD1", KMAP = buffer +0x484 (32 bytes).
Older saves have zeros there -> default keys stay.
Code in the unreferenced game fn 0x8CC32DF6..0x8CC32EF4.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v43 as v43

VERSION = 44
BASE = base.BASE
R_H = (0x8CC32DF6, 0x8CC32EF4)
SAVE_POOL = 0x8CB47564
LOAD_POOLS = (0x8CB148E0, 0x8CB153D4)
MAGIC = 0x3144424B      # "KBD1"

SRC = r'''
KSAVE:
    sts.l pr,@-r15
    mov.l S_CSUM,r0
    jsr @r0
    nop
    mov.w S_200,r4
    add r12,r4
    mov.l S_MAG,r1
    mov.l r1,@r4
    add #4,r4
    mov.l S_KMAP,r5
    mov #32,r6
s_lp:
    mov.b @r5+,r0
    mov.b r0,@r4
    dt r6
    bf/s s_lp
    add #1,r4
    lds.l @r15+,pr
    rts
    nop
KLOAD:
    sts.l pr,@-r15
    mov.l S_VER,r0
    jsr @r0
    nop
    tst r0,r0
    bf l_out
    mov.l S_BUF,r4
    mov.l @r4,r4
    mov.w S_480,r1
    add r1,r4
    mov.l @r4+,r1
    mov.l S_MAG,r2
    cmp/eq r1,r2
    bf l_ok
    mov.l S_KMAP,r5
    mov #32,r6
l_lp:
    mov.b @r4+,r0
    mov.b r0,@r5
    dt r6
    bf/s l_lp
    add #1,r5
l_ok:
    mov #0,r0
l_out:
    lds.l @r15+,pr
    rts
    nop
S_200:  .word 0x200
S_480:  .word 0x480
    .align 4
S_CSUM: .long 0x8CB28A30
S_VER:  .long 0x8CB28A4A
S_BUF:  .long 0x8CE6ACA8
S_MAG:  .long %d
S_KMAP: .long %d
'''

def build(o):
    o, labels = v43.build(o)
    prev = o
    o = bytearray(o)
    orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
    def off(a): return a - BASE
    def rd32(a): return struct.unpack_from('<I', o, off(a))[0]
    def wr32(a, v): struct.pack_into('<I', o, off(a), v)
    blobs, L = assemble({R_H[0]: SRC % (MAGIC, labels['KMAP'])})
    lo, hi = R_H; b = blobs[lo]
    assert o[off(lo):off(hi)] == orig[off(lo):off(hi)], 'space used'
    assert lo + len(b) <= hi, hex(lo + len(b))
    o[off(lo):off(lo) + len(b)] = b
    print('blob %08X..%08X (limit %08X)' % (lo, lo + len(b), hi))
    assert rd32(SAVE_POOL) == 0x8CB28A30; wr32(SAVE_POOL, L['KSAVE'])
    for p in LOAD_POOLS:
        assert rd32(p) == 0x8CB28A4A, hex(p); wr32(p, L['KLOAD'])
    ok = set()
    for p in (SAVE_POOL,) + LOAD_POOLS: ok.update(range(off(p), off(p) + 4))
    v43.DEAD_SRC[:] = [R_H]
    v43.check_refs(prev, o, ok)
    labels.update(L)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
