import sys, os, struct, io, contextlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4sim import CPU
import make_patch_v44 as m
orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
with contextlib.redirect_stdout(io.StringIO()):
    img, L = m.build(orig)
assert img == open(os.path.join(HERE, 'files', '1ST_READ_patched_v44.BIN'), 'rb').read()
ram = bytearray(open(os.path.join(HERE, 'dumps', 'opt0_ram.bin'), 'rb').read()); ram[0x10000:0x10000 + len(img)] = img
c = CPU(); c.load(0x8C000000, ram)
c.write = lambda a, b: [c.wb(a + i, x) for i, x in enumerate(b)]
ok = True
def check(name, got, exp):
    global ok
    g = got == exp; ok &= g
    print('OK ' if g else 'BAD', name, got if g else '%r != %r' % (got, exp))
rd = lambda a: struct.unpack_from('<I', img, a - 0x8C010000)[0]
check('pools', (rd(0x8CB47564), rd(0x8CB148E0), rd(0x8CB153D4)), (L['KSAVE'], L['KLOAD'], L['KLOAD']))
KM = L['KMAP']
default = bytes(c.read(KM, 32))
print('    default KMAP', default.hex())
# --- save: real checksum fn runs on the block, r12 = data buffer
DATA = 0x8C700000
c.write(DATA, bytes(0x380))
custom = bytes(range(0x10, 0x30))
c.write(KM, custom)
blk = 0x8CE18110 + 0x200 * c.rb(0x8CE56A1D)
c.call(L['KSAVE'], r4=blk, r12=DATA)
check('r12 kept', c.R[12], DATA)
csum = struct.unpack_from('<I', bytes(c.read(blk + 0x1FC, 4)))[0]
c.write(blk + 0x1FC, b'\0\0\0\0'); c.call(0x8CB28A30, r4=blk)
check('checksum still written', struct.unpack_from('<I', bytes(c.read(blk + 0x1FC, 4)))[0], csum)
check('data+0x200 magic', bytes(c.read(DATA + 0x200, 4)), b'KBD1')
check('data+0x204 KMAP', bytes(c.read(DATA + 0x204, 32)), custom)
check('block area untouched', bytes(c.read(DATA, 0x200)) == bytes(0x200), True)
# --- load: file buffer
BUF = 0x8C780000
c.w32(0x8CE6ACA8, BUF)
def load(verify_ret, tail):
    c.write(BUF, bytes(0x600)); c.write(BUF + 0x480, tail)
    c.write(KM, default)
    c.stubs[0x8CB28A4A] = lambda c: c.R.__setitem__(0, verify_ret)
    r = c.call(L['KLOAD'], r4=blk)
    return r, bytes(c.read(KM, 32))
check('load ok + magic', load(0, b'KBD1' + custom), (0, custom))
check('load ok, old save (zeros)', load(0, b''), (0, default))
check('load bad checksum', load(1, b'KBD1' + custom), (1, default))
check('load wrong magic', load(0, b'KBD0' + custom), (0, default))
print('ALL OK' if ok else 'FAIL')
