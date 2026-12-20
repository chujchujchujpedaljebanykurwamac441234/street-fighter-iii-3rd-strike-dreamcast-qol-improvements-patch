"""
SF3 3rd Strike DC - v83 = v82 + FRAME FREEZE in TRAINING (short START press).

User request 2026-12-12: in TRAINING a short START press (the menu now needs a 1 s hold, v82) freezes the game; A = one frame
forward, B = back to the game; a line of text at the bottom of the screen explains it while frozen (to look at the boxes).
- FZT in front of TKW2 (the 4 tick pools v49.POOLS). The freeze uses the game's own pause byte 0x8CE50F1A (0x81, as the pause
  menu: about 220 places in the game stop on it: players, effects, stage), without the menu (0x8CE56A32 stays 0, so boxes,
  frame data and input display stay on the screen).
  FZ = HC+4: 0 off, 1 frozen, 2 resuming (frozen until no button X Y L A B R is held on either pad, so the button does not
  come out as an attack: the fight only sees presses while it runs, as after the pause, v58).
  A TAP (v82 HEDGE: START released after 1..59 frames, set by the player who may use the menu) toggles: off -> frozen,
  frozen -> resuming. While frozen: B (new press, either pad) -> resuming; A (new press, either pad) = step: in this tick
  the pause byte is 0, the tick runs one logic frame (0x8CE17E87 = 1) and that pad's battle word 0x8CE4FD9C+4p keeps only
  the directions (so the A press is not a light punch; a held direction still works); afterwards pause byte back to 0x81.
  The freeze ends at once (pause byte 0) when a position reset starts (START + direction) or the training fight is left;
  when the pause menu opens (START held 1 s) FZ = 0 and the menu owns the pause byte (closing it = back to the game).
  While frozen the line "A: NEXT FRAME   B: RESUME" is drawn at the bottom (debug text 0x8CB3635E, as the frame data line).
- FDZ in front of FD2 (constant w3_FD of BOXW3): no frame data counting while the pause byte is set (frozen ticks, and the
  pause menu as well), so STARTUP / ACTIVE / RECOVERY count only the frames that ran.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v49 as v49
import make_patch_v60 as v60
import make_patch_v65 as v65
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v82 as v82
import pay

VERSION = 83
BASE = base.BASE
HC = v82.HC                 # +2/+3 TAP, +4 FZ, +5 step pad + 1, +6 saved battle word
TXT = 'A: NEXT FRAME   B: RESUME'
TX, TY, TCOL = (48 - len(TXT)) // 2, 27, 25
SRC = r'''
; ======== v83: training freeze
FZT:
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l z_HC,r6
    mov #0,r0
    mov.b r0,@(5,r6)        ; no step in this tick
    mov.w @(2,r6),r0
    mov r0,r3               ; r3 = TAP of either player
    mov #0,r0
    mov.w r0,@(2,r6)
    mov.l z_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf z_off
    mov.l z_SCN,r1
    mov.w @r1,r0
    mov.w z_22,r1
    cmp/eq r1,r0
    bf z_off
    mov.l z_PR,r1
    mov.w @r1,r0
    tst r0,r0
    bf z_off                ; a position reset is running
    mov.l z_TASK,r1
    mov.b @(8,r1),r0
    cmp/eq #10,r0
    bf z_menu
    mov.b @(9,r1),r0
    cmp/eq #1,r0
    bf z_menu               ; paused / training menu: they own the pause byte
    mov.b @(4,r6),r0
    tst r0,r0
    bf z_on
    tst r3,r3
    bt z_go                 ; not frozen, no tap
    mov #1,r0
    bra z_set
    mov.b r0,@(4,r6)        ; frozen from this tick on
z_on:
    cmp/eq #2,r0
    bt z_wait
    tst r3,r3
    bf z_res                ; START tap: resume
    mov.l z_PAD,r1          ; menu words: cur +0, prev +2, pad 2 at +4
    mov #0,r5
z_pl:
    mov.w @r1,r2
    mov.w @(2,r1),r0
    not r0,r0
    and r0,r2
    extu.w r2,r2            ; new presses
    mov.w z_100,r0
    tst r0,r2
    bf z_res                ; B
    mov.w z_80,r0
    tst r0,r2
    bf z_step               ; A
    add #4,r1
    add #1,r5
    mov r5,r0
    cmp/eq #2,r0
    bf z_pl
    bra z_set
    nop
z_step:
    mov r5,r0
    add #1,r0
    bra z_set
    mov.b r0,@(5,r6)        ; step pad + 1
z_res:
    mov #2,r0
    mov.b r0,@(4,r6)
z_wait:
    mov.l z_PAD,r1
    mov.w @r1,r2
    mov.w @(4,r1),r0
    or r0,r2
    mov.w z_3F0,r0
    tst r0,r2
    bf z_set                ; a button still held: stay frozen
    mov #0,r0
    mov.b r0,@(4,r6)
z_clr:
    mov.l z_F1A,r1
    mov #0,r0
    bra z_go
    mov.b r0,@r1
z_off:
    mov.b @(4,r6),r0
    tst r0,r0
    bt z_go
    mov #0,r0
    bra z_clr
    mov.b r0,@(4,r6)
z_menu:
    mov #0,r0
    bra z_go
    mov.b r0,@(4,r6)
z_set:
    mov.b @(5,r6),r0
    tst r0,r0
    bf z_stp
    mov.l z_F1A,r1
    mov #0x81,r0
    bra z_go
    mov.b r0,@r1
z_stp:
    add #-1,r0
    shll2 r0
    mov.l z_BP,r1
    add r0,r1
    mov.w @r1,r0
    mov.w r0,@(6,r6)        ; battle word saved
    and #15,r0
    mov.w r0,@r1            ; only the directions this frame
    mov.l z_F1A,r1
    mov #0,r0
    mov.b r0,@r1
    mov.l z_E87,r1
    mov #1,r0
    mov.b r0,@r1            ; one logic frame
z_go:
    mov.l @r15,r4
    mov.l z_F,r0
    jsr @r0
    nop
    mov.l r0,@-r15
    mov.l z_HC,r6
    mov.b @(5,r6),r0
    tst r0,r0
    bt z_ns
    add #-1,r0
    shll2 r0
    mov.l z_BP,r1
    add r0,r1
    mov.w @(6,r6),r0
    mov.w r0,@r1            ; battle word back
    mov.l z_F1A,r1
    mov #0x81,r0
    mov.b r0,@r1            ; frozen again
z_ns:
    mov.b @(4,r6),r0
    tst r0,r0
    bt z_ret
    mov.l z_SKIP,r1
    mov.b @r1,r0
    tst r0,r0
    bf z_ret
    mov #%(TX)d,r4
    mov #%(TY)d,r5
    mov #%(TCOL)d,r6
    mov.l z_T,r7
    mov.l z_TXT,r0
    jsr @r0
    nop
z_ret:
    mov.l @r15+,r0
    add #4,r15
    lds.l @r15+,pr
    rts
    nop
z_22:   .word 0x0202
z_100:  .word 0x100
z_80:   .word 0x80
z_3F0:  .word 0x3F0
    .align 4
z_HC:   .long 0x%(HC)08X
z_MODE: .long 0x8CE569F4
z_SCN:  .long 0x8CE54F8E
z_PR:   .long 0x%(PR)08X
z_TASK: .long 0x8CE17868
z_PAD:  .long 0x8CE4FDF8
z_BP:   .long 0x8CE4FD9C
z_F1A:  .long 0x8CE50F1A
z_E87:  .long 0x8CE17E87
z_SKIP: .long 0x8CE17E84
z_F:    .long TKW2
z_TXT:  .long 0x8CB3635E
z_T:    .long T_FZ
T_FZ:   .ascii "%(TXT)s"
        .byte 0
    .align 4
FDZ:
    mov.l fz_F1A,r1
    mov.b @r1,r0
    tst r0,r0
    bf fz_r                 ; paused / frozen: this tick did not run
    mov.l fz_F,r0
    jmp @r0
    nop
fz_r:
    rts
    nop
    .align 4
fz_F1A: .long 0x8CE50F1A
fz_F:   .long FD2
''' % dict(HC=HC, PR=v65.PR, TX=TX, TY=TY, TCOL=TCOL, TXT=TXT)
pay.SRC.append(SRC)

def build(o):
    o, labels = v82.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 8, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p in v49.POOLS: put32(p, L['TKW2'], L['FZT'])
    v70.pconst(o, L, 'w3_FD', L['FD2'], L['FDZ'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
