"""
SF3 3rd Strike DC - v91 = v90 + after a POSITION RESET a line at the bottom says for ~1.5 s which reset it was.

User report 2026-12-12 (v86 on the console): after START + LEFT / RIGHT the player who trains ended in the corner and the
dummy next to them, with either pad. In the simulator and in Deecy (v86 disc, both pads, ACTION HUMAN too) START + RIGHT
puts the DUMMY in the corner, as wanted; what the console showed is exactly the DOWN + LEFT / RIGHT reset (player in the
corner). Every report so far (v69, v80, v86) fits "the reset saw DOWN as well". The line makes it visible on the console:
  RESET: MIDDLE                        START + DOWN
  RESET: DUMMY IN THE LEFT CORNER      START + LEFT          (RIGHT likewise)
  RESET: PLAYER IN THE LEFT CORNER     START + DOWN + LEFT   (RIGHT likewise)
RSTX in front of FZT3 (v90) on the 4 tick pools: remembers a new request PR+0 (v65: 1 middle, 2 left, 3 right, | 4 = the
player in the corner) in HC+10 and starts the timer HC+9 (100 ticks; HC+11 = the request seen in the last tick). After the
reset (PR+0 back to 0) it draws the line (debug text 0x8CB3635E, row 27, as the freeze line) in the training fight while
nothing is frozen / paused and the tick draws; leaving the training fight clears the timer.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v49 as v49
import make_patch_v60 as v60
import make_patch_v65 as v65
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v83 as v83
import make_patch_v90 as v90
import pay

VERSION = 91
BASE = base.BASE
HC = v83.HC
TIME = 100
TEXTS = {1: 'RESET: MIDDLE',
         2: 'RESET: DUMMY IN THE LEFT CORNER', 3: 'RESET: DUMMY IN THE RIGHT CORNER',
         6: 'RESET: PLAYER IN THE LEFT CORNER', 7: 'RESET: PLAYER IN THE RIGHT CORNER'}

def src():
    tab = ''.join('    .long %s\n' % ('rx_S%d' % k if k in TEXTS else '0') for k in range(8))
    xs = ', '.join(str((48 - len(TEXTS[k])) // 2 if k in TEXTS else 0) for k in range(8))
    strs = ''.join('rx_S%d: .ascii "%s"\n    .byte 0\n' % (k, t) for k, t in sorted(TEXTS.items()))
    return r'''
; ======== v91: a line after a position reset
RSTX:
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l rx_PR,r1
    mov.b @r1,r3
    extu.b r3,r3            ; request now
    mov.l rx_HC,r2
    mov.b @(11,r2),r0
    extu.b r0,r0            ; request in the last tick
    cmp/eq r0,r3
    bt rx_tick
    mov r3,r0
    mov.b r0,@(11,r2)
    tst r3,r3
    bt rx_tick              ; the reset ended
    mov.b r0,@(10,r2)       ; a new reset: its kind
    mov #%(TIME)d,r0
    mov.b r0,@(9,r2)        ; and the time of the line
rx_tick:
    mov.l @r15,r4
    mov.l rx_F,r0
    jsr @r0                 ; v90 FZT3 -> the tick
    nop
    mov.l r0,@-r15
    mov.l rx_HC,r2
    mov.b @(9,r2),r0
    extu.b r0,r0
    tst r0,r0
    bt rx_ret               ; no line
    mov.l rx_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf rx_off               ; not TRAINING
    mov.l rx_SCN,r1
    mov.w @r1,r0
    mov.w rx_22,r1
    cmp/eq r1,r0
    bf rx_off               ; not the fight
    mov.l rx_PR,r1
    mov.b @r1,r0
    tst r0,r0
    bf rx_ret               ; the reset is still running
    mov.l rx_F1A,r1
    mov.b @r1,r0
    tst r0,r0
    bf rx_ret               ; frozen / paused: the line waits
    mov.l rx_SKIP,r1
    mov.b @r1,r0
    tst r0,r0
    bf rx_ret               ; a tick that draws nothing
    mov.b @(9,r2),r0
    add #-1,r0
    mov.b r0,@(9,r2)
    mov.b @(10,r2),r0
    and #7,r0
    mov r0,r3
    mova rx_TAB,r0
    mov r3,r1
    shll2 r1
    add r1,r0
    mov.l @r0,r7
    tst r7,r7
    bt rx_ret
    mova rx_X,r0
    add r3,r0
    mov.b @r0,r4
    mov #27,r5
    mov #25,r6
    mov.l rx_TXT,r0
    jsr @r0
    nop
    bra rx_ret
    nop
rx_off:
    mov #0,r0
    mov.b r0,@(9,r2)        ; left the training fight: no line later
rx_ret:
    mov.l @r15+,r0
    add #4,r15
    lds.l @r15+,pr
    rts
    nop
rx_22:  .word 0x0202
    .align 4
rx_PR:   .long 0x%(PR)08X
rx_HC:   .long 0x%(HC)08X
rx_F:    .long FZT3
rx_MODE: .long 0x8CE569F4
rx_SCN:  .long 0x8CE54F8E
rx_F1A:  .long 0x8CE50F1A
rx_SKIP: .long 0x8CE17E84
rx_TXT:  .long 0x8CB3635E
rx_TAB:
%(TAB)s
rx_X:   .byte %(XS)s
%(STRS)s    .align 4
''' % dict(TIME=TIME, PR=v65.PR, HC=HC, TAB=tab, XS=xs, STRS=strs)

SRC = src()
pay.SRC.append(SRC)

def build(o):
    o, labels = v90.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 9, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p in v49.POOLS: put32(p, L['FZT3'], L['RSTX'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
