"""
SF3 3rd Strike DC - v111 = v110 + fix: RECORDING records only what the main loop gives it (v105), also on the real game.

Deecy test 2026-12-12 of v110: RECORDING as 2P recorded garbage (REPLAY played CPU-like moves). The game has a second recording
call: the input routine of a player in the CPU slot (player +3 = 0; in TRAINING that is the game's dummy slot, 2P when the
training pad is 1P) 0x8CBB72DC, while A1F 0x8CE56A1F = 1 and its mode != 99, writes its own input (dummy / AI) into pad word p
and records it once more (0x8CB278F2(p, 1)) unless 0x8CE56A50[p] is set (cleared by the main-loop step 0x8CB11596 every frame,
set by nothing). So the 2P track got two entries a frame (the pad you play, then the slot's own input), and the track of a
character you do not play (mode 0, kept by v105) was overwritten by its dummy input. The sim did not show it: its dump had
both players in the human slot.
- RECW2 on the pool 0x8CB11670 in front of RECW: in TRAINING it sets 0x8CE56A50[p] = 1 before the main-loop call, so only
  the main loop records (the pad word of the character, v105 swap).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v110 as v110
import pay

VERSION = 111
BASE = base.BASE

SRC = r'''
; ======== v111: only the main loop records in TRAINING
RECW2:                      ; r4 = p, r5 = mode
    mov.l w111_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf w111_go
    mov.l w111_A50,r1
    mov r4,r0
    and #1,r0
    mov #1,r2
    mov.b r2,@(r0,r1)       ; the CPU-slot input routine does not record p again
w111_go:
    mov.l w111_F,r0
    jmp @r0
    nop
    .align 4
w111_MODE: .long 0x8CE569F4
w111_A50:  .long 0x8CE56A50
w111_F:    .long RECW
'''
pay.SRC.append(SRC)

def build(o):
    o, labels = v110.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 20, n                                # v110 pconst fm_F
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB11670, L['RECW'], L['RECW2'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
