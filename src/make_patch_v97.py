"""
SF3 3rd Strike DC - v97 = v96 + opening / leaving the TRAINING MENU keeps the fight as it is (positions, life, gauges, ...),
except RECORDING MODE, which starts from the round start positions as before.

User 2026-12-12: FREEZE FRAME (and the rest) should start in the middle of a fight, not only from the neutral start.
Agreed: NORMAL MODE, FREEZE FRAME, B / START and REPLAY continue from the same moment; only RECORDING MODE restarts.
How the game did it: the way into the TRAINING MENU (task 0x8CE17868 @8 = 11, fn 0x8CB22D66) closes a curtain and in state 2
tears the round down (round state 0x8CE54FDE = 1, scene 0x8CE54F8E step 5.0 ...), the menu shows the rebuilt start positions,
and leaving it (0x8CB23254) starts the fight again.
- CRTW on the pool 0x8CB22ED4 (0x8CB25BDC = the curtain, called by states 2 and 3): in TRAINING (mode 0x8CE569F4 = 3), when
  state 2 is done it goes on to state 3 (timer 2) without the teardown; the fight stays paused (0x8CE50F1A = 0x81) behind the
  menu. Leaving through 0x8CB23254 (dummy settings, mode, ...) then unpauses the same fight.
- RECM7 in front of FRZM (v62 MOVEW constant M_MOV 0x8CD90094): a confirm (A / R) on row 1 = RECORDING MODE in the main page
  first does what a v65 position reset "middle" does (request PR = 1, roles PR+2 / PR+3 = dummy 0x8CE50F61, ENDSCN, players
  placed again, round state 1.1.2); the game's own dispatch then runs 0x8CB23254 with row 1 in the same frame = v65 RESTART.
  HC+11 = 1, so the v91 line does not show "RESET: MIDDLE" for it.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v49 as v49
import make_patch_v60 as v60
import make_patch_v65 as v65
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v83 as v83
import make_patch_v96 as v96
import pay

VERSION = 97
BASE = base.BASE

SRC = r'''
; ======== v97: the TRAINING MENU keeps the fight
CRTW:
    sts.l pr,@-r15
    mov.l ct_F,r0
    jsr @r0
    nop
    lds.l @r15+,pr
    tst r0,r0
    bt ct_r                 ; curtain still running
    mov.l ct_MODE,r1
    mov.b @r1,r1
    mov #3,r2
    cmp/eq r2,r1
    bf ct_r
    mov.b @(9,r13),r0       ; r13 = the task (0x8CB22D66 keeps it there)
    cmp/eq #2,r0
    bf ct_1
    mov #3,r0
    mov.b r0,@(9,r13)       ; state 3, without the teardown
    mov #2,r0
    mov.w r0,@(14,r13)
    rts
    mov #0,r0
ct_1:
    mov #1,r0
ct_r:
    rts
    nop
    .align 4
ct_F:    .long 0x8CB25BDC
ct_MODE: .long 0x8CE569F4

RECM7:
    mov r6,r0
    cmp/eq #7,r0
    bt r7_main
    mov.l r7_F,r0
    jmp @r0                 ; other pages: FRZM
    nop
r7_main:
    sts.l pr,@-r15
    mov.l r7_F,r0
    jsr @r0
    nop
    mov.l r0,@-r15
    mov.l r7_HC,r1
    mov #0,r0
    mov.b r0,@(15,r1)
    mov.l r7_A04,r1
    mov.w @r1,r0
    extu.w r0,r0
    mov.w r7_80,r2
    cmp/eq r2,r0
    bt r7_ok
    mov.w r7_200,r2
    cmp/eq r2,r0
    bf r7_r
r7_ok:
    mov.l r7_CUR,r1
    mov.b @r1,r0
    cmp/eq #1,r0
    bf r7_r                 ; not RECORDING MODE
    mov.l r7_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf r7_r
    mov.l r7_HC,r1
    mov #1,r0
    mov.b r0,@(15,r1)       ; RECORDING MODE: the restart code tears the round down first (TDW)
r7_r:
    mov.l @r15+,r0
    lds.l @r15+,pr
    rts
    nop
r7_80:   .word 0x0080
r7_200:  .word 0x0200
    .align 4
r7_F:    .long FRZM
r7_A04:  .long 0x8CE56A04
r7_CUR:  .long 0x8CE56926
r7_MODE: .long 0x8CE569F4
r7_HC:   .long 0x%(HC)08X

; TDW: the first call of the restart code 0x8CB23254 (0x8CB39FB2)
TDW:
    mov.l t7_HC,r1
    mov.b @(15,r1),r0
    tst r0,r0
    bt t7_go
    mov #0,r0
    mov.b r0,@(15,r1)
    sts.l pr,@-r15
    mov.l t7_PR,r2          ; = a v65 position reset "middle" (its ps_go; the restart code that follows = its RESTART)
    mov #1,r0
    mov.w r0,@r2            ; request 1, step 0
    mov.l t7_F61,r1
    mov.b @r1,r0
    mov.b r0,@(2,r2)
    mov.b r0,@(3,r2)
    mov.l t7_HC,r1
    mov #1,r0
    mov.b r0,@(11,r1)       ; no "RESET: MIDDLE" line
    mov.l t7_SCN,r1
    mov #0,r0
    mov.b r0,@(3,r1)
    mov.l t7_END,r0
    jsr @r0                 ; ENDSCN (v65)
    nop
    mov.l t7_CNT,r0
    jsr @r0
    nop
    mov.l t7_RND,r1
    mov #1,r0
    mov.b r0,@r1
    mov.b r0,@(1,r1)
    mov #2,r0
    mov.b r0,@(2,r1)
    mov #0,r0
    mov.l t7_F2E,r1
    mov.b r0,@r1
    mov.l t7_F5E,r1
    mov.b r0,@r1
    mov.l t7_296,r1
    mov.w r0,@r1
    mov.w r0,@(2,r1)
    lds.l @r15+,pr
t7_go:
    mov.l t7_F,r0
    jmp @r0
    nop
    .align 4
t7_F:    .long 0x8CB39FB2
t7_HC:   .long 0x%(HC)08X
t7_PR:   .long 0x%(PR)08X
t7_F61:  .long 0x8CE50F61
t7_SCN:  .long 0x8CE54F8E
t7_END:  .long ENDSCN
t7_CNT:  .long 0x8CB41484
t7_RND:  .long 0x8CE54FDE
t7_F2E:  .long 0x8CE50F2E
t7_F5E:  .long 0x8CE50F5E
t7_296:  .long 0x8CE55296

; FINW: the last call of the restart code (0x8CB26C3C); a fight that goes on (round state 2) is "started" again
FINW:
    sts.l pr,@-r15
    mov.l f7_F,r0
    jsr @r0
    nop
    lds.l @r15+,pr
    mov.l f7_RND,r1
    mov.b @r1,r1
    mov #2,r2
    cmp/eq r2,r1
    bf f7_r
    mov.l f7_F2E,r1
    mov #1,r2
    mov.b r2,@r1
    mov.l f7_HC,r1          ; = HC+20
    mov #1,r0
    mov.b r0,@r1            ; what both players hold now does nothing until released (MAPM)
    mov.b r0,@(1,r1)
f7_r:
    rts
    nop
    .align 4
f7_F:    .long 0x8CB26C3C
f7_RND:  .long 0x8CE54FDE
f7_F2E:  .long 0x8CE50F2E
f7_HC:   .long 0x%(MM)08X

; MAPM in front of MAPH (v74) on the battle mapper pools: after leaving the menu (HC+20 + player) nothing held counts
MAPM:
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l q7_F,r0
    jsr @r0
    nop
    mov.l @r15+,r4
    lds.l @r15+,pr
    mov.l q7_HC,r1
    mov r4,r3
    mov r0,r2
    mov #1,r0
    and r0,r3
    add r3,r1
    mov.b @r1,r0
    tst r0,r0
    bt q7_r
    rts
    mov #0,r0               ; ignored until MMT sees the pad empty
q7_r:
    rts
    mov r2,r0
    .align 4
q7_F:    .long MAPH
q7_HC:   .long 0x%(MM)08X

; MMT in front of RSTX (v91) on the tick pools: MM[p] ends once pad p holds nothing (menu word 0x8CE4FDF8 + 4p)
MMT:
    mov.l mt97_MM,r1
    mov.l mt97_PAD,r2
    mov.w @r2,r0
    tst r0,r0
    bf mt97_1
    mov.b r0,@r1
mt97_1:
    mov.w @(4,r2),r0
    tst r0,r0
    bf mt97_go
    mov.b r0,@(1,r1)
mt97_go:
    mov.l mt97_F,r0
    jmp @r0
    nop
    .align 4
mt97_MM:   .long 0x%(MM)08X
mt97_PAD:  .long 0x8CE4FDF8
mt97_F:    .long RSTX
''' % dict(PR=v65.PR, HC=v83.HC, MM=v83.HC + 20)
pay.SRC.append(SRC)

def build(o):
    o, labels = v96.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 15, n           # + v96 lf_SET, PRTAB, rx_TAB, rx_X
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB22ED4, 0x8CB25BDC, L['CRTW'])
    put32(0x8CD90094, L['FRZM'], L['RECM7'])
    put32(0x8CB23350, 0x8CB39FB2, L['TDW'])
    put32(0x8CB23388, 0x8CB26C3C, L['FINW'])
    for p in v43.MAP_POOLS: put32(p, L['MAPH'], L['MAPM'])
    for p in v49.POOLS: put32(p, L['RSTX'], L['MMT'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
