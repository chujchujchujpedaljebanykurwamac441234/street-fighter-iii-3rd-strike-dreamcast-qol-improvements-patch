"""v33: tint reaches the scratch glyph object 0x8CEA0004 when the glyph is emitted (0x8CB930C6)."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
from sh4sim import CPU
FAILS = 0
S = 0x8CEA0004
def check(c, m):
    global FAILS
    if not c: FAILS += 1; print('FAIL', m)
def run(name, dump, n, setval=None):
    img = open(os.path.join(HERE, 'files', name), 'rb').read()
    r = bytearray(open(os.path.join(HERE, 'dumps', dump), 'rb').read()); r[0x10000:0x10000 + len(img)] = img
    c = CPU(); c.load(0x8C000000, r); c.seen = []
    o = 0x8CE6B4C0 + 0x680 * n
    c.stubs[0x8CB930C6] = lambda c: c.seen.append((c.r16(S + 0x246), c.r16(S + 0x248), c.rb(S + 10), c.rb(S + 0x233), c.r16(S + 0x24A)))
    if setval: c.wb(*setval)
    c.w16(S + 0x246, 0); c.wb(S + 0x233, 5)
    c.call(0x8CB92FD0, r4=o, r5=0)
    return c.seen
V = '1ST_READ_patched_v33.BIN'
for n in range(22, 30):
    t = run(V, 'opt0_ram.bin', n); check(t and all(x[:2] == (0, 0) and x[3] == 0 for x in t), 'default row %d %s' % (n - 22, t))
o = run('1ST_READ.BIN', 'opt0_ram.bin', 22, (0x8CE569A4, 5)); n = run(V, 'opt0_ram.bin', 22, (0x8CE569A4, 5))
print('orig', o[:2], '\nv33 ', n[:2]); check(n and all(x[:2] == (2, 12) for x in n) and [x[2:] for x in n] == [x[2:] for x in o], 'changed')
t = run(V, 'opt0_ram.bin', 7, (0x8CE569A4, 5)); print('label', t[:1]); check(all(x[:2] == (0, 0) for x in t), 'label')
t = run(V, 'opt2_ram.bin', 18, (0x8CE569E0, 1)); print('system custom', t[:1]); check(t and all(x[:2] == (2, 12) for x in t), 'sys')
print('FAILS', FAILS)
