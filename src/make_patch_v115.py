"""
SF3 3rd Strike DC - v115 = v114 + ATTACK DATA in the generic text font, in the middle of the screen.
User 2026-12-12: the ATTACK DATA font hides behind the input lists; use the font we use elsewhere and move it towards
the centre for both players.
The panel (DAMAGE / TOTAL DAMAGE / MAX COMBO, big sprite font at the defender's side) is drawn by 0x8CB3A092, called only
from the training draw (pool 0x8CB2275C). Data of the defender d = 0x8CE58618 + 10*d (A33 0x8CE56A33 = 0 -> d = 1):
byte +0 max combo, word +4 damage, word +8 total damage (Deecy: 1 / 14 / 14 after one hit).
- ADTX on pool 0x8CB2275C instead: same tests as the original (0x8CE17E84 == 0, ATTACK DATA 0x8CE56A34 != 0), then three
  lines with the debug text routine 0x8CB3635E (colour 25 as the frame data line) at cells x = X, rows 8..10:
  "DAMAGE        nnn" / "TOTAL DAMAGE  nnn" / "MAX COMBO     nnn" (17 characters, centred: X = 15).
  Buffer 0x8CEE4C00 (after the v56 snapshot 0x8CEE4200 + 2 * 0x46C).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v114 as v114
import pay
VERSION = 115
BASE = base.BASE
BUF = 0x8CEE4C00
W = 17
X, ROW, COL = (48 - W) // 2, 8, 25
LABELS = ['DAMAGE', 'TOTAL DAMAGE', 'MAX COMBO']
SRC = r'''
; ======== v115: ATTACK DATA as three text lines in the middle
ADTX:
    mov.l a115_17E,r1
    mov.b @r1,r0
    tst r0,r0
    bf a115_x
    mov.l a115_A34,r1
    mov.b @r1,r0
    tst r0,r0
    bt a115_x
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov.l r12,@-r15
    sts.l pr,@-r15
    mov.l a115_A33,r1
    mov.b @r1,r0
    tst r0,r0
    mov.l a115_D,r14
    bf a115_p0
    add #10,r14             ; A33 = 0: the data of 2P
a115_p0:
    mov.w @(4,r14),r0
    extu.w r0,r5
    mova a115_L0,r0
    bsr ADLN
    mov #0,r12
    mov.w @(8,r14),r0
    extu.w r0,r5
    mova a115_L1,r0
    bsr ADLN
    mov #1,r12
    mov.b @r14,r0
    extu.b r0,r5
    mova a115_L2,r0
    bsr ADLN
    mov #2,r12
    lds.l @r15+,pr
    mov.l @r15+,r12
    mov.l @r15+,r13
    mov.l @r15+,r14
a115_x:
    rts
    nop
; r0 = label (padded to W - 3), r5 = value, r12 = line
ADLN:
    sts.l pr,@-r15
    mov.l a115_BUF,r4
    mov r0,r1
a115_c:
    mov.b @r1+,r0
    tst r0,r0
    bt a115_n
    mov.b r0,@r4
    bra a115_c
    add #1,r4
a115_n:                     ; value right-aligned in 3 cells (more digits if larger)
    mov #100,r1
    mov #0,r3               ; a digit written
a115_d1:
    mov #0,r2
a115_d2:
    cmp/hs r1,r5
    bf a115_d3
    sub r1,r5
    bra a115_d2
    add #1,r2
a115_d3:
    tst r2,r2
    bf a115_dw
    tst r3,r3
    bf a115_dw
    mov #32,r0
    bra a115_dn
    mov.b r0,@r4
a115_dw:
    mov #48,r0
    add r2,r0
    mov.b r0,@r4
    mov #1,r3
a115_dn:
    add #1,r4
    mov #10,r0
    cmp/eq r0,r1
    bt a115_dl
    bra a115_d1
    mov #10,r1
a115_dl:
    mov #48,r0
    add r5,r0
    mov.b r0,@r4
    mov #0,r0
    mov.b r0,@(1,r4)
    mov #%(X)d,r4
    mov #%(ROW)d,r5
    add r12,r5
    mov #%(COL)d,r6
    mov.l a115_BUF,r7
    mov.l a115_TXT,r0
    jsr @r0
    nop
    lds.l @r15+,pr
    rts
    nop
    .align 4
a115_17E:  .long 0x8CE17E84
a115_A34:  .long 0x8CE56A34
a115_A33:  .long 0x8CE56A33
a115_D:    .long 0x8CE58618
a115_BUF:  .long 0x%(BUF)08X
a115_TXT:  .long 0x8CB3635E
a115_L0:   .ascii "%(L0)s"
           .byte 0
    .align 4
a115_L1:   .ascii "%(L1)s"
           .byte 0
    .align 4
a115_L2:   .ascii "%(L2)s"
           .byte 0
    .align 4
''' % dict(X=X, ROW=ROW, COL=COL, BUF=BUF, **{'L%d' % i: s.ljust(W - 3) for i, s in enumerate(LABELS)})
pay.SRC.append(SRC)
def build(o):
    o, labels = v114.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 21, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB2275C, 0x8CB3A092, L['ADTX'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L
if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
