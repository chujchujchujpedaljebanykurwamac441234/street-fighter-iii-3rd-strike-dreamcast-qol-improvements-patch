"""
SF3 3rd Strike DC - v69 = v68 + up to 3 EXTRA ACTION BUTTONS for controllers / adapters that send more than the standard six.

The game reads A B X Y and, depending on the device type (0x8CE4FDAC), C / Z (1 = arcade stick) or R / L (2 = pad); every other
button the console receives was ignored. Now they are buttons too, in all places where the attack buttons count:
                       extra 1      extra 2      extra 3
  arcade stick         L trigger    R trigger    D
  pad                  Z            C            D
They start as NONE (nothing changes for normal controllers) and are assigned in BUTTON CONFIG like the others: cursor on the action,
press the button (swap rule of v1: one button per action). Letters in the list: L R D / Z C D.

XTAIL  pad word builder (pool 0x8CB11CAC, before KTAIL of v43): Ninja button bits -> pad word bits 0x0800 / 0x4000 / 0x8000.
MAPX   battle mapper (4 pools + v64, v65) = MAPW of v43 + action bits of the extra buttons.  Replays store mapped words: fine.
SELX   character select colour (v39) = SELH + extras.
XINP   BUTTON CONFIG input: v3 INPUT + extras (called by the keyboard wrapper KWRAP, pool 0x8CBA8728).
MKX, TAILX  BUTTON CONFIG texts (pause / character select, OPTION).
XSAVE, XLOAD  VMU system file, next to the key maps of v44: data +0x224 "XBT1" + 8 bytes. Older files = NONE.
XB[player][extra] = action + 1 (0 = NONE), pay.VAR + 0x80.
"""
import sys, os, struct, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v44 as v44
import make_patch_v60 as v60
import make_patch_v67 as v67
import make_patch_v68 as v68
import pay, v3_src

VERSION = 69
BASE = base.BASE
XB = pay.VAR + 0x80
MAGIC = 0x31544258      # "XBT1"

# ---------------- BUTTON CONFIG input = v3 INPUT + extras; labels renamed
def src_input():
    s = v3_src.SRC_INPUT
    def rep(old, new):
        nonlocal s
        assert s.count(old) == 1, old
        s = s.replace(old, new)
    rep('INPUT_OPT:\n    mov.l I_EXIT,r5\n', '')
    rep('i_nobtn:\n', 'i_nobtn:\n    bra i_xbtn\n    nop\ni_nob2:\n')
    rep('; REPL: cfg', '''i_xbtn:                     ; extra buttons
    mov r13,r2
    shll2 r2
    mov.l I_XB,r1
    add r1,r2               ; &XB[p]
    mov.w I_X1,r1
    tst r1,r11
    bf i_xf
    add #1,r2
    mov.w I_X2,r1
    tst r1,r11
    bf i_xf
    add #1,r2
    mov.w I_X3,r1
    tst r1,r11
    bf i_xf
    bra i_nob2
    nop
i_xf:
    mov.b @r12,r6           ; row = action
    mov.b @r2,r0            ; old action + 1 of the button -> r7 (11 = NONE)
    extu.b r0,r7
    tst r7,r7
    bf i_xo
    mov #12,r7
i_xo:
    bsr REPL
    add #-1,r7
    mov r6,r0
    add #1,r0
    bra i_sound
    mov.b r0,@r2
; REPL: cfg''')
    rep('''    bf r_lp
    rts
    nop
''', '''    bf r_lp
    mov.l I_XB,r1           ; the same for the extra buttons of player r13 (+1)
    mov r13,r0
    shll2 r0
    add r0,r1
    mov #3,r4
r_xl:
    mov.b @r1,r0
    add #-1,r0
    cmp/eq r6,r0
    bf r_xn
    mov r7,r0
    add #1,r0
    mov.b r0,@r1
r_xn:
    dt r4
    bf/s r_xl
    add #1,r1
    rts
    nop
''')
    rep('I_BTNS:  .word 0x03F0\n', 'I_BTNS:  .word 0x03F0\nI_X1: .word 0x0800\nI_X2: .word 0x4000\nI_X3: .word 0x8000\n')
    s = s.rstrip('\n') + '\nI_XB: .long 0x%08X\n' % XB
    return re.sub(r'\b(INPUT|REPL|[ir]_[a-z0-9]+|I_[A-Z0-9]+)\b', lambda m: 'xi_' + m.group(1), s)

SRC = r'''
; ======== v69: extra buttons
XTAIL:                      ; r13 / r14 = pad words of port A / B being built
    bsr XPAD
    mov #0,r8
    or r0,r13
    bsr XPAD
    mov #1,r8
    mov.l xb_KT,r1
    jmp @r1
    or r0,r14
XPAD:                       ; r8 = port index -> r0 = extra bits
    mov.l xb_DEV,r1
    add r8,r1
    mov.b @r1,r9            ; 1 stick, 2 pad, 0 nothing / keyboard
    tst r9,r9
    bt xp_0
    sts.l pr,@-r15
    mov r8,r4
    add r4,r4
    add r8,r4
    mov.l xb_GET,r1
    jsr @r1
    add r4,r4               ; Ninja port 0 / 6
    lds.l @r15+,pr
    tst r0,r0
    bt xp_0
    mov.l @(8,r0),r4
    mov #0,r0
    mov r9,r3
    mov.l xb_L,r1
    mov.l xb_R,r2
    add #-1,r3
    tst r3,r3
    bt xp_1
    mov.w xb_Z,r1
    mov #1,r2
xp_1:
    tst r1,r4
    bt xp_2
    mov.w xb_800,r1
    or r1,r0
xp_2:
    tst r2,r4
    bt xp_3
    mov.w xb_4000,r1
    or r1,r0
xp_3:
    mov.w xb_800,r1         ; Ninja D
    tst r1,r4
    bt xp_4
    mov.w xb_8000,r1
    or r1,r0
xp_4:
    rts
    extu.w r0,r0
xp_0:
    rts
    mov #0,r0
xb_Z:    .word 0x0100
xb_800:  .word 0x0800
xb_4000: .word 0x4000
xb_8000: .word 0x8000
    .align 4
xb_KT:  .long KTAIL
xb_DEV: .long 0x8CE4FDAC
xb_GET: .long 0x8CD55D64
xb_L:   .long 0x00020000
xb_R:   .long 0x00010000

; XACT(r4 = player, r5 = pad word) -> r0 = action bits of its extra buttons (uses r1-r3, r5-r7)
XACT:
    mov.l xa_XB,r1
    mov r4,r0
    shll2 r0
    add r0,r1
    mov #0,r2
    mova xa_BIT,r0
    mov r0,r6
    mov.l xa_TBL,r3
    mov #3,r7
xa_l:
    mov.w @r6+,r0
    tst r0,r5
    bt xa_n
    mov.b @r1,r0
    tst r0,r0
    bt xa_n
    add #-1,r0
    shll r0
    mov.w @(r0,r3),r0
    or r0,r2
xa_n:
    dt r7
    bf/s xa_l
    add #1,r1
    rts
    mov r2,r0
    .align 4
xa_BIT: .word 0x0800, 0x4000, 0x8000, 0
xa_XB:  .long 0x%(XB)08X
xa_TBL: .long 0x8CCB98B0

MAPX:                       ; battle mapper: r4 = player -> r0 = action bits
    sts.l pr,@-r15
    exts.w r4,r4
    mov.l r4,@-r15
    mov.l mx_MAP,r1
    jsr @r1
    nop
    mov.l @r15+,r4
    mov.l mx_KPL,r1
    add r4,r1
    mov.b @r1,r1
    tst r1,r1
    bf mx_r                 ; keyboard player
    mov.l r0,@-r15
    mov r4,r0
    shll2 r0
    mov.l mx_PAD,r1
    bsr XACT
    mov.w @(r0,r1),r5
    mov.l @r15+,r1
    or r1,r0
    extu.w r0,r0
mx_r:
    lds.l @r15+,pr
    rts
    nop

SELX:                       ; character select: r4 = r14 = new presses, r13 = player
    sts pr,r0
    mov.l sx_RET,r1
    cmp/eq r0,r1
    mov.l sx_SEL,r1
    bt sx_1
    jmp @r1
    nop
sx_1:
    mov.l r14,@-r15
    jsr @r1                 ; SELH compares PR with SELR (constant patched)
    nop
SELR:
    mov.l @r15+,r5
    mov.l r0,@-r15
    exts.w r13,r4
    mov.l mx_KPL,r1
    add r4,r1
    mov.b @r1,r1
    tst r1,r1
    bf sx_2
    bsr XACT
    nop
    or r0,r14
sx_2:
    mov.l @r15+,r0
    mov.l sx_RET,r1
    jmp @r1
    nop
    .align 4
mx_MAP: .long MAPW
mx_KPL: .long KPL
mx_PAD: .long 0x8CE4FD9C
sx_RET: .long 0x8CB31586
sx_SEL: .long 0x8CBAB8A0

; LETX(r1 = action, r2 = player, r5 = last allowed write position, r6 = write ptr): letters of the extra buttons + 0
LETX:
    mova lx_PAD,r0
    mov r0,r7
    mov.l xc_DEV,r3
    add r2,r3
    mov.b @r3,r0
    cmp/eq #1,r0
    bf lx_1
    add #4,r7
lx_1:
    mov.l xc_XB,r3
    shll2 r2
    add r2,r3
    add #1,r1
    mov #3,r4
lx_l:
    mov.b @r3+,r0
    cmp/eq r1,r0
    bf lx_n
    cmp/hi r5,r6
    bt lx_n
    mov.b @r7,r0
    mov.b r0,@r6
    mov #32,r0
    mov.b r0,@(1,r6)
    add #2,r6
lx_n:
    dt r4
    bf/s lx_l
    add #1,r7
    mov #0,r0
    rts
    mov.b r0,@r6

MKX:                        ; MKSTR(r4 = row, r5 = player, r6 = buffer of 24)
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l r5,@-r15
    mov.l r6,@-r15
    mov.l xc_MK,r0
    jsr @r0
    nop
    mov.l @r15+,r5
    mov.l @r15+,r2
    mov.l @r15+,r1
    bsr LETX
    add #21,r5
    lds.l @r15+,pr
    rts
    nop

TAILX:                      ; OPTION text tail: r1 = row, r2 = player, r6 = write ptr, r14 = object, buffer of 24 = r15
    mov #10,r3
    cmp/hi r3,r1
    bt tx_o                 ; header, empty
    mov.l xc_CFG,r7
    mov r2,r0
    shll r0
    add r0,r7
    shll2 r0
    add r0,r7
    mov.l xc_DEV,r3
    add r2,r3
    mov.b @r3,r3
    mova lx_LET,r0
    mov r0,r12
    mov r3,r0
    cmp/eq #1,r0
    bf tx_1
    add #6,r12
tx_1:
    mov #0,r13
tx_l:
    mov r13,r0
    mov.b @(r0,r7),r3
    cmp/eq r1,r3
    bf tx_n
    mov.b @(r0,r12),r0
    mov.b r0,@r6
    mov #32,r0
    mov.b r0,@(1,r6)
    add #2,r6
tx_n:
    add #1,r13
    mov r13,r0
    cmp/eq #6,r0
    bf tx_l
    mov r15,r5
    bsr LETX                ; pr is saved in the frame of the caller
    add #21,r5
    mov.l xc_BLD,r0
    jmp @r0
    mov r15,r5
tx_o:
    mov.l xc_OLD,r0
    jmp @r0
    nop
    .align 4
lx_PAD: .ascii "ZCD."
lx_STK: .ascii "LRD."
lx_LET: .ascii "XYLABRXYZABC"
xc_DEV: .long 0x8CE4FDAC
xc_XB:  .long 0x%(XB)08X
xc_MK:  .long MKSTR
xc_CFG: .long 0x8CE569B8
xc_BLD: .long 0x8CB13994
xc_OLD: .long 0x8CB1393C

XSAVE:                      ; r12 = data buffer of the system file
    sts.l pr,@-r15
    mov.l xs_SAV,r0
    jsr @r0
    nop
    mov.w xs_224,r1
    add r12,r1
    mov.l xs_MAG,r2
    mov.l r2,@r1
    mov.l xs_XB,r3
    mov.l @r3,r2
    mov.l r2,@(4,r1)
    mov.l @(4,r3),r2
    mov.l r2,@(8,r1)
    lds.l @r15+,pr
    rts
    nop
XLOAD:                      ; r0 = 0: file is good
    sts.l pr,@-r15
    mov.l xs_LOD,r0
    jsr @r0
    nop
    tst r0,r0
    bf xs_r
    mov.l xs_BUF,r1
    mov.l @r1,r1
    mov.w xs_4A4,r2
    add r2,r1
    mov.l xs_XB,r3
    mov #0,r4
    mov #0,r5
    mov.l @r1,r2
    mov.l xs_MAG,r6
    cmp/eq r2,r6
    bf xs_1
    mov.l @(4,r1),r4
    mov.l @(8,r1),r5
xs_1:
    mov.l r4,@r3
    mov.l r5,@(4,r3)
xs_r:
    lds.l @r15+,pr
    rts
    nop
xs_224: .word 0x0224
xs_4A4: .word 0x04A4
    .align 4
xs_SAV: .long KSAVE
xs_LOD: .long KLOAD
xs_BUF: .long 0x8CE6ACA8
xs_MAG: .long %(MAGIC)d
xs_XB:  .long 0x%(XB)08X
''' % dict(XB=XB, MAGIC=MAGIC)
pay.SRC.append(SRC)
pay.SRC.append(src_input())
MAP_POOLS = v43.MAP_POOLS

def build(o):
    o, labels = v68.build(o)
    prev = o
    o, L = pay.install(o, {k: v for k, v in labels.items() if not 0x8CED0000 <= v < 0x8CEE0000})
    v67.same_payload(labels, L)
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB11CAC, labels['KTAIL'], L['XTAIL'])
    for p in MAP_POOLS: put32(p, labels['MAPW'], L['MAPX'])
    for k in ('ir_MAP', 'ps_MAP'):                  # v64 input display, v65 position reset: constants inside the payload
        i = pay.PSRC + 0x80 - BASE + L[k] - pay.PDST
        assert struct.unpack_from('<I', o, i)[0] == labels['MAPW']; struct.pack_into('<I', o, i, L['MAPX'])
    put32(0x8CB3179C, 0x8CBAB8A0, L['SELX'])
    put32(0x8CBAB948, 0x8CB31586, L['SELR'])
    put32(0x8CBA8728, labels['INPUT'], L['xi_INPUT'])
    put32(0x8CB13898, labels['MKSTR'], L['MKX'])
    put32(0x8CBAA1BC, 0x8CB1393C, L['TAILX'])
    put32(v44.SAVE_POOL, labels['KSAVE'], L['XSAVE'])
    for p in v44.LOAD_POOLS: put32(p, labels['KLOAD'], L['XLOAD'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
