"""
SF3 3rd Strike DC - v137 = v136 + after a START role switch both pads still drive the TRAINING MENU.

Audit 2026-12-14 (re/audA.py, roles switched as v98 does): the TRAINING MENU main page reads the menu copy of the TRAINING PAD
(0x8CE56A20 + 2 * [0x8CE56A3B], code at 0x8CB231CA), but v84 MERGE puts pad 1 | pad 2 only into the TRAINEE's copy
(F62). After a switch F62 != A3B -> the main page listened to the training pad only (the trainee's pad did nothing), while the
sub pages (REP of F62) took both.
- MRG9 in front of MRG8 (task table 0x8CCB9664 entry 7): in TRAINING, pages other than BUTTON CONFIG. (@9 == 5) get both copies
  = pad 1 | pad 2 (v84 MERGE2) before MRG8 / MRG7 / the game -> every reader sees both pads, whatever F62 / A3B / WHO are.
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
import make_patch_v136 as v136
import pay

VERSION = 137
BASE = base.BASE

SRC = r'''
; ======== v137: TRAINING MENU pages = both pads in both copies
MRG9:
    mov.b @(9,r4),r0
    cmp/eq #5,r0
    bt m137_go              ; BUTTON CONFIG.: each column its own pad
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l m137_M2,r0
    jsr @r0                 ; v84 MERGE2 (TRAINING only)
    nop
    mov.l @r15+,r4
    lds.l @r15+,pr
m137_go:
    mov.l m137_F,r0
    jmp @r0
    nop
    .align 4
m137_M2: .long MERGE2
m137_F:  .long MRG8
'''
pay.SRC.append(SRC)

def build(o):
    o, labels = v136.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    o = bytearray(o)
    put16, put32 = v60.patcher(o, ok)
    put32(v84.TT + 4 * 7, L['MRG8'], L['MRG9'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
