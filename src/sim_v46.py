import sys, os, struct, io, contextlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4sim import CPU
import make_patch_v46 as m
orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
with contextlib.redirect_stdout(io.StringIO()):
    img, L = m.build(orig)
assert img == open(os.path.join(HERE, 'files', '1ST_READ_patched_v46.BIN'), 'rb').read()
ram = bytearray(open(os.path.join(HERE, 'dumps', 'opt0_ram.bin'), 'rb').read()); ram[0x10000:0x10000 + len(img)] = img
c = CPU(); c.load(0x8C000000, ram)
ok = True
def check(name, got, exp):
    global ok
    g = got == exp; ok &= g
    print('OK ' if g else 'BAD', name, got if g else '%r != %r' % (got, exp))
rd = lambda a: struct.unpack_from('<I', img, a - 0x8C010000)[0]
check('pools', [rd(p) for p in m.SNAP_POOLS + (m.CMP_POOL,)], [L['KSNAP']] * 5 + [L['KCMP']])
KM = L['KMAP']
c.call(L['KSNAP'])
check('KSB = KMAP', bytes(c.read(L['KSB'], 32)), bytes(c.read(KM, 32)))
check('nothing changed -> 0', c.call(L['KCMP']), 0)
c.wb(KM + 3, 0x1A)
check('P1 key changed -> 1', c.call(L['KCMP']), 1)
c.call(L['KSNAP']); check('after snapshot -> 0', c.call(L['KCMP']), 0)
c.wb(KM + 16 + 14, 0x33)
check('P2 key changed -> 1', c.call(L['KCMP']), 1)
c.call(L['KSNAP'])
c.wb(0x8CE569A4 + 5, c.rb(0x8CE569A4 + 5) ^ 1)
check('pad config changed -> 1 (original)', c.call(L['KCMP']), 1)
print('ALL OK' if ok else 'FAIL')
