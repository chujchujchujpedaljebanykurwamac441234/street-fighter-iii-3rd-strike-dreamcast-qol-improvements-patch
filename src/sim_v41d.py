import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
from sh4sim import CPU
img = open(os.path.join(HERE, 'files', '1ST_READ_patched_v41 diag.BIN'), 'rb').read()
r = bytearray(open(os.path.join(HERE, 'dumps', 'csel0_ram.bin'), 'rb').read()); r[0x10000:0x10000 + len(img)] = img
c = CPU(); c.load(0x8C000000, r); c.out = []
DIAG = c.r32(0x8CB14564); print('DIAG %08X' % DIAG)
c.stubs[0x8CB19818] = lambda c: c.out.append('orig r4=%08X' % c.R[4])
c.stubs[0x8CB3635E] = lambda c: c.out.append('txt x%d y%d col%d "%s"' % (c.R[4], c.R[5], c.R[6], c.cstr(c.R[7], 0)))
c.call(DIAG, r4=0x8CE17890)
print('\n'.join(c.out))
for p in (0, 6):
    a = 0x8CF08A60 + 52 * p; raw = c.r32(a + 48)
    print(p, 'PDS', c.read(a, 52).hex(' '), '\n  raw %08X' % raw, c.read(raw, 12).hex(' ') if raw else '')
