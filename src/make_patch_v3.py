"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - BUTTON CONFIG remap, version 3.

v3 = v2 + the same remap on the BUTTON CONFIG screen reached from the PAUSE menu
(arcade) and from the TRAINING menu (both use screen 0x8CB20D6A / 0x8CB23xxx, items =
type-10 objects drawn by 0x8CB55B20, text via 0x8CB3635E on an 8 px cell grid).
- Both loops call INPUT(menu, exit) (v1 input, exit routine now a parameter):
  pause exit 0x8CB20FCC, training exit 0x8CB236DE, options exit 0x8CB1EE2C (INPUT_OPT).
- Items: type 2 (names, rows 0..5) draw action rows 0..5, type 5 (letters, rows 0..4)
  draw action rows 6..10, as "NAME    X Y" at x 32/224 px, y = 64 + 12*row px
  (TXTPX = copy of 0x8CB3635E taking pixels). VIBRATE / DEFAULT / EXIT not drawn.
- Old per-player input 0x8CB1ECE4..0x8CB1EE2C is dead after this -> INPUT; PDRAW/MKSTR at 0x8CB1380C.
"""
import struct, sys, shutil, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, HERE)
from sh4asm import assemble
import v1_src, v3_src

VERSION = 3
SRC_DIR = os.path.join(HERE, '..', 'Street Fighter III 3rd Strike')
TRACK_BASE = 45000                 # track03 starts at LBA 45000
F_LBA, F_SIZE = 542005, 14325600   # 1ST_READ.BIN
BASE = 0x8C010000

# --- EDC/ECC for MODE1/2352 sectors ---
def _tables():
    edc = []
    for i in range(256):
        e = i
        for _ in range(8): e = (e >> 1) ^ (0xD8018001 if e & 1 else 0)
        edc.append(e)
    f = [0] * 256; b = [0] * 256
    for i in range(256):
        j = (i << 1) ^ (0x11D if i & 0x80 else 0)
        f[i] = j & 0xFF; b[i ^ j & 0xFF] = i
    return edc, f, b
EDC_T, ECC_F, ECC_B = _tables()
def edc(data):
    e = 0
    for x in data: e = (e >> 8) ^ EDC_T[(e ^ x) & 0xFF]
    return e
def ecc_pq(sector, major, minor, mmult, minc, out_off):
    size = major * minor
    for m in range(major):
        index = (m >> 1) * mmult + (m & 1)
        a = b = 0
        for _ in range(minor):
            t = sector[0xC + index]
            index += minc
            if index >= size: index -= size
            a ^= t; b ^= t; a = ECC_F[a]
        a = ECC_B[ECC_F[a] ^ b]
        sector[out_off + m] = a
        sector[out_off + m + major] = a ^ b
def fix_mode1(sector):
    struct.pack_into('<I', sector, 0x810, edc(sector[0:0x810]))
    sector[0x814:0x81C] = bytes(8)
    ecc_pq(sector, 86, 24, 2, 86, 0x81C)
    ecc_pq(sector, 52, 43, 86, 88, 0x8C8)

REGIONS = [(0x8CB1380C, 0x8CB1393C), (0x8CB5A30E, 0x8CB5A374), (0x8CB5A3A4, 0x8CB5A3C8),
           (0x8CB1ECE4, 0x8CB1EE2C),     # old per-player config input (dead: all 3 callers redirected)
           (0x8CD62AE0, 0x8CD62C4A),     # rest of the dead library function holding MYLAY
           (0x8CB55B74, 0x8CB55B9E),     # pause item handler: stick-letter tweak (now inside PDRAW)
           (0x8CB20DFC, 0x8CB20E14),     # pause BUTTON CONFIG loop calls
           (0x8CB236B8, 0x8CB236D0)]     # training BUTTON CONFIG loop calls
FILL = [(0x8CB1380C, 0x8CB1393C), (0x8CB5A30E, 0x8CB5A374), (0x8CB5A3A4, 0x8CB5A3C8),
        (0x8CB1ECE4, 0x8CB1EE2C), (0x8CD62AE0, 0x8CD62C4A), (0x8CB55B74, 0x8CB55B9E),
        (0x8CB20DFC, 0x8CB20E14), (0x8CB236B8, 0x8CB236D0)]

def build(o):
    o = bytearray(o)
    def off(a): return a - BASE
    def put(a, data): o[off(a):off(a) + len(data)] = data
    def expect(a, hexs):
        h = bytes.fromhex(hexs.replace(' ', ''))
        assert o[off(a):off(a) + len(h)] == h, 'unexpected bytes at %08X' % a
    expect(0x8CB1380C, '224F F47F')
    expect(0x8CB1EC82, '2f b0 00 e4 00 e5 d0 b0 e3 64 2a b0 01 e4 01 e5 cb b0 e3 64')
    expect(0x8CB5A30E, '3b 90 e6 2f')
    expect(0x8CB5A3C8, '50 60')
    expect(0x8CCBCA44, '98 FF A4 00')
    expect(0x8CB1EE28, '0b 00')                                    # rts of old ECE4 input
    expect(0x8CB20DFE, '0b 42 00 e4'); expect(0x8CB20E0A, '0b 42 01 e4')   # jsr @r2 / mov #0|1,r4
    expect(0x8CB236BA, '0b 42 00 e4'); expect(0x8CB236C6, '0b 42 01 e4')
    expect(0x8CB55B74, 'e4 84'); expect(0x8CB55B9E, 'e4 84')     # mov.b @(4,r14),r0
    expect(0x8CB363BC, '08 4b')                                    # shll2 r11 in 0x8CB3635E
    expect(0x8CD62A9A, 'e6 2f d6 2f')
    expect(0x8CB5A24C, '44 ca cb 8c')
    expect(0x8CD62C48, 'f6 6e')                                    # last instr of the dead lib function
    blobs, labels = assemble({
        0x8CB1ECE4: v3_src.SRC_INPUT, 0x8CB13938 + 4: v1_src.SRC_TEXT_B,
        0x8CB5A30E: v1_src.SRC_TEXT_A, 0x8CB5A3A4: v1_src.SRC_TEXT_C,
        0x8CB1380C: v3_src.SRC_PDRAW, 0x8CD62AE0: v3_src.SRC_TXTPX,
        0x8CB55B74: v3_src.SRC_HOOK,
        0x8CB20DFC: v3_src.SRC_CALL('P'), 0x8CB236B8: v3_src.SRC_CALL('T')},
        extra_labels={'P_W96': 0x8CB5A37C, 'P_W38E': 0x8CB5A37A,
                      'EXIT_P': 0x8CB20FCC, 'AFTER_P': 0x8CB20E14,
                      'EXIT_T': 0x8CB236DE, 'AFTER_T': 0x8CB236D0})
    for lo, hi in FILL:
        put(lo, b'\x09\x00' * ((hi - lo) // 2))
    for org, data in blobs.items():
        end = org + len(data)
        assert any(lo <= org and end <= hi for lo, hi in REGIONS) or org == 0x8CB13938 + 4, \
            'blob %08X..%08X out of free space' % (org, end)
        put(org, data)
    assert labels['TAIL'] == 0x8CB13938 + 4
    # OPTION BUTTON CONFIG loop (state 3): call INPUT_OPT(menu)
    call = struct.pack('<HHHHH', 0xD002, 0x400B, 0x64E3, 0xA005, 0x0009) + struct.pack('<I', labels['INPUT_OPT']) \
        + struct.pack('<HHH', 0x0009, 0x0009, 0x0009)
    put(0x8CB1EC82, call)
    # own layout table for the OPTION screen (v2)
    MYLAY = 0x8CD62A9C
    lay = bytearray(o[off(0x8CCBCA44):off(0x8CCBCA44) + 17 * 4])
    for row in range(11):
        idx = 7 + row if row < 9 else row - 9
        struct.pack_into('<hh', lay, 4 * idx, -152, 170 - 13 * row)
    put(MYLAY, bytes(lay))
    put(0x8CB5A24C, struct.pack('<I', MYLAY))
    return bytes(o), labels

def main():
    # usage: python make_patch_vN.py <original track03.bin> <output track03.bin>
    # (without arguments: the development layout, game folders next to this repository)
    if len(sys.argv) == 3:
        src_t3, dst, out_dir = sys.argv[1], sys.argv[2], None
        import gdls; gdls.T = src_t3            # v80 and later read the original PL files through gdls
    else:
        src_t3 = os.path.join(SRC_DIR, 'track03.bin')
        out_dir = os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION)
        dst = os.path.join(out_dir, 'track03.bin')
    with open(src_t3, 'rb') as f:
        f.seek(16 * 2352); s = bytearray(f.read(2352)); orig = bytes(s)
        fix_mode1(s); assert bytes(s) == orig, 'EDC/ECC self-test failed'
        ob = bytearray()
        for i in range((F_SIZE + 2047) // 2048):
            f.seek((F_LBA - TRACK_BASE + i) * 2352 + 16); ob += f.read(2048)
    ob = bytes(ob[:F_SIZE])
    fdir = os.path.join(HERE, 'files')          # later builders check free space against the original
    os.makedirs(fdir, exist_ok=True)
    if not os.path.exists(os.path.join(fdir, '1ST_READ.BIN')):
        open(os.path.join(fdir, '1ST_READ.BIN'), 'wb').write(ob)
    nb, labels = build(ob)
    open(os.path.join(fdir, '1ST_READ_patched_v%s.BIN' % VERSION), 'wb').write(nb)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        for n in ('disc.gdi', 'track01.bin', 'track02.raw'):
            shutil.copyfile(os.path.join(SRC_DIR, n), os.path.join(out_dir, n))
    shutil.copyfile(src_t3, dst)
    changed = 0
    with open(dst, 'r+b') as f:
        for i in range((F_SIZE + 2047) // 2048):
            a, b = i * 2048, min(i * 2048 + 2048, F_SIZE)
            if ob[a:b] == nb[a:b]: continue
            pos = (F_LBA - TRACK_BASE + i) * 2352
            f.seek(pos); s = bytearray(f.read(2352))
            s[16:16 + (b - a)] = nb[a:b]
            fix_mode1(s)
            f.seek(pos); f.write(s); changed += 1
    print('sectors rewritten:', changed)
    print(' '.join('%s %08X' % (k, labels[k]) for k in ('INPUT_OPT', 'INPUT', 'TAIL', 'PDRAW', 'MKSTR', 'TXTPX')))

if __name__ == '__main__':
    main()
