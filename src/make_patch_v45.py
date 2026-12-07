"""
SF3 3rd Strike DC - v45 = v44 + Enter accepts in the game's own menus (bug since v42).

Menu decision 0x8CB20472 compares the newly pressed bits from REP 0x8CB208EE EXACTLY (0x80 accept, 0x100 back,
directions). Keyboard Enter = Start + synthetic A (0x480) -> matched nothing; Esc (0x100 only) was fine.
Fix: REP entry 0x8CB208EE -> KREP: run REP, then for keyboard players (KPL[r4]) drop markers 0x3000 and,
when A (0x80) is in the result, drop Start (0x400). Fight input (pad words / mapper) is unchanged,
so Enter is still Start in a fight.
Code after v44 in the dead fn 0x8CC32DF6..0x8CC32EF4.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v44 as v44

VERSION = 45
BASE = base.BASE
REP = 0x8CB208EE
ORIG_HEAD = bytes.fromhex('e62ffc7f4c661cd00046')   # mov.l r14,@-r15 / add #-4,r15 / extu.b r4,r6 / mov.l A24,r0 / shll r6

SRC = r'''
KREP:
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l R_OREP,r0
    jsr @r0
    nop
    mov.l @r15+,r4
    lds.l @r15+,pr
    mov.l R_KPL,r1
    extu.b r4,r2
    add r2,r1
    mov.b @r1,r1
    tst r1,r1
    bt r_out
    mov.w R_NMK,r1
    and r1,r0
    tst #0x80,r0
    bt r_out
    mov.w R_NST,r1
    and r1,r0
r_out:
    rts
    nop
; displaced head of REP, then continue at REP + 10
OREP:
    mov.l r14,@-r15
    add #-4,r15
    extu.b r4,r6
    mov.l R_A24,r0
    shll r6
    mov.l R_BACK,r1
    jmp @r1
    nop
R_NMK:  .word 0xCFFF
R_NST:  .word 0xFBFF
    .align 4
R_OREP: .long OREP
R_KPL:  .long %d
R_A24:  .long 0x8CE56A24
R_BACK: .long 0x8CB208F8
'''

def build(o):
    o, labels = v44.build(o)
    prev = o
    o = bytearray(o)
    def off(a): return a - BASE
    org = (labels['S_KMAP'] + 4 + 3) & ~3
    lo, hi = org, v44.R_H[1]
    blobs, L = assemble({lo: SRC % labels['KPL']})
    b = blobs[lo]
    assert o[off(lo):off(hi)] == open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()[off(lo):off(hi)]
    assert lo + len(b) <= hi, hex(lo + len(b))
    o[off(lo):off(lo) + len(b)] = b
    print('blob %08X..%08X (limit %08X)' % (lo, lo + len(b), hi))
    assert bytes(o[off(REP):off(REP) + 10]) == ORIG_HEAD
    stub = struct.pack('<HHH', 0xD001, 0x402B, 0x0009) + struct.pack('<I', L['KREP'])   # mov.l @(1,pc),r0; jmp @r0; nop; .long
    assert (REP + 6) % 4 == 0
    o[off(REP):off(REP) + 10] = stub
    ok = set(range(off(REP), off(REP) + 2))      # callers enter at REP itself
    v43.DEAD_SRC[:] = [v44.R_H]
    v43.check_refs(prev, o, ok)
    labels.update(L)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
