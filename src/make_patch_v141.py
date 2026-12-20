"""
SF3 3rd Strike DC - v141 = v140 + the button config loaded from the VMU is used in TRAINING at once.

User 2026-12-15: entering TRAINING the buttons are wrong although BUTTON CONFIG shows them right; opening and leaving
BUTTON CONFIG fixes them.
Cause: the battle mapper reads the config of block 0x8CE18110 + 0x200 * [0x8CE56A1D] (A1D = 1 normally, 4 in TRAINING, 5 ...).
The config save 0x8CB2670C writes block 1 and copies its 16 button bytes to the mode mirrors 0x8CE18910 (block 4) and
0x8CE18B10 (block 5). The VMU load (verify 0x8CB28A4A on pools 0x8CB148E0 / 0x8CB153D4, wrapped by v44 KLOAD / v69 XLOAD)
fills only the block of the current A1D -> after power-on the TRAINING block keeps the default buttons until a config
screen saves (the BUTTON CONFIG screens load block 1 into the runtime config and save it back = mirrors fixed).
- MIRW in front of XLOAD on both load pools: r4 = the loaded block; when the file is good (r0 = 0) its bytes 0..15 (both
  pads: 6 slots, vibrate, LT/ANALOG byte) are copied to blocks 4 and 5, as the game's own save does.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v44 as v44
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v140 as v140
import pay

VERSION = 141
BASE = base.BASE

SRC = r'''
; ======== v141: VMU-loaded buttons copied to the mode mirrors
MIRW:                       ; r4 = loaded config block; r0 = 0: file good
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l m141_F,r0
    jsr @r0
    nop
    mov.l @r15+,r4
    tst r0,r0
    bf m141_r
    mov.l m141_B4,r5
    mov.l m141_B5,r6
    mov #16,r7
m141_l:
    mov.b @r4+,r1
    mov.b r1,@r5
    mov.b r1,@r6
    add #1,r5
    dt r7
    bf/s m141_l
    add #1,r6
    mov #0,r0
m141_r:
    lds.l @r15+,pr
    rts
    nop
    .align 4
m141_F:  .long XLOAD
m141_B4: .long 0x8CE18910
m141_B5: .long 0x8CE18B10
'''
pay.SRC.append(SRC)

def build(o):
    o, labels = v140.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p in v44.LOAD_POOLS: put32(p, L['XLOAD'], L['MIRW'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
