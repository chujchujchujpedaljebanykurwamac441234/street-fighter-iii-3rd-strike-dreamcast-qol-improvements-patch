"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v23 DIAG (FIT gate) (late-scene reason) (checkpoints A-D) (v19 + slow-frame tick start / TA end lines) (pause stats with
slowdown counters, see v19_src.py). `python make_patch_v19.py b` = v19b: same counters, early
render disabled (= v6 behaviour) for comparison. Not for release.
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
B = len(sys.argv) > 1 and sys.argv[1] == 'b'
sys.argv = sys.argv[:1]
import make_patch_v3 as base
import make_patch_v11 as v11
import make_patch_v16 as v16
import v23_src as v19_src, v19b_src

VERSION = '23 diag'
v11.v9_src = v19b_src if B else v19_src
FREE2, FREE2_END = 0x8CB93D0C, 0x8CB93F4A    # unreferenced function (deadfuncs), 574 bytes
_asm = v11.assemble
def _assemble(srcs, extra_labels=None):     # pause-text part (STATSX/FMT/STATS) -> FREE2
    srcs = dict(srcs)
    a = srcs[0x8CC34340]; i = a.index('; ---- diag: pause menu item text hook')
    srcs[0x8CC34340] = a[:i]; srcs[FREE2] = a[i:]
    blobs, l = _asm(srcs, extra_labels)
    assert FREE2 + len(blobs[FREE2]) <= FREE2_END
    return blobs, l
v11.assemble = _assemble

def build(o):
    o, labels = v16.build(o)
    o = bytearray(o)
    assert labels['TXTPX'] == 0x8CD62AE0
    k = labels['G_TX'] - base.BASE
    assert struct.unpack('<I', o[k:k + 4])[0] == 0x8CD62AE0
    o[k:k + 4] = struct.pack('<I', labels['STATSX'])
    k = 0x8CB1126C - base.BASE                # loop-top call -> W_TS (wraps v6 W_TOP)
    assert struct.unpack('<I', o[k:k + 4])[0] == labels['W_TOP']
    o[k:k + 4] = struct.pack('<I', labels['W_TS'])
    for pool, w, slot in ((0x8CD5A65C, 'W_CA', 'O_CA'), (0x8CD5A660, 'W_CB', 'O_CB'), (0x8CD5A648, 'W_CD', 'O_CD')):
        k = pool - base.BASE; old = o[k:k + 4]
        q = labels[slot] - base.BASE
        assert o[q:q + 4] == bytes(4)
        o[q:q + 4] = old
        o[k:k + 4] = struct.pack('<I', labels[w])
        print('pool %08X %08X -> %s' % (pool, struct.unpack('<I', old)[0], w))
    print('STATS at %08X, STATSX %08X' % (labels['STATS'], labels['STATSX']))
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
