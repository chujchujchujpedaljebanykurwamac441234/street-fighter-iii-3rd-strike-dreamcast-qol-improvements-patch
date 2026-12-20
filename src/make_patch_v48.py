"""
SF3 3rd Strike DC - v48 = v47 + pause-menu items drawn at pixel rows are centred to the pixel.

Pause items (versus and training, drawn by GDRAW at y = 92 + 12*row px) took x from the item table in
8 px cells, so odd-length strings could not be centred: TRAINING MENU (13 chars, x cell 18) sat 4 px
right of the others. PRED (0x8CD62C04, called by GDRAW, decides "pixel row" items) is rewritten in place:
when it answers T = 1 it also sets r4 = 192 - 4*strlen(r7) (screen centre 192 px, 8 px per char).
The "no" exits jump to an existing rts/nop at 0x8CD62BD2 (ITEMS tail); T is already 0 on every one.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v47 as v47

VERSION = 48
BASE = base.BASE
LO, HI = 0x8CD62C04, 0x8CD62C4A
RTS_NOP = 0x8CD62BD2
SRC = r'''
PRED:
    mov.w P390,r0
    mov.w @(r0,r14),r0
    cmp/eq #0,r0
    bf P_NO                 ; menu id 0 only
    mov.l P_MODE,r0
    mov.b @r0,r0
    cmp/eq #1,r0
    bf p_tr
    bra p_t                 ; versus: every type-0 item
    tst r1,r1
p_tr:
    cmp/eq #3,r0
    bf P_NO                 ; training: type 6 items and BUTTON CONFIG.
    mov r1,r0
    cmp/eq #6,r0
    bt p_x
    mov.l P_BC,r0
    cmp/eq r7,r0
p_t:
    bf P_NO
p_x:
    mov r7,r3
p_l:
    mov.b @r3+,r0
    tst r0,r0
    bf p_l
    sub r7,r3               ; strlen + 1
    shll2 r3
    mov #98,r4
    shll r4                 ; 196 - 4*(len+1) = 192 - 4*len
    sub r3,r4
    rts
    sett
P390:   .word 0x0390
    .align 4
P_MODE: .long 0x8CE569F4
P_BC:   .long 0x8CCCB95C
'''

def build(o):
    o, labels = v47.build(o)
    prev = o
    o = bytearray(o)
    def off(a): return a - BASE
    assert o[off(RTS_NOP):off(RTS_NOP) + 4] == bytes.fromhex('0b000900'), 'rts/nop moved'
    assert labels.get('PRED', LO) == LO
    blobs, L = assemble({LO: SRC}, extra_labels={'P_NO': RTS_NOP})
    b = blobs[LO]
    assert LO + len(b) <= HI, hex(LO + len(b))
    o[off(LO):off(HI)] = b + b'\x09\x00' * ((HI - LO - len(b)) // 2)
    print('blob %08X..%08X (limit %08X)' % (LO, LO + len(b), HI))
    v43.DEAD_SRC[:] = [(LO, HI)]
    v43.check_refs(prev, o, {off(LO), off(LO) + 1})
    labels.update(L)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
