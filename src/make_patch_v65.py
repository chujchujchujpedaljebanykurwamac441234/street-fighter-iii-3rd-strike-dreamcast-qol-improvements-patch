"""
SF3 3rd Strike DC - v65 = v64 + POSITION RESET in TRAINING.

START with a held direction restarts the training from a chosen place instead of opening the pause menu (START alone: as before):
  DOWN              middle of the stage (the round start positions)
  LEFT / RIGHT      that corner, the dummy with its back to the wall, the player next to it
  DOWN+LEFT/RIGHT   that corner, the player with the back to the wall, the dummy next to them
With UP held START opens the menu as always.

It is the game's own restart (the code behind NORMAL TRAINING / RECORDING MODE / REPLAY, entered at 0x8CB23254 with the current
mode), so projectiles, throws, effects and so on are cleaned up by the game. Only the "FIGHT!" message is skipped
(0x8CB70E54 not called, its "finished" flag 0x8CE50F80 set), the player can move after about 9 frames instead of 150.
POSW (on the 4 tick pools) sets the camera (layer 0 centre 0x8CE6B01C / B024) before the players place themselves
and their x / facing right after that.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v49 as v49
import make_patch_v60 as v60
import make_patch_v64 as v64
import pay

VERSION = 65
BASE = base.BASE
PR = pay.VAR + 0x60         # +0 request (0 none, 1 middle, 2 left, 3 right, | 4 = the player is cornered), +1 step
DIST = 88                   # distance between the players in a corner (the round start distance is 176)

SRC = r'''
; ======== v65: "did player r4 press START" of the training task (0x8CB229B0 moved here; r13 = the task object).
; With a direction held: restart at that position and answer "no"
PRSTART:
    mov.w ps_46C,r3
    mov.l ps_ACT,r0
    muls.w r3,r4
    sts macl,r3
    mov.b @(r0,r3),r2
    tst r2,r2
    bt ps_n0
    mov.l ps_PAD,r3
    exts.w r4,r5
    shll2 r5
    mov.w ps_400,r2
    add r3,r5
    mov.w @(2,r5),r0
    mov.w @r5,r5
    not r0,r0
    and r0,r5
    extu.w r5,r5
    tst r2,r5
    bf ps_yes
    mov.l ps_DAC,r0
    exts.w r4,r1
    mov.b @(r0,r1),r3
    extu.b r3,r3
    tst r3,r3
    bt ps_yes
ps_n0:
    rts
    mov #0,r0
ps_46C: .word 0x046C
ps_400: .word 0x0400
ps_yes:
    mov.l ps_WHO,r1
    mov.b r4,@r1
    sts.l pr,@-r15
    mov.l ps_MAP,r0
    jsr @r0
    nop
    and #15,r0
    mov.l ps_TAB,r1
    mov.b @(r0,r1),r0
    tst r0,r0
    bt ps_pau
    mov.l ps_PR,r1
    mov.w r0,@r1            ; request, step 0
    mov.l ps_A1F,r1         ; current mode: 0 normal, 1 recording, 3 replay -> row 0, 1, 2
    mov.b @r1,r0
    mov r0,r5
    cmp/eq #3,r0
    bf ps_go
    mov #2,r5
ps_go:
    mov.l r5,@-r15
    mov.l ps_SCN,r1         ; what leaving the fight does: effects, projectiles, players, camera (scene step 5.0)
    mov #0,r0
    mov.b r0,@(3,r1)
    bsr ENDSCN
    nop
    mov.l ps_CNT,r0         ; number of placed players = 0 (still 2 from the old fight)
    jsr @r0
    nop
    mov.l ps_RND,r1         ; round state: preparing, step 1.2 = does nothing; POSSET goes on when both players are placed
    mov #1,r0
    mov.b r0,@r1
    mov.b r0,@(1,r1)
    mov #2,r0
    mov.b r0,@(2,r1)
    mov #0,r0
    mov.l ps_F2E,r1
    mov.b r0,@r1
    mov.l ps_F5E,r1
    mov.b r0,@r1
    mov.l ps_296,r1
    mov.w r0,@r1
    mov.w r0,@(2,r1)
    mov.l @r15+,r5
    bsr RESTART
    mov r13,r4
    lds.l @r15+,pr
    rts
    mov #0,r0
ps_pau:
    lds.l @r15+,pr
    rts
    mov #1,r0
    .align 4
ps_ACT: .long 0x8CEB195F
ps_PAD: .long 0x8CE4FDF8
ps_DAC: .long 0x8CE4FDAC
ps_WHO: .long 0x8CE568AE
ps_MAP: .long MAPW
ps_TAB: .long PRTAB
ps_PR:  .long 0x%08X
ps_A1F: .long 0x8CE56A1F
ps_SCN: .long 0x8CE54F8E
ps_CNT: .long 0x8CB41484
ps_RND: .long 0x8CE54FDE
ps_F2E: .long 0x8CE50F2E
ps_F5E: .long 0x8CE50F5E
ps_296: .long 0x8CE55296
PRTAB:  .byte 0, 0, 1, 0, 2, 0, 6, 0, 3, 0, 7, 0, 0, 0, 0, 0

; ENDSCN: scene step 5.0 (0x8CB1A30E) without its first call, the curtain
ENDSCN:
    mov.l r14,@-r15
    mov.l es_SCN,r14
    sts.l pr,@-r15
    mov.l es_GO,r0
    jmp @r0
    nop
    .align 4
es_SCN: .long 0x8CE54F8E
es_GO:  .long 0x8CB1A322

; RESTART(r4 task, r5 row of the training menu): the stack frame of 0x8CB230C4, then its code for the chosen row
RESTART:
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov.l r12,@-r15
    mov.l r11,@-r15
    mov.l r10,@-r15
    mov.l r9,@-r15
    mov.l r8,@-r15
    sts.l pr,@-r15
    add #-4,r15
    mov r4,r13
    mov #0,r14
    mov.l rs_CUR,r12
    mov.b r5,@r12
    mov.l rs_PL,r9
    mov.l rs_SET,r8
    mov.l rs_GO,r0
    jmp @r0
    nop
    .align 4
rs_CUR: .long 0x8CE56926
rs_PL:  .long 0x8CEB195C
rs_SET: .long 0x8CE1CD6C
rs_GO:  .long 0x8CB23254

; FIGHTW: the "FIGHT!" message, not after a position reset
FIGHTW:
    mov.l fw_PR,r1
    mov.b @r1,r0
    tst r0,r0
    bt fw_go
    rts
    mov #0,r0
fw_go:
    mov.l fw_F,r0
    jmp @r0
    nop
    .align 4
fw_PR:  .long 0x%08X
fw_F:   .long 0x8CB70E54

; POSW: tick wrapper
POSW:
    sts.l pr,@-r15
    bsr BOXW2
    nop
    mov.l pw_PR,r2
    mov.b @r2,r3
    tst r3,r3
    bt pw_e
    mov.l r0,@-r15
    bsr POSSET
    nop
    mov.l @r15+,r0
pw_e:
    lds.l @r15+,pr
    rts
    nop
    .align 4
pw_PR:  .long 0x%08X

; POSSET(r2 = request pointer, r3 = request), after a tick
POSSET:
    mov.l px_ST,r1          ; round state: +0 = 1 preparing / 2 fight, +1 step, +2 sub step
    mov.b @r1,r0
    cmp/eq #1,r0
    bt px_1
    cmp/eq #2,r0
    bf px_r
    mov.b @(1,r2),r0        ; still the old fight (the restart takes a few ticks) or the new one?
    cmp/eq #3,r0
    bf px_r
    mov #0,r0
    rts
    mov.w r0,@r2            ; the new fight runs: done
px_1:
    mov.b @(1,r1),r0
    cmp/eq #1,r0
    bf px_1b
    mov.l px_CNT,r3
    mov.w @r3,r0
    cmp/eq #2,r0
    bf px_r
    mov.l px_932,r3
    mov.w @r3,r0
    cmp/eq #1,r0
    bf px_r
    mov #2,r0               ; placed: step 2 (the curtain part of the menu is skipped)
    mov.b r0,@(1,r1)
    mov #0,r0
    rts
    mov.b r0,@(2,r1)
px_1b:
    cmp/eq #4,r0
    bf px_r
    mov.b @(2,r1),r0
    tst r0,r0
    bt px_r
    mov.l px_FL,r1
    mov #1,r0
    mov.b r0,@r1            ; "FIGHT!" is over
    mov.b @(1,r2),r0        ; 0 -> camera, 1 -> the players start over (routine 1), 2 -> they stand (routine 3): put them, 3 done
    cmp/eq #3,r0
    bt px_r
    mov.l px_PL,r1
    mov r0,r4
    mov #36,r0
    mov.w @(r0,r1),r5
    mov r4,r0
    cmp/eq #1,r0
    bt px_2
    cmp/eq #2,r0
    bt px_3
    mov #1,r0               ; step 0
    bra px_cam
    mov.b r0,@(1,r2)
px_2:
    mov r5,r0
    cmp/eq #1,r0
    bf px_r
    mov #2,r0
    bra px_cam
    mov.b r0,@(1,r2)
px_r:
    rts
    nop
px_cam:                     ; camera of a corner request r3 (middle: the game's own)
    mov r3,r0
    and #3,r0
    mov.l px_CAM,r1
    cmp/eq #1,r0
    bt px_r
    cmp/eq #2,r0
    bf/s px_cr
    mov #106,r0
    bra px_cs
    nop
px_cr:
    mov #102,r0
px_cs:
    mov.w @(r0,r1),r5
    mov r5,r0
    shll16 r0
    mov.l r0,@(24,r1)
    rts
    mov.l r0,@(32,r1)
px_3:
    mov r5,r0
    cmp/eq #3,r0
    bf px_r
    mov #3,r0
    mov.b r0,@(1,r2)
    mov r3,r0
    and #3,r0
    cmp/eq #1,r0
    bt px_r
    mov.l r0,@-r15
    sts.l pr,@-r15
    bsr px_cam              ; r5 = centre
    nop
    lds.l @r15+,pr
    mov.l @r15+,r0
    mov.l px_EF9,r1
    mov.b @r1,r6            ; dummy
    mov r3,r1
    shlr2 r1                ; 1 = the player is cornered
    xor r1,r6               ; who is cornered
    mov.w px_DIS,r7
    mov #1,r4               ; facing right
    cmp/eq #2,r0
    bt px_l
    neg r7,r7
    mov #0,r4
px_l:
    mov r7,r0               ; wall side: centre -+ 164, the game pushes the player back into the screen
    cmp/pz r7
    mov.w px_160,r1
    bt px_l2
    bra px_l3
    add r1,r5
px_l2:
    sub r1,r5
px_l3:
    mov r6,r0
    sts.l pr,@-r15
    bsr px_put
    nop
    mov #1,r0
    xor r0,r4
    xor r0,r6
    bsr px_put
    add r7,r5
    lds.l @r15+,pr
    rts
    nop
px_put:                     ; player r6: x = r5, facing r4
    mov.w px_46C,r0
    mulu.w r6,r0
    sts macl,r0
    mov.l px_PL,r1
    add r0,r1
    mov r4,r0
    mov.b r0,@(10,r1)
    mov r5,r0
    shll16 r0
    mov #100,r3
    add r3,r1
    rts
    mov.l r0,@r1
px_DIS: .word %d
px_160: .word 164
px_46C: .word 0x046C
    .align 4
px_ST:  .long 0x8CE54FDE
px_CNT: .long 0x8CE5A098
px_932: .long 0x8CEB1932
px_FL:  .long 0x8CE50F80
px_CAM: .long 0x8CE6B004
px_EF9: .long 0x8CE56EF9
px_PL:  .long 0x8CEB195C
''' % (PR, PR, PR, DIST)

pay.SRC.append(SRC)

def build(o):
    o, labels = v64.build(o)
    prev = o
    o, L = pay.install(o, {k: v for k, v in labels.items() if not 0x8CED0000 <= v < 0x8CEE0000})
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p in v49.POOLS: put32(p, labels['BOXW2'], L['POSW'])
    # the payload moved: pools of v63 / v64 that point into it
    for i in range(0xB01000, len(o) - 3, 4):
        v = struct.unpack_from('<I', o, i)[0]
        for k, w in labels.items():
            if v == w and 0x8CED0000 <= w < 0x8CEE0000 and L[k] != w: raise AssertionError('pool %08X -> %s moved' % (BASE + i, k))
    i = 0x8CB229B0 - BASE
    assert struct.unpack_from('<2H', o, i) == (0x9374, 0xD03B), [hex(x) for x in struct.unpack_from('<2H', o, i)]
    o[i:i + 12] = struct.pack('<4HI', 0xD001, 0x402B, 0x0009, 0x0009, L['PRSTART']); ok.update(range(i, i + 12))
    put32(0x8CB2AA24, 0x8CB70E54, L['FIGHTW'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
