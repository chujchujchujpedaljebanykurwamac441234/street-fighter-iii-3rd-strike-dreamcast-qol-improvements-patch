"""
SF3 3rd Strike DC - v41 DIAG (not for release) = v40 + raw readout of ports A/B for the KEYBOARD (hitbox) project.
Ninja pdExec (0x8CD564F2) handles only function bits 0x21 (controller); a keyboard (function 0x40) gets the
"(no device)" PDS, but PDS+48 still points at the raw Maple GETCOND data (word0 = function bits, then data;
keyboard data = 8 bytes: modifiers, LEDs, 6 key codes). Game device type fn 0x8CB11C24 returns 0 for it.
Every frame the task fn 0x8CB19818 (pools 0x8CB14564, 0x8CB27190, 0x8CB27374, 0x8CB274B8 -> DIAG) also draws
for Ninja ports 0 (A) and 6 (B) with 0x8CB3635E (cells, x=2):
   "1P T X S XXXXXXXX ON XXXXXXXX"  game device type 0x8CE4FDAC[p], PDS support (+4), on (+8)
   "   F XXXXXXXX x4"               Maple response frame @(status+8): header, function, data0, data1
                                    (keyboard: data0 = modifiers | LEDs<<8 | key1<<16 | key2<<24, data1 = keys 3..6)
   "   M XXXXXXXX XXXXXXXX XXXXXXXX" status record 0x8CF1E9BC + 12*port (0x8CD68B78)
Code in verified gap 0x8CC4DD90..0x8CC4E03C (see v38 lesson); check_refs guards shared literal pools.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v40 as v40

VERSION = '41 diag'
BASE = base.BASE
ORG, END = 0x8CC4DD90, 0x8CC4E03C
DEAD_LO = 0x8CC4DD5A
POOLS = (0x8CB14564, 0x8CB27190, 0x8CB27374, 0x8CB274B8)
SRC = r'''
DIAG:
    sts.l pr,@-r15
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov.l r12,@-r15
    mov.l r11,@-r15
    mov.l r10,@-r15
    mov.l D_ORIG,r0
    jsr @r0
    nop
    mov #0,r14
    mov #20,r11
d_lp:
    mov r14,r0
    mov #6,r1
    mulu.w r1,r0
    sts macl,r10            ; Ninja port index 0 / 6
    mov.l D_PDS,r0
    jsr @r0
    mov r10,r4
    mov r0,r13
    ; line 1: "nP T X S XXXXXXXX ON XXXXXXXX"
    mov.l D_BUF,r12
    mov r12,r4
    mov r14,r0
    add #0x31,r0
    bsr PUTC
    nop
    mov #0x50,r0
    bsr PUTC
    nop
    bsr SP
    nop
    mov #0x54,r0
    bsr PUTC
    nop
    bsr SP
    nop
    mov.l D_DEVT,r0
    mov.b @(r0,r14),r5
    bsr HEX
    mov #1,r6
    bsr SP
    nop
    mov #0x53,r0
    bsr PUTC
    nop
    bsr SP
    nop
    mov.l @(4,r13),r5
    bsr HEX
    mov #8,r6
    bsr SP
    nop
    mov #0x4F,r0
    bsr PUTC
    nop
    mov #0x4E,r0
    bsr PUTC
    nop
    bsr SP
    nop
    mov.l @(8,r13),r5
    bsr HEX
    mov #8,r6
    bsr LINE
    nop
    ; status record of this port -> r10
    mov r14,r0
    mov #72,r1
    mulu.w r1,r0
    sts macl,r10
    mov.l D_STAT,r0
    add r0,r10
    ; line 2: "   F hdr func d0 d1" = Maple response frame @(8,status)
    mov.l @(8,r10),r5
    tst r5,r5
    bt d_stat
    mov.l r10,@-r15
    mov #0x46,r0
    bsr HDR
    mov r5,r10
    bsr WORDS
    nop
    bsr SP
    nop
    mov.l @(12,r10),r5
    bsr HEX
    mov #8,r6
    bsr LINE
    nop
    mov.l @r15+,r10
d_stat:
    ; line 3: "   M w0 w1 w2" status record
    bsr HDR
    mov #0x4D,r0
    bsr WORDS
    nop
    bsr LINE
    nop
    add #1,r11
    add #1,r14
    mov r14,r0
    cmp/eq #2,r0
    bf d_lp
    mov.l @r15+,r10
    mov.l @r15+,r11
    mov.l @r15+,r12
    mov.l @r15+,r13
    mov.l @r15+,r14
    lds.l @r15+,pr
    rts
    nop
; HDR: buffer = "   C " (C = r0), r4 -> after it
HDR:
    mov r12,r4
    mov #0x20,r1
    mov.b r1,@r4
    add #1,r4
    mov.b r1,@r4
    add #1,r4
    mov.b r1,@r4
    add #1,r4
    mov.b r0,@r4
    add #1,r4
    mov.b r1,@r4
    rts
    add #1,r4
; WORDS: 3 hex words from @r10 separated by spaces
WORDS:
    sts.l pr,@-r15
    mov.l @r10,r5
    bsr HEX
    mov #8,r6
    bsr SP
    nop
    mov.l @(4,r10),r5
    bsr HEX
    mov #8,r6
    bsr SP
    nop
    mov.l @(8,r10),r5
    bsr HEX
    mov #8,r6
    lds.l @r15+,pr
    rts
    nop
; LINE: terminate buffer, draw at (2, r11), r11++
LINE:
    sts.l pr,@-r15
    mov #0,r0
    mov.b r0,@r4
    mov r12,r7
    mov #25,r6
    mov r11,r5
    mov.l D_TXT,r0
    jsr @r0
    mov #2,r4
    add #1,r11
    lds.l @r15+,pr
    rts
    nop
SP:
    mov #0x20,r0
PUTC:
    mov.b r0,@r4
    rts
    add #1,r4
; HEX(r5 value, r6 digits) at r4 -> r4 advanced; uses r0-r3
HEX:
    mov #8,r1
    sub r6,r1
    tst r1,r1
    bt h_lp
h_sh:
    shll2 r5
    shll2 r5
    dt r1
    bf h_sh
h_lp:
    mov r5,r0
    shlr16 r0
    shlr8 r0
    shlr2 r0
    shlr2 r0
    and #15,r0
    mov #10,r3
    cmp/hs r3,r0
    bf h_dig
    add #7,r0
h_dig:
    add #0x30,r0
    mov.b r0,@r4
    add #1,r4
    shll2 r5
    shll2 r5
    dt r6
    bf h_lp
    rts
    nop
    .align 4
D_ORIG: .long 0x8CB19818
D_PDS:  .long 0x8CD55D64
D_TXT:  .long 0x8CB3635E
D_DEVT: .long 0x8CE4FDAC
D_STAT: .long 0x8CF1E9BC
D_BUF:  .long BUF
BUF:    .long 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
'''

def build(o):
    o, labels = v40.build(o)
    prev = o
    o = bytearray(o)
    orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
    blobs, l = assemble({ORG: SRC})
    blob = blobs[ORG]
    assert ORG + len(blob) <= END, hex(ORG + len(blob))
    assert o[ORG - BASE:END - BASE] == orig[ORG - BASE:END - BASE], 'space used'
    o[ORG - BASE:ORG - BASE + len(blob)] = blob
    for p in POOLS:
        assert o[p - BASE:p - BASE + 4] == (0x8CB19818).to_bytes(4, 'little'), hex(p)
        o[p - BASE:p - BASE + 4] = l['DIAG'].to_bytes(4, 'little')
    check_refs(prev, o, set(a - BASE + k for a in POOLS for k in range(4)))
    labels.update(l)
    print('DIAG %08X end %08X (limit %08X)' % (l['DIAG'], ORG + len(blob), END))
    return bytes(o), labels

def check_refs(prev, new, ok):
    ch = set(i for i in range(len(prev)) if new[i] != prev[i])
    bad = []
    for i in range(0, len(prev) - 1, 2):
        if i in ch or i + 1 in ch: continue
        if DEAD_LO <= BASE + i < END: continue     # the dead lib fn 0x8CC4DD5A itself (no refs to it)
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
