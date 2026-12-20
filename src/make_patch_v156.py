"""
SF3 3rd Strike DC - v156 = v155 + VERSUS available with one pad when a side is CPU.

User 2026-12-16: VERSUS must not be greyed out with only one pad connected when at least one side is set to CPU.
Original: menu task 0x8CB1BE04 sets 0x8CE568A7 = port A connected (0x8CE4FDAC) && port B connected (0x8CE4FDAD) every frame;
A7 == 0 greys VERSUS (0x8CB63F8A), the cursor skips it (0x8CB2059E / 0x8CB205DA) and 0x8CB1C1FA moves off it.
v156: A7 = (PLAYER1 (VS) CPU 0x8CE569AA == 1 || port A connected) && (PLAYER2 (VS) CPU 0x8CE569AB == 1 || port B connected)
= every HUMAN side has its own pad (a HUMAN side without a pad could never pick -> still greyed). Both HUMAN = original rule.
0x8CB1BE0A.. -> mov.l (0x8CB1BEC4),r0 ; jsr @r0 ; nop ; bra 0x8CB1BE22 ; nop  (VSEN stores A7 via r5, returns r4 = 0x8CE4FDAC
as the original left it); literal 0x8CB1BEC4 (only reader 0x8CB1BE0A) -> VSEN.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v155 as v155
import pay

VERSION = 156
BASE = base.BASE

SRC = r'''
; ======== v156: VERSUS enabled when every HUMAN side has a pad
VSEN:
    mov.l e156_OPT,r1
    mov.l e156_CON,r3
    mov.b @r1,r0
    cmp/eq #1,r0
    bt e156_1               ; P1 CPU
    mov.b @r3,r0
    tst r0,r0
    bt e156_no              ; P1 HUMAN without pad
e156_1:
    mov.b @(1,r1),r0
    cmp/eq #1,r0
    bt e156_yes             ; P2 CPU
    mov.b @(1,r3),r0
    tst r0,r0
    bt e156_no
e156_yes:
    bra e156_st
    mov #1,r0
e156_no:
    mov #0,r0
e156_st:
    mov.b r0,@r5
    rts
    mov r3,r4
    .align 4
e156_OPT: .long 0x8CE569AA
e156_CON: .long 0x8CE4FDAC
'''
pay.SRC.append(SRC)

def build(o):
    o, labels = v155.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    o = bytearray(o)
    put16, put32 = v60.patcher(o, ok)
    for a, old, new in ((0x8CB1BE0A, 0xD42E, 0xD02E), (0x8CB1BE0C, 0x6340, 0x400B), (0x8CB1BE0E, 0x2338, 0x0009),
                        (0x8CB1BE10, 0x8902, 0xA007), (0x8CB1BE12, 0x8441, 0x0009)):
        put16(a, old, new)
    put32(0x8CB1BEC4, 0x8CE4FDAC, L['VSEN'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
