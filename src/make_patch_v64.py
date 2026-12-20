"""
SF3 3rd Strike DC - v64 = v63 + INPUT DISPLAY in TRAINING.

List at the left edge, newest input on top, 12 rows (y 57..200, between the portrait and the super gauge):
- a new row only when the direction changes or a button is newly pressed (releases add nothing); neutral = an empty row
- direction arrow + one icon per newly pressed attack: fist / foot, light blue, medium yellow, heavy red
  (icons.py: pixel art as rectangles, one njDrawPolygon strip per icon)
- attacks come from the battle mapper (MAPW, v43), so they follow BUTTON CONFIG and the keyboard map; P*3 = three fists
- shows the player who trains (not the dummy: 0x8CE56EF9 = dummy player)
- nothing recorded while paused; cleared outside the training fight; hidden while a menu is shown (like FRAME DATA)
TRAINING OPTION has 9 rows now: ATTACK DATA, HITBOX DISPLAY, FRAME DATA, INPUT DISPLAY (default ON), S.A.GAUGE, DAMAGE,
DIFFICULTY, DEFAULT SETTING, EXIT. String type 6 holds 8 strings, so EXIT uses type 1 / value 4 (the same text).
BOXW2 replaces BOXW (v49..v60) on the 4 tick pools; OPTIN2 / WCRE2 / HVAL2 replace the v61 page functions.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v49 as v49
import make_patch_v56 as v56
import make_patch_v57 as v57
import make_patch_v60 as v60
import make_patch_v63 as v63
import pay, icons

VERSION = 64
BASE = base.BASE
OPT = v57.OPT
IDS = pay.VAR + 0x10        # input display state: +0 rows used, +4 last direction, +8 last buttons, +12 rows (long: dir | buttons << 8)
VB = pay.VAR + 0x400        # vertex buffer (up to 27 rectangles * 6 * 16)
ROWS, X0, Y0, PITCH, DX = 12, 8, 57, 12, 14
HOOKS_TICK = '    mov.l w2_TICK,r0\n    jsr @r0\n    nop\n'

BOXW2 = r'''
; ======== v64: tick wrapper
    .align 4
BOXW2:
    sts.l pr,@-r15
    mov.l w2_V,r1
    mov #0,r0
    mov.b r0,@r1
''' + HOOKS_TICK + r'''    mov.l r0,@-r15
    mov.l w2_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf w2_no
    mov.l w2_SCN,r1
    mov.b @r1,r0
    cmp/eq #2,r0
    bf w2_no
    mov.b @(1,r1),r0
    cmp/eq #2,r0
    bf w2_no
    mov.l w2_V,r1
    mov.b @r1,r0
    tst r0,r0
    bf w2_sn
    bsr SNAP2               ; no collision routine in this tick
    nop
w2_sn:
    mov.l w2_FD,r0
    jsr @r0
    nop
    bsr IDREC
    nop
    mov.l w2_SKIP,r1
    mov.b @r1,r0
    tst r0,r0
    bf w2_out
    mov.l w2_OPT,r1
    mov.b @r1,r0
    tst r0,r0
    bt w2_nb                ; HITBOX DISPLAY off
    mov.l w2_BOX,r0
    jsr @r0
    nop
w2_nb:
    mov.l w2_A32,r1
    mov.b @r1,r0
    tst r0,r0
    bf w2_out               ; a menu is open
    mov.l w2_OPT,r1
    mov.b @(1,r1),r0
    tst r0,r0
    bt w2_nf                ; FRAME DATA off
    mov.l w2_FDD,r0
    jsr @r0
    nop
w2_nf:
    mov.l w2_OPT,r1
    mov.b @(2,r1),r0
    tst r0,r0
    bt w2_out               ; INPUT DISPLAY off
    bsr IDDRAW
    nop
w2_out:
    mov.l @r15+,r0
    lds.l @r15+,pr
    rts
    nop
w2_no:
    mov.l w2_IDS,r1         ; not in a training fight: empty input list
    mov #0,r0
    mov.l r0,@r1
    mov.l r0,@(4,r1)
    bra w2_out
    mov.l r0,@(8,r1)
    .align 4
w2_V:    .long 0x%08X
w2_TICK: .long 0x%08X
w2_MODE: .long 0x8CE569F4
w2_SCN:  .long 0x8CE54F8E
w2_FD:   .long FD
w2_SKIP: .long 0x8CE17E84
w2_OPT:  .long 0x%08X
w2_BOX:  .long BOXES2
w2_A32:  .long 0x8CE56A32
w2_FDD:  .long FDDRAW
w2_IDS:  .long 0x%08X
''' % (v56.V, v49.TICK, OPT, IDS)

IDREC = r'''
; ---- one tick of the input list
IDREC:
    mov.l ir_PAU,r1
    mov.b @r1,r0
    tst r0,r0
    bf ir_r                 ; paused
    mov.l r14,@-r15
    sts.l pr,@-r15
    mov.l ir_EF9,r1
    mov.b @r1,r4
    tst r4,r4
    movt r4                 ; player = the one who is not the dummy
    mov.l ir_MAP,r0
    jsr @r0
    nop
    mov.l ir_IDS,r14
    extu.w r0,r1
    mov r1,r0
    and #15,r0
    mov.l ir_DIR,r2
    mov.b @(r0,r2),r3       ; direction 0..8
    shlr2 r1
    shlr2 r1
    mov r1,r0
    and #63,r0
    mov r0,r4               ; buttons
    mov.l @(8,r14),r2
    not r2,r2
    and r4,r2               ; newly pressed
    mov.l r4,@(8,r14)
    mov.l @(4,r14),r5
    mov.l r3,@(4,r14)
    cmp/eq r3,r5
    bf ir_new
    tst r2,r2
    bt ir_e
ir_new:
    mov r14,r5              ; rows move down by one
    add #%d,r5
    mov #%d,r6
ir_m:
    mov.l @(8,r5),r0
    mov.l r0,@(12,r5)
    dt r6
    bf/s ir_m
    add #-4,r5
    shll8 r2
    or r3,r2
    mov.l r2,@(12,r14)
    mov.l @r14,r0
    add #1,r0
    mov #%d,r1
    cmp/gt r1,r0
    bf ir_c
    mov r1,r0
ir_c:
    mov.l r0,@r14
ir_e:
    lds.l @r15+,pr
    mov.l @r15+,r14
ir_r:
    rts
    nop
    .align 4
ir_PAU: .long 0x8CE50F1A
ir_EF9: .long 0x8CE56EF9
ir_MAP: .long MAPW
ir_IDS: .long 0x%08X
ir_DIR: .long IDDIR
''' % (4 * (ROWS - 1), ROWS - 1, ROWS, IDS)

# directions: bits 1 up, 2 down, 4 left, 8 right; 0 neutral, 1 U, 2 D, 3 L, 4 R, 5 UL, 6 UR, 7 DL, 8 DR
NAMES = [None, 'U', 'D', 'L', 'R', 'UL', 'UR', 'DL', 'DR']
def dirs():
    out = []
    for v in range(16):
        y = {1: 'U', 2: 'D'}.get(v & 3, ''); x = {4: 'L', 8: 'R'}.get(v & 12, ''); out.append(NAMES.index(y + x) if y + x else 0)
    return out

IDDRAW = r'''
; ---- draw the list
IDDRAW:
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov.l r12,@-r15
    mov.l r11,@-r15
    mov.l r10,@-r15
    mov.l r9,@-r15
    mov.l r8,@-r15
    sts.l pr,@-r15
    mov.l id_IDS,r14
    mov.l @r14+,r13         ; rows
    add #8,r14
    tst r13,r13
    bt id_e
    mov #0,r4
    mov.l id_BLEND,r0
    jsr @r0
    mov #1,r5
    mov #%d,r12             ; y
id_row:
    mov.l @r14+,r11
    mov #%d,r10             ; x
    mov r11,r0
    and #15,r0
    tst r0,r0
    bt id_nd
    mov.l id_ARR,r1
    shll2 r0
    mov.l @(r0,r1),r6
    mov.l id_WHT,r7
    mov r10,r4
    bsr ICON
    mov r12,r5
    add #%d,r10
id_nd:
    shlr8 r11
    mov #0,r9               ; button 0..5
id_bt:
    shlr r11
    bf id_nb
    mov r9,r0
    mov #3,r1
    cmp/ge r1,r0
    mov.l id_FIST,r6
    bf id_f
    mov.l id_FOOT,r6
    add #-3,r0
id_f:
    shll2 r0
    shll2 r0
    mov.l id_PAL,r7
    add r0,r7
    mov r10,r4
    bsr ICON
    mov r12,r5
    add #%d,r10
id_nb:
    add #1,r9
    mov r9,r0
    cmp/eq #6,r0
    bf id_bt
    dt r13
    bf/s id_row
    add #%d,r12
id_e:
    lds.l @r15+,pr
    mov.l @r15+,r8
    mov.l @r15+,r9
    mov.l @r15+,r10
    mov.l @r15+,r11
    mov.l @r15+,r12
    mov.l @r15+,r13
    rts
    mov.l @r15+,r14
    .align 4
id_IDS:   .long 0x%08X
id_BLEND: .long 0x8CD5AAB0
id_ARR:   .long IDARR
id_WHT:   .long IDWHT
id_PAL:   .long IDPAL
id_FIST:  .long IC_FIST
id_FOOT:  .long IC_FOOT
''' % (Y0, X0, DX, DX, PITCH, IDS)

def vtx(fx, fy):
    return '''    fmov.s %s,@r14
    add #4,r14
    fmov.s %s,@r14
    add #4,r14
    fmov.s fr10,@r14
    add #4,r14
    mov.l r1,@r14
    add #4,r14
''' % (fx, fy)

ICON = r'''
; ---- ICON(r4 x, r5 y, r6 rectangle list, r7 palette): one strip. List: bytes x, y, w, h | colour << 4; end -1
ICON:
    mov.l r14,@-r15
    mov.l r13,@-r15
    sts.l pr,@-r15
    mov.l ic_SC,r1
    fmov.s @r1+,fr8
    fmov.s @r1,fr9
    mova ic_Z,r0
    fmov.s @r0+,fr10
    fmov.s @r0,fr11
    mov.l ic_VB,r14
    mov #0,r13              ; vertices
ic_l:
    mov.b @r6+,r2
    cmp/pz r2
    bt ic_go
    bra ic_e
    nop
ic_go:
    mov.b @r6+,r3
    add r4,r2
    add r5,r3
    mov.b @r6+,r0
    add r2,r0
    lds r2,fpul
    float fpul,fr0
    fmul fr8,fr0            ; left
    lds r0,fpul
    float fpul,fr1
    fmul fr8,fr1            ; right
    mov.b @r6+,r0
    mov r0,r1
    and #15,r0
    add r3,r0
    lds r3,fpul
    float fpul,fr2
    fmul fr9,fr2            ; top
    lds r0,fpul
    float fpul,fr3
    fmul fr9,fr3            ; bottom
    mov r1,r0
    shlr2 r0
    and #12,r0
    mov.l @(r0,r7),r1       ; ARGB
    fadd fr11,fr10          ; each rectangle a little closer
    tst r13,r13
    bt ic_f
    mov r14,r0              ; degenerate link: last vertex, first new vertex
    add #-16,r0
    mov.l @r0+,r2
    mov.l r2,@r14
    add #4,r14
    mov.l @r0+,r2
    mov.l r2,@r14
    add #4,r14
    mov.l @r0+,r2
    mov.l r2,@r14
    add #4,r14
    mov.l @r0+,r2
    mov.l r2,@r14
    add #4,r14
''' + vtx('fr0', 'fr2') + '''    add #2,r13
ic_f:
''' + vtx('fr0', 'fr2') + vtx('fr1', 'fr2') + vtx('fr0', 'fr3') + vtx('fr1', 'fr3') + r'''    bra ic_l
    add #4,r13
ic_e:
    mov.l ic_VB,r4
    mov r13,r5
    mov.l ic_POLY,r0
    jsr @r0
    mov #1,r6
    lds.l @r15+,pr
    mov.l @r15+,r13
    rts
    mov.l @r15+,r14
    .align 4
ic_Z:    .long 0x3F7B22D1    ; 0.981 (boxes 0.98, text 0.986)
ic_DZ:   .long 0x38800000    ; 0.000061
ic_SC:   .long 0x8CE17E70
ic_VB:   .long 0x%08X
ic_POLY: .long 0x8CD5CE0C
''' % VB

def data():
    s = ['    .align 4', 'IDARR:  .long 0, ' + ', '.join('IC_' + n for n in NAMES[1:])]
    s.append('IDWHT:  .long ' + ', '.join('0x%08X' % x for x in icons.WHITE))
    s.append('IDPAL:')
    for k in 'LMH': s.append('    .long ' + ', '.join('0x%08X' % x for x in icons.PAL[k]))
    s.append('IDDIR:  .byte ' + ', '.join(map(str, dirs())))
    for n, r in icons.ICONS.items():
        assert len(r) * 96 <= 0xC00
        s.append('IC_%s:' % n)
        for x, y, w, h, c in r: s.append('    .byte %d, %d, %d, %d' % (x, y, w, h | c << 4))
        s.append('    .byte -1, 0, 0, 0')
    s.append('    .align 4')
    return '\n'.join(s) + '\n'

PAGE = r'''
; ======== TRAINING OPTION page
; OPTIN2(r4 = task object): one input frame
OPTIN2:
    mov.l r14,@-r15
    mov.l r13,@-r15
    sts.l pr,@-r15
    mov r4,r14
    mov.l o2_PL,r1
    mov.b @r1,r4
    mov.l o2_REP,r0
    jsr @r0
    mov #0,r5
    extu.w r0,r13
    mov r13,r4
    mov #0,r5
    mov #8,r6               ; last row
    mov #127,r7             ; no skipped row
    mov.l o2_MOVE,r0
    jsr @r0
    nop
    mov.l o2_CUR,r1
    mov.b @r1,r0
    mov #7,r2
    cmp/ge r2,r0
    bt o2_conf              ; DEFAULT SETTING / EXIT
    mov r0,r3
    mov.l o2_MAP,r2
    mov.b @(r0,r2),r2
    cmp/pz r2
    bf o2_own
    mov.l r3,@-r15
    mov.b r2,@r1            ; cursor = the game's row of this setting
    mov r13,r4
    mov #0,r5
    mov #1,r6
    mov.l o2_ACC,r0
    jsr @r0
    mov #0,r7
    mov.l @r15+,r3
    mov.l o2_CUR,r1
    bra o2_conf
    mov.b r3,@r1
o2_own:
    mov r13,r0
    cmp/eq #4,r0
    bt o2_tog
    cmp/eq #8,r0
    bf o2_conf
o2_tog:
    not r2,r2               ; -1, -2, -3 -> 0, 1, 2
    mov.l o2_OPT,r1
    add r2,r1
    mov.b @r1,r0
    xor #1,r0
    mov.b r0,@r1
    mov.l o2_SND,r0
    jsr @r0
    nop
o2_conf:
    mov.l o2_A04,r1
    mov.w @r1,r3
    mov.w o2_B,r2
    tst r2,r3
    bf o2_exit
    mov.w o2_A,r2
    tst r2,r3
    bt o2_ret
    mov.l o2_CUR,r1
    mov.b @r1,r0
    cmp/eq #8,r0
    bt o2_exit
    cmp/eq #7,r0
    bf o2_ret
    mov.l o2_OPT,r1         ; DEFAULT SETTING (the game resets the other rows itself)
    mov #1,r0
    mov.b r0,@r1
    mov.b r0,@(1,r1)
    bra o2_ret
    mov.b r0,@(2,r1)
o2_exit:
    mov.b @(10,r14),r0
    add #1,r0
    mov.b r0,@(10,r14)
o2_ret:
    lds.l @r15+,pr
    mov.l @r15+,r13
    rts
    mov.l @r15+,r14
o2_B:    .word 0x0100
o2_A:    .word 0x0280
    .align 4
o2_PL:   .long 0x8CE50F62
o2_REP:  .long 0x8CB208EE
o2_MOVE: .long 0x8CB2053A
o2_CUR:  .long 0x8CE56926
o2_ACC:  .long 0x8CB23ACC
o2_OPT:  .long 0x%08X
o2_SND:  .long 0x8CB1367E
o2_A04:  .long 0x8CE56A04
o2_MAP:  .long O2MAP

; WCRE2: object creator of this page. r5 type, r6 row, r7 value: values (type 7 + row) get the type of their setting;
; label 8 = EXIT = type 1, value 4
WCRE2:
    mov r5,r0
    cmp/eq #6,r0
    bf wc2_v
    mov r7,r0
    cmp/eq #8,r0
    bf wc2_go
    mov #1,r5
    bra wc2_go
    mov #4,r7
wc2_v:
    add #-7,r0
    cmp/pz r0
    bf wc2_go
    mov.l wc2_T,r1
    mov.b @(r0,r1),r5
wc2_go:
    mov.l wc2_C,r0
    jmp @r0
    nop
    .align 4
wc2_T:   .long O2TYP
wc2_C:   .long 0x8CB6F3B8

; HVAL2: handler of kind 103 objects (r4 = object)
HVAL2:
    mov.b @(4,r4),r0
    cmp/eq #21,r0
    bt hv2_own
    add #-7,r0
    mov #3,r1
    cmp/hi r1,r0
    bt hv2_go
    mov.l hv2_SET,r1        ; types 7..10 = gauge, attack data, damage, difficulty
    bra hv2_set
    mov.b @(r0,r1),r2
hv2_own:
    mov.w hv2_392,r0
    mov.w @(r0,r4),r0
    add #-1,r0
    mov #2,r1
    cmp/hi r1,r0
    bt hv2_go
    mov.l hv2_OPT,r1
    mov.b @(r0,r1),r2
    add #2,r2               ; string 2 = OFF, 3 = ON
hv2_set:
    mov.w hv2_214,r0
    mov.b r2,@(r0,r4)
hv2_go:
    mov.l hv2_HND,r0
    jmp @r0
    nop
hv2_392: .word 0x0392
hv2_214: .word 0x0214
    .align 4
hv2_SET: .long 0x8CE1CD90
hv2_OPT: .long 0x%08X
hv2_HND: .long 0x8CB6F264
O2MAP:  .byte 1, -1, -2, -3, 0, 2, 3, 0
O2TYP:  .byte 8, 21, 21, 21, 7, 9, 10, 0
S_INP:  .ascii "INPUT DISPLAY$......."
        .byte 0
    .align 4
''' % (OPT, OPT)

pay.SRC.append(BOXW2 + IDREC + IDDRAW + ICON + PAGE + data())

def build(o):
    o, labels = v63.build(o)
    prev = o
    o, L = pay.install(o, {k: v for k, v in labels.items() if not 0x8CED0000 <= v < 0x8CEE0000})
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p in v49.POOLS: put32(p, L['BOXW'], L['BOXW2'])
    i = OPT + 2 - BASE; assert o[i - 2:i + 1] == b'\x01\x01\x00'; o[i] = 1; ok.add(i)
    # strings of type 6: one more label after FRAME DATA, EXIT falls out (type 1 value 4)
    t6 = v57.STR + 32 * 6; s = list(struct.unpack_from('<8I', o, t6 - BASE)); n = s[:3] + [L['S_INP']] + s[3:7]
    t1 = struct.unpack_from('<I', o, v57.STR + 32 + 16 - BASE)[0]
    assert o[t1 - BASE:t1 - BASE + 5] == b'EXIT\0' and o[s[7] - BASE:s[7] - BASE + 5] == b'EXIT\0'
    for k in range(8):
        if s[k] != n[k]: put32(t6 + 4 * k, s[k], n[k])
    put16(0x8CB2391C, 0xEA40, 0xEA38)       # labels y 64 -> 56
    put16(0x8CB23920, 0xE808, 0xE809)       # 9 labels
    put16(0x8CB23948, 0xE940, 0xE938)       # values y 64 -> 56
    put16(0x8CB2394E, 0xE806, 0xE807)       # 7 values
    put16(0x8CB2398C, 0x8806, 0x8807)       # DEFAULT SETTING is row 7
    put32(0x8CB23A44, L['WCRE'], L['WCRE2'])
    put32(0x8CB23A48, L['OPTIN'], L['OPTIN2'])
    put32(0x8CCC95E4, L['HVAL'], L['HVAL2'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
