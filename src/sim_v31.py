"""v31: TINT sets red for non-default option values (dumps opt0 = GAME OPTION, opt2 = SYSTEM DIRECTION)."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
from sh4sim import CPU
img = open(os.path.join(HERE, 'files', '1ST_READ_patched_v31.BIN'), 'rb').read()
FAILS = 0
def check(c, m):
    global FAILS
    if not c: FAILS += 1; print('FAIL', m)
def run(dump, n, setval=None):
    r = bytearray(open(os.path.join(HERE, 'dumps', dump), 'rb').read()); r[0x10000:0x10000 + len(img)] = img
    c = CPU(); c.load(0x8C000000, r); c.stubs[0x8CB933D4] = lambda c: None
    o = 0x8CE6B4C0 + 0x680 * n
    if setval: c.wb(*setval)
    c.w16(o + 0x246, 7); c.w16(o + 0x248, 7)
    c.call(0x8CB6487C, r4=o)
    return c.r16(o + 0x246), c.r16(o + 0x248)
for n in range(22, 30):
    t = run('opt0_ram.bin', n); print('game row', n - 22, 'default', t); check(t == (0, 0), 'default %d' % n)
t = run('opt0_ram.bin', 22, (0x8CE569A4, 5)); print('difficulty 5', t); check(t == (2, 12), 'changed')
t = run('opt0_ram.bin', 29, (0x8CE569AB, 1)); print('P2 CPU', t); check(t == (2, 12), 'changed P2')
t = run('opt2_ram.bin', 18); print('system default', t); check(t == (0, 0), 'sys')
t = run('opt2_ram.bin', 18, (0x8CE569E0, 1)); print('system custom', t); check(t == (2, 12), 'sys custom')
print('FAILS', FAILS)
