"""
SF3 3rd Strike DC - v88 = v87 + BUTTON CONFIG. of the TRAINING MENU: each pad moves / sets only its own column again.

User report 2026-12-12 (v86 on the console, two pads, training): in BUTTON CONFIG. the second player's arrows moved both
cursors. Cause: v84 MERGE2 made both menu pad copies (0x8CE56A20 / 0x8CE56A24, pad 1 / pad 2) = pad 1 | pad 2 on that page,
so every direction and every button counted for both columns (a button press could also change the other player's
setting). The page itself reads pad 1 for the PLAYER 1 column and pad 2 for the PLAYER 2 column, and START of either pad
leaves it (sim, v83 and v86) - the merge is not needed. MRG8 in front of MRG7 (task table 0x8CCB9664 entry 7 = TRAINING
MENU): on the BUTTON CONFIG. page (@9 == 5) it goes straight to the game's handler 0x8CB22F9E, without merging; the other
TRAINING MENU pages keep the v84 merge (either pad moves the one cursor).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v84 as v84
import make_patch_v87 as v87
import pay

VERSION = 88
BASE = base.BASE

SRC = r'''
; ======== v88: BUTTON CONFIG. of the TRAINING MENU without the pad merge
MRG8:
    mov.b @(9,r4),r0
    cmp/eq #5,r0
    bt m8_bc
    mov.l m8_F,r0
    jmp @r0                 ; v84 MRG7: merge for the other pages
    nop
m8_bc:
    mov.l m8_G,r0
    jmp @r0                 ; the game's TRAINING MENU task: each column reads its own pad
    nop
    .align 4
m8_F:   .long MRG7
m8_G:   .long 0x8CB22F9E
'''
pay.SRC.append(SRC)

def build(o):
    o, labels = v87.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 9, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(v84.TT + 4 * 7, L['MRG7'], L['MRG8'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
