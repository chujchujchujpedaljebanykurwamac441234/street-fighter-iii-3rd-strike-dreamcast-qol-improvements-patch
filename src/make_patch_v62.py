"""
SF3 3rd Strike DC - v62 = v61 + the training menu can be used while the characters still play their entrance animations.

Main pages 0x8CB230C4 (NORMAL TRAINING) and 0x8CB23BD0 (PARRYING TRAINING) ignored the pad until both entrances were over
(0x8CE5A098 = number of finished entrances >= 2) and the fade (0x8CE5509C) was done.
- the first test is removed, the fade test stays
- MOVEW (wrapper of the cursor function 0x8CB2053A on these two pages): until both entrances are over a confirm on the rows
  that start a fight is dropped (NORMAL MODE / RECORDING MODE / REPLAY; parrying: DUMMY RECORDING / PARRYING TRAINING)
- GREY (hook 0x8CB6F322 in the item handler): these rows are drawn grey until then (the game's own grey, colour set 1 as
  used for REPLAY without a recording)
Code: region H 0x8CD90020..0x8CD900F4 (unreferenced Kamui function, no refs at any alignment).
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v61 as v61

VERSION = 62
BASE = base.BASE
RH = (0x8CD90020, 0x8CD900F4)
READY = 0x8CE5A098

SRC_H = r'''
MOVEW:
    mov.l r14,@-r15
    sts.l pr,@-r15
    mov r6,r14
    mov.l M_MOV,r0
    jsr @r0
    nop
    mov.l M_RDY,r1
    mov.w @r1,r2
    mov #2,r3
    cmp/ge r3,r2
    bt m_out
    add #-3,r14             ; last row 7 -> rows 0..2, 5 -> rows 0..1
    shar r14
    mov.l M_CUR,r1
    mov.b @r1,r2
    cmp/gt r14,r2
    bt m_out
    mov.l M_A04,r1
    mov.w @r1,r2
    mov.w M_280,r3
    tst r3,r2
    bt m_out
    mov #0,r2
    mov.w r2,@r1
m_out:
    lds.l @r15+,pr
    rts
    mov.l @r15+,r14

GREY:
    mov.b @(4,r14),r0
    mov #2,r1
    tst r0,r0
    bt g_t
    cmp/eq #11,r0
    bf g_go
    mov #1,r1
g_t:
    mov.w M_392,r0
    mov.w @(r0,r14),r2
    cmp/gt r1,r2
    bt g_go
    mov.l M_RDY,r3
    mov.w @r3,r2
    mov #2,r3
    cmp/ge r3,r2
    bt g_go
    mov #1,r13
g_go:
    mov.w M_392,r0          ; the replaced instructions
    mov.w @(r0,r14),r0
    cmp/eq #99,r0
    bf g_n
    mov.l M_32C,r1
    mov.l M_36C,r0
    jmp @r1
    nop
g_n:
    mov.l M_332,r1
    jmp @r1
    nop
M_280:  .word 0x0280
M_392:  .word 0x0392
    .align 4
M_MOV:  .long 0x8CB2053A
M_RDY:  .long 0x%08X
M_CUR:  .long 0x8CE56926
M_A04:  .long 0x8CE56A04
M_32C:  .long 0x8CB6F32C
M_36C:  .long 0x8CB6F36C
M_332:  .long 0x8CB6F332
''' % READY

def build(o):
    o, labels = v61.build(o)
    prev = o
    o = bytearray(o); ok = set()
    put16, put32 = v60.patcher(o, ok)
    orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
    lo, hi = RH[0] - BASE, RH[1] - BASE
    assert o[lo:hi] == orig[lo:hi]
    blobs, L = assemble({RH[0]: SRC_H})
    b = blobs[RH[0]]
    assert len(b) % 2 == 0 and RH[0] + len(b) <= RH[1], 'region H %08X' % (RH[0] + len(b))
    o[lo:hi] = b + b'\x09\x00' * ((RH[1] - RH[0] - len(b)) // 2)
    print('blob %08X..%08X (limit %08X)' % (RH[0], RH[0] + len(b), RH[1]))
    for a in (0x8CB231B4, 0x8CB23C88):     # bt +2 / bra far / nop -> bra +2 / nop / nop
        put16(a, 0x8901, 0xA001)
        put16(a + 2, struct.unpack_from('<H', o, a + 2 - BASE)[0], 0x0009)
        assert prev[a + 4 - BASE:a + 6 - BASE] == b'\x09\x00' and prev[a + 3 - BASE] >> 4 == 0xA, hex(a)
    put32(0x8CB2324C, 0x8CB2053A, L['MOVEW'])
    put32(0x8CB23D64, 0x8CB2053A, L['MOVEW'])
    i = 0x8CB6F322 - BASE
    assert struct.unpack_from('<5H', o, i) == (0x9012, 0x00ED, 0x8863, 0x8B03, 0xC710), [hex(x) for x in struct.unpack_from('<5H', o, i)]
    o[i:i + 10] = struct.pack('<HHHI', 0xD001, 0x402B, 0x0009, L['GREY']); ok.update(range(i, i + 10))
    v43.DEAD_SRC[:] = [RH]
    v43.check_refs(prev, o, ok)
    labels.update(L)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
