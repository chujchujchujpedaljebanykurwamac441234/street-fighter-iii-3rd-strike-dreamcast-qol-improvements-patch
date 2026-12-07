"""
Street Fighter III 3rd Strike (DC prototype T1213N) - v42 = v40 + USB keyboard (via Brook SD2 = real DC keyboard)
as a hitbox-style controller with a FIXED default layout (custom assignment = v43, VMU save = v44).

Ninja polls a keyboard every frame but pdExec ignores it (function 0x40 -> "(no device)"). The Maple reply
frame is reachable from the per-port status record 0x8CF1E9BC + 24*port (port 0 = A, 6 = B):
byte 4 = reply code (8 = data), long @8 = uncached frame ptr; frame: header, function (0x40000000 for keyboard),
then modifiers, LEDs, 6 HID key codes (frame + 8 .. + 15).

Hook: pool 0x8CB11CAC (v6: pad builder tail -> TAIL, used by the vblank callback and by v6 W_TOP) -> KTAIL:
per player, if a keyboard sits in the port: game word |= keys via KTAB (HID code -> game bit number),
SOCD clean (left+right = neutral, up+down = up), device type 0x8CE4FDAC[p] = 2 (pad); then jmp TAIL.
Game word bits: 1 U, 2 D, 4 L, 8 R, 0x10 X, 0x20 Y, 0x40 L, 0x80 A, 0x100 B, 0x200 R, 0x400 Start.
Default layout: A/S/D = left/down/right, W + Space = up, arrows = directions,
U I O = slots X Y L, J K L = slots A B R, Enter (+ keypad Enter) = Start, Esc = slot B (menu back).
Code in the dead lib fn gap 0x8CC4DD90..0x8CC4E03C (fn 0x8CC4DD5A has no refs).
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v40 as v40

VERSION = 42
BASE = base.BASE
ORG, END = 0x8CC4DD90, 0x8CC4E03C
DEAD_LO = 0x8CC4DD5A
POOL = 0x8CB11CAC

# HID usage code -> game bit number (1-based); KTAB = 16-bit masks
U, D, L, R, SX, SY, SL, SA, SB, SR, ST = range(1, 12)
KEYMAP = {0x04: L, 0x16: D, 0x07: R, 0x1A: U, 0x2C: U,            # A S D W Space
          0x50: L, 0x51: D, 0x4F: R, 0x52: U,                      # arrows
          0x18: SX, 0x0C: SY, 0x12: SL, 0x0D: SA, 0x0E: SB, 0x0F: SR,  # U I O J K L
          0x28: ST, 0x58: ST, 0x29: SB}                           # Enter, keypad Enter, Esc
NKEY = 0x60

SRC = r'''
KTAIL:
    mov.l K_STAT,r4
    bsr KBD
    mov #0,r5
    or r0,r13
    mov.l K_STAT,r4
    mov.w K_144,r1
    add r1,r4
    bsr KBD
    mov #1,r5
    or r0,r14
    mov.l K_TAIL,r0
    jmp @r0
    nop
; KBD(r4 status record, r5 player) -> r0 game bits (0 if no keyboard); uses r0-r7
KBD:
    mov #0,r7
    mov.b @(4,r4),r0
    cmp/eq #8,r0
    bf k_out
    mov.l @(8,r4),r6
    tst r6,r6
    bt k_out
    mov.l @(4,r6),r0
    mov.l K_KFN,r1
    cmp/eq r1,r0
    bf k_out
    mov.l K_FDAC,r1
    add r5,r1
    mov #2,r0
    mov.b r0,@r1
    add #10,r6
    mov #6,r3
    mov.l K_TAB,r2
k_lp:
    mov.b @r6+,r0
    extu.b r0,r0
    mov #0x60,r1
    cmp/hs r1,r0
    bt k_nx
    add r0,r0
    mov.w @(r0,r2),r0
    or r0,r7
k_nx:
    dt r3
    bf k_lp
    mov r7,r0
    and #12,r0
    cmp/eq #12,r0
    bf k_ud
    mov #-13,r1
    and r1,r7
k_ud:
    mov r7,r0
    and #3,r0
    cmp/eq #3,r0
    bf k_out
    mov #-3,r1
    and r1,r7
k_out:
    rts
    mov r7,r0
K_144:  .word 144           ; status record = 24 bytes per Ninja port (0x8CD68B78: port*24), port B = 6
    .align 4
K_STAT: .long 0x8CF1E9BC
K_KFN:  .long 0x40000000
K_FDAC: .long 0x8CE4FDAC
K_TAB:  .long KTAB
K_TAIL: .long 0
KTAB:
'''

def build(o):
    o, labels = v40.build(o)
    prev = o
    o = bytearray(o)
    orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
    tail = struct.unpack_from('<I', o, POOL - BASE)[0]
    assert tail == labels['TAIL'] and 0x8CC3427C <= tail < 0x8CC34642, hex(tail)   # v6 TAIL
    blobs, l = assemble({ORG: SRC})
    blob = bytearray(blobs[ORG])
    assert ORG + len(blob) == l['KTAB']
    struct.pack_into('<I', blob, l['K_TAIL'] - ORG, tail)
    tab = bytearray(2 * NKEY)
    for k, v in KEYMAP.items(): struct.pack_into('<H', tab, 2 * k, 1 << (v - 1))
    blob += tab
    assert ORG + len(blob) <= END, hex(ORG + len(blob))
    assert o[ORG - BASE:END - BASE] == orig[ORG - BASE:END - BASE], 'space used'
    o[ORG - BASE:ORG - BASE + len(blob)] = blob
    struct.pack_into('<I', o, POOL - BASE, l['KTAIL'])
    check_refs(prev, o, set(POOL - BASE + k for k in range(4)))
    labels.update(l)
    print('KTAIL %08X KTAB %08X end %08X (limit %08X)' % (l['KTAIL'], l['KTAB'], ORG + len(blob), END))
    return bytes(o), labels

def check_refs(prev, new, ok):
    ch = set(i for i in range(len(prev)) if new[i] != prev[i])
    bad = []
    for i in range(0, len(prev) - 1, 2):
        if i in ch or i + 1 in ch: continue
        if DEAD_LO <= BASE + i < END: continue
        op = struct.unpack_from('<H', prev, i)[0]; a = BASE + i; t = None
        if op >> 12 == 0xD or op >> 8 == 0xC7: t = (a & ~3) + 4 + (op & 0xFF) * 4; n = 4
        elif op >> 12 == 0x9: t = a + 4 + (op & 0xFF) * 2; n = 2
        elif op >> 12 in (0xA, 0xB):
            dd = op & 0xFFF; dd -= 0x1000 if dd & 0x800 else 0; t = a + 4 + dd * 2; n = 2
        elif op & 0xFF00 in (0x8900, 0x8B00, 0x8D00, 0x8F00):
            dd = op & 0xFF; dd -= 0x100 if dd & 0x80 else 0; t = a + 4 + dd * 2; n = 2
        if t is None: continue
        hit = set(t - BASE + k for k in range(n)) & ch
        if hit and not hit <= ok: bad.append('%08X -> %08X' % (a, t))
    for i in range(0, len(prev) - 3, 4):
        if i in ch: continue
        v = struct.unpack_from('<I', prev, i)[0]
        if BASE <= v < BASE + len(prev) and (v - BASE) in ch and (v - BASE) not in ok:
            bad.append('ptr %08X -> %08X' % (BASE + i, v))
    assert not bad, 'overwrites bytes used by live code: ' + ', '.join(bad[:20])

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
