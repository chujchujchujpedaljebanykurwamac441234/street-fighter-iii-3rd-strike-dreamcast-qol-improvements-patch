"""
SF3 3rd Strike DC - v132 = v131 + on every character select the keyboard Enter is only START (no confirm).

User 2026-12-14: TRAINING character select on the keyboard: after the 1P character is chosen, Enter (START) confirms the choice
of the dummy. START must only open BUTTON CONFIG (hold) on a character select. Pad not affected.
CAUSE: unassigned Enter = START 0x400 + synthetic A 0x80 + marker 0x1000 (v43, for menus). SELH (v39/v43/v69) drops the synthetic
A only when KPL[player] is set, but in TRAINING phase 2 (0x8CE54FED == 2) 0x8CB30174 copies the trainee's pad word into the
DUMMY's slot -> KPL[dummy] = 0 -> 0x80 stays and goes through the dummy's pad config. Other select readers (0x8CB327D2,
0x8CB33A1E / 0x8CB32E32 -> 0x8CB341DC, 0x8CB3459A, 0x8CB34DB0 &0x3F0) read the raw words without any keyboard check.
- SELK on the select scene pool 0x8CB19E54 in front of SELT2: when no BUTTON CONFIG is open there (0x8CE56A32 == 0), each pad
  word 0x8CE4FD9C / 0x8CE4FDA0 (and its previous-frame word) carrying the marker 0x1000 loses 0x80. Real LK keys (no marker)
  still confirm; Esc (0x100 + 0x2000) stays back. Covers ARCADE, VERSUS, TRAINING (all phases, both players).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v131 as v131
import pay

VERSION = 132
BASE = base.BASE

SRC = r'''
; ======== v132: keyboard Enter = START only on character select
SELK:
    mov.l k132_CFG,r1
    mov.b @r1,r0
    tst r0,r0
    bf k132_go              ; BUTTON CONFIG open on the select: words untouched
    mov.l k132_PAD,r1
    mov #4,r3               ; FD9C, FD9E, FDA0, FDA2
k132_l:
    mov.w @r1,r0
    mov.w k132_MK,r2
    tst r2,r0
    bt k132_n
    mov.w k132_NA,r2
    and r2,r0
    mov.w r0,@r1
k132_n:
    dt r3
    bf/s k132_l
    add #2,r1
k132_go:
    mov.l k132_F,r0
    jmp @r0
    nop
k132_MK: .word 0x1000
k132_NA: .word 0xFF7F
    .align 4
k132_CFG: .long 0x8CE56A32
k132_PAD: .long 0x8CE4FD9C
k132_F:   .long SELT2
'''
pay.SRC.append(SRC)

def build(o):
    o, labels = v131.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    o = bytearray(o)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB19E54, L['SELT2'], L['SELK'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
