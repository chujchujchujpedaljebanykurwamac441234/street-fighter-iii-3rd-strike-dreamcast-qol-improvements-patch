"""
SF3 3rd Strike DC - v73 = v72 + keyboard rows of BUTTON CONFIG placed for each screen.

User photos 2026-12-12 (v69 on the console): the 15 keyboard rows (v43 KDRAW: y = 56 + 10 * row, TXTPX pixels) start above the
dark panel of the OPTION screen (panel about y 60..203) and sit too close to the PLAYER n header of the pause screen (header
ends about y 55, the life gauge frame at the bottom starts about y 199). 15 rows at 10 px need 147 px, more than either space.
KD2 = KDRAW with rows 9 px apart (glyphs are 7 px) and the first row at
    y 65 on the OPTION screen (scene byte 0x8CE54F8F == 12): rows 65..191, bottom 198
    y 62 elsewhere (pause of VERSUS / ARCADE / TRAINING, character select): rows 62..188, bottom 195
The only call (constant B_KDRAW in KINPUT) now points to KD2.
"""
import sys, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v72 as v72
import pay

VERSION = 73
BASE = base.BASE
Y_OPT, Y_PAUSE, PITCH = 65, 62, 9

def kd2_src():
    s = v43.SRC_C; s = s[s.index('KDRAW:'):s.index('C_X2:')]
    for k in ('d_bl', 'd_c1', 'd_c3', 'd_cp', 'd_dir', 'd_key', 'd_lp', 'd_nm', 'd_out', 'd_p2', 'd_pd', 'd_x'):
        s = re.sub(r'\b%s\b' % k, 'k2_' + k[2:], s)
    for k in ('C_CUR', 'C_FC', 'C_KMAP', 'C_KNAME', 'C_NAMES', 'C_TXT', 'C_X2'):
        s = re.sub(r'\b%s\b' % k, 'K2_' + k[2:], s)
    def sub(a, b):
        nonlocal s
        assert s.count(a) == 1, a; s = s.replace(a, b)
    sub('KDRAW:', 'KD2:')
    sub('    mov #56,r13\n', '''    mov.l K2_SCN,r1
    mov.b @r1,r0
    cmp/eq #12,r0           ; OPTION screen
    mov #%d,r13
    bf k2_y
    mov #%d,r13
k2_y:
''' % (Y_PAUSE, Y_OPT))
    sub('    add #10,r13\n', '    add #%d,r13\n' % PITCH)
    sub('    mova DIRN,r0\n', '    mov.l K2_DIRN,r0\n')
    sub('    mova PRESS,r0\n', '    mov.l K2_PRESS,r0\n')
    return '; ======== v73: KDRAW with the rows placed for each screen\n' + s + '''K2_X2: .word 224
    .align 4
K2_KMAP:  .long KMAP
K2_CUR:   .long 0x8CE56926
K2_NAMES: .long 0x8CD43D14
K2_FC:    .long 0x8CE4FDF4
K2_TXT:   .long TXTPX
K2_KNAME: .long KNAME
K2_SCN:   .long 0x8CE54F8F
K2_DIRN:  .long DIRN
K2_PRESS: .long PRESS
'''

pay.SRC.append(kd2_src())

def build(o):
    o, labels = v72.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 4, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(labels['B_KDRAW'], labels['KDRAW'], L['KD2'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
