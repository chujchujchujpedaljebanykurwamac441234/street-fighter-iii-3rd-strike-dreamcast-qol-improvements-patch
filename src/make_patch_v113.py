"""
SF3 3rd Strike DC - v113 = v112 + the input mask after the TRAINING MENU (v97) follows the pad that plays the character.

User 2026-12-12 (v111): the button that confirmed RECORDING MODE came out (LP in the first replay frame). The sim of v112
showed it comes out live too when you play 2P with pad 1: MAPM masks player p by MM[p] (HC+20+p) but MMT clears MM[i]
when PAD i holds nothing; after a START switch / the v109 choice, player p is played by pad p ^ sw, so 2P's mask was
cleared at once by the empty pad 2 and the held confirm button reached 2P (and its recording, v112).
- MAPM2 (copy of MAPM, index p ^ sw in TRAINING) in place of MAPM behind REPB (constant REPB_F).
- FINW2 in front of FINW (pool 0x8CB23388, leaving the TRAINING MENU): FINW set the mask only when the fight goes on (round
  state 2); RECORDING MODE / REPLAY restart the round, so it was never set there. Now also with A1F 1 / 3.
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
import make_patch_v112 as v112
import pay

VERSION = 113
BASE = base.BASE

SRC = r'''
; ======== v113: the menu mask of a character follows its pad
MAPM2:                      ; r4 = player
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l q113_F,r0
    jsr @r0
    nop
    mov.l @r15+,r4
    lds.l @r15+,pr
    mov r0,r2               ; mapped word
    mov r4,r3
    mov #1,r0
    and r0,r3
    mov.l q113_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf q113_i
    mov.l q113_F62,r1
    mov.b @r1,r0
    mov.l q113_A3B,r1
    mov.b @r1,r1
    xor r1,r0
    and #1,r0
    xor r0,r3               ; the pad that plays player p
q113_i:
    mov.l q113_MM,r1
    add r3,r1
    mov.b @r1,r0
    tst r0,r0
    bt q113_r
    rts
    mov #0,r0               ; ignored until MMT sees that pad empty
q113_r:
    rts
    mov r2,r0
    .align 4
q113_F:    .long MAPH
q113_MM:   .long 0x%(MM)08X
q113_MODE: .long 0x8CE569F4
q113_F62:  .long 0x8CE50F62
q113_A3B:  .long 0x8CE56A3B

FINW2:
    sts.l pr,@-r15
    mov.l f113_F,r0
    jsr @r0
    nop
    lds.l @r15+,pr
    mov.l f113_A1F,r1
    mov.b @r1,r0
    cmp/eq #1,r0
    bt f113_m
    cmp/eq #3,r0
    bf f113_r
f113_m:
    mov.l f113_MM,r1
    mov #1,r0
    mov.b r0,@r1            ; RECORDING / REPLAY: what the pads hold now does nothing until released
    mov.b r0,@(1,r1)
f113_r:
    rts
    nop
    .align 4
f113_F:   .long FINW
f113_A1F: .long 0x8CE56A1F
f113_MM:  .long 0x%(MM)08X
''' % dict(MM=v83.HC + 20)
pay.SRC.append(SRC)

def build(o):
    o, labels = v112.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 20, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    v70.pconst(o, L, 'REPB_F', L['MAPM'], L['MAPM2'])
    put32(0x8CB23388, L['FINW'], L['FINW2'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
