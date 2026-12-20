"""
SF3 3rd Strike DC - v110 = v109 + TRAINING MENU main page: FREEZE FRAME right under RECORDING MODE / REPLAY, and NORMAL MODE
is called FREE PRACTICE.

User 2026-12-12: move FREEZE FRAME below the recording rows; a more natural name than "NORMAL MODE".
The rows keep their numbers (the game's dispatch, v92 / v97 / v105 / v109 all use them); only the place on the screen and the
order of the cursor change. Screen order: 0 FREE PRACTICE, 1 RECORDING MODE, 2 REPLAY, 7 FREEZE FRAME, 3 DUMMY SETTING,
4 TRAINING OPTION, 5 BUTTON CONFIG., 6 CHARACTER CHANGE, 8 EXIT.
- FRZI3 on the pool 0x8CB231A8 in front of FRZI2 (the item creator of the main page; stack arg 2 = y: 56 76 92 | 112 128
  144 160 | 180 196): rows 3..6 16 px lower, row 7 (FREEZE FRAME) at 108 and EXIT at 196 as before.
- RECM10 in front of RECM9 (constant 0x8CD90094): on the main page (r6 = 7) it marks RS+5 around the chain.
- CURP in place of the cursor function 0x8CB2053A behind FRZM (constant fm_F), only when RS+5 is set: the cursor byte is
  turned into the screen order for the game's function and back afterwards; rows the game skips (1 when the dummy ACTION
  0x8CE1CD6C is 3, 2 = REPLAY while there is no recording 0x8CE56A36 = 0; done by 0x8CB2351A / 0x8CB234EC in row numbers)
  are skipped here in the screen order, in the direction of the move.
- string 0 of the main page (table 0x8CD44958) -> "FREE PRACTICE".
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v105 as v105
import make_patch_v109 as v109
import pay

VERSION = 110
BASE = base.BASE
RS = v105.RS
ORDER = [0, 1, 2, 7, 3, 4, 5, 6, 8]                 # screen position -> row
L2D = [ORDER.index(r) for r in range(9)]
NAME0 = 'FREE PRACTICE'
FREEZE_Y = 108

SRC = r'''
; ======== v110: FREEZE FRAME under the recording rows
FRZI3:                      ; r6 = row, stack arg 2 = y
    mov r6,r0
    cmp/eq #7,r0
    bt i110_7
    mov #3,r1
    cmp/ge r1,r0
    bf i110_go
    mov #6,r1
    cmp/gt r1,r0
    bt i110_go
    sts.l pr,@-r15          ; rows 3..6: 16 px lower
    mov.l r14,@-r15
    mov r15,r14
    add #-16,r15
    mov.l @(8,r14),r0
    mov.l r0,@r15
    mov.l @(12,r14),r0
    mov.l r0,@(4,r15)
    mov.l @(16,r14),r0
    add #16,r0
    mov.l r0,@(8,r15)
    mov.l @(20,r14),r0
    mov.l r0,@(12,r15)
    mov.l i110_F,r0
    jsr @r0
    nop
    bra i110_out
    nop
i110_7:
    sts.l pr,@-r15          ; row 7: FREEZE FRAME at FREEZE_Y, EXIT 16 px under the old row 7
    mov.l r14,@-r15
    mov r15,r14
    add #-16,r15
    mov.l @(8,r14),r0
    mov.l r0,@r15
    mov.l @(12,r14),r0
    mov.l r0,@(4,r15)
    mov #%(FY)d,r0
    mov.l r0,@(8,r15)
    mov.l @(20,r14),r0
    mov.l r0,@(12,r15)
    mov.l i110_C,r0
    jsr @r0                 ; row 7, type 0 string 7 = FREEZE FRAME
    nop
    mov.l @(16,r14),r0
    add #16,r0
    mov.l r0,@(8,r15)
    mov #0,r4
    mov #1,r5
    mov #8,r6
    mov #4,r7
    mov.l i110_C,r0
    jsr @r0                 ; row 8, type 1 string 4 = EXIT
    nop
i110_out:
    add #16,r15
    mov.l @r15+,r14
    lds.l @r15+,pr
    rts
    nop
i110_go:
    mov.l i110_F,r0
    jmp @r0
    nop
    .align 4
i110_F: .long FRZI2
i110_C: .long 0x8CB6F3B8

RECM10:
    mov r6,r0
    cmp/eq #7,r0
    bt m110_main
    mov.l m110_F,r0
    jmp @r0
    nop
m110_main:
    sts.l pr,@-r15
    mov.l m110_RS,r1
    mov #1,r0
    mov.b r0,@(5,r1)
    mov.l m110_F,r0
    jsr @r0                 ; RECM9 (v109) -> ... -> FRZM -> CURP
    nop
    mov.l m110_RS,r1
    mov r0,r2
    mov #0,r0
    mov.b r0,@(5,r1)
    mov r2,r0
    lds.l @r15+,pr
    rts
    nop
    .align 4
m110_F:  .long RECM9
m110_RS: .long 0x%(RS)08X

CURP:                       ; the cursor function in the screen order (main page)
    mov.l p110_RS,r1
    mov.b @(5,r1),r0
    tst r0,r0
    bf p110_main
    mov.l p110_F,r0
    jmp @r0
    nop
p110_main:
    sts.l pr,@-r15
    mov.l r8,@-r15
    mov.l r9,@-r15
    mov.l p110_CUR,r8
    add r5,r8
    mov r4,r9               ; the press
    mov.b @r8,r0
    mov.l p110_L2D,r1
    mov.b @(r0,r1),r0
    mov.b r0,@r8            ; row -> screen position
    mov.l p110_F,r0
    jsr @r0
    nop
    mov.l r0,@-r15
p110_skip:
    mov r9,r0
    cmp/eq #1,r0
    bt p110_chk
    cmp/eq #2,r0
    bf p110_back
p110_chk:
    mov.b @r8,r0
    cmp/eq #1,r0
    bt p110_r1
    cmp/eq #2,r0
    bf p110_back
    mov.l p110_A36,r1       ; REPLAY: only after a recording
    mov.b @r1,r0
    tst r0,r0
    bt p110_step
    bra p110_back
    nop
p110_r1:
    mov.l p110_CD6C,r1      ; RECORDING MODE: not with dummy ACTION 3
    mov.b @r1,r0
    cmp/eq #3,r0
    bf p110_back
p110_step:
    mov #1,r1
    cmp/eq r1,r9
    mov.b @r8,r0
    bt p110_up
    add #1,r0
    cmp/eq #9,r0
    bf p110_st
    bra p110_st
    mov #0,r0
p110_up:
    add #-1,r0
    cmp/pz r0
    bt p110_st
    mov #8,r0
p110_st:
    bra p110_skip
    mov.b r0,@r8
p110_back:
    mov.b @r8,r0
    mov.l p110_ORD,r1
    mov.b @(r0,r1),r0
    mov.b r0,@r8            ; screen position -> row
    mov.l @r15+,r0
    mov.l @r15+,r9
    mov.l @r15+,r8
    lds.l @r15+,pr
    rts
    nop
    .align 4
p110_RS:   .long 0x%(RS)08X
p110_F:    .long 0x8CB2053A
p110_CUR:  .long 0x8CE56926
p110_L2D:  .long T110_L2D
p110_ORD:  .long T110_ORD
p110_A36:  .long 0x8CE56A36
p110_CD6C: .long 0x8CE1CD6C
T110_L2D:  .byte %(L2D)s
    .align 4
T110_ORD:  .byte %(ORD)s
    .align 4
STR110:    .ascii "%(NAME0)s"
    .byte 0
    .align 4
''' % dict(RS=RS, FY=FREEZE_Y, L2D=', '.join(map(str, L2D)), ORD=', '.join(map(str, ORDER)), NAME0=NAME0)
pay.SRC.append(SRC)

def build(o):
    o, labels = v109.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 19, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB231A8, L['FRZI2'], L['FRZI3'])
    put32(0x8CD90094, L['RECM9'], L['RECM10'])
    v70.pconst(o, L, 'fm_F', 0x8CB2053A, L['CURP'])
    put32(0x8CD44958, 0x8CCD3508, L['STR110'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
