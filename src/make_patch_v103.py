"""
SF3 3rd Strike DC - v103 = v102 + after a START switch (v98) the character you control never does the DUMMY SETTING ACTION.

User 2026-12-12: controlling the other character after a short START, it crouched as soon as the buttons were released
(ACTION = CROUCH); that should only happen for a character played with the second pad.
CAUSE: v59 DUMIN works on pad DUMMY (0x8CE56EF9): it watches that raw pad and, when idle for 30 frames, writes the ACTION
into that game pad word. Since v98 player p reads pad p ^ sw, so after a switch the dummy's pad number is the pad of the
person who trains -> the controlled character crouched 30 frames after the last press.
- DUMIN2 = DUMIN with the pad the dummy really reads: EF9 ^ sw (sw = (F62 ^ A3B) & 1 in TRAINING). The ACTION now goes to
  the new dummy (the character the pad left), the second pad still takes the dummy over while pressed (+30 frames).
- the stub at 0x8CB228DC: its constant 0x8CB228E4 DUMIN -> DUMIN2.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v59 as v59
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v102 as v102
import pay

VERSION = 103
BASE = base.BASE

SRC = r'''
; ======== v103: the dummy ACTION goes to the pad the dummy reads
DUMIN2:
    mov.l d103_EFA,r1
    mov.b @r1,r0
    extu.b r0,r7
    mov #2,r1
    cmp/hi r1,r7
    bt d103_ret             ; HUMAN / CPU
    mov.l d103_EF9,r1
    mov.b @r1,r2            ; dummy = player 0 / 1
    mov.l d103_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf d103_p
    mov.l d103_F62,r1
    mov.b @r1,r0
    mov.l d103_A3B,r1
    mov.b @r1,r1
    xor r1,r0
    xor r0,r2               ; ^ sw: the pad the dummy reads
d103_p:
    mov r2,r0
    and #1,r0
    shll r0
    mov.l d103_RAW,r1
    mov.w @(r0,r1),r3       ; real pad
    shll r0
    mov.l d103_PAD,r5
    add r0,r5               ; game pad word
    mov.l d103_A1F,r1
    mov.b @r1,r0
    tst r0,r0
    bf d103_dir             ; RECORDING / REPLAY
    mov.l d103_TIM,r2
    mov.w d103_3FF,r1
    tst r1,r3
    bt d103_idle
    mov #%(HOLD)d,r0
    rts
    mov.l r0,@r2
d103_idle:
    mov.l @r2,r0
    tst r0,r0
    bt d103_dir
    add #-1,r0
    rts
    mov.l r0,@r2
d103_dir:
    tst r7,r7
    bt d103_w
    mov #3,r1
    sub r7,r1               ; CROUCH 1 -> DOWN 2, JUMP 2 -> UP 1
    mov r1,r7
d103_w:
    rts
    mov.w r7,@r5
d103_ret:
    rts
    nop
d103_3FF:  .word 0x03FF
    .align 4
d103_EFA:  .long 0x8CE56EFA
d103_EF9:  .long 0x8CE56EF9
d103_MODE: .long 0x8CE569F4
d103_F62:  .long 0x8CE50F62
d103_A3B:  .long 0x8CE56A3B
d103_RAW:  .long 0x8CE4FDEE
d103_PAD:  .long 0x8CE4FD9C
d103_A1F:  .long 0x8CE56A1F
d103_TIM:  .long DTIM
''' % dict(HOLD=v59.HOLD)
pay.SRC.append(SRC)

def build(o):
    o, labels = v102.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 19, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB228E4, L['DUMIN'], L['DUMIN2'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
