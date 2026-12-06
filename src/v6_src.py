# SH-4 sources for SF3 3rd Strike DC v6: fresh pad read (-1 frame of input lag).
# Measured with v5: pdExecPeripheralServer runs at the start of the frame (main loop, ~line 4),
# but the game tick copies P1/P2 words 0x8CE4FDEE/F0 built by the vblank callback
# 0x8CB11A3C BEFORE that pdExec -> the tick always saw last frame's pad state.
# v6: the main loop's first call (0x8CD55D46, after pdExec, before the copy at 0x8CB111E8)
# goes through W_TOP, which re-runs only the word-building part of the vblank callback
# (0x8CB11A74..0x8CB11BF2) with interrupts masked and stores fresh words to FDEE/F0.
# The callback's tail at 0x8CB11BF2 jumps to TAIL, which returns early in that mode.
# Code in the unreferenced function 0x8CC3427C..0x8CC34642.

SRC = r'''
W_TOP:
    sts.l pr,@-r15
    mov.l T_ORIG,r0
    jsr @r0
    nop
    mov.l r0,@-r15
    .word 0x0102            ; stc sr,r1
    mov.l r1,@-r15
    mov.l T_F0,r2
    or r2,r1
    .word 0x410E            ; ldc r1,sr  (mask interrupts)
    mov.l T_FLAG,r0
    mov #1,r1
    mov.l r1,@r0
    bsr ENTRY
    nop
    mov.l T_FLAG,r0
    mov #0,r1
    mov.l r1,@r0
    mov.l @r15+,r1
    .word 0x410E            ; ldc r1,sr
    mov.l @r15+,r0
    lds.l @r15+,pr
    rts
    nop
    .align 4
T_ORIG: .long 0x8CD55D46
T_F0:   .long 0x000000F0
FLAG:   .long 0
T_FLAG: .long FLAG

; same register setup as the vblank callback prologue (without its counters / vsync flag)
ENTRY:
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov.l r12,@-r15
    mov.l r11,@-r15
    mov.l r10,@-r15
    mov.l r9,@-r15
    mov.l r8,@-r15
    sts.l pr,@-r15
    mov.l E_FDAC,r9
    mov.w E_400,r10
    mov.w E_200,r12
    mov.w E_100,r11
    mov #4,r8
    mov.l E_CONT,r0
    jmp @r0
    nop
E_400: .word 0x0400
E_200: .word 0x0200
E_100: .word 0x0100
    .align 4
E_FDAC: .long 0x8CE4FDAC
E_CONT: .long 0x8CB11A74

; reached by jmp from 0x8CB11BF2 (r13 = P1 word, r14 = P2 word)
TAIL:
    mov.l K_FDEE,r3
    mov.w r13,@r3
    mov.l K_FDF0,r2
    mov.w r14,@r2
    mov.l K_FLAG,r0
    mov.l @r0,r0
    tst r0,r0
    bf t_main
    mov.l K_DB8C,r1         ; vblank: original tail
    jsr @r1
    nop
    mov.l K_BFE,r0
    jmp @r0
    nop
t_main:
    lds.l @r15+,pr
    mov.l @r15+,r8
    mov.l @r15+,r9
    mov.l @r15+,r10
    mov.l @r15+,r11
    mov.l @r15+,r12
    mov.l @r15+,r13
    rts
    mov.l @r15+,r14
    .align 4
K_FDEE: .long 0x8CE4FDEE
K_FDF0: .long 0x8CE4FDF0
K_DB8C: .long 0x8CB4DB8C
K_BFE:  .long 0x8CB11BFE
K_FLAG: .long FLAG
'''
