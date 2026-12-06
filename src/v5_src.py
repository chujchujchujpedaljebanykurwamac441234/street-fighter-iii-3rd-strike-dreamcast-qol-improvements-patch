# SH-4 sources for SF3 3rd Strike DC v5: DIAGNOSTIC input-lag logger (not for release).
# Every event appends an 8-byte entry to a ring buffer in unused BSS (tcp_disp.c area):
#   +0 u8 tag, +2 u16 SPG_STATUS (scanline in bits 0..9, vsync bit 13),
#   +4 u16 game vblank counter (0x8CE4FDF4), +6 u16 value
# Header 0x8CEE3FF0: 'LAGLOG05', +8 u32 write offset (& 0x7FF8), +12 u32 offset after
# the last fresh attack press (trigger). PREV attack bits at 0x8CEE3FE8.
# Code lives in the unreferenced function 0x8CC3427C..0x8CC34642.

HDR = 0x8CEE3FF0
BUF = 0x8CEE4000          # 32 KB = 4096 entries
PREV = 0x8CEE3FE8
FDEE = 0x8CE4FDEE         # P1 word built in vblank
FD9C = 0x8CE4FD9C         # P1 word the game tick uses
PD = 0x8CF08A68           # pdGetPeripheral(0)->on (raw buttons after pdExecPeripheralServer)

TAGS = {1: 'VBL_IN', 2: 'VBL_OUT', 3: 'PRESS', 4: 'LOOP_IN', 5: 'LOOP_OUT', 6: 'FEND_IN',
        7: 'FEND_OUT', 8: 'PDEXEC_IN', 9: 'PDEXEC_OUT', 10: 'KREND_IN', 11: 'KREND_OUT',
        12: 'KBEG_IN', 13: 'KBEG_OUT', 14: 'STARTRENDER', 15: 'FLIP', 16: 'TA_STATES', 17: 'SOF1>>16', 18: 'TA_DECIDE', 19: 'RESYNC'}

def wrapper(name, tag, target, val):
    """pool-called function wrapper: log tag (value = u16 @val), call target, log tag+1"""
    return r'''
%(n)s:
    sts.l pr,@-r15
    mov.l %(n)s_V,r1
    mov.w @r1,r1
    bsr LOG
    mov #%(t)d,r0
    mov.l %(n)s_T,r0
    jsr @r0
    nop
    mov.l r0,@-r15
    mov.l %(n)s_V,r1
    mov.w @r1,r1
    bsr LOG
    mov #%(t1)d,r0
    mov.l @r15+,r0
    lds.l @r15+,pr
    rts
    nop
    .align 4
%(n)s_T: .long 0x%(T)08X
%(n)s_V: .long 0x%(V)08X
''' % dict(n=name, t=tag, t1=tag + 1, T=target, V=val)

SRC_CORE = r'''
; LOG(r0 = tag, r1 = value); clobbers r0, r1 only; interrupts masked while writing
LOG:
    mov.l r2,@-r15
    mov.l r3,@-r15
    mov.l r4,@-r15
    .word 0x0402            ; stc sr,r4
    mov.l r4,@-r15
    mov.l K_F0,r2
    or r2,r4
    .word 0x440E            ; ldc r4,sr
    mov.l K_IDX,r2
    mov.l @r2,r3
    mov.w K_MASK,r4
    and r4,r3
    mov.l K_BUF,r4
    add r3,r4
    mov.b r0,@r4
    mov.l K_SPG,r0
    mov.l @r0,r0
    mov.w r0,@(2,r4)
    mov.l K_FC,r0
    mov.l @r0,r0
    mov.w r0,@(4,r4)
    mov r1,r0
    mov.w r0,@(6,r4)
    add #8,r3
    mov.w K_MASK,r4
    and r4,r3
    mov.l r3,@r2
    mov.l @r15+,r4
    .word 0x440E            ; ldc r4,sr
    mov.l @r15+,r4
    mov.l @r15+,r3
    rts
    mov.l @r15+,r2
K_MASK: .word 0x7FF8
    .align 4
K_F0:  .long 0x000000F0
K_IDX: .long 0x%(IDX)08X
K_BUF: .long 0x%(BUF)08X
K_SPG: .long 0xA05F810C
K_FC:  .long 0x8CE4FDF4

; vblank callback wrapper (original 0x8CB11A3C), detects fresh P1 attack presses
WVBL:
    sts.l pr,@-r15
    mov #0,r1
    bsr LOG
    mov #1,r0
    mov.l V_BLD,r0
    jsr @r0
    nop
    mov.l r0,@-r15
    mov.l V_FDEE,r1
    mov.w @r1,r1
    bsr LOG
    mov #2,r0
    mov.l V_FDEE,r1
    mov.w @r1,r1
    mov.w V_ATK,r0
    and r0,r1
    mov.l V_PREV,r2
    mov.l @r2,r3
    mov.l r1,@r2
    tst r3,r3
    bf v_done
    tst r1,r1
    bt v_done
    bsr LOG
    mov #3,r0
    mov.l V_HDR,r2
    mov.l @(8,r2),r3
    mov.l r3,@(12,r2)
v_done:
    mov.l V_HDR,r2
    mov.l V_M0,r1
    mov.l r1,@r2
    mov.l V_M1,r1
    mov.l r1,@(4,r2)
    mov.l @r15+,r0
    lds.l @r15+,pr
    rts
    nop
V_ATK: .word 0x03F0
    .align 4
V_BLD:  .long 0x8CB11A3C
V_FDEE: .long 0x%(FDEE)08X
V_PREV: .long 0x%(PREV)08X
V_HDR:  .long 0x%(HDR)08X
V_M0:   .ascii "LAGL"
V_M1:   .ascii "OG05"

; STARTRENDER (inside Kamui 0x8CD90C3A, reached by jmp, r2 = -1); returns to 0x8CD90C4C
SRS:
    mov.l S_REG,r1
    mov.l r2,@r1
    mov.l r0,@-r15
    mov r13,r1
    bsr LOG
    mov #14,r0
    mov.l @r15+,r0
    mov.l S_RET,r1
    jmp @r1
    nop
    .align 4
S_REG: .long 0xA05F8014
S_RET: .long 0x8CD90C4C

; FLIP (inside Kamui 0x8CD906A2, reached by jmp; leaf function -> keep pr); back to 0x8CD906AA
SFL:
    sts.l pr,@-r15
    mov r5,r12
    shll2 r12
    mov.l F_ST,r0
    mov.l r11,@(r0,r12)
    mov r5,r1
    bsr LOG
    mov #15,r0
    lds.l @r15+,pr
    mov.l F_RET,r0
    jmp @r0
    nop
    .align 4
F_ST:  .long 0x8CF28A6C
F_RET: .long 0x8CD906AA
''' % dict(IDX=HDR + 8, BUF=BUF, FDEE=FDEE, PREV=PREV, HDR=HDR)
SRC = SRC_CORE \
    + wrapper('W_LOOP', 4, 0x8CD55D46, FD9C) \
    + wrapper('W_FEND', 6, 0x8CD5A50E, FD9C) \
    + wrapper('W_PD', 8, 0x8CD564F2, PD) \
    + wrapper('W_KR', 10, 0x8CD75340, FD9C) \
    + wrapper('W_KB', 12, 0x8CD74E00, FD9C)
