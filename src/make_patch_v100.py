"""
SF3 3rd Strike DC - v100 = v99 + a line at the bottom of the CHARACTER SELECT: "HOLD START: BUTTON CONFIG".

User 2026-12-12: on the character select of every mode, a line should say that holding START opens the button config.
Holding START there opens BUTTON CONFIG since v37 / v40 (SELW on the select scene pool 0x8CB19E54) in ARCADE, VERSUS and
TRAINING (mode 0x8CE569F4 = 0 / 1 / 3) - the line is shown in those modes, while the config screen is not open
(SELW state 0x8CB93F38 +0 = 0).
- SELT on the pool 0x8CB19E54 in front of SELW: SELW, then the line (debug text 0x8CB3635E, row ROW, colour 25, centred).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v99 as v99
import pay

VERSION = 100
BASE = base.BASE
TXT = 'HOLD START: BUTTON CONFIG'
ROW = 1
SELW = 0x8CB9201C

SRC = r'''
; ======== v100: character select line
SELT:
    sts.l pr,@-r15
    mov.l se100_F,r0
    jsr @r0
    nop
    mov.l r0,@-r15
    mov.l se100_ST,r1
    mov.b @r1,r0
    tst r0,r0
    bf se100_r              ; BUTTON CONFIG is open
    mov.l se100_MODE,r1
    mov.b @r1,r0
    cmp/eq #2,r0
    bt se100_r
    mov #3,r1
    cmp/hi r1,r0
    bt se100_r              ; only modes 0, 1, 3
    mov #%(X)d,r4
    mov #%(ROW)d,r5
    mov #25,r6
    mova se100_T,r0
    mov r0,r7
    mov.l se100_TXT,r0
    jsr @r0
    nop
se100_r:
    mov.l @r15+,r0
    lds.l @r15+,pr
    rts
    nop
    .align 4
se100_F:    .long 0x%(SELW)08X
se100_ST:   .long 0x8CB93F38
se100_MODE: .long 0x8CE569F4
se100_TXT:  .long 0x8CB3635E
se100_T:    .ascii "%(TXT)s"
    .byte 0
    .align 4
''' % dict(SELW=SELW, X=(48 - len(TXT)) // 2, ROW=ROW, TXT=TXT)
pay.SRC.append(SRC)

def build(o):
    o, labels = v99.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 18, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB19E54, SELW, L['SELT'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
