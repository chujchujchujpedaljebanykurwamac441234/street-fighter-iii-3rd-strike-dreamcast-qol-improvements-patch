"""Read v11 resync counters + Kamui slot states from a Deecy save state (release v11 build)."""
import sys, struct
from lag_report import lz4_block
d = open(sys.argv[1], 'rb').read()
if d[:8] == b'DEECYSAV':
    ver, usize, csize = struct.unpack('<III', d[8:20]); d = lz4_block(d[20:20 + csize])
code = bytes.fromhex('e62f01e3d62fc62f')
i = d.find(code)
while i >= 0:
    base = i - (0x8CB11A3C - 0x8C000000)
    if base >= 0 and d[base + 0x8CD75012 - 0x8C000000: base + 0x8CD75012 - 0x8C000000 + 4] == bytes.fromhex('49d20b42'): break
    i = d.find(code, i + 1)
else: raise SystemExit('v11 RAM not found (other version running?)')
r32 = lambda a: struct.unpack('<I', d[base + a - 0x8C000000: base + a - 0x8C000000 + 4])[0]
print('RAM base in state %X' % base)
print('RESYNC %d  BLOCKS %d  THRESH %d' % (r32(0x8CC34388), r32(0x8CC3438C), r32(0x8CC34390)))
print('cur slot %d  slot states %s  busy %d  vblank counter %d' % (r32(0x8CF28A7C), [r32(0x8CF28A6C + 4 * k) for k in range(4)], r32(0x8CF28928), r32(0x8CE4FDF4) & 0xFFFF))
print('mode byte 0x8CE569F4 = %d' % d[base + 0x8CE569F4 - 0x8C000000])
