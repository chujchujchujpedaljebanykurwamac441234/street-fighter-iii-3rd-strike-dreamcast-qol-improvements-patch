"""Read the v5 lag log from a Deecy save state (or a raw 16 MB RAM dump).
usage: python lag_report.py save_0.sav [frames_before] [frames_after]"""
import sys, struct, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from v5_src import TAGS, HDR, BUF

def lz4_block(src):
    dst = bytearray(); i = 0; n = len(src)
    while i < n:
        t = src[i]; i += 1
        l = t >> 4
        if l == 15:
            while True:
                b = src[i]; i += 1; l += b
                if b != 255: break
        dst += src[i:i + l]; i += l
        if i >= n: break
        off = src[i] | (src[i + 1] << 8); i += 2
        m = t & 15
        if m == 15:
            while True:
                b = src[i]; i += 1; m += b
                if b != 255: break
        m += 4
        s = len(dst) - off
        if off >= m: dst += dst[s:s + m]
        else:
            for k in range(m): dst.append(dst[s + k])
    return bytes(dst)

def load(path):
    d = open(path, 'rb').read()
    if d[:8] == b'DEECYSAV':
        ver, usize, csize = struct.unpack('<III', d[8:20])
        d = lz4_block(d[20:20 + csize])
    code = bytes.fromhex('e62f01e3d62fc62f')     # vblank callback 0x8CB11A3C (never patched)
    i = d.find(b'LAGLOG05')
    while i >= 0:
        base = i - (HDR - 0x8C000000)
        o = base + 0x8CB11A3C - 0x8C000000
        if 0 <= o and d[o:o + 8] == code: return d, base
        i = d.find(b'LAGLOG05', i + 1)
    raise SystemExit('log header not found (logger not running?)')

def main():
    path = sys.argv[1]
    before = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    after = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    d, base = load(path)
    ram = lambda a, n: d[base + a - 0x8C000000: base + a - 0x8C000000 + n]
    idx, trig = struct.unpack('<II', ram(HDR + 8, 8))
    buf = ram(BUF, 0x8000)
    ents = []
    for k in range(4096):                       # oldest first
        o = (idx + 8 * k) & 0x7FF8
        tag, _, spg, fc, val = struct.unpack('<BBHHH', buf[o:o + 8])
        ents.append((o, tag, spg, fc, val))
    print('write offset %04X, last trigger offset %04X' % (idx, trig))
    presses = [e for e in ents if e[1] == 3]
    print('presses in log: %d' % len(presses))
    if not presses: return
    p = presses[-1]
    pf = p[3]
    print('analysing last press: vblank counter %d, value %04X' % (pf, p[4]))
    for o, tag, spg, fc, val in ents:
        if tag == 0 or tag not in TAGS: continue
        if pf - before <= fc <= pf + after:
            print('%04X  fc %5d  line %3d %s  %-11s %04X' % (o, fc, spg & 0x3FF,
                  'V' if spg & 0x2000 else ' ', TAGS[tag], val))

if __name__ == '__main__':
    main()
