"""
SF3 3rd Strike DC - v56 = v55 with the boxes read BEFORE the game's collision routine.

Collision main = 0x8CC2E576 (last call of the fight tick; 3 pools 0x8CB1A1B8 / 0x8CB1B510 / 0x8CB1B99C, no args).
A light attack (or Makoto 236P) that connects gets its script advanced inside that routine, so its attack box is gone
when the tick returns and stays gone for the whole hitstop: the red box was never drawn on hit.
- COLL (on the 3 pools): in TRAINING copies the first 0x2C0 bytes of both player structs to SNP (0x8CEE4200, stride 0x46C),
  then jumps to the game routine. Skipped on ticks where the players are not updated (pause 0x8CE50F1A, slow motion
  0x8CE56F00), like the game's own test in 0x8CB9E19C.
- attack list +0x2AC: while the player's hitstop +0x44 is > 0 the old pointer is kept, so the box that hit stays
  on screen during the hitstop (it would be visible for a single frame otherwise).
- BOXES draws from SNP; the FD attack-box test (ATK) reads SNP; all other FD fields stay live. The v55 contact rule stays.
- V (0x8CEE4060) = COLL ran in this tick; if not (other fight states) BOXW takes the snapshot itself after the tick.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v49 as v49
import make_patch_v55 as v55
from make_patch_v55 import sub, S, R, TX, TY, TCOL, FLASH_ARGB

VERSION = 56
BASE = base.BASE
SNP, V = 0x8CEE4200, 0x8CEE4060
COLLISION = 0x8CC2E576
CPOOLS = (0x8CB1A1B8, 0x8CB1B510, 0x8CB1B99C)

v49.SRC_A = sub(v49.SRC_A, 'B_P1:   .long 0x8CEB195C\n', 'B_P1:   .long 0x%08X\n' % SNP)

B = v55.SRC_B
B = sub(B, '''    sts.l pr,@-r15
    mov.l W_TICK,r0
''', '''    sts.l pr,@-r15
    mov.l W_V,r1
    mov #0,r0
    mov.b r0,@r1
    mov.l W_TICK,r0
''')
B = sub(B, '''    mov.l W_FD,r0
    jsr @r0
    nop
''', '''    mov.l W_V,r1
    mov.b @r1,r0
    tst r0,r0
    bf w_sn
    mov.l W_SNAP,r0         ; no collision routine in this tick
    jsr @r0
    nop
w_sn:
    mov.l W_FD,r0
    jsr @r0
    nop
''')
B = sub(B, 'W_FD:   .long FD\n', 'W_FD:   .long FD\nW_V:    .long 0x%08X\nW_SNAP: .long SNAP\n' % V)
v55.SRC_B = B

C = v55.SRC_C
C = sub(C, '''    bsr ATK
    mov r14,r4
''', '''    mov.l C_SNP,r4
    bsr ATK
    nop
''')
C = sub(C, '''    mov.w C_PSZ,r0
    mov r14,r13
    add r0,r13              ; P2
''', '''    mov.l C_P2,r13          ; P2 (2 instructions shorter: C_PSZ was just out of mov.w range)
''')
C = sub(C, 'C_S:    .long ', 'C_P2:   .long 0x8CEB1DC8\nC_SNP:  .long 0x%08X\nC_S:    .long ' % SNP)
C += r'''
; ---- collision routine wrapper
COLL:
    sts.l pr,@-r15
    mov.l N_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf c_go
    mov.l N_PAU,r1
    mov.b @r1,r0
    mov.l N_SLOW,r2
    mov.w @r2,r1
    or r1,r0
    tst r0,r0
    bf c_v                  ; players not updated in this tick: keep the snapshot
    bsr SNAP
    nop
c_v:
    mov.l N_V,r1
    mov #1,r0
    mov.b r0,@r1
c_go:
    mov.l N_COLL,r0
    jmp @r0
    lds.l @r15+,pr

; ---- copy both players to SNP. Clobbers r0-r7.
SNAP:
    mov.l N_P1,r4
    mov.l N_SNP,r5
    mov #2,r7
s_pl:
    mov.w N_2AC,r0
    mov.l @(r0,r5),r6       ; attack list of the previous snapshot
    mov.w N_CNT,r3
s_cp:
    mov.l @r4+,r0
    mov.l r0,@r5
    dt r3
    bf/s s_cp
    add #4,r5
    mov.w N_HS,r0
    mov.b @(r0,r4),r1       ; hitstop +0x44
    cmp/pl r1
    bf s_nh
    mov #-20,r0
    mov.l r6,@(r0,r5)       ; +0x2AC: keep the box that hit
s_nh:
    mov.w N_STEP,r0
    add r0,r4
    dt r7
    bf/s s_pl
    add r0,r5
    rts
    nop
N_2AC:  .word 0x02AC
N_CNT:  .word 0x00B0        ; 0x2C0 / 4
N_HS:   .word 0xFD84        ; 0x44 - 0x2C0
N_STEP: .word 0x01AC        ; 0x46C - 0x2C0
    .align 4
N_MODE: .long 0x8CE569F4
N_PAU:  .long 0x8CE50F1A
N_SLOW: .long 0x8CE56F00
N_V:    .long 0x%08X
N_COLL: .long 0x%08X
N_P1:   .long 0x8CEB195C
N_SNP:  .long 0x%08X
''' % (V, COLLISION, SNP)
v55.SRC_C = C

def build(o):
    o, labels = v55.build(o)
    prev = o
    o = bytearray(o)
    ok = set()
    for p in CPOOLS:
        i = p - BASE
        assert struct.unpack_from('<I', o, i)[0] == COLLISION, hex(p)
        struct.pack_into('<I', o, i, labels['COLL'])
        ok |= set(range(i, i + 4))
    v43.check_refs(prev, o, ok)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
