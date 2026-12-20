"""
SF3 3rd Strike DC - v82 = v81 + the pause menu opens only when START is HELD for about one second (60 frames), in every mode.

User request 2026-12-12: holding START ~1 s opens the menu in every mode (a short press will get its own job in TRAINING, v83).
- ARCADE / VERSUS (pause task, state 0 = entry 0 of the table 0x8CCB95B4, was 0x8CB193C0): PCHK = the same check, but the
  START bit handed to 0x8CB19552 comes from HEDGE (the hold counter) instead of the press. A pad that is pulled out still
  pauses at once (0x8CB19552 itself). If the game refuses the pause in that frame (round start / end) it is offered again
  in the next frames while START stays held.
- TRAINING / PARRYING TRAINING (training task, stub 0x8CB229B0 -> PRS3 (v81) -> PRSTART (v65)): PRS4 in front of PRS3.
  START + held direction = position reset at the press, as before (no menu, no hold). START alone: counted by HEDGE, after
  60 frames the pause is opened (-> TRAINING MENU, v79), the direction held by then does not matter. PRSTART is still
  called every frame with the START press hidden (pulled-out pad = pause as before).
HEDGE(r4 = player): HC[p] 0 = not counting, 1..59 counting, 60 = done (wait for the release). Counting starts only on a press,
so a START still held from the previous screen does nothing. A release after 1..59 frames sets TAP[p] = 1 (used by v83).
Closing the menus is unchanged (START / B / CONTINUE).
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v81 as v81
import pay

VERSION = 82
BASE = base.BASE
HC = pay.VAR + 0x200        # +p hold counter, +2+p TAP flag
HOLD = 60
TABLE0 = 0x8CCB95B4         # pause task state table, entry 0

SRC = r'''
; ======== v82: START must be held 60 frames to open the pause menu
; HEDGE(r4 = player) -> r0 = this frame's pressed bits of the menu pad word, START (0x400) only when the hold is complete
HEDGE:
    mov.l q2h_PAD,r1
    mov r4,r0
    shll2 r0
    add r0,r1
    mov.w @r1,r2            ; held now
    mov.w @(2,r1),r0        ; held in the previous frame
    extu.w r2,r2
    extu.w r0,r0
    not r0,r3
    and r2,r3               ; pressed this frame
    mov.w q2h_400,r6
    not r6,r7
    and r7,r3               ; without START
    mov.l q2h_HC,r5
    add r4,r5
    tst r6,r2
    bt q2h_up
    tst r6,r0
    bf q2h_held
    mov #1,r0               ; START pressed: start counting
    bra q2h_out
    mov.b r0,@r5
q2h_held:
    mov.b @r5,r0
    extu.b r0,r0
    tst r0,r0
    bt q2h_out                ; held since before counting
    cmp/eq #%d,r0
    bt q2h_out                ; done: wait for the release
    add #1,r0
    mov.b r0,@r5
    cmp/eq #%d,r0
    bf q2h_out
    bra q2h_out
    or r6,r3                ; held long enough
q2h_up:
    mov.b @r5,r0
    extu.b r0,r0
    tst r0,r0
    bt q2h_zero
    cmp/eq #%d,r0
    bt q2h_zero
    mov #1,r0
    mov.b r0,@(2,r5)        ; short press (TAP)
q2h_zero:
    mov #0,r0
    mov.b r0,@r5
q2h_out:
    rts
    mov r3,r0
    .align 4
q2h_PAD:  .long 0x8CE4FDF8
q2h_HC:   .long 0x%08X
q2h_400:  .word 0x0400
    .align 4

; PCHK(r4 = pause task): state 0 of the ARCADE / VERSUS pause task (0x8CB193C0 with HEDGE)
PCHK:
    sts.l pr,@-r15
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov.l r12,@-r15
    mov r4,r14
    mov.l q2c_EF4,r1
    mov #0,r0
    mov.b r0,@r1
    mov #0,r13
q2c_loop:
    bsr HEDGE
    mov r13,r4
    mov r0,r12
    mov r0,r4
    mov.l q2c_552,r1
    jsr @r1
    mov r13,r5
    tst r0,r0
    bf q2c_end                ; paused
    mov.w q2c_400b,r1
    tst r1,r12
    bt q2c_next
    mov.l q2c_HC,r1           ; the game refused the pause this frame: offer it again next frame
    add r13,r1
    mov #%d,r0
    mov.b r0,@r1
q2c_next:
    add #1,r13
    mov r13,r0
    cmp/eq #2,r0
    bf q2c_loop
q2c_end:
    mov.l q2c_EF4,r3
    mov.l q2c_F1C,r1
    mov.b @r3,r2
    mov.b r2,@r1
    mov r14,r4
    mov.l @r15+,r12
    mov.l @r15+,r13
    mov.l @r15+,r14
    lds.l @r15+,pr
    tst r2,r2
    bt q2c_ret
    mov.l q2c_714,r0
    jmp @r0
    nop
q2c_ret:
    rts
    nop
q2c_400b: .word 0x0400
    .align 4
q2c_EF4:  .long 0x8CE56EF4
q2c_F1C:  .long 0x8CE50F1C
q2c_552:  .long 0x8CB19552
q2c_714:  .long 0x8CB19714
q2c_HC:   .long 0x%08X

; PRS4(r4 = player, r13 = training task): "did player r4 ask for the pause" of TRAINING with the hold
PRS4:
    sts.l pr,@-r15
    mov.l r8,@-r15
    mov.l r9,@-r15
    mov.l r11,@-r15
    mov r4,r8
    mov.l q2t_PAD,r9
    mov r4,r0
    shll2 r0
    add r0,r9
    mov.w @r9,r1
    mov.w @(2,r9),r0
    not r0,r0
    and r0,r1
    mov.w q2t_400,r2
    tst r2,r1
    bt q2t_count              ; no START press now
    mov.l q2t_MAP,r0          ; START press: a direction held -> position reset at once
    jsr @r0
    mov r8,r4
    and #15,r0
    mov.l q2t_TAB,r1
    mov.b @(r0,r1),r0
    tst r0,r0
    bt q2t_count
    mov.l q2t_HC,r1
    add r8,r1
    mov #%d,r0
    mov.b r0,@r1            ; no menu / no TAP from this press
    mov.l q2t_F,r0
    jsr @r0                 ; v81 -> PRSTART with the real press
    mov r8,r4
    bra q2t_ret
    nop
q2t_count:
    bsr HEDGE
    mov r8,r4
    mov.w q2t_400,r2
    tst r2,r0
    bt q2t_quiet
    mov.l q2t_WHO,r1          ; held long enough: pause (TRAINING MENU), whatever direction is held now
    mov.b r8,@r1
    bra q2t_ret
    mov #1,r0
q2t_quiet:
    mov.w @(2,r9),r0        ; PRSTART without the START press (a pulled-out pad still pauses)
    mov r0,r11
    mov.w q2t_400,r2
    or r2,r0
    mov.w r0,@(2,r9)
    mov.l q2t_F,r0
    jsr @r0
    mov r8,r4
    mov r0,r1
    mov r11,r0
    mov.w r0,@(2,r9)
    mov r1,r0
q2t_ret:
    mov.l @r15+,r11
    mov.l @r15+,r9
    mov.l @r15+,r8
    lds.l @r15+,pr
    rts
    nop
q2t_400:  .word 0x0400
    .align 4
q2t_PAD:  .long 0x8CE4FDF8
q2t_MAP:  .long MAPX
q2t_TAB:  .long PRTAB
q2t_HC:   .long 0x%08X
q2t_WHO:  .long 0x8CE568AE
q2t_F:    .long PRS3
''' % (HOLD, HOLD, HOLD, HC, HOLD - 1, HC, HOLD, HC)
pay.SRC.append(SRC)

def build(o):
    o, labels = v81.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 8, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB229B8, L['PRS3'], L['PRS4'])
    put32(TABLE0, 0x8CB193C0, L['PCHK'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    import make_patch_v80 as v80
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
