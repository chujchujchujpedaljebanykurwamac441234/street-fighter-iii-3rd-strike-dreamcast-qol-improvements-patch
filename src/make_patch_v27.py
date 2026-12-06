"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v27 = v26 + BOTH players
choose the stage in VERSUS (shared stage cursor 0x8CE56A06, first A confirms).
  0x8CB3273C  cmp/eq #2,r0 -> clrt: the auto-confirmed handicap always gives sub-state 2 (stage
              select) instead of 1 (wait) when the other player already selects
  0x8CB32896  tst r2,r4 -> sett: B in stage select does nothing (was: back to handicap)
  0x8CB3292C  (old handicap input, dead since v26) -> SW: stage input that returns 0 and clears
              0x8CE56A04 once the stage is confirmed (lock 0x8CE58352), else 0x8CB32A16
  0x8CB32856  bsr 0x8CB32A16 -> bsr SW
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v26 as v26

VERSION = 27
BASE = base.BASE
SRC_SW = r'''
SW:
    mov.l K_LOCK,r0
    mov.b @r0,r0
    tst r0,r0
    bt STAGEIN
    mov #0,r0
    mov.l K_A04,r1
    rts
    mov.w r0,@r1
    .align 4
K_LOCK: .long 0x8CE58352
K_A04:  .long 0x8CE56A04
'''

def build(o):
    o, labels = v26.build(o)
    o = bytearray(o)
    def put16(a, old, new):
        k = a - BASE
        assert struct.unpack('<H', o[k:k + 2])[0] == old, 'unexpected %08X' % a
        o[k:k + 2] = struct.pack('<H', new)
    put16(0x8CB3273C, 0x8802, 0x0008)        # cmp/eq #2,r0 -> clrt
    put16(0x8CB32896, 0x2428, 0x0018)        # tst r2,r4 -> sett
    blobs, l = assemble({0x8CB3292C: SRC_SW, 0x8CB32856: 'bsr SW\n'}, extra_labels={'STAGEIN': 0x8CB32A16})
    k = 0x8CB3292C - BASE
    assert o[k:k + 2] == bytes.fromhex('224f')   # sts.l pr,@-r15 (old handicap input entry)
    assert 0x8CB3292C + len(blobs[0x8CB3292C]) <= 0x8CB32A16
    for org, data in blobs.items():
        if org == 0x8CB32856:
            assert struct.unpack('<H', o[org - BASE:org - BASE + 2])[0] >> 12 == 0xB
        o[org - BASE:org - BASE + len(data)] = data
    labels.update(l)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
