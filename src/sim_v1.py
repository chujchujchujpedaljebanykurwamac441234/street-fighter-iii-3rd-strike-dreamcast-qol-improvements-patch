"""Simulate v1 INPUT/TEXT on the real RAM dump of the BUTTON CONFIG screen (Deecy save state)."""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4sim import CPU
import make_patch_v1 as mp
ram = bytearray(open(os.path.join(HERE, 'dumps', 'bcfg_ram.bin'), 'rb').read())
orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
new, L = mp.build(orig)
for i in range(len(orig)):
    pass
diff = [i for i in range(len(orig)) if orig[i] != new[i]]
for i in diff: ram[0x10000 + i] = new[i]          # file offset -> RAM offset (load addr 0x8C010000)
CFG, CUR, PADS, DEVT, A04 = 0x8CE569B8, 0x8CE56926, 0x8CE4FDF8, 0x8CE4FDAC, 0x8CE56A04

def mk():
    c = CPU(); c.load(0x8C000000, ram); return c
cpu = mk()
log = []
cpu.stubs[0x8CB13676] = lambda c: log.append('snd_move')
cpu.stubs[0x8CB1367E] = lambda c: log.append('snd_change')
def exitstub(c):
    log.append(('exit', c.R[4], c.R[5], c.rb(CUR), c.rb(CUR + 1), c.r16(A04)))
cpu.stubs[0x8CB1EE2C] = exitstub
rep = {0: 0, 1: 0}
def repstub(c):
    c.R[0] = rep[c.R[4]]
cpu.stubs[0x8CB208EE] = repstub

objs = []
for k in range(200):
    o = 0x8CE6B4C0 + k * 0x680
    if cpu.rb(o) and cpu.r16(o + 8) == 23: objs.append(o)

def text_of(c, o):
    n = c.r16(o + 0x396); base = c.r16(o + 0x234)
    chars = {}
    for i in range(n):
        e = o + 0x398 + 8 * i
        chars[c.r16(e) // 8] = chr((c.r16(e + 6) - base) & 0xFF)
    return ''.join(chars.get(i, ' ') for i in range(max(chars) + 1)) if chars else ''

def screen(c):
    rows = {}
    for o in objs:
        c.call(0x8CB5A30E, r4=o)
        g = c.r16(o + 0x96); p = c.r16(o + 0x38E); row = c.rb(o + 4)
        rows.setdefault(p, []).append((row, g, text_of(c, o)))
    for p in (0, 1):
        print('  P%d:' % (p + 1), ' | '.join('%d:%s' % (r, t) for r, g, t in sorted(rows[p]) if t))
    return rows

def frame(c, held=(0, 0), code=(0, 0)):
    for p in (0, 1):
        prev = c.r16(PADS + 4 * p)
        c.w16(PADS + 4 * p + 2, prev); c.w16(PADS + 4 * p, held[p]); rep[p] = code[p]
    c.call(L['INPUT'], r4=0x8C0F0000)

def cfg(c, p): return [c.rb(CFG + 10 * p + i) for i in range(7)]

print('initial cfg', cfg(cpu, 0), cfg(cpu, 1))
r = screen(cpu)
# row/position check against layout table
for p in (0, 1):
    got = sorted(x[0] for x in r[p])
    print('  rows P%d' % (p + 1), got)
fails = 0
def check(cond, msg):
    global fails
    if not cond: fails += 1; print('FAIL', msg)

# cursor wrap
cpu.w8 = None
cpu.wb(CUR, 0); cpu.wb(CUR + 1, 0)
frame(cpu, code=(1, 2))         # P1 up, P2 down
check(cpu.rb(CUR) == 10 and cpu.rb(CUR + 1) == 1, 'cursor wrap %d %d' % (cpu.rb(CUR), cpu.rb(CUR + 1)))
frame(cpu, code=(2, 0))
check(cpu.rb(CUR) == 0, 'cursor wrap down')
# assign B (slot 4) to L.PUNCH row for P1
cpu.wb(CUR, 0)
frame(cpu, held=(0x100, 0), code=(0x100, 0))
check(cfg(cpu, 0)[:6] == [4, 1, 2, 3, 0, 5], 'swap %s' % cfg(cpu, 0))
frame(cpu)
# R (slot 5) on row 9 (PUNCH*3) for P2
cpu.wb(CUR + 1, 9)
frame(cpu, held=(0, 0x200), code=(0, 0x200))
check(cfg(cpu, 1)[:6] == [0, 1, 2, 3, 4, 9], 'p2 assign %s' % cfg(cpu, 1))
frame(cpu)
# L (slot 2) also to row 9 -> row 9 had R, R gets L's old action 2 (H.PUNCH)
frame(cpu, held=(0, 0x40), code=(0, 0x40))
check(cfg(cpu, 1)[:6] == [0, 1, 9, 3, 4, 2], 'p2 swap %s' % cfg(cpu, 1))
frame(cpu)
screen(cpu)
# hold RIGHT 59 frames: nothing; 60th clears row 0 of P1 (B)
cpu.wb(CUR, 0)
for i in range(59): frame(cpu, held=(8, 0))
check(cfg(cpu, 0)[4] == 0, 'cleared too early')
frame(cpu, held=(8, 0))
check(cfg(cpu, 0)[:6] == [4, 1, 2, 3, 11, 5], 'clear %s' % cfg(cpu, 0))
log.clear()
for i in range(300): frame(cpu, held=(8, 0))
check('snd_change' not in log, 'repeat clear')
frame(cpu)
screen(cpu)
# vibrate byte untouched
check(cfg(cpu, 0)[6] == 0 and cfg(cpu, 1)[6] == 0, 'vibrate changed')
# stick letters
cpu.wb(DEVT + 1, 1)
print('stick P2:'); screen(cpu)
cpu.wb(DEVT + 1, 2)
# START exits
log.clear()
cpu.wb(CUR, 3); cpu.wb(CUR + 1, 10)
frame(cpu, held=(0, 0x400), code=(0, 0x400))
print(log)
check(log and log[0][0] == 'exit' and log[0][2] == 1 and log[0][3] == 8 and log[0][4] == 8 and log[0][5] == 0x100, 'exit')
# random fuzz: cfg stays a valid mapping
import random
random.seed(1)
for n in range(3000):
    p = random.randint(0, 1)
    bits = random.choice([0, 1, 2, 8, 0x10, 0x20, 0x40, 0x80, 0x100, 0x200, 0x30])
    held = [0, 0]; held[p] = bits
    frame(cpu, held=tuple(held), code=tuple(h if h != 8 else 0 for h in held))
    for q in (0, 1):
        cv = cfg(cpu, q)
        check(all(0 <= v <= 11 for v in cv[:6]) and 0 <= cpu.rb(CUR + q) <= 10, 'fuzz %s' % cv)
print('steps', cpu.steps, 'FAILS', fails)
