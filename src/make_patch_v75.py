"""
SF3 3rd Strike DC - v75 = v74 + FRAME DATA line shows "--" at the start of every training session.

User 2026-12-12: after leaving and entering the training mode again the frame data line still showed the last result of the
previous session, and in the first session after power-on there was no line at all until the first attack.
- FDCLR (in front of BOXW2, constant tk_BOX of TKW): outside the training fight (mode 0x8CE569F4 != 3 or scene
  0x8CE54F8E/8F != 2/2: menus, character select, other modes) the frame data state S (0x8CEE4100, 64 bytes) is cleared.
- FDD2 (constant w2_FDD of BOXW2): while S+6 ("result shown") is 0 the line reads
  "STARTUP -- ACTIVE -- RECOVERY -- ADV --" (same place, same colour); afterwards FDDRAW as before.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v74 as v74
import pay

VERSION = 75
BASE = base.BASE
S = 0x8CEE4100
DASH = 'STARTUP -- ACTIVE -- RECOVERY -- ADV --'

SRC = r'''
; ======== v75: frame data "--" at the start of a training session
FDCLR:
    mov.l fc_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf fc_clr
    mov.l fc_SCN,r1
    mov.w @r1,r0
    mov.w fc_22,r1
    cmp/eq r1,r0
    bt fc_go
fc_clr:
    mov.l fc_S,r1           ; not in the training fight: forget the last result
    mov #16,r2
    mov #0,r0
fc_l:
    mov.l r0,@r1
    dt r2
    bf/s fc_l
    add #4,r1
fc_go:
    mov.l fc_B,r0
    jmp @r0
    nop
fc_22:  .word 0x0202
    .align 4
fc_MODE: .long 0x8CE569F4
fc_SCN:  .long 0x8CE54F8E
fc_S:    .long 0x%(S)08X
fc_B:    .long BOXW2

FDD2:
    mov.l f5_S,r1
    mov.b @(6,r1),r0
    tst r0,r0
    bt f5_dash
    mov.l f5_F,r0
    jmp @r0
    nop
f5_dash:
    mov #3,r4
    mov #6,r5
    mov #25,r6
    mov.l f5_T,r7
    mov.l f5_TXT,r0
    jmp @r0                 ; tail call: returns to BOXW2
    nop
    .align 4
f5_S:   .long 0x%(S)08X
f5_F:   .long FDDRAW
f5_TXT: .long 0x8CB3635E
f5_T:   .long T_DASH
T_DASH: .ascii "%(DASH)s"
        .byte 0
    .align 4
''' % dict(S=S, DASH=DASH)
assert (len(DASH) + 1) % 2 == 0
pay.SRC.append(SRC)

def build(o):
    o, labels = v74.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 4, n                                # ir_MAP, ps_MAP, px_EF9, ir_EF9
    ok = set(pay.OK)
    v70.pconst(o, L, 'w2_FDD', L['FDDRAW'], L['FDD2'])
    v70.pconst(o, L, 'tk_BOX', L['BOXW2'], L['FDCLR'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
