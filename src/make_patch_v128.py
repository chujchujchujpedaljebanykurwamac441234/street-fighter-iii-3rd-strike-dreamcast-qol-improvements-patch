"""
SF3 3rd Strike DC - v128 = v127 + recordings never outlive a TRAINING session.

User 2026-12-13: the first RECORDING MODE of a session made the dummy play an old recording from earlier sessions; leaving and
entering TRAINING must always give an empty recording slot (nothing kept, nothing saved).
- TRCLR on pool 0x8CB30288 (training start step 0x8CB301BE, once per TRAINING entry incl. CHARACTER CHANGE, not on menu
  restarts; it already clears the "recording exists" flag 0x8CE56A36): calls TOINI (v114), then zeroes
  the tape buffer 0x8CE1916C .. 0x8CE1CD6C (header + both tracks; same as after power-on), v118 hitstop counters + bitmaps
  VAR+0x1000 .. VAR+0x1E10, v105 SAVE track VAR+0x2000 (0x1C1C), v105 TV flags RS+0/+1 and last recorded RS+4.
The training tape is never written to the VMU (only VERSUS REPLAY SAVE writes this buffer to a card, on request).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v105 as v105
import make_patch_v118 as v118
import make_patch_v127 as v127
import pay

VERSION = 128
BASE = base.BASE
TAPE, TAPEN = 0x8CE1916C, 0x3C00
Q, QN = v118.Q, v118.BM + 2 * v118.BMSZ - v118.Q
SV, SVN = v105.SAVE, (v105.TLEN + 3) & ~3
assert TAPE + TAPEN == 0x8CE1CD6C and QN % 4 == 0 and SV + SVN <= 0x8CEE4000

SRC = r'''
; ======== v128: empty recording slot at every TRAINING entry
TRCLR:
    sts.l pr,@-r15
    mov.l c128_F,r0
    jsr @r0                 ; TOINI -> 0x8CB24262
    nop
    mov.l c128_T,r4
    mov.l c128_TN,r5
    bsr c128_z
    nop
    mov.l c128_Q,r4
    mov.l c128_QN,r5
    bsr c128_z
    nop
    mov.l c128_S,r4
    mov.l c128_SN,r5
    bsr c128_z
    nop
    mov.l c128_RS,r1
    mov #0,r0
    mov.b r0,@r1
    mov.b r0,@(1,r1)
    mov.b r0,@(4,r1)
    lds.l @r15+,pr
    rts
    nop
c128_z:                     ; r4 = address, r5 = bytes (multiple of 4)
    mov #0,r0
c128_l:
    mov.l r0,@r4
    add #-4,r5
    cmp/pl r5
    bt/s c128_l
    add #4,r4
    rts
    nop
    .align 4
c128_F:  .long TOINI
c128_T:  .long 0x%(T)08X
c128_TN: .long 0x%(TN)X
c128_Q:  .long 0x%(Q)08X
c128_QN: .long 0x%(QN)X
c128_S:  .long 0x%(S)08X
c128_SN: .long 0x%(SN)X
c128_RS: .long 0x%(RS)08X
''' % dict(T=TAPE, TN=TAPEN, Q=Q, QN=QN, S=SV, SN=SVN, RS=v105.RS)
pay.SRC.append(SRC)

def build(o):
    o, labels = v127.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 33, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB30288, L['TOINI'], L['TRCLR'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
