"""
SF3 3rd Strike DC - v143 = v142 + the round timer is always infinite in TRAINING.

User 2026-12-15: the time can run out in TRAINING (screenshot showed 98).
Timer: round init 0x8CB3E8D0 reads the time limit byte 0x8CE18121 + 0x200 * [0x8CE56A1D] (= byte 17 of the mode's settings
block); 0xFF -> infinite: 0x8CE59FF2 = 1 (per-frame 0x8CB3E970 then draws the infinity sign and never counts), time 0x8CE50F29
= 0xFF. Power-on sets 0xFF in the TRAINING blocks (0x8CE18931 / 0x8CE18B31), but a Deecy dump (rec110) already held 60 there
and HW showed 99, so the byte gets overwritten somewhere (not found; config load / save do not touch it).
- TINF in front of RPL (v142) on the 4 tick pools: in TRAINING (mode 0x8CE569F4 = 3), when 0x8CE59FF2 != 1: 0x8CE59FF2 = 1,
  0x8CE50F29 = 0xFF (what the round init does for an infinite limit). Works whatever the block holds; VERSUS / ARCADE unchanged.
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
import make_patch_v142 as v142
import pay

VERSION = 143
BASE = base.BASE

SRC = r'''
; ======== v143: infinite time in TRAINING
TINF:
    sts.l pr,@-r15
    mov.l t143_F,r0
    jsr @r0                 ; RPL -> SWG -> HPD -> ... -> the tick
    nop
    mov.l t143_MODE,r1
    mov.b @r1,r1
    mov #3,r2
    cmp/eq r2,r1
    bf t143_r
    mov.l t143_FF2,r1
    mov.b @r1,r2
    mov #1,r3
    cmp/eq r3,r2
    bt t143_r
    mov.b r3,@r1
    mov.l t143_F29,r1
    mov #-1,r2
    mov.b r2,@r1
t143_r:
    lds.l @r15+,pr
    rts
    nop
    .align 4
t143_F:    .long RPL
t143_MODE: .long 0x8CE569F4
t143_FF2:  .long 0x8CE59FF2
t143_F29:  .long 0x8CE50F29
'''
pay.SRC.append(SRC)

def build(o):
    o, labels = v142.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p in v49.POOLS: put32(p, L['RPL'], L['TINF'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
