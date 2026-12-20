"""
SF3 3rd Strike DC - v122 = v121 + FREEZE FRAME ends at the moment LK + MP + HK + START are pressed together.

User 2026-12-13: the combo that ends the freeze only works when START is released (v92: state 2 = frozen until every
button of both pads is released, so nothing comes out as an attack).
- FZT5 in front of FZT4 (constant rx_F of RSTX): in TRAINING while frozen (HC+4 == 1), START held + (MAPX(p) & COMBO) ==
  COMBO on a pad (the v92 test) -> at once: HC+4 = 0, F1A 0x8CE50F1A = 0 (the game runs in this same tick), and the v97 menu
  mask MM (HC+20 / +21) is set for both pads: MAPM gives the characters no input until that pad's buttons are all released
  (MMT clears it), so the combo is not an attack. START is already marked done by PRS6 while frozen (no menu / TAP).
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
import make_patch_v92 as v92
import make_patch_v121 as v121
import pay

VERSION = 122
BASE = base.BASE

SRC = r'''
; ======== v122: freeze ends on the combo press
FZT5:
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l r8,@-r15
    mov.l f122_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf f122_go
    mov.l f122_HC,r1
    mov.b @(4,r1),r0
    cmp/eq #1,r0
    bf f122_go              ; not frozen (or already resuming)
    mov #0,r8
f122_p:
    mov.l f122_PAD,r1
    mov r8,r0
    shll2 r0
    mov.w @(r0,r1),r0
    mov.w f122_400,r1
    tst r1,r0
    bt f122_n
    mov.l f122_MAP,r0
    jsr @r0
    mov r8,r4
    mov.w f122_CMB,r1
    and r1,r0
    cmp/eq r1,r0
    bt f122_res
f122_n:
    add #1,r8
    mov r8,r0
    cmp/eq #2,r0
    bf f122_p
    bra f122_go
    nop
f122_res:
    mov.l f122_HC,r1
    mov #0,r0
    mov.b r0,@(4,r1)        ; not frozen
    add #20,r1
    mov #1,r0
    mov.b r0,@r1
    mov.b r0,@(1,r1)        ; MM: no input until the buttons are released (v97 mask)
    mov.l f122_F1A,r1
    mov #0,r0
    mov.b r0,@r1
f122_go:
    mov.l @r15+,r8
    mov.l @r15+,r4
    lds.l @r15+,pr
    mov.l f122_F,r0
    jmp @r0
    nop
f122_400: .word 0x0400
f122_CMB: .word 0x%(CMB)04X
    .align 4
f122_MODE: .long 0x8CE569F4
f122_HC:   .long 0x%(HC)08X
f122_PAD:  .long 0x8CE4FDF8
f122_MAP:  .long MAPX
f122_F1A:  .long 0x8CE50F1A
f122_F:    .long FZT4
''' % dict(CMB=v92.COMBO, HC=v83.HC)
pay.SRC.append(SRC)

def build(o):
    o, labels = v121.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 27, n
    ok = set(pay.OK)
    v70.pconst(o, L, 'rx_F', L['FZT4'], L['FZT5'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
