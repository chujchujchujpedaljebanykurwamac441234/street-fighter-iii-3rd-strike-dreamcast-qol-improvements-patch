"""usage: python ram_from_sav.py save.sav out_ram.bin  -> 16 MB main RAM (0x8C000000) from a Deecy state"""
import sys, struct
from lag_report import lz4_block
d = open(sys.argv[1], 'rb').read(); v, u, c = struct.unpack('<III', d[8:20]); d = lz4_block(d[20:20 + c])
i = d.find(bytes.fromhex('e62f01e3d62fc62f')); b = i - (0x8CB11A3C - 0x8C000000)
open(sys.argv[2], 'wb').write(d[b:b + 0x1000000]); print('ram base in state', hex(b))
