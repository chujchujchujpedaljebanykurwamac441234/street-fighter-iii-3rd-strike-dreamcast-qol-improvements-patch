# SH-4 sources for SF3 3rd Strike DC v25: BUTTON CONFIG. in the TRAINING pause menu.
# Training task (mode byte 0x8CE569F4 == 3) dispatcher 0x8CB22706, paused state @9 == 2 at
# 0x8CB2281A: [0x8CE56A32 ? 0x8CB229F0 (1P/2P PAUSE blink)] then 0x8CB22A60 = training pause
# (@10: 1 create items, 2 input, 3 QUIT TRAINING? dialog; returns 1 close, 2 TRAINING MENU).
# Items = type-10 objects (creator 0x8CB55C4C): string type 6 (CONTINUE / TRAINING MENU / EXIT).
# v25: CONTINUE / BUTTON CONFIG. / TRAINING MENU / EXIT (rows 0..3, pixel rows like versus).
# BUTTON CONFIG. runs the pause config screen 0x8CB20D6A on the same task object while CFGFLAG
# is set; its exit (0x8CB21046) sets @9 = 1 -> we put @9 = 2, @10 = 1 back (items rebuilt,
# cursor from 0x8CE5689D = 1 = BUTTON CONFIG.) and restore 0x8CE1787C +10/+16.

# in place of 0x8CB22AE0..0x8CB22B44 (old state 1 of 0x8CB22A60; entered by bt from 0x8CB22A8A)
SRC_NEAR = r'''
    mov.l N_TI,r0           ; state 1: create the items (TITEMS)
    jsr @r0
    mov r13,r4
    bra T_EPI0
    nop

; TP: called by bsr from 0x8CB2281A (r4 = r13 = task object); returns r0 like 0x8CB22A60
TP:
    mov.l N_FLAG,r0
    mov.l @r0,r0
    tst r0,r0
    bf tp_cfg
    sts.l pr,@-r15
    mov.l N_A32,r0
    mov.b @r0,r0
    tst r0,r0
    bt tp_1
    bsr T_BLINK
    mov r13,r4
tp_1:
    bsr T_PAUSE
    mov r13,r4
    lds.l @r15+,pr
    rts
    nop
tp_cfg:
    mov.l N_CR,r0
    jmp @r0
    mov r13,r4

; TSEL(r0 = cursor): 0 -> 0 CONTINUE, 1 -> BUTTON CONFIG. (enters config, leaves the pause
; function through its epilogue), 2 -> 1 TRAINING MENU, 3 -> 2 EXIT
TSEL:
    cmp/eq #1,r0
    bt ts_cfg
    mov #2,r1
    cmp/ge r1,r0
    bf ts_r
    add #-1,r0
ts_r:
    rts
    nop
ts_cfg:
    mov.l N_CE,r0
    jsr @r0
    nop
    bra T_EPI0
    nop
    .align 4
N_TI:   .long TITEMS
N_FLAG: .long CFGFLAG
N_A32:  .long 0x8CE56A32
N_CR:   .long CFGRUN
N_CE:   .long CFGENTER
'''

# selection dispatch of 0x8CB22A60 state 2, in place of 0x8CB22BA4..0x8CB22BB6
SRC_TSELCALL = r'''
    bsr TSEL
    mov.b @r10,r0
    cmp/eq #0,r0
    bt T_CONT
    cmp/eq #1,r0
    bt T_TMENU
    bra T_EXIT
    nop
    nop
'''

# far code (unreferenced function 0x8CB93D0C..0x8CB93F4A)
SRC_FAR = r'''
; TITEMS(r4 = task object): old state 1 + 4 items
TITEMS:
    sts.l pr,@-r15
    mov.l r13,@-r15
    mov.l r12,@-r15
    mov r4,r13
    mov.b @(10,r13),r0
    add #1,r0
    mov.l K_8B4,r1
    jsr @r1
    mov.b r0,@(10,r13)
    mov.l K_89D,r2          ; cursor = 0x8CE5689D
    mov.b @r2,r3
    mov.l K_926,r2
    mov.b r3,@r2
    mov.l K_8A8,r2
    mov #0,r0
    mov.b r0,@r2
    mov.b r0,@(1,r2)
    mov.b r0,@(2,r2)
    mov.b r0,@(3,r2)
    mova T_TR,r0
    mov r0,r12
ti_lp:
    mov.b @r12,r0
    cmp/eq #-1,r0
    bt ti_end
    mov r0,r6               ; row
    mov.b @(1,r12),r0
    mov r0,r7               ; value
    mov.b @(3,r12),r0
    mov.l r0,@-r15          ; y (cells)
    mov.b @(2,r12),r0
    mov.l r0,@-r15          ; x (cells)
    mov #0,r0
    mov.l r0,@-r15          ; menu id 0
    mov.b @(4,r12),r0
    mov r0,r5               ; string type
    mov.l K_C4C,r0
    jsr @r0
    mov #0,r4               ; player 0
    add #12,r15
    bra ti_lp
    add #5,r12
ti_end:
    mov.l @r15+,r12
    mov.l @r15+,r13
    lds.l @r15+,pr
    rts
    nop

; CFGENTER (r13 = task object): like the versus pause BUTTON CONFIG path 0x8CB20BD0
CFGENTER:
    sts.l pr,@-r15
    mov.l K_SND,r0
    jsr @r0
    nop
    mov.l K_87C,r1
    mov.l K_SAV,r2
    mov.b @(10,r1),r0
    mov.b r0,@r2
    mov r1,r3
    add #16,r3
    mov.b @r3,r0
    mov.b r0,@(1,r2)
    mov #3,r0
    mov.b r0,@(10,r1)
    mov.l K_8A8,r2
    mov #1,r0
    mov.b r0,@r2
    mov.b r0,@(1,r2)
    mov.b r0,@(2,r2)
    mov #0,r0
    mov.b r0,@(3,r2)
    mov.b r0,@(10,r13)      ; config screen state 0
    mov.l K_FLG,r1
    mov #1,r0
    mov.l r0,@r1
    lds.l @r15+,pr
    rts
    nop

; CFGRUN(r4 = task object): one frame of the pause config screen; on its exit back to the pause
CFGRUN:
    sts.l pr,@-r15
    mov.l r13,@-r15
    mov r4,r13
    mov.l K_D6A,r0
    jsr @r0
    nop
    mov.b @(9,r13),r0
    cmp/eq #2,r0
    bt cr_ret
    mov #2,r0
    mov.b r0,@(9,r13)
    mov #1,r0
    mov.b r0,@(10,r13)      ; training pause state 1: rebuild the items
    mov.l K_FLG,r1
    mov #0,r0
    mov.l r0,@r1
    mov.l K_87C,r1
    mov.l K_SAV,r2
    mov.b @r2,r0
    mov.b r0,@(10,r1)
    mov.b @(1,r2),r0
    add #16,r1
    mov.b r0,@r1
cr_ret:
    mov #0,r0
    mov.l @r15+,r13
    lds.l @r15+,pr
    rts
    nop
    .align 4
K_8B4:  .long 0x8CB208B4
K_89D:  .long 0x8CE5689D
K_926:  .long 0x8CE56926
K_8A8:  .long 0x8CE568A8
K_C4C:  .long 0x8CB55C4C
K_SND:  .long 0x8CB1367A
K_87C:  .long 0x8CE1787C
K_SAV:  .long SAV
K_FLG:  .long CFGFLAG
K_D6A:  .long 0x8CB20D6A
CFGFLAG: .long 0
SAV:    .long 0
; row, value, x, y (cells; y replaced by pixel rows in GDRAW), string type
T_TR:   .byte 0, 0, 20, 12, 6
        .byte 1, 1, 17, 13, 0
        .byte 2, 1, 18, 14, 6
        .byte 3, 2, 22, 16, 6
        .byte 0xFF
'''

# GDRAW predicate (appended after v4 ITEMS at 0x8CD62B90): T = 1 -> item drawn at pixel row
# 92 + 12*row. r1 = string type, r7 = string, r14 = item object. Uses r0 only.
SRC_PRED = r'''
PRED:
    mov.w P390,r0
    mov.w @(r0,r14),r0
    cmp/eq #0,r0
    bf p_no                 ; menu id 0 only
    mov.l P_MODE,r0
    mov.b @r0,r0
    cmp/eq #1,r0
    bf p_tr
    rts                     ; versus: every type-0 item (v4 behaviour)
    tst r1,r1
p_tr:
    cmp/eq #3,r0
    bf p_no                 ; training: type 6 items and BUTTON CONFIG.
    mov r1,r0
    cmp/eq #6,r0
    bt p_yes
    mov.l P_BC,r0
    rts
    cmp/eq r7,r0
p_yes:
    rts
    sett
p_no:
    rts
    clrt
P390:   .word 0x0390
    .align 4
P_MODE: .long 0x8CE569F4
P_BC:   .long 0x8CCCB95C
'''
