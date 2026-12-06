"""
Street Fighter III 3rd Strike (DC prototype T1213N) - remap v37 = v36 + BUTTON CONFIG on the CHARACTER SELECT
(VERSUS / TRAINING): hold START for 1 s (50 frames PAL) -> pause config screen 0x8CB20D6A, START leaves.
Select scene fn 0x8CB30128 (called through pool 0x8CB19E54, returns done flag) -> SELW:
  config active : run 0x8CB20D6A on the menu task 0x8CE17868 (idle @8=5 here), select frozen (return 0);
                  its exit (0x8CB21046: menu @9=1/@10=1, pause task +10/+16, 0x8CE5689D, window 0x86) is undone,
                  all menu groups 0x8CE568A8 = 1 for 3 frames (kind 66 / item objects delete themselves) then 0.
  idle          : mode 1/3 -> per-player START hold counter (0x8CE4FDF8 + 4p, bit 0x400); 50 -> enter
                  (like v25 CFGENTER: groups 1,1,1,0, pause task +10 = 3, paused flag 0x8CE56A32 = 1 so the
                  config windows (flag 0x4000) are drawn); counter stays >= 50 until START is released.
Code in the unreferenced helpers 0x8CB9201C..0x8CB92152; state ST (12 bytes) at 0x8CB93F38 (FREE2 tail):
0 active, 1 cleanup, 2..3 START counters, 4..5 menu @9/@10, 6..7 pause task +10/+16, 8 0x8CE5689D, 9 paused flag.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v36 as v36

VERSION = 37
BASE = base.BASE
ORG, END = 0x8CB9201C, 0x8CB92152
POOL = 0x8CB19E54
SRC = r'''
SELW:
    sts.l pr,@-r15
    mov.l r14,@-r15
    mov.l K_ST,r14
    mov.b @(1,r14),r0       ; cleanup frames left
    tst r0,r0
    bt s_nocl
    add #-1,r0
    mov.b r0,@(1,r14)
    tst r0,r0
    bf s_frz
    mov.l K_A8,r1
    mov #0,r0
    bra s_frz
    mov.l r0,@r1            ; menu groups back to 0
s_nocl:
    mov.b @r14,r0
    tst r0,r0
    bt s_idle
    mov.l K_MENU,r4         ; config frame
    mov.l K_D6A,r0
    jsr @r0
    nop
    mov.l K_MENU,r1
    mov.b @(9,r1),r0
    cmp/eq #2,r0
    bt s_frz
    mov.b @(4,r14),r0       ; config left: undo its exit
    mov.b r0,@(9,r1)
    mov.b @(5,r14),r0
    mov.b r0,@(10,r1)
    mov.l K_PT,r1
    mov.b @(6,r14),r0
    mov.b r0,@(10,r1)
    add #16,r1
    mov.b @(7,r14),r0
    mov.b r0,@r1
    mov.l K_89D,r1
    mov.b @(8,r14),r0
    mov.b r0,@r1
    mov.l K_A32,r1
    mov.b @(9,r14),r0
    mov.b r0,@r1
    mov.l K_A8,r1
    mov.l K_ALL,r0
    mov.l r0,@r1
    mov #0,r0
    mov.b r0,@r14
    mov #3,r0
    mov.b r0,@(1,r14)
    mov #60,r0              ; no reopen until START released
    mov.b r0,@(2,r14)
    mov.b r0,@(3,r14)
s_frz:
    mov #0,r0
    mov.l @r15+,r14
    lds.l @r15+,pr
    rts
    nop
s_idle:
    mov.l K_MODE,r1
    mov.b @r1,r0
    cmp/eq #1,r0
    bt s_ok
    cmp/eq #3,r0
    bf s_orig
s_ok:
    mov.l K_PADS,r1
    mov #0,r2
s_lp:
    mov.w @r1,r3
    mov.w W_START,r5
    mov r14,r6
    add r2,r6
    add #2,r6               ; &cnt[p]
    mov.b @r6,r0
    extu.b r0,r0
    tst r5,r3
    bf s_held
    bra s_st
    mov #0,r0
s_held:
    mov #50,r7
    cmp/hs r7,r0
    bt s_next
    add #1,r0
    cmp/eq #50,r0
    bt s_open
s_st:
    mov.b r0,@r6
s_next:
    add #4,r1
    add #1,r2
    mov r2,r0
    cmp/eq #2,r0
    bf s_lp
s_orig:
    mov.l @r15+,r14
    lds.l @r15+,pr
    mov.l K_ORIG,r0
    jmp @r0
    nop
s_open:
    mov.b r0,@r6
    mov.l K_SND,r0
    jsr @r0
    nop
    mov.l K_MENU,r1
    mov.b @(9,r1),r0
    mov.b r0,@(4,r14)
    mov.b @(10,r1),r0
    mov.b r0,@(5,r14)
    mov #2,r0
    mov.b r0,@(9,r1)
    mov #0,r0
    mov.b r0,@(10,r1)
    mov.l K_PT,r1
    mov.b @(10,r1),r0
    mov.b r0,@(6,r14)
    mov #3,r0
    mov.b r0,@(10,r1)
    add #16,r1
    mov.b @r1,r0
    mov.b r0,@(7,r14)
    mov.l K_89D,r1
    mov.b @r1,r0
    mov.b r0,@(8,r14)
    mov.l K_A32,r1
    mov.b @r1,r0
    mov.b r0,@(9,r14)
    mov #1,r0
    mov.b r0,@r1
    mov.l K_A8,r1
    mov.l K_CFG,r0
    mov.l r0,@r1
    mov #1,r0
    bra s_frz
    mov.b r0,@r14
W_START: .word 0x0400
    .align 4
K_ST:   .long 0x8CB93F38
K_A8:   .long 0x8CE568A8
K_MENU: .long 0x8CE17868
K_D6A:  .long 0x8CB20D6A
K_PT:   .long 0x8CE1787C
K_89D:  .long 0x8CE5689D
K_A32:  .long 0x8CE56A32
K_ALL:  .long 0x01010101
K_CFG:  .long 0x00010101
K_MODE: .long 0x8CE569F4
K_PADS: .long 0x8CE4FDF8
K_ORIG: .long 0x8CB30128
K_SND:  .long 0x8CB1367A
'''

def build(o):
    o, labels = v36.build(o)
    o = bytearray(o)
    blobs, l = assemble({ORG: SRC})
    blob = blobs[ORG]
    assert ORG + len(blob) <= END, hex(ORG + len(blob))
    orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
    assert o[ORG - BASE:END - BASE] == orig[ORG - BASE:END - BASE], 'space used'
    o[ORG - BASE:ORG - BASE + len(blob)] = blob
    st = 0x8CB93F38 - BASE
    assert o[st:st + 12] == orig[st:st + 12], 'ST space used'
    o[st:st + 12] = bytes(12)
    k = POOL - BASE
    assert o[k:k + 4] == (0x8CB30128).to_bytes(4, 'little')
    o[k:k + 4] = l['SELW'].to_bytes(4, 'little')
    labels.update(l)
    print('SELW %08X end %08X' % (l['SELW'], ORG + len(blob)))
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
