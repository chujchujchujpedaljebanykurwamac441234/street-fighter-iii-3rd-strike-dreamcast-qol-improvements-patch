"""v36: select timer (kind 105 handler 0x8CB6F460) never counts down; v35 unchanged otherwise."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
from sh4sim import CPU
def run(name, frames):
    img = open(os.path.join(HERE, 'files', name), 'rb').read()
    r = bytearray(open(os.path.join(HERE, 'dumps', 'csel0_ram.bin'), 'rb').read()); r[0x10000:0x10000 + len(img)] = img
    c = CPU(); c.load(0x8C000000, r)
    objs = [0x8CE6B4C0 + 0x680 * n for n in range(200) if c.rb(0x8CE6B4C0 + 0x680 * n) and c.r16(0x8CE6B4C0 + 0x680 * n + 8) == 105]
    assert objs, 'no timer object'
    c.stubs[0x8CB517D8] = lambda c: None
    for f in range(frames): c.call(0x8CB6F460, r4=objs[0])
    return c.rb(0x8CE5500B), c.r16(0x8CE5500E)
a = run('1ST_READ.BIN', 200); b = run('1ST_READ_patched_v36.BIN', 200)
print('orig after 200 frames: sec %02X frames %d' % a); print('v36  after 200 frames: sec %02X frames %d' % b)
r = open(os.path.join(HERE, 'dumps', 'csel0_ram.bin'), 'rb').read()
ok = b == (r[0xE5500B], r[0xE5500E] | r[0xE5500F] << 8) and a[0] != b[0]
print('FAILS', 0 if ok else 1)
