"""
SF3 3rd Strike DC - v109 = v108 + TRAINING MENU rows "RECORDING MODE 1P / 2P" and "REPLAY 1P / 2P": LEFT / RIGHT chooses
the character you control.

User 2026-12-12: RECORDING MODE and REPLAY should both start from neutral (v105) and offer the choice of the character you
control; recording must work starting as either character.
- The main page strings 1 / 2 (table 0x8CD44958, entries 0x8CD4495C / 0x8CD44960, read every frame by the item drawer
  0x8CB6F37C) point to payload strings "RECORDING MODE 1P" / "REPLAY 1P"; the digit is the choice.
- Choices RS+2 (RECORDING) / RS+3 (REPLAY) = the character you will control (0 = 1P, 1 = 2P); RS+4 = the last character
  recorded + 1 (0 = none). Set when the main page is built (FRZI2 on the pool 0x8CB231A8 in front of FRZI, row 0):
  RECORDING = the character you control now (F62); REPLAY = the other one than the last recording (it replays), else F62.
- RECM9 in front of RECM8 (constant 0x8CD90094, the cursor function of the menu pages; r4 = press, r5 = cursor slot, r6 =
  last row, 7 = main page): on the main page with the cursor on row 1 / 2, LEFT (4) / RIGHT (8) toggles the choice (cursor
  sound 0x8CB13676); a confirm (0x80 / 0x200, as RECM7) on row 1 / 2 in TRAINING sets the roles before the restart (v98
  swap: F61 / F62, EF9 = F61, WHO 0x8CE568AE / 0x8CE56A33 = F62) and, on row 1, RS+4. While the cursor is on row 1 / 2 the
  line "LEFT/RIGHT: CHARACTER YOU PLAY" is drawn in row 27.
v105 does the rest: RECORDING records the character you control (F62), REPLAY replays the other one (F61).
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
import make_patch_v108 as v108
import pay

VERSION = 109
BASE = base.BASE
RS = v105.RS
HINT = 'LEFT/RIGHT: CHARACTER YOU PLAY'
S1, S2 = 'RECORDING MODE 1P', 'REPLAY 1P'

SRC = r'''
; ======== v109: RECORDING / REPLAY 1P / 2P in the TRAINING MENU
FRZI2:                      ; the main page item creator (r6 = row)
    mov r6,r0
    tst r0,r0
    bf c109_go
    mov.l c109_RS,r2
    mov.l c109_F62,r1
    mov.b @r1,r1
    mov r1,r0
    mov.b r0,@(2,r2)        ; RECORDING: the character you control now
    mov.b @(4,r2),r0
    tst r0,r0
    bt c109_rp
    add #-1,r0
    xor #1,r0
    mov r0,r1               ; REPLAY: the other one than the last recording
c109_rp:
    mov r1,r0
    mov.b r0,@(3,r2)
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l r5,@-r15
    mov.l r6,@-r15
    mov.l r7,@-r15
    mov.l c109_DIG,r0
    jsr @r0
    nop
    mov.l @r15+,r7
    mov.l @r15+,r6
    mov.l @r15+,r5
    mov.l @r15+,r4
    lds.l @r15+,pr
c109_go:
    mov.l c109_F,r0
    jmp @r0
    nop
    .align 4
c109_RS:  .long 0x%(RS)08X
c109_F62: .long 0x8CE50F62
c109_DIG: .long DIG109
c109_F:   .long FRZI

DIG109:                     ; the digits of the two strings = the choices
    mov.l d109_RS,r2
    mov.b @(2,r2),r0
    add #49,r0
    mov.l d109_S1,r1
    mov.b r0,@(%(D1)d,r1)
    mov.b @(3,r2),r0
    add #49,r0
    mov.l d109_S2,r1
    rts
    mov.b r0,@(%(D2)d,r1)
    .align 4
d109_RS: .long 0x%(RS)08X
d109_S1: .long STR109A
d109_S2: .long STR109B

RECM9:
    mov r6,r0
    cmp/eq #7,r0
    bt m109_main
    mov.l m109_F,r0
    jmp @r0
    nop
m109_main:
    mov.l m109_CUR,r1
    add r5,r1
    mov.b @r1,r0
    mov r0,r3               ; row
    cmp/eq #1,r0
    bt m109_row
    cmp/eq #2,r0
    bt m109_row
    mov.l m109_F,r0
    jmp @r0
    nop
m109_row:
    sts.l pr,@-r15
    mov.l r3,@-r15
    mov r4,r0
    cmp/eq #4,r0
    bt m109_lr
    cmp/eq #8,r0
    bf m109_call
m109_lr:
    mov.l m109_RS,r2
    add r3,r2
    add #1,r2               ; RS+2 / RS+3
    mov.b @r2,r0
    xor #1,r0
    mov.b r0,@r2
    mov.l m109_DIG,r0
    jsr @r0
    nop
    mov.l m109_SND,r0
    jsr @r0
    nop
    mov #0,r0
    mov.l m109_A04,r1
    mov.w r0,@r1            ; no menu result (as the game for other presses)
    bra m109_line
    mov.l r0,@-r15
m109_call:
    mov.l @r15,r3
    mov.l m109_F,r0
    jsr @r0                 ; RECM8 (v105) -> RECM7 -> FRZM
    nop
    mov.l r0,@-r15
    mov.l m109_A04,r1
    mov.w @r1,r0
    extu.w r0,r0
    mov.w m109_80,r2
    cmp/eq r2,r0
    bt m109_ok
    mov.w m109_200,r2
    cmp/eq r2,r0
    bf m109_line
m109_ok:
    mov.l m109_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf m109_line
    mov.l @(4,r15),r3       ; row
    mov.l m109_RS,r2
    add r3,r2
    mov.b @(1,r2),r0        ; the character you will control
    mov r0,r3
    mov.l m109_F62,r4
    mov.b @r4,r0
    cmp/eq r3,r0
    bt m109_set
    mov.l m109_F61,r1       ; the v98 swap
    mov.b r0,@r1
    mov.l m109_EF9,r1
    mov.b r0,@r1
    mov.b r3,@r4
    mov.l m109_WHO,r1
    mov.b r3,@r1
    mov.l m109_A33,r1
    mov.b r3,@r1
m109_set:
    mov.l @(4,r15),r0
    cmp/eq #1,r0
    bf m109_ret
    mov.l m109_RS,r2
    mov r3,r0
    add #1,r0
    bra m109_ret
    mov.b r0,@(4,r2)        ; RECORDING: remember who recorded
m109_line:
    mov.l m109_A04,r1
    mov.w @r1,r0
    extu.w r0,r0
    tst r0,r0
    bf m109_ret             ; a confirm / cancel this frame: the menu changes
    mova m109_T,r0
    mov r0,r7
    mov #%(X)d,r4
    mov #27,r5
    mov #25,r6
    mov.l m109_TXT,r0
    jsr @r0
    nop
m109_ret:
    mov.l @r15+,r0
    add #4,r15
    lds.l @r15+,pr
    rts
    nop
m109_80:  .word 0x0080
m109_200: .word 0x0200
    .align 4
m109_F:    .long RECM8
m109_CUR:  .long 0x8CE56926
m109_RS:   .long 0x%(RS)08X
m109_DIG:  .long DIG109
m109_SND:  .long 0x8CB13676
m109_A04:  .long 0x8CE56A04
m109_MODE: .long 0x8CE569F4
m109_F61:  .long 0x8CE50F61
m109_F62:  .long 0x8CE50F62
m109_EF9:  .long 0x8CE56EF9
m109_WHO:  .long 0x8CE568AE
m109_A33:  .long 0x8CE56A33
m109_TXT:  .long 0x8CB3635E
m109_T:    .ascii "%(HINT)s"
    .byte 0
    .align 4
STR109A:   .ascii "%(S1)s"
    .byte 0
    .align 4
STR109B:   .ascii "%(S2)s"
    .byte 0
    .align 4
''' % dict(RS=RS, HINT=HINT, X=(48 - len(HINT)) // 2, S1=S1, S2=S2, D1=S1.index('1P'), D2=S2.index('1P'))
pay.SRC.append(SRC)

def build(o):
    o, labels = v108.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 19, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB231A8, L['FRZI'], L['FRZI2'])
    put32(0x8CD90094, L['RECM8'], L['RECM9'])
    put32(0x8CD4495C, 0x8CCD3514, L['STR109A'])
    put32(0x8CD44960, 0x8CCD3524, L['STR109B'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
