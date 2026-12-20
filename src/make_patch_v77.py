"""
SF3 3rd Strike DC - v77 = v76 + INPUT DISPLAY for both players: player 1 at the left edge, player 2 at the right edge.

User 2026-12-12: show the second player's inputs on the right side of the screen. Agreed: the left list is always player 1,
the right list always player 2, whoever trains and whatever controls player 2 (pad, dummy ACTION, recording replay).
- IDREC3 records both players (IDR1 = v64 IDREC body with the player in r4 and the state in r14): P1 -> IDS (v64),
  P2 -> IDS2 (pay.VAR + 0x100). The battle mapper MAPX (v69) gives the attacks, so BUTTON CONFIG / keyboard / extra buttons count.
- IDDRAW3 draws both (IDD1 = v64 IDDRAW with the list in r4 and the step in r5): left list arrow at x 8, buttons to the right;
  right list mirrored: arrow at x 363 (8 px from the right edge), buttons to the left. Same rows (y 57 + 12 r, 12 rows).
- BOXW3 = BOXW2 (v64 tick wrapper) calling FD2 (v76), FDD2 (v75), IDREC3, IDDRAW3; outside the training fight both lists
  are emptied. FDCLR (v75) now tail-jumps BOXW3 (constant fc_B).
"""
import sys, os, struct, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v64 as v64
import make_patch_v70 as v70
import make_patch_v76 as v76
import pay

VERSION = 77
BASE = base.BASE
IDS, IDS2 = v64.IDS, pay.VAR + 0x100
XR = 384 - 8 - 13

def nocom(s): return re.sub(r'[ \t]*;[^\n]*', '', s)

def boxw3():
    s = nocom(v64.BOXW2).replace('BOXW2:', 'BOXW3:').replace('w2_', 'w3_')
    def sub(a, b):
        nonlocal s
        assert s.count(a) == 1, a; s = s.replace(a, b)
    sub('    bsr SNAP2\n    nop\n', '    mov.l w3_SNP,r0\n    jsr @r0\n    nop\n')
    sub('    bsr IDREC\n    nop\n', '    mov.l w3_IDR,r0\n    jsr @r0\n    nop\n')
    sub('    bsr IDDRAW\n    nop\n', '    mov.l w3_IDD,r0\n    jsr @r0\n    nop\n')
    sub('''    mov.l w3_IDS,r1
    mov #0,r0
    mov.l r0,@r1
    mov.l r0,@(4,r1)
    bra w3_out
    mov.l r0,@(8,r1)
''', '''    mov.l w3_IDS,r1
    mov #0,r0
    mov.l r0,@r1
    mov.l r0,@(4,r1)
    mov.l r0,@(8,r1)
    mov.l w3_ID2,r1
    mov.l r0,@r1
    mov.l r0,@(4,r1)
    bra w3_out
    mov.l r0,@(8,r1)
''')
    sub('w3_FD:   .long FD\n', 'w3_FD:   .long FD2\n')
    sub('w3_FDD:  .long FDDRAW\n', 'w3_FDD:  .long FDD2\nw3_SNP:  .long SNAP2\nw3_IDR:  .long IDREC3\nw3_IDD:  .long IDDRAW3\nw3_ID2:  .long 0x%08X\n' % IDS2)
    return '; ======== v77: tick wrapper with both input lists\n' + s

IDREC3 = r'''
; ---- both input lists, one tick
IDREC3:
    mov.l i3_PAU,r1
    mov.b @r1,r0
    tst r0,r0
    bf i3_r                 ; paused
    mov.l r14,@-r15
    sts.l pr,@-r15
    mov.l i3_IDS,r14
    bsr IDR1
    mov #0,r4
    mov.l i3_ID2,r14
    bsr IDR1
    mov #1,r4
    lds.l @r15+,pr
    mov.l @r15+,r14
i3_r:
    rts
    nop

; IDR1(r4 = player, r14 = list state)
IDR1:
    sts.l pr,@-r15
    mov.l i3_MAP,r0
    jsr @r0
    nop
    extu.w r0,r1
    mov r1,r0
    and #15,r0
    mov.l i3_DIR,r2
    mov.b @(r0,r2),r3       ; direction 0..8
    shlr2 r1
    shlr2 r1
    mov r1,r0
    and #63,r0
    mov r0,r4               ; buttons
    mov.l @(8,r14),r2
    not r2,r2
    and r4,r2               ; newly pressed
    mov.l r4,@(8,r14)
    mov.l @(4,r14),r5
    mov.l r3,@(4,r14)
    cmp/eq r3,r5
    bf i3_new
    tst r2,r2
    bt i3_e
i3_new:
    mov r14,r5              ; rows move down by one
    add #%(LAST4)d,r5
    mov #%(LAST)d,r6
i3_m:
    mov.l @(8,r5),r0
    mov.l r0,@(12,r5)
    dt r6
    bf/s i3_m
    add #-4,r5
    shll8 r2
    or r3,r2
    mov.l r2,@(12,r14)
    mov.l @r14,r0
    add #1,r0
    mov #%(ROWS)d,r1
    cmp/gt r1,r0
    bf i3_c
    mov r1,r0
i3_c:
    mov.l r0,@r14
i3_e:
    lds.l @r15+,pr
    rts
    nop
    .align 4
i3_PAU: .long 0x8CE50F1A
i3_MAP: .long MAPX
i3_IDS: .long 0x%(IDS)08X
i3_ID2: .long 0x%(IDS2)08X
i3_DIR: .long IDDIR
''' % dict(LAST4=4 * (v64.ROWS - 1), LAST=v64.ROWS - 1, ROWS=v64.ROWS, IDS=IDS, IDS2=IDS2)

def iddraw3():
    s = nocom(v64.IDDRAW).replace('IDDRAW:', 'IDD1:').replace('id_', 'i7_')
    def sub(a, b, n=1):
        nonlocal s
        assert s.count(a) == n, a; s = s.replace(a, b)
    sub('    mov.l i7_IDS,r14\n', '    mov r4,r14\n    mov r5,r8               ; x step: + left list, - right list\n')
    sub('    mov #%d,r10\n' % v64.X0, '''    mov #%d,r10
    cmp/pz r8
    bt i7_x0
    mov.w i7_XR,r10
i7_x0:
''' % v64.X0)
    sub('    add #%d,r10\n' % v64.DX, '    add r8,r10\n', 2)
    sub('    bsr ICON\n', '    mov.l i7_ICON,r0\n    jsr @r0\n', 2)     # out of bsr range from here
    sub('i7_IDS:   .long', 'i7_XR:    .word %d\n    .align 4\ni7_ICON:  .long ICON\ni7_IDS:   .long' % XR)
    return r'''
; ---- draw both input lists
IDDRAW3:
    sts.l pr,@-r15
    mov.l i6_A,r4
    bsr IDD1
    mov #%d,r5
    mov.l i6_B,r4
    bsr IDD1
    mov #%d,r5
    lds.l @r15+,pr
    rts
    nop
    .align 4
i6_A:   .long 0x%08X
i6_B:   .long 0x%08X
; IDD1(r4 = list state, r5 = x step)
''' % (v64.DX, -v64.DX, IDS, IDS2) + s

pay.SRC.append(boxw3() + IDREC3 + iddraw3())

def build(o):
    o, labels = v76.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 7, n                                # + v76 w2_FD
    ok = set(pay.OK)
    v70.pconst(o, L, 'fc_B', L['BOXW2'], L['BOXW3'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
