"""v29: GAME OPTION without HANDICAP(VS): object creation + cursor skip (dumps/opt0_ram.bin)."""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
from sh4sim import CPU
ram0 = open(os.path.join(HERE, 'dumps', 'opt0_ram.bin'), 'rb').read()
FAILS = 0
def check(c, m):
    global FAILS
    if not c: FAILS += 1; print('FAIL', m)
def mk(name):
    img = open(os.path.join(HERE, 'files', name), 'rb').read()
    r = bytearray(ram0); r[0x10000:0x10000 + len(img)] = img
    c = CPU(); c.load(0x8C000000, r); c.log = []
    for a in (0x8CB38170, 0x8CB208B4, 0x8CB62E2C, 0x8CB13676, 0x8CB1367E, 0x8CB1367A):
        c.stubs[a] = lambda c: None
    c.stubs[0x8CB64238] = lambda c: c.log.append(('L', c.R[5], c.r32(c.R[15] + 8)))
    c.stubs[0x8CB64A74] = lambda c: c.log.append(('V', c.R[4], c.r32(c.R[15]), c.r32(c.R[15] + 8)))
    return c
for name in ('1ST_READ.BIN', '1ST_READ_patched_v29.BIN'):
    c = mk(name); T = 0x8CE17868
    c.wb(T + 10, 0); c.call(0x8CB1E6C0, r4=T)
    print(name, c.log, 'cnt', c.rb(0x8CE56935))
    if 'v29' in name:
        check([x[1] for x in c.log if x[0] == 'L'] == [80, 81, 82, 83, 84, 86, 87, 88, 89], 'labels')
        check([(x[1], x[3]) for x in c.log if x[0] == 'V'] == [(90, 1), (91, 2), (92, 3), (93, 4), (94, 5), (96, 6), (97, 7)], 'values')
        check(c.rb(0x8CE56935) == 9, 'counter')
        lay = [struct.unpack('<hh', c.read(0x8CCBC910 + 4 * i, 4)) for i in range(23, 33)]
        print('layout', lay)
        check(lay[6:] == [(-88, 92), (-80, 76), (-72, 60), (-64, 44)], 'layout')
    # cursor walk
    seq = []
    pad = [0]
    c.stubs[0x8CB208EE] = lambda c: c.R.__setitem__(0, pad[0])
    c.wb(0x8CE56935, 0); c.wb(0x8CE56926, 0)
    for p in [2] * 10 + [1] * 10:
        pad[0] = p; c.call(0x8CB1E8D4, r4=0); seq.append(c.rb(0x8CE56926))
    print(' cursor down/up', seq)
    if 'v29' in name:
        check(seq == [1, 2, 3, 4, 6, 7, 8, 9, 0, 1, 0, 9, 8, 7, 6, 4, 3, 2, 1, 0], 'cursor')
print('FAILS', FAILS)
