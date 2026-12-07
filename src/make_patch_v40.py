"""
Street Fighter III 3rd Strike (DC prototype T1213N) - v40 = v39 + BUTTON CONFIG on the character select also
in ARCADE (mode 0x8CE569F4 = 0; v37 SELW allowed only 1 VERSUS / 3 TRAINING).
SELW mode test 'cmp/eq #1,r0 / bt s_ok / cmp/eq #3,r0 / bf s_orig' ->
               'tst #0xFC,r0 / bf s_orig / cmp/eq #2,r0 / bt s_orig'  (modes 0, 1, 3; falls into s_ok).
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v37 as v37
import make_patch_v39 as v39

VERSION = 40
BASE = base.BASE

def bcond(at, target, op):
    d = (target - at - 4) // 2
    assert -128 <= d < 128 and (target - at) % 2 == 0
    return struct.pack('<H', op << 8 | (d & 0xFF))

def build(o):
    o, labels = v39.build(o)
    o = bytearray(o)
    def off(a): return a - BASE
    a = labels['s_idle'] + 4                 # after mov.l K_MODE,r1 / mov.b @r1,r0
    s_ok, s_orig = labels['s_ok'], labels['s_orig']
    assert s_ok == a + 8
    assert o[off(a):off(a) + 8] == bcond(a + 2, s_ok, 0x89)[::1].join([b'\x01\x88', b'\x03\x88' + bcond(a + 6, s_orig, 0x8B)]), o[off(a):off(a) + 8].hex()
    o[off(a):off(a) + 8] = (b'\xfc\xc8' + bcond(a + 2, s_orig, 0x8B) +
                            b'\x02\x88' + bcond(a + 6, s_orig, 0x89))
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
