"""
SF3 3rd Strike DC - v71 = v70 + INPUT DISPLAY always shows the player who trains.

v64 showed "the player who is not 0x8CE56EF9". With DUMMY SETTING > ACTION = CPU or HUMAN that byte holds the player who trains
(see v70), so the list showed the dummy's inputs. Now the constant ir_EF9 of IDREC points to 0x8CE50F61 = the dummy chosen at the
training character select (0 / 1; 0x8CE50F62 = the player who trains), which the game never changes during the training.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v67 as v67
import make_patch_v70 as v70
import pay

VERSION = 71
BASE = base.BASE

def build(o):
    o, labels = v70.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 3, n                                # + v70 px_EF9
    ok = set(pay.OK)
    v70.pconst(o, L, 'ir_EF9', 0x8CE56EF9, 0x8CE50F61)
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
