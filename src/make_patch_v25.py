"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v25 = v24 + BUTTON CONFIG.
in the TRAINING pause menu (CONTINUE / BUTTON CONFIG. / TRAINING MENU / EXIT), see v25_src.py.
  0x8CB2281A  paused-state call -> bsr TP (config frame or original blink + pause)
  0x8CB22AE0..0x8CB22B44  pause state 1 -> TITEMS (far) + TP / TSEL helpers
  0x8CB22B62  cursor limit 2 -> 3
  0x8CB22BA4..0x8CB22BB6  selection dispatch through TSEL
  v4 blobs re-assembled: GDRAW pixel-row test -> PRED (training items too), EXROW (QUIT? NO
  -> cursor back on EXIT = row 3 in training as in versus), PRED after ITEMS.
  far code in unreferenced function 0x8CB93D0C..0x8CB93F4A.
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v11 as v11
import make_patch_v16 as v16
import v24_src, v4_src, v25_src

VERSION = 25
v11.v9_src = v24_src
BASE = base.BASE

def sub(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)

def build(o):
    o, labels = v16.build(o)
    o = bytearray(o)
    def off(a): return a - BASE
    def put(a, data): o[off(a):off(a) + len(data)] = data
    def expect(a, hexs):
        h = bytes.fromhex(hexs.replace(' ', ''))
        assert o[off(a):off(a) + len(h)] == h, 'unexpected bytes at %08X: %s' % (a, o[off(a):off(a) + len(h)].hex())
    expect(0x8CB2281A, '9062 2822 0189 e6b0 d364 1cb1 d364')
    expect(0x8CB22AE0, 'da84')               # mov.b @(10,r13),r0
    expect(0x8CB22B62, '02e6')               # mov #2,r6
    expect(0x8CB22BA4, 'a060 0088 0589')     # mov.b @r10,r0 / cmp/eq #0 / bt
    expect(0x8CB93D0C, 'e62f d62f')          # still the original dead function
    # --- v4 blobs, modified
    gd = sub(v4_src.SRC_GDRAW, '''    tst r1,r1
    bf g_go
    mov.w G390,r0
    mov.w @(r0,r14),r0
    cmp/eq #0,r0
    bf g_go
    mov.l G_MODE,r0
    mov.b @r0,r0
    cmp/eq #1,r0
    bf g_go
''', '''    sts.l pr,@-r15
    mov.l G_PC,r0
    jsr @r0
    nop
    lds.l @r15+,pr
    bf g_go
''')
    gd = sub(gd, 'G390: .word 0x0390\n', '')
    gd = sub(gd, 'G_MODE: .long 0x8CE569F4', 'G_PC:   .long PRED')
    pa = sub(v4_src.SRC_PAUSE, '''    cmp/eq r2,r1
    bf e_2
    rts
    mov #3,r2
e_2:''', '''    cmp/eq r2,r1
    bt e_3
    mov #3,r2
    cmp/eq r2,r1
    bf e_2
e_3:
    rts
    mov #3,r2
e_2:''')
    ext = {'EPI': 0x8CB20C7E, 'MOVE': 0x8CB2053A, 'CFGPATH': 0x8CB20BD0,
           'ROW0': 0x8CB20B6E, 'ROW1': 0x8CB20B76, 'ROW2': 0x8CB20C10, 'TXTPX': labels['TXTPX'],
           'T_EPI0': 0x8CB22C52, 'T_BLINK': 0x8CB229F0, 'T_PAUSE': 0x8CB22A60,
           'T_CONT': 0x8CB22BB6, 'T_TMENU': 0x8CB22BC4, 'T_EXIT': 0x8CB22BF8}
    srcs = {0x8CB20A98: pa, 0x8CD62B90: v4_src.SRC_ITEMS + v25_src.SRC_PRED, 0x8CB55B80: gd,
            0x8CB22AE0: v25_src.SRC_NEAR, 0x8CB22BA4: v25_src.SRC_TSELCALL,
            0x8CB93D0C: v25_src.SRC_FAR, 0x8CB2281A: 'bsr TP\n    mov r13,r4\n' + '    nop\n' * 5,
            0x8CB22B62: 'mov #3,r6\n'}
    limits = {0x8CB20A98: 0x8CB20AFE, 0x8CD62B90: 0x8CD62C4A, 0x8CB55B80: 0x8CB55C0C,
              0x8CB22AE0: 0x8CB22B44, 0x8CB22BA4: 0x8CB22BB6, 0x8CB93D0C: 0x8CB93F4A,
              0x8CB2281A: 0x8CB22828, 0x8CB22B62: 0x8CB22B64}
    blobs, l = assemble(srcs, extra_labels=ext)
    for k in ('SEL', 'ITEMS', 'GDRAW', 'CUR2', 'EXROW'):
        assert l[k] == labels[k], (k, hex(l[k]), hex(labels[k]))
    for org, data in blobs.items():
        assert org + len(data) <= limits[org], 'blob %08X..%08X too big' % (org, org + len(data))
        if org in (0x8CB20A98, 0x8CD62B90, 0x8CB55B80):    # clear the old blob area first
            put(org, b'\x09\x00' * ((limits[org] - org) // 2))
        put(org, data)
        print('blob %08X..%08X (limit %08X)' % (org, org + len(data), limits[org]))
    labels.update(l)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
