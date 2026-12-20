"""
SF3 3rd Strike DC - v57 = v56 + HITBOX DISPLAY / FRAME DATA switches in TRAINING MENU > TRAINING OPTION.

Page = 0x8CB238AC (sub-screen 4 of the training menu; label type 6, values kind 103 objects, creator 0x8CB6F3B8, handler
0x8CB6F264). Rows now: S.A.GAUGE / ATTACK DATA / DAMAGE / DIFFICULTY / HITBOX DISPLAY / FRAME DATA / DEFAULT SETTING / EXIT.
- string table type 6 (0x8CD44A18): entries 4..7; type 21 (RECORDING / TRAINING) entries 2, 3 = OFF, ON
- 8 labels, 6 values, first row y 72 -> 64
- WCRE (pool 0x8CB23A44): value objects of rows 4, 5 (types 11, 12) become type 21
- HVAL (handler pointer 0x8CCC95E4): type 21 objects on rows 4, 5 show OFF / ON from OPT
- OPTIN replaces 0x8CB23A64(task, player, 0, 1, 5) on this page: rows 0..3 as before (0x8CB23ACC), rows 4, 5 toggle OPT,
  confirm on row 6 = default (cmp #4 -> #6, OPTIN sets OPT = on / on), row 7 or B = exit
- OPT = 2 bytes (boxes, frame data), 1 = on; in the loaded program, so on after power-on and kept until power-off
- BOXW draws the boxes / the frame-data line only when switched on; the counter keeps running.
Code: region F 0x8CD6F424..0x8CD6F5F6 (two unreferenced Kamui functions, no refs at any alignment).
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v55 as v55
import make_patch_v56 as v56
from make_patch_v55 import sub

VERSION = 57
BASE = base.BASE
RF = (0x8CD6F424, 0x8CD6F5F6)
OPT = RF[0]
STR = 0x8CD44958            # string pointers, 8 per type

B = v55.SRC_B
B = sub(B, '''    mov.l W_BOX,r0
    jsr @r0
    nop
    mov.l W_FDD,r0
    jsr @r0
    nop
''', '''    mov.l W_OPT,r1
    mov.b @r1,r0
    tst r0,r0
    bt w_nb                 ; HITBOX DISPLAY off
    mov.l W_BOX,r0
    jsr @r0
    nop
w_nb:
    mov.l W_OPT,r1
    mov.b @(1,r1),r0
    tst r0,r0
    bt w_out                ; FRAME DATA off
    mov.l W_FDD,r0
    jsr @r0
    nop
''')
B = sub(B, 'W_FDD:  .long FDDRAW\n', 'W_FDD:  .long FDDRAW\nW_OPT:  .long 0x%08X\n' % OPT)
v55.SRC_B = B

SRC_F = r'''
OPT:    .byte 1, 1, 0, 0
; OPTIN(r4 = task object): one input frame of the TRAINING OPTION page
OPTIN:
    mov.l r14,@-r15
    mov.l r13,@-r15
    sts.l pr,@-r15
    mov r4,r14
    mov.l O_PL,r1
    mov.b @r1,r4
    mov.l O_REP,r0
    jsr @r0
    mov #0,r5
    extu.w r0,r13
    mov r13,r4
    mov #0,r5
    mov #7,r6               ; last row
    mov.w O_FF,r7
    mov.l O_MOVE,r0
    jsr @r0
    nop
    mov.l O_CUR,r1
    mov.b @r1,r0
    mov #4,r1
    cmp/ge r1,r0
    bt o_own
    mov r13,r4
    mov #0,r5
    mov #1,r6
    mov.l O_ACC,r0
    jsr @r0
    mov #0,r7
    bra o_conf
    nop
o_own:
    mov r0,r2
    add #-4,r2
    mov #1,r1
    cmp/hi r1,r2
    bt o_conf               ; DEFAULT SETTING / EXIT
    mov r13,r0
    cmp/eq #4,r0
    bt o_tog
    cmp/eq #8,r0
    bf o_conf
o_tog:
    mov.l O_OPT,r1
    add r2,r1
    mov.b @r1,r0
    xor #1,r0
    mov.b r0,@r1
    mov.l O_SND,r0
    jsr @r0
    nop
o_conf:
    mov.l O_A04,r1
    mov.w @r1,r3
    mov.w O_B,r2
    tst r2,r3
    bf o_exit
    mov.w O_A,r2
    tst r2,r3
    bt o_ret
    mov.l O_CUR,r1
    mov.b @r1,r0
    cmp/eq #7,r0
    bt o_exit
    cmp/eq #6,r0
    bf o_ret
    mov.l O_OPT,r1          ; DEFAULT SETTING (the game resets the other rows itself)
    mov #1,r0
    mov.b r0,@r1
    bra o_ret
    mov.b r0,@(1,r1)
o_exit:
    mov.b @(10,r14),r0
    add #1,r0
    mov.b r0,@(10,r14)
o_ret:
    lds.l @r15+,pr
    mov.l @r15+,r13
    rts
    mov.l @r15+,r14

; creator wrapper of this page: values of rows 4, 5
WCRE:
    mov #11,r0
    cmp/ge r0,r5
    bf wc_go
    mov #21,r5
wc_go:
    mov.l O_CRE,r0
    jmp @r0
    nop

; handler of kind 103 objects (r4 = object)
HVAL:
    mov.b @(4,r4),r0
    cmp/eq #21,r0
    bf hv_go
    mov.w O_392,r0
    mov.w @(r0,r4),r0
    add #-4,r0
    mov #1,r1
    cmp/hi r1,r0
    bt hv_go
    mov.l O_OPT,r1
    mov.b @(r0,r1),r2
    add #2,r2               ; string 2 = OFF, 3 = ON
    mov.w O_214,r0
    mov.b r2,@(r0,r4)
hv_go:
    mov.l O_HND,r0
    jmp @r0
    nop
O_FF:   .word 0x00FF
O_B:    .word 0x0100
O_A:    .word 0x0280
O_392:  .word 0x0392
O_214:  .word 0x0214
    .align 4
O_PL:   .long 0x8CE50F62
O_REP:  .long 0x8CB208EE
O_MOVE: .long 0x8CB2053A
O_CUR:  .long 0x8CE56926
O_ACC:  .long 0x8CB23ACC
O_OPT:  .long OPT
O_SND:  .long 0x8CB1367E
O_A04:  .long 0x8CE56A04
O_CRE:  .long 0x8CB6F3B8
O_HND:  .long 0x8CB6F264
S_HIT:  .ascii "HITBOX DISPLAY$......"
        .byte 0
    .align 4
S_FRM:  .ascii "FRAME DATA$.........."
        .byte 0
    .align 4
F_END:
'''
EXTRA_F = []        # later versions append their source here

def build(o):
    o, labels = v56.build(o)
    prev = o
    o = bytearray(o)
    orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
    off = lambda a: a - BASE
    ok = set()
    def r32(a): return struct.unpack_from('<I', o, off(a))[0]
    def put16(a, old, new):
        assert struct.unpack_from('<H', o, off(a))[0] == old, '%08X' % a
        struct.pack_into('<H', o, off(a), new); ok.update((off(a), off(a) + 1))
    def put32(a, old, new):
        assert r32(a) == old, '%08X = %08X' % (a, r32(a))
        struct.pack_into('<I', o, off(a), new); ok.update(range(off(a), off(a) + 4))
    assert o[off(RF[0]):off(RF[1])] == orig[off(RF[0]):off(RF[1])]
    blobs, L = assemble({RF[0]: SRC_F + ''.join(EXTRA_F)})
    b = blobs[RF[0]]
    assert L['OPT'] == OPT and len(b) % 2 == 0 and RF[0] + len(b) <= RF[1], 'region F %08X' % (RF[0] + len(b))
    o[off(RF[0]):off(RF[1])] = b + b'\x09\x00' * ((RF[1] - RF[0] - len(b)) // 2)
    print('blob %08X..%08X (limit %08X)' % (RF[0], RF[0] + len(b), RF[1]))
    # strings
    t6, t8, t21 = STR + 32 * 6, STR + 32 * 8, STR + 32 * 21
    dflt, ext = r32(t6 + 16), r32(t6 + 20)
    put32(t6 + 24, 0, dflt); put32(t6 + 28, 0, ext)
    put32(t6 + 16, dflt, L['S_HIT']); put32(t6 + 20, ext, L['S_FRM'])
    put32(t21 + 8, 0, r32(t8)); put32(t21 + 12, 0, r32(t8 + 4))
    # page 0x8CB238AC
    put16(0x8CB2391C, 0xEA48, 0xEA40)       # labels y 72 -> 64
    put16(0x8CB23920, 0xE806, 0xE808)       # 8 labels
    put16(0x8CB23948, 0xE948, 0xE940)       # values y 72 -> 64
    put16(0x8CB2394E, 0xE804, 0xE806)       # 6 values
    put32(0x8CB23A44, 0x8CB6F3B8, L['WCRE'])
    put32(0x8CB23A48, 0x8CE50F62, L['OPTIN'])
    for k, (old, new) in enumerate(((0xE205, 0x2F26),     # mov.l r2,@-r15 (the caller pops 4 bytes)
                                    (0xE600, 0x430B),     # jsr @r3
                                    (0x2F26, 0x64C3),     # mov r12,r4
                                    (0x6530, 0x0009), (0xE701, 0x0009), (0xB06D, 0x0009), (0x64C3, 0x0009))):
        put16(0x8CB2397C + 2 * k, old, new)
    put16(0x8CB2398C, 0x8804, 0x8806)       # DEFAULT SETTING is row 6
    put32(0x8CCC95E4, 0x8CB6F264, L['HVAL'])
    ok.add(off(OPT))                        # read by BOXW (region B)
    v43.DEAD_SRC[:] = [RF]
    v43.check_refs(prev, o, ok)
    labels.update(L)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
