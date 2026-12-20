"""
SF3 3rd Strike DC - v74 = v73 + after a POSITION RESET the held direction is ignored until it is released.

Since v72 the players can move in the very frame of the reset (before: about 10 frames later). The direction that is still
held from START + direction then walked the player out of the set position (LEFT: 196 -> 187 in 3 frames), and by a different
amount each time. Now:
- TKW2 (4 tick pools, in front of TKW of v72): while a reset is running, HOLD[player who asked] = 1  (PR+6 + player)
- MAPH (the 4 battle mapper pools, in front of MAPX of v69): for a player with HOLD the directions (bits 1 2 4 8) are taken
  out of the mapped word; once that player's mapped word has no direction, HOLD ends.
Attack buttons are not touched. START + direction itself (PRSTART reads MAPX directly) and the input list (IDREC) see the
real directions.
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
import make_patch_v73 as v73
import pay

VERSION = 74
BASE = base.BASE
PR = v65.PR                 # +6 / +7 HOLD of player 1 / 2

SRC = r'''
; ======== v74: the direction held at a position reset does nothing until it is released
TKW2:
    mov.l t2_PR,r1
    mov.b @r1,r0
    tst r0,r0
    bt t2_go
    mov.b @(2,r1),r0        ; opponent of the player who asked
    xor #1,r0
    and #1,r0
    add #6,r0
    mov #1,r2
    mov.b r2,@(r0,r1)
t2_go:
    mov.l t2_F,r0
    jmp @r0
    nop
    .align 4
t2_PR:  .long 0x%(PR)08X
t2_F:   .long TKW

MAPH:                       ; r4 = player -> r0 = mapped word
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l mh_F,r0
    jsr @r0
    nop
    mov.l @r15+,r4
    lds.l @r15+,pr
    mov r0,r3               ; mapped word
    mov.l mh_PR,r1
    mov r4,r0
    and #1,r0
    add r0,r1               ; PR + player
    mov.b @(6,r1),r0        ; HOLD
    tst r0,r0
    bt mh_r
    mov r3,r0
    tst #15,r0
    bt mh_off               ; no direction any more: the hold is over
    mov #-16,r2
    rts
    and r2,r0               ; directions out
mh_off:
    mov #0,r0
    mov.b r0,@(6,r1)
mh_r:
    rts
    mov r3,r0
    .align 4
mh_F:   .long MAPX
mh_PR:  .long 0x%(PR)08X
''' % dict(PR=PR)

pay.SRC.append(SRC)

def build(o):
    o, labels = v73.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 4, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p in v49.POOLS: put32(p, L['TKW'], L['TKW2'])
    for p in v43.MAP_POOLS: put32(p, L['MAPX'], L['MAPH'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
