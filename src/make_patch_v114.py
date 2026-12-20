"""
SF3 3rd Strike DC - v114 = v113 + ATTACK DATA really ON by default.
User 2026-12-12: ATTACK DATA is not ON by default although v99 should do it.
v99 ADEF sets 0x8CE1CD71 / 0x8CE1CD91 = 1 when TRAINING is chosen (char select), but when the training fight starts the
training task (0x8CB301BE, pool 0x8CB30288) calls 0x8CB24262, which clears the TRAINING OPTION values (Deecy: 1 at char
select, 0 in the fight; sim on dumps/cs113: write at 0x8CB24284). The game does this at every training start from char
select, so all TRAINING OPTION values are back at their defaults there anyway.
- TOINI on pool 0x8CB30288: calls 0x8CB24262, then (mode 0x8CE569F4 = 3) ATTACK DATA = 1 in both copies.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v113 as v113
import pay
VERSION = 114
BASE = base.BASE
SRC = r'''
; ======== v114: ATTACK DATA ON after the training option reset
TOINI:
    sts.l pr,@-r15
    mov.l t114_F,r0
    jsr @r0
    nop
    lds.l @r15+,pr
    mov.l t114_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf t114_r
    mov.l t114_CD,r1
    mov #1,r0
    mov.b r0,@r1            ; 0x8CE1CD71
    mov #32,r2
    add r2,r1
    mov.b r0,@r1            ; 0x8CE1CD91
t114_r:
    rts
    nop
    .align 4
t114_F:    .long 0x8CB24262
t114_MODE: .long 0x8CE569F4
t114_CD:   .long 0x8CE1CD71
'''
pay.SRC.append(SRC)
def build(o):
    o, labels = v113.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 21, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB30288, 0x8CB24262, L['TOINI'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L
if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
