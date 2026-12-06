"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap, version 4.

v4 = v3 + BUTTON CONFIG. in the VERSUS pause menu (versus = mode byte 0x8CE569F4 == 1):
CONTINUE / BUTTON CONFIG. / CHARACTER CHANGE / EXIT. Other modes unchanged.
  0x8CB20A98..0x8CB20AFE  pause state 1 item creation -> call ITEMS (table per mode)
                          + CUR2 / SEL / EXROW helpers (rest of the freed space)
  0x8CB20B3A  bsr 0x8CB2053A / mov #2,r6  -> bsr CUR2 / nop   (cursor limit 3 in versus)
  0x8CB20B5C..0x8CB20B6E  selection dispatch through SEL (versus row 1 -> BUTTON CONFIG path
                          0x8CB20BD0 with the selection sound, rows 2/3 -> old rows 1/2)
  0x8CB20D3C  QUIT GAME? -> NO puts the cursor back on EXIT: mov #2,r2 -> bsr EXROW
  0x8CD62B90  ITEMS (rest of the dead lib function after TXTPX)
  0x8CB55B80..0x8CB55C0C  GDRAW = re-implementation of the item handler's string/draw tail
                          (old 0x8CB55B9E..), PDRAW's original-path pointer -> GDRAW;
                          versus pause items drawn in pixels, y = 92 + 12*row.
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
build_v3 = base.build
import v4_src

VERSION = 4
BASE = base.BASE

def build(o):
    o, labels = build_v3(o)
    o = bytearray(o)
    def off(a): return a - BASE
    def put(a, data): o[off(a):off(a) + len(data)] = data
    def expect(a, hexs):
        h = bytes.fromhex(hexs.replace(' ', ''))
        assert o[off(a):off(a) + len(h)] == h, 'unexpected bytes at %08X' % a
    expect(0x8CB20A98, '10 e2 16 e3')        # mov #16,r2 / mov #22,r3
    expect(0x8CB20AFA, 'c0 a0 0c 7f')        # bra 0x8CB20C7E / add #12,r15
    expect(0x8CB20B3A, 'fe bc 02 e6')        # bsr 0x8CB2053A / mov #2,r6
    expect(0x8CB20B5C, '80 60 00 88')        # mov.b @r8,r0 / cmp/eq #0,r0
    expect(0x8CB20B6A, '88 a0 09 00')        # bra 0x8CB20C7E / nop
    expect(0x8CB20D3C, '02 e2 30 24')        # mov #2,r2 / mov.b r3,@r4
    expect(0x8CB20BD0, 'c3 60')              # mov r12,r0 (BUTTON CONFIG path)
    assert labels['TXTPX'] + 0xB0 <= 0x8CD62B90
    put(0x8CB20A98, b'\x09\x00' * ((0x8CB20AFE - 0x8CB20A98) // 2))
    put(0x8CD62B90, b'\x09\x00' * ((0x8CD62C4A - 0x8CD62B90) // 2))
    blobs, l4 = assemble({
        0x8CB20A98: v4_src.SRC_PAUSE,
        0x8CB20B3A: 'bsr CUR2\n    nop\n',
        0x8CB20B5C: v4_src.SRC_SELCALL,
        0x8CB20D3C: 'bsr EXROW\n',
        0x8CD62B90: v4_src.SRC_ITEMS,
        0x8CB55B80: v4_src.SRC_GDRAW},
        extra_labels={'EPI': 0x8CB20C7E, 'MOVE': 0x8CB2053A, 'CFGPATH': 0x8CB20BD0,
                      'ROW0': 0x8CB20B6E, 'ROW1': 0x8CB20B76, 'ROW2': 0x8CB20C10,
                      'TXTPX': labels['TXTPX']})
    limits = {0x8CB20A98: 0x8CB20AFE, 0x8CB20B3A: 0x8CB20B3E, 0x8CB20B5C: 0x8CB20B6E,
              0x8CB20D3C: 0x8CB20D3E, 0x8CD62B90: 0x8CD62C4A, 0x8CB55B80: 0x8CB55C0C}
    for org, data in blobs.items():
        assert org + len(data) <= limits[org], 'blob %08X..%08X too big' % (org, org + len(data))
        put(org, data)
    expect(labels['D_ORIG'], '9e 5b b5 8c')
    put(labels['D_ORIG'], struct.pack('<I', l4['GDRAW']))
    labels.update(l4)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    nb = open(os.path.join(HERE, 'files', '1ST_READ_patched_v4.BIN'), 'rb').read()
    for org, lim in ((0x8CB20A98, 0x8CB20AFE), (0x8CD62B90, 0x8CD62C4A), (0x8CB55B80, 0x8CB55C0C)):
        a = lim
        while nb[a - 2 - BASE:a - BASE] == b'\x09\x00': a -= 2
        print('%08X used to %08X (free %d)' % (org, a, lim - a))
