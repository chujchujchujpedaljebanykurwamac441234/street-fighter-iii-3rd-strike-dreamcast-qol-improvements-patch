"""v4: versus pause menu with BUTTON CONFIG. - simulate builder, cursor, selection, drawing."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4sim import CPU
import make_patch_v4 as mp
ram0 = bytearray(open(os.path.join(HERE, 'dumps', 'pause_ram.bin'), 'rb').read())
orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
new, L = mp.build(orig)
ramN = bytearray(ram0)
for i in range(len(orig)):
    if orig[i] != new[i]: ramN[0x10000 + i] = new[i]
MODE, CUR, A04, FLAGS, CUR0 = 0x8CE569F4, 0x8CE56926, 0x8CE56A04, 0x8CE568A8, 0x8CE5689D
MENU = 0x8C0F0000
FAILS = 0
def check(c, m):
    global FAILS
    if not c: FAILS += 1; print('FAIL', m)
def mk(ram):
    c = CPU(); c.load(0x8C000000, ram); c.log = []
    def creator(c):
        sp = c.R[15]
        c.log.append(('item', c.R[4], c.R[5], c.R[6], c.R[7], c.r32(sp) & 0xFF, c.r32(sp + 4) & 0xFFFF, c.r32(sp + 8) & 0xFFFF))
        c.R[0] = 0
    c.stubs[0x8CB55C4C] = creator
    for a, n in ((0x8CB1367A, 'snd_ok'), (0x8CB1367E, 'snd_mv'), (0x8CB13676, 'snd_cur'), (0x8CB208B4, 'b4'), (0x8CB11814, 'chg'),
                 (0x8CB22C66, 'close')):
        c.stubs[a] = (lambda n: lambda c: c.log.append(n))(n)
    c.stubs[0x8CB3635E] = lambda c: c.log.append(('cell', c.R[4] * 8, c.R[5] * 8, c.R[6], c.cstr(c.R[7], 0)))
    if 'TXTPX' in L and ram is ramN:
        c.stubs[L['TXTPX']] = lambda c: c.log.append(('cell', c.R[4], c.R[5], c.R[6], c.cstr(c.R[7], 0)))
    return c

def items(ram, mode):
    c = mk(ram); c.wb(MODE, mode)
    for i in range(16): c.wb(MENU + i, 0)
    c.wb(MENU + 10, 1)
    c.call(0x8CB20A22, r4=MENU)
    return c, [x for x in c.log if x[0] == 'item']

print('== items per mode')
for mode in (0, 1, 2, 5):
    _, a = items(ram0, mode); c, b = items(ramN, mode)
    print(' mode', mode, [(x[3], x[4]) for x in b])
    if mode != 1:
        check(sorted(a) == sorted(b), 'mode %d items differ %r %r' % (mode, a, b))
    else:
        check([(x[3], x[4]) for x in b] == [(0, 0), (1, 1), (2, 5), (3, 2)], 'versus items %r' % b)

def select(ram, mode, cursor, code):
    c = mk(ram); c.wb(MODE, mode)
    for i in range(16): c.wb(MENU + i, 0)
    c.wb(MENU + 10, 2); c.wb(MENU + 9, 1)
    c.wb(CUR, cursor)
    c.stubs[0x8CB208EE] = lambda c: setattr(c, 'dummy', 0) or c.R.__setitem__(0, code)
    c.wb(0x8CE56935, 0)
    c.call(0x8CB20A22, r4=MENU)
    return c, dict(cur=c.rb(CUR), m9=c.rb(MENU + 9), m10=c.rb(MENU + 10), m8=c.rb(MENU + 8),
                   flags=[c.rb(FLAGS + i) for i in range(4)], log=[x if isinstance(x, str) else x[0] for x in c.log])

print('== cursor movement (down from last row, up from 0)')
for mode, last in ((0, 2), (1, 3)):
    _, r = select(ramN, mode, last, 2); check(r['cur'] == 0, 'mode %d wrap down -> %d' % (mode, r['cur']))
    _, r = select(ramN, mode, 0, 1); check(r['cur'] == last, 'mode %d wrap up -> %d' % (mode, r['cur']))
    _, r = select(ram0, mode, 0, 1); print('  orig mode %d up from 0 ->' % mode, r['cur'])
print('== selection with A (0x80)')
for mode, cur, ref in ((0, 0, (0, 0)), (0, 1, (0, 1)), (0, 2, (0, 2)), (5, 1, (5, 1)),
                       (1, 0, (1, 0)), (1, 1, (0, 1)), (1, 2, (1, 1)), (1, 3, (1, 2))):
    _, a = select(ram0, ref[0], ref[1], 0x80)
    _, b = select(ramN, mode, cur, 0x80)
    a.pop('cur'); b.pop('cur')
    print('  mode %d cur %d -> %s' % (mode, cur, b))
    check(a == b, 'mode %d cur %d differs from original mode %d cur %d: %r' % (mode, cur, ref[0], ref[1], a))

print('== QUIT GAME? -> NO returns cursor to EXIT')
for mode, want in ((0, 2), (1, 3)):
    c = mk(ramN); c.wb(MODE, mode); c.wb(CUR, 1)
    c.wb(0x8CE568AE, 0); c.w16(0x8CE56A24, 0); c.w16(0x8CE56A20, 0x100)
    for i in range(16): c.wb(MENU + i, 0)
    c.call(0x8CB20C90, r4=MENU)
    check(c.rb(CUR0) == want, 'mode %d NO -> cursor %d' % (mode, c.rb(CUR0)))

print('== drawing: GDRAW vs original handler')
objs = [0x8CE6B4C0 + k * 0x680 for k in range(200)]
cO, cN = mk(ram0), mk(ramN)
objs = [o for o in objs if cO.rb(o) and cO.r16(o + 8) == 10]
o = objs[0]
for mode in (0, 1):
    for typ, row, val, menu, x, y in ((0, 0, 0, 0, 20, 12), (0, 1, 1, 0, 17, 14), (0, 2, 5, 0, 16, 15), (0, 3, 2, 0, 22, 16),
                                      (0, 0, 3, 1, 19, 12), (1, 0, 0, 1, 20, 15), (6, 1, 1, 0, 18, 14), (7, 99, 1, 3, 31, 6)):
        outs = []
        for c in (cO, cN):
            c.wb(MODE, mode); c.wb(o + 4, typ); c.w16(o + 0x392, row); c.wb(o + 0x214, val); c.w16(o + 0x390, menu)
            c.w16(o + 102, x); c.w16(o + 106, y); c.w16(o + 0x38E, 0); c.wb(CUR, 1)
            for i in range(4): c.wb(FLAGS + i, 0)
            c.log = []; c.call(0x8CB55B20, r4=o); outs.append(c.log)
        a, b = outs
        vs = mode == 1 and typ == 0 and menu == 0
        if vs:
            check(b and b[0][2] == 92 + 12 * row and b[0][1:2] == a[0][1:2] and b[0][3:] == a[0][3:], 'vs draw %r %r' % (a, b))
            print('  vs', b[0])
        else:
            check(a == b, 'draw differs %r %r' % (a, b))
print('FAILS', FAILS)
