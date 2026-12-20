"""
SF3 3rd Strike DC - v79 = v78 + START in the TRAINING fight opens the TRAINING MENU at once.

User 2026-12-12: the pause items (CONTINUE / BUTTON CONFIG. / TRAINING MENU / EXIT) are not needed in TRAINING, the TRAINING
MENU has everything (BUTTON CONFIG., CHARACTER CHANGE, EXIT, ...). Other modes (VERSUS, ARCADE, PARRYING TRAINING) unchanged.
START opens the pause with @10 = 1 (create the items, v58). PWRAP3 (constant of the v58 call at 0x8CB2281A, in front of PWRAP2 of v67):
in mode 3, while BUTTON CONFIG. is not running, state 1 returns 2 at once = what the pause function does for the TRAINING
MENU item (0x8CB22BC4: pause cursor 0x8CE5689D = 0, return 2). No items are created. START + direction = position reset
(v65) as before. Leaving the TRAINING MENU (B / START / NORMAL MODE ...) restarts the round as the game always did.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v58 as v58
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v78 as v78
import pay

VERSION = 79
BASE = base.BASE
CALL = 0x8CB2281A + 10          # constant of the v58 call (mov.l / jsr / mov / bra / nop / .long PWRAP)

SRC = r'''
; ======== v79: TRAINING: START -> TRAINING MENU
PWRAP3:
    mov.l p3_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf p3_go                ; not TRAINING
    mov.l p3_CFG,r1
    mov.l @r1,r0
    tst r0,r0
    bf p3_go                ; BUTTON CONFIG. of the pause is running
    mov.b @(10,r4),r0
    cmp/eq #1,r0
    bf p3_go                ; not the first frame of the pause
    mov.l p3_89D,r1
    mov #0,r0
    mov.b r0,@r1            ; pause cursor = CONTINUE (as the TRAINING MENU item does)
    rts
    mov #2,r0               ; -> TRAINING MENU
p3_go:
    mov.l p3_PW,r0
    jmp @r0
    nop
    .align 4
p3_MODE: .long 0x8CE569F4
p3_CFG:  .long 0x%08X
p3_89D:  .long 0x8CE5689D
p3_PW:   .long PWRAP2
''' % v58.CFGFLAG
pay.SRC.append(SRC)

def build(o):
    o, labels = v78.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 8, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(CALL, L['PWRAP2'], L['PWRAP3'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
