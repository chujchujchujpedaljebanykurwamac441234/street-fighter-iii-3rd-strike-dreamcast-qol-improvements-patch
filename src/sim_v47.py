import sys, os, struct, io, contextlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4sim import CPU
import make_patch_v47 as m
orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
with contextlib.redirect_stdout(io.StringIO()):
    img, L = m.build(orig)
assert img == open(os.path.join(HERE, 'files', '1ST_READ_patched_v47.BIN'), 'rb').read()
ram = bytearray(open(os.path.join(HERE, 'dumps', 'pause_ram.bin'), 'rb').read()); ram[0x10000:0x10000 + len(img)] = img
c = CPU(); c.load(0x8C000000, ram)
ok = True
def check(name, got, exp):
    global ok
    g = got == exp; ok &= g
    print('OK ' if g else 'BAD', name, got if g else '%r != %r' % (got, exp))
quit = []
c.stubs[0x8CB27064] = lambda c: quit.append(1)
OBJ = 0x8C7F0000
def yn(p, cur, prev=0, kpl=(1, 0), cursor=0):
    del quit[:]
    c.wb(L['KPL'], kpl[0]); c.wb(L['KPL'] + 1, kpl[1]); c.wb(0x8CE568AE, p)
    c.w16(0x8CE56A20 + 2 * p, cur); c.w16(0x8CE56A24 + 2 * p, prev); c.wb(0x8CE56926, cursor)
    r = c.call(0x8CB20C90, r4=OBJ) & 0xFFFFFFFF
    return (r, len(quit), c.r16(0x8CE56A20 + 2 * p))
check('kb P1 Enter on YES -> quit, word restored', yn(0, 0x480), (0xFFFFFFFF, 1, 0x480))
check('kb P1 Enter on NO -> close', yn(0, 0x480, cursor=1), (1, 0, 0x480))
check('kb P1 Enter held -> nothing', yn(0, 0x480, 0x480), (0, 0, 0x480))
check('kb P1 Esc -> close', yn(0, 0x100), (1, 0, 0x100))
check('pad P1 0x480 -> nothing (unchanged)', yn(0, 0x480, kpl=(0, 0)), (0, 0, 0x480))
check('pad P1 A -> quit', yn(0, 0x80, kpl=(0, 0)), (0xFFFFFFFF, 1, 0x80))
check('kb P2 Enter (pauser 1)', yn(1, 0x480, kpl=(0, 1)), (0xFFFFFFFF, 1, 0x480))
check('kb P1 Start alone (orig behaviour)', yn(0, 0x400), (0xFFFFFFFF, 1, 0x400))
print('ALL OK' if ok else 'FAIL')
