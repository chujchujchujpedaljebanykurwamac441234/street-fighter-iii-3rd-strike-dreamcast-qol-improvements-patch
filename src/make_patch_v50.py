"""
SF3 3rd Strike DC - v50 = v49 + FRAME DATA line for P1 attacks in TRAINING (always on, like the boxes).

Model: fd_model.py (checked on v49 diag recordings fl0..fl4). free(p) = action +0xAC == 0 or state +0x28 == 0x24
(the 0x24 "return to stand" phase is interruptible: fl4). A move starts when P1's attacking flag +0x3FC (arcade 0x428) rises,
or while it is set the animation script +0x200 changes or the script offset +0x204 goes back (rapid / chain
cancels). (The first v50 build started on action 4 after a free frame: missed jump attacks (action 0 in the
air) and dropped moves whose script changes on landing, e.g. Alex cr.HP.) Frames count unless the previous frame's hitstop byte +0x44 was non-zero
(the first active frame always counts). STARTUP = counted frame of the first attack box, ACTIVE = counted
frames with an attack box, RECOVERY = frames after the last active one until free. ADV (only if P2 got
action 1 = hit/block stun during the move) = frame P2 becomes free - frame P1 becomes free.
Text "STARTUP n ACTIVE n RECOVERY n ADV +n" (ADV -- until known / no contact) at cell (3, 6) via the debug
text routine 0x8CB3635E (colour 25); the last result stays until the next move finishes.

BOXW (region B) now: tick, training-fight test, FD (every tick), draw-flag test, BOXES, FDDRAW.
Code: FD + text in region C 0x8CC5A4C0..0x8CC5A7C0 (unreferenced fn). RAM: S 0x8CEE4100
(bytes +0 active, +1 rec done, +2 contact, +3 P2 free seen, +6 shown, +7 adv ok; longs +8 t, +12 startup,
+16 active, +20 last active t, +24 F1, +28 F2, +32 frame no, +36 prev attacking flag, +40 prev hitstop, +44 prev script,
+48 prev offset), results R 0x8CEE4140 (+0 startup, +4 active, +8 recovery, +12 adv), text 0x8CEE4180.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v49 as v49

VERSION = 50
BASE = base.BASE
RC = (0x8CC5A4C0, 0x8CC5A7C0)    # unreferenced fn (scratchpad dead5.py + deadscan; pool word 0x8CC5A4B0 before it belongs to the previous fn)
S, R, TBUF = 0x8CEE4100, 0x8CEE4140, 0x8CEE4180
TX, TY, TCOL = 3, 6, 25

def sub(s, a, b):
    assert s.count(a) == 1, a
    return s.replace(a, b)

SRC_B = sub(v49.SRC_B, '''    mov.b @(1,r1),r0
    cmp/eq #2,r0
    bf w_out
''', '''    mov.b @(1,r1),r0
    cmp/eq #2,r0
    bf w_out
    mov.l W_FD,r0
    jsr @r0
    nop
''')
SRC_B = sub(SRC_B, '''    mov.l W_BOX,r0
    jsr @r0
    nop
w_out:''', '''    mov.l W_BOX,r0
    jsr @r0
    nop
    mov.l W_FDD,r0
    jsr @r0
    nop
w_out:''')
SRC_B = sub(SRC_B, 'W_BOX:  .long BOXES\n', 'W_BOX:  .long BOXES\nW_FD:   .long FD\nW_FDD:  .long FDDRAW\n')

SRC_C = r'''
FD:
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov.l r12,@-r15
    mov.l r11,@-r15
    mov.l r10,@-r15
    sts.l pr,@-r15
    mov.l C_P1,r14
    mov.w C_PSZ,r0
    mov r14,r13
    add r0,r13              ; P2
    mov.l C_S,r12
    mov.l @(32,r12),r0
    add #1,r0
    mov.l r0,@(32,r12)      ; frame no
    bsr FREE
    mov r13,r4
    mov r0,r11              ; P2 free
    bsr FREE
    mov r14,r4
    mov r0,r10              ; P1 free
; ---- new move? attacking flag +0x3FC set and (just set, or script changed / offset went back)
    mov.w C_3FC,r0
    mov.b @(r0,r14),r0
    cmp/eq #1,r0
    bf f_go
    mov.l @(36,r12),r0
    tst r0,r0
    bt f_start
    mov.w C_200,r0
    mov.l @(r0,r14),r1
    mov.l @(44,r12),r2
    cmp/eq r1,r2
    bf f_start
    mov.w C_204,r0
    mov.w @(r0,r14),r1
    extu.w r1,r1
    mov.l @(48,r12),r2
    cmp/hs r2,r1
    bt f_go
f_start:
    mov #0,r0
    mov.l r0,@(8,r12)
    mov.l r0,@(12,r12)
    mov.l r0,@(16,r12)
    mov.l r0,@(20,r12)
    mov #1,r0
    mov.l r0,@r12           ; active = 1, rec done / contact / P2 free = 0
f_go:
    mov.b @r12,r0
    tst r0,r0
    bt f_end
    mov.b @(1,r12),r0
    tst r0,r0
    bf f_ct
; ---- count the frame
    mov.l @(40,r12),r0
    tst r0,r0
    mov.l @(8,r12),r1
    bf f_frz
    add #1,r1
    mov.l r1,@(8,r12)
f_frz:
    movt r3                 ; 1 = counted frame
    bsr ATK
    mov r14,r4
    tst r0,r0
    bt f_na
    mov.l @(12,r12),r0
    tst r0,r0
    bf f_su
    mov.l @(8,r12),r0
    bra f_add
    mov.l r0,@(12,r12)      ; startup
f_su:
    tst r3,r3
    bt f_na
f_add:
    mov.l @(16,r12),r0
    add #1,r0
    mov.l r0,@(16,r12)
    mov.l @(8,r12),r0
    mov.l r0,@(20,r12)
f_na:
    tst r10,r10
    bt f_ct
    mov.l @(12,r12),r0
    tst r0,r0
    bt f_done               ; free again without an attack box: forget it
    mov.l C_R,r2
    mov.l r0,@r2
    mov.l @(16,r12),r0
    mov.l r0,@(4,r2)
    mov.l @(8,r12),r1
    mov.l @(20,r12),r0
    sub r0,r1
    add #-1,r1
    mov.l r1,@(8,r2)        ; recovery
    mov.l @(32,r12),r0
    mov.l r0,@(24,r12)      ; F1
    mov #1,r0
    mov.b r0,@(1,r12)
    mov.b r0,@(6,r12)       ; shown
    mov #0,r0
    mov.b r0,@(7,r12)       ; ADV not known yet
; ---- contact / P2 free
f_ct:
    mov.w C_AC,r0
    mov.b @(r0,r13),r0
    cmp/eq #1,r0
    bf f_nc
    mov.b r0,@(2,r12)
f_nc:
    mov.b @(2,r12),r0
    tst r0,r0
    bt f_fin
    mov.b @(3,r12),r0
    tst r0,r0
    bf f_fin
    tst r11,r11
    bt f_fin
    mov.l @(32,r12),r0
    mov.l r0,@(28,r12)      ; F2
    mov #1,r0
    mov.b r0,@(3,r12)
f_fin:
    mov.b @(1,r12),r0
    tst r0,r0
    bt f_end
    mov.b @(2,r12),r0
    tst r0,r0
    bt f_done
    mov.b @(3,r12),r0
    tst r0,r0
    bt f_end
    mov.l @(28,r12),r0
    mov.l @(24,r12),r1
    sub r1,r0
    mov.l C_R,r2
    mov.l r0,@(12,r2)       ; ADV
    mov #1,r0
    mov.b r0,@(7,r12)
f_done:
    mov #0,r0
    mov.b r0,@r12
f_end:
    mov.w C_3FC,r0
    mov.b @(r0,r14),r0
    mov.l r0,@(36,r12)      ; previous attacking flag
    mov #0x44,r0
    mov.b @(r0,r14),r0
    mov.l r0,@(40,r12)
    mov.w C_200,r0
    mov.l @(r0,r14),r1
    mov.l r1,@(44,r12)
    mov.w C_204,r0
    mov.w @(r0,r14),r1
    extu.w r1,r1
    mov.l r1,@(48,r12)
    lds.l @r15+,pr
    mov.l @r15+,r10
    mov.l @r15+,r11
    mov.l @r15+,r12
    mov.l @r15+,r13
    rts
    mov.l @r15+,r14

; r0 = 1 if the player (r4) can act: action 0 or state 0x24
FREE:
    mov.w C_AC,r0
    mov.b @(r0,r4),r0
    tst r0,r0
    bt fr_y
    mov #0x28,r0
    mov.b @(r0,r4),r0
    cmp/eq #0x24,r0
    bt fr_y
    rts
    mov #0,r0
fr_y:
    rts
    mov #1,r0

; r0 = 1 if the player (r4) has an attack box
ATK:
    mov.w C_2AC,r0
    mov.l @(r0,r4),r1
    mov r1,r0
    shlr16 r0
    shlr8 r0
    mov #-116,r2
    extu.b r2,r2
    cmp/eq r2,r0
    bf a_no
    mov #4,r2
a_lp:
    mov.w @(2,r1),r0
    cmp/pl r0
    bt a_yes
    dt r2
    bf/s a_lp
    add #8,r1
a_no:
    rts
    mov #0,r0
a_yes:
    rts
    mov #1,r0

C_PSZ:  .word 0x046C
C_AC:   .word 0x00AC
C_200:  .word 0x0200
C_204:  .word 0x0204
C_2AC:  .word 0x02AC
C_3FC:  .word 0x03FC
    .align 4
C_P1:   .long 0x8CEB195C
C_S:    .long 0x%08X
C_R:    .long 0x%08X
''' % (S, R)

# text: in the rest of region B (after BOXW / RECT) and region A
SRC_D = r'''
FDDRAW:
    mov.l D_S,r1
    mov.b @(6,r1),r0
    tst r0,r0
    bt d_ret
    mov.l r14,@-r15
    sts.l pr,@-r15
    mov.l D_R,r14
    mov.l D_BUF,r4
    mova T_SU,r0
    bsr PUTS
    mov r0,r5
    mov.l @r14,r5
    bsr PUTN
    mov #0,r6
    mova T_AC,r0
    bsr PUTS
    mov r0,r5
    mov.l @(4,r14),r5
    bsr PUTN
    mov #0,r6
    mova T_RE,r0
    bsr PUTS
    mov r0,r5
    mov.l @(8,r14),r5
    bsr PUTN
    mov #0,r6
    mova T_AD,r0
    bsr PUTS
    mov r0,r5
    mov.l D_S,r1
    mov.b @(7,r1),r0
    tst r0,r0
    bt d_na
    mov.l @(12,r14),r5
    bsr PUTN
    mov #1,r6
    bra d_out
    nop
d_na:
    mova T_NA,r0
    bsr PUTS
    mov r0,r5
d_out:
    mov #0,r0
    mov.b r0,@r4
    mov #%d,r4
    mov #%d,r5
    mov #%d,r6
    mov.l D_BUF,r7
    mov.l D_TXT,r0
    jsr @r0
    nop
    lds.l @r15+,pr
    mov.l @r15+,r14
d_ret:
    rts
    nop

; copy string r5 -> r4 (r4 ends on the terminator position)
PUTS:
    mov.b @r5+,r0
    tst r0,r0
    bt p_e
    mov.b r0,@r4
    bra PUTS
    add #1,r4
p_e:
    rts
    nop

; signed decimal r5 -> r4 (r6 = 1: '+' for positive values), up to 3 digits
PUTN:
    cmp/pz r5
    bt n_pos
    mov #45,r0
    mov.b r0,@r4
    add #1,r4
    bra n_dig
    neg r5,r5
n_pos:
    tst r6,r6
    bt n_dig
    tst r5,r5
    bt n_dig
    mov #43,r0
    mov.b r0,@r4
    add #1,r4
n_dig:
    mov #0,r3
    mov #100,r1
n_d1:
    mov #0,r2
n_d2:
    cmp/hs r1,r5
    bf n_d3
    sub r1,r5
    bra n_d2
    add #1,r2
n_d3:
    tst r2,r2
    bf n_wr
    tst r3,r3
    bt n_nx
n_wr:
    mov #48,r0
    add r2,r0
    mov.b r0,@r4
    add #1,r4
    mov #1,r3
n_nx:
    mov #10,r0
    cmp/eq r0,r1
    bt n_last
    bra n_d1
    mov #10,r1
n_last:
    mov #48,r0
    add r5,r0
    mov.b r0,@r4
    rts
    add #1,r4

    .align 4
D_S:    .long 0x%08X
D_R:    .long 0x%08X
D_BUF:  .long 0x%08X
D_TXT:  .long 0x8CB3635E
T_SU:   .ascii "STARTUP "
        .byte 0
    .align 4
T_AC:   .ascii " ACTIVE "
        .byte 0
    .align 4
T_RE:   .ascii " RECOVERY "
        .byte 0
    .align 4
T_AD:   .ascii " ADV "
        .byte 0
    .align 4
T_NA:   .ascii "--"
        .byte 0
    .align 4
''' % (TX, TY, TCOL, S, R, TBUF)

import make_patch_v48 as v48

def build(o):
    o, labels = v48.build(o)
    prev = o
    o = bytearray(o)
    orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
    def off(a): return a - BASE
    regs = {v49.RA[0]: v49.RA[1], v49.RB[0]: v49.RB[1], RC[0]: RC[1]}
    for lo, hi in regs.items():
        assert o[off(lo):off(hi)] == orig[off(lo):off(hi)], 'space used %08X' % lo
    for p in v49.POOLS:
        assert struct.unpack_from('<I', o, off(p))[0] == v49.TICK, hex(p)
    blobs, L = assemble({v49.RB[0]: SRC_B, v49.RA[0]: v49.SRC_A, RC[0]: SRC_C + SRC_D})
    for lo, hi in regs.items():
        b = blobs[lo]
        assert lo + len(b) <= hi, 'blob %08X too big: %08X > %08X' % (lo, lo + len(b), hi)
        fill = b + b'\x09\x00' * ((hi - lo - len(b)) // 2)
        assert len(fill) == hi - lo, 'odd blob length %08X' % lo
        o[off(lo):off(hi)] = fill
        print('blob %08X..%08X (limit %08X)' % (lo, lo + len(b), hi))
    ok = set()
    for p in v49.POOLS:
        struct.pack_into('<I', o, off(p), L['BOXW'])
        ok |= set(range(off(p), off(p) + 4))
    v43.DEAD_SRC[:] = [v49.RA, v49.RB, RC]
    v43.check_refs(prev, o, ok)
    labels.update(L)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
