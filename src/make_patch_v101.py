"""
SF3 3rd Strike DC - v101 = v100 + the input lists also ignore what is pressed in the TRAINING MENU shown when a training starts
(after the character select / CHARACTER CHANGE).

Found in Deecy 2026-12-12: v95 waits for the pause byte 0x8CE50F1A, but the TRAINING MENU shown at the start of a training is
not opened through the pause, so its button presses (the A that confirms NORMAL MODE) were still recorded.
- IDREC5 in place of IDREC4 (BOXW3 constant w3_IDR): while a menu is open (0x8CE56A32 != 0, the flag BOXW2 already uses to hide
  the overlays; the training restart code 0x8CB23254 clears it) nothing is recorded and the v95 stamp stops, so the first
  tick after the menu takes what is held as known (no row).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v100 as v100
import pay

VERSION = 101
BASE = base.BASE

SRC = r'''
; ======== v101: input lists ignore every TRAINING MENU
IDREC5:
    mov.l ir101_A32,r1
    mov.b @r1,r0
    tst r0,r0
    bt ir101_go
    rts                     ; a menu is open
    nop
ir101_go:
    mov.l ir101_F,r0
    jmp @r0
    nop
    .align 4
ir101_A32: .long 0x8CE56A32
ir101_F:   .long IDREC4
'''
pay.SRC.append(SRC)

def build(o):
    o, labels = v100.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 18, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    v70.pconst(o, L, 'w3_IDR', L['IDREC4'], L['IDREC5'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
