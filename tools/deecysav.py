"""Decompress a Deecy save state (DEECYSAV, LZ4 block). usage: python deecysav.py save_0.sav out.bin"""
import sys, struct
def lz4_block(src, usize):
    dst = bytearray(); i = 0; n = len(src)
    while i < n:
        t = src[i]; i += 1
        l = t >> 4
        if l == 15:
            while True:
                b = src[i]; i += 1; l += b
                if b != 255: break
        dst += src[i:i+l]; i += l
        if i >= n: break
        off = src[i] | (src[i+1] << 8); i += 2
        m = t & 15
        if m == 15:
            while True:
                b = src[i]; i += 1; m += b
                if b != 255: break
        m += 4
        s = len(dst) - off
        if off >= m: dst += dst[s:s+m]
        else:
            for k in range(m): dst.append(dst[s+k])
    return bytes(dst)
d = open(sys.argv[1], 'rb').read()
assert d[:8] == b'DEECYSAV'
ver, usize, csize = struct.unpack('<III', d[8:20])
out = lz4_block(d[20:20+csize], usize)
print('version', ver, 'usize', hex(usize), 'got', hex(len(out)))
open(sys.argv[2], 'wb').write(out)
