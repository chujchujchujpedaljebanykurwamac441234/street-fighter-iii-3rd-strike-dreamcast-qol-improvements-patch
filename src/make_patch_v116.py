"""
SF3 3rd Strike DC - v116 = v115 + TRAINING MENU row "FREEZE FRAME 1P / 2P": LEFT / RIGHT chooses the character you control,
as RECORDING MODE / REPLAY (v109).
User 2026-12-12: FREEZE FRAME should also offer starting as P1 or P2.
- Choice RS+6 (0 = 1P, 1 = 2P), set to the character you control now (F62) when the main page is built (FRZI4 on the pool
  0x8CB231A8 in front of FRZI3, row 0); string 7 (table entry 0x8CD44974, was v92 T_FRZ) -> "FREEZE FRAME 1P", the digit =
  the choice.
- RECM11 in front of RECM10 (constant 0x8CD90094): on the main page (r6 = 7) with the cursor on row 7, LEFT / RIGHT toggles
  the choice (cursor sound 0x8CB13676, no menu result); other presses go through the chain (v92 FRZM accepts a confirm on
  row 7 by setting the cursor to 0, the fight goes on frozen). When it was accepted (confirm 0x80 / 0x200, cursor now 0,
  TRAINING) the roles are set to the choice with the v98 swap (F61 / F62, EF9, WHO 0x8CE568AE / 0x8CE56A33). While the cursor
  is on row 7 the v109 line "LEFT/RIGHT: CHARACTER YOU PLAY" is drawn in row 27.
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
import make_patch_v115 as v115
import pay
VERSION = 116
BASE = base.BASE
RS = v105.RS
S7 = 'FREEZE FRAME 1P'
SRC = r'''
; ======== v116: FREEZE FRAME 1P / 2P
FRZI4:                      ; the main page item creator (r6 = row)
    mov r6,r0
    tst r0,r0
    bf i116_go
    mov.l i116_F62,r1
    mov.b @r1,r0
    mov.l i116_RS,r2
    mov.b r0,@(6,r2)        ; the character you control now
    add #49,r0
    mov.l i116_S,r1
    mov.b r0,@(%(D7)d,r1)
i116_go:
    mov.l i116_F,r0
    jmp @r0
    nop
    .align 4
i116_F62: .long 0x8CE50F62
i116_RS:  .long 0x%(RS)08X
i116_S:   .long STR116
i116_F:   .long FRZI3

RECM11:
    mov r6,r0
    cmp/eq #7,r0
    bt m116_main
m116_j:
    mov.l m116_F,r0
    jmp @r0
    nop
m116_main:
    mov.l m116_CUR,r1
    add r5,r1
    mov.b @r1,r0
    cmp/eq #7,r0
    bf m116_j
    sts.l pr,@-r15
    mov.l r5,@-r15
    mov r4,r0
    cmp/eq #4,r0
    bt m116_lr
    cmp/eq #8,r0
    bf m116_call
m116_lr:
    mov.l m116_RS,r2
    mov.b @(6,r2),r0
    xor #1,r0
    mov.b r0,@(6,r2)
    add #49,r0
    mov.l m116_S,r1
    mov.b r0,@(%(D7)d,r1)
    mov.l m116_SND,r0
    jsr @r0
    nop
    mov #0,r0
    mov.l m116_A04,r1
    mov.w r0,@r1            ; no menu result
    bra m116_line
    mov.l r0,@-r15
m116_call:
    mov.l m116_F,r0
    jsr @r0                 ; RECM10 -> RECM9 -> ... -> FRZM
    nop
    mov.l r0,@-r15
    mov.l m116_A04,r1
    mov.w @r1,r0
    extu.w r0,r0
    mov.w m116_80,r2
    cmp/eq r2,r0
    bt m116_ok
    mov.w m116_200,r2
    cmp/eq r2,r0
    bf m116_line
m116_ok:
    mov.l @(4,r15),r5
    mov.l m116_CUR,r1
    add r5,r1
    mov.b @r1,r0
    tst r0,r0
    bf m116_ret             ; FRZM did not take it
    mov.l m116_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf m116_ret
    mov.l m116_RS,r2
    mov.b @(6,r2),r0
    mov r0,r3               ; the character you will control
    mov.l m116_F62,r4
    mov.b @r4,r0
    cmp/eq r3,r0
    bt m116_ret
    mov.l m116_F61,r1       ; the v98 swap
    mov.b r0,@r1
    mov.l m116_EF9,r1
    mov.b r0,@r1
    mov.b r3,@r4
    mov.l m116_WHO,r1
    mov.b r3,@r1
    mov.l m116_A33,r1
    bra m116_ret
    mov.b r3,@r1
m116_line:
    mov.l m116_A04,r1
    mov.w @r1,r0
    extu.w r0,r0
    tst r0,r0
    bf m116_ret
    mov.l m116_T,r7
    mov #%(X)d,r4
    mov #27,r5
    mov #25,r6
    mov.l m116_TXT,r0
    jsr @r0
    nop
m116_ret:
    mov.l @r15+,r0
    add #4,r15
    lds.l @r15+,pr
    rts
    nop
m116_80:  .word 0x0080
m116_200: .word 0x0200
    .align 4
m116_F:    .long RECM10
m116_CUR:  .long 0x8CE56926
m116_RS:   .long 0x%(RS)08X
m116_S:    .long STR116
m116_SND:  .long 0x8CB13676
m116_A04:  .long 0x8CE56A04
m116_MODE: .long 0x8CE569F4
m116_F61:  .long 0x8CE50F61
m116_F62:  .long 0x8CE50F62
m116_EF9:  .long 0x8CE56EF9
m116_WHO:  .long 0x8CE568AE
m116_A33:  .long 0x8CE56A33
m116_TXT:  .long 0x8CB3635E
m116_T:    .long m109_T
STR116:    .ascii "%(S7)s"
    .byte 0
    .align 4
''' % dict(RS=RS, S7=S7, D7=S7.index('1P'), X=(48 - len(v109.HINT)) // 2)
pay.SRC.append(SRC)
def build(o):
    o, labels = v115.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 21, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB231A8, L['FRZI3'], L['FRZI4'])
    put32(0x8CD90094, L['RECM10'], L['RECM11'])
    put32(0x8CD44974, L['T_FRZ'], L['STR116'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L
if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
