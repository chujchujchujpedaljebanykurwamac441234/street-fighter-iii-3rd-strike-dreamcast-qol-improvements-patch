"""
SF3 3rd Strike DC - v138 = v137 + keyboard Esc never picks on a character select.

Audit 2026-12-14 (re/audC.py): TRAINING select phase 2 (the trainee picks the dummy), trainee on a keyboard, other port a pad:
Esc (0x0100 B + marker 0x2000) chose a character like an attack button. 0x8CB30174 copies the trainee's word into the dummy's
slot; SELH maps that slot through the PAD config of the other port (KPL[dummy] = 0) -> B = an attack. With two keyboards, or
in any other mode / phase, Esc does nothing. Same cause as v132 (Enter's A).
- SELE in front of SELRB (v135) on the select scene pool 0x8CB19E54: when no BUTTON CONFIG is open on the select
  (0x8CB93F38 +0 == 0), each word 0x8CE4FD9C / 9E / A0 / A2 carrying 0x2000 loses 0x0100.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v137 as v137
import pay

VERSION = 138
BASE = base.BASE

SRC = r'''
; ======== v138: keyboard Esc = nothing on a character select
SELE:
    mov.l e138_CFG,r1
    mov.b @r1,r0
    tst r0,r0
    bf e138_go              ; BUTTON CONFIG open: Esc leaves it there
    mov.l e138_PAD,r1
    mov #4,r3
e138_l:
    mov.w @r1,r0
    mov.w e138_MK,r2
    tst r2,r0
    bt e138_n
    mov.w e138_NB,r2
    and r2,r0
    mov.w r0,@r1
e138_n:
    dt r3
    bf/s e138_l
    add #2,r1
e138_go:
    mov.l e138_F,r0
    jmp @r0
    nop
e138_MK: .word 0x2000
e138_NB: .word 0xFEFF
    .align 4
e138_CFG: .long 0x8CB93F38
e138_PAD: .long 0x8CE4FD9C
e138_F:   .long SELRB
'''
pay.SRC.append(SRC)

def build(o):
    o, labels = v137.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    o = bytearray(o)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB19E54, L['SELRB'], L['SELE'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
