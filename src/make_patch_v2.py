"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N V1.000 2000-08-15) -
OPTION > BUTTON CONFIG remap, version 2.

v2: v1 wrote the new row positions into the shared layout table 0x8CCBCA44, which
other menus also read (bases 0x8CCBCA00/0A0C/CA88/CAA8) -> glitches at the end of
their highlight animations. v2 leaves that table untouched and gives BUTTON CONFIG
its own copy MYLAY at 0x8CD62A9C (dead library function 0x8CD62A9A, no refs);
the only load of the table base (pool 0x8CB5A24C, used by 0x8CB5A11A in the
type-23 slide-in) is repointed to it.

The screen gets one row per ACTION (L.PUNCH, M.PUNCH, H.PUNCH, L.KICK, M.KICK,
H.KICK, L.P+L.K, M.P+M.K, H.P+H.K, PUNCH*3, KICK*3) for each player; each row
shows the letters of the buttons assigned to it. Pressing X/Y/L/A/B/R (stick:
X/Y/Z/A/B/C) on a row assigns that button to the row's action; buttons the row
had before get the action the pressed button had (swap). Holding RIGHT for
60 frames clears the row (its buttons get NONE). UP/DOWN move (wrap), START
leaves the screen through the game's own EXIT path (settings are kept).
VIBRATE / DEFAULT SETTING / EXIT rows removed (vibrate value is kept as is).

Storage unchanged: 0x8CE569B8 + 10*player, bytes 0..5 = slots X,Y,L/Z,A,B,R/C
-> action 0..11 (11 = NONE).

1ST_READ.BIN (LBA 542005 on track03, loaded at 0x8C010000) changes:
  0x8CB1380C..0x8CB139D2  dead debug code (sound "Driver/Library Version",
                          "Show Memory Map") -> INPUT + TEXT tail (TAIL)
  0x8CB1EC82..0x8CB1EC95  BUTTON CONFIG loop: per-player ECE4/EE2C calls -> jsr INPUT
  0x8CB5A30E..0x8CB5A373  text-object string routine (old 0x8CB5A30E/0x8CB5A360) -> TEXT head
  0x8CB5A3A4..0x8CB5A3C7  rest of old 0x8CB5A360 -> TEXT part C (glyph loop at 0x8CB5A3C8 kept)
  0x8CD62A9C MYLAY = copy of layout entries 0..16 with rows 0..8 = 7..15, 9,10 = 0,1
  0x8CB5A24C pool 0x8CCBCA44 -> MYLAY
Row of a text object: groups 80..88 / 90..98 -> rows 0..8, 120,121 / 127,128 -> 9,10,
122..126 / 129..133 -> empty (rows 11..15), 89 / 99 -> "PLAYER n" (row 31).

Usage: python make_patch_v1.py   (reads ../Street Fighter III 3rd Strike, writes
       ../Street Fighter III 3rd Strike (remap v1))
"""
import struct, sys, shutil, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, HERE)
from sh4asm import assemble
import v1_src  # code unchanged since v1

VERSION = 2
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

REGIONS = [(0x8CB1380C, 0x8CB139D2), (0x8CB5A30E, 0x8CB5A374), (0x8CB5A3A4, 0x8CB5A3C8)]
ORIG_MD5 = {}   # filled by expect checks below

def build(o):
    o = bytearray(o)
    def off(a): return a - BASE
    def put(a, data): o[off(a):off(a) + len(data)] = data
    def expect(a, hexs):
        h = bytes.fromhex(hexs.replace(' ', ''))
        assert o[off(a):off(a) + len(h)] == h, 'unexpected bytes at %08X' % a
    # sanity: original code
    expect(0x8CB1380C, '224F F47F')                                # sts.l pr / add #-12 (Sound Driver Counter)
    expect(0x8CB1EC82, '2f b0 00 e4 00 e5 d0 b0 e3 64 2a b0 01 e4 01 e5 cb b0 e3 64')
    expect(0x8CB5A30E, '3b 90 e6 2f')                              # mov.w ...,r0 / mov.l r14,@-r15
    expect(0x8CB5A3C8, '50 60')                                    # glyph loop kept
    expect(0x8CCBCA44, '98 FF A4 00')                              # layout[0] = (-104,164)
    blobs, labels = assemble({0x8CB1380C: v1_src.SRC_INPUT, 0x8CB13938 + 4: v1_src.SRC_TEXT_B,
                              0x8CB5A30E: v1_src.SRC_TEXT_A, 0x8CB5A3A4: v1_src.SRC_TEXT_C},
                             extra_labels={'P_W96': 0x8CB5A37C, 'P_W38E': 0x8CB5A37A})
    for lo, hi in REGIONS:
        put(lo, b'\x09\x00' * ((hi - lo) // 2))
    for org, data in blobs.items():
        end = org + len(data)
        assert any(lo <= org and end <= hi for lo, hi in REGIONS), 'blob %08X..%08X out of free space' % (org, end)
        put(org, data)
    assert labels['TAIL'] == 0x8CB13938 + 4
    assert 0x8CB1380C + len(blobs[0x8CB1380C]) <= labels['TAIL']
    # BUTTON CONFIG loop (state 3): call INPUT(menu) instead of the per-player routines
    call = struct.pack('<HHHHH', 0xD002, 0x400B, 0x64E3, 0xA005, 0x0009) + struct.pack('<I', labels['INPUT']) \
        + struct.pack('<HHH', 0x0009, 0x0009, 0x0009)
    assert len(call) == 20
    put(0x8CB1EC82, call)
    # own layout table: copy of entries 0..16, rows 0..8 = entries 7..15, rows 9,10 = entries 0,1
    MYLAY = 0x8CD62A9C
    expect(0x8CD62A9A, 'e6 2f d6 2f')                              # dead library function (no refs)
    expect(0x8CB5A24C, '44 ca cb 8c')                              # pool: layout table base
    lay = bytearray(o[off(0x8CCBCA44):off(0x8CCBCA44) + 17 * 4])
    for row in range(11):
        idx = 7 + row if row < 9 else row - 9
        struct.pack_into('<hh', lay, 4 * idx, -152, 170 - 13 * row)
    put(MYLAY, bytes(lay))
    put(0x8CB5A24C, struct.pack('<I', MYLAY))
    return bytes(o), labels

def main():
    src_t3 = os.path.join(SRC_DIR, 'track03.bin')
    out_dir = os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%d)' % VERSION)
    with open(src_t3, 'rb') as f:
        f.seek(16 * 2352); s = bytearray(f.read(2352)); orig = bytes(s)
        fix_mode1(s); assert bytes(s) == orig, 'EDC/ECC self-test failed'
        ob = bytearray()
        for i in range((F_SIZE + 2047) // 2048):
            f.seek((F_LBA - TRACK_BASE + i) * 2352 + 16); ob += f.read(2048)
    ob = bytes(ob[:F_SIZE])
    nb, labels = build(ob)
    open(os.path.join(HERE, 'files', '1ST_READ_patched_v%d.BIN' % VERSION), 'wb').write(nb)
    os.makedirs(out_dir, exist_ok=True)
    for n in ('disc.gdi', 'track01.bin', 'track02.raw'):
        shutil.copyfile(os.path.join(SRC_DIR, n), os.path.join(out_dir, n))
    dst = os.path.join(out_dir, 'track03.bin')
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
    print('INPUT %08X TEXT %08X TAIL %08X' % (labels['INPUT'], labels['TEXT'], labels['TAIL']))

if __name__ == '__main__':
    main()
