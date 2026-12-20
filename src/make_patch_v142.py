"""
SF3 3rd Strike DC - v142 = v141 + "RECORDING" / "REPLAY" at the top of the screen while one runs.

User 2026-12-15: the game leaves REPLAY when the recording has been played (fine), but RECORDING / REPLAY should be clearly
shown while they run, e.g. a line at the very top of the screen.
- RPL in front of SWG (v134, itself in front of HPD v124) on the 4 tick pools: after HPD, with the same conditions (TRAINING, fight scene 0x0202, drawn
  frame, no menu shown) and A1F 0x8CE56A1F = 1 / 2 -> "RECORDING", 3 -> "REPLAY", centred on text row 0 (fn 0x8CB3635E).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v49 as v49
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v141 as v141
import pay

VERSION = 142
BASE = base.BASE
ROW, COL = 0, 25
T_REC, T_RPL = 'RECORDING', 'REPLAY'

SRC = r'''
; ======== v142: RECORDING / REPLAY line
RPL:
    sts.l pr,@-r15
    mov.l q142_F,r0
    jsr @r0                 ; SWG -> HPD -> RPW -> ... -> the tick
    nop
    mov.l r0,@-r15
    mov.l q142_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf q142_r
    mov.l q142_SCN,r1
    mov.w @r1,r0
    mov.w q142_22,r1
    cmp/eq r1,r0
    bf q142_r
    mov.l q142_SKIP,r1
    mov.b @r1,r0
    tst r0,r0
    bf q142_r
    mov.l q142_A32,r1
    mov.b @r1,r0
    tst r0,r0
    bf q142_r
    mov.l q142_A1F,r1
    mov.b @r1,r0
    extu.b r0,r0
    mov.l q142_TR,r7
    mov #%(XR)d,r4
    cmp/eq #3,r0
    bt q142_d
    mov.l q142_TC,r7
    mov #%(XC)d,r4
    cmp/eq #1,r0
    bt q142_d
    cmp/eq #2,r0
    bf q142_r
q142_d:
    mov #%(ROW)d,r5
    mov #25,r6
    mov.l q142_TXT,r0
    jsr @r0
    nop
q142_r:
    mov.l @r15+,r0
    lds.l @r15+,pr
    rts
    nop
q142_22:   .word 0x0202
    .align 4
q142_F:    .long SWG
q142_MODE: .long 0x8CE569F4
q142_SCN:  .long 0x8CE54F8E
q142_SKIP: .long 0x8CE17E84
q142_A32:  .long 0x8CE56A32
q142_A1F:  .long 0x8CE56A1F
q142_TXT:  .long 0x8CB3635E
q142_TC:   .long q142_sc
q142_TR:   .long q142_sr
q142_sc:   .ascii "%(TC)s"
    .byte 0
q142_sr:   .ascii "%(TR)s"
    .byte 0
    .align 4
''' % dict(ROW=ROW, XC=(48 - len(T_REC)) // 2, XR=(48 - len(T_RPL)) // 2, TC=T_REC, TR=T_RPL)
pay.SRC.append(SRC)

def build(o):
    o, labels = v141.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p in v49.POOLS: put32(p, L['SWG'], L['RPL'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
