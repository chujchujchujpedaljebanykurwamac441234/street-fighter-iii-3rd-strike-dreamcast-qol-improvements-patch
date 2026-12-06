"""v35: DIRECTION page values (kind 51) red when != default, any page; earlier menus unchanged."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
from sh4sim import CPU
S = 0x8CEA0004; FAILS = 0
V = '1ST_READ_patched_v35.BIN'
def check(c, m):
    global FAILS
    if not c: FAILS += 1; print('FAIL', m)
def mk(name, dump):
    img = open(os.path.join(HERE, 'files', name), 'rb').read()
    r = bytearray(open(os.path.join(HERE, 'dumps', dump), 'rb').read()); r[0x10000:0x10000 + len(img)] = img
    c = CPU(); c.load(0x8C000000, r); c.seen = []
    c.stubs[0x8CB930C6] = lambda c: c.seen.append((c.r16(S + 0x246), c.r16(S + 0x248)))
    return c
def dirrow(page, row, val=None, name=V):
    c = mk(name, 'opt1_ram.bin'); o = 0x8CE6B4C0 + 0x680 * (7 + 2 * row)
    c.wb(0x8CE56A38, page)
    if val is not None: c.wb(0x8CE17F18 + 7 * page + row, val)
    c.call(0x8CB61DE4, r4=o); c.call(0x8CB92FD0, r4=o, r5=0)
    return c.seen
for page in range(7):
    for row in range(6):
        t = dirrow(page, row); check(t and all(x == (0, 0) for x in t), 'default p%d r%d %s' % (page, row, t))
        dflt = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()[0x8CCC6716 - 0x8C010000 + 7 * page + row]
        t = dirrow(page, row, dflt ^ 1); check(t and all(x == (2, 12) for x in t), 'changed p%d r%d %s' % (page, row, t))
print('orig changed', dirrow(2, 1, 0, '1ST_READ.BIN')[:1], 'v35', dirrow(2, 1, 0)[:1])
c = mk(V, 'opt0_ram.bin'); o = 0x8CE6B4C0 + 0x680 * 22; c.wb(0x8CE569A4, 5); c.call(0x8CB92FD0, r4=o, r5=0)
print('game option changed', c.seen[:1]); check(c.seen[0] == (2, 12), 'game option')
c = mk(V, 'opt0_ram.bin'); o = 0x8CE6B4C0 + 0x680 * 7; c.call(0x8CB92FD0, r4=o, r5=0); check(c.seen[0] == (0, 0), 'label')
print('FAILS', FAILS)
