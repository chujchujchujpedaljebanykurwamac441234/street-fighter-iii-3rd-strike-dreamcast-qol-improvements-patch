"""
SF3 3rd Strike DC - v72 = v71 + POSITION RESET without the white frame.

The reset (v65) tears the fight down (stage, players, effects) in the training task, before the frame's tick; the tick then drew
that empty scene: one frame of white background with only the life bars (user report 2026-12-12, also seen in Deecy).
The game already has "logic frames that draw nothing": the tick 0x8CB19818 runs N = [0x8CE17E87] logic frames and draws only in
the last one (0x8CE17E84 = 1 in the others; used for the game speed setting). Now:
- TKW (the 4 tick pools, instead of POSW): when a reset is running and no game speed setting is active (0x8CE17E85 == 0):
  N = 2 for this tick and flag PR+5 = fast forward
- LFW (pool 0x8CB19960 = the call at the end of every logic frame, 0x8CB12484): POSSET (moved here from POSW: per logic frame);
  in fast forward, while the reset is running, the tick gets one more logic frame (its count @r15 / last index @(8,r15) on the
  stack of 0x8CB19818, r12 = index), at most 60.
So the whole restart (about 11 logic frames) runs inside one displayed frame; the first picture is the new position with the
players free to move. The screen keeps the old picture for that time (one or two frames).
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
import make_patch_v71 as v71
import pay

VERSION = 72
BASE = base.BASE
PR = v65.PR                 # +0 request, +1 step, +2 roles (v70), +4 extra logic frames in this tick, +5 fast forward
MAXF = 60

SRC = r'''
; ======== v72: the position reset inside one displayed frame
TKW:
    mov.l tk_PR,r1
    mov #0,r0
    mov.b r0,@(4,r1)
    mov.b r0,@(5,r1)
    mov.b @r1,r0
    tst r0,r0
    bt tk_go                ; no reset running
    mov.l tk_E85,r2
    mov.b @r2,r0
    tst r0,r0
    bf tk_go                ; game speed setting: as before
    mov #2,r0
    mov.b r0,@(2,r2)        ; 0x8CE17E87: two logic frames, the first draws nothing
    mov #1,r0
    mov.b r0,@(5,r1)
tk_go:
    mov.l tk_BOX,r0
    jmp @r0
    nop
    .align 4
tk_PR:  .long 0x%(PR)08X
tk_E85: .long 0x8CE17E85
tk_BOX: .long BOXW2

LFW:
    sts.l pr,@-r15
    mov.l lf_F,r0
    jsr @r0
    nop
    mov.l lf_PR,r2
    mov.b @r2,r3
    tst r3,r3
    bt lf_e
    mov.l lf_SET,r0
    jsr @r0                 ; POSSET(r2, r3)
    nop
    mov.l lf_PR,r2
    mov.b @r2,r0
    tst r0,r0
    bt lf_e                 ; done: the tick goes on to its last logic frame, the one that draws
    mov.b @(5,r2),r0
    tst r0,r0
    bt lf_e
    mov.b @(4,r2),r0
    cmp/eq #%(MAXF)d,r0
    bt lf_e
    add #1,r0
    mov.b r0,@(4,r2)
    mov r12,r0              ; index of this logic frame (tick 0x8CB19818)
    add #2,r0
    mov.l r0,@(12,r15)      ; tick's last index = index + 2 (its stack: our r15 + 4)
    add #1,r0
    mov.l r0,@(4,r15)       ; tick's count
lf_e:
    lds.l @r15+,pr
    rts
    nop
    .align 4
lf_F:   .long 0x8CB12484
lf_PR:  .long 0x%(PR)08X
lf_SET: .long POSSET
''' % dict(PR=PR, MAXF=MAXF)

pay.SRC.append(SRC)

def build(o):
    o, labels = v71.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 4, n                                # v69 ir_MAP ps_MAP, v70 px_EF9, v71 ir_EF9
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p in v49.POOLS: put32(p, L['POSW'], L['TKW'])
    put32(0x8CB19960, 0x8CB12484, L['LFW'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
