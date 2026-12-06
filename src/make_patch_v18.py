"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v18 DIAG = v16 (early render
with the v13 policy, 240p, no VMU warning) + on-screen render statistics in every pause menu
(3 lines under the items, hex; counters cleared when the pause ends). Not for release.
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v11 as v11
import make_patch_v16 as v16
import v18_src

VERSION = '18 diag'
v11.v9_src = v18_src

def build(o):
    o, labels = v16.build(o)
    o = bytearray(o)
    assert labels['TXTPX'] == 0x8CD62AE0
    k = labels['G_TX'] - base.BASE
    assert struct.unpack('<I', o[k:k + 4])[0] == 0x8CD62AE0
    o[k:k + 4] = struct.pack('<I', labels['STATSX'])
    print('STATS at %08X, STATSX %08X' % (labels['STATS'], labels['STATSX']))
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
