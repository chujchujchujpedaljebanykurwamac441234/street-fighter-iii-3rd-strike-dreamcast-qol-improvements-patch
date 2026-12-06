"""v37: hold START 50 frames on character select -> pause BUTTON CONFIG; START press leaves; state restored."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
from sh4sim import CPU
FAILS = 0
def check(c, m):
    global FAILS
    if not c: FAILS += 1; print('FAIL', m)
img = open(os.path.join(HERE, 'files', '1ST_READ_patched_v37.BIN'), 'rb').read()
r = bytearray(open(os.path.join(HERE, 'dumps', 'csel0_ram.bin'), 'rb').read()); r[0x10000:0x10000 + len(img)] = img
c = CPU(); c.load(0x8C000000, r)
SELW = c.r32(0x8CB19E54); print('SELW %08X' % SELW)
c.orig = 0
def orig(c): c.orig += 1; c.R[0] = 0
c.stubs[0x8CB30128] = orig
for a in (0x8CB1367A, 0x8CB1367E, 0x8CB13676): c.stubs[a] = lambda c: None
MENU, PT = 0x8CE17868, 0x8CE1787C
before = (c.rb(MENU + 9), c.rb(MENU + 10), c.rb(PT + 10), c.rb(PT + 16), c.rb(0x8CE5689D), c.rb(0x8CE56A32))
def frame(held, prev):
    c.w16(0x8CE4FDF8, held); c.w16(0x8CE4FDFA, prev)
    return c.call(SELW)
for f in range(49): frame(0x400, 0x400)
check(c.orig == 49 and c.rb(0x8CB93F38) == 0, 'opened early %d' % c.orig)
frame(0x400, 0x400)
print('after 50: active', c.rb(0x8CB93F38), 'menu @9/@10', c.rb(MENU + 9), c.rb(MENU + 10), 'A32', c.rb(0x8CE56A32), 'A8', c.read(0x8CE568A8, 4).hex())
check(c.rb(0x8CB93F38) == 1 and c.rb(MENU + 9) == 2 and c.rb(0x8CE56A32) == 1, 'enter')
n0 = c.orig
for f in range(10): frame(0x400, 0x400)          # config running, START still held (no edge)
print('config state @10', c.rb(MENU + 10), 'menu @9', c.rb(MENU + 9))
check(c.rb(0x8CB93F38) == 1 and c.orig == n0, 'config should stay open while START held')
for f in range(3): frame(0, 0)
frame(0x400, 0)                                  # START press -> exit
print('after exit: active', c.rb(0x8CB93F38), 'menu @9/@10', c.rb(MENU + 9), c.rb(MENU + 10), 'A32', c.rb(0x8CE56A32), 'A8', c.read(0x8CE568A8, 4).hex())
check(c.rb(0x8CB93F38) == 0, 'exit')
after = (c.rb(MENU + 9), c.rb(MENU + 10), c.rb(PT + 10), c.rb(PT + 16), c.rb(0x8CE5689D), c.rb(0x8CE56A32))
print('before', before, 'after', after); check(before == after, 'restore')
check(c.read(0x8CE568A8, 4) == b'\1\1\1\1', 'cleanup groups')
for f in range(3): frame(0x400, 0x400)
check(c.read(0x8CE568A8, 4) == b'\0\0\0\0', 'groups reset %s' % c.read(0x8CE568A8, 4).hex())
n1 = c.orig
for f in range(80): frame(0x400, 0x400)          # still held -> no reopen
check(c.rb(0x8CB93F38) == 0 and c.orig == n1 + 80, 'reopen while held')
frame(0, 0x400)
for f in range(50): frame(0x400, 0x400)
check(c.rb(0x8CB93F38) == 1, 'reopen after release')
# arcade: never opens
c2 = CPU(); c2.load(0x8C000000, r); c2.stubs.update(c.stubs); c2.orig = 0; c2.wb(0x8CE569F4, 0)
for f in range(60): c2.w16(0x8CE4FDF8, 0x400); c2.call(SELW)
check(c2.rb(0x8CB93F38) == 0, 'arcade')
print('FAILS', FAILS)
