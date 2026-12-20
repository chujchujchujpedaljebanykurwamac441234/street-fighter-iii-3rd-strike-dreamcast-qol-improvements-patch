"""
SF3 3rd Strike DC - v131 = v130 + RECORDING MODE start positions named after YOU (the recorded character) and the DUMMY.

User 2026-12-13: names YOU IN THE LEFT CORNER / DUMMY IN THE LEFT CORNER / YOU IN THE RIGHT CORNER / DUMMY IN THE RIGHT
CORNER / CENTER, YOU ON THE LEFT / CENTER, YOU ON THE RIGHT; YOU and DUMMY follow the 1P / 2P choice of RECORDING MODE.
- Stored choice RP+2 (0 after power-on) -> 0 CENTER, YOU ON THE LEFT (as the old MIDDLE default), 1 CENTER, YOU ON THE RIGHT,
  2 YOU IN THE LEFT CORNER, 3 DUMMY IN THE LEFT CORNER, 4 YOU IN THE RIGHT CORNER, 5 DUMMY IN THE RIGHT CORNER (LEFT / RIGHT
  cycle = the user's list order). New strings P131TAB / P131X (pools g123_TAB / g123_X).
- REQ123 now jumps to REQ131 (first 3 opcodes -> mov.l q123_RP,r0 / jmp @r0 / nop, q123_RP = REQ131). YOU = F62 (the
  controlled character) for RECORDING, F61 (the replayed dummy) for REPLAY: cursor 0x8CE56926 = 1 / 2 at every call (menu
  confirm and short START, found with a hook). Request: centre 1 (1P left) / 5 (mirrored) by who YOU is; corners side 2 / 3,
  | 4 when the cornered character is F62 (v65 PR meaning).
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v123 as v123
import make_patch_v127 as v127
import make_patch_v130 as v130
import pay

VERSION = 131
BASE = base.BASE
NAMES = ['CENTER, YOU ON THE LEFT', 'CENTER, YOU ON THE RIGHT', 'YOU IN THE LEFT CORNER', 'DUMMY IN THE LEFT CORNER',
         'YOU IN THE RIGHT CORNER', 'DUMMY IN THE RIGHT CORNER']
LINES = ['START POSITION: ' + n for n in NAMES]
assert len(NAMES) == v123.N and all(len(s) <= 46 for s in LINES)

def strings():
    s = '    .align 4\nP131TAB:\n' + ''.join('    .long P131S%d\n' % k for k in range(len(NAMES)))
    s += 'P131X:  .byte ' + ', '.join(str((48 - len(t)) // 2) for t in LINES) + '\n'
    for k, t in enumerate(LINES): s += 'P131S%d: .ascii "%s"\n    .byte 0\n' % (k, t)
    return s + '    .align 4\n'

SRC = r'''
; ======== v131: start positions by YOU / DUMMY
REQ131:                     ; -> r0 = position request (uses r1, r2)
    mov.l r3,@-r15
    mov.l y131_CUR,r1
    mov.b @r1,r0
    mov #4,r2               ; | 4 when YOU = F62 (RECORDING)
    mov.l y131_F62,r1
    cmp/eq #2,r0
    bf y131_1
    mov #0,r2               ; REPLAY: YOU = the replayed dummy F61
    mov.l y131_F61,r1
y131_1:
    mov.b @r1,r3
    mov #1,r1
    and r1,r3               ; r3 = YOU (0 1P, 1 2P)
    mov.l y131_RP,r1
    mov.b @(2,r1),r0
    cmp/eq #0,r0
    bt y131_cl
    cmp/eq #1,r0
    bt y131_cr
    add #-2,r0
    mov r0,r1
    shlr r1                 ; r1 = side (0 left, 1 right), T = the DUMMY is cornered
    bf y131_c
    mov r2,r0
    xor #4,r0
    mov r0,r2
y131_c:
    mov r1,r0
    add #2,r0
    bra y131_r
    or r2,r0
y131_cl:
    tst r3,r3
    bt/s y131_r
    mov #1,r0
    bra y131_r
    mov #5,r0
y131_cr:
    tst r3,r3
    bt/s y131_r
    mov #5,r0
    mov #1,r0
y131_r:
    rts
    mov.l @r15+,r3
    .align 4
y131_CUR: .long 0x8CE56926
y131_F61: .long 0x8CE50F61
y131_F62: .long 0x8CE50F62
y131_RP:  .long 0x%(RP)08X
''' % dict(RP=v127.RP) + strings()
pay.SRC.append(SRC)

def build(o):
    o, labels = v130.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 33, n
    ok = set(pay.OK)
    o = bytearray(o)
    i = pay.PSRC + 0x80 - BASE + L['REQ123'] - pay.PDST
    w = struct.unpack_from('<3H', o, i)
    assert w[0] & 0xFF00 == 0xD100 and w[1:] == (0x8412, 0x8800), [hex(x) for x in w]
    struct.pack_into('<3H', o, i, 0xD000 | w[0] & 0xFF, 0x402B, 0x0009)
    v70.pconst(o, L, 'q123_RP', v127.RP, L['REQ131'])
    v70.pconst(o, L, 'g123_TAB', L['P123TAB'], L['P131TAB'])
    v70.pconst(o, L, 'g123_X', L['P123X'], L['P131X'])
    put16, put32 = v60.patcher(o, ok)
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
