"""
SF3 3rd Strike DC - v81 = v80 + POSITION RESET: the roles are the training roles, not the pad that pressed START.

User report 2026-12-12 (v80 on the console): with the training started by player 2, after a position reset player 2 stood
where the dummy should stand and the other way round. v70 took "the player" = whoever pressed START (PRS2: PR+2 = the
opponent of the asking player). Whenever START + direction comes from the dummy's pad (DUMMY SETTING > ACTION = HUMAN lets
the dummy's pad press START too: 0x8CB2294E) the roles flip. The sim and Deecy with pad 2 of a training started on pad 2
were already right, so the roles are now fixed:
  LEFT / RIGHT        the DUMMY (0x8CE50F61) with the back to that wall, the player who trains next to it
  DOWN+LEFT/RIGHT     the player who TRAINS (0x8CE50F62) in the corner, the dummy next to them
  DOWN                middle (unchanged)
whoever presses START. PRS3 (in front of PRS2 of v70, constant of the stub at 0x8CB229B0) writes the dummy to PR+3 and
POSSET reads PR+3 (its constant px_EF9, PR+2 before). PR+2 stays "the opponent of the player who asked": TKW2 (v74) still
gives the held-direction lock to the player who pressed START.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v65 as v65
import make_patch_v70 as v70
import make_patch_v80 as v80
import pay

VERSION = 81
BASE = base.BASE
PR = v65.PR

SRC = r'''
; ======== v81: reset roles = training roles (PR+2 = the dummy)
PRS3:
    mov.l p4_PR,r1
    mov.w @r1,r0
    tst r0,r0
    bf p4_go                ; a reset is running: keep the roles
    mov.l p4_F61,r2
    mov.b @r2,r0
    and #1,r0
    mov.b r0,@(3,r1)        ; the dummy goes to the wall for LEFT / RIGHT (POSSET reads PR+3)
p4_go:
    mov.l p4_F,r0
    jmp @r0                 ; v70: PR+2 = opponent of the asking player (v74 lock), then PRSTART
    nop
    .align 4
p4_PR:  .long 0x%08X
p4_F61: .long 0x8CE50F61
p4_F:   .long PRS2
''' % PR
pay.SRC.append(SRC)

def build(o):
    o, labels = v80.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 8, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB229B8, L['PRS2'], L['PRS3'])
    v70.pconst(o, L, 'px_EF9', PR + 2, PR + 3)
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
