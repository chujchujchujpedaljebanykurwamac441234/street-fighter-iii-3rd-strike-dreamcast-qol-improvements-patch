"""
SF3 3rd Strike DC - v129 = v128 + short START in REPLAY = the replay starts again from its beginning.

User 2026-12-13: START did not restart the replay of the recording.
- RTAP3 (generated from v123's RTAP2, prefix t129_) on the pool 0x8CB229B8 in place of RTAP2: accepted while A1F
  0x8CE56A1F is 1 (RECORDING) or 3 (REPLAY); the restart row is (A1F >> 1) + 1 = 1 RECORDING / 2 REPLAY (v65 RESTART, same
  as the menu confirm, which v105 RINIT / v123 TDW3 make start at the recording's position with the current roles).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v123 as v123
import make_patch_v128 as v128
import pay

VERSION = 129
BASE = base.BASE

R = v123.R.replace('t123_', 't129_').replace('RTAP2:', 'RTAP3:').replace('v123 (RTAP2)', 'v129 (RTAP3)')
a = '''    mov.l t129_A1F,r1
    mov.b @r1,r0
    cmp/eq #1,r0
    bf t129_r
'''
assert R.count(a) == 1
R = R.replace(a, '''    mov.l t129_A1F,r1
    mov.b @r1,r0
    cmp/eq #1,r0
    bt t129_ok
    cmp/eq #3,r0
    bf t129_r
t129_ok:
''')
a = '    mov #1,r5               ; row 1 = RECORDING MODE\n'
assert R.count(a) == 1
R = R.replace(a, '''    mov.l t129_A1F,r1
    mov.b @r1,r5
    shlr r5
    add #1,r5               ; row 1 RECORDING / 2 REPLAY
''')
pay.SRC.append(R)

def build(o):
    o, labels = v128.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 33, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB229B8, L['RTAP2'], L['RTAP3'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
