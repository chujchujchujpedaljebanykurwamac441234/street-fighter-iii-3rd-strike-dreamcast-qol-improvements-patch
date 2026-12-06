# SH-4 sources for SF3 3rd Strike DC v4: BUTTON CONFIG. in the VERSUS pause menu
# Pause menu = screen 1 of table 0x8CCB9734 (0x8CB20A22), items = type-10 objects, type 0,
# menu id 0, player 0; row 1 depends on game mode byte 0x8CE569F4:
#   1 (versus) CHARACTER CHANGE (val 5), 5 RESTART (val 4), else BUTTON CONFIG. (val 1).
# v4, versus: CONTINUE / BUTTON CONFIG. / CHARACTER CHANGE / EXIT (rows 0..3), drawn in
# pixels (y = 92 + 12*row) so four rows fit in the pause box.

MODE = 0x8CE569F4

# In place of 0x8CB20A98..0x8CB20AFE (state 1, items after CONTINUE). CONTINUE's 3 stack
# args are still on the stack here (original popped them at 0x8CB20AFC).
SRC_PAUSE = r'''
P_ITEMS:
    mov.l Q_IT,r0
    jsr @r0
    nop
    bra EPI
    add #12,r15

; CUR2: cursor limit 2 (3 in versus) for 0x8CB2053A; called by bsr in place of its own bsr
CUR2:
    mov.l Q_MODE,r1
    mov.b @r1,r0
    cmp/eq #1,r0
    bf/s c2_j
    mov #2,r6
    mov #3,r6
c2_j:
    bra MOVE
    nop

; SEL(r0 = cursor) -> r0 = original row (0 CONTINUE, 1 row-1 action, 2 EXIT);
; versus: 1 -> BUTTON CONFIG. (does not return), 2 -> 1 (CHARACTER CHANGE), 3 -> 2 (EXIT)
SEL:
    mov.l Q_MODE,r1
    mov.b @r1,r1
    mov #1,r2
    cmp/eq r2,r1
    bf s_ret
    cmp/eq #1,r0
    bt s_cfg
    mov #2,r2
    cmp/ge r2,r0
    bf s_ret
    add #-1,r0
s_ret:
    rts
    nop
s_cfg:
    mov.l Q_SND,r0
    jsr @r0
    nop
    bra CFGPATH
    mov #3,r4

; EXROW -> r2 = cursor row of EXIT (2, versus 3); only r1/r2 touched
EXROW:
    mov.l Q_MODE,r1
    mov.b @r1,r1
    mov #1,r2
    cmp/eq r2,r1
    bf e_2
    rts
    mov #3,r2
e_2:
    rts
    mov #2,r2
    .align 4
Q_IT:   .long ITEMS
Q_MODE: .long 0x8CE569F4
Q_SND:  .long 0x8CB1367A
'''

# selection dispatch, in place of 0x8CB20B5C..0x8CB20B6E
SRC_SELCALL = r'''
    bsr SEL
    mov.b @r8,r0
    cmp/eq #0,r0
    bt ROW0
    cmp/eq #1,r0
    bt ROW1
    bra ROW2
    nop
    nop
'''

# ITEMS(r10 = item creator 0x8CB55C4C): creates the pause items after CONTINUE
SRC_ITEMS = r'''
ITEMS:
    sts.l pr,@-r15
    mov.l r8,@-r15
    mov.l J_MODE,r1
    mov.b @r1,r1
    mova T_ARC,r0
    mov r0,r8
    mov r1,r0
    cmp/eq #5,r0
    bf it_1
    add #12,r8
it_1:
    cmp/eq #1,r0
    bf it_lp
    add #24,r8
it_lp:
    mov.b @r8,r0
    cmp/eq #-1,r0
    bt it_end
    mov r0,r6
    mov.b @(1,r8),r0
    mov r0,r7
    mov.b @(3,r8),r0
    mov.l r0,@-r15          ; y (cells)
    mov.b @(2,r8),r0
    mov.l r0,@-r15          ; x (cells)
    mov #0,r0
    mov.l r0,@-r15          ; menu id 0
    mov #0,r4               ; player 0
    jsr @r10
    mov #0,r5               ; type 0
    add #12,r15
    bra it_lp
    add #4,r8
it_end:
    mov.l @r15+,r8
    lds.l @r15+,pr
    rts
    nop
    .align 4
J_MODE: .long 0x8CE569F4
; row, val, x, y  (0xFF ends)
T_ARC: .byte 2, 2, 22, 16, 1, 1, 17, 14, 0xFF, 0, 0, 0
T_RST: .byte 2, 2, 22, 16, 1, 4, 21, 14, 0xFF, 0, 0, 0
T_VS:  .byte 1, 1, 17, 14, 2, 5, 16, 15, 3, 2, 22, 16, 0xFF, 0, 0, 0

'''

# GDRAW: replaces the original string/draw tail 0x8CB55B9E..0x8CB55C0B of the item
# handler (same logic: value = cfg[10p + row] if 0x8CCCB948[type] == 1 else @0x214,
# string = 0x8CD43B78[12*type + value], cells -> px) and draws versus pause items
# (type 0, menu 0, mode 1) at y = 92 + 12*row px. Entered from PDRAW with r1 = type,
# r2 = row, r11 = colour, frame [4][r11][r12][r13][r14] of 0x8CB55B20.
SRC_GDRAW = r"""
GDRAW:
    mov.w G214,r0
    mov.b @(r0,r14),r3      ; value (< 128)
    mov.l G_TBL,r0
    mov.b @(r0,r1),r0
    cmp/eq #1,r0
    bf g_v
    mov.w G38E,r0
    mov.w @(r0,r14),r0
    mov r0,r3
    shll2 r0
    add r3,r0
    shll r0
    add r2,r0
    mov.l G_CFG,r3
    mov.b @(r0,r3),r3
g_v:
    mov r1,r0
    shll r0
    add r1,r0
    shll2 r0
    shll2 r0
    shll2 r3
    add r3,r0
    mov.l G_STR,r7
    mov.l @(r0,r7),r7
    exts.w r11,r6
    mov #102,r0
    mov.w @(r0,r14),r4
    shll2 r4
    shll r4
    mov #106,r0
    mov.w @(r0,r14),r5
    shll2 r5
    shll r5
    tst r1,r1
    bf g_go
    mov.w G390,r0
    mov.w @(r0,r14),r0
    cmp/eq #0,r0
    bf g_go
    mov.l G_MODE,r0
    mov.b @r0,r0
    cmp/eq #1,r0
    bf g_go
    mov r2,r5
    shll2 r5
    mov r5,r0
    shll r0
    add r0,r5
    add #92,r5
g_go:
    add #4,r15
    mov.l @r15+,r11
    mov.l @r15+,r12
    mov.l @r15+,r13
    mov.l G_TX,r0
    jmp @r0
    mov.l @r15+,r14
G214: .word 0x0214
G38E: .word 0x038E
G390: .word 0x0390
    .align 4
G_TBL:  .long 0x8CCCB948
G_CFG:  .long 0x8CE569B8
G_STR:  .long 0x8CD43B78
G_MODE: .long 0x8CE569F4
G_TX:   .long TXTPX
"""
