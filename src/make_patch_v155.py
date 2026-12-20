"""
SF3 3rd Strike DC - v155 = v153 + VERSUS: a side set to CPU picks its character with ANY pad (replaces v154).

v154 read the wrong bytes (0x8CE17E86/87 are NOT the VS options; they happened to be 00/01) -> worked only for P1 = CPU played
from pad 2. User HW 2026-12-16: pad 1 with P2 = CPU and CPU/CPU did not work. Real options (diff of Deecy states HH/CH/HC/CC):
0x8CE569AA (PLAYER1 (VS)) / 0x8CE569AB (PLAYER2 (VS)), 0 HUMAN, 1 CPU (saved copy 0x8CE18326/27).
--- v154 text:

User 2026-12-16: VERSUS with PLAYER1 (VS) = CPU, one pad (port 2): P1's cursor only follows pad 1 (original too: the CPU side is
picked by its own port; the original's select timer then picked the cursor's character, v36 removed that timer -> stuck).
Wanted: a CPU side may be picked with any connected pad; HUMAN sides stay with their own pad.
- VSCP at the head of the select scene pool 0x8CB19E54 (before SELE/SELK keyboard cleanups, so they see the merged words):
  mode 0x8CE569F4 == 1 (VERSUS); side p with GAME OPTION PLAYERp (VS) 0x8CE569AA[p] == 1 (CPU) and the other side q finished
  (select step 0x8CE5501A[4q] >= 5): pad words of p (cur 0x8CE4FD9C+4p, prev +2) |= words of q without START (0x0400).
  prev is merged too, so the button that finished q is not a new press for p. Same idea as the game's own TRAINING phase 2
  (0x8CB30174 copies the trainee's word into the dummy's slot).
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v153 as v153   # v155 builds on v153 (v154 dropped)
import pay

VERSION = 155
BASE = base.BASE
POOL = 0x8CB19E54

SRC = r'''
; ======== v155: VERSUS CPU side picked with any pad
VSCP:
    mov.l c154_MODE,r1
    mov.b @r1,r0
    cmp/eq #1,r0
    bf c154_go
    mov.l r7,@-r15
    mov #0,r3               ; p = 0, 1
c154_p:
    mov.l c154_OPT,r1
    mov r3,r0
    mov.b @(r0,r1),r0
    tst r0,r0
    bt c154_n               ; HUMAN (0)
    mov.l c154_STEP,r1      ; step of q = 1 - p
    mov #1,r0
    xor r3,r0
    shll2 r0
    mov.b @(r0,r1),r0
    extu.b r0,r0
    mov #5,r2
    cmp/hs r2,r0
    bf c154_n               ; q still choosing
    mov.l c154_PAD,r1       ; p words
    mov r3,r0
    shll2 r0
    add r0,r1
    mov.l c154_PAD,r2       ; q words
    mov #1,r0
    xor r3,r0
    shll2 r0
    add r0,r2
    mov.w @r2,r0
    mov.w c154_NS,r7
    and r7,r0
    mov.w @r1,r7
    or r7,r0
    mov.w r0,@r1            ; cur
    add #2,r1
    add #2,r2
    mov.w @r2,r0
    mov.w c154_NS,r7
    and r7,r0
    mov.w @r1,r7
    or r7,r0
    mov.w r0,@r1            ; prev
c154_n:
    add #1,r3
    mov #2,r0
    cmp/hs r0,r3
    bf c154_p
    mov.l @r15+,r7
c154_go:
    mov.l c154_F,r0
    jmp @r0
    nop
c154_NS: .word 0xFBFF
    .align 4
c154_MODE: .long 0x8CE569F4
c154_OPT:  .long 0x8CE569AA
c154_STEP: .long 0x8CE5501A
c154_PAD:  .long 0x8CE4FD9C
c154_F:    .long 0x%08X
'''

def build(o):
    o, labels = v153.build(o)
    prev = o
    head = struct.unpack_from('<I', o, POOL - BASE)[0]
    assert head == labels['SELE'], (hex(head), hex(labels['SELE']))
    pay.SRC.append(SRC % head)
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    o = bytearray(o)
    put16, put32 = v60.patcher(o, ok)
    put32(POOL, head, L['VSCP'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
