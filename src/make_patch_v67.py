"""
SF3 3rd Strike DC - v67 = v66 + the pause of ARCADE / VERSUS works like the one of TRAINING (v58).

Before: START -> "PRESS A BUTTON TO PAUSE MENU" -> A -> menu; CONTINUE and B went back to that text, only START there ended the
pause; START in the menu did nothing. Now in every mode:
  START           opens the menu at once
  CONTINUE, B, START   close it and the fight goes on (after the attack buttons are released, so no stray attack)
  X               hides / shows the menu (to look at the picture); while it is hidden any attack button only shows it again
                  and START closes the pause (TRAINING: START did nothing while hidden)
VPAUSE = entry 1 of the pause sub-screen table 0x8CCB9734 (was 0x8CB20A22): @10 = 0 -> menu, 4 = new: waits for the release.
PWRAP2 = the same rule for TRAINING in front of PWRAP (v58).
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v66 as v66
import pay

VERSION = 67
BASE = base.BASE
CFGFLAG = 0x8CB93E00                    # v25
PWRAP = 0x8CD6F578                      # v58
SRC = r'''
; ======== v67: VPAUSE(r4 = menu task object), paused frame of ARCADE / VERSUS
VPAUSE:
    mov.b @(10,r4),r0
    tst r0,r0
    bt vp_open
    cmp/eq #4,r0
    bt vp_wait
    cmp/eq #2,r0
    bf vp_org
    mov.l r14,@-r15
    sts.l pr,@-r15
    bsr HIDDEN
    mov r4,r14
    tst r0,r0
    bf/s vp_out
    mov #0,r0
    mov.l vp_ORG,r1
    jsr @r1
    mov r14,r4
    mov.b @(10,r14),r0
    cmp/eq #2,r0
    bt vp_x
    tst r0,r0
    bf vp_out
    mov.b @(9,r14),r0       ; 1 = still this screen: CONTINUE / B / START
    cmp/eq #1,r0
    bf vp_out
    mov #4,r0
    bra vp_out
    mov.b r0,@(10,r14)
vp_x:
    mov.l vp_A04,r1
    mov.w @r1,r0
    cmp/eq #16,r0
    bf vp_out
    mov.l vp_A32,r1
    mov.b @r1,r0
    xor #1,r0
    mov.b r0,@r1
vp_out:
    lds.l @r15+,pr
    rts
    mov.l @r15+,r14
vp_open:
    mov.l vp_89D,r1
    mov.b r0,@r1            ; cursor on CONTINUE
    mov #1,r0
    mov.b r0,@(10,r4)
vp_org:
    mov.l vp_ORG,r1
    jmp @r1
    nop
vp_wait:
    mov.l vp_8AE,r1
    mov.b @r1,r0
    extu.b r0,r0
    shll2 r0
    mov.l vp_PAD,r1
    mov.w @(r0,r1),r2
    mov.w vp_3F0,r3
    tst r3,r2
    bf/s vp_r
    mov #0,r0
    mov.b r0,@(10,r4)
    mov.l vp_036,r1         ; "close the pause" for the pause task 0x8CB1937C
    mov #1,r0
    mov.b r0,@r1
vp_r:
    rts
    nop

; HIDDEN: the menu is hidden (0x8CE56A32 = 0): r0 = 1 = nothing more to do in this frame. START goes through (closes the pause)
HIDDEN:
    mov.l vp_A32,r1
    mov.b @r1,r0
    tst r0,r0
    bf hd_0
    mov.l vp_8AE,r2
    mov.b @r2,r0
    extu.b r0,r0
    shll r0
    mov.l vp_A24,r2
    mov.w @(r0,r2),r3
    not r3,r3
    mov.l vp_A20,r2
    mov.w @(r0,r2),r2
    and r2,r3
    mov.w vp_3F0,r2
    tst r2,r3
    bf hd_show
    mov.w vp_400,r2
    tst r2,r3
    bt/s hd_r
    mov #1,r0
    mov.b r0,@r1            ; START: handled by the menu as if it was visible
    rts
    mov #0,r0
hd_r:
    rts
    nop
hd_show:
    mov #1,r0
    rts
    mov.b r0,@r1
hd_0:
    rts
    mov #0,r0

; PWRAP2: TRAINING, same rule in front of PWRAP
PWRAP2:
    mov.l vp_CFG,r1
    mov.l @r1,r0
    tst r0,r0
    bf pw2_go
    mov.b @(10,r4),r0
    cmp/eq #2,r0
    bf pw2_go
    sts.l pr,@-r15
    bsr HIDDEN
    nop
    lds.l @r15+,pr
    tst r0,r0
    bt pw2_go
    rts
    mov #0,r0
pw2_go:
    mov.l vp_PWR,r1
    jmp @r1
    nop
vp_3F0: .word 0x03F0
vp_400: .word 0x0400
    .align 4
vp_ORG: .long 0x8CB20A22
vp_A04: .long 0x8CE56A04
vp_A20: .long 0x8CE56A20
vp_A24: .long 0x8CE56A24
vp_A32: .long 0x8CE56A32
vp_89D: .long 0x8CE5689D
vp_8AE: .long 0x8CE568AE
vp_PAD: .long 0x8CE4FDF8
vp_036: .long 0x8CE55036
vp_CFG: .long 0x%08X
vp_PWR: .long 0x%08X
''' % (CFGFLAG, PWRAP)
pay.SRC.append(SRC)

def same_payload(labels, L):
    for k, v in labels.items():
        if 0x8CED0000 <= v < 0x8CEE0000: assert L[k] == v, 'payload label %s moved' % k

def build(o):
    o, labels = v66.build(o)
    assert labels.get('PWRAP', PWRAP) == PWRAP and labels.get('CFGFLAG', CFGFLAG) == CFGFLAG
    prev = o
    o, L = pay.install(o, {k: v for k, v in labels.items() if not 0x8CED0000 <= v < 0x8CEE0000})
    same_payload(labels, L)
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CCB9734 + 4, 0x8CB20A22, L['VPAUSE'])
    put32(0x8CB22824, PWRAP, L['PWRAP2'])
    # menu input: START = B = CONTINUE
    put16(0x8CB20B46, 0x3010, 0x2018)           # cmp/eq r1,r0 -> tst r1,r0
    put16(0x8CB20B48, struct.unpack_from('<H', o, 0x8CB20B48 - BASE)[0], struct.unpack_from('<H', o, 0x8CB20B48 - BASE)[0] + 0x200)  # bt/s -> bf/s
    put16(0x8CB20BF0, 0x0100, 0x0500)
    # the closing sound comes from the menu already
    put16(0x8CB1965E, 0x410B, 0x0009)
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
