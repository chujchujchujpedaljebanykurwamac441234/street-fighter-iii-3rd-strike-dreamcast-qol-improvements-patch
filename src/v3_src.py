# SH-4 sources for SF3 3rd Strike DC BUTTON CONFIG v3 (pause / training BUTTON CONFIG)
import v1_src

# --- INPUT: v1 code, exit routine now a parameter (r5, kept on the stack) ---
_s = v1_src.SRC_INPUT
_s = _s.replace("""INPUT:
    mov.l r14,@-r15""", """INPUT_OPT:
    mov.l I_EXIT,r5
INPUT:
    mov.l r5,@-r15
    mov.l r14,@-r15""")
_s = _s.replace("""    mov.l I_EXIT,r0
    jsr @r0""", """    mov.l @(24,r15),r0
    jsr @r0""")
_s = _s.replace("""    mov.l @r15+,r13
    rts
    mov.l @r15+,r14
; REPL""", """    mov.l @r15+,r13
    mov.l @r15+,r14
    rts
    add #4,r15
; REPL""")
_s = _s.replace("; INPUT(r4 = menu)", "; INPUT(r4 = menu, r5 = exit routine(menu, p)); INPUT_OPT = OPTION screen entry")
assert _s.count('INPUT_OPT') == 2 and '@(24,r15)' in _s and 'add #4,r15' in _s
SRC_INPUT = _s

# --- pause / training screen loop: one call to INPUT instead of ECE4/exit per player ---
def SRC_CALL(tag):
    return r'''
C_%(t)s:
    mov.l C_EX_%(t)s,r5
    mov.l C_IN_%(t)s,r0
    jsr @r0
    mov r14,r4
    bra AFTER_%(t)s
    nop
    .align 4
C_EX_%(t)s: .long EXIT_%(t)s
C_IN_%(t)s: .long INPUT
''' % {'t': tag}

# --- hook in the pause item draw handler 0x8CB55B20 (after colour r11, r13 = 0) ---
SRC_HOOK = r'''
HOOK:
    mov.l H_PD,r0
    jmp @r0
    nop
    .align 4
H_PD: .long PDRAW
'''

# --- PDRAW: entered with frame [4][r11][r12][r13][r14] of 0x8CB55B20, r14 = item object ---
# type 2 (action name, row 0..5) -> new row = row; type 5 (slot letter, row 0..4) -> row + 6;
# type 5 row 5, types 3, 4 (VIBRATE, DEFAULT) and type 0 row 8 (EXIT) -> not drawn;
# everything else (header PLAYER n, items of other menus) -> original code.
SRC_PDRAW = r'''
PDRAW:
    mov.b @(4,r14),r0
    extu.b r0,r0
    mov r0,r1
    mov.w D392,r0
    mov.w @(r0,r14),r2      ; item row
    mov r1,r0
    cmp/eq #2,r0
    bt d_draw
    cmp/eq #5,r0
    bt d_let
    cmp/eq #3,r0
    bt d_skip
    cmp/eq #4,r0
    bt d_skip
    cmp/eq #0,r0
    bf d_orig
    mov r2,r0
    cmp/eq #8,r0
    bt d_skip
d_orig:
    mov.l D_ORIG,r0
    jmp @r0
    nop
d_let:
    add #6,r2
    mov #10,r0
    cmp/gt r0,r2
    bt d_skip
d_draw:
    sts.l pr,@-r15
    add #-24,r15
    mov.w D38E,r0
    mov.w @(r0,r14),r12     ; player
    mov r2,r13              ; row
    mov r2,r4
    mov r12,r5
    mov.l D_MK,r0
    jsr @r0
    mov r15,r6
    mov.l D_CUR,r1
    add r12,r1
    mov.b @r1,r1
    mov #25,r6              ; normal colour
    cmp/eq r13,r1
    bf d_c
    mov #21,r6              ; highlighted
d_c:
    mov #32,r4              ; P1 x = 32 px (cell 4)
    tst r12,r12
    bt d_x
    mov.w D_X2,r4           ; P2 x = 224 px (cell 28)
d_x:
    mov r13,r5
    shll2 r5
    mov r5,r0
    shll r0
    add r0,r5               ; 12 * row
    add #64,r5              ; y = 64 + 12 * row px
    mov.l D_TX,r0
    jsr @r0
    mov r15,r7
    add #24,r15
    lds.l @r15+,pr
d_skip:
    add #4,r15
    mov.l @r15+,r11
    mov.l @r15+,r12
    mov.l @r15+,r13
    rts
    mov.l @r15+,r14
D392: .word 0x0392
D38E: .word 0x038E
D_X2: .word 224
    .align 4
D_ORIG: .long 0x8CB55B9E
D_MK:   .long MKSTR
D_CUR:  .long 0x8CE56926
D_TX:   .long TXTPX

; MKSTR(r4 = action row, r5 = player, r6 = buffer): "NAME    X Y " + 0
MKSTR:
    mov.l M_NAMES,r1
    mov r4,r0
    shll2 r0
    mov.l @(r0,r1),r1
    mov r6,r3
    add #8,r3
m_cpy:
    mov.b @r1+,r0
    tst r0,r0
    bt m_pad
    mov.b r0,@r6
    bra m_cpy
    add #1,r6
m_pad:
    mov #32,r0
m_pad2:
    cmp/hs r3,r6
    bt m_let
    mov.b r0,@r6
    bra m_pad2
    add #1,r6
m_let:
    mov.l M_CFG,r7
    mov r5,r0
    shll r0
    add r0,r7
    shll2 r0
    add r0,r7               ; cfg + 10p
    mova M_LET,r0
    mov r0,r2
    mov.l M_DEVT,r3
    add r5,r3
    mov.b @r3,r0
    cmp/eq #1,r0
    bf m_l0
    add #6,r2               ; arcade stick: Z / C
m_l0:
    mov #0,r3
m_l1:
    mov r3,r0
    mov.b @(r0,r7),r1
    cmp/eq r4,r1
    bf m_l2
    mov.b @(r0,r2),r0
    mov.b r0,@r6
    add #1,r6
    mov #32,r0
    mov.b r0,@r6
    add #1,r6
m_l2:
    add #1,r3
    mov r3,r0
    cmp/eq #6,r0
    bf m_l1
    mov #0,r0
    rts
    mov.b r0,@r6
    .align 4
M_NAMES: .long 0x8CD43D14
M_CFG:   .long 0x8CE569B8
M_DEVT:  .long 0x8CE4FDAC
M_LET:   .ascii "XYLABRXYZABC"
'''

# --- TXTPX(r4 = x px, r5 = y px, r6 = colour, r7 = string): copy of 0x8CB3635E without the *8 ---
SRC_TXTPX = r'''
TXTPX:
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov.l r12,@-r15
    mov.l r11,@-r15
    mov.l r10,@-r15
    mov.l r9,@-r15
    sts.l pr,@-r15
    add #-4,r15
    mov.l X_17E84,r2
    mov r4,r14
    mov r5,r11
    mov.b r6,@r15
    mov.b @r2,r3
    tst r3,r3
    bf/s x_end
    mov r7,r13
    mov.l X_AAB0,r3
    mov #1,r5
    jsr @r3
    mov #0,r4
    mov.l X_8364,r12
    mov.l X_6410,r0
    mov #-1,r2
    mov.l X_B318,r3
    mov r12,r6
    mov r12,r5
    mov r12,r7
    add #72,r5
    add #48,r6
    mov r12,r4
    add #24,r7
    mov.l r2,@(20,r5)
    mov.l r2,@(20,r6)
    mov.l r2,@(20,r7)
    mov.l r2,@(20,r4)
    .word 0xF308
    mov #8,r0
    .word 0xF537
    mov #63,r5
    .word 0xF637
    .word 0xF737
    .word 0xF437
    mov.b @r15,r0
    extu.b r0,r0
    and r0,r5
    jsr @r3
    mov #1,r4
    mov.l X_CEBC,r10
    bra x_test
    mov r12,r9
x_loop:
    extu.w r11,r5
    mov r13,r6
    mov.l X_6168,r0
    jsr @r0
    extu.w r14,r4
    mov #1,r7
    mov #4,r5
    mov r7,r6
    jsr @r10
    mov r9,r4
    add #1,r13
    add #8,r14
x_test:
    mov.b @r13,r2
    tst r2,r2
    bf x_loop
x_end:
    add #4,r15
    lds.l @r15+,pr
    mov.l @r15+,r9
    mov.l @r15+,r10
    mov.l @r15+,r11
    mov.l @r15+,r12
    mov.l @r15+,r13
    rts
    mov.l @r15+,r14
    .align 4
X_17E84: .long 0x8CE17E84
X_AAB0:  .long 0x8CD5AAB0
X_8364:  .long 0x8CE58364
X_6410:  .long 0x8CB36410
X_B318:  .long 0x8CD5B318
X_CEBC:  .long 0x8CD5CEBC
X_6168:  .long 0x8CB36168
'''
