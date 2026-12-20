"""
SF3 3rd Strike DC - v90 = v89 + FRAME FREEZE: the attack buttons work in the frames played with A (specials can be input).

User request 2026-12-12: starting the freeze in the middle of a special was hard (START with a direction held = position
reset). Now the special can be done inside the freeze: freeze first, then play the frames with A (tap = one, hold = one
after another, v89) and do the motion + button meanwhile. Until now a played frame gave the game only the directions of
the pad that pressed A (v83: so the A press was not a light kick). Now it gets every button of that pad except the three
the freeze uses: A (next frame / play), B (resume) and START. The action on A or B in BUTTON CONFIG. cannot be used inside
the freeze (use another button for it, or resume with B). The other pad is unchanged (all its buttons, as before).
FZT3 = FZT2 (v89) with the mask 0xFA7F instead of 0x000F for the stepping pad's battle word 0x8CE4FD9C + 4p; the 4 tick
pools point to FZT3.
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
import make_patch_v89 as v89
import pay

VERSION = 90
BASE = base.BASE
MASK = 0xFFFF & ~(0x80 | 0x100 | 0x400)        # without A, B, START

def fzt3():
    s = v89.fzt2()
    s = s.replace('FZT2:', 'FZT3:').replace('z2_', 'z3_').replace('T_FZ2', 'T_FZ3').replace('v89: freeze with A held', 'v90: freeze, buttons in the played frames')
    def sub(a, b):
        nonlocal s
        assert s.count(a) == 1, a; s = s.replace(a, b)
    sub('''    mov.w r0,@(6,r6)
    and #15,r0
''', '''    mov.w r0,@(6,r6)
    mov.w z3_MSK,r2
    and r2,r0
''')
    sub('z3_80:   .word 0x80\n', 'z3_80:   .word 0x80\nz3_MSK:  .word 0x%04X\n' % MASK)
    return s

SRC = fzt3()
pay.SRC.append(SRC)

def build(o):
    o, labels = v89.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 9, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p in v49.POOLS: put32(p, L['FZT2'], L['FZT3'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
