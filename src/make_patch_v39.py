"""
Street Fighter III 3rd Strike (DC prototype T1213N) - v39 = v37 + character colour chosen by the ACTION
assigned in BUTTON CONFIG, not by the physical button.

Select input 0x8CB3155A(r4 = player): new presses (game pad 0x8CE4FD9C / 0x8CE4FDA0 & ~previous) in r14,
  bsr 0x8CB31794 (direction helper, r4 = bits) at 0x8CB31582, then r14 & 0x3F0 = colour buttons
  (0x150 = LP+HP+MK held together within 3 frames = 7th colour).
The helper 0x8CB31794 (also called from 0x8CB31CAE, held directions) becomes a jump to SELH: the same
  direction code, and when returning to 0x8CB31586 r14 is rebuilt: bits outside 0x3F0 kept, each pressed
  slot k (bit 0x10 << k, k = 0..5) adds table 0x8CCB98B0[cfg[k]] (LP 0x10 .. HK 0x200, combos, NONE 0),
  cfg = 0x8CE18110 + 0x200 * [0x8CE56A1D] + 8 * player (the same config the battle mapper 0x8CB25C4A uses).
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v37 as v37

VERSION = 39
BASE = base.BASE
HELPER = 0x8CB31794
R_SEL = (0x8CBAB8A0, 0x8CBAB8A0 + 220)     # dead function, no outside reads/branches into it

SRC_SEL = r'''
SELH:
    mov #15,r3
    and r3,r4
    extu.w r4,r5
    mov r5,r0
    cmp/eq #1,r0
    bt h_d1
    cmp/eq #2,r0
    bt h_d2
    cmp/eq #9,r0
    bt h_d1
    cmp/eq #6,r0
    bt h_d2
    mov #12,r0
    and r4,r0
    bra h_chk
    extu.w r0,r0
h_d1:
    bra h_chk
    mov #1,r0
h_d2:
    mov #2,r0
h_chk:
    sts pr,r1
    mov.l C_RET,r2
    cmp/eq r1,r2
    bf h_out
    mov r0,r7               ; direction result
    mov.l C_A1D,r1
    mov.b @r1,r1
    extu.b r1,r1
    shll8 r1
    shll r1                 ; 0x200 * mode
    mov.l C_BLK,r2
    add r2,r1
    exts.w r13,r2
    shll2 r2
    shll r2
    add r2,r1               ; cfg of the player
    mov.w C_KEEP,r6
    and r14,r6              ; non-attack bits kept
    mov #0,r3               ; slot
    mov #16,r4              ; its bit
h_lp:
    tst r4,r14
    bt h_nx
    mov r3,r0
    mov.b @(r0,r1),r0
    extu.b r0,r0
    mov #12,r5
    cmp/hs r5,r0
    bt h_nx
    shll r0
    mov.l C_TBL,r5
    mov.w @(r0,r5),r5
    extu.w r5,r5
    or r5,r6
h_nx:
    add #1,r3
    shll r4
    mov r3,r0
    cmp/eq #6,r0
    bf h_lp
    mov r6,r14
    mov r7,r0
h_out:
    rts
    nop
C_KEEP: .word 0xFC0F
    .align 4
C_RET: .long 0x8CB31586
C_A1D: .long 0x8CE56A1D
C_BLK: .long 0x8CE18110
C_TBL: .long 0x8CCB98B0
'''

def build(o):
    o, labels = v37.build(o)
    o = bytearray(o)
    orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
    def off(a): return a - BASE
    lo, hi = R_SEL
    assert o[off(lo):off(hi)] == orig[off(lo):off(hi)], 'space used'
    blobs, L = assemble({lo: SRC_SEL})
    b = blobs[lo]; assert lo + len(b) <= hi
    o[off(lo):off(lo) + len(b)] = b
    print('blob %08X..%08X (limit %08X)' % (lo, lo + len(b), hi))
    # helper -> jump to SELH (r0 is the helper's result anyway; PR untouched)
    assert o[off(HELPER):off(HELPER) + 4] == bytes.fromhex('0fe33924')   # mov #15,r3 / and r3,r4
    tr = bytes.fromhex('01d0 2b40 0900 0900') + struct.pack('<I', L['SELH'])
    assert HELPER % 4 == 0
    o[off(HELPER):off(HELPER) + len(tr)] = tr
    check_refs(orig, o, v37.build(orig)[0])
    labels.update(L)
    return bytes(o), labels

def check_refs(orig, new, prev):
    """No unchanged code may read (PC-relative) or branch into bytes this version changes, except the
    helper entry itself."""
    ch = set(i for i in range(len(orig)) if new[i] != prev[i])
    ok = set(range(HELPER - BASE, HELPER - BASE + 2))
    bad = []
    for i in range(0, len(orig) - 1, 2):
        if i in ch or i + 1 in ch: continue
        op = struct.unpack_from('<H', prev, i)[0]; a = BASE + i; t = None
        if op >> 12 == 0xD or op >> 8 == 0xC7: t = (a & ~3) + 4 + (op & 0xFF) * 4; n = 4
        elif op >> 12 == 0x9: t = a + 4 + (op & 0xFF) * 2; n = 2
        elif op >> 12 in (0xA, 0xB):
            dd = op & 0xFFF; dd -= 0x1000 if dd & 0x800 else 0; t = a + 4 + dd * 2; n = 2
        elif op & 0xFF00 in (0x8900, 0x8B00, 0x8D00, 0x8F00):
            dd = op & 0xFF; dd -= 0x100 if dd & 0x80 else 0; t = a + 4 + dd * 2; n = 2
        if t is None: continue
        hit = set(t - BASE + k for k in range(n)) & ch
        if hit and not hit <= ok: bad.append('%08X -> %08X' % (a, t))
    for i in range(0, len(orig) - 3, 4):
        if i in ch: continue
        v = struct.unpack_from('<I', prev, i)[0]
        if BASE <= v < BASE + len(orig) and (v - BASE) in ch and (v - BASE) not in ok:
            bad.append('ptr %08X -> %08X' % (BASE + i, v))
    assert not bad, 'v39 overwrites bytes used by live code: ' + ', '.join(bad[:20])

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
