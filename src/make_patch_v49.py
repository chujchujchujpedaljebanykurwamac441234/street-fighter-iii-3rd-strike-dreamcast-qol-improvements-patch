"""
SF3 3rd Strike DC - v49 = v48 + HITBOX DISPLAY test build (always on in TRAINING, during the fight).

Data (found 2026-12-09, dumps tpause0 / hb0..hb3): player work P1 0x8CEB195C, P2 0x8CEB1DC8; +0x0A flip
(0 = faces left: x = pos + left, 1: x = pos - left - width), +0x66 x int, +0x6A y int. Box lists (8 B:
left, width, bottom, height as signed words) = arcade offsets - 0x1C: +0x284 vuln x4, +0x28C ext vuln x4,
+0x29C throw x1, +0x2A4 throwable x1, +0x2AC attack x4, +0x2B8 push x1. Camera left edge = word 0x8CE6B00E
(BG layer 1 scroll x; == wall limit 0x8CE56886); camera Y = word 0x8CE6B010 (0 on the ground, rises in
high jumps, lags behind the player). Screen y = GROUND + camera y - world y.

Hook: the 4 pools holding the game tick 0x8CB19818 (0x8CB14564, 0x8CB27190, 0x8CB27374, 0x8CB274B8) -> BOXW:
runs the tick, then (mode 0x8CE569F4 == 3, scene 0x8CE54F8E == 2, sub 0x8CE54F8F == 2, draw flag
0x8CE17E84 == 0) draws, like the debug text 0x8CB3635E does: njColorBlendingMode 0x8CD5AAB0(0,1), then
njDrawPolygon 0x8CD5CE0C(verts, 4, 1) with 16-byte (x, y, z, ARGB) verts in screen coords =
game px * [0x8CE17E70] (x) / [0x8CE17E74] (y). Translucent fill + opaque 1 px outline per box, white
calibration cross at each player's position (ground y = GROUND - pos y).
Code in unreferenced functions A 0x8CD7F9B6..0x8CD7FB96 and B 0x8CD9BF78..0x8CD9C0D6; vertex buffer
+ frame in RAM 0x8CEE4000 (unused BSS).
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v48 as v48

VERSION = 49
BASE = base.BASE
RA = (0x8CD7F9B6, 0x8CD7FB96)
RB = (0x8CD9BF78, 0x8CD9C0D6)
POOLS = (0x8CB14564, 0x8CB27190, 0x8CB27374, 0x8CB274B8)
TICK = 0x8CB19818
GROUND = 201          # screen y (game px) of world y = 0; to be calibrated
FILL_A = 0x40         # fill alpha

# box types: offset in player work, number of boxes, colour (RGB); drawn in this order
TYPES = [(0x2B8, 1, 0x20FF20),   # push        green
         (0x2A4, 1, 0xFFFFFF),   # throwable   white
         (0x284, 4, 0x3050FF),   # vulnerable  blue
         (0x28C, 4, 0x00D0FF),   # ext. vuln.  cyan
         (0x29C, 1, 0xFFC000),   # throw       yellow
         (0x2AC, 4, 0xFF2020)]   # attack      red

SRC_B = r'''
; ---- game tick wrapper (on the 4 pools of 0x8CB19818)
BOXW:
    sts.l pr,@-r15
    mov.l W_TICK,r0
    jsr @r0
    nop
    mov.l r0,@-r15
    mov.l W_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf w_out
    mov.l W_SCN,r1
    mov.b @r1,r0
    cmp/eq #2,r0
    bf w_out
    mov.b @(1,r1),r0
    cmp/eq #2,r0
    bf w_out
    mov.l W_SKIP,r1
    mov.b @r1,r0
    tst r0,r0
    bf w_out
    mov.l W_BOX,r0
    jsr @r0
    nop
w_out:
    mov.l @r15+,r0
    lds.l @r15+,pr
    rts
    nop

; ---- RECT: r4 x, r5 y (top), r6 w, r7 h (game px), r3 ARGB. Clobbers r0-r7, fr0-fr7.
RECT:
    sts.l pr,@-r15
    mov.l R_SC,r2
    fmov.s @r2,fr4          ; x scale
    add #4,r2
    fmov.s @r2,fr5          ; y scale
    lds r4,fpul
    float fpul,fr0
    fmul fr4,fr0            ; X0
    add r6,r4
    lds r4,fpul
    float fpul,fr1
    fmul fr4,fr1            ; X1
    lds r5,fpul
    float fpul,fr2
    fmul fr5,fr2            ; Y0
    add r7,r5
    lds r5,fpul
    float fpul,fr3
    fmul fr5,fr3            ; Y1
    mova R_Z,r0
    fmov.s @r0,fr6
    mov.l R_VB,r1
    fmov.s fr0,@r1          ; v0 X0,Y0
    add #4,r1
    fmov.s fr2,@r1
    add #4,r1
    fmov.s fr6,@r1
    add #4,r1
    mov.l r3,@r1
    add #4,r1
    fmov.s fr1,@r1          ; v1 X1,Y0
    add #4,r1
    fmov.s fr2,@r1
    add #4,r1
    fmov.s fr6,@r1
    add #4,r1
    mov.l r3,@r1
    add #4,r1
    fmov.s fr0,@r1          ; v2 X0,Y1
    add #4,r1
    fmov.s fr3,@r1
    add #4,r1
    fmov.s fr6,@r1
    add #4,r1
    mov.l r3,@r1
    add #4,r1
    fmov.s fr1,@r1          ; v3 X1,Y1
    add #4,r1
    fmov.s fr3,@r1
    add #4,r1
    fmov.s fr6,@r1
    add #4,r1
    mov.l r3,@r1
    mov.l R_VB,r4
    mov #4,r5
    mov.l R_POLY,r0
    jsr @r0
    mov #1,r6
    lds.l @r15+,pr
    rts
    nop
    .align 4
R_Z:    .long 0x3F7AE148    ; 0.98
R_SC:   .long 0x8CE17E70
R_VB:   .long 0x8CEE4000
R_POLY: .long 0x8CD5CE0C
W_TICK: .long 0x%08X
W_MODE: .long 0x8CE569F4
W_SCN:  .long 0x8CE54F8E
W_SKIP: .long 0x8CE17E84
W_BOX:  .long BOXES
''' % TICK

SRC_A = r'''
; ---- BOXES: both players, all box types, then calibration crosses
; frame (RAM F = 0x8CEE4040): +0 x0, +4 ytop, +8 w, +12 h, +16 colour, +20 cam x, +24 ground y
BOXES:
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov.l r12,@-r15
    mov.l r11,@-r15
    mov.l r10,@-r15
    mov.l r9,@-r15
    mov.l r8,@-r15
    sts.l pr,@-r15
    mov #0,r4
    mov.l B_BLEND,r0
    jsr @r0
    mov #1,r5
    mov.l B_F,r8            ; r8 = frame
    mov.l B_CAM,r1
    mov.w @r1+,r0           ; camera x
    mov.l r0,@(20,r8)
    mov.w @r1,r0            ; camera y (word right after x)
    mov.w B_GND,r1
    add r0,r1
    mov.l r1,@(24,r8)       ; screen y of world y 0 = GROUND + camera y
    mov.l B_P1,r14
    mov #2,r13
b_pl:
    mova B_TAB,r0
    mov r0,r12
    mov #6,r11
b_ty:
    mov.w @r12,r0
    mov.l @(r0,r14),r10     ; box list
    mov r10,r0
    shlr16 r0
    shlr8 r0
    mov #-116,r1
    extu.b r1,r1
    cmp/eq r1,r0            ; 0x8Cxxxxxx only
    bf b_nt
    mov.w @(2,r12),r0
    mov r0,r9               ; count
b_bx:
    mov.w @(2,r10),r0
    mov r0,r6               ; w
    cmp/pl r6
    bf b_nb
    mov.w @(6,r10),r0
    mov r0,r7               ; h
    cmp/pl r7
    bf b_nb
    mov.w @r10,r4           ; left
    mov #0x66,r0
    mov.w @(r0,r14),r1      ; pos x
    mov.b @(10,r14),r0
    tst r0,r0
    bt b_fl
    neg r4,r4
    sub r6,r4               ; facing right: -left - width
b_fl:
    add r1,r4
    mov.l @(20,r8),r1
    sub r1,r4               ; x0
    mov.w @(4,r10),r0
    mov r0,r5               ; bottom
    mov #0x6A,r0
    mov.w @(r0,r14),r1      ; pos y
    add r1,r5
    mov.l @(24,r8),r1
    sub r5,r1
    sub r7,r1               ; ytop = GROUND - (posy + bottom) - h
    mov r1,r5
    mov.l r4,@r8
    mov.l r5,@(4,r8)
    mov.l r6,@(8,r8)
    mov.l r7,@(12,r8)
    mov.l @(4,r12),r3       ; RGB
    mov.l r3,@(16,r8)
    mov.w B_FA,r1
    shll16 r1
    shll8 r1
    bsr RECTJ               ; fill
    or r1,r3
    bsr EDGES
    nop
b_nb:
    dt r9
    bf/s b_bx
    add #8,r10
b_nt:
    dt r11
    bf/s b_ty
    add #8,r12
    ; calibration cross (white) at the player's position
    mov #0x66,r0
    mov.w @(r0,r14),r4
    mov.l @(20,r8),r1
    sub r1,r4
    mov #0x6A,r0
    mov.w @(r0,r14),r1
    mov.l @(24,r8),r5
    sub r1,r5               ; screen y of the feet
    mov.l r4,@r8
    mov.l r5,@(4,r8)
    add #-4,r4
    mov #9,r6
    mov #1,r7
    bsr RECTJ
    mov #-1,r3
    mov.l @r8,r4
    mov.l @(4,r8),r5
    add #-4,r5
    mov #1,r6
    mov #9,r7
    bsr RECTJ
    mov #-1,r3
    mov.w B_PSZ,r0
    dt r13
    bf/s b_pl
    add r0,r14
    lds.l @r15+,pr
    mov.l @r15+,r8
    mov.l @r15+,r9
    mov.l @r15+,r10
    mov.l @r15+,r11
    mov.l @r15+,r12
    mov.l @r15+,r13
    rts
    mov.l @r15+,r14

; outline of the box in the frame, colour | 0xFF000000
EDGES:
    sts.l pr,@-r15
    mov.l @(16,r8),r3
    mov #-1,r1
    shll16 r1
    shll8 r1
    or r1,r3
    mov.l r3,@(16,r8)
    mov.l @r8,r4            ; top
    mov.l @(4,r8),r5
    mov.l @(8,r8),r6
    bsr RECTJ
    mov #1,r7
    mov.l @r8,r4            ; bottom
    mov.l @(4,r8),r5
    mov.l @(12,r8),r1
    add r1,r5
    add #-1,r5
    mov.l @(8,r8),r6
    mov.l @(16,r8),r3
    bsr RECTJ
    mov #1,r7
    mov.l @r8,r4            ; left
    mov.l @(4,r8),r5
    mov #1,r6
    mov.l @(12,r8),r7
    bsr RECTJ
    mov.l @(16,r8),r3
    mov.l @r8,r4            ; right
    mov.l @(8,r8),r1
    add r1,r4
    add #-1,r4
    mov.l @(4,r8),r5
    mov #1,r6
    mov.l @(12,r8),r7
    bsr RECTJ
    mov.l @(16,r8),r3
    lds.l @r15+,pr
    rts
    nop

RECTJ:
    mov.l B_RECT,r0
    jmp @r0
    nop

B_GND:  .word %d
B_FA:   .word %d
B_PSZ:  .word 0x046C
    .align 4
B_BLEND: .long 0x8CD5AAB0
B_F:    .long 0x8CEE4040
B_CAM:  .long 0x8CE6B00E
B_P1:   .long 0x8CEB195C
B_RECT: .long RECT
B_TAB:
%s
''' % (GROUND, FILL_A, '\n'.join('    .word 0x%03X, %d\n    .long 0x%06X' % t for t in TYPES))

def build(o):
    o, labels = v48.build(o)
    prev = o
    o = bytearray(o)
    orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
    def off(a): return a - BASE
    for lo, hi in (RA, RB):
        assert o[off(lo):off(hi)] == orig[off(lo):off(hi)], 'space used %08X' % lo
    for p in POOLS:
        assert struct.unpack_from('<I', o, off(p))[0] == TICK, hex(p)
    blobs, L = assemble({RB[0]: SRC_B, RA[0]: SRC_A})
    for (lo, hi) in (RA, RB):
        b = blobs[lo]
        assert lo + len(b) <= hi, 'blob %08X too big: %08X > %08X' % (lo, lo + len(b), hi)
        o[off(lo):off(hi)] = b + b'\x09\x00' * ((hi - lo - len(b)) // 2)
        print('blob %08X..%08X (limit %08X)' % (lo, lo + len(b), hi))
    ok = set()
    for p in POOLS:
        struct.pack_into('<I', o, off(p), L['BOXW'])
        ok |= set(range(off(p), off(p) + 4))
    v43.DEAD_SRC[:] = [RA, RB]
    v43.check_refs(prev, o, ok)
    labels.update(L)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
