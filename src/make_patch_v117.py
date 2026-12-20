"""
SF3 3rd Strike DC - v117 = v116 + TRAINING in the main menu goes to the character select without entering the NORMAL /
PARRYING screen at all.
User 2026-12-13: after TRAINING the screen of NORMAL / PARRYING still shows for a few frames (its orange background, the
labels do not get to appear). Deecy frame capture of v116: main menu stripes out -> black -> 1 frame of the full orange
background of that screen -> its stripes out -> black -> character select (ARCADE: main menu stripes out -> black ->
character select). v93/v106 still entered the sub-screen (main menu dispatch 0x8CB1C2EA: state + 1, sub-screen @17 = 4) and
confirmed it there, so its own fade in / out was shown.
- REPW2 in place of REPW on the main menu pool 0x8CB1C2B4: after REPW, if it marked TRAINING (TRP), the confirm happens right
  here, as ARCADE does from this place: the two DIRECTION rule copies of the screen's setup (as TRSK2), confirm sound
  0x8CB1367A, then the screen's confirm code 0x8CB1C5FA with the registers TRSK gives it (task = the main menu task r13):
  mode 3, A1D 4, trainee = that pad, task state @8 = 5, 0x8CB11814(6) -> character select. The cursor goes back to TRAINING
  (the confirm code needs it 0) and the main menu gets no press this frame. Guard: task @8 already 5 -> nothing.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v93 as v93
import make_patch_v116 as v116
import pay
VERSION = 117
BASE = base.BASE
SRC = r'''
; ======== v117: TRAINING straight from the main menu
REPW2:                      ; r4 = pad, r13 = main menu task
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l r117_F,r0
    jsr @r0
    nop
    mov.l @r15+,r4
    mov.l r117_TRP,r1
    mov.b @r1,r2
    tst r2,r2
    bt r117_r               ; not TRAINING
    mov #0,r3
    mov.b r3,@r1            ; used
    mov.b @(8,r13),r0
    cmp/eq #5,r0
    bt r117_0               ; already leaving
    mov.l r2,@-r15
    mov.l r117_DIR,r2       ; the DIRECTION rule copies (TRSK2)
    mov r2,r1
    mov.w r117_120,r3
    add r3,r1
    add #72,r2
    mov.l r117_CPY,r3
    jsr @r3
    mov #72,r0
    mov.l r117_DIR,r2
    mov r2,r1
    mov.w r117_168,r3
    add r3,r1
    add #72,r2
    mov.l r117_CPY,r3
    jsr @r3
    mov #72,r0
    mov.l r117_SND,r0
    jsr @r0
    nop
    mov.l @r15+,r2
    bsr R117C
    nop
    mov.l r117_CUR,r1
    mov #2,r0
    mov.b r0,@r1            ; cursor back on TRAINING
r117_0:
    mov #0,r0               ; no press for the main menu
r117_r:
    lds.l @r15+,pr
    rts
    nop
R117C:                      ; r2 = pad + 1; the frame of 0x8CB1C434 for its confirm code (as TRSK)
    mov.l r14,@-r15
    mov r13,r14             ; task
    mov.l r13,@-r15
    mov.l r12,@-r15
    mov #1,r12
    mov.l r11,@-r15
    mov r2,r11
    add #-1,r11             ; player
    mov.l r10,@-r15
    mov #0,r10
    mov.l r9,@-r15
    mov #3,r9
    mov.l r8,@-r15
    sts.l pr,@-r15
    mov.l r117_726,r8
    mov #4,r13
    mov.l r117_CUR,r4
    mov.b r10,@r4           ; NORMAL TRAINING
    mov.l r117_G,r0
    jmp @r0                 ; its epilogue returns to REPW2
    nop
r117_120: .word 0x0120
r117_168: .word 0x0168
    .align 4
r117_F:   .long REPW
r117_TRP: .long 0x%(TRP)08X
r117_DIR: .long 0x8CE17ED0
r117_CPY: .long 0x8CC52098
r117_SND: .long 0x8CB1367A
r117_CUR: .long 0x8CE56926
r117_726: .long 0x8CE56726
r117_G:   .long 0x8CB1C5FA
''' % dict(TRP=v93.TRP)
pay.SRC.append(SRC)
def build(o):
    o, labels = v116.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 21, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB1C2B4, L['REPW'], L['REPW2'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L
if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
