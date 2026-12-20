"""
SF3 3rd Strike DC - v55 = v54 with the contact frame (P1 hitstop +0x44 rising from <= 0 to > 0) counted as active
(model fd_model55.py): attacks that hit on their first active frame lose the box in the same tick, so on hit
the counter saw no active frame and kept the old line (LP/LK, Makoto 236P).
v54 = v53 with contact (for ADV) = P2 action 1 AND P2 hitstop +0x44 != 0 (model fd_model54.py):
the wake-up after a knockdown is action 1 too and gave a fake big ADV on a whiff over a downed opponent.
v53 = v52 with P1 free = busy byte +0x3A6 == 0 or action 0 or state 0x24 (P2 for ADV unchanged) (model fd_model53.py): LANDING
no longer depends on what the player does after landing (was 2 jump / 4 walk / 6 idle, now always the real 2).
v52 = v51 with the flash bar shortened to 3 frames (user). v51 = v50 with a reworked frame-data counter (model: fd_model51.py).
- start: P1 goes from free to busy; cancel restart only after the move had active frames and the move id +0xAE
  changes, or +0x3FC is set and the offset +0x204 goes back in the same script (rapid). Script changes alone
  (landing, hops) no longer restart (v50 lost Alex cr.HP-like moves this way; v50's +0x3FC start missed throws,
  which raise +0x3FC only on the active frame).
- active = attack box (+0x2AC x4) or throw box (+0x29C x1): throws get numbers.
- air moves (y > 0 at start): "LANDING n" = frames from touching the ground until free, instead of RECOVERY.
- when a new result appears, an orange bar flashes behind the line for 30 frames (RECT, exact ARGB; the
  debug font's other palette indices are unknown, the game only uses 25).
Not handled: moves whose hitbox is a separate object (projectiles, e.g. Makoto 236P) - next version.
S additions: byte +4 air, +52 landing t, +56 prev move id, +60 flash; +36 is now prev P1 free. R+16 landing flag.
Text + bar code: region D 0x8CD73AE0..0x8CD73CC0 (unreferenced fn, no refs at any alignment).
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v48 as v48
import make_patch_v49 as v49
import make_patch_v50 as v50
from make_patch_v50 import sub, S, R, TBUF, TX, TY, TCOL, RC

VERSION = 55
BASE = base.BASE
RD = (0x8CD73AE0, 0x8CD73CC0)    # unreferenced fn (0x8CB7C5E8 is LIVE: ptr 0x8CCC96C8)
FLASH, FLASH_ARGB = 4, 0xB0FF6000    # decremented in the publishing tick already: 4 -> visible 3 frames

SRC_B = v50.SRC_B

C = v50.SRC_C
C = sub(C, '''; ---- new move? attacking flag +0x3FC set and (just set, or script changed / offset went back)
    mov.w C_3FC,r0
    mov.b @(r0,r14),r0
    cmp/eq #1,r0
    bf f_go
    mov.l @(36,r12),r0
    tst r0,r0
    bt f_start
    mov.w C_200,r0
    mov.l @(r0,r14),r1
    mov.l @(44,r12),r2
    cmp/eq r1,r2
    bf f_start
''', '''; ---- new move? free -> busy, or a cancel after active frames
    tst r10,r10
    bf f_go
    mov.l @(36,r12),r0
    tst r0,r0
    bf f_start
    mov.b @r12,r0
    tst r0,r0
    bt f_go
    mov.b @(1,r12),r0
    tst r0,r0
    bf f_go
    mov.l @(16,r12),r0
    tst r0,r0
    bt f_go
    mov.w C_AE,r0
    mov.b @(r0,r14),r1
    extu.b r1,r1
    mov.l @(56,r12),r2
    cmp/eq r1,r2
    bf f_start
    mov.w C_3FC,r0
    mov.b @(r0,r14),r0
    cmp/eq #1,r0
    bf f_go
    mov.w C_200,r0
    mov.l @(r0,r14),r1
    mov.l @(44,r12),r2
    cmp/eq r1,r2
    bf f_go
''')
C = sub(C, '''    mov.l r0,@(20,r12)
    mov #1,r0
    mov.l r0,@r12           ; active = 1, rec done / contact / P2 free = 0
''', '''    mov.l r0,@(20,r12)
    mov.l r0,@(52,r12)      ; landing t
    mov #1,r0
    mov.l r0,@r12           ; active = 1, rec done / contact / P2 free = 0
    mov #0x6A,r0
    mov.w @(r0,r14),r1
    cmp/pl r1
    movt r0
    mov.b r0,@(4,r12)       ; air move
''')
C = sub(C, '''f_frz:
    movt r3                 ; 1 = counted frame
''', '''f_frz:
    movt r3                 ; 1 = counted frame
    mov.b @(4,r12),r0
    tst r0,r0
    bt f_nl
    mov.l @(52,r12),r0
    tst r0,r0
    bf f_nl
    mov #0x6A,r0
    mov.w @(r0,r14),r1
    cmp/pl r1
    bt f_nl
    mov.l @(8,r12),r0
    mov.l r0,@(52,r12)      ; first frame on the ground
f_nl:
''')
C = sub(C, '''    sub r0,r1
    add #-1,r1
    mov.l r1,@(8,r2)        ; recovery
''', '''    sub r0,r1
    add #-1,r1
    mov.b @(4,r12),r0
    tst r0,r0
    bt f_rc
    mov.l @(52,r12),r0
    tst r0,r0
    bt f_rc
    mov.l @(8,r12),r1
    sub r0,r1               ; landing
    bra f_rs
    mov #1,r0
f_rc:
    mov #0,r0
f_rs:
    mov.l r1,@(8,r2)        ; recovery / landing
    mov.l r0,@(16,r2)       ; 1 = landing
    mov #%d,r0
    mov.l r0,@(60,r12)      ; flash
''' % FLASH)
C = sub(C, '''f_end:
    mov.w C_3FC,r0
    mov.b @(r0,r14),r0
    mov.l r0,@(36,r12)      ; previous attacking flag
''', '''f_end:
    mov.l r10,@(36,r12)     ; previous P1 free
    mov.w C_AE,r0
    mov.b @(r0,r14),r1
    extu.b r1,r1
    mov.l r1,@(56,r12)      ; previous move id
    mov.l @(60,r12),r0
    tst r0,r0
    bt f_nf
    add #-1,r0
    mov.l r0,@(60,r12)
f_nf:
''')
C = sub(C, '''; r0 = 1 if the player (r4) has an attack box
ATK:
    mov.w C_2AC,r0
    mov.l @(r0,r4),r1
    mov r1,r0
    shlr16 r0
    shlr8 r0
    mov #-116,r2
    extu.b r2,r2
    cmp/eq r2,r0
    bf a_no
    mov #4,r2
a_lp:
    mov.w @(2,r1),r0
    cmp/pl r0
    bt a_yes
    dt r2
    bf/s a_lp
    add #8,r1
a_no:
''', '''; r0 = 1 if the player (r4) has an attack box (4) or a throw box (1). Keeps r3.
ATK:
    mov.w C_2AC,r0
    mov.l @(r0,r4),r1
    mov #4,r2
    mov.w C_29C,r0
    mov.l @(r0,r4),r5
    mov #1,r6
    mov #-116,r7
    extu.b r7,r7
a_list:
    mov r1,r0
    shlr16 r0
    shlr8 r0
    cmp/eq r7,r0
    bf a_nx
a_lp:
    mov.w @(2,r1),r0
    cmp/pl r0
    bt a_yes
    dt r2
    bf/s a_lp
    add #8,r1
a_nx:
    tst r6,r6
    bt a_no
    mov r5,r1
    mov r6,r2
    bra a_list
    mov #0,r6
a_no:
''')
C = sub(C, 'C_3FC:  .word 0x03FC\n', 'C_3FC:  .word 0x03FC\nC_AE:   .word 0x00AE\nC_29C:  .word 0x029C\n')
C = sub(C, '''FREE:
    mov.w C_AC,r0
    mov.b @(r0,r4),r0
    tst r0,r0
    bt fr_y
    mov #0x28,r0
    mov.b @(r0,r4),r0
    cmp/eq #0x24,r0
    bt fr_y
''', '''FREE1:
    mov.w C_3A6,r0
    mov.b @(r0,r4),r0
    tst r0,r0
    bt fr_y
FREE:
    mov.w C_AC,r0
    mov.b @(r0,r4),r0
    tst r0,r0
    bt fr_y
    mov #0x28,r0
    mov.b @(r0,r4),r0
    cmp/eq #0x24,r0
    bt fr_y
''')
C = sub(C, '''    mov r0,r11              ; P2 free
    bsr FREE
    mov r14,r4
''', '''    mov r0,r11              ; P2 free (old rule: action 0 / state 0x24)
    bsr FREE1
    mov r14,r4
''')
C = sub(C, 'C_AE:   .word 0x00AE\n', 'C_AE:   .word 0x00AE\nC_3A6:  .word 0x03A6\n')
C = sub(C, '''f_ct:
    mov.w C_AC,r0
    mov.b @(r0,r13),r0
    cmp/eq #1,r0
    bf f_nc
    mov.b r0,@(2,r12)
''', '''f_ct:
    mov.w C_AC,r0
    mov.b @(r0,r13),r0
    cmp/eq #1,r0
    bf f_nc
    mov #0x44,r0
    mov.b @(r0,r13),r0
    tst r0,r0
    bt f_nc                 ; action 1 without hitstop = wake-up, not a hit / block
    mov #1,r0
    mov.b r0,@(2,r12)
''')
C = sub(C, '''    bsr ATK
    mov r14,r4
    tst r0,r0
    bt f_na
''', '''    bsr ATK
    mov r14,r4
    tst r0,r0
    bf f_hasa
    mov #0x44,r0
    mov.b @(r0,r14),r0
    cmp/pl r0
    bf f_na                 ; no box and no hitstop
    mov.l @(40,r12),r0
    cmp/pl r0
    bt f_na                 ; hitstop already running
f_hasa:
''')
SRC_C = C

D = v50.SRC_D
D = sub(D, '''    mova T_RE,r0
    bsr PUTS
    mov r0,r5
''', '''    mov.l @(16,r14),r0
    tst r0,r0
    bt d_rec
    mova T_LA,r0
    bra d_rl
    nop
d_rec:
    mova T_RE,r0
d_rl:
    bsr PUTS
    mov r0,r5
''')
D = sub(D, '''d_out:
    mov #0,r0
    mov.b r0,@r4
''', '''d_out:
    mov #0,r0
    mov.b r0,@r4
    mov.l D_S,r1
    mov.l @(60,r1),r0
    tst r0,r0
    bt d_txt
    mov.l D_BUF,r6
    sub r6,r4
    shll2 r4
    shll r4
    add #4,r4
    mov r4,r6               ; bar width = chars * 8 + 4
    mov #%d,r4
    mov #%d,r5
    mov #10,r7
    mov.l D_FC,r3
    mov.l D_RECT,r0
    jsr @r0
    nop
d_txt:
''' % (TX * 8 - 2, TY * 8 - 1))
D = sub(D, 'D_TXT:  .long 0x8CB3635E\n', 'D_TXT:  .long 0x8CB3635E\nD_FC:   .long 0x%08X\nD_RECT: .long RECT\n' % FLASH_ARGB)
D = sub(D, '''T_AD:   .ascii " ADV "''', '''T_LA:   .ascii " LANDING "
        .byte 0
    .align 4
T_AD:   .ascii " ADV "''')
SRC_D = D

def build(o):
    o, labels = v48.build(o)
    prev = o
    o = bytearray(o)
    orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
    def off(a): return a - BASE
    regs = {v49.RA[0]: v49.RA[1], v49.RB[0]: v49.RB[1], RC[0]: RC[1], RD[0]: RD[1]}
    for lo, hi in regs.items():
        assert o[off(lo):off(hi)] == orig[off(lo):off(hi)], 'space used %08X' % lo
    for p in v49.POOLS:
        assert struct.unpack_from('<I', o, off(p))[0] == v49.TICK, hex(p)
    blobs, L = assemble({v49.RB[0]: SRC_B, v49.RA[0]: v49.SRC_A, RC[0]: SRC_C, RD[0]: SRC_D})
    for lo, hi in regs.items():
        b = blobs[lo]
        assert lo + len(b) <= hi, 'blob %08X too big: %08X > %08X' % (lo, lo + len(b), hi)
        fill = b + b'\x09\x00' * ((hi - lo - len(b)) // 2)
        assert len(fill) == hi - lo, 'odd blob length %08X' % lo
        o[off(lo):off(hi)] = fill
        print('blob %08X..%08X (limit %08X)' % (lo, lo + len(b), hi))
    ok = set()
    for p in v49.POOLS:
        struct.pack_into('<I', o, off(p), L['BOXW'])
        ok |= set(range(off(p), off(p) + 4))
    v43.DEAD_SRC[:] = [v49.RA, v49.RB, RC, RD]
    v43.check_refs(prev, o, ok)
    labels.update(L)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
