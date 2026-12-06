"""
SF3 3rd Strike DC - v38 DIAG (not for release) = v37 + raw controller readout for the extra-buttons project.
Every frame the task fn 0x8CB19818 (pools 0x8CB14564, 0x8CB27190, 0x8CB27374, 0x8CB274B8 -> DIAG) also draws
for ports A/B with 0x8CB3635E (immediate text, cells):
   "1P XXXXXXXX L XX R XX"     = Ninja PDS 'on' bits (struct from 0x8CD55D64(port) +8), analog R (+24), L (+26)
   "   S XXXXXXXX T X"         = 'support' (+4) capability bits, game device type 0x8CE4FDAC[p]
Code in unreferenced lib fn area 0x8CC4DD5A..0x8CC4E03C.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v37 as v37

VERSION = '38 diag'
BASE = base.BASE
ORG, END = 0x8CC4DD5C, 0x8CC4E03C
POOLS = (0x8CB14564, 0x8CB27190, 0x8CB27374, 0x8CB274B8)
SRC = r'''
DIAG:
    sts.l pr,@-r15
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov.l r12,@-r15
    mov.l D_ORIG,r0
    jsr @r0
    nop
    mov #0,r14
d_lp:
    mov.l D_PDS,r0
    jsr @r0
    mov r14,r4
    mov r0,r13
    tst r13,r13
    bt d_next
    ; line 1: "nP XXXXXXXX L XX R XX"
    mov.l D_BUF,r12
    mov r12,r4
    mov r14,r0
    add #0x31,r0
    bsr PUTC
    nop
    mov #0x50,r0
    bsr PUTC
    nop
    bsr SP
    nop
    mov.l @(8,r13),r5
    bsr HEX
    mov #8,r6
    bsr SP
    nop
    mov #0x4C,r0
    bsr PUTC
    nop
    bsr SP
    nop
    mov.w @(26,r13),r0
    mov r0,r5
    bsr HEX
    mov #2,r6
    bsr SP
    nop
    mov #0x52,r0
    bsr PUTC
    nop
    bsr SP
    nop
    mov.w @(24,r13),r0
    mov r0,r5
    bsr HEX
    mov #2,r6
    mov #0,r0
    mov.b r0,@r4
    mov r12,r7
    mov #25,r6
    mov r14,r5
    shll r5
    add #22,r5
    mov.l D_TXT,r0
    jsr @r0
    mov #2,r4
    ; line 2: "   S XXXXXXXX T X"
    mov r12,r4
    bsr SP
    nop
    bsr SP
    nop
    bsr SP
    nop
    mov #0x53,r0
    bsr PUTC
    nop
    bsr SP
    nop
    mov.l @(4,r13),r5
    bsr HEX
    mov #8,r6
    bsr SP
    nop
    mov #0x54,r0
    bsr PUTC
    nop
    bsr SP
    nop
    mov.l D_DEVT,r0
    mov.b @(r0,r14),r5
    bsr HEX
    mov #1,r6
    mov #0,r0
    mov.b r0,@r4
    mov r12,r7
    mov #25,r6
    mov r14,r5
    shll r5
    add #23,r5
    mov.l D_TXT,r0
    jsr @r0
    mov #2,r4
d_next:
    add #1,r14
    mov r14,r0
    cmp/eq #2,r0
    bf d_lp
    mov.l @r15+,r12
    mov.l @r15+,r13
    mov.l @r15+,r14
    lds.l @r15+,pr
    rts
    nop
SP:
    mov #0x20,r0
PUTC:
    mov.b r0,@r4
    rts
    add #1,r4
; HEX(r5 value, r6 digits) at r4 -> r4 advanced; uses r0-r3
HEX:
    mov #8,r1
    sub r6,r1           ; shift left 4*(8-digits): top digit to bits 31..28
    tst r1,r1
    bt h_lp
h_sh:
    shll2 r5
    shll2 r5
    dt r1
    bf h_sh
h_lp:
    mov r5,r0
    shlr16 r0
    shlr8 r0
    shlr2 r0
    shlr2 r0
    and #15,r0
    mov #10,r3
    cmp/hs r3,r0
    bf h_dig
    add #7,r0
h_dig:
    add #0x30,r0
    mov.b r0,@r4
    add #1,r4
    shll2 r5
    shll2 r5
    dt r6
    bf h_lp
    rts
    nop
    .align 4
D_ORIG: .long 0x8CB19818
D_PDS:  .long 0x8CD55D64
D_TXT:  .long 0x8CB3635E
D_DEVT: .long 0x8CE4FDAC
D_BUF:  .long BUF
BUF:    .long 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
'''

def build(o):
    o, labels = v37.build(o)
    o = bytearray(o)
    blobs, l = assemble({ORG: SRC})
    blob = blobs[ORG]
    assert ORG + len(blob) <= END, hex(ORG + len(blob))
    orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
    assert o[ORG - BASE:END - BASE] == orig[ORG - BASE:END - BASE], 'space used'
    o[ORG - BASE:ORG - BASE + len(blob)] = blob
    for p in POOLS:
        assert o[p - BASE:p - BASE + 4] == (0x8CB19818).to_bytes(4, 'little'), hex(p)
        o[p - BASE:p - BASE + 4] = l['DIAG'].to_bytes(4, 'little')
    labels.update(l)
    print('DIAG %08X end %08X' % (l['DIAG'], ORG + len(blob)))
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
