"""
SF3 3rd Strike DC - v87 = v86 + no flash of the old pause window when START opens the TRAINING MENU.

User report 2026-12-12 (v86 on the console): the frame of the old pause pop-up is visible for one frame before the TRAINING
MENU appears. Cause: when the training task starts the pause (0x8CB227B8, state 1 -> 2) it creates the pop-up window object
0x86 (0x8CB653A8(0x86, 9, -1, -1, 0xC004) at 0x8CB227FC) before anything else; v79 then skips the pop-up (no items, straight
to the TRAINING MENU), but the window object already exists and is drawn while the game goes over to the menu (~10 frames
of task 11 in the sim, the fade hides most of it).
WINW (constant 0x8CB22878 of that call, used only there): in TRAINING (mode 0x8CE569F4 == 3, where v79 always skips the
pop-up) the window object is not created. PARRYING TRAINING, VERSUS and ARCADE are unchanged.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v86 as v86
import pay

VERSION = 87
BASE = base.BASE
POOL = 0x8CB22878           # constant of the window call at 0x8CB227F8 / 0x8CB227FC (no other user)

SRC = r'''
; ======== v87: TRAINING: no pause window object (v79 goes straight to the TRAINING MENU)
WINW:
    mov.l w7_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bt w7_skip
    mov.l w7_F,r0
    jmp @r0
    nop
w7_skip:
    rts
    mov #0,r0
    .align 4
w7_MODE: .long 0x8CE569F4
w7_F:    .long 0x8CB653A8
'''
pay.SRC.append(SRC)

def build(o):
    o, labels = v86.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 9, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(POOL, 0x8CB653A8, L['WINW'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
