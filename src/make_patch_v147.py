"""
SF3 3rd Strike DC - v147 = v146 + own TRAINING MENU hints for RECORDING MODE and REPLAY.

User 2026-12-16: RECORDING hint "LEFT/RIGHT: CHARACTER YOU PLAY" -> "LEFT/RIGHT: CHARACTER TO RECORD"; REPLAY should suggest
playing the character opposite to the recorded one.
- RECORDING row: the v109 hint line calls the text fn through its payload constant m109_TXT with the row (1 / 2) at @(4,r15). That constant
  now points to HTXT: row 1 -> T_REC, else T_RPL, centred, then the text fn 0x8CB3635E. FREEZE FRAME (v116) calls through its
  own constant and keeps "LEFT/RIGHT: CHARACTER YOU PLAY".
- REPLAY row: since v125 it has no choice and no hint (you control the character that was NOT recorded). RECM14 in front of
  RECM13 (constant 0x8CD90094, menu cursor fn, r5 = cursor slot, r6 = page, 7 = main): after the chain, on the main page in
  TRAINING, cursor 0x8CE56926[r5] on row 2 and no press this frame (A04 0x8CE56A04 = 0): T_RPL on row 27.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v146 as v146
import pay

VERSION = 147
BASE = base.BASE
T_REC = 'LEFT/RIGHT: CHARACTER TO RECORD'
T_RPL = 'YOU PLAY THE CHARACTER YOU DID NOT RECORD'
assert len(T_RPL) <= 48

SRC = r'''
; ======== v147: RECORDING / REPLAY hints
HTXT:                       ; called instead of the text fn by the v109 hint; @(4,r15) = row
    mov.l @(4,r15),r0
    mov.l h147_TR,r7
    mov #%(XR)d,r4
    cmp/eq #1,r0
    bf h147_d
    mov.l h147_TC,r7
    mov #%(XC)d,r4
h147_d:
    mov.l h147_F,r0
    jmp @r0
    nop
    .align 4
h147_F:  .long 0x8CB3635E
h147_TC: .long h147_sc
h147_TR: .long h147_sr
h147_sc: .ascii "%(TC)s"
    .byte 0
h147_sr: .ascii "%(TR)s"
    .byte 0
    .align 4
RECM14:
    mov r6,r0
    cmp/eq #7,r0
    bt h147_main
    mov.l h147_F2,r0
    jmp @r0
    nop
h147_main:
    sts.l pr,@-r15
    mov.l r5,@-r15
    mov.l h147_F2,r0
    jsr @r0                 ; RECM13 -> ...
    nop
    mov.l @r15+,r5
    mov.l r0,@-r15
    mov.l h147_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf h147_r
    mov.l h147_A04,r1
    mov.w @r1,r0
    extu.w r0,r0
    tst r0,r0
    bf h147_r
    mov.l h147_CUR,r1
    add r5,r1
    mov.b @r1,r0
    cmp/eq #2,r0
    bf h147_r
    mov.l h147_TR2,r7
    mov #%(XR)d,r4
    mov #27,r5
    mov #25,r6
    mov.l h147_TX2,r0
    jsr @r0
    nop
h147_r:
    mov.l @r15+,r0
    lds.l @r15+,pr
    rts
    nop
    .align 4
h147_F2:   .long RECM13
h147_MODE: .long 0x8CE569F4
h147_A04:  .long 0x8CE56A04
h147_CUR:  .long 0x8CE56926
h147_TR2:  .long h147_sr
h147_TX2:  .long 0x8CB3635E
''' % dict(TC=T_REC, TR=T_RPL, XC=(48 - len(T_REC)) // 2, XR=(48 - len(T_RPL)) // 2)
pay.SRC.append(SRC)

def build(o):
    o, labels = v146.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    v70.pconst(o, L, 'm109_TXT', 0x8CB3635E, L['HTXT'])
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CD90094, L['RECM13'], L['RECM14'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
