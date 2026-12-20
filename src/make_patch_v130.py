"""
SF3 3rd Strike DC - v130 = v129 + restarts by a short START start the tape on the same frame as restarts from the menu.

Found 2026-12-13 (sim_v129): the v121 / v129 short-START restart runs inside the training task's fight step, so the task
passes its (10, 0) step one frame later than after a menu confirm: a recording made after a short START began 1 frame later
than one started from the menu, and a short-START REPLAY played 1 frame later than a menu REPLAY (recordings and replays
from different paths were 1 frame apart).
- TAPW on pool 0x8CB229B8 in front of RTAP3: if the position request word PR was 0 before and is set after, while A1F is 1 or
  3, flag LF = VAR+0x1E70 = 1, and both pad words 0x8CE4FD9C / 0x8CE4FDA0 = 0 (the old tape's input, e.g. a walk, moved the
  replayed character 1.6 px right after it was put on its start position in the restart frame).
- LATE on pool 0x8CB11670 in front of RHS (tape step per player, r4 = p, r5 = mode): while LF is set, the first step of a new
  tape (record: value word 0x8CE56930[p] = FFFF; replay: pointer 0x8CE56908[p] at the track start and count 0x8CE56928[p] 0)
  runs twice (one more neutral frame recorded / one frame played ahead) and clears LF; LF is also cleared while a menu is shown
  (0x8CE56A32), so a menu restart is never changed.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v65 as v65
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v129 as v129
import pay

VERSION = 130
BASE = base.BASE
LF = pay.VAR + 0x1E70

SRC = r'''
; ======== v130: short-START restarts aligned with menu restarts
TAPW:                       ; r4 = pad, r13 = training task (RTAP3)
    sts.l pr,@-r15
    mov.l a130_PR,r1
    mov.w @r1,r0
    mov.l r0,@-r15
    mov.l a130_F,r0
    jsr @r0
    nop
    mov.l @r15+,r2
    mov.l r0,@-r15
    extu.w r2,r2
    tst r2,r2
    bf a130_r               ; a reset was already running
    mov.l a130_PR,r1
    mov.w @r1,r0
    extu.w r0,r0
    tst r0,r0
    bt a130_r               ; no restart now
    mov.l a130_A1F,r1
    mov.b @r1,r0
    cmp/eq #1,r0
    bt a130_s
    cmp/eq #3,r0
    bf a130_r
a130_s:
    mov.l a130_LF,r1
    mov #1,r0
    mov.b r0,@r1
    mov #0,r0
    mov.l a130_PW,r1
    mov.w r0,@r1
    mov.w r0,@(4,r1)        ; no input left from the old tape / the pad in the restart frame
a130_r:
    mov.l @r15+,r0
    lds.l @r15+,pr
    rts
    nop
    .align 4
a130_F:   .long RTAP3
a130_PR:  .long 0x%(PR)08X
a130_A1F: .long 0x8CE56A1F
a130_LF:  .long 0x%(LF)08X
a130_PW:  .long 0x8CE4FD9C

LATE:                       ; r4 = p, r5 = mode
    mov.l b130_LF,r1
    mov.b @r1,r0
    tst r0,r0
    bt b130_j
    mov.l b130_A32,r2
    mov.b @r2,r0
    tst r0,r0
    bf b130_clr             ; a menu: never for menu restarts
    extu.b r5,r0
    cmp/eq #1,r0
    bt b130_rec
    cmp/eq #3,r0
    bf b130_j
    mov r4,r0               ; replay: pointer at the track start and count 0
    shll2 r0
    mov.l b130_PTR,r2
    mov.l @(r0,r2),r3
    mov.l b130_TRK,r2
    mov.w b130_TLEN,r1
    tst r4,r4
    bt b130_t0
    add r1,r2
b130_t0:
    cmp/eq r2,r3
    bf b130_j
    mov r4,r0
    add r0,r0
    mov.l b130_C,r2
    mov.w @(r0,r2),r0
    extu.w r0,r0
    tst r0,r0
    bf b130_j
    bra b130_two
    nop
b130_rec:
    mov r4,r0               ; record: value word FFFF (just initialised)
    add r0,r0
    mov.l b130_V,r2
    mov.w @(r0,r2),r0
    extu.w r0,r0
    mov.w b130_FFFF,r2
    extu.w r2,r2
    cmp/eq r2,r0
    bf b130_j
b130_two:
    mov.l b130_LF,r1
    mov #0,r0
    mov.b r0,@r1
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l r5,@-r15
    mov.l b130_F,r0
    jsr @r0
    nop
    mov.l @r15+,r5
    mov.l @r15+,r4
    mov.l b130_F,r0
    jsr @r0
    nop
    lds.l @r15+,pr
    rts
    nop
b130_clr:
    mov #0,r0
    mov.b r0,@r1
b130_j:
    mov.l b130_F,r0
    jmp @r0
    nop
b130_TLEN: .word 0x1C1C
b130_FFFF: .word 0xFFFF
    .align 4
b130_F:   .long RHS
b130_LF:  .long 0x%(LF)08X
b130_A32: .long 0x8CE56A32
b130_PTR: .long 0x8CE56908
b130_TRK: .long 0x8CE1951C
b130_C:   .long 0x8CE56928
b130_V:   .long 0x8CE56930
''' % dict(PR=v65.PR, LF=LF)
pay.SRC.append(SRC)

def build(o):
    o, labels = v129.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 33, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB229B8, L['RTAP3'], L['TAPW'])
    put32(0x8CB11670, L['RHS'], L['LATE'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
