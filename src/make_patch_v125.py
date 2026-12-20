"""
SF3 3rd Strike DC - v125 = v124 + REPLAY always plays the newest recording; the 1P / 2P choice only on RECORDING MODE.

User 2026-12-13: REPLAY in the TRAINING MENU should just replay the latest recording, without choosing 1P / 2P.
- The main page string 2 (entry 0x8CD44960) -> "REPLAY" (was v109 "REPLAY 1P").
- RECM9 (v109): its row test "cmp/eq #2" -> #127 (in place), so REPLAY gets no LEFT / RIGHT toggle and no hint line.
- RECM13 in front of RECM12 (constant 0x8CD90094), main page (r6 7): runs the chain; a confirm (A04 0x80 / 0x200) on row 2
  in TRAINING gives the roles of the newest recording before the game restarts: you control the character that was NOT
  recorded (RS+4 = last recorded + 1; none known -> roles unchanged): the v98 swap (F61 / EF9 = old F62, F62 / WHO / A33 =
  new), as RECM9 did with the choice.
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
import make_patch_v119 as v119
import make_patch_v124 as v124
import pay

VERSION = 125
BASE = base.BASE

SRC = r'''
; ======== v125: REPLAY = the newest recording
RECM13:
    mov r6,r0
    cmp/eq #7,r0
    bt r125_main
    mov.l r125_F,r0
    jmp @r0
    nop
r125_main:
    sts.l pr,@-r15
    mov.l r5,@-r15
    mov.l r125_F,r0
    jsr @r0                 ; RECM12 -> ...
    nop
    mov.l @r15+,r5
    mov.l r0,@-r15
    mov.l r125_A04,r1
    mov.w @r1,r0
    extu.w r0,r0
    mov.w r125_280,r2
    tst r2,r0
    bt r125_r
    mov.l r125_CUR,r1
    add r5,r1
    mov.b @r1,r0
    cmp/eq #2,r0
    bf r125_r               ; not REPLAY
    mov.l r125_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf r125_r
    mov.l r125_RS,r1
    mov.b @(4,r1),r0
    tst r0,r0
    bt r125_r               ; who recorded is not known
    add #-1,r0
    xor #1,r0
    and #1,r0
    mov r0,r3               ; you control the other one
    mov.b r0,@(3,r1)
    mov.l r125_F62,r4
    mov.b @r4,r0
    cmp/eq r3,r0
    bt r125_r
    mov.l r125_F61,r1       ; the v98 swap
    mov.b r0,@r1
    mov.l r125_EF9,r1
    mov.b r0,@r1
    mov.b r3,@r4
    mov.l r125_WHO,r1
    mov.b r3,@r1
    mov.l r125_A33,r1
    mov.b r3,@r1
r125_r:
    mov.l @r15+,r0
    lds.l @r15+,pr
    rts
    nop
r125_280: .word 0x0280
    .align 4
r125_F:    .long RECM12
r125_A04:  .long 0x8CE56A04
r125_CUR:  .long 0x8CE56926
r125_MODE: .long 0x8CE569F4
r125_RS:   .long 0x%(RS)08X
r125_F61:  .long 0x8CE50F61
r125_F62:  .long 0x8CE50F62
r125_EF9:  .long 0x8CE56EF9
r125_WHO:  .long 0x8CE568AE
r125_A33:  .long 0x8CE56A33
STR125:    .ascii "REPLAY"
    .byte 0
    .align 4
''' % dict(RS=v105.RS)
pay.SRC.append(SRC)

def build(o):
    o, labels = v124.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 27, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    o = bytearray(o)
    v119.imm(o, L, 'RECM9', 'm109_row', 0x8802, 0x887F, 1)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CD90094, L['RECM12'], L['RECM13'])
    put32(0x8CD44960, L['STR109B'], L['STR125'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
