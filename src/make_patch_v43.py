"""
Street Fighter III 3rd Strike (DC prototype T1213N) - v43 = v40 + USB keyboard (Brook SD2 -> real DC keyboard)
as a hitbox-style controller with CUSTOM key assignment in BUTTON CONFIG (v42 had a fixed layout).
Key map lives in RAM only (defaults at boot); VMU save = v44.

Keyboard data (v41 diag): Ninja polls it every frame, pdExec ignores it. Status record 0x8CF1E9BC + 24*port
(port 0 = A, 6 = B -> +144): byte 4 = reply code (8 = data), long @8 = uncached Maple frame: header,
function 0x40000000, modifiers, LEDs, 6 HID key codes. Modifier bit i is treated as key code 0xE0 + i.

KMAP[port][15] (HID codes, 0 = none): rows 0..10 = actions LP MP HP LK MK HK LP+LK MP+MK HP+HK PPP KKK,
rows 11..14 = UP DOWN LEFT RIGHT. Defaults: U I O / J K L, Space S A D.

KTAIL (pool 0x8CB11CAC, before v6 TAIL): per port, if a keyboard: KF[port] = 1, KEYS[port] = 8 raw bytes,
  pad word |= for every held key: rows with that code -> ROWB[row] (actions = game table 0x8CCB98B0 bits =
  slot bits 0x10..0x200, directions 1 2 4 8); a key on no row: arrows = directions, Enter = Start + A (0x80) + marker 0x1000,
  Esc = B (0x100) + marker 0x2000 (menus: confirm / back; only when no real key gives that bit);
  SOCD (left+right = neutral, up+down = up); device type 2. KPL[player] = KF[player ^ swap] (main loop swaps
  the game pad words when [0x8CE1782C+72].w == 1 && [0x8CE569F4] == 4 && [0x8CE56A1F] == 1).
MAPW (battle mapper pools): keyboard player -> game pad minus synthetic 0x80/0x100 (markers) & 0x7FF.
SELH (v39 char colour): keyboard player keeps r14 as is (already actions).
KPTXT (after KTAIL): pause prompt 'PRESS A BUTTON' -> 'PRESS LK BUTTON' when the pausing port is a keyboard
  (A = open pause menu, X = hide texts; keyboard: LK key / Enter opens, LP key hides).
BUTTON CONFIG: KWRAP replaces INPUT / INPUT_OPT (pools 0x8CB1EC8C, 0x8CB20E0C, 0x8CB236C8):
  keyboard players -> KINPUT (arrows move 0..14, Enter = wait for key, next key (not Enter / keypad Enter / Esc) assigned (swap with the row
  that had it), Esc cancels / exits config, Backspace/Delete clears) + KDRAW (own 15-row column via TXTPX,
  x 32/224 px, y 56 + 10*row; HW: 64 stuck ~6 px out of the menu line); their menu words (0x8CE4FDF8+4p, 0x8CE56A20/24 used by REP) are zeroed while
  the original INPUT runs for the pad player. Their original items are hidden: KPDW (pool 0x8CB55B7C, pause
  item types 2/5) and KTXT (pool 0x8CB5A3BC, OPTION text objects incl. the PLAYER n header: empty string;
  HW v43 photo: the header sits under row 10, our 15-row column overlapped it).
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v39 as v39
import make_patch_v40 as v40

VERSION = 43
BASE = base.BASE
R_A = (0x8CC4DD90, 0x8CC4E03C)      # dead lib fn 0x8CC4DD5A body (fn has no refs)
R_B = (0x8CD55D6A, 0x8CD55EE6)      # Ninja peripheral debug print fn (no refs)
R_C = (0x8CC3F99C, 0x8CC3F99A + 296)
R_D = (0x8CBAA120, 0x8CBAA120 + 226)
R_E = (0x8CC5D3C2, 0x8CC5D530)
R_F = (0x8CBA8684, 0x8CBA87C4)      # unreferenced game fn
R_G = (0x8CB6A30C, 0x8CB6A440)      # unreferenced game fn
R_SEL = v39.R_SEL
DEAD_SRC = [(0x8CC4DD5A, 0x8CC4E03C)]
MAP_POOLS = (0x8CB9EE58, 0x8CB9EF2C, 0x8CBA05D0, 0x8CBA0704)
INPUT_POOLS = (0x8CB20E0C, 0x8CB236C8)
OPT_POOL = 0x8CB1EC8C
PD_POOL = 0x8CB55B7C
TX_POOL = 0x8CB5A3BC
KT_POOL = 0x8CB11CAC

DEFAULT = {0: 0x18, 1: 0x0C, 2: 0x12, 3: 0x0D, 4: 0x0E, 5: 0x0F,      # U I O / J K L
           11: 0x2C, 12: 0x16, 13: 0x04, 14: 0x07}                    # Space S A D

NAMES = {0x28: 'ENTER', 0x29: 'ESC', 0x2A: 'BKSP', 0x2B: 'TAB', 0x2C: 'SPACE', 0x2D: 'MINUS', 0x2E: 'EQUAL',
         0x2F: 'LBRKT', 0x30: 'RBRKT', 0x31: 'BSLSH', 0x33: 'SEMI', 0x34: 'QUOTE',
         0x35: 'GRAVE', 0x36: 'COMMA', 0x37: 'DOT', 0x38: 'SLASH', 0x39: 'CAPS', 0x49: 'INS', 0x4A: 'HOME', 0x4B: 'PGUP', 0x4C: 'DEL', 0x4D: 'END',
         0x4E: 'PGDN', 0x4F: 'RIGHT', 0x50: 'LEFT', 0x51: 'DOWN', 0x52: 'UP', 0x54: 'KPDIV',
         0x55: 'KPMUL', 0x56: 'KPSUB', 0x57: 'KPADD', 0x58: 'KPENT', 0x63: 'KPDOT', 0xE0: 'LCTRL', 0xE1: 'LSHFT', 0xE2: 'LALT', 0xE3: 'LWIN', 0xE4: 'RCTRL', 0xE5: 'RSHFT',
         0xE6: 'RALT', 0xE7: 'RWIN'}
for i in range(10): NAMES[0x59 + i] = 'KP%d' % ((i + 1) % 10)

def nametab():
    b = bytearray()
    for c in sorted(NAMES):
        b += bytes([c]) + NAMES[c].encode() + b'\0'
    return bytes(b + b'\xff')

# ---------------------------------------------------------------- A: pad words
SRC_A = r'''
KTAIL:
    bsr KBD
    mov #0,r5
    or r0,r13
    bsr KBD
    mov #1,r5
    or r0,r14
    bsr KSWAP
    nop
    mov.l A_KF,r1
    mov r0,r3
    mov.b @(r0,r1),r2
    mov r3,r0
    xor #1,r0
    mov.b @(r0,r1),r4
    mov r2,r0
    mov.b r0,@(2,r1)
    mov r4,r0
    mov.b r0,@(3,r1)
    mov.l A_TAIL,r0
    jmp @r0
    nop
; KSWAP -> r0 = 1 when the main loop swaps the P1/P2 game pad words
KSWAP:
    mov.l S_782C,r1
    mov #72,r0
    mov.w @(r0,r1),r0
    extu.w r0,r0
    cmp/eq #1,r0
    bf s_no
    mov.l S_69F4,r1
    mov.b @r1,r0
    cmp/eq #4,r0
    bf s_no
    mov.l S_6A1F,r1
    mov.b @r1,r0
    cmp/eq #1,r0
    bf s_no
    rts
    mov #1,r0
s_no:
    rts
    mov #0,r0
; KBD(r5 = port index 0 / 1) -> r0 = game bits (0 = no keyboard)
KBD:
    sts.l pr,@-r15
    mov.l r8,@-r15
    mov.l r9,@-r15
    mov.l r10,@-r15
    mov.l r11,@-r15
    mov #0,r7
    mov.l A_KF,r1
    add r5,r1
    mov #0,r0
    mov.b r0,@r1
    mov.l A_STAT,r4
    tst r5,r5
    bt k_s0
    mov.w A_144,r0
    add r0,r4
k_s0:
    mov.b @(4,r4),r0
    cmp/eq #8,r0
    bf k_out
    mov.l @(8,r4),r6
    tst r6,r6
    bt k_out
    mov.l @(4,r6),r0
    mov.l A_KFN,r2
    cmp/eq r2,r0
    bf k_out
    mov #1,r0
    mov.b r0,@r1
    mov.l A_FDAC,r1
    add r5,r1
    mov #2,r0
    mov.b r0,@r1
    add #8,r6
    mov.l A_KEYS,r8
    mov r5,r0
    shll2 r0
    shll r0
    add r0,r8
    mov.l @r6,r0
    mov.l r0,@r8
    mov.l @(4,r6),r0
    mov.l r0,@(4,r8)
    mov.l A_KMAP,r9
    mov r5,r0
    shll2 r0
    shll2 r0
    add r0,r9
    mov.b @r8,r10
    extu.b r10,r10
    mov.w A_E0,r11
k_mod:
    tst r10,r10
    bt k_keys
    mov r10,r0
    tst #1,r0
    bt k_mnx
    bsr KONE
    mov r11,r4
k_mnx:
    shlr r10
    bra k_mod
    add #1,r11
k_keys:
    mov #2,r10
k_klp:
    mov r10,r0
    mov.b @(r0,r8),r4
    extu.b r4,r4
    mov #4,r0
    cmp/hs r0,r4
    bf k_knx
    bsr KONE
    nop
k_knx:
    add #1,r10
    mov r10,r0
    cmp/eq #8,r0
    bf k_klp
    mov.w A_1000,r1         ; Enter: + A (0x80) unless a real 0x80 key is held
    tst r1,r7
    bt k_e2
    mov.w A_80,r2
    tst r2,r7
    bt k_e1
    not r1,r1
    bra k_e2
    and r1,r7
k_e1:
    or r2,r7
k_e2:
    mov.w A_2000,r1         ; Esc: + B (0x100) unless a real 0x100 key is held
    tst r1,r7
    bt k_e4
    mov.w A_100,r2
    tst r2,r7
    bt k_e3
    not r1,r1
    bra k_e4
    and r1,r7
k_e3:
    or r2,r7
k_e4:
    mov r7,r0
    and #12,r0
    cmp/eq #12,r0
    bf k_ud
    mov #-13,r1
    and r1,r7
k_ud:
    mov r7,r0
    and #3,r0
    cmp/eq #3,r0
    bf k_out
    mov #-3,r1
    and r1,r7
k_out:
    mov.l @r15+,r11
    mov.l @r15+,r10
    mov.l @r15+,r9
    mov.l @r15+,r8
    lds.l @r15+,pr
    rts
    mov r7,r0
; KONE(r4 = code, r9 = KMAP of the port): r7 |= bits of every row with that code, else fixed keys
KONE:
    mov #0,r3
    mov #0,r6
    mov.l A_ROWB,r2
o_lp:
    mov r3,r0
    mov.b @(r0,r9),r1
    extu.b r1,r1
    cmp/eq r4,r1
    bf o_nx
    mov #1,r6
    add r0,r0
    mov.w @(r0,r2),r1
    or r1,r7
o_nx:
    add #1,r3
    mov r3,r0
    cmp/eq #15,r0
    bf o_lp
    tst r6,r6
    bf o_ret
    mova FIXC,r0
    mov r0,r1
    mov #0,r3
f_lp:
    mov r3,r0
    mov.b @(r0,r1),r0
    extu.b r0,r0
    cmp/eq r4,r0
    bt f_hit
    add #1,r3
    mov r3,r0
    cmp/eq #7,r0
    bf f_lp
o_ret:
    rts
    nop
f_hit:
    mov r3,r0
    add r0,r0
    add #8,r0
    mov.w @(r0,r1),r0
    rts
    or r0,r7
; KROW(r7 = &cursor, r9 = port) -> r2 = KMAP of port, r1 = &KMAP[port][cursor]
KROW:
    mov.l A_KMAP,r2
    mov r9,r0
    shll2 r0
    shll2 r0
    add r0,r2
    mov.b @r7,r1
    extu.b r1,r1
    rts
    add r2,r1
; KNEW(r9 = port, r11 = KV of port: +8 previous keys) -> r0 = newly pressed code (0 = none)
KNEW:
    mov.l A_KEYS,r1
    mov r9,r0
    shll2 r0
    shll r0
    add r0,r1
    mov r11,r2
    add #8,r2
    mov.b @r1,r0
    mov.b @r2,r3
    not r3,r3
    and r3,r0
    extu.b r0,r0
    tst r0,r0
    bt n_keys
    mov.w A_E0,r3
n_m:
    tst #1,r0
    bf n_mret
    shlr r0
    bra n_m
    add #1,r3
n_mret:
    rts
    mov r3,r0
n_keys:
    mov #2,r3
n_lp:
    mov r3,r0
    mov.b @(r0,r1),r4
    extu.b r4,r4
    mov #4,r0
    cmp/hs r0,r4
    bf n_nx
    mov #2,r5
n_s:
    mov r5,r0
    mov.b @(r0,r2),r6
    extu.b r6,r6
    cmp/eq r4,r6
    bt n_nx
    add #1,r5
    mov r5,r0
    cmp/eq #8,r0
    bf n_s
    rts
    mov r4,r0
n_nx:
    add #1,r3
    mov r3,r0
    cmp/eq #8,r0
    bf n_lp
    rts
    mov #0,r0
A_144: .word 144
A_1000: .word 0x1000
A_2000: .word 0x2000
A_80:  .word 0x0080
A_100: .word 0x0100
A_E0:  .word 0xE0
    .align 4
FIXC:  .byte 0x52, 0x51, 0x50, 0x4F, 0x28, 0x58, 0x29, 0
FIXB:  .word 1, 2, 4, 8, 0x1400, 0x1400, 0x2000
    .align 4
A_STAT: .long 0x8CF1E9BC
A_KFN:  .long 0x40000000
A_FDAC: .long 0x8CE4FDAC
A_KF:   .long KF
A_KEYS: .long KEYS
A_KMAP: .long KMAP
A_ROWB: .long ROWB
A_TAIL: .long 0
S_782C: .long 0x8CE1782C
S_69F4: .long 0x8CE569F4
S_6A1F: .long 0x8CE56A1F
KF:     .byte 0, 0
KPL:    .byte 0, 0
KEYS:   .long 0, 0, 0, 0
KV:     .long 0, 0, 0, 0, 0, 0, 0, 0
ROWB:   .word %(ROWB)s
    .align 4
KMAP:   .byte %(KMAP)s
    .align 4
'''

# ---------------------------------------------------------------- B: BUTTON CONFIG input
SRC_B = r'''
; KINPUT(r4 = menu, r5 = player/port, r6 = exit routine) -> r0 = 1 when the screen was exited
KINPUT:
    sts.l pr,@-r15
    mov.l r8,@-r15
    mov.l r9,@-r15
    mov.l r10,@-r15
    mov.l r11,@-r15
    mov.l r12,@-r15
    mov r4,r8
    mov r5,r9
    mov r6,r10
    mov.l B_KV,r11
    mov r9,r0
    shll2 r0
    shll2 r0
    add r0,r11
    mov.l B_FC,r1
    mov.l @r1,r2
    mov.l @r11,r3
    mov.l r2,@r11
    sub r3,r2
    mov #0,r12
    mov #4,r3
    cmp/hs r3,r2
    bf b_ok
    mov #0,r0
    bra b_sync
    mov.b r0,@(4,r11)
b_ok:
    mov.l B_KNEW,r0
    jsr @r0
    nop
    mov r0,r12
b_sync:
    mov.l B_KEYS,r1
    mov r9,r0
    shll2 r0
    shll r0
    add r0,r1
    mov.l @r1,r0
    mov.l r0,@(8,r11)
    mov.l @(4,r1),r0
    mov.l r0,@(12,r11)
    tst r12,r12
    bt b_draw
    mov.l B_CUR,r7
    add r9,r7
    mov.b @(4,r11),r0
    tst r0,r0
    bf b_wait
    mov r12,r0
    cmp/eq #0x52,r0
    bt b_up
    cmp/eq #0x51,r0
    bt b_dn
    cmp/eq #0x28,r0
    bt b_ent
    cmp/eq #0x58,r0
    bt b_ent
    cmp/eq #0x2A,r0
    bt b_clr
    cmp/eq #0x4C,r0
    bt b_clr
    cmp/eq #0x29,r0
    bt b_esc
    bra b_draw
    nop
b_up:
    mov.b @r7,r1
    add #-1,r1
    cmp/pz r1
    bt b_mv
    bra b_mv
    mov #14,r1
b_dn:
    mov.b @r7,r1
    add #1,r1
    mov #14,r2
    cmp/gt r2,r1
    bf b_mv
    mov #0,r1
b_mv:
    mov.b r1,@r7
    mov.l B_SNDMV,r0
    jsr @r0
    nop
    bra b_draw
    nop
b_ent:
    mov #1,r0
    bra b_snd
    mov.b r0,@(4,r11)
b_clr:
    mov.l B_KROW,r0
    jsr @r0
    nop
    mov #0,r0
    bra b_snd
    mov.b r0,@r1
b_esc:
    mov.l B_A04,r1
    mov.w B_100,r0
    mov.w r0,@r1
    mov.l B_CUR,r1
    mov #8,r0
    mov.b r0,@r1
    mov.b r0,@(1,r1)
    mov r8,r4
    jsr @r10
    mov r9,r5
    bra b_ret
    mov #1,r0
b_wait:
    mov r12,r0
    cmp/eq #0x29,r0
    bt b_cancel
    cmp/eq #0x28,r0         ; Enter / keypad Enter: reserved (menu confirm), keep waiting
    bt b_draw
    cmp/eq #0x58,r0
    bt b_draw
    mov.l B_KROW,r0
    jsr @r0
    nop
    mov.b @r1,r3
    mov #0,r0
q_lp:
    mov.b @(r0,r2),r4
    extu.b r4,r4
    cmp/eq r12,r4
    bf q_nx
    mov.b r3,@(r0,r2)
q_nx:
    add #1,r0
    cmp/eq #15,r0
    bf q_lp
    mov r12,r0
    mov.b r0,@r1
b_cancel:
    mov #0,r0
    mov.b r0,@(4,r11)
b_snd:
    mov.l B_SNDCH,r0
    jsr @r0
    nop
b_draw:
    mov r9,r4
    mov.l B_KDRAW,r0
    jsr @r0
    mov r11,r5
    mov #0,r0
b_ret:
    mov.l @r15+,r12
    mov.l @r15+,r11
    mov.l @r15+,r10
    mov.l @r15+,r9
    mov.l @r15+,r8
    lds.l @r15+,pr
    rts
    nop
B_100: .word 0x0100
    .align 4
B_KNEW:  .long KNEW
B_KROW:  .long KROW
B_KV:    .long KV
B_FC:    .long 0x8CE4FDF4
B_KEYS:  .long KEYS
B_CUR:   .long 0x8CE56926
B_SNDMV: .long 0x8CB13676
B_SNDCH: .long 0x8CB1367E
B_A04:   .long 0x8CE56A04
B_KMAP:  .long KMAP
B_KDRAW: .long KDRAW
'''

SRC_F = r'''
KWRAPO:
    mov.l B_EXO,r5
KWRAP:
    sts.l pr,@-r15
    mov.l r8,@-r15
    mov.l r9,@-r15
    mov.l r10,@-r15
    mov.l r11,@-r15
    add #-16,r15
    mov r4,r8
    mov r5,r9
    mov #0,r10
w_kb:
    mov.l B_KF,r1
    mov r10,r0
    mov.b @(r0,r1),r0
    tst r0,r0
    bt w_kn
    mov r8,r4
    mov r10,r5
    mov.l F_KIN,r0
    jsr @r0
    mov r9,r6
    tst r0,r0
    bf w_ret
w_kn:
    add #1,r10
    mov r10,r0
    cmp/eq #2,r0
    bf w_kb
    mov.l B_FDF8,r1
    mov.l @r1,r0
    mov.l r0,@r15
    mov.l @(4,r1),r0
    mov.l r0,@(4,r15)
    mov.l B_A20,r2
    mov.l @r2,r0
    mov.l r0,@(8,r15)
    mov.l @(4,r2),r0
    mov.l r0,@(12,r15)
    mov.l B_KF,r3
    mov #0,r11
    mov.b @r3,r0
    tst r0,r0
    bt w_z1
    mov.l r11,@r1
    mov #0,r0
    mov.w r0,@(0,r2)
    mov.w r0,@(4,r2)
w_z1:
    mov.b @(1,r3),r0
    tst r0,r0
    bt w_z2
    mov.l r11,@(4,r1)
    mov #0,r0
    mov.w r0,@(2,r2)
    mov.w r0,@(6,r2)
w_z2:
    mov r8,r4
    mov.l B_INPUT,r0
    jsr @r0
    mov r9,r5
    mov.l B_FDF8,r1
    mov.l @r15,r0
    mov.l r0,@r1
    mov.l @(4,r15),r0
    mov.l r0,@(4,r1)
    mov.l B_A20,r2
    mov.l @(8,r15),r0
    mov.l r0,@r2
    mov.l @(12,r15),r0
    mov.l r0,@(4,r2)
w_ret:
    add #16,r15
    mov.l @r15+,r11
    mov.l @r15+,r10
    mov.l @r15+,r9
    mov.l @r15+,r8
    lds.l @r15+,pr
    rts
    nop

    .align 4
B_EXO:   .long 0x8CB1EE2C
B_KF:    .long KF
B_FDF8:  .long 0x8CE4FDF8
B_A20:   .long 0x8CE56A20
B_INPUT: .long 0x8CB1ECE6
F_KIN:   .long KINPUT

; KPTXT: end of KTAIL (every frame): pause prompt string 0x8CCB977C (drawn while paused) says
; "PRESS LK BUTTON" when the pausing port (0x8CE568AE, indexes the menu words) is a keyboard, else original
KPTXT:
    mov.l T_AE,r1
    mov.b @r1,r0
    and #1,r0
    mov.l T_KF,r1
    mov.b @(r0,r1),r2
    mova S_PADT,r0
    tst r2,r2
    bt t_cp
    mova S_KBT,r0
t_cp:
    mov.l T_STR,r1
    mov.l @r0+,r2
    mov.l r2,@r1
    mov.l @r0+,r2
    mov.l r2,@(4,r1)
    mov.l @r0+,r2
    mov.l r2,@(8,r1)
    mov.l @r0+,r2
    mov.l r2,@(12,r1)
    mov.l T_TAIL,r0
    jmp @r0
    nop
    .align 4
T_AE:   .long 0x8CE568AE
T_KF:   .long KF
T_STR:  .long 0x8CCB977C
T_TAIL: .long 0
S_PADT: .ascii "PRESS A BUTTON"
    .byte 0, 0
S_KBT:  .ascii "PRESS LK BUTTON"
    .byte 0
'''

# ---------------------------------------------------------------- C: drawing the keyboard column
SRC_C = r'''
; KDRAW(r4 = port, r5 = KV of port: +4 state)
KDRAW:
    sts.l pr,@-r15
    mov.l r8,@-r15
    mov.l r9,@-r15
    mov.l r10,@-r15
    mov.l r11,@-r15
    mov.l r12,@-r15
    mov.l r13,@-r15
    add #-24,r15
    mov r4,r8
    mov.b @(4,r5),r0
    mov r0,r9
    mov.l C_KMAP,r11
    mov r8,r0
    shll2 r0
    shll2 r0
    add r0,r11
    mov.l C_CUR,r1
    add r8,r1
    mov.b @r1,r12
    extu.b r12,r12
    mov #0,r10
    mov #56,r13
d_lp:
    mov r15,r6
    mov r10,r0
    mov #11,r1
    cmp/hs r1,r0
    bt d_dir
    mov.l C_NAMES,r1
    shll2 r0
    bra d_cp
    mov.l @(r0,r1),r1
d_dir:
    mova DIRN,r0
    mov r0,r1
    mov r10,r0
    add #-11,r0
    shll2 r0
    shll r0
    add r0,r1
d_cp:
    mov r15,r3
    add #8,r3
d_c1:
    mov.b @r1+,r0
    tst r0,r0
    bt d_pd
    cmp/hs r3,r6
    bt d_pd
    mov.b r0,@r6
    bra d_c1
    add #1,r6
d_pd:
    mov #32,r0
d_p2:
    cmp/hs r3,r6
    bt d_key
    mov.b r0,@r6
    bra d_p2
    add #1,r6
d_key:
    mov.b r0,@r6
    add #1,r6
    mov #25,r7
    cmp/eq r10,r12
    bf d_nm
    mov #21,r7
    tst r9,r9
    bt d_nm
    mova PRESS,r0
    mov r0,r1
d_c3:
    mov.b @r1+,r0
    tst r0,r0
    bt d_bl
    mov.b r0,@r6
    bra d_c3
    add #1,r6
d_bl:
    mov.l C_FC,r1
    mov.l @r1,r0
    tst #8,r0
    bt d_out
    bra d_out
    mov #25,r7
d_nm:
    mov r10,r0
    mov.b @(r0,r11),r4
    mov.l C_KNAME,r0
    jsr @r0
    extu.b r4,r4
d_out:
    mov #0,r0
    mov.b r0,@r6
    mov r7,r6
    mov r13,r5
    mov #32,r4
    tst r8,r8
    bt d_x
    mov.w C_X2,r4
d_x:
    mov.l C_TXT,r0
    jsr @r0
    mov r15,r7
    add #10,r13
    add #1,r10
    mov r10,r0
    cmp/eq #15,r0
    bf d_lp
    add #24,r15
    mov.l @r15+,r13
    mov.l @r15+,r12
    mov.l @r15+,r11
    mov.l @r15+,r10
    mov.l @r15+,r9
    mov.l @r15+,r8
    lds.l @r15+,pr
    rts
    nop
C_X2: .word 224
    .align 4
C_KMAP:  .long KMAP
C_CUR:   .long 0x8CE56926
C_NAMES: .long 0x8CD43D14
C_FC:    .long 0x8CE4FDF4
C_TXT:   .long TXTPX
C_KNAME: .long KNAME
DIRN:    .ascii "UP"
    .byte 0, 0, 0, 0, 0, 0
    .ascii "DOWN"
    .byte 0, 0, 0, 0
    .ascii "LEFT"
    .byte 0, 0, 0, 0
    .ascii "RIGHT"
    .byte 0, 0, 0
PRESS:   .ascii "PRESS KEY"
    .byte 0
    .align 4
'''

# ---------------------------------------------------------------- D: mapper, OPTION text, pause items
SRC_D = r'''
; MAPW(r4 = player): keyboard player -> game pad & 0x7FF (attack bits are already actions)
MAPW:
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l W_ORIG,r0
    jsr @r0
    nop
    mov.l @r15+,r4
    exts.w r4,r4
    mov.l W_KPL,r1
    add r4,r1
    mov.b @r1,r1
    tst r1,r1
    bt w_end
    mov.l W_PAD,r1
    shll2 r4
    add r4,r1
    mov.w @r1,r0
    mov.w W_M1,r1
    tst r1,r0
    bt w_e2
    mov.w W_N80,r1
    and r1,r0
w_e2:
    mov.w W_M2,r1
    tst r1,r0
    bt w_e3
    mov.w W_N100,r1
    and r1,r0
w_e3:
    mov.w W_MASK,r1
    and r1,r0
w_end:
    lds.l @r15+,pr
    rts
    extu.w r0,r0
; KTXT: OPTION BUTTON CONFIG text tail (r1 = row, r2 = player, r6 = write ptr, buffer = r15)
KTXT:
    mov.l X_KF,r0
    mov.b @(r0,r2),r3
    tst r3,r3
    bt x_go
    mov r15,r6
    mov #99,r1
x_go:
    mov.l X_TAIL,r0
    jmp @r0
    nop
; KPDW: pause item draw (frame [4][r11][r12][r13][r14] of 0x8CB55B20, r14 = item): config items (types 2, 5)
; of a keyboard player are not drawn
KPDW:
    mov.b @(4,r14),r0
    cmp/eq #2,r0
    bt p_chk
    cmp/eq #5,r0
    bf p_go
p_chk:
    mov.w P_38E,r0
    mov.w @(r0,r14),r0
    mov #1,r1
    cmp/hi r1,r0
    bt p_go
    mov.l X_KF,r1
    mov.b @(r0,r1),r0
    tst r0,r0
    bt p_go
    add #4,r15
    mov.l @r15+,r11
    mov.l @r15+,r12
    mov.l @r15+,r13
    rts
    mov.l @r15+,r14
p_go:
    mov.l P_PD,r0
    jmp @r0
    nop
W_MASK: .word 0x07FF
W_M1:   .word 0x1000
W_M2:   .word 0x2000
W_N80:  .word 0xFF7F
W_N100: .word 0xFEFF
P_38E:  .word 0x038E
    .align 4
W_ORIG: .long 0x8CB25C4A
W_KPL:  .long KPL
W_PAD:  .long 0x8CE4FD9C
X_KF:   .long KF
X_TAIL: .long 0x8CB1393C
P_PD:   .long 0x8CB1380C
'''

SRC_G = r'''
; KNAME(r4 = code, r6 = write ptr) -> r6 advanced; uses r0-r3
KNAME:
    tst r4,r4
    bf n_1
    mov #45,r0
    mov.b r0,@r6
    rts
    add #1,r6
n_1:
    mov #4,r1
    cmp/hs r1,r4
    bf n_tab
    mov #0x1E,r1
    cmp/hs r1,r4
    bt n_2
    mov r4,r0
    add #61,r0
    mov.b r0,@r6
    rts
    add #1,r6
n_2:
    mov #0x28,r1
    cmp/hs r1,r4
    bt n_3
    mov r4,r0
    add #19,r0
    cmp/eq #58,r0
    bf n_2b
    mov #48,r0
n_2b:
    mov.b r0,@r6
    rts
    add #1,r6
n_3:
    mov #0x3A,r1
    cmp/hs r1,r4
    bf n_tab
    mov #0x46,r1
    cmp/hs r1,r4
    bt n_tab
    mov #70,r0
    mov.b r0,@r6
    add #1,r6
    mov r4,r0
    add #-57,r0
    mov #10,r1
    cmp/hs r1,r0
    bf n_f1
    mov #49,r1
    mov.b r1,@r6
    add #1,r6
    add #-10,r0
n_f1:
    add #48,r0
    mov.b r0,@r6
    rts
    add #1,r6
n_tab:
    mov.l G_NTAB,r1
n_t1:
    mov.b @r1+,r0
    extu.b r0,r0
    cmp/eq r4,r0
    bt n_cp
    mov.w G_FF,r2
    cmp/eq r2,r0
    bt n_unk
n_t2:
    mov.b @r1+,r0
    tst r0,r0
    bf n_t2
    bra n_t1
    nop
n_cp:
    mov.b @r1+,r0
    tst r0,r0
    bt n_ret
    mov.b r0,@r6
    bra n_cp
    add #1,r6
n_unk:
    mov #63,r0
    mov.b r0,@r6
    add #1,r6
n_ret:
    rts
    nop
G_FF: .word 0x00FF
    .align 4
G_NTAB: .long NTAB
'''

SRC_E = r'''
NTAB:
'''

def build(o):
    o, labels = v40.build(o)
    prev = o
    o = bytearray(o)
    orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
    def off(a): return a - BASE
    def rd32(a): return struct.unpack_from('<I', o, off(a))[0]
    def wr32(a, v): struct.pack_into('<I', o, off(a), v)
    rowb = [struct.unpack_from('<H', orig, off(0x8CCB98B0) + 2 * i)[0] for i in range(11)] + [1, 2, 4, 8]
    assert rowb[:6] == [0x10, 0x20, 0x40, 0x80, 0x100, 0x200], rowb
    kmap = [DEFAULT.get(i, 0) for i in range(15)] + [0]
    src_a = SRC_A % {'ROWB': ', '.join(hex(x) for x in rowb),
                     'KMAP': ', '.join(hex(x) for x in kmap * 2)}
    tab = nametab()
    src_e = SRC_E + '    .byte ' + ', '.join(str(x) for x in tab) + '\n'
    srcs = {R_A[0]: src_a, R_B[0]: SRC_B, R_C[0]: SRC_C, R_D[0]: SRC_D, R_E[0]: src_e, R_F[0]: SRC_F, R_G[0]: SRC_G}
    blobs, L = assemble(srcs, extra_labels={'TXTPX': labels['TXTPX']})
    for lo, hi in (R_A, R_B, R_C, R_D, R_E, R_F, R_G):
        b = blobs[lo]
        assert o[off(lo):off(hi)] == orig[off(lo):off(hi)], 'space used %08X' % lo
        assert lo + len(b) <= hi, '%08X..%08X over %08X' % (lo, lo + len(b), hi)
        o[off(lo):off(lo) + len(b)] = b
        print('blob %08X..%08X (limit %08X)' % (lo, lo + len(b), hi))
    # KTAIL -> v6 TAIL
    tail = rd32(KT_POOL)
    assert tail == labels['TAIL'], hex(tail)
    assert o[off(0x8CCB977C):off(0x8CCB977C) + 16] == b'PRESS A BUTTON\x00\x00'
    wr32(L['A_TAIL'], L['KPTXT']); wr32(L['T_TAIL'], tail); wr32(KT_POOL, L['KTAIL'])
    for p in MAP_POOLS:
        assert rd32(p) == 0x8CB25C4A, hex(p); wr32(p, L['MAPW'])
    assert rd32(OPT_POOL) == 0x8CB1ECE4; wr32(OPT_POOL, L['KWRAPO'])
    for p in INPUT_POOLS:
        assert rd32(p) == 0x8CB1ECE6, hex(p); wr32(p, L['KWRAP'])
    assert rd32(PD_POOL) == 0x8CB1380C == labels['PDRAW']; wr32(PD_POOL, L['KPDW'])
    assert rd32(TX_POOL) == 0x8CB1393C; wr32(TX_POOL, L['KTXT'])
    assert struct.unpack_from('<I', o, off(L['X_TAIL']))[0] == 0x8CB1393C
    # SELH (v39): keyboard players keep r14 (already actions)
    s = v39.SRC_SEL
    old = '''    mov r0,r7               ; direction result
'''
    assert s.count(old) == 1
    s = s.replace(old, old + '''    mov.l C_KPL,r1
    exts.w r13,r0
    mov.b @(r0,r1),r0
    tst r0,r0
    bt h_pad
    mov r14,r0
    mov.w C_K1,r1
    tst r1,r0
    bt h_k2
    mov.w C_N80,r1
    and r1,r14
h_k2:
    mov.w C_K2,r1
    tst r1,r0
    bt h_k3
    mov.w C_N100,r1
    and r1,r14
h_k3:
    rts
    mov r7,r0
h_pad:
''')
    s = s.replace('C_TBL: .long 0x8CCB98B0', 'C_TBL: .long 0x8CCB98B0\nC_KPL: .long %d' % L['KPL'])
    assert s.count('C_KEEP: .word 0xFC0F') == 1
    s = s.replace('C_KEEP: .word 0xFC0F', '''C_KEEP: .word 0xFC0F
C_K1: .word 0x1000
C_K2: .word 0x2000
C_N80: .word 0xFF7F
C_N100: .word 0xFEFF''')
    assert 'C_KPL: .long' in s
    lo, hi = R_SEL
    o[off(lo):off(hi)] = orig[off(lo):off(hi)]
    bs, LS = assemble({lo: s})
    b = bs[lo]; assert lo + len(b) <= hi, hex(lo + len(b))
    assert LS['SELH'] == lo
    o[off(lo):off(lo) + len(b)] = b
    print('SELH %08X..%08X (limit %08X)' % (lo, lo + len(b), hi))
    ok = set()
    for p in MAP_POOLS + INPUT_POOLS + (OPT_POOL, PD_POOL, TX_POOL, KT_POOL):
        ok.update(range(off(p), off(p) + 4))
    ok.update(range(off(lo), off(hi)))     # SELH: only its own jump stub enters it (checked by v39)
    DEAD_SRC[:] = [(0x8CC4DD5A, R_A[1]), R_B, R_C, R_D, R_E, R_F, R_G]   # refs from inside the dead fns themselves
    check_refs(prev, o, ok)
    labels.update(L)
    return bytes(o), labels

def check_refs_slow(prev, new, ok):
    ch = set(i for i in range(len(prev)) if new[i] != prev[i])
    bad = []
    for i in range(0, len(prev) - 1, 2):
        if i in ch or i + 1 in ch: continue
        a = BASE + i
        if any(lo <= a < hi for lo, hi in DEAD_SRC): continue
        op = struct.unpack_from('<H', prev, i)[0]; t = None
        if op >> 12 == 0xD or op >> 8 == 0xC7: t = (a & ~3) + 4 + (op & 0xFF) * 4; n = 4
        elif op >> 12 == 0x9: t = a + 4 + (op & 0xFF) * 2; n = 2
        elif op >> 12 in (0xA, 0xB):
            dd = op & 0xFFF; dd -= 0x1000 if dd & 0x800 else 0; t = a + 4 + dd * 2; n = 2
        elif op & 0xFF00 in (0x8900, 0x8B00, 0x8D00, 0x8F00):
            dd = op & 0xFF; dd -= 0x100 if dd & 0x80 else 0; t = a + 4 + dd * 2; n = 2
        if t is None: continue
        hit = set(t - BASE + k for k in range(n)) & ch
        if hit and not hit <= ok: bad.append('%08X -> %08X' % (a, t))
    for i in range(0, len(prev) - 3, 4):
        if i in ch: continue
        v = struct.unpack_from('<I', prev, i)[0]
        if BASE <= v < BASE + len(prev) and (v - BASE) in ch and (v - BASE) not in ok:
            bad.append('ptr %08X -> %08X' % (BASE + i, v))
    assert not bad, 'overwrites bytes used by live code: ' + ', '.join(bad[:20])

def check_refs(prev, new, ok):
    """numpy version of check_refs_slow (same rules, ~100x faster)"""
    import numpy as np
    p = np.frombuffer(bytes(prev), np.uint8); q = np.frombuffer(bytes(new), np.uint8)
    ch = p != q[:len(p)]
    if not ch.any(): return
    okm = np.zeros(len(p) + 8, bool); okl = [i for i in ok if 0 <= i < len(p)]
    okm[okl] = True
    live = np.concatenate((ch & ~okm[:len(p)], np.zeros(8, bool)))      # changed and not expected
    n2 = len(p) // 2
    op = np.frombuffer(bytes(prev)[:n2 * 2], '<u2').astype(np.int64); i = np.arange(n2, dtype=np.int64) * 2; a = BASE + i
    skip = ch[0:n2 * 2:2] | ch[1:n2 * 2:2]
    for lo, hi in DEAD_SRC: skip |= (a >= lo) & (a < hi)
    hi4 = op >> 12; hi8 = op >> 8
    t = np.full(n2, -1, np.int64); n = np.full(n2, 2)
    m = (hi4 == 0xD) | (hi8 == 0xC7); t[m] = ((a & ~3) + 4 + (op & 0xFF) * 4)[m]; n[m] = 4
    m = hi4 == 0x9; t[m] = (a + 4 + (op & 0xFF) * 2)[m]
    m = (hi4 == 0xA) | (hi4 == 0xB); t[m] = (a + 4 + (((op & 0xFFF) ^ 0x800) - 0x800) * 2)[m]
    m = np.isin(hi8, (0x89, 0x8B, 0x8D, 0x8F)); t[m] = (a + 4 + (((op & 0xFF) ^ 0x80) - 0x80) * 2)[m]
    o = t - BASE; v = (t >= 0) & ~skip & (o >= 0) & (o < len(p)); hit = np.zeros(n2, bool)
    for k in range(4): hit |= v & (k < n) & live[np.where(v, o + k, len(p))]
    bad = ['%08X -> %08X' % (a[x], t[x]) for x in np.nonzero(hit)[0][:20]]
    w = np.frombuffer(bytes(prev)[:len(p) // 4 * 4], '<u4').astype(np.int64); j = np.arange(len(w)) * 4
    v = (w >= BASE) & (w < BASE + len(p)) & ~ch[j]
    x = np.nonzero(v & live[np.where(v, w - BASE, len(p))])[0]
    bad += ['ptr %08X -> %08X' % (BASE + j[y], w[y]) for y in x[:20]]
    assert not bad, 'overwrites bytes used by live code: ' + ', '.join(bad[:20])

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
