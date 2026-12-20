"""
SF3 3rd Strike DC - v96 = v95 + START + UP in TRAINING = the middle start positions with the sides swapped.

User 2026-12-12: a position reset to the neutral positions mirrored (the players changed places, as if P1 were P2).
- PRTAB (v65, index = direction bits) entry UP = 5 (= middle 1 | 4): every middle path of POSSET (the game's own placement and
  camera) runs as for START + DOWN.
- POSMIR in place of POSSET in LFW (v72 constant lf_SET): calls POSSET; when request 5 has just reached step 3 (both players
  placed and standing), swaps x (+0x64) and facing (+0x0A) of the two players - in the hidden logic frames of the reset, so
  the first picture already shows the swapped sides.
- v91 line: kind 5 = "RESET: MIDDLE, SIDES SWAPPED" (rx_TAB / rx_X entry 5).
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v65 as v65
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v95 as v95
import pay

VERSION = 96
BASE = base.BASE
TXT5 = 'RESET: MIDDLE, SIDES SWAPPED'

SRC = r'''
; ======== v96: START + UP = middle, sides swapped
POSMIR:
    sts.l pr,@-r15
    mov.b @(1,r2),r0
    mov.l r0,@-r15          ; step before
    mov.l pm_F,r0
    jsr @r0                 ; POSSET(r2, r3)
    nop
    mov.l @r15+,r1
    lds.l @r15+,pr
    mov.l pm_PR,r2
    mov.b @r2,r0
    cmp/eq #5,r0
    bf pm_r
    mov r1,r0
    cmp/eq #3,r0
    bt pm_r                 ; already placed
    mov.b @(1,r2),r0
    cmp/eq #3,r0
    bf pm_r
    mov.l pm_PL,r4          ; just placed: swap the sides
    mov.w pm_46C,r0
    mov r4,r5
    add r0,r5
    mov.b @(10,r4),r0
    mov r0,r6
    mov.b @(10,r5),r0
    mov.b r0,@(10,r4)
    mov r6,r0
    mov.b r0,@(10,r5)
    add #100,r4
    add #100,r5
    mov.l @r4,r6
    mov.l @r5,r7
    mov.l r7,@r4
    mov.l r6,@r5
pm_r:
    rts
    nop
pm_46C: .word 0x046C
    .align 4
pm_F:   .long POSSET
pm_PR:  .long 0x%(PR)08X
pm_PL:  .long 0x8CEB195C
T_SWP:  .ascii "%(TXT)s"
    .byte 0
    .align 4
''' % dict(PR=v65.PR, TXT=TXT5)
pay.SRC.append(SRC)

def build(o):
    o, labels = v95.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 11, n           # + v95 w3_IDR
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    v70.pconst(o, L, 'lf_SET', L['POSSET'], L['POSMIR'])
    off = lambda a: pay.PSRC + 0x80 - BASE + a - pay.PDST
    i = off(L['PRTAB'] + 1); assert o[i] == 0; o[i] = 5
    i = off(L['rx_TAB'] + 20); assert struct.unpack_from('<I', o, i)[0] == 0; struct.pack_into('<I', o, i, L['T_SWP'])
    i = off(L['rx_X'] + 5); assert o[i] == 0; o[i] = (48 - len(TXT5)) // 2
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
