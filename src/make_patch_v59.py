"""
SF3 3rd Strike DC - v59 = v58 + the second player's pad works in TRAINING with every DUMMY SETTING > ACTION.

The training task calls 0x8CB228DC every frame: ACTION STAND / CROUCH / JUMP (0x8CE56EFA = 0 / 1 / 2) overwrites the dummy's
game pad word with 0 / DOWN / UP; only HUMAN (99) left the pad alone. DUMIN replaces it: while the dummy's real pad
(raw word 0x8CE4FDEE + 2 * player) has a direction or attack pressed, and HOLD frames after that, the game pad word is
not touched (= HUMAN); then the dummy goes back to its ACTION. RECORDING / REPLAY (0x8CE56A1F != 0) and CPU unchanged.
Code: region G 0x8CD73360..0x8CD73436 (unreferenced Kamui function, no refs at any alignment).
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v58 as v58

VERSION = 59
BASE = base.BASE
RG = (0x8CD73360, 0x8CD73436)
HOLD = 30

SRC_G = r'''
DUMIN:
    mov.l D_EFA,r1
    mov.b @r1,r0
    extu.b r0,r7
    mov #2,r1
    cmp/hi r1,r7
    bt d_ret                ; HUMAN / CPU
    mov.l D_EF9,r1
    mov.b @r1,r0            ; dummy = player 0 / 1
    tst r0,r0
    bt d_p
    mov #1,r0
d_p:
    shll r0
    mov.l D_RAW,r1
    mov.w @(r0,r1),r3       ; real pad
    shll r0
    mov.l D_PAD,r5
    add r0,r5               ; game pad word
    mov.l D_A1F,r1
    mov.b @r1,r0
    tst r0,r0
    bf d_dir                ; RECORDING / REPLAY
    mov.l D_TIM,r2
    mov.w D_3FF,r1
    tst r1,r3
    bt d_idle
    mov #%d,r0
    rts
    mov.l r0,@r2
d_idle:
    mov.l @r2,r0
    tst r0,r0
    bt d_dir
    add #-1,r0
    rts
    mov.l r0,@r2
d_dir:
    tst r7,r7
    bt d_w
    mov #3,r1
    sub r7,r1               ; CROUCH 1 -> DOWN 2, JUMP 2 -> UP 1
    mov r1,r7
d_w:
    rts
    mov.w r7,@r5
d_ret:
    rts
    nop
D_3FF:  .word 0x03FF
    .align 4
D_EFA:  .long 0x8CE56EFA
D_EF9:  .long 0x8CE56EF9
D_RAW:  .long 0x8CE4FDEE
D_PAD:  .long 0x8CE4FD9C
D_A1F:  .long 0x8CE56A1F
D_TIM:  .long DTIM
DTIM:   .long 0
''' % HOLD

def build(o):
    o, labels = v58.build(o)
    prev = o
    o = bytearray(o)
    orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
    off = lambda a: a - BASE
    assert o[off(RG[0]):off(RG[1])] == orig[off(RG[0]):off(RG[1])]
    blobs, L = assemble({RG[0]: SRC_G})
    b = blobs[RG[0]]
    assert len(b) % 2 == 0 and RG[0] + len(b) <= RG[1]
    o[off(RG[0]):off(RG[1])] = b + b'\x09\x00' * ((RG[1] - RG[0] - len(b)) // 2)
    print('blob %08X..%08X (limit %08X)' % (RG[0], RG[0] + len(b), RG[1]))
    # 0x8CB228DC -> DUMIN (only the first 8 bytes; the rest of the old function is not reached any more)
    i = off(0x8CB228DC)
    assert o[i:i + 12] == bytes.fromhex('2ed22bd620602bd50c602bd3')
    o[i:i + 12] = struct.pack('<HHHHI', 0xD001, 0x402B, 0x0009, 0x0009, L['DUMIN'])
    ok = set(range(i, i + 12))
    v43.DEAD_SRC[:] = [RG]
    v43.check_refs(prev, o, ok)
    labels.update(L)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
