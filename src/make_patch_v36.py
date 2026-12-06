"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v36 = v35 + NO TIME LIMIT on the
character select (and the following selection screens that use the same timer).
Select timer = object kind 105 (handler 0x8CB6F460, created by 0x8CB6F582 from the select inits
0x8CB30342 / 0x8CB32DAE): frame counter 0x8CE5500E (50 = 1 s on PAL) -> seconds 0x8CE5500B (BCD, 0x30).
  0x8CB6F4AA  add #-1,r3 (frame counter decrement) -> nop: the counter stays at 50, seconds never drop.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v35 as v35

VERSION = 36
BASE = base.BASE
SITE = 0x8CB6F4AA

def build(o):
    o, labels = v35.build(o)
    o = bytearray(o)
    k = SITE - BASE
    assert o[k:k + 2].hex() == 'ff73', o[k:k + 2].hex()
    o[k:k + 2] = bytes.fromhex('0900')
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
