"""v25: training pause with BUTTON CONFIG. - items, cursor, selection, config enter/exit, drawing."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4sim import CPU
import make_patch_v3 as base
import make_patch_v25 as mp
ram0 = bytearray(open(os.path.join(HERE, 'dumps', 'tpause0_ram.bin'), 'rb').read())
orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
import pickle
CACHE = os.path.join(HERE, 'dumps', 'sim_v25_cache.pkl')
if os.path.exists(CACHE) and os.path.getmtime(CACHE) > max(os.path.getmtime(os.path.join(HERE, f)) for f in ('v25_src.py', 'make_patch_v25.py')):
    new, L, v4b = pickle.load(open(CACHE, 'rb'))
else:
    new, L = mp.build(orig)
    v4b, _ = __import__('make_patch_v4').build(orig)   # v4 = original training pause + v3/v4 pause code
    pickle.dump((new, L, v4b), open(CACHE, 'wb'))
ramN = bytearray(ram0); ramO = bytearray(ram0)
for i in range(len(orig)):
    ramN[0x10000 + i] = new[i]; ramO[0x10000 + i] = v4b[i]
MODE, CUR, A04, FLAGS, CUR0, X7C = 0x8CE569F4, 0x8CE56926, 0x8CE56A04, 0x8CE568A8, 0x8CE5689D, 0x8CE1787C
MENU = 0x8C0F0000
FAILS = 0
def check(c, m):
    global FAILS
    if not c: FAILS += 1; print('FAIL', m)
def mk(ram):
    c = CPU(); c.load(0x8C000000, ram); c.log = []
    def creator(c):
        sp = c.R[15]
        c.log.append(('item', c.R[4], c.R[5], c.R[6], c.R[7], c.r32(sp) & 0xFF, c.r32(sp + 4) & 0xFFFF, c.r32(sp + 8) & 0xFFFF))
        c.R[0] = 0
    c.stubs[0x8CB55C4C] = creator
    for a, n in ((0x8CB1367A, 'snd_ok'), (0x8CB208B4, 'b4'), (0x8CB653A8, 'win'), (0x8CB2670C, 'objs'),
                 (0x8CB3635E, 'cell'), (0x8CB27C60, 'cfgcopy'), (0x8CB20E6C, 'e6c'), (0x8CB228DC, 'pre')):
        c.stubs[a] = (lambda n: lambda c: c.log.append(n))(n)
    c.stubs[0x8CD62AE0] = lambda c: c.log.append(('px', c.R[4], c.R[5], c.R[6], c.cstr(c.R[7], 0)))
    c.wb(MODE, 3)
    for i in range(16): c.wb(MENU + i, 0)
    return c


import collections
for ram,name in ((ramO,'O'),(ramN,'N')):
    c = mk(ram); c.wb(MENU + 10, 2); c.wb(MENU + 9, 2); c.wb(CUR, 0); c.wb(0x8CE56A32, 1); c.wb(0x8CE568AE, 0)
    c.stubs[0x8CB208EE] = lambda c: c.R.__setitem__(0, 1)
    cnt=collections.Counter(); st=c.step
    def step(pc,d,st=st):
        cnt[pc]+=1
        if pc==0x8CD604C0 and cnt[pc]==1: print('enter 604C0 PR', hex(c.PR), [hex(x) for x in c.R[4:8]], flush=True)
        return st(pc,d)
    c.step=step
    try: c.call(0x8CB22A60, r4=MENU, maxsteps=20000)
    except AssertionError as e: print(name,'runaway', [hex(p) for p,_ in cnt.most_common(8)], flush=True)
    else: print(name,'ok', flush=True)
