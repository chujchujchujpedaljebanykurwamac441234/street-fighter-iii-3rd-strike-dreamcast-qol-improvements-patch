"""
SF3 3rd Strike DC - v60 = v59 + three small display / sound fixes in TRAINING (user feedback on v59).

- CONTINUE / B / START played the confirm sound twice: at the press (0x8CB22BBC) and again when the pause really closes
  (0x8CB22838, since v58 a few frames later). The second call is removed.
- the FRAME DATA line is not drawn while a menu is open: BOXW tests 0x8CE56A32 (1 = pause menu / training menu shown,
  0 = fight, or pause menu hidden with X)
- ATTACK DATA (0x8CB3A092, rows at y 48 / 58 / 68) overlapped the FRAME DATA line (y 48): rows moved to 58 / 68 / 78
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v55 as v55
import make_patch_v59 as v59
from make_patch_v55 import sub

VERSION = 60
BASE = base.BASE

B = v55.SRC_B
B = sub(B, '''w_nb:
    mov.l W_OPT,r1
''', '''w_nb:
    mov.l W_A32,r1
    mov.b @r1,r0
    tst r0,r0
    bf w_out                ; a menu is open
    mov.l W_OPT,r1
''')
B = sub(B, 'W_FDD:  .long FDDRAW\n', 'W_FDD:  .long FDDRAW\nW_A32:  .long 0x8CE56A32\n')
v55.SRC_B = B

def patcher(o, ok):
    """put16(addr, old, new) / put32 on the bytearray o, changed offsets collected in ok"""
    def put16(a, old, new):
        i = a - BASE
        assert struct.unpack_from('<H', o, i)[0] == old, '%08X = %04X' % (a, struct.unpack_from('<H', o, i)[0])
        struct.pack_into('<H', o, i, new); ok.update((i, i + 1))
    def put32(a, old, new):
        i = a - BASE
        assert struct.unpack_from('<I', o, i)[0] == old, '%08X = %08X' % (a, struct.unpack_from('<I', o, i)[0])
        struct.pack_into('<I', o, i, new); ok.update(range(i, i + 4))
    return put16, put32

def build(o):
    o, labels = v59.build(o)
    prev = o
    o = bytearray(o); ok = set()
    put16, put32 = patcher(o, ok)
    put16(0x8CB22838, 0x430B, 0x0009)       # jsr @r3 (confirm sound) -> nop, @9 = 0 stays in the next instruction
    put16(0x8CB3A13C, 0x7530, 0x753A)       # ATTACK DATA rows: y + 10
    put16(0x8CB3A1E0, 0x753A, 0x7544)
    put16(0x8CB3A2F6, 0x7544, 0x754E)
    v43.check_refs(prev, o, ok)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
