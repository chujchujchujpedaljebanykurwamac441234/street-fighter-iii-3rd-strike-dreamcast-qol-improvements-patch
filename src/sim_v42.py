import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
from sh4sim import CPU
img = open(os.path.join(HERE, 'files', '1ST_READ_patched_v42.BIN'), 'rb').read()
ram = bytearray(open(os.path.join(HERE, 'dumps', 'csel0_ram.bin'), 'rb').read()); ram[0x10000:0x10000 + len(img)] = img
KTAIL = struct.unpack_from('<I', img, 0x8CB11CAC - 0x8C010000)[0]
TAIL = 0x8CC342EC
ST, FR = 0x8CF1E9BC, 0x8CF00000
def run(p1, p2, mods=0):
    c = CPU(); c.load(0x8C000000, ram)
    c.write = lambda a, b: [c.wb(a + i, x) for i, x in enumerate(b)]
    for p, keys in ((0, p1), (1, p2)):
        st = ST + 144 * p; fr = FR + 0x40 * p
        if keys is None:
            c.write(st + 4, b'\x00'); continue
        c.write(st + 4, b'\x08'); c.write(st + 8, struct.pack('<I', fr))
        c.write(fr, struct.pack('<II', 0x03230008, 0x40000000) + bytes([mods, 0] + (keys + [0] * 6)[:6]))
    c.write(0x8CE4FDAC, b'\x00\x00'); res = {}
    def stop(c): res['w'] = (c.R[13] & 0xFFFF, c.R[14] & 0xFFFF); c.R[15] = c.R[15]; c.stop = True
    def tail(c):
        res['w'] = (c.R[13] & 0xFFFF, c.R[14] & 0xFFFF); c.R[13] = c.R[14] = 0; c.PR = c.RET
    c.stubs[TAIL] = tail
    c.call(KTAIL, r13=0, r14=0)
    return res['w'], c.read(0x8CE4FDAC, 2).hex()
H = dict(A=4, S=0x16, D=7, W=0x1A, SP=0x2C, U=0x18, I=0x0C, O=0x12, J=0x0D, K=0x0E, L=0x0F, EN=0x28, ESC=0x29,
         RT=0x4F, LT=0x50, DN=0x51, UPA=0x52)
tests = [([], None, (0, 0)), (['A'], None, (4, 0)), (['A', 'S'], None, (6, 0)), (['A', 'D'], None, (0, 0)),
         (['W', 'S'], None, (1, 0)), (['SP', 'D', 'U', 'I', 'O', 'J'], None, (0xF9, 0)),
         (['K', 'L', 'EN'], ['ESC', 'LT', 'DN'], (0x700, 0x106)), (None, ['UPA', 'RT'], (0, 9)),
         ([1] * 6, None, (0, 0))]
ok = True
for a, b, exp in tests:
    ka = None if a is None else [H[x] if isinstance(x, str) else x for x in a]
    kb = None if b is None else [H[x] for x in b]
    w, dt = run(ka, kb)
    good = w == exp; ok &= good
    print('OK ' if good else 'BAD', a, b, '-> %03X %03X' % w, 'devtype', dt)
print('ALL OK' if ok else 'FAIL')
