"""
SF3 3rd Strike DC - v157 = v156 + TRAINING with one pad: the START role switch no longer opens the menu at once.

Hot-plug audit 2026-12-16 (Deecy): TRAINING with only pad 1, short START (v98 switch, trainee F62 = 1) -> the TRAINING MENU
opens and comes back after every FREE PRACTICE (no way to play). Cause: PRSTART (v65, end of the training task chain at pool
0x8CB229B8) pauses for "player p's pad pulled out" by reading the device type of PORT p (0x8CE4FDAC[p]); after the switch
player 1 (trainee) is played with pad A3B (= 0), port B is empty -> pause. Same with two pads: pulling the dummy's pad
paused, pulling the trainee's pad did not.
- DEVH = new head of the chain (pool 0x8CB229B8, in front of TAPW of v130): DEV2[p] for the asking p =
  1 when the game does not need a pad for p (0x8CB2294E(p) == 0: not the trainee, no HUMAN dummy), else the device type of the
  pad that plays p: port p ^ F62 ^ A3B in TRAINING (mode 3, MAPSW rule of v98), port p otherwise.
- PRSTART's literal ps_DAC -> DEV2 (START presses are unchanged).
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v156 as v156
import pay

VERSION = 157
BASE = base.BASE

SRC = r'''
; ======== v157: pulled-out pad = the pad that plays p
DEVH:
    sts.l pr,@-r15
    bsr DEVC
    mov.l r4,@-r15
    mov.l @r15+,r4
    lds.l @r15+,pr
    mov.l d157_F,r0
    jmp @r0
    nop
DEVC:                       ; r4 = p -> DEV2[p]
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l d157_ELIG,r0
    jsr @r0
    nop
    mov.l @r15+,r4
    lds.l @r15+,pr
    mov.l d157_DEV2,r2
    add r4,r2
    tst r0,r0
    bf d157_need
    mov #1,r0
    rts
    mov.b r0,@r2
d157_need:
    mov r4,r3               ; port
    mov.l d157_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf d157_p
    mov.l d157_F62,r1
    mov.b @r1,r0
    xor r0,r3
    mov.l d157_A3B,r1
    mov.b @r1,r0
    xor r0,r3
    mov #1,r0
    and r0,r3
d157_p:
    mov.l d157_DAC,r1
    mov r3,r0
    mov.b @(r0,r1),r0
    rts
    mov.b r0,@r2
    .align 4
d157_ELIG: .long 0x8CB2294E
d157_MODE: .long 0x8CE569F4
d157_F62:  .long 0x8CE50F62
d157_A3B:  .long 0x8CE56A3B
d157_DAC:  .long 0x8CE4FDAC
d157_DEV2: .long DEV2
d157_F:    .long 0x%08X
DEV2: .long 0x02020202
'''

def build(o):
    o, labels = v156.build(o)
    prev = o
    r32 = lambda a: struct.unpack_from('<I', o, a - BASE)[0]
    assert r32(0x8CB229B8) == labels['TAPW']
    pay.SRC.append(SRC % labels['TAPW'])
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    o = bytearray(o)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB229B8, L['TAPW'], L['DEVH'])
    put32(pay.PSRC + 0x80 + L['ps_DAC'] - pay.PDST, 0x8CE4FDAC, L['DEV2'])   # payload file copy of v65's literal
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
