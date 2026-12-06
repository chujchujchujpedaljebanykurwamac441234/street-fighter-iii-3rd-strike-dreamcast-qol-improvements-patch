"""Simulate v3 pause BUTTON CONFIG (draw + input) on the pause RAM dump (Deecy save state)."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4sim import CPU
import make_patch_v3 as mp
ram = bytearray(open(os.path.join(HERE, 'dumps', 'pause_ram.bin'), 'rb').read())
orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
new, L = mp.build(orig)
for i in range(len(orig)):
    if orig[i] != new[i]: ram[0x10000 + i] = new[i]
CFG, CUR, PADS, DEVT, A04 = 0x8CE569B8, 0x8CE56926, 0x8CE4FDF8, 0x8CE4FDAC, 0x8CE56A04
FAILS = 0
def check(cond, msg):
    global FAILS
    if not cond: FAILS += 1; print('FAIL', msg)
c = CPU(); c.load(0x8C000000, ram)
draws = []
c.stubs[L['TXTPX']] = lambda c: draws.append(('px', c.R[4], c.R[5], c.R[6], c.cstr(c.R[7], 0)))
c.stubs[0x8CB3635E] = lambda c: draws.append(('cell', c.R[4], c.R[5], c.R[6], c.cstr(c.R[7], 0)))
c.stubs[0x8CB517D8] = lambda c: draws.append('kill')
log = []
c.stubs[0x8CB13676] = lambda c: log.append('snd_move')
c.stubs[0x8CB1367E] = lambda c: log.append('snd_change')
c.stubs[0x8CB20FCC] = lambda c: log.append(('exit', c.R[4], c.R[5], c.rb(CUR), c.rb(CUR + 1), c.r16(A04)))
rep = {0: 0, 1: 0}
def repstub(c): c.R[0] = rep[c.R[4]]
c.stubs[0x8CB208EE] = repstub
objs = [0x8CE6B4C0 + k * 0x680 for k in range(200)]
objs = [o for o in objs if c.rb(o) and c.r16(o + 8) == 10]

def screen(show=True):
    del draws[:]
    for o in objs:
        sp0 = 0x8C00F000
        c.call(0x8CB55B20, r4=o)
        check(c.R[15] == sp0, 'stack unbalanced for obj %08X' % o)
    if show:
        for d in sorted(draws, key=lambda d: (d[0], d[1] >= 200 if d[0] == 'px' else d[1] >= 20, d[2])):
            print('   ', d)
    return list(draws)

def frame(held=(0, 0), code=(0, 0)):
    for p in (0, 1):
        prev = c.r16(PADS + 4 * p)
        c.w16(PADS + 4 * p + 2, prev); c.w16(PADS + 4 * p, held[p]); rep[p] = code[p]
    c.call(L['INPUT'], r4=0x8C0F0000, r5=0x8CB20FCC)
def cfg(p): return [c.rb(CFG + 10 * p + i) for i in range(6)]

print('== initial screen (cursor %d/%d, cfg %s %s)' % (c.rb(CUR), c.rb(CUR+1), cfg(0), cfg(1)))
d = screen()
px = [x for x in d if x != 'kill' and x[0] == 'px']
check(len(px) == 22, 'expected 22 action rows, got %d' % len(px))
check(sorted(set(x[2] for x in px)) == [64 + 12 * r for r in range(11)], 'row y positions')
check(all(x[1] in (32, 224) for x in px), 'x positions')
check(sum(1 for x in px if x[3] == 21) == 2, 'two highlighted rows')
cells = [x for x in d if x != 'kill' and x[0] == 'cell']
check(len(cells) == 2 and all('PLAYER' in x[4] for x in cells), 'only headers drawn by original path: %r' % cells)
print('== P1 down x3, P2 up x1')
for i in range(3): frame(code=(2, 0))
frame(code=(0, 1))
check(c.rb(CUR) == 3 and c.rb(CUR + 1) == 10, 'cursor move/wrap %d %d' % (c.rb(CUR), c.rb(CUR+1)))
print('== P1 presses B (slot 4) on row 3 (L.KICK): B<->A swap')
frame(held=(0x100, 0)); frame()
check(cfg(0) == [0, 1, 2, 4, 3, 5], 'assign B=L.KICK -> %s' % cfg(0))
print('== P2 presses X on row 10 (KICK*3)')
frame(held=(0, 0x10)); frame()
check(cfg(1)[0] == 10, 'P2 X=KICK*3 %s' % cfg(1))
print('== P1 hold RIGHT 60 frames on row 3 -> clear')
for i in range(60): frame(held=(8, 0))
frame()
check(cfg(0) == [0, 1, 2, 4, 11, 5], 'clear %s' % cfg(0))
d = screen()
print('== START by P2')
del log[:]
frame(held=(0, 0x400))
ex = [x for x in log if isinstance(x, tuple)]
check(ex and ex[0][2] == 1 and ex[0][3] == 8 and ex[0][4] == 8 and ex[0][5] == 0x100, 'exit call %r' % ex)
print('== arcade stick for P1')
c.wb(DEVT, 1); c.w16(PADS, 0); c.w16(PADS+2, 0)
d = screen(False); print('   ', [x[4] for x in d if x != 'kill' and x[0]=='px' and x[1]==32][:6])
print('FAILS', FAILS)
