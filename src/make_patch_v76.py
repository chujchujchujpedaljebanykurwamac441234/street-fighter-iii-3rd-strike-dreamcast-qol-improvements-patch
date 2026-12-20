"""
SF3 3rd Strike DC - v76 = v75 + FRAME DATA follows the player who trains (training started with the second pad).

FD (v50..v56, region C) always measured player 1 against player 2. With player 2 training (0x8CE50F62 = 1) the line
showed the dummy's frame data (user request 2026-12-12: "everything correct when the training is started with pad 2").
FD2 = the same code (copied into the payload, labels renamed) with
- r14 = the player who trains, r13 = the opponent (0x8CE50F62 = trainee, fixed at character select)
- the attack-box test reads the trainee's snapshot (SNP + 0x46C for player 2)
BOXW2 calls FD2 instead of FD (constant w2_FD). Same line, same place.
Other training additions already follow the roles: input list (v71: 0x8CE50F61), position reset (v70: who pressed START),
dummy pad (v59: only for ACTION STAND / CROUCH / JUMP, where 0x8CE56EF9 is the dummy), boxes (both players).
"""
import sys, os, struct, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v55 as v55
import make_patch_v70 as v70
import make_patch_v75 as v75
import pay

VERSION = 76
BASE = base.BASE

def fd2_src():
    s = v55.SRC_C; s = s[s.index('FD:'):s.index('; ---- collision routine wrapper')]
    s = re.sub(r'[ \t]*;[^\n]*', '', s)       # comments out
    names = re.findall(r'^(\w+):', s, re.M)
    for k in sorted(names, key=len, reverse=True):
        s = re.sub(r'\b%s\b' % k, 'T6' + k, s)
    def sub(a, b):
        nonlocal s
        assert s.count(a) == 1, a; s = s.replace(a, b)
    sub('''    mov.l T6C_P1,r14
    mov.l T6C_P2,r13
''', '''    mov.l T6C_P1,r14
    mov.l T6C_P2,r13
    mov.l T6C_TR,r1
    mov.b @r1,r0
    tst r0,r0
    bt T6tr1
    mov r13,r14             ; player 2 trains
    mov.l T6C_P1,r13
T6tr1:
''')
    sub('''    mov.l T6C_SNP,r4
    bsr T6ATK
''', '''    mov.l T6C_SNP,r4
    mov.l T6C_P1,r0
    cmp/eq r0,r14
    bt T6sn1
    mov.w T6C_PSZ,r0
    add r0,r4               ; snapshot of player 2
T6sn1:
    bsr T6ATK
''')
    sub('T6C_R:    .long 0x8CEE4140\n', 'T6C_R:    .long 0x8CEE4140\nT6C_TR:   .long 0x8CE50F62\n')
    s = s.replace('T6FD:', 'FD2:')
    assert 'C_' not in re.sub(r'T6C_', '', s), 'unrenamed constant'
    return '; ======== v76: frame data of the player who trains\n' + s + '    .align 4\n'

pay.SRC.append(fd2_src())

def build(o):
    o, labels = v75.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 6, n                                # + v75 w2_FDD, tk_BOX
    ok = set(pay.OK)
    v70.pconst(o, L, 'w2_FD', L['FD'], L['FD2'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
