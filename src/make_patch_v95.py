"""
SF3 3rd Strike DC - v95 = v94 + INPUT DISPLAY ignores what was pressed in a menu (both players).

User 2026-12-12: after NORMAL MODE / RECORDING MODE the input lists showed the buttons pressed in the menu. Cause: IDREC3 (v77)
does nothing while paused, so the first tick after the menu compares what is held (the confirm button, a direction) with the
state from before the menu and adds a row.
IDREC4 in place of IDREC3 (BOXW3 constant w3_IDR). Stamp IDT = HC+16 (long) = the frame counter 0x8CE4FDA8 when IDREC4 last
ran unpaused or frozen. When more than 8 frames have passed since then (a menu, the pause, a restart of the fight: BOXW3 does
not call IDREC at all outside the training fight), the lists only take what is held now as known (last direction / last
buttons, both players) and add no row, so only inputs made after the menu are shown. Otherwise IDREC3 as before (paused:
nothing; frozen: nothing between steps, steps are recorded).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v64 as v64
import make_patch_v70 as v70
import make_patch_v77 as v77
import make_patch_v80 as v80
import make_patch_v83 as v83
import make_patch_v94 as v94
import pay

VERSION = 95
BASE = base.BASE
IDT = v83.HC + 16

SRC = r'''
; ======== v95: input lists ignore menu presses
IDREC4:
    mov.l i5_CNT,r1
    mov.l @r1,r3            ; frame counter
    mov.l i5_IDT,r2
    mov.l @r2,r1
    mov.l i5_PAU,r0
    mov.b @r0,r0
    tst r0,r0
    bt i5_run
    mov.l i5_FZ,r0
    mov.b @r0,r0
    tst r0,r0
    bf i5_run               ; frozen: the stamp goes on
    rts                     ; a menu / the pause: no stamp
    nop
i5_run:
    mov.l r3,@r2
    sub r1,r3
    mov #8,r1
    cmp/hi r1,r3
    bt i5_take              ; first tick after a menu / restart / pause
    mov.l i5_F,r0
    jmp @r0                 ; v77 IDREC3
    nop
i5_take:
    mov.l r14,@-r15
    sts.l pr,@-r15
    mov.l i5_IDS,r14
    bsr IDT1
    mov #0,r4
    mov.l i5_ID2,r14
    bsr IDT1
    mov #1,r4
    lds.l @r15+,pr
    rts
    mov.l @r15+,r14

; IDT1(r4 = player, r14 = list state): last direction / buttons = now, no row
IDT1:
    sts.l pr,@-r15
    mov.l i5_MAP,r0
    jsr @r0
    nop
    extu.w r0,r1
    mov r1,r0
    and #15,r0
    mov.l i5_DIR,r2
    mov.b @(r0,r2),r3
    shlr2 r1
    shlr2 r1
    mov r1,r0
    and #63,r0
    mov.l r0,@(8,r14)
    mov.l r3,@(4,r14)
    lds.l @r15+,pr
    rts
    nop
    .align 4
i5_IDT: .long 0x%(IDT)08X
i5_CNT: .long 0x8CE4FDA8
i5_PAU: .long 0x8CE50F1A
i5_FZ:  .long 0x%(FZ)08X
i5_F:   .long IDREC3
i5_IDS: .long 0x%(IDS)08X
i5_ID2: .long 0x%(IDS2)08X
i5_MAP: .long MAPX
i5_DIR: .long IDDIR
''' % dict(IDT=IDT, FZ=v83.HC + 4, IDS=v77.IDS, IDS2=v77.IDS2)
pay.SRC.append(SRC)

def build(o):
    o, labels = v94.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 10, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    v70.pconst(o, L, 'w3_IDR', L['IDREC3'], L['IDREC4'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
