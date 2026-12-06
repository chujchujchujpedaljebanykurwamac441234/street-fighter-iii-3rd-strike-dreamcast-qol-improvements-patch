# SH-4 sources for SF3 3rd Strike DC v23 DIAG = v22 + FIT gate: an early render is started only
# if TA-end line + last render time (lines) + 12 < vblank-in line (240p: 258), else reason 8 and
# the scene goes the normal (v6) way - no lost game frame; light frame for resync = FIT too.
# --- v22: = v21 + W (slot 96): for the TA end before a slow
# frame: TAW reason r6 (0 early start, 1 busy 928, 2 A98, 3 A9C, 4 a slot rendering, 5 cur slot
# not 3, 6 FB shown, 7 a slot rendered-not-shown), state[0..3], cur slot - one hex digit each.
# --- v21: = v20 + checkpoints on a slow frame, each
# (vblanks since previous TA end)<<12 | line: A after scene end (pool 0x8CD5A65C), B after pdExec
# (0x8CD5A660), C after loop-top call, D before Kamui 0x8CD75340 (0x8CD5A648). O_* filled by make.
# --- v20: = v19 + slow-frame details: TS (52) = line where
# the game tick starts (after the loop-top call, W_TS on pool 0x8CB1126C), on a slow frame
# SA (56) = its TA-end line, ST (60) = its tick start line; LASTV resynced on pause exit.
# --- v19: (= v18 with SL/DV instead of FT/FS:
# SL = TA ends 2+ vblanks after the previous one = slowdown frames, DV = max vblanks between
# TA ends; LASTT slot now holds the previous vblank counter). Variant NOEARLY: no early start
# and no resync = v6 behaviour with the same counters. Based on v18 = v16 (v13 early render policy) + on-screen stats
# in every pause menu (see STAT / STATSX comments below). Generated from v13_src.src(False).
TEMPLATE = r'''
W_RS:
    mov.l S_RS,r1
    mov.l @r1,r0
    tst r0,r0
    bt rs_done
    mov #0,r0
    mov.l r0,@r1
    mov.l S_ST,r2           ; diag: R++
    mov.l @(8,r2),r0
    add #1,r0
    mov.l r0,@(8,r2)
    mov.l S_7C,r4           ; &state[cur]: the scene whose TA just ended
    mov.l @r4,r4
    shll2 r4
    mov.l S_6C,r5
    add r5,r4
    mov.l S_FC,r1
    mov.w @r1,r6
    mov #4,r7
rs_wait:                    ; wait until it is on screen (7), at most 4 vblanks
    mov.l @r4,r0
    cmp/eq #7,r0
    bt rs_ok
    mov.w @r1,r0
    sub r6,r0
    extu.w r0,r0
    cmp/hs r7,r0
    bf rs_wait
rs_ok:
rs_done:                    ; original 0x8CD75012..0x8CD75018
    mov.l S_7C,r3
    mov.l @r3,r2
    add #1,r2
    rts
    mov.l r2,@r3
    .align 4
S_RS:  .long RESYNC
S_FC:  .long 0x8CE4FDF4
S_7C:  .long 0x8CF28A7C
S_6C:  .long 0x8CF28A6C
S_ST:  .long STATS
RESYNC: .long 0
BLOCKS: .long 0
THRESH: .long 60

TAW:
    sts.l pr,@-r15
    mov.l A_84,r3           ; original first three instructions of 0x8CD9101E
    mov.l A_6C,r1
    mov.l @r3,r0
    mov.l A_CONT,r2
    jsr @r2
    nop
    mov.l A_84,r1
    mov.l @r1,r5
    mov #1,r6
    mov.l A_928,r1
    mov.l @r1,r0
    tst r0,r0
    bf ta_no
    mov #2,r6
    mov.l A_A98,r1
    mov.l @r1,r0
    tst r0,r0
    bf ta_no
    mov #3,r6
    mov.l A_A9C,r1
    mov.l @r1,r0
    tst r0,r0
    bf ta_no
    mov #4,r6
    mov.l A_6C,r4
    mov #0,r7
ta_loop:
    mov r7,r0
    shll2 r0
    mov.l @(r0,r4),r1
    mov #4,r2
    cmp/eq r2,r1
    bt ta_busy
    mov #5,r2
    cmp/eq r2,r1
    bt ta_old
    add #1,r7
    mov #4,r2
    cmp/ge r2,r7
    bf ta_loop
    mov #5,r6
    mov r5,r0
    and #3,r0
    shll2 r0
    mov.l @(r0,r4),r1
    mov #3,r2
    cmp/eq r2,r1
    bf ta_no
    mov #6,r6
    mov r5,r0
    and #1,r0
    shll2 r0
    mov.l A_A54,r1
    mov.l @(r0,r1),r1
    mov.l A_938,r2
    mov.l @r2,r2
    add r2,r1
    mov.l A_SOF1,r2
    mov.l @r2,r2
    cmp/eq r1,r2
    bt ta_no
    mov #8,r6               ; v23: start early only if the render will finish before vblank-in
    bsr FIT
    nop
    bf ta_no
    mov.l A_BL,r1           ; starting early: reset the old-phase counter
    mov #0,r0
    mov.l r0,@r1
    mov.l A_STR,r0
    jsr @r0
    nop
    bra ta_end
    mov #0,r6
ta_old:                     ; old phase, previous scene already rendered (5)
    mov #7,r6
    bsr FIT                 ; v23: a light frame = one whose early render would fit
    nop
    mov.l A_BL,r1
    bf ta_bad
    mov.l @r1,r0
    add #1,r0
    mov.w A_GOOD,r3
    cmp/hs r3,r0
    bf ta_cnt
    mov.l A_RS,r2           ; enough light frames in a row: go back to the early phase
    mov #1,r3
    mov.l r3,@r2
ta_bad:
    mov #0,r0
ta_cnt:
    mov.l r0,@r1
    bra ta_no
    nop
ta_busy:                    ; previous render still running: heavy frames
    mov.l A_BL,r1
    mov #0,r0
    mov.l r0,@r1
ta_no:
ta_end:
    bsr STAT
    nop
    lds.l @r15+,pr
    rts
    nop
A_3FF:  .word 0x3FF
A_GOOD: .word 120
    .align 4
A_SPG:  .long 0xA05F810C
A_84:   .long 0x8CF28A84
A_6C:   .long 0x8CF28A6C
A_CONT: .long 0x8CD91024
A_928:  .long 0x8CF28928
A_A98:  .long 0x8CF28A98
A_A9C:  .long 0x8CF28A9C
A_STR:  .long 0x8CD90A4A
A_A54:  .long 0x8CF28A54
A_938:  .long 0x8CF28938
A_SOF1: .long 0xA05F8050
A_BL:   .long BLOCKS
A_RS:   .long RESYNC

; ---- diag: per-TA-end statistics (r6 = TAW decision: 0 early start, 1..7 blocked) ----
; STATS: 0 E early starts, 4 F fallbacks (blocked right after an early start), 8 R resyncs,
; 12 RMAX max render time (TMU0 ticks, Kamui 0x8CF64684+68), 16 FT ticks between TA ends,
; 20 LMAX max TA-end line, 24 FL line / 28 FS reason / 32 FR render time at the last fallback,
; 36 PSEEN (pause drawn this frame), 40 INP (in pause), 44 PH (early phase), 48 LASTT
; FIT: T = 1 if a render started now (TA end) would finish before vblank-in:
; line + last render ticks * 5/256 (~50 ticks per line) + 12 < SPG_VBLANK vbstart. r0-r3.
FIT:
    mov.l F_SPG,r2
    mov.l @r2,r2
    mov.w F_3FF,r3
    and r3,r2
    mov.l F_RT,r0
    mov.l @r0,r0
    mov r0,r1
    shll2 r0
    add r1,r0
    shlr8 r0
    add r0,r2
    add #12,r2
    mov.l F_VBL,r0
    mov.l @r0,r0
    and r3,r0
    rts
    cmp/hi r2,r0
F_3FF:  .word 0x3FF
    .align 4
F_SPG:  .long 0xA05F810C
F_RT:   .long 0x8CF646C8
F_VBL:  .long 0xA05F80DC

STAT:
    mov.l T_ST,r7
    mov.l @(36,r7),r0
    tst r0,r0
    bt st_np
    mov #0,r0
    mov.l r0,@(36,r7)
    mov #1,r0
    rts
    mov.l r0,@(40,r7)
st_np:
    mov.l @(40,r7),r0
    tst r0,r0
    bt st_go
    mov #0,r0               ; first frame after the pause: clear the counters
    mov.l r0,@(40,r7)
    mov.l r0,@(44,r7)
    mov #9,r1
    mov r7,r2
st_clr:
    mov.l r0,@r2
    dt r1
    bf/s st_clr
    add #4,r2
    mov.l T_FC,r2
    mov.w @r2,r2
    mov.l r2,@(48,r7)
st_go:
    mov.l T_SPG,r1
    mov.l @r1,r1
    mov.w T_3FF,r2
    and r2,r1               ; r1 = TA end line
    mov.l @(20,r7),r0
    cmp/hs r1,r0
    bt st_l
    mov.l r1,@(20,r7)
st_l:
    mov.l T_RT,r2
    mov.l @r2,r2            ; r2 = last render time
    mov.l @(12,r7),r0
    cmp/hs r2,r0
    bt st_r
    mov.l r2,@(12,r7)
st_r:
    mov.l T_FC,r3           ; vblanks since the previous TA end (1 = full speed)
    mov.w @r3,r3
    mov.l @(48,r7),r0
    mov.l r3,@(48,r7)
    sub r0,r3
    extu.w r3,r3
    mov.l @(16,r7),r0       ; DV = max of it
    cmp/hs r3,r0
    bt st_d
    mov.l r3,@(16,r7)
st_d:
    mov #2,r0
    cmp/hs r0,r3
    bf st_s
    mov.l @(28,r7),r0       ; SL = TA ends that came 2+ vblanks after the previous one
    add #1,r0
    mov.l r0,@(28,r7)
    mov.l r1,@(56,r7)       ; SA = TA end line of that frame
    mov r7,r2               ; copy checkpoints A,B,C,D of this slow frame to 80..92
    add #64,r2
    mov.l @r2,r0
    mov.l r0,@(16,r2)
    mov.l @(4,r2),r0
    mov.l r0,@(20,r2)
    mov.l @(52,r7),r0
    mov.l r0,@(24,r2)
    mov.l @(12,r2),r0
    mov.l r0,@(28,r2)
    mov.l @(60,r7),r0       ; W = reason/slot states of the TA end before (whose scene was late)
    mov.l r0,@(32,r2)
st_s:                       ; slot 60 = reason r6 | state[0..3] | cur, one hex digit each
    mov.l T_6C,r2
    mov r6,r3
    mov.l @r2,r0
    shll2 r3
    shll2 r3
    or r0,r3
    mov.l @(4,r2),r0
    shll2 r3
    shll2 r3
    or r0,r3
    mov.l @(8,r2),r0
    shll2 r3
    shll2 r3
    or r0,r3
    mov.l @(12,r2),r0
    shll2 r3
    shll2 r3
    or r0,r3
    mov.l @(16,r2),r0       ; 0x8CF28A7C = cur slot
    shll2 r3
    shll2 r3
    or r0,r3
    mov.l r3,@(60,r7)
    tst r6,r6
    bf st_nr
    mov.l @r7,r0
    add #1,r0
    mov.l r0,@r7
    mov #1,r0
    rts
    mov.l r0,@(44,r7)
st_nr:
    mov.l @(44,r7),r0
    tst r0,r0
    bt st_ret
    mov #0,r0
    mov.l r0,@(44,r7)
    mov.l @(4,r7),r0
    add #1,r0
    mov.l r0,@(4,r7)
    mov.l r1,@(24,r7)
    mov.l r2,@(32,r7)
st_ret:
    rts
    nop
T_3FF:  .word 0x3FF
    .align 4
T_ST:   .long STATS
T_SPG:  .long 0xA05F810C
T_RT:   .long 0x8CF646C8
T_FC:   .long 0x8CE4FDF4
T_6C:   .long 0x8CF28A6C

; ---- diag: pause menu item text hook (GDRAW tail -> STATSX instead of TXTPX) ----
; type 0 row 0 item: also draw 3 stat lines at x 32, y 172/184/196 px
STATSX:
    tst r1,r1
    bf sx_tx
    tst r2,r2
    bf sx_tx
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l r5,@-r15
    mov.l r6,@-r15
    mov.l r7,@-r15
    mov.l r8,@-r15
    mov.l r9,@-r15
    add #-40,r15
    mov.l X_ST,r0
    mov #1,r1
    mov.l r1,@(36,r0)       ; PSEEN
    mov.l X_F1,r9
    mov #3,r8
sx_line:
    mov r9,r4
    bsr FMT
    mov r15,r6
    mov r4,r9
    mov r8,r5
    shll2 r5
    mov r5,r0
    shll r0
    add r0,r5
    neg r5,r5
    mov.w X_Y,r0
    add r0,r5               ; y = 208 - 12 * r8
    mov #32,r4
    mov #25,r6
    mov.l X_TX,r0
    jsr @r0
    mov r15,r7
    dt r8
    bf sx_line
    add #40,r15
    mov.l @r15+,r9
    mov.l @r15+,r8
    mov.l @r15+,r7
    mov.l @r15+,r6
    mov.l @r15+,r5
    mov.l @r15+,r4
    lds.l @r15+,pr
sx_tx:
    mov.l X_TX,r0
    jmp @r0
    nop

; FMT(r4 = format, r6 = buffer) -> r4 after the format's 0. Bytes >= 32 are copied;
; n < 32 = n hex digits of STATS[next byte].
FMT:
    mov.l X_ST,r5
fm_loop:
    mov.b @r4+,r0
    extu.b r0,r0
    tst r0,r0
    bt fm_end
    mov #32,r1
    cmp/hs r1,r0
    bf fm_num
    mov.b r0,@r6
    bra fm_loop
    add #1,r6
fm_num:
    mov r0,r1
    mov.b @r4+,r0
    extu.b r0,r0
    mov.l @(r0,r5),r2
    add r1,r6
    mov r6,r3
fm_dig:
    mov r2,r0
    and #15,r0
    add #48,r0
    mov #58,r7
    cmp/ge r7,r0
    bf fm_d
    add #7,r0
fm_d:
    add #-1,r3
    mov.b r0,@r3
    shlr2 r2
    shlr2 r2
    dt r1
    bf fm_dig
    bra fm_loop
    nop
fm_end:
    rts
    mov.b r0,@r6
X_Y:    .word 208
    .align 4
X_ST:   .long STATS
X_F1:   .long F1
X_TX:   .long 0x8CD62AE0
STATS:  .long 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
F1:     .ascii "E"
        .byte 4, 0
        .ascii " F"
        .byte 4, 4
        .ascii " R"
        .byte 4, 8, 0
        .ascii "SL"
        .byte 4, 28
        .ascii " DV"
        .byte 2, 16
        .ascii " SA"
        .byte 3, 56
        .ascii " W"
        .byte 6, 96, 0
        .ascii "A"
        .byte 4, 80
        .ascii " B"
        .byte 4, 84
        .ascii " C"
        .byte 4, 88
        .ascii " D"
        .byte 4, 92, 0

    .align 4
W_TS:
    sts.l pr,@-r15
    mov.l K_TOP,r0
    jsr @r0
    nop
    mov #52,r1              ; C = after the loop-top call (game tick starts)
    bsr REC
    nop
    lds.l @r15+,pr
    rts
    nop
K_3FF:  .word 0x3FF
    .align 4
K_TOP:  .long W_TOP
K_SPG:  .long 0xA05F810C
K_ST:   .long STATS

; REC: STATS[r1] = (vblanks since the last TA end) << 12 | current SPG line. Keeps r0, r2, r3
; (the loop-top call returns a value in r0 - clobbering it crashed v21 at boot).
REC:                        ; preserves r0-r3
    mov.l r0,@-r15
    mov.l r2,@-r15
    mov.l r3,@-r15
    mov.l R_SPG,r2
    mov.l @r2,r2
    mov.w R_3FF,r3
    and r3,r2
    mov.l R_FCV,r3
    mov.w @r3,r3
    mov.l R_ST,r0
    mov.l @(48,r0),r0
    sub r0,r3
    shll8 r3
    shll2 r3
    shll2 r3
    or r3,r2
    mov.l R_ST,r0
    add r1,r0
    mov.l r2,@r0
    mov.l @r15+,r3
    mov.l @r15+,r2
    rts
    mov.l @r15+,r0

W_CA:                       ; A = after the scene end (frame-end Kamui call, wraps W_SYNC)
    sts.l pr,@-r15
    mov.l O_CA,r0
    jsr @r0
    nop
    mov #64,r1
    bra c_ret
    nop
W_CB:                       ; B = after pdExec (wraps W_PD)
    sts.l pr,@-r15
    mov.l O_CB,r0
    jsr @r0
    nop
    mov #68,r1
c_ret:
    bsr REC
    nop
    lds.l @r15+,pr
    rts
    nop
W_CD:                       ; D = game tick done, before Kamui 0x8CD75340 (wraps W_KR)
    sts.l pr,@-r15
    mov #76,r1
    bsr REC
    nop
    mov.l O_CD,r0
    jsr @r0
    nop
    lds.l @r15+,pr
    rts
    nop
    .align 4
O_CA:   .long 0
O_CB:   .long 0
O_CD:   .long 0
R_SPG:  .long 0xA05F810C
R_ST:   .long STATS
R_FCV:  .long 0x8CE4FDF4
R_3FF:  .word 0x3FF
'''

def src(diag):
    assert not diag
    return TEMPLATE
