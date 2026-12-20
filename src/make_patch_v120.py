"""
SF3 3rd Strike DC - v120 = v119 + fix: during RECORDING the dummy no longer plays the game's CPU input.

Found 2026-12-13 (sim, dump rec110; same since v105): RECORDING as 2P while 2P sits in the game's CPU slot (training started
with pad 1, then 2P chosen / START switch): the 1P dummy did special moves by itself (qcb + punch at the start, again later).
Cause: the CPU-slot input routine 0x8CBB72DC (pool 0x8CBA0B4C, only caller) writes its own (AI) input into pad word p while
A1F 0x8CE56A1F = 1 (the game's way to record a CPU character; v111 stopped only its recorder call). With roles switched
(v98: player c reads pad word c ^ sw) the 1P dummy reads pad word 1 = that AI input.
- CPUW on the pool 0x8CBA0B4C: in TRAINING (0x8CE569F4 == 3) both pad words 0x8CE4FD9C / 0x8CE4FDA0 are saved around the
  call and put back; the CPU-slot character still gets its input (return value r0). Other modes unchanged.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v119 as v119
import pay

VERSION = 120
BASE = base.BASE

SRC = r'''
; ======== v120: CPU-slot input routine does not leave its input in the pad words (TRAINING)
CPUW:
    mov.l c120_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf c120_go
    sts.l pr,@-r15
    mov.l r8,@-r15
    mov.l r9,@-r15
    mov.l c120_PAD,r1
    mov.w @r1,r8
    mov.w @(4,r1),r0
    mov r0,r9
    mov.l c120_F,r0
    jsr @r0
    nop
    mov.l c120_PAD,r1
    mov.w r8,@r1
    mov r0,r2
    mov r9,r0
    mov.w r0,@(4,r1)
    mov r2,r0
    mov.l @r15+,r9
    mov.l @r15+,r8
    lds.l @r15+,pr
    rts
    nop
c120_go:
    mov.l c120_F,r0
    jmp @r0
    nop
    .align 4
c120_MODE: .long 0x8CE569F4
c120_PAD:  .long 0x8CE4FD9C
c120_F:    .long 0x8CBB72DC
'''
pay.SRC.append(SRC)

def build(o):
    o, labels = v119.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 27, n                               # + 6 v119 hold immediates
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CBA0B4C, 0x8CBB72DC, L['CPUW'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
