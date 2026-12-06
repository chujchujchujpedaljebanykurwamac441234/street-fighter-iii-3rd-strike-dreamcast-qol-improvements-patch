# SH-4 sources for SF3 3rd Strike DC BUTTON CONFIG v1
SRC_INPUT = r'''
; INPUT(r4 = menu) - OPTION > BUTTON CONFIG per-frame input for both players
INPUT:
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov.l r12,@-r15
    mov.l r11,@-r15
    mov.l r10,@-r15
    sts.l pr,@-r15
    mov r4,r14
    mov #0,r13
i_loop:
    mov.l I_PADS,r1
    mov r13,r0
    shll2 r0
    add r0,r1
    mov.w @r1,r10          ; held (raw menu bits)
    mov.w @(2,r1),r0       ; previous frame
    not r0,r0
    and r10,r0
    mov r0,r11             ; new presses
    mov.l I_CUR,r12
    add r13,r12            ; &cursor[p]
    mov.w I_START,r1
    tst r1,r11
    bt i_nostart
    mov.l I_A04,r1         ; fake "B pressed on EXIT" -> original exit path
    mov.w I_BBIT,r0
    mov.w r0,@r1
    mov.l I_CUR,r1         ; both cursors on EXIT (valid original state)
    mov #8,r0
    mov.b r0,@r1
    mov.b r0,@(1,r1)
    mov r14,r4
    mov r13,r5
    mov.l I_EXIT,r0
    jsr @r0
    nop
    bra i_done
    nop
i_nostart:
    mov r13,r4
    mov #0,r5
    mov.l I_REP,r0
    jsr @r0
    nop
    tst #1,r0
    bt i_noup
    mov.b @r12,r1
    add #-1,r1
    cmp/pz r1
    bt i_mv
    bra i_mv
    mov #10,r1
i_noup:
    tst #2,r0
    bt i_nomove
    mov.b @r12,r1
    add #1,r1
    mov #10,r2
    cmp/gt r2,r1
    bf i_mv
    mov #0,r1
i_mv:
    mov.b r1,@r12
    mov.l I_SNDMV,r0
    jsr @r0
    nop
i_nomove:
    mov.l I_CFG,r5         ; r5 = cfg + 10p
    mov r13,r0
    shll r0
    add r0,r5
    shll2 r0
    add r0,r5
    mov.w I_BTNS,r1
    and r11,r1
    tst r1,r1
    bt i_nobtn
    mov #0,r2              ; slot
    mov #16,r3             ; bit
i_find:
    tst r3,r1
    bf i_found
    add #1,r2
    bra i_find
    shll r3
i_found:
    mov.b @r12,r6          ; row = action
    mov r2,r0
    mov.b @(r0,r5),r7      ; old action of pressed button
    bsr REPL               ; buttons on this row get the old action (swap)
    nop
    mov r2,r0
    bra i_sound
    mov.b r6,@(r0,r5)
i_nobtn:
    mova I_HOLD,r0
    add r13,r0
    mov r0,r3
    mov #8,r1
    tst r1,r10
    bf i_held
    mov #0,r0
    bra i_next
    mov.b r0,@r3
i_held:
    mov.b @r3,r0
    extu.b r0,r0
    cmp/eq #60,r0
    bt i_next
    add #1,r0
    mov.b r0,@r3
    cmp/eq #60,r0
    bf i_next
    mov.b @r12,r6
    bsr REPL
    mov #11,r7             ; NONE
i_sound:
    mov.l I_SNDCH,r0
    jsr @r0
    nop
i_next:
    add #1,r13
    mov r13,r0
    cmp/eq #2,r0
    bf i_loop
i_done:
    lds.l @r15+,pr
    mov.l @r15+,r10
    mov.l @r15+,r11
    mov.l @r15+,r12
    mov.l @r15+,r13
    rts
    mov.l @r15+,r14
; REPL: cfg r5, every slot holding action r6 gets r7 (uses r0,r1)
REPL:
    mov #0,r0
r_lp:
    mov.b @(r0,r5),r1
    cmp/eq r6,r1
    bf r_nx
    mov.b r7,@(r0,r5)
r_nx:
    add #1,r0
    cmp/eq #6,r0
    bf r_lp
    rts
    nop
I_START: .word 0x0400
I_BBIT:  .word 0x0100
I_BTNS:  .word 0x03F0
    .align 4
I_PADS:  .long 0x8CE4FDF8
I_CUR:   .long 0x8CE56926
I_A04:   .long 0x8CE56A04
I_EXIT:  .long 0x8CB1EE2C
I_REP:   .long 0x8CB208EE
I_SNDMV: .long 0x8CB13676
I_SNDCH: .long 0x8CB1367E
I_CFG:   .long 0x8CE569B8
I_HOLD:  .long 0
'''

SRC_TEXT_A = r'''
; TEXT(r4 = obj) - replaces 0x8CB5A30E. Head: row index, name copy.
TEXT:
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov.l r12,@-r15
    sts.l pr,@-r15
    add #-24,r15
    mov r4,r14
    mov.w P_W96,r0
    mov.w @(r0,r14),r1     ; group
    mov.w P_W38E,r0
    mov.w @(r0,r14),r2     ; player
    mov r2,r3
    shll2 r3
    add r2,r3              ; 5p
    mov #120,r0
    cmp/ge r0,r1
    bt t_val
    shll r3                ; 10p
    add #-80,r1
    sub r3,r1
    mov r1,r0
    cmp/eq #9,r0
    bf t_row
    bra t_row
    mov #31,r1             ; header (value objects give at most 15)
t_val:
    mov r2,r0
    shll r0
    add r0,r3              ; 7p
    add #-111,r1
    sub r3,r1
t_row:
    mov r1,r0
    mov.b r0,@(4,r14)      ; row index used for the cursor highlight
    mov r15,r6
    mov #10,r3
    cmp/gt r3,r1
    bt t_tail
    mov.l T_NAMES,r3
    shll2 r0
    mov.l @(r0,r3),r3
t_cpy:
    mov.b @r3+,r0
    tst r0,r0
    bt t_pad
    mov.b r0,@r6
    bra t_cpy
    add #1,r6
    .align 4
T_NAMES: .long 0x8CD43D14
'''

SRC_TEXT_C = r'''
; TEXT part C (0x8CB5A3A4, between the shared literal pool and the glyph loop): pad name to 8 chars
t_pad:
    mov r15,r3
    add #8,r3
    mov #32,r0
t_pad2:
    cmp/hs r3,r6
    bt t_tail
    mov.b r0,@r6
    bra t_pad2
    add #1,r6
t_tail:
    mov.l T_TAIL,r0
    jmp @r0
    nop
    .align 4
T_TAIL:  .long TAIL
'''

SRC_TEXT_B = r'''
; TEXT tail: r1 = row (0..10 action, 31 header, else empty), r2 = player, r6 = write ptr, r14 = obj
TAIL:
    mov r1,r0
    cmp/eq #31,r0
    bf t_nh
    mov.l T_PL1,r5         ; "PLAYER 1" (+12 = "PLAYER 2")
    tst r2,r2
    bt t_build
    bra t_build
    add #12,r5
t_nh:
    mov #10,r3
    cmp/gt r3,r1
    bt t_end
    mov.l T_CFG,r7
    mov r2,r0
    shll r0
    add r0,r7
    shll2 r0
    add r0,r7              ; cfg + 10p
    mov.l T_DEVT,r3
    add r2,r3
    mov.b @r3,r3
    mova T_LET,r0
    mov r0,r12
    mov r3,r0
    cmp/eq #1,r0
    bf t_l0
    add #6,r12             ; arcade stick: Z / C
t_l0:
    mov #0,r13
t_l1:
    mov r13,r0
    mov.b @(r0,r7),r3
    cmp/eq r1,r3
    bf t_l2
    mov.b @(r0,r12),r0
    mov.b r0,@r6
    add #1,r6
    mov #32,r0
    mov.b r0,@r6
    add #1,r6
t_l2:
    add #1,r13
    mov r13,r0
    cmp/eq #6,r0
    bf t_l1
t_end:
    mov #0,r0
    mov.b r0,@r6
    mov r15,r5
t_build:
    mov.l r13,@-r15
    mov.l r12,@-r15
    mov r14,r4
    mov #0,r6
    mov #0,r12
    mov #0,r1
    mov #8,r13
    mov.l T_BUILD,r0
    jsr @r0
    nop
    add #24,r15
    lds.l @r15+,pr
    mov.l @r15+,r12
    mov.l @r15+,r13
    rts
    mov.l @r15+,r14
    .align 4
T_PL1:   .long 0x8CCCDF18
T_CFG:   .long 0x8CE569B8
T_DEVT:  .long 0x8CE4FDAC
T_BUILD: .long 0x8CB5A40E
T_LET:  .ascii "XYLABRXYZABC"
'''
