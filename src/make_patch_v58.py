"""
SF3 3rd Strike DC - v58 = v57 without the "1P PAUSE / PRESS A BUTTON TO PAUSE MENU" step in TRAINING (and PARRYING TRAINING).

Training task 0x8CB226CC: START sets @9 = 2, @10 = 0 (prompt 0x8CB22C66), A then @10 = 1 (create items), 2 (input), 3 (QUIT?).
CONTINUE / B went back to the prompt and START closed it.
- START now opens the items directly: @10 = 1
- CONTINUE / B / START: @10 = 4 (new), items deleted; PWRAP then waits until the attack buttons of the pausing player are
  released (no stray kick from the A press) and closes the pause like the prompt did (0x8CE55036 = 1, return 1)
- X hides / shows the menu (was only possible on the prompt): state 2 already reports it as 0x8CE56A04 = 0x10, PWRAP flips
  0x8CE56A32.
PWRAP = wrapper of the v25 TP call at 0x8CB2281A, code in region F after v57.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v57 as v57

VERSION = 58
BASE = base.BASE
TP, CFGFLAG = 0x8CB22AEA, 0x8CB93E00      # v25 labels, checked in build()

v57.EXTRA_F.append(r'''
; PWRAP(r4 = task object): paused frame; returns 1 = close the pause, 2 = TRAINING MENU (like 0x8CB22A60)
PWRAP:
    mov.l P_CFG,r1
    mov.l @r1,r0
    tst r0,r0
    bf p_tp                 ; BUTTON CONFIG. is running: its own states
    mov.b @(10,r4),r0
    cmp/eq #4,r0
    bt p_wait
    mov.l r14,@-r15
    sts.l pr,@-r15
    mov.l P_TP,r0
    jsr @r0
    mov r4,r14
    mov r0,r5
    mov.b @(10,r14),r0
    cmp/eq #2,r0
    bf p_out
    mov.l P_A04,r1
    mov.w @r1,r0
    cmp/eq #16,r0
    bf p_out
    mov.l P_A32,r1          ; X: hide / show
    mov.b @r1,r0
    xor #1,r0
    mov.b r0,@r1
p_out:
    mov r5,r0
    lds.l @r15+,pr
    rts
    mov.l @r15+,r14
p_tp:
    mov.l P_TP,r0
    jmp @r0
    nop
p_wait:
    mov.l P_8AE,r1
    mov.b @r1,r0            ; pausing player
    extu.b r0,r0
    shll2 r0
    mov.l P_PAD,r1
    mov.w @(r0,r1),r2
    mov.w P_3F0,r3
    tst r3,r2
    bf/s p_r                ; still held
    mov #0,r0
    mov.b r0,@(10,r4)       ; as left by the original prompt
    mov.l P_036,r1
    mov #1,r0
    mov.b r0,@r1
p_r:
    rts
    nop
P_3F0:  .word 0x03F0
    .align 4
P_CFG:  .long 0x%08X
P_TP:   .long 0x%08X
P_A04:  .long 0x8CE56A04
P_A32:  .long 0x8CE56A32
P_8AE:  .long 0x8CE568AE
P_PAD:  .long 0x8CE4FDF8
P_036:  .long 0x8CE55036
''' % (CFGFLAG, TP))

def build(o):
    o, labels = v57.build(o)
    assert labels['TP'] == TP and labels['CFGFLAG'] == CFGFLAG, (hex(labels['TP']), hex(labels['CFGFLAG']))
    prev = o
    o = bytearray(o)
    ok = set()
    def put(a, old, new):
        for k, (x, y) in enumerate(zip(old, new)):
            i = a + 2 * k - BASE
            assert struct.unpack_from('<H', o, i)[0] == x, '%08X = %04X' % (a + 2 * k, struct.unpack_from('<H', o, i)[0])
            struct.pack_into('<H', o, i, y); ok.update((i, i + 1))
    # pause start: @9 = 2, @10 = 1, @11 = 0 (r12 = 1, r14 = 0; @9 was 1 here on both paths)
    put(0x8CB227BE, (0x84D9, 0xD128, 0xE707, 0x7001, 0x80D9, 0x60E3, 0x80DA, 0xE602, 0x80DB),
                    (0xE002, 0xD128, 0xE707, 0x80D9, 0xE001, 0x80DA, 0x60E3, 0xE602, 0x80DB))
    # CONTINUE: @10 = 4; B or START = CONTINUE
    put(0x8CB22BB8, (0x60E3,), (0xE004,))                   # mov r14,r0 -> mov #4,r0
    put(0x8CB22B90, (0x3010, 0x8910), (0x2018, 0x8B10))     # cmp/eq r1,r0 / bt -> tst r1,r0 / bf
    put(0x8CB22BD0, (0x0100,), (0x0500,))
    # paused frame -> PWRAP
    i = 0x8CB2281A - BASE
    assert o[i + 4:i + 14] == b'\x09\x00' * 5
    o[i:i + 14] = struct.pack('<HHHHHI', 0xD002, 0x400B, 0x64D3, 0xA002, 0x0009, labels['PWRAP'])
    ok.update(range(i, i + 14))
    v43.check_refs(prev, o, ok)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
