"""v32: tint at glyph-emit time (object draw 0x8CB9343C) for non-default option values."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
from sh4sim import CPU
FAILS = 0
def check(c, m):
    global FAILS
    if not c: FAILS += 1; print('FAIL', m)
def run(name, dump, n, setval=None):
    img = open(os.path.join(HERE, 'files', name), 'rb').read()
    r = bytearray(open(os.path.join(HERE, 'dumps', dump), 'rb').read()); r[0x10000:0x10000 + len(img)] = img
    c = CPU(); c.load(0x8C000000, r); c.seen = []
    o = 0x8CE6B4C0 + 0x680 * n
    c.stubs[0x8CB930C6] = lambda c: c.seen.append((c.r16(o + 0x246), c.r16(o + 0x248)))
    c.stubs[0x8CB939C0] = lambda c: None
    c.wb(0x8CE50F5E, 0)
    if setval: c.wb(*setval)
    c.call(0x8CB9343C, r4=o)
    return c.seen[0] if c.seen else None
V = '1ST_READ_patched_v32.BIN'
for n in range(22, 30):
    t = run(V, 'opt0_ram.bin', n); check(t == (0, 0), 'default row %d %s' % (n - 22, t))
t = run(V, 'opt0_ram.bin', 22, (0x8CE569A4, 5)); print('difficulty changed', t); check(t == (2, 12), 'chg')
t = run('1ST_READ.BIN', 'opt0_ram.bin', 22, (0x8CE569A4, 5)); print('orig', t)
t = run(V, 'opt0_ram.bin', 7); print('label', t); check(t == (0, 0), 'label untouched')
t = run(V, 'opt2_ram.bin', 18, (0x8CE569E0, 1)); print('system custom', t); check(t == (2, 12), 'sys')
t = run(V, 'opt2_ram.bin', 18); print('system default', t); check(t == (0, 0), 'sys def')
print('FAILS', FAILS)
