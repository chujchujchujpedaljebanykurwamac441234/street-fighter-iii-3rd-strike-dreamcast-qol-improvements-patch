"""v26: VERSUS handicap skipped - run the handicap/stage screen logic from the handicap save."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4sim import CPU
ram0 = bytearray(open(os.path.join(HERE, 'dumps', 'hcap_ram.bin'), 'rb').read())
orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
new = open(os.path.join(HERE, 'files', '1ST_READ_patched_v28.BIN'), 'rb').read()
def ram(img):
    r = bytearray(ram0); r[0x10000:0x10000 + len(img)] = img; return r
ST = 0x8CE5501A
FAILS = 0
def check(c, m):
    global FAILS
    if not c: FAILS += 1; print('FAIL', m)
def mk(img, pad=0):
    c = CPU(); c.load(0x8C000000, ram(img)); c.log = []
    for a, n in ((0x8CB1367A, 'snd_ok'), (0x8CB1367E, 'snd_mv'), (0x8CB13676, 'snd_cur'), (0x8CB208B4, 'b4'), (0x8CB26C3C, 'c3c'),
                 (0x8CB1BE40, 'be40')):
        c.stubs[a] = (lambda n: lambda c: c.log.append(n))(n)
    c.stubs[0x8CB208EE] = lambda c: c.R.__setitem__(0, pad)
    c.stubs[0x8CB653A8] = lambda c: c.log.append(('obj', c.R[4], c.R[5]))
    c.stubs[0x8CB6EAB4] = lambda c: c.log.append(('txt', c.R[4], c.R[5], c.R[6], c.R[7]))
    return c
for name, img in (('orig', orig), ('v26', new)):
    c = mk(img)
    c.wb(ST + 2, 0); c.wb(ST + 6, 0)
    for f in range(3):
        c.log = []; c.call(0x8CB32698)
        print(name, 'frame', f, 'ST', c.rb(ST + 2), c.rb(ST + 6), 'hcap', c.read(0x8CE569F8, 4).hex(), [x for x in c.log if x != 'be40'])
    if name == 'v26':
        check((c.rb(ST + 2), c.rb(ST + 6)) == (2, 1), 'auto confirm')
        check(c.read(0x8CE569F8, 4) == ram0[0xE569F8:0xE569FC], 'handicap unchanged')
    else:
        check((c.rb(ST + 2), c.rb(ST + 6)) == (0, 0), 'orig waits')
    c = mk(img); c.wb(0x8CE55026, 7); c.call(0x8CB324A4)
    objs = [x[1] for x in c.log if x[0] == 'obj']
    print(name, 'objects', objs, 'texts', [x[1:] for x in c.log if x[0] == 'txt'])
    check(all((x in objs) == (name == 'orig') for x in (91, 92, 120, 121, 135, 136)) and 93 in objs and 122 in objs and 137 in objs, 'boxes %s' % name)
# stage select by 1P with A, then done
c = mk(new); c.wb(ST + 2, 2); c.wb(ST + 6, 1); c.w16(0x8CE56A04, 0)
c.stubs[0x8CB208EE] = lambda c: c.R.__setitem__(0, 0x80)
c.call(0x8CB32698)
print('stage A ->', c.rb(ST + 2), c.rb(ST + 6))
check(c.rb(ST + 2) == 3, 'stage confirm')
print('FAILS', FAILS)
