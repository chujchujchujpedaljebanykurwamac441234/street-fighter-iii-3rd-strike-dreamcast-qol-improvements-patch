"""
SF3 3rd Strike DC - v63 = v62 + HITBOX DISPLAY also for projectiles (and every other object that can hit).

The game's hit queue: pointers 0x8CEB34D0[32], count word 0x8CEB37EC, filled during the tick by players and projectiles alike
(all share the WORK layout: flip +0x0A, x +0x66, y +0x6A, box lists +0x284..+0x2B8), emptied by the collision routine.
- COLL2 (on the 3 pools of the collision routine) = v56 COLL with SNAP2
- SNAP2 = SNAP (both players) + a 0x2C0-byte copy of every queued object that is not a player -> SNP entries 2.. (max 8),
  number in PN
- BOXES2 = v49 BOXES over 2 + PN entries; no position cross for projectiles
New code in the payload area (pay.py).
"""
import sys, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v49 as v49
import make_patch_v56 as v56
import make_patch_v60 as v60
import make_patch_v62 as v62
import pay
from make_patch_v55 import sub

VERSION = 63
BASE = base.BASE
PN = pay.VAR + 0            # long: projectile snapshots
MAXP = 8
SNP2 = v56.SNP + 2 * 0x46C

A = re.sub(r'\b(b_\w+|B_\w+|BOXES|EDGES|RECTJ)\b', lambda m: {'BOXES': 'BOXES2', 'EDGES': 'EDGES2', 'RECTJ': 'RECTJ2'}.get(m.group(1), 'P' + m.group(1)), v49.SRC_A)
A = sub(A, '    mov #2,r13\nPb_pl:\n', '    mov.l PB_PN,r1\n    mov.l @r1,r13\n    add #2,r13\nPb_pl:\n')
A = sub(A, "    ; calibration cross (white) at the player's position\n", '    mov.l PB_OB,r1\n    cmp/hs r1,r14\n    bt Pb_nx                ; projectile: no cross\n')
A = sub(A, '    mov.w PB_PSZ,r0\n    dt r13\n', 'Pb_nx:\n    mov.w PB_PSZ,r0\n    dt r13\n')
A = sub(A, 'PB_P1:  ', 'PB_PN:  .long 0x%08X\nPB_OB:  .long 0x%08X\nPB_P1:  ' % (PN, SNP2)) if 'PB_P1:  ' in A else \
    A.replace('PB_P1:', 'PB_PN:  .long 0x%08X\nPB_OB:  .long 0x%08X\nPB_P1:' % (PN, SNP2), 1)

pay.SRC.append(r'''
; ======== v63: projectile boxes
    .align 4
COLL2:
    sts.l pr,@-r15
    mov.l c2_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf c2_go
    mov.l c2_PAU,r1
    mov.b @r1,r0
    mov.l c2_SLOW,r2
    mov.w @r2,r1
    or r1,r0
    tst r0,r0
    bf c2_v                 ; players not updated in this tick: keep the snapshot
    bsr SNAP2
    nop
c2_v:
    mov.l c2_V,r1
    mov #1,r0
    mov.b r0,@r1
c2_go:
    mov.l c2_COLL,r0
    jmp @r0
    lds.l @r15+,pr
    .align 4
c2_MODE: .long 0x8CE569F4
c2_PAU:  .long 0x8CE50F1A
c2_SLOW: .long 0x8CE56F00
c2_V:    .long 0x%08X
c2_COLL: .long 0x%08X

SNAP2:
    sts.l pr,@-r15
    mov.l s2_SNAP,r0
    jsr @r0
    nop
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov.l s2_QN,r1
    mov.w @r1,r4            ; queue length
    mov.l s2_Q,r5
    mov.l s2_DST,r6
    mov #0,r7               ; stored
    mov #32,r0
    cmp/gt r0,r4
    bt s2_end
s2_l:
    cmp/pl r4
    bf s2_end
    add #-1,r4
    mov.l @r5+,r3
    mov.l s2_P1,r0
    cmp/eq r0,r3
    bt s2_l
    mov.l s2_P2,r0
    cmp/eq r0,r3
    bt s2_l
    mov r3,r0
    shlr16 r0
    shlr8 r0
    extu.b r0,r0
    mov.w s2_8C,r1
    cmp/eq r1,r0
    bf s2_l
    mov #%d,r0
    cmp/ge r0,r7
    bt s2_end
    add #1,r7
    mov.w s2_CNT,r2
    mov r6,r1
s2_c:
    mov.l @r3+,r0
    mov.l r0,@r1
    dt r2
    bf/s s2_c
    add #4,r1
    mov.w s2_STR,r0
    bra s2_l
    add r0,r6
s2_end:
    mov.l s2_PN,r1
    mov.l r7,@r1
    mov.l @r15+,r13
    mov.l @r15+,r14
    lds.l @r15+,pr
    rts
    nop
s2_8C:   .word 0x008C
s2_CNT:  .word 0x00B0
s2_STR:  .word 0x046C
    .align 4
s2_SNAP: .long SNAP
s2_Q:    .long 0x8CEB34D0
s2_QN:   .long 0x8CEB37EC
s2_DST:  .long 0x%08X
s2_P1:   .long 0x8CEB195C
s2_P2:   .long 0x8CEB1DC8
s2_PN:   .long 0x%08X
    .align 4
''' % (v56.V, v56.COLLISION, MAXP, SNP2, PN) + A)

def build(o):
    o, labels = v62.build(o)
    prev = o
    o, L = pay.install(o, labels)
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p in v56.CPOOLS: put32(p, L['COLL'], L['COLL2'])
    put32(L['W_SNAP'], L['SNAP'], L['SNAP2'])
    put32(L['W_BOX'], L['BOXES'], L['BOXES2'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
