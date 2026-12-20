"""
SF3 3rd Strike DC - v152 = v151 + on a VGA cable the game renders 640x240 (as the 240p mode) and the video chip doubles each line.

User 2026-12-16 (first time on a VGA monitor): slowdowns on supers and bigger specials, like other 240p games on VGA.
Cause (Deecy VGA state + sim): on VGA the game asks the library for mode 0x31 (VGA, 640 wide, 480 high); the library always
renders 640x480 there (y scale 2.0, 15 tile rows, FB_Y_CLIP 479), twice the work of the 240p mode (0x10: 640x240, 8 rows).
The art is 224 lines anyway, so the extra lines only stretch it.
- CBLW on pool 0x8CB113EC (boot: cable check 0x8CD57E9A -> 0x8CE17818): a VGA cable (1) is remembered in VGAF = VAR+0x1FC1 and
  the game gets 0 (TV), so all its own logic (mode byte 4, screen geometry, offsets, 480 screens = mode 7) runs exactly as in
  the 240p RGB build that was tested on the console. Only the video output differs:
- LDW1 / LDW2 on the 2 pointers to the library mode setters (pool 0x8CB29074 -> 0x8CD59CAC, pool 0x8CB119FC -> 0x8CD59902):
  with VGAF, a 240-line mode -> r4 = (r4 & ~0x3F) | 0x10 and LD = VAR+0x1FC0 = 1; a 480-line mode (0x20, the TV 480i
  screens) -> r4 = (r4 & ~0x3F) | 0x31 = the original native VGA 480, LD = 0. After a 240-line call: FB_R_CTRL shadow
  0x8CF289E8 |= 0x00800002 (VGA pixel clock + line double) and 0x8CD597AC(0) (video DAC = VGA, as the library's VGA path).
- FILT replaces the library register writer 0x8CD91A64 (all 31 pointers to it): while LD, FB_R_CTRL writes get 0x00800002,
  and the sync registers get the library's own VGA values (SPG_VBLANK_INT, SPG_CONTROL, SPG_LOAD, SPG_VBLANK, VO_STARTX,
  VO_STARTY), so the monitor never sees 15 kHz; every call repairs the shadow too. FB_R_SIZE stays as the game sets it for
  240p (224 / 232 lines, doubled 448 / 464, VO_STARTY 0x38 as the library's VGA mode).
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v151 as v151
import pay

VERSION = 152
BASE = base.BASE
LD = pay.VAR + 0x1FC0
VGAF = pay.VAR + 0x1FC1
CBLP, CBL = 0x8CB113EC, 0x8CD57E9A
WR = 0x8CD91A64
LIB1, LIB1P = 0x8CD59CAC, 0x8CB29074
LIB2, LIB2P = 0x8CD59902, 0x8CB119FC
VGA = [(0xCC, 0x00150208), (0xD0, 0x00000100), (0xD8, 0x020C0359), (0xDC, 0x00280208), (0xEC, 0x000000B5), (0xF0, 0x00380038)]

SRC = r'''
; ======== v152: VGA = 240 rendered lines, doubled by the video chip
LDW1:
    mov.l l152_L1,r0
    bra l152_go
    nop
LDW2:
    mov.l l152_L2,r0
l152_go:
    sts.l pr,@-r15
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov r0,r14              ; library mode setter
    mov #0,r13
    mov.l l152_VF,r1
    mov.b @r1,r0
    tst r0,r0
    bt l152_novga           ; not a VGA cable
    mov #0x3F,r1
    not r1,r1
    mov r4,r0
    tst #0x20,r0
    and r1,r4
    mov r4,r0
    bt/s l152_240
    or #0x10,r0
    bra l152_call
    or #0x21,r0             ; 480 lines: the native VGA mode 0x31
l152_240:
    mov #1,r13              ; 240 lines, doubled
l152_call:
    mov r0,r4
l152_novga:
    mov.l l152_LD,r1
    mov.b r13,@r1
    jsr @r14
    nop
    tst r13,r13
    bt l152_ret
    mov.l r0,@-r15
    mov.l l152_SH,r1
    mov.l @r1,r2
    mov.l l152_BITS,r3
    or r3,r2
    mov.l r2,@r1
    mov.l l152_DAC,r1
    jsr @r1                 ; video DAC = VGA
    mov #0,r4
    mov.l @r15+,r0
l152_ret:
    mov.l @r15+,r13
    mov.l @r15+,r14
    lds.l @r15+,pr
    rts
    nop
    .align 4
l152_L1:   .long 0x%(LIB1)08X
l152_L2:   .long 0x%(LIB2)08X
l152_VF:   .long 0x%(VGAF)08X
l152_LD:   .long 0x%(LD)08X
l152_SH:   .long 0x8CF289E8
l152_BITS: .long 0x00800002
l152_DAC:  .long 0x8CD597AC

CBLW:
    sts.l pr,@-r15
    mov.l c152_F,r0
    jsr @r0                 ; cable check
    nop
    cmp/eq #1,r0
    bf c152_r
    mov.l c152_VF,r1
    mov.b r0,@r1            ; VGA: remembered here
    mov #0,r0               ; the game sees a TV cable
c152_r:
    lds.l @r15+,pr
    rts
    nop
    .align 4
c152_F:  .long 0x%(CBL)08X
c152_VF: .long 0x%(VGAF)08X

FILT:
    mov.l r1,@-r15
    mov.l r2,@-r15
    mov.l f152_LD,r1
    mov.b @r1,r0
    tst r0,r0
    bt f152_w
    mov.l f152_SH,r1
    mov.l @r1,r0
    mov.l f152_BITS,r2
    or r2,r0
    mov.l r0,@r1            ; shadow keeps VGA clock + line double
    mov r4,r0
    cmp/eq #0x44,r0
    bf f152_t
    bra f152_w
    or r2,r5                ; FB_R_CTRL
f152_t:
    mova f152_TAB,r0
    mov r0,r1
f152_l:
    mov.l @r1+,r2
    tst r2,r2
    bt f152_w
    cmp/eq r4,r2
    bf/s f152_l
    mov.l @r1+,r3
    mov r3,r5               ; VGA sync value
f152_w:
    mov.l f152_HW,r3
    add r3,r4
    mov.l r5,@r4
    mov.l @r15+,r2
    mov.l @r15+,r1
    rts
    mov #1,r0
    .align 4
f152_LD:   .long 0x%(LD)08X
f152_SH:   .long 0x8CF289E8
f152_BITS: .long 0x00800002
f152_HW:   .long 0xA05F8000
f152_TAB:
%(TAB)s    .long 0
''' % dict(LIB1=LIB1, LIB2=LIB2, LD=LD, VGAF=VGAF, CBL=CBL, TAB=''.join('    .long 0x%X\n    .long 0x%08X\n' % kv for kv in VGA))
pay.SRC.append(SRC)

def wr_pools(o):
    return [a for a in range(0x8CB11000, BASE + len(o) - 3, 4) if struct.unpack_from('<I', o, a - BASE)[0] == WR]

def build(o):
    o, labels = v151.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    pools = wr_pools(o)
    assert len(pools) == 31, len(pools)   # 32 in the original; 0x8CD73C90 is inside v51 region D (dead fn reused)
    for p in pools: put32(p, WR, L['FILT'])
    put32(LIB1P, LIB1, L['LDW1'])
    put32(LIB2P, LIB2, L['LDW2'])
    put32(CBLP, CBL, L['CBLW'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
