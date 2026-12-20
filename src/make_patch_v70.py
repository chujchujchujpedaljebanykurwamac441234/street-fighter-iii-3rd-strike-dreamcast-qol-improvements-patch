"""
SF3 3rd Strike DC - v70 = v69 + POSITION RESET: the roles follow the player who pressed START.

v65 took "the dummy" from 0x8CE56EF9. The game sets that byte to the dummy only when the training starts with DUMMY SETTING >
ACTION = STAND / CROUCH / JUMP (0x8CB232C4); with CPU or HUMAN it keeps the value the TRAINING MENU left there (0x8CB23096:
the player who trains), so LEFT / RIGHT put the player into the corner and the dummy next to them (user report 2026-12-12).
Now:
  LEFT / RIGHT        the OTHER player (the opponent of the one who pressed START) with the back to that wall,
                      the one who pressed START right next to them
  DOWN+LEFT/RIGHT     the one who pressed START in the corner, the opponent next to them
  DOWN                middle (unchanged)
PRS2 sits in front of PRSTART (constant of the stub at 0x8CB229B0): while no reset is running it notes the opponent of the
asking player in PR+2; POSSET (v65) reads PR+2 instead of 0x8CE56EF9 (its constant px_EF9).
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v65 as v65
import make_patch_v67 as v67
import make_patch_v69 as v69
import pay

VERSION = 70
BASE = base.BASE
PR = v65.PR                 # +0 request, +1 step (v65), +2 player who goes to the wall for LEFT / RIGHT

SRC = r'''
; ======== v70: who asked for the reset
PRS2:
    mov.l p2_PR,r1
    mov.w @r1,r0
    tst r0,r0
    bf p2_go                ; a reset is running: keep the roles
    mov r4,r0
    and #1,r0
    xor #1,r0
    mov.b r0,@(2,r1)        ; the opponent of the asking player
p2_go:
    mov.l p2_F,r0
    jmp @r0
    nop
    .align 4
p2_PR:  .long 0x%08X
p2_F:   .long PRSTART
''' % PR

pay.SRC.append(SRC)

def pconst(o, L, k, old, new):
    """change a constant inside the payload (file offset of payload label k)"""
    i = pay.PSRC + 0x80 - BASE + L[k] - pay.PDST
    assert struct.unpack_from('<I', o, i)[0] == old, '%s = %08X' % (k, struct.unpack_from('<I', o, i)[0])
    struct.pack_into('<I', o, i, new)

def keep_old(prev, o):
    """pay.install assembles every source again: constants that earlier versions changed inside the payload (v69 ir_MAP / ps_MAP,
    v70 px_EF9, ...) come back from the previous build (old code does not move; zero words = padding the new code may now use)"""
    old = pay.image(prev); i = pay.PSRC + 0x80 - BASE
    d = [k for k in range(0, len(old), 4) if old[k:k + 4] != bytes(o[i + k:i + k + 4]) and old[k:k + 4] != bytes(4)]
    assert len(d) <= 64, ['%08X' % (pay.PDST + k) for k in d]
    for k in d: o[i + k:i + k + 4] = old[k:k + 4]
    return len(d)

def install(prev, labels):
    o, L = pay.install(prev, {k: v for k, v in labels.items() if not 0x8CED0000 <= v < 0x8CEE0000})
    v67.same_payload(labels, L)
    n = keep_old(prev, o)
    return o, L, n

def build(o):
    o, labels = v69.build(o)
    prev = o
    o, L, n = install(prev, labels)
    assert n == 2, n                                # v69: ir_MAP, ps_MAP
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB229B8, L['PRSTART'], L['PRS2'])
    pconst(o, L, 'px_EF9', 0x8CE56EF9, PR + 2)
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
