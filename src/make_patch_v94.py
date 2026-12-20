"""
SF3 3rd Strike DC - v94 = v93 + DUMMY SETTING > ACTION only STAND / CROUCH / JUMP (CPU and HUMAN removed).

User request 2026-12-12: the second pad already moves the dummy (v84) and the dummy goes back to its setting after the last
input, so CPU / HUMAN are not needed. The value limits of the training pages are bytes at 0x8CCB97BC + 12*page + 6*sub + row
(read by 0x8CB23ACC; LEFT below 0 -> limit, RIGHT above the limit -> 0); the values live at 0x8CE1CD8C + 8*page + 4*sub + row
(ACTION = 0x8CE1CD8C, copied to 0x8CE1CD6C when the fight starts). ACTION's limit 4 -> 2.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v80 as v80
import make_patch_v93 as v93

VERSION = 94
BASE = base.BASE
LIM = 0x8CCB97BC

def build(o):
    o, labels = v93.build(o)
    o = bytearray(o)
    assert o[LIM - BASE] == 4
    o[LIM - BASE] = 2
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
