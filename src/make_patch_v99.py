"""
SF3 3rd Strike DC - v99 = v98 + TRAINING OPTION > ATTACK DATA (damage / stun display) is ON by default.

User 2026-12-12: the damage display should be on by default in TRAINING.
ATTACK DATA = 0x8CE1CD91 (menu value) / 0x8CE1CD71 (copy the fight uses: the training task puts it in 0x8CE56A34 when a fight
starts). Both are in the cleared BSS, so they are 0 (OFF) after power-on, and DEFAULT SETTING (0x8CB242F0) writes 0.
- ADEF in front of SWT (v98) on the tick pools: the first time TRAINING is chosen after power-on (mode 0x8CE569F4 = 3,
  flag HC+24 = 0) both values = 1, flag = 1. Switched OFF in the menu it stays OFF until power-off (like the other options).
- DEFAULT SETTING: 0x8CB24300.. reordered so that it writes 1 to ATTACK DATA (+5) and still 0 to S.A.GAUGE (+4) and the
  table values to +6 / +7 (the dropped extu.b r3 was on a small positive byte).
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
import make_patch_v83 as v83
import make_patch_v98 as v98
import pay
from sh4asm import assemble

VERSION = 99
BASE = base.BASE

SRC = r'''
; ======== v99: ATTACK DATA on by default
ADEF:
    mov.l ad99_FL,r1
    mov.b @r1,r0
    tst r0,r0
    bf ad99_go
    mov.l ad99_MODE,r2
    mov.b @r2,r0
    cmp/eq #3,r0
    bf ad99_go
    mov #1,r0
    mov.b r0,@r1
    mov.l ad99_CD,r2
    mov.b r0,@r2            ; 0x8CE1CD71
    mov #32,r3
    add r3,r2
    mov.b r0,@r2            ; 0x8CE1CD91
ad99_go:
    mov.l ad99_F,r0
    jmp @r0
    nop
    .align 4
ad99_FL:   .long 0x%(FL)08X
ad99_MODE: .long 0x8CE569F4
ad99_CD:   .long 0x8CE1CD71
ad99_F:    .long SWT
''' % dict(FL=v83.HC + 24)
pay.SRC.append(SRC)

# DEFAULT SETTING 0x8CB24300..0x8CB24315 (r0 = 0 at 0x8CB24300, r4 = 0x8CE1CD6C, r5 = table, r2 = 0x8CE56A1D, r7 = 0x8CE18110)
OLD = '''    mov.b r0,@(5,r4)
    mov #20,r0
    mov.b @(r0,r5),r0
    mov.b r0,@(6,r4)
    mov #16,r0
    mov.b @(r0,r5),r0
    mov.b r0,@(7,r4)
    mov #20,r0
    mov.b @r2,r3
    mov.b @(r0,r5),r1
    extu.b r3,r3
'''
NEW = '''    mov #1,r0
    mov.b r0,@(5,r4)
    mov #20,r0
    mov.b @(r0,r5),r0
    mov.b r0,@(6,r4)
    mov #16,r0
    mov.b @(r0,r5),r0
    mov.b r0,@(7,r4)
    mov #20,r0
    mov.b @(r0,r5),r1
    mov.b @r2,r3
'''

def build(o):
    o, labels = v98.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 18, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p in v49.POOLS: put32(p, L['SWT'], L['ADEF'])
    a = 0x8CB24300
    old = assemble({a: OLD})[0][a]; new = assemble({a: NEW})[0][a]
    assert len(old) == len(new) == 22, (len(old), len(new))
    assert bytes(o[a - BASE:a - BASE + 22]) == old, bytes(o[a - BASE:a - BASE + 22]).hex()
    o[a - BASE:a - BASE + 22] = new
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
