"""
SF3 3rd Strike DC - v121 = v120 + a short START during RECORDING MODE starts the recording again from the beginning.

User 2026-12-13: a short START does nothing in RECORDING MODE (v98 switch is blocked there); it should go back to the
start of the recording.
- RTAP on the training task pool 0x8CB229B8 in front of PRS6 (v92): runs the chain (PRS6 -> PRS5 -> PRS4 (HEDGE sets
  TAP[p] on a release after 1..HOLD-1 frames) -> ...), then, in TRAINING with A1F 0x8CE56A1F = 1, training fight running
  (task 0x8CE17868 @8 10 / @9 1), not frozen (HC+4), no reset running (PR word): clears TAP[p] and starts the same restart a
  START + DOWN press does (v65 PRSTART tail, request 1 = middle, row 1 = RECORDING MODE, roles as PRS3 / PRS2: PR+3 dummy
  F61, PR+2 opponent of the pad, WHO = pad). The restart re-runs the recorder init (v105 RINIT), so the tape starts again
  (v118 hitstop bits too: V = 0xFFFF).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v65 as v65
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v83 as v83
import make_patch_v120 as v120
import pay

VERSION = 121
BASE = base.BASE
PRPOS = 1                   # where the recording starts again (v123: chosen in the RECORDING MODE page)

SRC = r'''
; ======== v121: short START in RECORDING MODE = start the recording again
RTAP:                       ; r4 = pad, r13 = training task
    sts.l pr,@-r15
    mov.l r8,@-r15
    mov r4,r8
    mov.l t121_F,r0
    jsr @r0
    nop
    mov.l r0,@-r15
    mov.l t121_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf t121_r
    mov.l t121_A1F,r1
    mov.b @r1,r0
    cmp/eq #1,r0
    bf t121_r
    mov.l t121_HC,r2
    mov r8,r0
    and #1,r0
    add #2,r0
    mov.b @(r0,r2),r1
    tst r1,r1
    bt t121_r               ; no short START from this pad
    mov r0,r3
    mov.b @(4,r2),r0
    tst r0,r0
    bf t121_r               ; frozen
    mov.l t121_TASK,r1
    mov.b @(8,r1),r0
    cmp/eq #10,r0
    bf t121_r
    mov.b @(9,r1),r0
    cmp/eq #1,r0
    bf t121_r               ; not the running fight
    mov.l t121_PR,r1
    mov.w @r1,r0
    tst r0,r0
    bf t121_r               ; a reset is running
    mov #0,r0
    mov r3,r2
    mov.l t121_HC,r3
    add r3,r2
    mov.b r0,@r2            ; TAP used
    mov.l t121_F61,r2
    mov.b @r2,r0
    and #1,r0
    mov.b r0,@(3,r1)        ; PR+3 = dummy (PRS3)
    mov r8,r0
    and #1,r0
    xor #1,r0
    mov.b r0,@(2,r1)        ; PR+2 = opponent of the pad (PRS2)
    mov.l t121_WHO,r2
    mov.b r8,@r2
    mov #%(POS)d,r0
    mov.w r0,@r1            ; request, step 0
    mov.l t121_SCN,r1       ; PRSTART tail (v65)
    mov #0,r0
    mov.b r0,@(3,r1)
    mov.l t121_END,r0
    jsr @r0
    nop
    mov.l t121_CNT,r0
    jsr @r0
    nop
    mov.l t121_RND,r1
    mov #1,r0
    mov.b r0,@r1
    mov.b r0,@(1,r1)
    mov #2,r0
    mov.b r0,@(2,r1)
    mov #0,r0
    mov.l t121_F2E,r1
    mov.b r0,@r1
    mov.l t121_F5E,r1
    mov.b r0,@r1
    mov.l t121_296,r1
    mov.w r0,@r1
    mov.w r0,@(2,r1)
    mov #1,r5               ; row 1 = RECORDING MODE
    mov.l t121_RS,r0
    jsr @r0
    mov r13,r4
t121_r:
    mov.l @r15+,r0
    mov.l @r15+,r8
    lds.l @r15+,pr
    rts
    nop
    .align 4
t121_F:    .long PRS6
t121_MODE: .long 0x8CE569F4
t121_A1F:  .long 0x8CE56A1F
t121_HC:   .long 0x%(HC)08X
t121_TASK: .long 0x8CE17868
t121_PR:   .long 0x%(PR)08X
t121_F61:  .long 0x8CE50F61
t121_WHO:  .long 0x8CE568AE
t121_SCN:  .long 0x8CE54F8E
t121_END:  .long ENDSCN
t121_CNT:  .long 0x8CB41484
t121_RND:  .long 0x8CE54FDE
t121_F2E:  .long 0x8CE50F2E
t121_F5E:  .long 0x8CE50F5E
t121_296:  .long 0x8CE55296
t121_RS:   .long RESTART
''' % dict(POS=PRPOS, HC=v83.HC, PR=v65.PR)
pay.SRC.append(SRC)

def build(o):
    o, labels = v120.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 27, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB229B8, L['PRS6'], L['RTAP'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
