"""
SF3 3rd Strike DC - v151 = v150 + a new POSITION RESET removes the "NOW PLAYING AS nP" line at once.

User 2026-12-16: the START switch line (v98) gets covered by the reset line (v91), never the other way round. v98 already
stops the reset line when it starts (HC+9 = 0); the reset never stopped the switch line (HC+22), so both were drawn in row 27.
- RLN in front of HFIX (v148) on the 4 tick pools: before the chain, a new reset request (PR+0 != 0 and != HC+11, the same
  test RSTX (v91) uses to start its line in this tick) -> HC+22 = 0. Then on to HFIX. Now each line removes the other one.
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
import make_patch_v150 as v150
import pay

VERSION = 151
BASE = base.BASE
HC = v83.HC

SRC = r'''
; ======== v151: a new reset ends the switch line
RLN:
    mov.l r151_PR,r1
    mov.b @r1,r3
    extu.b r3,r3            ; request now
    tst r3,r3
    bt r151_go
    mov.l r151_HC,r2
    mov.b @(11,r2),r0
    extu.b r0,r0            ; request seen by RSTX in the last tick
    cmp/eq r0,r3
    bt r151_go
    mov #0,r0
    mov.l r151_LN,r1
    mov.b r0,@r1            ; no switch line now
r151_go:
    mov.l r151_F,r1
    jmp @r1                 ; HFIX -> GKEEP -> ... -> the tick
    nop
    .align 4
r151_PR: .long 0x%(PR)08X
r151_HC: .long 0x%(HC)08X
r151_LN: .long 0x%(LN)08X
r151_F:  .long HFIX
''' % dict(PR=v65.PR, HC=HC, LN=HC + 22)
pay.SRC.append(SRC)

def build(o):
    o, labels = v150.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p in v49.POOLS: put32(p, L['HFIX'], L['RLN'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
