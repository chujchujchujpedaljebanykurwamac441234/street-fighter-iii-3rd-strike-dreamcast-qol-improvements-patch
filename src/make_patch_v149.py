"""
SF3 3rd Strike DC - v149 = v148 + no gauge flash on a START switch.

User 2026-12-16: since v145 the gauges keep their value over a START switch in FREE PRACTICE, but the bar briefly jumps to
full or empty on screen.
Cause: the switch re-applies the dummy settings (0x8CB78328 / its twin near 0x8CB788E0, during the fight tick); their
S.A. GAUGE part sets the gauge (MAX START 0x8CBA19EA + HUD 0x8CB41284, NORMAL reset 0x8CB9FDDC + HUD 0x8CB410A8); v145 only
put the value back after the tick.
- The 8 literal-pool constants of those calls (each used once) -> thunks that skip the call (rts) during a switch: TRAINING
  (mode 3), and either v145 KG+0 != 0 (its 2 ticks after a detected switch; the settings run a tick or two after F62
  changed) or KG+1 != 0 (the previous tick was a fight tick) and trainee F62 + 1 != KG+1. Menu restarts (KG+1 = 0),
  position reset / restart (trainee unchanged) and round starts still apply S.A. GAUGE as before.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v145 as v145
import make_patch_v148 as v148
import pay

VERSION = 149
BASE = base.BASE
POOLS = [(0x8CB7852C, 0x8CBA19EA, 'GSKA'), (0x8CB78530, 0x8CB41284, 'GSKB'), (0x8CB78638, 0x8CB9FDDC, 'GSKC'),
         (0x8CB7863C, 0x8CB410A8, 'GSKD'), (0x8CB789FC, 0x8CBA19EA, 'GSKA'), (0x8CB78A00, 0x8CB41284, 'GSKB'),
         (0x8CB78A04, 0x8CB9FDDC, 'GSKC'), (0x8CB78A08, 0x8CB410A8, 'GSKD')]

SRC = r'''
; ======== v149: START switch does not touch the gauges
GSKA:
    mov.l s149_A,r1
    bra s149_chk
    nop
GSKB:
    mov.l s149_B,r1
    bra s149_chk
    nop
GSKC:
    mov.l s149_C,r1
    bra s149_chk
    nop
GSKD:
    mov.l s149_D,r1
s149_chk:                   ; r1 = the original call, r4.. untouched
    mov.l s149_MODE,r2
    mov.b @r2,r0
    cmp/eq #3,r0
    bf s149_go
    mov.l s149_KG,r2
    mov.b @r2,r0            ; v145: ticks right after a switch
    tst r0,r0
    bf s149_skip
    mov.b @(1,r2),r0
    extu.b r0,r0
    tst r0,r0
    bt s149_go              ; no fight tick before: menu / round start
    mov r0,r3
    mov.l s149_F62,r2
    mov.b @r2,r0
    add #1,r0
    extu.b r0,r0
    cmp/eq r3,r0
    bt s149_go              ; same trainee: restart / reset
s149_skip:
    rts                     ; START switch: keep the gauge as it is
    mov #0,r0
s149_go:
    jmp @r1
    nop
    .align 4
s149_A:    .long 0x8CBA19EA
s149_B:    .long 0x8CB41284
s149_C:    .long 0x8CB9FDDC
s149_D:    .long 0x8CB410A8
s149_MODE: .long 0x8CE569F4
s149_KG:   .long 0x%(KG)08X
s149_F62:  .long 0x8CE50F62
''' % dict(KG=v145.KG)
pay.SRC.append(SRC)

def build(o):
    o, labels = v148.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p, old, new in POOLS: put32(p, old, L[new])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
