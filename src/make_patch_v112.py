"""
SF3 3rd Strike DC - v112 = v111 + RECORDING stores what the character really got, REPLAY gives it back as it is.

User 2026-12-12 (v111): replays lose inputs and drift; the button that confirmed RECORDING MODE is in the recording (LP in
the first replay frame although it only confirmed the menu).
Why: the recorder stores the RAW pad word (device bits) of the pad that plays; the battle mapper (MAPM -> MAPH -> MAPSW ->
MAPX: BUTTON CONFIG + device type of a pad, v97 mask after the menu, v74/v102 direction lock) turns it into the
character's input only later. The replay writes the raw word into the other pad's word, so it is mapped with the other
pad's BUTTON CONFIG / device type (buttons lost or changed), and without the mask / lock the live game applied (the
confirming LP).
- RECW3 on the pool 0x8CB11670 in front of RECW2 (v111): in TRAINING while recording (A1F 1, mode 1 for p) it takes the
  mapped word of character p (battle mapper chain with r4 = p, as the game asks it), puts it into pad word p for the
  recorder call 0x8CB278F2(p, 1) and restores the pad words (0x8CE56A50[p] = 1 as v111).
- REPB on the battle mapper pools (v43 MAP_POOLS) in front of MAPM and REPI in front of MAPSW (input lists, constants
  i3_MAP / i5_MAP): in TRAINING during REPLAY (A1F 3) for a character being replayed (mode 3) the word the replay wrote
  (pad word p ^ sw, v105) is the character's input as it is (& 0x3FF, without START: the START held to open the menu that ends a
  recording is in it): no mapping, no mask, no lock.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v111 as v111
import pay

VERSION = 112
BASE = base.BASE

def rep(name, nxt):
    return r'''
%(N)s:                       ; r4 = player
    mov.l %(N)s_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf %(N)s_go
    mov.l %(N)s_A1F,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf %(N)s_go
    mov r4,r0
    and #1,r0
    mov r0,r3
    mov.l %(N)s_MD,r1
    mov.b @(r0,r1),r0
    cmp/eq #3,r0
    bf %(N)s_go
    mov.l %(N)s_F62,r1
    mov.b @r1,r0
    mov.l %(N)s_A3B,r1
    mov.b @r1,r1
    xor r1,r0
    and #1,r0
    xor r3,r0               ; pad word p ^ sw: where the replay wrote it
    shll2 r0
    mov.l %(N)s_PAD,r1
    mov.w @(r0,r1),r0
    mov.w %(N)s_M,r1
    rts
    and r1,r0
%(N)s_go:
    mov.l %(N)s_F,r0
    jmp @r0
    nop
%(N)s_M:    .word 0x03FF
    .align 4
%(N)s_MODE: .long 0x8CE569F4
%(N)s_A1F:  .long 0x8CE56A1F
%(N)s_MD:   .long 0x8CE5692C
%(N)s_F62:  .long 0x8CE50F62
%(N)s_A3B:  .long 0x8CE56A3B
%(N)s_PAD:  .long 0x8CE4FD9C
%(N)s_F:    .long %(F)s
''' % dict(N=name, F=nxt)

SRC = '; ======== v112: record the mapped input, replay it unmapped\n' + rep('REPB', 'MAPM') + rep('REPI', 'MAPSW') + r'''
RECW3:                      ; r4 = p, r5 = mode
    mov.l w112_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf w112_go
    mov.l w112_A1F,r1
    mov.b @r1,r0
    cmp/eq #1,r0
    bf w112_go
    mov r5,r0
    cmp/eq #1,r0
    bf w112_go
    sts.l pr,@-r15
    mov.l r8,@-r15
    mov.l r9,@-r15
    mov.l r10,@-r15
    mov r4,r10
    mov.l w112_A50,r1
    mov r4,r0
    and #1,r0
    mov #1,r2
    mov.b r2,@(r0,r1)       ; no second recording (v111)
    mov.l w112_PAD,r1
    mov.w @r1,r8
    mov.w @(4,r1),r0
    mov r0,r9               ; pad words saved
    mov.l w112_MAP,r0
    jsr @r0                 ; the character's input (r4 = p)
    nop
    mov r10,r1
    shll2 r1
    mov.l w112_PAD,r2
    add r2,r1
    mov.w r0,@r1            ; for the recorder
    mov r10,r4
    mov #1,r5
    mov.l w112_REC,r0
    jsr @r0
    nop
    mov.l w112_PAD,r1
    mov.w r8,@r1
    mov r9,r0
    mov.w r0,@(4,r1)
    mov.l @r15+,r10
    mov.l @r15+,r9
    mov.l @r15+,r8
    lds.l @r15+,pr
    rts
    nop
w112_go:
    mov.l w112_F,r0
    jmp @r0
    nop
    .align 4
w112_MODE: .long 0x8CE569F4
w112_A1F:  .long 0x8CE56A1F
w112_A50:  .long 0x8CE56A50
w112_PAD:  .long 0x8CE4FD9C
w112_MAP:  .long REPB
w112_REC:  .long 0x8CB278F2
w112_F:    .long RECW2
'''
pay.SRC.append(SRC)

def build(o):
    o, labels = v111.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 20, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB11670, L['RECW2'], L['RECW3'])
    for p in v43.MAP_POOLS: put32(p, L['MAPM'], L['REPB'])
    for k in ('i3_MAP', 'i5_MAP'): v70.pconst(o, L, k, L['MAPSW'], L['REPI'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
