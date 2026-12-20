"""
SF3 3rd Strike DC - v124 = v123 + the life of both characters as a number under the life bars in TRAINING.

User 2026-12-13: show the HP amount at the life bar, like the arcade training mode.
- HPD in front of RPW (v105) on the 4 tick pools: after the tick, in TRAINING (0x8CE569F4 = 3), fight scene (0x8CE54F8E =
  0x0202), drawn frames only (0x8CE17E84 = 0) and no menu shown (0x8CE56A32 = 0, as FRAME DATA): life word +0x9E of each
  player (0..999, 160 = full; +0x9C = maximum, +0xA0 = the bar's trailing value) right-aligned in 3 cells of text row 5 (just under the bar frame), 1P ending at cell 20 /
  2P starting at cell 27 (the inner ends of the bars, next to the timer). Text fn 0x8CB3635E, colour 25.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v49 as v49
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v123 as v123
import pay

VERSION = 124
BASE = base.BASE
HPB = pay.VAR + 0x1120          # 4-byte text buffer
ROW, X1, X2 = 5, 18, 27

SRC = r'''
; ======== v124: life numbers in TRAINING
HPD:
    sts.l pr,@-r15
    mov.l r8,@-r15
    mov.l h124_F,r0
    jsr @r0                 ; RPW -> ... -> the tick
    nop
    mov.l r0,@-r15
    mov.l h124_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf h124_r
    mov.l h124_SCN,r1
    mov.w @r1,r0
    mov.w h124_22,r1
    cmp/eq r1,r0
    bf h124_r
    mov.l h124_SKIP,r1
    mov.b @r1,r0
    tst r0,r0
    bf h124_r
    mov.l h124_A32,r1
    mov.b @r1,r0
    tst r0,r0
    bf h124_r
    mov #0,r8
h124_p:
    mov.l h124_P1,r1
    tst r8,r8
    bt h124_1
    mov.w h124_46C,r2
    add r2,r1
h124_1:
    mov.w h124_9C,r0
    mov.w @(r0,r1),r1       ; life
    cmp/pz r1
    bt h124_2
    mov #0,r1
h124_2:
    mov.w h124_999,r2
    cmp/gt r2,r1
    bf h124_3
    mov r2,r1
h124_3:
    mov #0,r2               ; hundreds
    mov #100,r3
h124_h:
    cmp/ge r3,r1
    bf h124_t0
    sub r3,r1
    bra h124_h
    add #1,r2
h124_t0:
    mov #0,r5               ; tens
    mov #10,r3
h124_t:
    cmp/ge r3,r1
    bf h124_d
    sub r3,r1
    bra h124_t
    add #1,r5
h124_d:
    mov.l h124_B,r7
    mov #32,r6              ; ' '
    tst r2,r2
    bt h124_d1
    mov r2,r6
    add #48,r6
h124_d1:
    mov r6,r0
    mov.b r0,@r7
    mov #32,r6
    mov r2,r0
    or r5,r0
    tst r0,r0
    bt h124_d2
    mov r5,r6
    add #48,r6
h124_d2:
    mov r6,r0
    mov.b r0,@(1,r7)
    mov r1,r0
    add #48,r0
    mov.b r0,@(2,r7)
    mov #0,r0
    mov.b r0,@(3,r7)
    mov #%(X1)d,r4
    tst r8,r8
    bt h124_x
    mov #%(X2)d,r4
h124_x:
    mov #%(ROW)d,r5
    mov #25,r6
    mov.l h124_TXT,r0
    jsr @r0
    nop
    add #1,r8
    mov r8,r0
    cmp/eq #2,r0
    bf h124_p
h124_r:
    mov.l @r15+,r0
    mov.l @r15+,r8
    lds.l @r15+,pr
    rts
    nop
h124_22:  .word 0x0202
h124_46C: .word 0x046C
h124_9C:  .word 0x009E
h124_999: .word 999
    .align 4
h124_F:    .long RPW
h124_MODE: .long 0x8CE569F4
h124_SCN:  .long 0x8CE54F8E
h124_SKIP: .long 0x8CE17E84
h124_A32:  .long 0x8CE56A32
h124_P1:   .long 0x8CEB195C
h124_B:    .long 0x%(B)08X
h124_TXT:  .long 0x8CB3635E
''' % dict(X1=X1, X2=X2, ROW=ROW, B=HPB)
pay.SRC.append(SRC)

def build(o):
    o, labels = v123.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 27, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p in v49.POOLS: put32(p, L['RPW'], L['HPD'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
