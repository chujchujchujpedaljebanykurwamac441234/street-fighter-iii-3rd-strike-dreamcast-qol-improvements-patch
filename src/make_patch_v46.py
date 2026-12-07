"""
SF3 3rd Strike DC - v46 = v45 + OPTION autosave also when only keyboard keys (KMAP) were changed.

Options are snapshotted by 0x8CB26978 (0x8CE569A4 -> 0x8CE56954; pools 0x8CB14250, 0x8CB148F4, 0x8CB154C0,
0x8CB1AC74, 0x8CB1C9F4) and compared on OPTION exit by 0x8CB26A1A (pool 0x8CB1C9E4, 1 = changed -> autosave
when on). KMAP is not part of them.
KSNAP: original snapshot + KSB = KMAP.  KCMP: original compare; if 0, 1 when KMAP != KSB.
Code in the unreferenced game fn 0x8CB2E9AC..0x8CB2EA92.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v45 as v45

VERSION = 46
BASE = base.BASE
R_I = (0x8CB2E9AC, 0x8CB2EA92)
SNAP_POOLS = (0x8CB14250, 0x8CB148F4, 0x8CB154C0, 0x8CB1AC74, 0x8CB1C9F4)
CMP_POOL = 0x8CB1C9E4

SRC = r'''
KSNAP:
    sts.l pr,@-r15
    mov.l N_SNAP,r0
    jsr @r0
    nop
    mov.l N_KMAP,r4
    mov.l N_KSB,r5
    mov #32,r6
n_lp:
    mov.b @r4+,r1
    mov.b r1,@r5
    dt r6
    bf/s n_lp
    add #1,r5
    lds.l @r15+,pr
    rts
    nop
KCMP:
    sts.l pr,@-r15
    mov.l N_CMP,r0
    jsr @r0
    nop
    tst r0,r0
    bf c_out
    mov.l N_KMAP,r4
    mov.l N_KSB,r5
    mov #32,r6
c_lp:
    mov.b @r4+,r1
    mov.b @r5+,r2
    cmp/eq r1,r2
    bf c_dif
    dt r6
    bf c_lp
    bra c_out
    nop
c_dif:
    mov #1,r0
c_out:
    lds.l @r15+,pr
    rts
    nop
    .align 4
N_SNAP: .long 0x8CB26978
N_CMP:  .long 0x8CB26A1A
N_KMAP: .long %d
N_KSB:  .long KSB
KSB:    .long 0, 0, 0, 0, 0, 0, 0, 0
'''

def build(o):
    o, labels = v45.build(o)
    prev = o
    o = bytearray(o)
    orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
    def off(a): return a - BASE
    def rd32(a): return struct.unpack_from('<I', o, off(a))[0]
    def wr32(a, v): struct.pack_into('<I', o, off(a), v)
    lo, hi = R_I
    blobs, L = assemble({lo: SRC % labels['KMAP']})
    b = blobs[lo]
    assert o[off(lo):off(hi)] == orig[off(lo):off(hi)], 'space used'
    assert lo + len(b) <= hi, hex(lo + len(b))
    o[off(lo):off(lo) + len(b)] = b
    print('blob %08X..%08X (limit %08X)' % (lo, lo + len(b), hi))
    for p in SNAP_POOLS:
        assert rd32(p) == 0x8CB26978, hex(p); wr32(p, L['KSNAP'])
    assert rd32(CMP_POOL) == 0x8CB26A1A; wr32(CMP_POOL, L['KCMP'])
    ok = set()
    for p in SNAP_POOLS + (CMP_POOL,): ok.update(range(off(p), off(p) + 4))
    v43.DEAD_SRC[:] = [R_I]
    v43.check_refs(prev, o, ok)
    labels.update(L)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
