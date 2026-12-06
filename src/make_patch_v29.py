"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v29 = v28 + HANDICAP(VS) row
removed from OPTION > GAME OPTION (handicap screen is gone since v26-v28).
GAME OPTION = menu sub-screen 9 (0x8CB1E6C0, table 0x8CCB969C): rows 0..9 = DIFFICULTY, TIME LIMIT,
ROUNDS(1P), ROUNDS(VS), DAMAGE LEVEL, HANDICAP(VS), PLAYER1(VS), PLAYER2(VS), DEFAULT SETTING, EXIT;
values 0x8CE569A4[row] (rows 0..7), shared cursor 0x8CE56926.
  labels  (creator 0x8CB64238, kind 61, id 80+row, string/layout index 23+row): pool 0x8CB1E830 ->
          LBLW: skip id 85; layout 0x8CCBC910 entries 29..32 (game option only) <- old 28..31
  values  (creator 0x8CB64A74, kind 64, id 90+row, layout 0x8CCBCA0C[row+1] from stack arg +8):
          pool 0x8CB1E840 -> VALW: skip id 95, ids 96/97 use the layout of the row above
  0x8CB1E7AC  mov #10,r2 -> #9 (slide-in counter 0x8CE56935 = number of labels)
  cursor  0x8CB2053A (move) via pool 0x8CB1E990 -> CURW: landing on row 5 jumps to 6 / 4
Code in FREE2 after the v25 code (0x8CB93E20..0x8CB93F4A).
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v28 as v28

VERSION = 29
BASE = base.BASE
ORG = 0x8CB93E20
SRC = r'''
LBLW:
    mov r5,r0
    cmp/eq #85,r0
    bt w_skip
    mov.l K_LBL,r0
    jmp @r0
    nop
VALW:
    mov r4,r0
    cmp/eq #95,r0
    bt w_skip
    mov #96,r1
    cmp/ge r1,r4
    bf v_go
    mov.l @(8,r15),r1
    add #-1,r1
    mov.l r1,@(8,r15)
v_go:
    mov.l K_VAL,r0
    jmp @r0
    nop
w_skip:
    rts
    mov #0,r0
CURW:
    sts.l pr,@-r15
    mov.l K_CUR,r1
    mov.b @r1,r0
    mov.l r0,@-r15
    mov.l K_MOVE,r0
    jsr @r0
    nop
    mov.l @r15+,r2
    mov r0,r6
    mov.l K_CUR,r1
    mov.b @r1,r0
    cmp/eq #5,r0
    bf c_done
    mov r2,r0
    cmp/eq #4,r0
    mov #4,r3
    bf c_set
    mov #6,r3
c_set:
    mov.b r3,@r1
c_done:
    mov r6,r0
    lds.l @r15+,pr
    rts
    nop
    .align 4
K_LBL:  .long 0x8CB64238
K_VAL:  .long 0x8CB64A74
K_CUR:  .long 0x8CE56926
K_MOVE: .long 0x8CB2053A
'''

def build(o):
    o, labels = v28.build(o)
    o = bytearray(o)
    def rd32(a): return struct.unpack('<I', o[a - BASE:a - BASE + 4])[0]
    def wr32(a, old, new):
        assert rd32(a) == old, 'unexpected %08X' % a
        o[a - BASE:a - BASE + 4] = struct.pack('<I', new)
    blobs, l = assemble({ORG: SRC})
    blob = blobs[ORG]
    assert ORG + len(blob) <= 0x8CB93F4A
    assert all(b == p for b, p in zip(o[ORG - BASE:ORG - BASE + len(blob)], open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()[ORG - BASE:ORG - BASE + len(blob)])), 'FREE2 tail already used'
    o[ORG - BASE:ORG - BASE + len(blob)] = blob
    wr32(0x8CB1E830, 0x8CB64238, l['LBLW'])
    wr32(0x8CB1E840, 0x8CB64A74, l['VALW'])
    wr32(0x8CB1E990, 0x8CB2053A, l['CURW'])
    k = 0x8CB1E7AC - BASE
    assert o[k:k + 2] == bytes.fromhex('0ae2'); o[k] = 9
    T = 0x8CCBC910
    old = [o[T - BASE + 4 * i:T - BASE + 4 * i + 4] for i in range(28, 33)]
    assert struct.unpack('<hh', old[1]) == (-80, 76) and struct.unpack('<hh', old[4]) == (-56, 28)
    for i in range(29, 33): o[T - BASE + 4 * i:T - BASE + 4 * i + 4] = old[i - 29]
    labels.update(l)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
