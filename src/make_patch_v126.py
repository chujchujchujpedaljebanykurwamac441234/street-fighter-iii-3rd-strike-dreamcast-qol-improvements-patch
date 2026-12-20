"""
SF3 3rd Strike DC - v126 = v125 + TRAINING: the life of both characters is full again right after a combo.

User 2026-12-13: life should refill at once when a combo is over, so the damage of a combo is easy to read.
The game's own refill (player life mode word 0x8CEB18C4 + 2p = 3 in TRAINING, fn around 0x8CBA1B00): while the character
is in a hit state (table 0x8CCF6997[+38] != 0) nothing; a state with table [+54] sets the delay counter +0x44C = 40; it
counts down, then life +0x9E grows by 1 per frame up to 160 (0xA0).
- 0x8CBA1C2A mov #40,r1 -> mov #0,r1: no delay (refill as soon as the character is out of the hit states = combo over)
- 0x8CBA1C64 add #1,r3 -> add #127,r3: full in one frame (two frames below 33; capped at 160 by the game's own code)
Mode 4 (always full) uses the same add. Other modes (VERSUS etc.) do not reach this code.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v125 as v125
import pay

VERSION = 126
BASE = base.BASE

def build(o):
    o, labels = v125.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 28, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put16(0x8CBA1C2A, 0xE128, 0xE100)       # delay 40 -> 0
    put16(0x8CBA1C64, 0x7301, 0x737F)       # +1 -> +127
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
