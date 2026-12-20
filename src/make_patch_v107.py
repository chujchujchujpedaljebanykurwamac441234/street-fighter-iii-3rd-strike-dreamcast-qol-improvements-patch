"""
SF3 3rd Strike DC - v107 = v106 + the character-select line "HOLD START: BUTTON CONFIG" (v100) is not shown in the attract demo.

User 2026-12-12: the line also showed on the character select of the demo that runs when nothing is pressed on the title screen.
Deecy RAM saves of the demo (2026-12-12): the demo runs as mode 0 (ARCADE) but in scene 0x8CE54F8E = 1 (attract); a real game
is scene 2.
- SELT2 on the select scene pool 0x8CB19E54 in front of SELT: scene != 2 -> SELW only (BUTTON CONFIG code, no line).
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
import make_patch_v106 as v106
import pay

VERSION = 107
BASE = base.BASE

SRC = r'''
; ======== v107: no select line in the demo
SELT2:
    mov.l se107_SCN,r1
    mov.b @r1,r0
    cmp/eq #2,r0
    bt se107_line
    mov.l se107_W,r0
    jmp @r0                 ; attract demo: SELW only
    nop
se107_line:
    mov.l se107_F,r0
    jmp @r0
    nop
    .align 4
se107_SCN: .long 0x8CE54F8E
se107_W:   .long 0x%(SELW)08X
se107_F:   .long SELT
''' % dict(SELW=v100.SELW)
pay.SRC.append(SRC)

def build(o):
    o, labels = v106.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 19, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB19E54, L['SELT'], L['SELT2'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
