"""
SF3 3rd Strike DC - v89 = v88 + FRAME FREEZE: holding A plays the frames one after another.

User request 2026-12-12: in the training freeze (v83) every frame needed its own A press. Now:
  A pressed          one frame forward (as before)
  A held             after DELAY frames (a quarter of a second) one frame forward every RATE frames, until A is released
                     (RATE 2 = half speed; the game stays frozen in the frames between)
  B                  resume (as before)
FZT2 = FZT (v83) with the auto-repeat: counter RPT = HC+8 (free byte after the v83 state). A new A press sets RPT = DELAY
and steps; while A stays held on that or the other pad (no new A / B press) RPT counts down, at 0 (or below) one step and
RPT = RATE. The step itself is unchanged (pause byte 0 for one tick, one logic frame, the stepping pad's battle word without
the buttons). The 4 tick pools point to FZT2 instead of FZT. Text line: "A: NEXT FRAME   HOLD A: PLAY   B: RESUME".
"""
import sys, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v49 as v49
import make_patch_v60 as v60
import make_patch_v65 as v65
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v83 as v83
import make_patch_v88 as v88
import pay

VERSION = 89
BASE = base.BASE
HC = v83.HC
DELAY, RATE = 15, 2
TXT = 'A: NEXT FRAME   HOLD A: PLAY   B: RESUME'
TX = (48 - len(TXT)) // 2

def fzt2():
    s = v83.SRC
    s = s[s.index('FZT:'):s.index('    .align 4\nFDZ:')]
    s = re.sub(r'[ \t]*;[^\n]*', '', s)
    s = s.replace('FZT:', 'FZT2:').replace('z_', 'z2_').replace('T_FZ', 'T_FZ2')
    def sub(a, b):
        nonlocal s
        assert s.count(a) == 1, a; s = s.replace(a, b)
    # a new A press: start the hold counter, then step as before
    sub('''    mov.w z2_80,r0
    tst r0,r2
    bf z2_step
''', '''    mov.w z2_80,r0
    tst r0,r2
    bf z2_a
''')
    # after both pads: no new A / B press -> A held on a pad = auto-repeat
    sub('''    cmp/eq #2,r0
    bf z2_pl
    bra z2_set
    nop
''', '''    cmp/eq #2,r0
    bf z2_pl
    mov.l z2_PAD,r1
    mov #0,r5
z2_hl:
    mov.w @r1,r2
    mov.w z2_80,r0
    tst r0,r2
    bf z2_hd
    add #4,r1
    add #1,r5
    mov r5,r0
    cmp/eq #2,r0
    bf z2_hl
    bra z2_set
    nop
z2_hd:
    mov.b @(8,r6),r0
    add #-1,r0
    cmp/pl r0
    bt/s z2_set
    mov.b r0,@(8,r6)
    mov #%d,r0
    bra z2_step
    mov.b r0,@(8,r6)
z2_a:
    mov #%d,r0
    mov.b r0,@(8,r6)
''' % (RATE, DELAY))
    # freezing starts: the counter is full, so an A held from before only plays after DELAY frames
    sub('''    mov #1,r0
    bra z2_set
    mov.b r0,@(4,r6)
''', '''    mov #%d,r0
    mov.b r0,@(8,r6)
    mov #1,r0
    bra z2_set
    mov.b r0,@(4,r6)
''' % DELAY)
    sub('    mov #%d,r4\n' % v83.TX, '    mov #%d,r4\n' % TX)
    sub('T_FZ2:   .ascii "%s"' % v83.TXT, 'T_FZ2:   .ascii "%s"' % TXT)
    return '; ======== v89: freeze with A held = frames one after another\n' + s + '    .align 4\n'

SRC = fzt2()
pay.SRC.append(SRC)

def build(o):
    o, labels = v88.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 9, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p in v49.POOLS: put32(p, L['FZT'], L['FZT2'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
