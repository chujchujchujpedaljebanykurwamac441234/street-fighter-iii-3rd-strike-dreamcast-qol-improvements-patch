"""
SF3 3rd Strike DC - v93 = v92 + TRAINING in the main menu goes straight to NORMAL TRAINING (no NORMAL / PARRYING choice).

User request 2026-12-12: PARRYING TRAINING is not needed any more.
- REPW on the main menu's pool 0x8CB1C2B4 (pad read 0x8CB208EE, called for pad 1, then pad 2 if pad 1 did nothing): a confirm
  (A / R) while the cursor is on TRAINING (row 2) stores that pad + 1 in TRP = HC+13.
- TRSK in the sub-screen table 0x8CCB969C entry 4 (the NORMAL / PARRYING TRAINING screen 0x8CB1C434): state 0 is the game's
  own setup; from the next frame, if TRP is set, it enters the screen's own confirm code at 0x8CB1C5FA with the registers that
  function keeps (r14 task, r9 3, r10 0, r11 player, r12 1, r13 4, cursor = 0 = NORMAL TRAINING) and its saved registers on
  the stack, so the game's epilogue returns: mode 3, the pad that chose TRAINING is the trainee, character select starts.
  Without TRP (the screen reached some other way) the screen works as before.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v83 as v83
import make_patch_v92 as v92
import pay

VERSION = 93
BASE = base.BASE
TRP = v83.HC + 13
SUB4 = 0x8CCB969C + 4 * 4

SRC = r'''
; ======== v93: TRAINING -> NORMAL TRAINING at once
REPW:
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l rw_F,r0
    jsr @r0                 ; pad read of the main menu
    nop
    mov.l @r15+,r4
    mov.w rw_280,r1
    tst r1,r0
    bt rw_r                 ; no A / R
    mov.l rw_CUR,r1
    mov.b @r1,r1
    mov #2,r2
    cmp/eq r2,r1
    bf rw_r                 ; not on TRAINING
    mov r4,r1
    add #1,r1
    mov.l rw_TRP,r2
    mov.b r1,@r2            ; this pad chose TRAINING
rw_r:
    lds.l @r15+,pr
    rts
    nop
rw_280:  .word 0x0280
    .align 4
rw_F:    .long 0x8CB208EE
rw_CUR:  .long 0x8CE56926
rw_TRP:  .long 0x%(TRP)08X

TRSK:
    mov.b @(10,r4),r0
    tst r0,r0
    bt ts_old               ; state 0: the game's own setup
    mov.l ts_TRP,r1
    mov.b @r1,r0
    tst r0,r0
    bf ts_go
ts_old:
    mov.l ts_F,r0
    jmp @r0
    nop
ts_go:
    mov r0,r2
    mov #0,r0
    mov.b r0,@r1            ; used
    mov.l r14,@-r15         ; the registers 0x8CB1C434 saves, in its order
    mov r4,r14
    mov.l r13,@-r15
    mov.l r12,@-r15
    mov #1,r12
    mov.l r11,@-r15
    mov r2,r11
    add #-1,r11             ; player
    mov.l r10,@-r15
    mov #0,r10
    mov.l r9,@-r15
    mov #3,r9
    mov.l r8,@-r15
    sts.l pr,@-r15
    mov.l ts_726,r8
    mov #4,r13
    mov.l ts_CUR,r4
    mov.b r10,@r4           ; NORMAL TRAINING
    mov.l ts_G,r0
    jmp @r0                 ; its confirm code (mode 3, trainee = r11, character select), its epilogue returns
    nop
    .align 4
ts_TRP:  .long 0x%(TRP)08X
ts_F:    .long 0x8CB1C434
ts_G:    .long 0x8CB1C5FA
ts_726:  .long 0x8CE56726
ts_CUR:  .long 0x8CE56926
''' % dict(TRP=TRP)
pay.SRC.append(SRC)

def build(o):
    o, labels = v92.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 10, n           # + v92 rx_F
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB1C2B4, 0x8CB208EE, L['REPW'])
    put32(SUB4, 0x8CB1C434, L['TRSK'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
