# SH-4 sources for SF3 3rd Strike DC v7: start rendering as soon as the scene is complete
# (-1 more frame). Kamui (direct TA mode, 4 scene slots on 2 framebuffers, states at
# 0x8CF28A6C: 2 TA, 3 TA done, 4 rendering, 5 rendered, 7 shown) only started the render
# in the vblank handler (0x8CD90CC0 -> 0x8CD90A4A), although the TA finishes mid-frame.
# v7 wraps the TA-end handler 0x8CD9101E (called from the Holly IRQ dispatcher when all
# lists are done; sets the slot's state to 3) and calls 0x8CD90A4A right away when it is
# safe: renderer idle (0x8CF28928 == 0), no special modes (0x8CF28A98/9C == 0), no slot
# rendering or waiting for flip (no state 4/5), this slot is 3 and the previous slot is
# the one shown (7) -> the target framebuffer (slot & 1) is not on screen.
# The render-done IRQ then marks it 5 and the vblank handler flips it at the next vblank.

SRC = r'''
TAW:
    sts.l pr,@-r15
    mov.l A_84,r3           ; original first three instructions of 0x8CD9101E
    mov.l A_6C,r1
    mov.l @r3,r0
    mov.l A_CONT,r2
    jsr @r2
    nop
    mov.l A_928,r1
    mov.l @r1,r0
    tst r0,r0
    bf ta_ret
    mov.l A_A98,r1
    mov.l @r1,r0
    tst r0,r0
    bf ta_ret
    mov.l A_A9C,r1
    mov.l @r1,r0
    tst r0,r0
    bf ta_ret
    mov.l A_6C,r4
    mov #0,r5
ta_loop:
    mov r5,r0
    shll2 r0
    mov.l @(r0,r4),r1
    mov #4,r2
    cmp/eq r2,r1
    bt ta_ret
    mov #5,r2
    cmp/eq r2,r1
    bt ta_ret
    add #1,r5
    mov #4,r2
    cmp/ge r2,r5
    bf ta_loop
    mov.l A_84,r1
    mov.l @r1,r0
    and #3,r0
    mov r0,r5
    shll2 r0
    mov.l @(r0,r4),r1
    mov #3,r2
    cmp/eq r2,r1
    bf ta_ret
    mov r5,r0
    add #-1,r0
    and #3,r0
    shll2 r0
    mov.l @(r0,r4),r1
    mov #7,r2
    cmp/eq r2,r1
    bf ta_ret
    mov.l A_STR,r0
    jsr @r0
    nop
ta_ret:
    lds.l @r15+,pr
    rts
    nop
    .align 4
A_84:   .long 0x8CF28A84
A_6C:   .long 0x8CF28A6C
A_CONT: .long 0x8CD91024
A_928:  .long 0x8CF28928
A_A98:  .long 0x8CF28A98
A_A9C:  .long 0x8CF28A9C
A_STR:  .long 0x8CD90A4A
'''
