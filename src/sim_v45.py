import sys, os, struct, io, contextlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4sim import CPU
import make_patch_v45 as m
orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
with contextlib.redirect_stdout(io.StringIO()):
    img, L = m.build(orig)
assert img == open(os.path.join(HERE, 'files', '1ST_READ_patched_v45.BIN'), 'rb').read()
ram = bytearray(open(os.path.join(HERE, 'dumps', 'opt0_ram.bin'), 'rb').read()); ram[0x10000:0x10000 + len(img)] = img
c = CPU(); c.load(0x8C000000, ram)
ok = True
def check(name, got, exp):
    global ok
    g = got == exp; ok &= g
    print('OK ' if g else 'BAD', name, hex(got) if g else '%r != %r' % (hex(got), hex(exp)))
def rep(p, cur, prev=0, kpl=(1, 0), r5=0, fdf8=None):
    c.wb(L['KPL'], kpl[0]); c.wb(L['KPL'] + 1, kpl[1])
    c.w16(0x8CE56A20 + 2 * p, cur); c.w16(0x8CE56A24 + 2 * p, prev)
    if fdf8: c.w16(0x8CE4FDF8 + 4 * p, fdf8[0]); c.w16(0x8CE4FDFA + 4 * p, fdf8[1])
    return c.call(0x8CB208EE, r4=p, r5=r5) & 0xFFFF
check('kb P1 Enter 0x480 -> A', rep(0, 0x480), 0x80)
check('kb P1 held (prev same) -> 0', rep(0, 0x480, 0x480), 0)
check('kb P1 Esc', rep(0, 0x100), 0x100)
check('kb P1 down', rep(0, 0x2), 0x2)
check('kb P1 Start alone', rep(0, 0x400), 0x400)
check('pad P1 0x480 unchanged', rep(0, 0x480, kpl=(0, 0)), 0x480)
check('kb P2 Enter', rep(1, 0x480, kpl=(0, 1)), 0x80)
check('pad P2 while P1 kb', rep(1, 0x480, kpl=(1, 0)), 0x480)
check('kb r5 path raw 0x1480', rep(0, 0, r5=1, fdf8=(0x1480, 0)), 0x80)
# full decision path: 0x8CB2037E -> REP -> 0x8CB20472 -> menu decision word
c.wb(L['KPL'], 1); c.w16(0x8CE56A20, 0x480); c.w16(0x8CE56A24, 0)
c.call(0x8CB2037E, r4=0)
check('menu decision word = accept', c.r16(0x8CE56A04), 0x80)
print('ALL OK' if ok else 'FAIL')
