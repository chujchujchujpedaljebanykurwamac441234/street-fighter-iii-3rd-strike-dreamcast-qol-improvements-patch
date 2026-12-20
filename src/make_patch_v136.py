"""
SF3 3rd Strike DC - v136 = v135 + keyboard Enter confirms in every menu, whoever's pad copy the menu reads.

User 2026-12-14 (HW): TRAINING MENU > TRAINING OPTION, row EXIT: keyboard Enter did nothing.
Audit (re/audA.py, real keyboard path through KTAIL): Enter = START 0x400 + A 0x80 + marker 0x1000. The menu repeat reader REP
0x8CB208EE (v45 KREP) dropped the START only when KPL[player read] was set. In TRAINING the menus read the TRAINEE's copy
(v84 MERGE puts pad 1 | pad 2 there), so a keyboard on the other port (keyboard as 2P, or after a v98 START role switch) gave
START + A = no exact match -> EXIT rows, DUMMY SETTING EXIT, TRAINING MENU main page ignored Enter.
- KREP2 (pool 0x8CB208F4 of the REP entry stub): same as KREP but the START is dropped (A present) when either port's current
  menu word 0x8CE4FDF8 / 0x8CE4FDFC carries the Enter marker 0x1000 (only a keyboard Enter makes it); markers always cleared.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v135 as v135
import pay

VERSION = 136
BASE = base.BASE
REP_POOL = 0x8CB208F4

SRC = r'''
; ======== v136: Enter = confirm in every menu (REP)
KREP2:
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l k136_OREP,r0
    jsr @r0
    nop
    mov.l @r15+,r4
    lds.l @r15+,pr
    mov.w k136_NMK,r1
    and r1,r0               ; keyboard markers never reach a menu
    tst #0x80,r0
    bt k136_out             ; no confirm in it
    mov.l k136_FDF8,r1
    mov.w @r1,r2
    add #4,r1
    mov.w @r1,r3
    or r3,r2
    mov.w k136_MK,r1
    tst r1,r2
    bt k136_out             ; no keyboard Enter held now
    mov.w k136_NST,r1
    and r1,r0               ; Enter = confirm only
k136_out:
    rts
    nop
k136_NMK: .word 0xCFFF
k136_MK:  .word 0x1000
k136_NST: .word 0xFBFF
    .align 4
k136_OREP: .long 0x%(OREP)08X
k136_FDF8: .long 0x8CE4FDF8
''' % dict(OREP=0x8CC32E92)
pay.SRC.append(SRC)


def build(o):
    o, labels = v135.build(o)
    prev = o
    assert labels['OREP'] == 0x8CC32E92
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    o = bytearray(o)
    put16, put32 = v60.patcher(o, ok)
    put32(REP_POOL, labels['KREP'], L['KREP2'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
