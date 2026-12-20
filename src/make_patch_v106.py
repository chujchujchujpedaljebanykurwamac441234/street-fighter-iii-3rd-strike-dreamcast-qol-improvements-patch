"""
SF3 3rd Strike DC - v106 = v105 + TRAINING in the main menu no longer shows a few frames of the NORMAL / PARRYING screen.

User 2026-12-12: choosing TRAINING still shows the training-mode screen for a few frames before the character select.
v93 (TRSK) let the screen's state 0 (0x8CB1C434) build its objects (banner kind 111 via 0x8CB62E2C, object 0x8CB52C4C, the 3
labels via 0x8CB64238) and confirmed one frame later; they stayed visible until the scene change.
- TRSK2 in place of TRSK (sub-screen table 0x8CCB969C entry 4): in state 0 with TRP set it runs only the parts of the setup that
  matter: 0x8CB1C3A6 (old menu objects away, @10 = 1) and the two DIRECTION rule copies (0x8CE17ED0 + 72 -> + 0x120 / + 0x168,
  72 bytes, by 0x8CC52098), then TRSK's confirm path in the same frame (mode 3, trainee, character select). No object of the
  training-mode screen is created.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v93 as v93
import make_patch_v105 as v105
import pay

VERSION = 106
BASE = base.BASE

SRC = r'''
; ======== v106: TRAINING without the training-mode screen
TRSK2:
    mov.b @(10,r4),r0
    tst r0,r0
    bf ts106_go             ; not state 0: TRSK as before
    mov.l ts106_TRP,r1
    mov.b @r1,r0
    tst r0,r0
    bt ts106_go             ; screen reached another way
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l ts106_PRE,r0
    jsr @r0                 ; 0x8CB1C3A6: old objects away, @10 = 1
    nop
    mov.l ts106_DIR,r2
    mov r2,r1
    mov.w ts106_120,r3
    add r3,r1
    add #72,r2
    mov.l ts106_CPY,r3
    jsr @r3
    mov #72,r0
    mov.l ts106_DIR,r2
    mov r2,r1
    mov.w ts106_168,r3
    add r3,r1
    add #72,r2
    mov.l ts106_CPY,r3
    jsr @r3
    mov #72,r0
    mov.l @r15+,r4
    lds.l @r15+,pr
ts106_go:
    mov.l ts106_F,r0
    jmp @r0                 ; TRSK: @10 != 0 and TRP set -> the confirm code
    nop
ts106_120: .word 0x0120
ts106_168: .word 0x0168
    .align 4
ts106_TRP: .long 0x%(TRP)08X
ts106_PRE: .long 0x8CB1C3A6
ts106_DIR: .long 0x8CE17ED0
ts106_CPY: .long 0x8CC52098
ts106_F:   .long TRSK
''' % dict(TRP=v93.TRP)
pay.SRC.append(SRC)

def build(o):
    o, labels = v105.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 19, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(v93.SUB4, L['TRSK'], L['TRSK2'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
