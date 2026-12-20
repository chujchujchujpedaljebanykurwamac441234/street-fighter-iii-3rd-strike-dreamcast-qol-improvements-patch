"""
SF3 3rd Strike DC - v84 = v83 + in TRAINING (and PARRYING TRAINING) BOTH pads may open the menu / freeze / reset.

User request 2026-12-12: the second player (the one who does not control the training character, not always pad 2) should
open, close and use the menus too; before, only the player who started the training could (0x8CB2294E: the trainee, the
dummy's pad only with DUMMY SETTING > ACTION = HUMAN).
- The training task (state 1, 0x8CB2278C / 0x8CB227A0) asked 0x8CB2294E(p) before calling the START stub 0x8CB229B0 for
  p = 0, 1. The two "bt" after those calls become nop: the stub is called for both pads (pad 2 only if pad 1 did nothing,
  as before); PRS5 (stub constant 0x8CB229B8, in front of PRS4 of v82) decides: 0x8CB2294E(p) == 1 as before, or the pad is
  plugged in (0x8CE4FDAC[p] != 0, so a missing second pad does not pause the game: PRSTART pauses for a pulled-out pad).
- The menus read the menu pad copies 0x8CE56A20 (cur, pad 1 / pad 2) / 0x8CE56A24 (prev), made by the menu task
  0x8CB1BE04 every frame, and only one of them (sim: the TRAINING MENU did not move with the pad that opened it when that
  was the dummy's pad; both copies merged = a press of the opening pad counted twice). MRG7 / MRGP (entries 7 = TRAINING
  MENU and 11 = pause of the task table 0x8CCB9664), TRAINING (mode 3) only: WHO = the trainee (0x8CE50F62, as when the
  trainee opens the menu) and the trainee's copy (cur and prev) = pad 1 | pad 2, so either pad moves, chooses, goes back
  and closes. BUTTON CONFIG. of the TRAINING MENU (@9 == 5) reads pad 1's copy even when pad 2 trains (sim, v83 too: pad 2
  could not use it at all): there both copies = pad 1 | pad 2 (MERGE2). Other modes unchanged.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v83 as v83
import pay

VERSION = 84
TT = 0x8CCB9664              # task table (@8)
BASE = base.BASE
SRC = r'''
; ======== v84: both pads may use START in the training
PRS5:
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l q5_ELIG,r0
    jsr @r0                 ; the game's rule (trainee, or the dummy's pad with ACTION HUMAN)
    nop
    mov.l @r15,r4
    tst r0,r0
    bf q5_go
    mov.l q5_DAC,r1
    mov r4,r0
    mov.b @(r0,r1),r0
    tst r0,r0
    bt q5_no                ; no pad there
q5_go:
    mov.l @r15+,r4
    lds.l @r15+,pr
    mov.l q5_F,r0
    jmp @r0
    nop
q5_no:
    add #4,r15
    lds.l @r15+,pr
    rts
    mov #0,r0
    .align 4
q5_ELIG: .long 0x8CB2294E
q5_DAC:  .long 0x8CE4FDAC
q5_F:    .long PRS4

MRG7:                       ; task table entry 7 (TRAINING MENU), r4 = task
    sts.l pr,@-r15
    mov.b @(9,r4),r0
    cmp/eq #5,r0
    bt m7_bc
    bsr MERGE
    nop
    bra m7_r
    nop
m7_bc:
    bsr MERGE2              ; BUTTON CONFIG. reads pad 1's copy whoever trains: both copies = pad 1 | pad 2
    nop
m7_r:
    lds.l @r15+,pr
m7_go:
    mov.l m7_F,r0
    jmp @r0
    nop
MRGP:                       ; task table entry 11 (pause), r4 = task
    sts.l pr,@-r15
    bsr MERGE
    nop
    lds.l @r15+,pr
    mov.l mp_F,r0
    jmp @r0
    nop
MERGE:                      ; TRAINING only: WHO = the trainee, the trainee's menu pad copy = pad 1 | pad 2
    mov.l mg_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf mg_r
    mov.l mg_F62,r1
    mov.b @r1,r3            ; trainee
    mov.l mg_WHO,r1
    mov.b r3,@r1
    mov r3,r0
    add r0,r0               ; slot offset of the trainee
    mov.l mg_A20,r1
    mov.w @r1,r2
    mov.w @(2,r1),r0
    or r0,r2
    mov r3,r0
    add r0,r0
    mov.w r2,@(r0,r1)
    mov.l mg_A24,r1
    mov.w @r1,r2
    mov.w @(2,r1),r0
    or r0,r2
    mov r3,r0
    add r0,r0
    mov.w r2,@(r0,r1)
mg_r:
    rts
    nop
MERGE2:
    mov.l mg_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf mg_r
    mov.l mg_A20,r1
    mov.w @r1,r2
    mov.w @(2,r1),r0
    or r0,r2
    mov.w r2,@r1
    mov r2,r0
    mov.w r0,@(2,r1)
    mov.l mg_A24,r1
    mov.w @r1,r2
    mov.w @(2,r1),r0
    or r0,r2
    mov.w r2,@r1
    mov r2,r0
    rts
    mov.w r0,@(2,r1)
    .align 4
mg_MODE: .long 0x8CE569F4
mg_A20:  .long 0x8CE56A20
mg_A24:  .long 0x8CE56A24
mg_F62:  .long 0x8CE50F62
mg_WHO:  .long 0x8CE568AE
m7_F:    .long 0x8CB22F9E
mp_F:    .long 0x8CB22D66
'''
pay.SRC.append(SRC)

def build(o):
    o, labels = v83.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 9, n                                # + v83 w3_FD
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB229B8, L['PRS4'], L['PRS5'])
    put16(0x8CB22792, 0x8902, 0x0009)               # bt 0x8CB2279A -> nop
    put16(0x8CB227A6, 0x8902, 0x0009)               # bt 0x8CB227AE -> nop
    put32(TT + 4 * 7, 0x8CB22F9E, L['MRG7'])
    put32(TT + 4 * 11, 0x8CB22D66, L['MRGP'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
