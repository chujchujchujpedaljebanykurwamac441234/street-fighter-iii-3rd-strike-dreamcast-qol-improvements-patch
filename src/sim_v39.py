"""v39 sim: the real select input 0x8CB3155A on the character-select RAM dump (P2 remapped 03 04 02 00 01 05)."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4sim import CPU
import make_patch_v39 as v39
import make_patch_v37 as v37

orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
ram = open(os.path.join(HERE, 'dumps', 'csel0_ram.bin'), 'rb').read()
img39, _ = v39.build(orig)
img37, _ = v37.build(orig)
CODE_END = v39.BASE + 0xCC0000          # code/rodata; above it the dump's RAM is used

def run(img, player, press, prev=0, state=0):
    c = CPU()
    c.load(v39.BASE, img[:CODE_END - v39.BASE])
    c.load(0x8C000000, ram)
    pad = 0x8CE4FD9C + 4 * player
    c.w16(pad, press); c.w16(pad + 2, prev)
    c.wb(0x8CE565A2 + player, state)
    r = c.call(0x8CB3155A, r4=player)
    return r & 0xFFFF, c.r16(0x8CE5834E + 2 * player), c.rb(0x8CE565A2 + player)

# P1 (identity config): unchanged behaviour
for b in (0x20, 0x80, 0x200):
    assert run(img39, 0, b)[0] == run(img37, 0, b)[0] == b, (hex(b), run(img39, 0, b))
assert run(img39, 0, 0x10)[1:] == run(img37, 0, 0x10)[1:] == (0x10, 1)      # LP: combo window
# directions untouched
for d in (1, 2, 4, 8, 9, 6):
    assert run(img39, 0, d)[0] == run(img37, 0, d)[0], d
# P2: X (slot 0) -> action 3 = LK 0x80 (immediate), A (slot 3) -> LP (window), Y (slot 1) -> MK (window)
assert run(img37, 1, 0x10)[1:] == (0x10, 1)
assert run(img39, 1, 0x10)[0] == 0x80, hex(run(img39, 1, 0x10)[0])
assert run(img39, 1, 0x80)[1:] == (0x10, 1), run(img39, 1, 0x80)
assert run(img39, 1, 0x20)[1:] == (0x100, 1), run(img39, 1, 0x20)
assert run(img39, 1, 0x200)[0] == 0x200                                      # R (slot 5) -> HK
assert run(img39, 1, 0x40)[1:] == (0x40, 1)                                  # L (slot 2) -> HP
# held button (no new press) does nothing
assert run(img39, 1, 0x10, prev=0x10) == run(img37, 1, 0x10, prev=0x10)
print('all v39 sims passed')
