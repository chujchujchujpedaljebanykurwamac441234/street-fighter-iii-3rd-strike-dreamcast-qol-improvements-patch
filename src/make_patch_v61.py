"""
SF3 3rd Strike DC - v61 = v60 with a new row order on TRAINING OPTION:
ATTACK DATA / HITBOX DISPLAY / FRAME DATA / S.A.GAUGE / DAMAGE / DIFFICULTY / DEFAULT SETTING / EXIT.

The game ties a row to its setting byte (0x8CE1CD90 + row: gauge, attack data, damage, difficulty), so
- label strings (type 6) reordered
- WCRE gives the value object of each row its string type (TYP)
- types 7..10 (only used on this page) switched to "static" in the flag table 0x8CCD34F0; HVAL copies the setting into them
- OPTIN: MAP = setting of each row (-1 - n = our switches); the cursor is set to the game's row for the 0x8CB23ACC call
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v57 as v57
import make_patch_v60 as v60
from make_patch_v55 import sub

VERSION = 61
BASE = base.BASE
FLAGS = 0x8CCD34F0

F = v57.SRC_F
a = F.index('    mov.l O_CUR,r1\n    mov.b @r1,r0\n    mov #4,r1\n'); b = F.index('o_conf:\n')
F = F[:a] + '''    mov.l O_CUR,r1
    mov.b @r1,r0
    mov #6,r2
    cmp/ge r2,r0
    bt o_conf               ; DEFAULT SETTING / EXIT
    mov r0,r3
    mova O_MAP,r0
    mov.b @(r0,r3),r2
    cmp/pz r2
    bf o_own
    mov.l r3,@-r15
    mov.b r2,@r1            ; cursor = the game's row of this setting
    mov r13,r4
    mov #0,r5
    mov #1,r6
    mov.l O_ACC,r0
    jsr @r0
    mov #0,r7
    mov.l @r15+,r3
    mov.l O_CUR,r1
    bra o_conf
    mov.b r3,@r1
o_own:
    mov r13,r0
    cmp/eq #4,r0
    bt o_tog
    cmp/eq #8,r0
    bf o_conf
o_tog:
    not r2,r2               ; -1, -2 -> 0, 1
    mov.l O_OPT,r1
    add r2,r1
    mov.b @r1,r0
    xor #1,r0
    mov.b r0,@r1
    mov.l O_SND,r0
    jsr @r0
    nop
''' + F[b:]
a = F.index('; creator wrapper of this page'); b = F.index('O_FF:   .word 0x00FF\n')
F = F[:a] + '''; creator wrapper of this page: value object of row r5 - 7 gets the string type of its setting
WCRE:
    mov r5,r3
    add #-7,r3
    cmp/pz r3
    bf wc_go
    mova O_TYP,r0
    mov.b @(r0,r3),r5
wc_go:
    mov.l O_CRE,r0
    jmp @r0
    nop

; handler of kind 103 objects (r4 = object)
HVAL:
    mov.b @(4,r4),r0
    cmp/eq #21,r0
    bt hv_own
    add #-7,r0
    mov #3,r1
    cmp/hi r1,r0
    bt hv_go
    mov.l O_SET,r1          ; types 7..10 = gauge, attack data, damage, difficulty
    bra hv_set
    mov.b @(r0,r1),r2
hv_own:
    mov.w O_392,r0
    mov.w @(r0,r4),r0
    add #-1,r0
    mov #1,r1
    cmp/hi r1,r0
    bt hv_go
    mov.l O_OPT,r1
    mov.b @(r0,r1),r2
    add #2,r2               ; string 2 = OFF, 3 = ON
hv_set:
    mov.w O_214,r0
    mov.b r2,@(r0,r4)
hv_go:
    mov.l O_HND,r0
    jmp @r0
    nop
''' + F[b:]
F = sub(F, 'O_PL:   .long 0x8CE50F62\n', '''O_MAP:  .byte 1, 0xFF, 0xFE, 0, 2, 3, 0, 0
O_TYP:  .byte 8, 21, 21, 7, 9, 10, 0, 0
O_SET:  .long 0x8CE1CD90
O_PL:   .long 0x8CE50F62
''')
F = sub(F, 'mov.l O_A04,r1', 'mov.l P_A04,r1')          # same word in the pool of PWRAP (v58): saves 4 bytes
F = sub(F, 'O_A04:  .long 0x8CE56A04\n', '')
F = sub(F, 'mov.w O_FF,r7', 'mov #127,r7')                # a row number that never occurs (no skipped row)
F = sub(F, 'O_FF:   .word 0x00FF\n', '')
v57.SRC_F = F

def build(o):
    o, labels = v60.build(o)
    prev = o
    o = bytearray(o); ok = set()
    put16, put32 = v60.patcher(o, ok)
    t6 = v57.STR + 32 * 6
    s = list(struct.unpack_from('<8I', o, t6 - BASE))
    n = [s[1], s[4], s[5], s[0], s[2], s[3], s[6], s[7]]
    assert s[4] == labels['S_HIT'] and s[5] == labels['S_FRM']
    for k in range(8):
        if s[k] != n[k]: put32(t6 + 4 * k, s[k], n[k])
    i = FLAGS + 7 - BASE
    assert o[i:i + 4] == b'\x01' * 4
    o[i:i + 4] = b'\x00' * 4; ok.update(range(i, i + 4))
    v43.check_refs(prev, o, ok)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
