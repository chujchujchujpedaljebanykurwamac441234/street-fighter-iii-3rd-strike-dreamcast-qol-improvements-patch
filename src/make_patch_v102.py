"""
SF3 3rd Strike DC - v102 = v101 + the direction held at a POSITION RESET is also ignored after a START switch (v98).

User 2026-12-12: controlling the dummy (after the short START of v98), START + RIGHT started walking at once; as P1 the
character waits until the direction is released (v74).
CAUSE: v74 TKW2 locks HOLD[pad that asked] (PR+2 = opponent of the asking PAD), MAPH looks HOLD up by PLAYER. Since v98 the
pad p plays player p ^ sw (sw = (F62 ^ A3B) & 1 in TRAINING), so after a switch the lock sat on the character nobody holds
(cleared at once) and the controlled character walked.
- TKW5 in place of TKW2 behind FZT4 (constant z4_F): HOLD[(asking pad) ^ sw] = 1 while a reset runs, then TKW.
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
import make_patch_v101 as v101
import pay

VERSION = 102
BASE = base.BASE

SRC = r'''
; ======== v102: reset lock on the character the asking pad plays
TKW5:
    mov.l t102_PR,r1
    mov.b @r1,r0
    tst r0,r0
    bt t102_go
    mov.b @(2,r1),r0        ; opponent of the asking pad
    xor #1,r0
    mov r0,r3               ; asking pad
    mov.l t102_MODE,r2
    mov.b @r2,r0
    cmp/eq #3,r0
    bf t102_set
    mov.l t102_F62,r2
    mov.b @r2,r0
    mov.l t102_A3B,r2
    mov.b @r2,r2
    xor r2,r0
    xor r0,r3               ; ^ sw
t102_set:
    mov r3,r0
    and #1,r0
    add #6,r0
    mov #1,r2
    mov.b r2,@(r0,r1)
t102_go:
    mov.l t102_F,r0
    jmp @r0
    nop
    .align 4
t102_PR:   .long 0x%(PR)08X
t102_MODE: .long 0x8CE569F4
t102_F62:  .long 0x8CE50F62
t102_A3B:  .long 0x8CE56A3B
t102_F:    .long TKW
''' % dict(PR=v65.PR)
pay.SRC.append(SRC)

def build(o):
    o, labels = v101.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 18, n
    ok = set(pay.OK)
    v70.pconst(o, L, 'z4_F', L['TKW2'], L['TKW5'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
