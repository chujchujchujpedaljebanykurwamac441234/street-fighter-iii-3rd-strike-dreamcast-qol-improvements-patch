"""
SF3 3rd Strike DC - v148 = v147 + the S.A. gauge on screen keeps updating after TRAINING MENU -> FREE PRACTICE.

User 2026-12-16 (Deecy state dumps/gbug.bin): RECORDING, then FREE PRACTICE -> the bar never charges (also seen after a START
switch). The gauge VALUE does grow; the HUD stopped: the screen transition 0x8CB25BB8 (fade) sets 0x8CE5514A = 1 (HUD frozen)
and F33 0x8CE50F33 = 1; the round init 0x8CB2A87C clears them, but the TRAINING MENU restart into FREE PRACTICE never runs
it (RECORDING / REPLAY do), so 0x8CB3F9E6 kept skipping the HUD update (0x8CB409C2: S.A. gauge) for good.
- HFIX in front of GKEEP (v145) on the 4 tick pools: after the chain, in TRAINING (mode 3), during a running fight tick
  (task 0x8CE17868 @8 10 / @9 1) with no fade going on (0x8CE5509C = 0): 514A = 0, F33 = 0 (as the round init).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v49 as v49
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v147 as v147
import pay

VERSION = 148
BASE = base.BASE

SRC = r'''
; ======== v148: no HUD freeze left over from a TRAINING MENU restart
HFIX:
    sts.l pr,@-r15
    mov.l f148_F,r0
    jsr @r0                 ; GKEEP -> GFUL -> ... -> the tick
    nop
    mov.l r0,@-r15
    mov.l f148_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf f148_r
    mov.l f148_TASK,r1
    mov.b @(8,r1),r0
    cmp/eq #10,r0
    bf f148_r
    mov.b @(9,r1),r0
    cmp/eq #1,r0
    bf f148_r
    mov.l f148_FADE,r1
    mov.b @r1,r0
    tst r0,r0
    bf f148_r
    mov #0,r0
    mov.l f148_HUD,r1
    mov.b r0,@r1
    mov.l f148_F33,r1
    mov.b r0,@r1
f148_r:
    mov.l @r15+,r0
    lds.l @r15+,pr
    rts
    nop
    .align 4
f148_F:    .long GKEEP
f148_MODE: .long 0x8CE569F4
f148_TASK: .long 0x8CE17868
f148_FADE: .long 0x8CE5509C
f148_HUD:  .long 0x8CE5514A
f148_F33:  .long 0x8CE50F33
'''
pay.SRC.append(SRC)

def build(o):
    o, labels = v147.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p in v49.POOLS: put32(p, L['GKEEP'], L['HFIX'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
