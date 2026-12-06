# v24 = v13 policy + FIT gate (HW-verified in v23 diag 2026-12-06: no slowdown on supers).
# 240p frame is 263 lines, vblank-in at 258: an early render started after ~line 165 in a super
# missed the vblank and Kamui 0x8CD74E00 waited for it = lost game frame. Now such a scene goes
# the normal (v6) way, and the resync happens only after 120 frames that would fit.
# SH-4 sources for SF3 3rd Strike DC v13 (= v11 + safer resync policy):
# v11 on HW: slowdown during super animations (v6 has none) - heavy frames make the early
# render miss the vblank. v13: BLOCKS is now a streak of light old-phase frames (previous
# scene already rendered (5) when this TA ends, TA end before line 250 -> render fits before
# the vblank); a still-running render (4) or a late TA end resets it. RESYNC after 120 in a row
# (THRESH unused). So after heavy frames the game stays in the safe phase until 2 s are light.
# --- v11 notes:
# early render start (v8) + one-time phase resync.
# v11 fix: v10 diag showed the TA lists of a scene are closed INSIDE Kamui 0x8CD74E00 (it sends
# the end-of-list blocks, waits for TA done, then advances the slot and opens the next one at
# 0x8CD75012+). So the resync wait (W_RS) is hooked at 0x8CD75012: the scene is TA-done (3), no
# slot is open, so the vblank handler flips the previous scene and renders this one; W_RS waits
# until this scene is on screen (state 7, max 4 vblanks). From then on the next scene's TA end
# finds nothing pending and TAW starts its render immediately.
# v8 diag showed the early start can never engage by itself: in the original pipeline the
# previous scene is always rendered-but-not-flipped (5) when the TA finishes, and the target
# FB (slot & 1) is on screen. The phase only changes after a frame without a new scene.
# v9: TAW counts TA ends blocked while a slot is 5 (old phase); after THRESH (60, doubled
# after every resync up to 3600, so a failing hardware case cannot stutter often) it sets
# RESYNC; W_SYNC (in front of 0x8CD74E00) then waits for one extra vblank
# (one repeated frame, once), after which the early start engages and stays (the flipped
# previous slot is then on screen while the next one renders).
# Lines starting with '%%' are only assembled in the diagnostic build (logger present).

TEMPLATE = r'''
W_RS:
    mov.l S_RS,r1
    mov.l @r1,r0
    tst r0,r0
    bt rs_done
    mov #0,r0
    mov.l r0,@r1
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
%%    mov.l S_STOP,r1
%%    mov.l @r1,r2
%%    tst r2,r2
%%    bf ws_nostop
%%    mov.w S_400,r2
%%    mov.l r2,@r1
%%ws_nostop:
%%    mov.l S_FC,r1
%%    mov.w @r1,r1
%%    sub r6,r1
%%    shll8 r1
%%    or r0,r1
%%    sts.l pr,@-r15
%%    bsr LOG
%%    mov #19,r0
%%    lds.l @r15+,pr
rs_done:                    ; original 0x8CD75012..0x8CD75018
    mov.l S_7C,r3
    mov.l @r3,r2
    add #1,r2
    rts
    mov.l r2,@r3
%%S_400: .word 400
    .align 4
%%S_STOP: .long 0x8CEE3FE4
S_RS:  .long RESYNC
S_FC:  .long 0x8CE4FDF4
S_7C:  .long 0x8CF28A7C
S_6C:  .long 0x8CF28A6C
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
    bsr FIT                 ; v24: start early only if the render will finish before vblank-in
    nop
    bf ta_no
    mov.l A_BL,r1           ; starting early: reset the old-phase counter
    mov #0,r0
    mov.l r0,@r1
%%    mov r5,r1
%%    bsr LOG
%%    mov #18,r0
    mov.l A_STR,r0
    jsr @r0
    nop
    bra ta_end
    nop
ta_old:                     ; old phase, previous scene already rendered (5)
    mov #7,r6
    bsr FIT                 ; v24: a light frame = one whose early render would fit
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
%%    mov r6,r1
%%    shll8 r1
%%    or r5,r1
%%    bsr LOG
%%    mov #18,r0
ta_end:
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

; FIT: T = 1 if a render started now (TA end) would finish before vblank-in:
; line + last render ticks * 5/256 (~50 TMU0 ticks per line) + 12 < SPG_VBLANK vbstart
; (240p: vblank-in at line 258 of 263). Uses r0-r3.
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
'''

def src(diag):
    out = []
    for ln in TEMPLATE.splitlines():
        if ln.startswith('%%'):
            if diag: out.append(ln[2:])
        else:
            out.append(ln)
    return '\n'.join(out) + '\n'
