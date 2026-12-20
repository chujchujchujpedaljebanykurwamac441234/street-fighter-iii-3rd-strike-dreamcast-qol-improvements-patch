"""
SF3 3rd Strike DC - v66 = v65 + faster way from the end of a VERSUS match to character select.

After the deciding K.O. the game already skips some of its waits while an attack button is held (byte 0x8CE5680C: hold time of the
first win pose steps, the score list, the fade). The longest one - 90 frames of "ALEX WINS" ([6,3]) and the 10 frames + "PERFECT"
banner after it ([6,4] / [6,5], about 100 frames) - ignored the buttons. Now the same buttons end those too.
Only VERSUS and only the round that decides the match; without a button everything is as before.
State table 0x8CCBB8F0 (handlers of round state 6): entries 3 and 4 -> WPOSE / WPERF.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v65 as v65
import pay

VERSION = 66
BASE = base.BASE
TAB6 = 0x8CCBB8F0
SRC = r'''
; ======== v66: end of a VERSUS match, round state [6,3] (win pose) and [6,4] (before PERFECT)
WPOSE:
    sts.l pr,@-r15
    bsr WSKIP
    nop
    tst r0,r0
    bf wp_go
    mov.l wp_3,r3
    jmp @r3
    lds.l @r15+,pr
WPERF:
    sts.l pr,@-r15
    bsr WSKIP
    nop
    tst r0,r0
    bf wp_go
    mov.l wp_4,r3
    jmp @r3
    lds.l @r15+,pr
wp_go:                      ; what 0x8CB2B3A2 does when there is no PERFECT: on to state 7 (score list)
    mov.l wp_038,r3
    mov #1,r2
    mov.b r2,@r3
    mov.l wp_FDC,r3
    mov #0,r0
    mov.w r0,@r3
    mov.l wp_FDE,r3
    mov #7,r2
    mov.b r2,@r3
    mov.b r0,@(1,r3)
    mov.l wp_0D6,r3
    mov #-1,r0
    mov.b r0,@r3
    lds.l @r15+,pr
    rts
    nop
WSKIP:                      ; r0 = 1: attack button held, VERSUS, the winner has the rounds needed (0x8CB2CB82)
    mov.l wp_80C,r0
    mov.b @r0,r0
    tst r0,r0
    bt ws_no
    mov.l wp_9F4,r0
    mov.b @r0,r0
    cmp/eq #1,r0
    bf ws_no
    mov.l wp_F27,r1
    mov.b @r1,r2
    mov.l wp_906,r0
    mov.b @(r0,r2),r2
    extu.b r2,r2
    mov.l wp_A1D,r1
    mov.b @r1,r0
    extu.b r0,r0
    shll8 r0
    shll r0
    mov.l wp_F54,r1
    mov.b @r1,r3
    extu.b r3,r3
    mov.l wp_122,r1
    add r1,r0
    mov.b @(r0,r3),r3
    extu.b r3,r3
    add #1,r3
    cmp/ge r3,r2
    rts
    movt r0
ws_no:
    rts
    mov #0,r0
    .align 4
wp_3:   .long 0x8CB2B374
wp_4:   .long 0x8CB2B3F0
wp_038: .long 0x8CE55038
wp_FDC: .long 0x8CE54FDC
wp_FDE: .long 0x8CE54FDE
wp_0D6: .long 0x8CE550D6
wp_80C: .long 0x8CE5680C
wp_9F4: .long 0x8CE569F4
wp_F27: .long 0x8CE50F27
wp_906: .long 0x8CE56906
wp_A1D: .long 0x8CE56A1D
wp_F54: .long 0x8CE50F54
wp_122: .long 0x8CE18122
'''
pay.SRC.append(SRC)

def build(o):
    o, labels = v65.build(o)
    prev = o
    o, L = pay.install(o, {k: v for k, v in labels.items() if not 0x8CED0000 <= v < 0x8CEE0000})
    for k, v in labels.items():
        if 0x8CED0000 <= v < 0x8CEE0000: assert L[k] == v, 'payload label %s moved' % k
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(TAB6 + 12, 0x8CB2B374, L['WPOSE'])
    put32(TAB6 + 16, 0x8CB2B3F0, L['WPERF'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
