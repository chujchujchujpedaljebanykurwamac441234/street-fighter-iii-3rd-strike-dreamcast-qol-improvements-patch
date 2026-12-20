"""
SF3 3rd Strike DC - v78 = v77 + TRAINING OPTION without DAMAGE and DIFFICULTY.

User 2026-12-12: the two rows are not useful, remove them. The page has 7 rows now:
    ATTACK DATA, HITBOX DISPLAY, FRAME DATA, INPUT DISPLAY, S.A.GAUGE, DEFAULT SETTING, EXIT
DAMAGE / DIFFICULTY (0x8CE1CD92 / 93) keep the game's default values 1 / 2 (set by the game, training settings are not saved
on the VMU; DEFAULT SETTING still resets them).
- OPTIN3 (pool 0x8CB23A48) = OPTIN2 (v64) with last row 6, DEFAULT SETTING row 5, EXIT row 6
- WCRE3 (pool 0x8CB23A44) = WCRE2 with label 5 = the DEFAULT SETTING string (type 6 string 7), label 6 = EXIT (type 1 value 4)
- game page 0x8CB238AC: 7 labels, 5 values, DEFAULT SETTING test row 5, rows start at y 64 again (as before v64)
"""
import sys, os, struct, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v64 as v64
import make_patch_v70 as v70
import make_patch_v77 as v77
import pay

VERSION = 78
BASE = base.BASE
DEFAULT_ROW, EXIT_ROW = 5, 6

def optin3():
    s = v64.PAGE; s = s[s.index('OPTIN2:'):s.index('; WCRE2')]
    s = re.sub(r'[ \t]*;[^\n]*', '', s).replace('OPTIN2:', 'OPTIN3:').replace('o2_', 'o3_')
    def sub(a, b):
        nonlocal s
        assert s.count(a) == 1, a; s = s.replace(a, b)
    sub('    mov #8,r6\n', '    mov #%d,r6\n' % EXIT_ROW)
    sub('    mov #7,r2\n    cmp/ge r2,r0\n', '    mov #%d,r2\n    cmp/ge r2,r0\n' % DEFAULT_ROW)
    sub('    cmp/eq #8,r0\n    bt o3_exit\n    cmp/eq #7,r0\n', '    cmp/eq #%d,r0\n    bt o3_exit\n    cmp/eq #%d,r0\n' % (EXIT_ROW, DEFAULT_ROW))
    return '; ======== v78: TRAINING OPTION with 7 rows\n' + s

WCRE3 = r'''
WCRE3:
    mov r5,r0
    cmp/eq #6,r0
    bf wc3_go               ; values: as WCRE2
    mov r7,r0
    cmp/eq #%(D)d,r0
    bf wc3_x
    bra wc3_go
    mov #7,r7               ; DEFAULT SETTING string
wc3_x:
    cmp/eq #%(E)d,r0
    bf wc3_go
    mov #1,r5               ; EXIT = type 1, value 4
    mov #4,r7
wc3_go:
    mov.l wc3_C,r0
    jmp @r0
    nop
    .align 4
wc3_C:   .long WCRE2
''' % dict(D=DEFAULT_ROW, E=EXIT_ROW)

pay.SRC.append(optin3() + WCRE3)

def build(o):
    o, labels = v77.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 8, n                                # + v77 fc_B
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put16(0x8CB2391C, 0xEA38, 0xEA40)       # labels y 56 -> 64
    put16(0x8CB23920, 0xE809, 0xE800 | EXIT_ROW + 1)       # 7 labels
    put16(0x8CB23948, 0xE938, 0xE940)       # values y 56 -> 64
    put16(0x8CB2394E, 0xE807, 0xE800 | DEFAULT_ROW)        # 5 values
    put16(0x8CB2398C, 0x8807, 0x8800 | DEFAULT_ROW)        # DEFAULT SETTING row
    put32(0x8CB23A44, L['WCRE2'], L['WCRE3'])
    put32(0x8CB23A48, L['OPTIN2'], L['OPTIN3'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
