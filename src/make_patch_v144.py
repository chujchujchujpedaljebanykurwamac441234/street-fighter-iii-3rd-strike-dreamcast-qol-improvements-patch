"""
SF3 3rd Strike DC - v144 = v143 + TRAINING OPTION S.A.GAUGE INFINITY = the gauge is always full.

User 2026-12-15: INFINITY only refills the gauge (slowly, ~4 s from empty); it should always be full and never run out.
Gauge structs 0x8CEB2234 + 0x2C * p: +26 value in the current bar, +32 maximum stocks, +34 stocks (MAX START = stocks max,
value 0). Stock changes set the redraw flag 0x8CE5523C[p] |= 1 (gain fn 0x8CBB1364).
- GFUL in front of TINF (v143) on the 4 tick pools: after the tick, in TRAINING (mode 3) with S.A.GAUGE = INFINITY (fight
  copy 0x8CE1CD70 = 2), for both players with stocks < maximum: stocks = maximum, value = 0, redraw flag set. A super art
  used is paid for and the stock is back on the next frame.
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
import make_patch_v143 as v143
import pay

VERSION = 144
BASE = base.BASE

SRC = r'''
; ======== v144: INFINITY = always full
GFUL:
    sts.l pr,@-r15
    mov.l g144_F,r0
    jsr @r0                 ; TINF -> RPL -> ... -> the tick
    nop
    mov.l g144_MODE,r1
    mov.b @r1,r1
    mov #3,r2
    cmp/eq r2,r1
    bf g144_r
    mov.l g144_OPT,r1
    mov.b @r1,r1
    mov #2,r2
    cmp/eq r2,r1
    bf g144_r
    mov.l g144_G,r4         ; gauge struct of player 0
    mov.l g144_FL,r5        ; redraw flags
    mov #2,r7
g144_p:
    mov r4,r1
    add #32,r1
    mov.w @r1+,r2           ; +32 maximum stocks
    mov.w @r1,r3            ; +34 stocks
    cmp/ge r2,r3
    bt g144_n
    mov.w r2,@r1
    mov #0,r3
    mov r4,r1
    add #26,r1
    mov.w r3,@r1
    mov.b @r5,r3
    mov #1,r1
    or r1,r3
    mov.b r3,@r5
g144_n:
    add #44,r4
    dt r7
    bf/s g144_p
    add #1,r5
g144_r:
    lds.l @r15+,pr
    rts
    nop
    .align 4
g144_F:    .long TINF
g144_MODE: .long 0x8CE569F4
g144_OPT:  .long 0x8CE1CD70
g144_G:    .long 0x8CEB2234
g144_FL:   .long 0x8CE5523C
'''
pay.SRC.append(SRC)

def build(o):
    o, labels = v143.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p in v49.POOLS: put32(p, L['TINF'], L['GFUL'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
