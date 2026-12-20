"""
SF3 3rd Strike DC - v123 = v122 + RECORDING MODE asks for the start position first.

User 2026-12-13: after choosing RECORDING MODE a sub menu should let you choose the players' positions, from the ones the
START + direction combos give.
- RECM12 in front of RECM11 (constant 0x8CD90094 = cursor function of the menu pages; main page = r6 7): a confirm (A / R)
  on RECORDING MODE that the game accepts (the chain still runs: greyed rows, roles 1P / 2P (v109), HC+15 (v97)) is held
  back (A04 = 0) and the page shows at the bottom (rows 26 / 27)
      START POSITION: <position>
      LEFT/RIGHT: CHANGE   A: START   B: BACK
  LEFT / RIGHT change the position (cursor sound), A / R start the recording there (A04 = 0x80, the game restarts as before),
  B goes back to the page (roles / last-recorder byte as before the confirm). PGI123 in front of FRZI4 (item creator pool
  0x8CB231A8) closes the choice whenever the main page is built again. TMB123 in front of TMBACK (v68, pools 0x8CB2324C /
  0x8CB23D64): while the choice is open B / START are "back" (TMBACK would turn them into "start the fight").
  Positions: MIDDLE (request 1), MIDDLE, SIDES SWAPPED (5), 1P / 2P IN THE LEFT / RIGHT CORNER (2 / 3 = dummy F61 at the wall,
  | 4 = the controlled character at the wall).
- TDW3 in front of TDW2 (pool 0x8CB23350): a menu restart of RECORDING MODE or REPLAY (HC+15, cursor row 1 / 2) gets the
  chosen position instead of the middle (REPLAY starts where the recording started).
- RTAP2 in place of RTAP (v121, pool 0x8CB229B8): the short START in RECORDING restarts at the chosen position too.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v65 as v65
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v83 as v83
import make_patch_v105 as v105
import make_patch_v121 as v121
import make_patch_v122 as v122
import pay

VERSION = 123
BASE = base.BASE
RP = pay.VAR + 0x1100       # +0 open, +1 selection, +2 chosen, +3..+8 saved F61 F62 EF9 WHO A33 RS+4
NAMES = ['MIDDLE', 'MIDDLE, SIDES SWAPPED', '1P IN THE LEFT CORNER', '1P IN THE RIGHT CORNER', '2P IN THE LEFT CORNER',
         '2P IN THE RIGHT CORNER']
LINES = ['START POSITION: ' + n for n in NAMES]
HELP = 'LEFT/RIGHT: CHANGE   A: START   B: BACK'
N = len(NAMES)
assert all(len(s) <= 46 for s in LINES + [HELP])

def strings():
    s = '    .align 4\nP123TAB:\n' + ''.join('    .long P123S%d\n' % k for k in range(N))
    s += 'P123X:  .byte ' + ', '.join(str((48 - len(t)) // 2) for t in LINES) + '\n'
    for k, t in enumerate(LINES): s += 'P123S%d: .ascii "%s"\n    .byte 0\n' % (k, t)
    s += 'P123H:  .ascii "%s"\n    .byte 0\n    .align 4\n' % HELP
    return s

SRC = r'''
; ======== v123: RECORDING MODE start position
REQ123:                     ; -> r0 = position request of the chosen position (uses r1, r2)
    mov.l q123_RP,r1
    mov.b @(2,r1),r0
    cmp/eq #0,r0
    bt q123_m
    cmp/eq #1,r0
    bt q123_s
    add #-2,r0
    mov r0,r2
    and #1,r0
    add #2,r0               ; side: 2 left, 3 right
    shlr r2                 ; who is at the wall: 0 1P, 1 2P
    mov.l q123_F61,r1
    mov.b @r1,r1
    cmp/eq r1,r2
    bt q123_r               ; the dummy
    rts
    or #4,r0                ; the controlled character
q123_m:
    rts
    mov #1,r0
q123_s:
    rts
    mov #5,r0
q123_r:
    rts
    nop
    .align 4
q123_RP:  .long 0x%(RP)08X
q123_F61: .long 0x8CE50F61

RECM12:                     ; r4 = press, r5 = cursor slot, r6 = last row (7 = main page)
    mov r6,r0
    cmp/eq #7,r0
    bf g123_j
    mov.l g123_RP,r1
    mov.b @r1,r0
    tst r0,r0
    bf g123_modal
g123_closed:
    mov r4,r0
    mov.w g123_280,r2
    tst r2,r0
    bt g123_j               ; no confirm press
    mov.l g123_CUR,r1
    add r5,r1
    mov.b @r1,r0
    cmp/eq #1,r0
    bf g123_j               ; not RECORDING MODE
    mov.l g123_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bt g123_rec
g123_j:
    mov.l g123_F,r0
    jmp @r0
    nop
g123_rec:
    sts.l pr,@-r15
    mov.l r5,@-r15
    bsr g123_save
    nop
    mov.l g123_F,r0
    jsr @r0                 ; RECM11 -> ... (roles, HC+15, greyed rows)
    nop
    mov.l @r15+,r5
    mov.l r0,@-r15
    mov.l g123_A04,r1
    mov.w @r1,r0
    extu.w r0,r0
    mov.w g123_280,r2
    tst r2,r0
    bt g123_out             ; the game did not take it
    mov.l g123_CUR,r1
    add r5,r1
    mov.b @r1,r0
    cmp/eq #1,r0
    bf g123_out
    mov.l g123_A04,r1
    mov #0,r0
    mov.w r0,@r1            ; held back
    mov.l g123_RP,r1
    mov.b @(2,r1),r0
    mov.b r0,@(1,r1)
    mov #1,r0
    mov.b r0,@r1            ; open
    mov.l g123_SND1,r0
    jsr @r0
    nop
    bsr g123_draw
    nop
g123_out:
    mov.l @r15+,r0
    lds.l @r15+,pr
    rts
    nop
g123_modal:
    sts.l pr,@-r15
    mov.l g123_A04,r2
    mov #0,r0
    mov.w r0,@r2            ; no menu result unless A below
    mov r4,r0
    tst #4,r0
    bf g123_left
    tst #8,r0
    bf g123_right
    mov.w g123_280,r2
    tst r2,r0
    bf g123_go
    mov.w g123_100,r2
    tst r2,r0
    bf g123_back
    bra g123_show
    nop
g123_left:
    mov.b @(1,r1),r0
    add #-1,r0
    cmp/pz r0
    bt g123_set
    bra g123_set
    mov #%(LAST)d,r0
g123_right:
    mov.b @(1,r1),r0
    add #1,r0
    cmp/eq #%(N)d,r0
    bf g123_set
    mov #0,r0
g123_set:
    mov.b r0,@(1,r1)
    mov.l g123_SND,r0
    jsr @r0
    nop
    bra g123_show
    nop
g123_go:
    mov.b @(1,r1),r0
    mov.b r0,@(2,r1)        ; chosen
    mov #0,r0
    mov.b r0,@r1
    mov.w g123_80,r0
    mov.l g123_A04,r2
    bra g123_ret
    mov.w r0,@r2            ; the game starts RECORDING MODE now
g123_back:
    mov #0,r0
    mov.b r0,@r1
    bsr g123_rest
    nop
    mov.l g123_SND,r0
    jsr @r0
    nop
    bra g123_ret
    nop
g123_show:
    bsr g123_draw
    nop
g123_ret:
    mov #0,r0
    lds.l @r15+,pr
    rts
    nop
g123_draw:                  ; the two lines + frame stamp
    sts.l pr,@-r15
    mov.l g123_RP,r1
    mov.b @(1,r1),r0
    mov.l g123_X,r2
    mov.b @(r0,r2),r4
    shll2 r0
    mov.l g123_TAB,r2
    mov.l @(r0,r2),r7
    mov #26,r5
    mov #25,r6
    mov.l g123_TXT,r0
    jsr @r0
    nop
    mov.l g123_H,r7
    mov #%(HX)d,r4
    mov #27,r5
    mov #25,r6
    mov.l g123_TXT,r0
    jsr @r0
    nop
    lds.l @r15+,pr
    rts
    nop
g123_save:                  ; roles + last recorder before the chain changes them
    mov.l g123_RP,r1
    mov.l g123_F61,r2
    mov.b @r2,r0
    mov.b r0,@(3,r1)
    mov.l g123_F62,r2
    mov.b @r2,r0
    mov.b r0,@(4,r1)
    mov.l g123_EF9,r2
    mov.b @r2,r0
    mov.b r0,@(5,r1)
    mov.l g123_WHO,r2
    mov.b @r2,r0
    mov.b r0,@(6,r1)
    mov.l g123_A33,r2
    mov.b @r2,r0
    mov.b r0,@(7,r1)
    mov.l g123_RS,r2
    mov.b @(4,r2),r0
    rts
    mov.b r0,@(8,r1)
g123_rest:
    mov.l g123_RP,r1
    mov.b @(3,r1),r0
    mov.l g123_F61,r2
    mov.b r0,@r2
    mov.b @(4,r1),r0
    mov.l g123_F62,r2
    mov.b r0,@r2
    mov.b @(5,r1),r0
    mov.l g123_EF9,r2
    mov.b r0,@r2
    mov.b @(6,r1),r0
    mov.l g123_WHO,r2
    mov.b r0,@r2
    mov.b @(7,r1),r0
    mov.l g123_A33,r2
    mov.b r0,@r2
    mov.b @(8,r1),r0
    mov.l g123_RS,r2
    rts
    mov.b r0,@(4,r2)
g123_280: .word 0x0280
g123_100: .word 0x0100
g123_80:  .word 0x0080
    .align 4
g123_F:    .long RECM11
g123_RP:   .long 0x%(RP)08X
g123_CUR:  .long 0x8CE56926
g123_MODE: .long 0x8CE569F4
g123_A04:  .long 0x8CE56A04
g123_SND:  .long 0x8CB13676
g123_SND1: .long 0x8CB1367A
g123_X:    .long P123X
g123_TAB:  .long P123TAB
g123_H:    .long P123H
g123_TXT:  .long 0x8CB3635E
g123_F61:  .long 0x8CE50F61
g123_F62:  .long 0x8CE50F62
g123_EF9:  .long 0x8CE56EF9
g123_WHO:  .long 0x8CE568AE
g123_A33:  .long 0x8CE56A33
g123_RS:   .long 0x%(RS)08X

TDW3:                       ; the restart code's teardown call (pool 0x8CB23350)
    sts.l pr,@-r15
    mov.l h123_HC,r1
    mov.b @(15,r1),r0
    mov.l r0,@-r15
    mov.l h123_F,r0
    jsr @r0                 ; TDW2 -> TDW: request 1 (middle) when HC+15
    nop
    mov.l @r15+,r1
    mov.l r0,@-r15
    tst r1,r1
    bt h123_r
    mov.l h123_CUR,r1
    mov.b @r1,r0
    cmp/eq #1,r0
    bt h123_p
    cmp/eq #2,r0
    bf h123_r
h123_p:
    bsr REQ123
    nop
    mov.l h123_PR,r1
    mov.b r0,@r1            ; the chosen position (step stays 0)
h123_r:
    mov.l @r15+,r0
    lds.l @r15+,pr
    rts
    nop
    .align 4
h123_HC:  .long 0x%(HC)08X
h123_F:   .long TDW2
h123_CUR: .long 0x8CE56926
h123_PR:  .long 0x%(PR)08X

PGI123:                     ; main page item creator (r6 = row): a new page has no open choice
    mov r6,r0
    tst r0,r0
    bf k123_go
    mov.l k123_RP,r1
    mov.b r0,@r1
k123_go:
    mov.l k123_F,r0
    jmp @r0
    nop
    .align 4
k123_RP: .long 0x%(RP)08X
k123_F:  .long FRZI4

TMB123:                     ; in front of TMBACK (v68): while the choice is open B / START = back (not "start the fight")
    mov.l b123_RP,r1
    mov.b @r1,r0
    tst r0,r0
    bt b123_go
    extu.w r4,r0
    mov.w b123_280,r1
    tst r1,r0
    bf b123_go
    mov.w b123_500,r1
    tst r1,r0
    bt b123_go
    mov.w b123_100,r4
    mov.l b123_MOV,r0
    jmp @r0
    nop
b123_go:
    mov.l b123_F,r0
    jmp @r0
    nop
b123_280: .word 0x0280
b123_500: .word 0x0500
b123_100: .word 0x0100
    .align 4
b123_RP:  .long 0x%(RP)08X
b123_MOV: .long 0x%(MOV)08X
b123_F:   .long TMBACK
''' % dict(RP=RP, RS=v105.RS, HC=v83.HC, PR=v65.PR, MOV=0x8CD90020, N=N, LAST=N - 1, HX=(48 - len(HELP)) // 2)

# RTAP2 = v121 RTAP with the chosen position
R = v121.SRC.replace('t121_', 't123_').replace('RTAP:', 'RTAP2:').replace('v121', 'v123 (RTAP2)')
a = '    mov #%d,r0\n    mov.w r0,@r1            ; request, step 0\n' % v121.PRPOS
assert R.count(a) == 1
R = R.replace(a, '    mov.l r1,@-r15\n    bsr REQ123\n    nop\n    mov.l @r15+,r1\n    mov.b r0,@r1            ; request (chosen position)\n    mov #0,r0\n    mov.b r0,@(1,r1)        ; step 0\n')
pay.SRC.append(SRC + R + strings())

def build(o):
    o, labels = v122.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 27, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CD90094, L['RECM11'], L['RECM12'])
    put32(0x8CB23350, L['TDW2'], L['TDW3'])
    put32(0x8CB229B8, L['RTAP'], L['RTAP2'])
    put32(0x8CB231A8, L['FRZI4'], L['PGI123'])
    for p in (0x8CB2324C, 0x8CB23D64): put32(p, L['TMBACK'], L['TMB123'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
