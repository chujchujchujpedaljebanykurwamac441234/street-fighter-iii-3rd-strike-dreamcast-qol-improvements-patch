"""
SF3 3rd Strike DC - v145 = v144 + a START switch of the active character keeps both S.A. gauges.

User 2026-12-15: switching the active character in FREE PRACTICE must not empty the gauges.
Cause: the switch (v98 SWT) re-applies the dummy settings (v134 SWG -> 0x8CB51D08); their S.A.GAUGE part in 0x8CB78328 re-inits
the gauges like a round start (NORMAL: reset 0x8CB9FDDC = empty; MAX START: full).
- GKEEP in front of GFUL (v144) on the 4 tick pools, after the chain, in TRAINING (mode 3) only:
  every tick of a running training fight (task 0x8CE17868 @8 10 / @9 1) the two gauge structs (0x8CEB2234, 2 x 0x2C bytes)
  are copied to KG+0x10; when the trainee 0x8CE50F62 differs from the one of the previous fight tick (= a switch; menus,
  CHARACTER CHANGE and training entry are not fight ticks), the copy (the gauges just before the switch) is written back at the
  end of this and the next 2 ticks (the re-init may come a tick later) and the stock redraw flags 0x8CE5523C[p] |= 1.
  KG = VAR+0x1F00: +0 pending ticks, +1 trainee + 1 of the last fight tick (0 = none).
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
import make_patch_v144 as v144
import pay

VERSION = 145
BASE = base.BASE
KG = pay.VAR + 0x1F00
assert KG + 0x10 + 0x58 <= pay.VAR + 0x2000

SRC = r'''
; ======== v145: START switch keeps the S.A. gauges
GKEEP:
    sts.l pr,@-r15
    mov.l r0,@-r15
    mov.l k145_F,r0
    jsr @r0                 ; GFUL -> TINF -> ... -> the tick
    nop
    mov.l r0,@r15           ; keep the tick's result
    mov.l k145_KG,r4
    mov.l k145_MODE,r1
    mov.b @r1,r1
    mov #3,r2
    cmp/eq r2,r1
    bt k145_tr
    mov #0,r0
    mov.b r0,@r4            ; not TRAINING: nothing pending, no last fight tick
    bra k145_r
    mov.b r0,@(1,r4)
k145_tr:
    mov.b @r4,r0
    tst r0,r0
    bt k145_np
    add #-1,r0              ; pending: write the copy back
    bsr k145_rest
    mov.b r0,@r4
    bra k145_last
    nop
k145_np:
    mov.l k145_TASK,r1
    mov.b @(8,r1),r0
    cmp/eq #10,r0
    bf k145_nf
    mov.b @(9,r1),r0
    cmp/eq #1,r0
    bf k145_nf
    mov.l k145_F62,r1       ; running fight tick
    mov.b @r1,r2
    add #1,r2
    extu.b r2,r2
    mov.b @(1,r4),r0
    extu.b r0,r0
    tst r0,r0
    bt k145_save
    cmp/eq r0,r2
    bt k145_save
    mov #2,r0               ; switch: back now and on the next 2 ticks
    mov.b r0,@r4
    bsr k145_rest
    nop
    bra k145_last
    nop
k145_save:
    mov.l k145_G,r5         ; gauges -> copy
    mov r4,r6
    add #16,r6
    mov #22,r7
k145_sl:
    mov.l @r5+,r1
    mov.l r1,@r6
    dt r7
    bf/s k145_sl
    add #4,r6
k145_last:
    mov.l k145_F62,r1
    mov.b @r1,r0
    add #1,r0
    bra k145_r
    mov.b r0,@(1,r4)
k145_nf:
    mov #0,r0               ; no fight tick (menu, select, entry): no last trainee
    mov.b r0,@(1,r4)
k145_r:
    mov.l @r15+,r0
    lds.l @r15+,pr
    rts
    nop
k145_rest:                  ; copy -> gauges, redraw flags; r4 = KG (kept), r0 kept
    mov r4,r5
    add #16,r5
    mov.l k145_G,r6
    mov #22,r7
k145_rl:
    mov.l @r5+,r1
    mov.l r1,@r6
    dt r7
    bf/s k145_rl
    add #4,r6
    mov.l k145_FL,r5
    mov.b @r5,r1
    mov #1,r2
    or r2,r1
    mov.b r1,@r5
    mov.b @(1,r5),r0
    or #1,r0
    rts
    mov.b r0,@(1,r5)
    .align 4
k145_F:    .long GFUL
k145_KG:   .long 0x%(KG)08X
k145_MODE: .long 0x8CE569F4
k145_TASK: .long 0x8CE17868
k145_F62:  .long 0x8CE50F62
k145_G:    .long 0x8CEB2234
k145_FL:   .long 0x8CE5523C
''' % dict(KG=KG)
pay.SRC.append(SRC)

def build(o):
    o, labels = v144.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p in v49.POOLS: put32(p, L['GFUL'], L['GKEEP'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
