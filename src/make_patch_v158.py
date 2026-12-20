"""
SF3 3rd Strike DC - v158 = v157 + TRAINING: no character ever runs the game's CPU AI.

User HW report 2026-12-18: TRAINING, RECORDING MODE as 2P (start position with 2P on the left) -> the character attacked by
itself as if the CPU AI were on; only until the first recording was made.
Cause (reproduced in sim, re/ai158.py, fl0 with 2P put in the CPU slot as after a one-pad training entry): a training side
not played at char select sits in the game's CPU slot (0x8CE5515A[p] = 0 -> player +3 = 0 at player init 0x8CB9F7F8 -> player
input = CPU routine 0x8CBB72DC). The TRAINING MENU fight start (0x8CB23254) makes only the dummy F61 human
(0x8CE5515A[F61] = 1). RECORDING of that side swaps the roles first (v105), so the recorded character keeps P+3 = 0, its CPU
state 0x8CE5503B[4p] goes 0 -> 1 -> 2 (fighting AI) and it walks / attacks on its own (all 6 start positions). Once any start
made that side the dummy (REPLAY, FREE PRACTICE...) 515A stayed 1 = "until the first recording". The same for 1P after a
training started with pad 2.
- HUM = new head of the 4 tick pools (in front of RLN of v151): TRAINING (mode 3), fight scene (0x8CE54F8E == 2,
  0x8CE54F8F == 2): 0x8CE5515A[0] = [1] = 1 and player +3 = 1 for both (what the original gives both sides after its first
  menu start; ACTION CPU, the only original use of the CPU slot in training, is not selectable since v94).
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v49 as v49
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v157 as v157
import pay

VERSION = 158
BASE = base.BASE

SRC = r'''
; ======== v158: both training characters human (never the CPU slot)
HUM:
    mov.l h158_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf h158_go
    mov.l h158_SC,r1
    mov.b @r1,r0
    cmp/eq #2,r0
    bf h158_go
    mov.b @(1,r1),r0
    cmp/eq #2,r0
    bf h158_go
    mov #1,r0
    mov.l h158_HUM,r1
    mov.b r0,@r1
    mov.b r0,@(1,r1)
    mov.l h158_P1,r1
    mov.b r0,@(3,r1)
    mov.l h158_P2,r1
    mov.b r0,@(3,r1)
h158_go:
    mov.l h158_F,r1
    jmp @r1                 ; RLN -> HFIX -> ... -> the tick
    nop
    .align 4
h158_MODE: .long 0x8CE569F4
h158_SC:   .long 0x8CE54F8E
h158_HUM:  .long 0x8CE5515A
h158_P1:   .long 0x8CEB195C
h158_P2:   .long 0x8CEB1DC8
h158_F:    .long RLN
'''
pay.SRC.append(SRC)

def build(o):
    o, labels = v157.build(o)
    prev = o
    r32 = lambda a: struct.unpack_from('<I', o, a - BASE)[0]
    for p in v49.POOLS: assert r32(p) == labels['RLN'], hex(p)
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    o = bytearray(o)
    put16, put32 = v60.patcher(o, ok)
    for p in v49.POOLS: put32(p, L['RLN'], L['HUM'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(sys.argv[2] if len(sys.argv) == 3 else
                 os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
