"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v35 = v30 + RED option values
that differ from the default (v31/v32 had no effect: text is drawn glyph by glyph through the scratch object 0x8CEA0004,
filled from the text object in 0x8CB92FD0 without +0x246/+0x248, which stay 0).
  0x8CB9302E (end of scratch setup) -> bsr TGLY; mov r14,r4; mov #0,r4; bra 0x8CB930A8; mov r4,r12
  TGLY: scratch +10 = text +10, scratch +0x233 = 0 (moved original code), scratch tint = TCALC(text)
  TCALC: kind-64 value objects (option menus only) get +0x246=2/+0x248=12 (FF3333) when
         value 0x8CE569A4 + 20*(+0x392) + 10*(+0x214) + row != default (DEFT), else 0/0 (original).
Code at 0x8CB93E88 (FREE2 tail, within bsr range).
v34: red only in GAME OPTION and SYSTEM DIRECTION (user: not SOUND / MEMORY CARD).
v35: + DIRECTION pages (7 pages, L/R): value objects kind 51 (handler 0x8CB61C88, text builder 0x8CB61DE4)
already compare value 0x8CE17F18[7*page(0x8CE56A38)+row] with default 0x8CCC6716[...] and give every
glyph palette offset 24 (glyph +4) when different -> TCALC: kind 51 with first glyph +4 (obj +0x39C) != 0 -> red.
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v30 as v30

VERSION = 35
BASE = base.BASE
ORG = 0x8CB93E88
TINT_TABLE, TINT_ENTRY = 2, 12
ORIG_SITE = 'ea8400e4da805d90440d36a0436c'
SRC = r'''
TGLY:
    sts.l pr,@-r15
    bsr TCALC
    nop
    mov.w W246,r0
    mov.w r1,@(r0,r13)
    add #2,r0
    mov.w r2,@(r0,r13)
    mov.b @(10,r4),r0
    mov.b r0,@(10,r13)
    mov.w W233,r0
    mov #0,r1
    mov.b r1,@(r0,r13)
    lds.l @r15+,pr
    rts
    nop
TCALC:
    mov #0,r1
    mov #0,r2
    mov.w @(8,r4),r0
    cmp/eq #51,r0
    bt t_dir
    cmp/eq #64,r0
    bf t_set
    mov.w W392,r0
    mov.w @(r0,r4),r1
    mov r1,r2
    shll2 r1
    add r2,r1
    shll2 r1
    mov.w W214,r0
    mov.b @(r0,r4),r2
    extu.b r2,r2
    mov r2,r3
    shll2 r2
    add r3,r2
    add r2,r2
    add r2,r1
    mov.b @(4,r4),r0
    extu.b r0,r0
    add r0,r1
    mov.l K_VALS,r2
    add r1,r2
    mov.b @r2,r3
    extu.b r3,r3
    mova DEFT,r0
    mov r0,r2
t_loop:
    mov.b @r2+,r0
    cmp/eq #-1,r0
    bt t_def
    extu.b r0,r0
    cmp/eq r1,r0
    mov.b @r2+,r0
    bf t_loop
    extu.b r0,r0
    cmp/eq r3,r0
    bt t_def
t_red:
    mov #%d,r1
    bra t_set
    mov #%d,r2
t_def:
    mov #0,r1
    mov #0,r2
t_set:
    rts
    nop
t_dir:
    mov.w W39C,r0
    mov.w @(r0,r4),r0
    tst r0,r0
    bt t_set
    bra t_red
    nop
W392: .word 0x0392
W214: .word 0x0214
W246: .word 0x0246
W39C: .word 0x039C
W233: .word 0x0233
    .align 4
DEFT: .byte 0,2, 1,2, 2,1, 3,1, 4,1, 5,1, 6,0, 7,0, 0x3C,0, 0xFF
    .align 4
K_VALS: .long 0x8CE569A4
''' % (TINT_TABLE, TINT_ENTRY)

def build(o):
    o, labels = v30.build(o)
    o = bytearray(o)
    blobs, l = assemble({ORG: SRC, 0x8CB9302E: 'bsr TGLY\n    mov r14,r4\n    mov #0,r4\n    bra AFTER\n    mov r4,r12\n    nop\n    nop\n'}, extra_labels={'AFTER': 0x8CB930A8})
    orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
    blob = blobs[ORG]
    assert ORG + len(blob) <= 0x8CB93F4A, hex(ORG + len(blob))
    assert o[ORG - BASE:ORG - BASE + len(blob)] == orig[ORG - BASE:ORG - BASE + len(blob)], 'space used'
    k = 0x8CB9302E - BASE
    assert o[k:k + 14].hex() == ORIG_SITE, o[k:k + 14].hex()
    assert len(blobs[0x8CB9302E]) == 14
    for org, data in blobs.items(): o[org - BASE:org - BASE + len(data)] = data
    labels.update(l)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
