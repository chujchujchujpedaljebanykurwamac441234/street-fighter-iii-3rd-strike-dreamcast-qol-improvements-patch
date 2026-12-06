"""v25: training pause with BUTTON CONFIG. - items, cursor, selection, config enter/exit, drawing."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4sim import CPU
import make_patch_v3 as base
import make_patch_v25 as mp
ram0 = bytearray(open(os.path.join(HERE, 'dumps', 'tpause0_ram.bin'), 'rb').read())
orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
import pickle
CACHE = os.path.join(HERE, 'dumps', 'sim_v25_cache.pkl')
if os.path.exists(CACHE) and os.path.getmtime(CACHE) > max(os.path.getmtime(os.path.join(HERE, f)) for f in ('v25_src.py', 'make_patch_v25.py')):
    new, L, v4b = pickle.load(open(CACHE, 'rb'))
else:
    new, L = mp.build(orig)
    v4b, _ = __import__('make_patch_v4').build(orig)   # v4 = original training pause + v3/v4 pause code
    pickle.dump((new, L, v4b), open(CACHE, 'wb'))
ramN = bytearray(ram0); ramO = bytearray(ram0)
for i in range(len(orig)):
    ramN[0x10000 + i] = new[i]; ramO[0x10000 + i] = v4b[i]
MODE, CUR, A04, FLAGS, CUR0, X7C = 0x8CE569F4, 0x8CE56926, 0x8CE56A04, 0x8CE568A8, 0x8CE5689D, 0x8CE1787C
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
    for a, n in ((0x8CB1367A, 'snd_ok'), (0x8CB208B4, 'b4'), (0x8CB653A8, 'win'), (0x8CB2670C, 'objs'),
                 (0x8CB3635E, 'cell'), (0x8CB27C60, 'cfgcopy'), (0x8CB20E6C, 'e6c'), (0x8CB228DC, 'pre'), (0x8CB1367E, 'snd_mv'), (0x8CB13676, 'snd_cur')):
        c.stubs[a] = (lambda n: lambda c: c.log.append(n))(n)
    c.stubs[0x8CD62AE0] = lambda c: c.log.append(('px', c.R[4], c.R[5], c.R[6], c.cstr(c.R[7], 0)))
    c.wb(MODE, 3)
    for i in range(16): c.wb(MENU + i, 0)
    return c

def pause_items(ram):
    c = mk(ram); c.wb(MENU + 10, 1); c.wb(CUR0, 0)
    r = c.call(0x8CB22A60, r4=MENU)
    return c, [x[1:] for x in c.log if x[0] == 'item']
_, a = pause_items(ramO); c, b = pause_items(ramN)
print('orig items', a); print('new  items', b)
check([(x[1], x[2], x[3]) for x in b] == [(6, 0, 0), (0, 1, 1), (6, 2, 1), (6, 3, 2)], 'items')
check(c.rb(MENU + 10) == 2, 'state after items')

def sel(ram, cursor, code):
    c = mk(ram); c.wb(MENU + 10, 2); c.wb(MENU + 9, 2); c.wb(CUR, cursor); c.wb(0x8CE56A32, 1); c.wb(0x8CE568AE, 0)
    c.stubs[0x8CB208EE] = lambda c: c.R.__setitem__(0, code)
    r = c.call(0x8CB22A60, r4=MENU)
    return c, dict(r=r, cur=c.rb(CUR), m9=c.rb(MENU + 9), m10=c.rb(MENU + 10), flags=[c.rb(FLAGS + i) for i in range(4)],
                   d=c.rb(CUR0), log=[x if isinstance(x, str) else x[0] for x in c.log])
_, r = sel(ramN, 0, 1); check(r['cur'] == 3, 'wrap up -> %d' % r['cur'])
_, r = sel(ramN, 3, 2); check(r['cur'] == 0, 'wrap down -> %d' % r['cur'])
for cn, co in ((0, 0), (2, 1), (3, 2)):
    _, a = sel(ramO, co, 0x80); _, b = sel(ramN, cn, 0x80)
    a.pop('cur'); b.pop('cur'); print('  cur %d -> %s' % (cn, b))
    check(a == b, 'cur %d vs orig %d: %r' % (cn, co, a))
c, r = sel(ramN, 1, 0x80); print('  cur 1 ->', r, 'CFGFLAG', c.r32(L['CFGFLAG']), '7C+10', c.rb(X7C + 10))
check(r['r'] == 0 and r['m10'] == 0 and r['flags'] == [1, 1, 1, 0] and c.r32(L['CFGFLAG']) == 1 and c.rb(X7C + 10) == 3, 'cfg enter')

# config frames through TP (called from the paused dispatcher, r13 = object)
c.wb(X7C + 10, 3)
c.log = []; rr = c.call(L['TP'], r4=MENU, r13=MENU)
print('  cfg frame 1:', c.log, 'r0', rr, 'm9', c.rb(MENU + 9), 'm10', c.rb(MENU + 10))
check(rr == 0 and c.rb(MENU + 9) == 2 and c.rb(MENU + 10) == 1 and 'cfgcopy' in c.log, 'cfg init')
def fake_input(c):                        # player presses START/B in config -> exit 0x8CB21046
    c.log.append('input')
    c.wb(MENU + 9, 1); c.wb(MENU + 10, 1); c.wb(X7C + 10, 2); c.wb(X7C + 16, 1); c.wb(CUR0, 1)
c.log = []; rr = c.call(L['TP'], r4=MENU, r13=MENU)
check(c.rb(MENU + 9) == 2 and c.r32(L['CFGFLAG']) == 1, 'cfg frame 2 stays')
c.stubs[0x8CB1ECE6] = fake_input
c.log = []; rr = c.call(L['TP'], r4=MENU, r13=MENU)
print('  cfg exit:', c.log, 'm9', c.rb(MENU + 9), 'm10', c.rb(MENU + 10), 'flag', c.r32(L['CFGFLAG']), '7C', c.rb(X7C + 10), c.rb(X7C + 16))
check(rr == 0 and c.rb(MENU + 9) == 2 and c.rb(MENU + 10) == 1 and c.r32(L['CFGFLAG']) == 0 and c.rb(X7C + 10) == 0 and c.rb(X7C + 16) == 0, 'cfg exit')
c.log = []; c.wb(0x8CE56A32, 0); rr = c.call(L['TP'], r4=MENU, r13=MENU)
it = [x for x in c.log if x[0] == 'item']
print('  back in pause:', len(it), 'items, cursor', c.rb(CUR))
check(len(it) == 4 and c.rb(CUR) == 1 and rr == 0, 'back to pause')
# TP when not in config = original blink + pause
c2 = mk(ramN); c2.wb(MENU + 10, 1); c2.wb(0x8CE56A32, 1); c2.wb(MENU + 11, 0); c2.wb(MENU + 16, 5)
c2.call(L['TP'], r4=MENU, r13=MENU)
check(c2.rb(MENU + 16) == 4 and len([x for x in c2.log if x[0] == 'item']) == 4, 'TP normal path')

print('== QUIT TRAINING? -> NO puts the cursor on EXIT')
for mode, want in ((0, 2), (1, 3), (3, 3)):
    c = mk(ramN); c.wb(MODE, mode); c.wb(CUR, 1)
    c.wb(0x8CE568AE, 0); c.w16(0x8CE56A24, 0); c.w16(0x8CE56A20, 0x100)
    c.call(0x8CB20C90, r4=MENU)
    check(c.rb(CUR0) == want, 'mode %d NO -> cursor %d' % (mode, c.rb(CUR0)))

print('== drawing')
cO, cN = mk(ramO), mk(ramN)
objs = [o for o in (0x8CE6B4C0 + k * 0x680 for k in range(200)) if cO.rb(o) and cO.r16(o + 8) == 10]
o = objs[0]
for mode in (0, 1, 3):
    for typ, row, val, menu, x, y in ((0, 0, 0, 0, 20, 12), (0, 1, 1, 0, 17, 13), (0, 3, 6, 0, 17, 12), (6, 0, 0, 0, 20, 12),
                                      (6, 2, 1, 0, 18, 14), (6, 3, 2, 0, 22, 16), (1, 0, 0, 0, 20, 15), (0, 0, 3, 1, 19, 12)):
        outs = []
        for c in (cO, cN):
            c.wb(MODE, mode); c.wb(o + 4, typ); c.w16(o + 0x392, row); c.wb(o + 0x214, val); c.w16(o + 0x390, menu)
            c.w16(o + 102, x); c.w16(o + 106, y); c.w16(o + 0x38E, 0); c.wb(CUR, 1)
            for i in range(4): c.wb(FLAGS + i, 0)
            c.log = []; c.call(0x8CB55B20, r4=o); outs.append([e for e in c.log if e[0] == 'px'])
        a, b = outs
        px = menu == 0 and ((mode == 1 and typ == 0) or (mode == 3 and (typ == 6 or (typ == 0 and val == 1))))
        if px:
            check(b and b[0][2] == 92 + 12 * row and b[0][1] == a[0][1] and b[0][3:] == a[0][3:], 'px draw %r %r' % (a, b))
            if mode == 3: print('  ', b[0])
        else:
            check(a == b, 'draw differs mode %d %r %r' % (mode, a, b))
print('FAILS', FAILS)
