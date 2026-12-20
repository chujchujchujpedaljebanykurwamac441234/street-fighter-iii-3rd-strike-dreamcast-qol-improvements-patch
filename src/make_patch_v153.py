"""
SF3 3rd Strike DC - v153 = v152 + the early-render FIT gate (v24) also right on a VGA picture (525 lines).

User 2026-12-16 (VGA, v152): Ken's super art 1 slows the game down, like v11 did before the FIT gate.
FIT (v24, 0x8CC3448C) starts a render right at the TA end only if  line + render ticks * 5/256 + 12 < vblank-in line;
5/256 = lines per TMU tick of a 240p line (63.6 us, ~50 ticks). A VGA line lasts half as long (31.8 us, 525 lines), so on
VGA the render time was counted at half its real length -> heavy frames (supers) started early, missed the vblank and lost
a frame. FIT2 (payload; FIT's first bytes jump there): same test, but the estimate (incl. the 12-line margin) is doubled
when SPG_LOAD (0xA05F80D8) counts more than 300 lines per frame. 240p (263 lines): unchanged.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v152 as v152
import pay

VERSION = 153
BASE = base.BASE
FIT = 0x8CC3448C

SRC = r'''
; ======== v153: FIT gate in real time on any line rate
FIT2:
    mov.l f153_SPG,r2
    mov.l @r2,r2
    mov.w f153_3FF,r3
    and r3,r2               ; current line
    mov.l f153_RT,r0
    mov.l @r0,r0
    mov r0,r1
    shll2 r0
    add r1,r0
    shlr8 r0                ; last render time in 240p lines
    add #12,r0
    mov.l f153_LOAD,r1
    mov.l @r1,r1
    shlr16 r1
    and r3,r1               ; lines per frame - 1
    mov.w f153_300,r3
    cmp/hi r3,r1
    bf f153_n
    shll r0                 ; VGA: lines are half as long
f153_n:
    add r0,r2
    mov.l f153_VBL,r0
    mov.l @r0,r0
    mov.w f153_3FF,r3
    and r3,r0
    rts
    cmp/hi r2,r0
f153_3FF: .word 0x3FF
f153_300: .word 300
    .align 4
f153_SPG:  .long 0xA05F810C
f153_RT:   .long 0x8CF646C8
f153_LOAD: .long 0xA05F80D8
f153_VBL:  .long 0xA05F80DC
'''
pay.SRC.append(SRC)

def build(o):
    o, labels = v152.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    h = lambda a: struct.unpack_from('<H', o, a - BASE)[0]
    assert h(FIT) == 0xD208 and h(FIT + 2) == 0x6222, (hex(h(FIT)), hex(h(FIT + 2)))   # mov.l F_SPG,r2 ; mov.l @r2,r2
    put16(FIT, h(FIT), 0xD101)          # mov.l @(0x8CC34494),r1
    put16(FIT + 2, h(FIT + 2), 0x412B)  # jmp @r1
    put16(FIT + 4, h(FIT + 4), 0x0009)
    put16(FIT + 6, h(FIT + 6), 0x0009)
    put32(FIT + 8, struct.unpack_from('<I', o, FIT + 8 - BASE)[0], L['FIT2'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
