"""
SF3 3rd Strike DC - v134 = v133 + DUMMY SETTING (GUARD, QUICK STANDING, STUN ...) follows the dummy after a role switch.

User 2026-12-14 (HW): ALL GUARD did not change the dummy - it took every hit. Sim: the game applies the DUMMY SETTING to a
character only when its flag P+0x450 is set (0x8CB51D08 sets P+0x450/0x451 of both players; the game calls it on the DUMMY SETTING
exit and at the training fight start). The per-player routine 0x8CB78328 then sets P+0x38C bits (0x80 guard on, 0x40 off)
for the player == dummy 0x8CE50F61 only. The v98 role switch (short START) swaps F61/F62 but never re-applied -> the new
dummy kept the trainee's 'no guard' bits, the old dummy kept the guard.
- SWG in front of HPD (v124) on the 4 tick pools: in TRAINING (mode 0x8CE569F4 == 3), if the dummy F61 differs from the last
  one seen (VAR+0x1E80 = F61 + 1; 0 = not seen yet) -> call 0x8CB51D08. Outside TRAINING the byte goes back to 0.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v49 as v49
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v133 as v133
import pay

VERSION = 134
BASE = base.BASE
LAST = pay.VAR + 0x1E80

SRC = r'''
; ======== v134: re-apply DUMMY SETTING when the dummy changes
SWG:
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l sg134_LAST,r1
    mov.l sg134_MODE,r2
    mov.b @r2,r0
    cmp/eq #3,r0
    bt sg134_tr
    mov #0,r0
    bra sg134_out
    mov.b r0,@r1
sg134_tr:
    mov.l sg134_F61,r2
    mov.b @r2,r0
    add #1,r0
    mov.b @r1,r3
    cmp/eq r0,r3
    bt sg134_out
    mov.b r0,@r1
    tst r3,r3
    bt sg134_out            ; first fight frame: the game applies the settings itself
    mov.l sg134_APPLY,r0
    jsr @r0
    nop
sg134_out:
    mov.l @r15+,r4
    lds.l @r15+,pr
    mov.l sg134_F,r0
    jmp @r0
    nop
    .align 4
sg134_LAST:  .long 0x%(LAST)08X
sg134_MODE:  .long 0x8CE569F4
sg134_F61:   .long 0x8CE50F61
sg134_APPLY: .long 0x8CB51D08
sg134_F:     .long HPD
''' % dict(LAST=LAST)
pay.SRC.append(SRC)

def build(o):
    o, labels = v133.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    o = bytearray(o)
    put16, put32 = v60.patcher(o, ok)
    for p in v49.POOLS: put32(p, L['HPD'], L['SWG'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
