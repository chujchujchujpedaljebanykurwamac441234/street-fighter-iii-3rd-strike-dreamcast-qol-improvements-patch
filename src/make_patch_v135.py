"""
SF3 3rd Strike DC - v135 = v134 + CHARACTER CHANGE after a role switch is controlled by the pad that started the training.

User 2026-12-14 (HW): training started as P1, short START (v98) -> playing as 2P, then CHARACTER CHANGE: the character select
only took input from pad 2. CAUSE: the training select step 0x8CB30174 uses the trainee byte 0x8CE50F62 to pick the pad word
(phase 0 zeroes the other word, phases 1/2 copy the trainee's word into the dummy's slot); after the v98 switch F62 is the
other player, so the select listened to the other pad.
- SELRB on the select scene pool 0x8CB19E54 in front of SELK (v132): in TRAINING (mode 0x8CE569F4 == 3) when the roles are
  switched (F62 != training pad 0x8CE56A3B) they go back: F62 = A3B, F61 = EF9 = A3B ^ 1, WHO 0x8CE568AE = 0x8CE56A33 = A3B,
  and the "NOW PLAYING AS" line (HC+22) stops. After the select you play your own (starting) side again; a short START
  switches as before.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v83 as v83
import make_patch_v134 as v134
import pay

VERSION = 135
BASE = base.BASE
LN = v83.HC + 22

SRC = r'''
; ======== v135: character select in TRAINING = roles back to the training pad
SELRB:
    mov.l r135_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf r135_go
    mov.l r135_A3B,r1
    mov.b @r1,r3            ; training pad
    mov.l r135_F62,r1
    mov.b @r1,r0
    cmp/eq r3,r0
    bt r135_go              ; not switched
    mov.b r3,@r1            ; trainee = training pad
    mov r3,r0
    xor #1,r0
    mov.l r135_F61,r1
    mov.b r0,@r1            ; dummy = the other one
    mov.l r135_EF9,r1
    mov.b r0,@r1
    mov.l r135_WHO,r1
    mov.b r3,@r1
    mov.l r135_A33,r1
    mov.b r3,@r1
    mov.l r135_LN,r1
    mov #0,r0
    mov.b r0,@r1            ; no "NOW PLAYING AS" line
r135_go:
    mov.l r135_F,r0
    jmp @r0
    nop
    .align 4
r135_MODE: .long 0x8CE569F4
r135_A3B:  .long 0x8CE56A3B
r135_F61:  .long 0x8CE50F61
r135_F62:  .long 0x8CE50F62
r135_EF9:  .long 0x8CE56EF9
r135_WHO:  .long 0x8CE568AE
r135_A33:  .long 0x8CE56A33
r135_LN:   .long 0x%(LN)08X
r135_F:    .long SELK
''' % dict(LN=LN)
pay.SRC.append(SRC)

def build(o):
    o, labels = v134.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    o = bytearray(o)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB19E54, L['SELK'], L['SELRB'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
