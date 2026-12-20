"""
SF3 3rd Strike DC - v139 = v138 + no position reset in RECORDING MODE.

User 2026-12-15: the position reset (START + direction) is of little use and does not work right while recording; switch it
off in RECORDING MODE.
- PRS4 (v82) asks MAPX for the held direction when START is pressed (direction -> PRTAB -> immediate reset). Its literal
  q2t_MAP now points to MAPR: while A1F 0x8CE56A1F == 1 (RECORDING running) it returns 0 (no direction), so START + direction
  behaves like START alone there: a short START restarts the recording at the chosen START POSITION (v121/v123), a held
  START opens the TRAINING MENU (v82). Everything else (FREE PRACTICE, REPLAY, the dummy's pad) unchanged.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v138 as v138
import pay

VERSION = 139
BASE = base.BASE

SRC = r'''
; ======== v139: no position reset while RECORDING
MAPR:                       ; r4 = player; as MAPX, but "no direction" while recording
    mov.l r139_A1F,r1
    mov.b @r1,r0
    cmp/eq #1,r0
    bt r139_no
    mov.l r139_F,r0
    jmp @r0
    nop
r139_no:
    rts
    mov #0,r0
    .align 4
r139_A1F: .long 0x8CE56A1F
r139_F:   .long MAPX
'''
pay.SRC.append(SRC)

def build(o):
    o, labels = v138.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    v70.pconst(o, L, 'q2t_MAP', L['MAPX'], L['MAPR'])
    ok = set(pay.OK)
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
