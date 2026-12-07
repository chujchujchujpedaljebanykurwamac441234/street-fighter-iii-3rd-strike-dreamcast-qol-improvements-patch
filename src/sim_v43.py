import sys, os, struct, io, contextlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4sim import CPU
import make_patch_v43 as m
orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
with contextlib.redirect_stdout(io.StringIO()):
    img, L = m.build(orig)
assert img == open(os.path.join(HERE, 'files', '1ST_READ_patched_v43.BIN'), 'rb').read()
ram0 = bytearray(open(os.path.join(HERE, 'dumps', 'csel0_ram.bin'), 'rb').read()); ram0[0x10000:0x10000 + len(img)] = img
ST, FR = 0x8CF1E9BC, 0x8CF00000
ok = True
def check(name, got, exp):
    global ok
    g = got == exp; ok &= g
    print('OK ' if g else 'BAD', name, got if g else '%r != %r' % (got, exp))
class Sim:
    def __init__(s):
        c = s.c = CPU(); c.load(0x8C000000, ram0)
        c.write = lambda a, b: [c.wb(a + i, x) for i, x in enumerate(b)]
        c.out = []
    def kb(s, port, keys, mods=0):
        c = s.c; st = ST + 144 * port; fr = FR + 0x40 * port
        if keys is None: c.write(st + 4, b'\x00'); return
        c.write(st + 4, b'\x08'); c.write(st + 8, struct.pack('<I', fr))
        c.write(fr, struct.pack('<II', 0x03230008, 0x40000000) + bytes([mods, 0] + (keys + [0] * 6)[:6]))
    def ktail(s, k0, k1, m0=0, m1=0):
        c = s.c; s.kb(0, k0, m0); s.kb(1, k1, m1); res = {}
        def tail(c):
            res['w'] = (c.R[13] & 0xFFFF, c.R[14] & 0xFFFF); c.R[13] = c.R[14] = 0; c.PR = c.RET
        c.stubs[0x8CC342EC] = tail
        c.call(L['KTAIL'], r13=0, r14=0)
        return res['w']
S = Sim(); c = S.c
H = dict(A=4, S=0x16, D=7, W=0x1A, SP=0x2C, U=0x18, I=0x0C, O=0x12, J=0x0D, K=0x0E, L=0x0F, EN=0x28, ESC=0x29,
         RT=0x4F, LT=0x50, DN=0x51, UP=0x52, BK=0x2A, Q=0x14)
k = lambda *a: [H[x] for x in a]
check('default S+D+U+J', S.ktail(k('S', 'D', 'U', 'J'), None), (0x8A | 0x10 | 0x80, 0))
check('A+D socd, SP+S', S.ktail(k('A', 'D', 'SP', 'S'), None), (1, 0))
check('arrows+enter (unassigned) P2', S.ktail(None, k('UP', 'RT', 'EN')), (0, 0x1489))
check('enter + real LK (J)', S.ktail(k('EN', 'J'), None), (0x480, 0))
check('esc', S.ktail(k('ESC'), None), (0x2100, 0))
check('esc + real MK (K)', S.ktail(k('ESC', 'K'), None), (0x100, 0))
check('W unassigned -> nothing', S.ktail(k('W'), None), (0, 0))
check('KF/KPL', c.read(L['KF'], 4).hex(), '01000100')
# assign PPP (row 9) to LSHIFT (0xE1) for port 0 directly, and HK row 5 -> Q
c.wb(L['KMAP'] + 9, 0xE1); c.wb(L['KMAP'] + 5, H['Q'])
check('LSHIFT = PPP', S.ktail([], None, m0=2), (0x70, 0))
check('L now unassigned, Q = HK', S.ktail(k('L', 'Q'), None), (0x200, 0))
c.wb(L['KMAP'] + 9, 0); c.wb(L['KMAP'] + 5, H['L'])
# swap condition -> KPL swapped
c.w16(0x8CE1782C + 72, 1); c.wb(0x8CE569F4, 4); c.wb(0x8CE56A1F, 1)
S.ktail(k('U'), None); check('KPL swapped', c.read(L['KF'], 4).hex(), '01000001')
c.w16(0x8CE1782C + 72, 0)
S.ktail(k('U'), None)
c.wb(0x8CE568AE, 1); S.ktail(None, k('U')); check('pause text kb P2', c.cstr(0x8CCB977C, 0), 'PRESS LK BUTTON')
c.wb(0x8CE568AE, 0); S.ktail(None, k('U')); check('pause text pad P1', c.cstr(0x8CCB977C, 0), 'PRESS A BUTTON')
check('2nd line intact', c.cstr(0x8CCB978C, 0), 'TO PAUSE MENU')
S.ktail(k('U'), None)
# MAPW
c.stubs[0x8CB25C4A] = lambda c: setattr(c, 'R', c.R) or c.R.__setitem__(0, 0x1234)
c.w16(0x8CE4FD9C, 0x0F95); c.w16(0x8CE4FDA0, 0x0011)
check('MAPW kb P1', c.call(L['MAPW'], r4=0), 0x795)
check('MAPW pad P2', c.call(L['MAPW'], r4=1), 0x1234)
c.w16(0x8CE4FD9C, 0x1489); check('MAPW strips enter A', c.call(L['MAPW'], r4=0), 0x409)
c.w16(0x8CE4FD9C, 0x2112); check('MAPW strips esc B', c.call(L['MAPW'], r4=0), 0x012)
c.w16(0x8CE4FD9C, 0x0590); check('MAPW real LK/MK kept', c.call(L['MAPW'], r4=0), 0x590)
# ---- BUTTON CONFIG: KWRAP with keyboard on P1, pad on P2
calls = []
c.stubs[0x8CB1ECE6] = lambda c: calls.append(('INPUT', c.R[4], c.R[5], c.read(0x8CE4FDF8, 8).hex(), c.read(0x8CE56A20, 8).hex()))
c.stubs[0x8CB13676] = lambda c: calls.append('sndmv')
c.stubs[0x8CB1367E] = lambda c: calls.append('sndch')
c.stubs[0x77770000] = lambda c: calls.append(('EXIT', c.R[4], c.R[5]))
txt = []
c.stubs[L['TXTPX']] = lambda c: txt.append((c.R[4], c.R[5], c.R[6], c.cstr(c.R[7], 0)))
fc = [1000]
def frame(keys, mods=0, gap=1):
    fc[0] += gap; c.w32(0x8CE4FDF4, fc[0])
    S.ktail(keys, None, m0=mods)
    c.write(0x8CE4FDF8, bytes.fromhex('1100220033004400')); c.write(0x8CE56A20, bytes.fromhex('5500660077008800'))
    del calls[:]; del txt[:]
    c.call(L['KWRAP'], r4=0x8CE17868, r5=0x77770000)
    assert c.read(0x8CE4FDF8, 8).hex() == '1100220033004400' and c.read(0x8CE56A20, 8).hex() == '5500660077008800'
    return list(calls)
cur = lambda: c.rb(0x8CE56926)
kmap = lambda: list(c.read(L['KMAP'], 15))
c.wb(0x8CE56926, 0)
r = frame(k('EN'), gap=50)               # entering with Enter held: gap -> no action
check('gap reset, INPUT called w/ P1 words zeroed', r, [('INPUT', 0x8CE17868, 0x77770000, '0000000033004400', '0000660000008800')])
check('draw 15 rows', len(txt), 15)
print('   ', txt[0], txt[11], txt[14])
frame([]); r = frame(k('DN')); check('down', (cur(), r[0]), (1, 'sndmv'))
frame([]); frame(k('UP')); frame([]); frame(k('UP')); check('up wraps', cur(), 14)
frame([]); r = frame(k('EN')); check('enter -> wait', c.rb(L['KV'] + 4), 1)
print('   ', txt[14])
frame([]); r = frame(k('EN')); check('enter while waiting: ignored, still waiting', (c.rb(L['KV'] + 4), kmap()[14]), (1, 7)); frame([])
r = frame(k('A')); check('RIGHT row gets A, LEFT row (had A) gets D (swap)', (kmap()[14], kmap()[13], c.rb(L['KV'] + 4)), (4, 7, 0))
frame([]); c.wb(0x8CE56926, 9); frame(k('EN')); frame([]); frame([], mods=0x20)
check('PPP = RSHIFT', kmap()[9], 0xE5)
frame([]); frame(k('BK')); check('backspace clears', kmap()[9], 0)
frame([]); frame(k('EN')); frame([]); frame(k('ESC')); check('esc cancels', (c.rb(L['KV'] + 4), kmap()[9]), (0, 0))
frame([]); r = frame(k('ESC'))
check('esc exits', (r, c.r16(0x8CE56A04), c.read(0x8CE56926, 2).hex()), ([('EXIT', 0x8CE17868, 0)], 0x100, '0808'))
print('    row texts:', [t[3] for t in txt][:3] if txt else 'none (exited)')
c.wb(0x8CE56926, 0); frame([], gap=1); print('   ', [t[3] for t in txt])
# KPDW / KTXT
print('ALL OK' if ok else 'FAIL')
def kname(code):
    c.write(0x8C00E000, bytes(16)); c.call(L['KNAME'], r4=code, r6=0x8C00E000); return c.cstr(0x8C00E000, 0)
got = [kname(x) for x in (0, 4, 0x1D, 0x1E, 0x26, 0x27, 0x28, 0x2C, 0x3A, 0x42, 0x45, 0x50, 0x59, 0x62, 0xE0, 0xE7, 0x46, 0x99)]
check('names', got, ['-', 'A', 'Z', '1', '9', '0', 'ENTER', 'SPACE', 'F1', 'F9', 'F12', 'LEFT', 'KP1', 'KP0', 'LCTRL', 'RWIN', '?', '?'])
print('ALL OK' if ok else 'FAIL')
