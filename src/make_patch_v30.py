"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v30 = v29 + SYSTEM DIRECTION
values renamed: 'SYSTEM  NORMAL' -> 'SYSTEM  DEFAULT', 'SYSTEM  ORIGINAL' -> 'SYSTEM  CUSTOM'
(strings 0x8CCCFCFC (16 B slot) / 0x8CCCFD0C (20 B slot), only referenced by value table 0x8CD44298/9C).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v29 as v29

VERSION = 30
BASE = base.BASE

def build(o):
    o, labels = v29.build(o)
    o = bytearray(o)
    for a, old, new, slot in ((0x8CCCFCFC, b'SYSTEM  NORMAL\0', b'SYSTEM  DEFAULT\0', 16),
                              (0x8CCCFD0C, b'SYSTEM  ORIGINAL\0', b'SYSTEM  CUSTOM\0', 20)):
        k = a - BASE
        assert bytes(o[k:k + len(old)]) == old and len(new) <= slot
        o[k:k + slot] = new.ljust(slot, b'\0')
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
