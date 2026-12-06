"""v27: both players select the stage (VERSUS, no handicap)."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4sim import CPU
ram0 = bytearray(open(os.path.join(HERE, 'dumps', 'hcap_ram.bin'), 'rb').read())
new = open(os.path.join(HERE, 'files', '1ST_READ_patched_v27.BIN'), 'rb').read()
r = bytearray(ram0); r[0x10000:0x10000 + len(new)] = new
ST, A06, LOCK, SCR = 0x8CE5501A, 0x8CE56A06, 0x8CE58352, 0x8CE55026
FAILS = 0
def check(c, m):
    global FAILS
    if not c: FAILS += 1; print('FAIL', m)
c = CPU(); c.load(0x8C000000, r); c.log = []
pads = [0, 0]
for a, n in ((0x8CB1367A, 'snd_ok'), (0x8CB1367E, 'snd_mv'), (0x8CB13676, 'snd_cur'), (0x8CB1BE40, 'be40')):
    c.stubs[a] = (lambda n: lambda c: c.log.append(n))(n)
c.stubs[0x8CB208EE] = lambda c: c.R.__setitem__(0, pads[c.R[4] & 1])
c.wb(ST + 2, 0); c.wb(ST + 6, 0); c.wb(LOCK, 0); c.wb(SCR, 8); c.wb(A06, 20)
def frame(p0=0, p1=0):
    pads[0], pads[1] = p0, p1
    for p in (0, 1):                 # raw pads for the wait state (not used any more)
        c.w16(0x8CE4FD9C + 4 * p, 0); c.w16(0x8CE4FD9E + 4 * p, 0)
    c.log = []; c.call(0x8CB32698)
    return c.rb(ST + 2), c.rb(ST + 6), c.rb(A06)
s = frame(); print('auto', s); check(s[:2] == (2, 2), 'both select')
s = frame(p1=8); print('2P right', s); check(s[2] == 0, '2P moves (20 -> 0 wraps)')
s = frame(p0=8); print('1P right', s); check(s[2] == 1, '1P moves')
s = frame(p0=4); print('1P left', s); check(s[2] == 0, '1P left')
s = frame(p1=8); s = frame(p1=8); print('2P right x2', s)
s = frame(p0=0x100); print('1P B', s); check(s[:2] == (2, 2), 'B does nothing')
s = frame(p1=0x80, p0=8); print('2P A + 1P right same frame', s, 'lock', c.rb(LOCK))
check(s[1] == 3 and c.rb(LOCK) == 1 and s[2] == 3, 'confirm by 2P (1P moved first in the same frame)')
s = frame(p0=8); print('after', s, 'screen', c.rb(SCR)); check(s[2] == 3, 'locked')
s = frame(); print('next', s, 'screen', c.rb(SCR)); check(c.rb(SCR) == 9, 'screen advances')
print('FAILS', FAILS)
