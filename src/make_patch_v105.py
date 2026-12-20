"""
SF3 3rd Strike DC - v105 = v104 + RECORDING / REPLAY work per character, and REPLAY starts from the neutral positions.

User 2026-12-12: REPLAY after a RECORDING did not start where the recording started (v97 lets REPLAY continue the fight);
both should start from neutral, and recording must work for either character.
How the game records (found 2026-12-12): the main-loop step 0x8CB11596 calls 0x8CB278F2(p, mode[p]) for p = 0, 1 BEFORE the
game logic; mode bytes 0x8CE5692C[p]: 1 = record pad word p (0x8CE4FD9C + 4p, run-length words (n-1) << 11 | pad into track p
at 0x8CE1951C + 0x1C1C * p, pointers 0x8CE56908[p]), 3 = write track p into pad word p, 2 = pad word 0, 99 = off. The
training restart (0x8CB23254 -> 0x8CB23400 row, 0x8CB274F4 init) set BOTH modes to 1 for RECORDING and BOTH to 3 for REPLAY:
the character you play was replayed too, and the DUMMY SETTING ACTION (0x8CB228DC, every frame) overwrote the dummy's replay.
Now (training, mode 0x8CE569F4 = 3):
- RECW on the pool 0x8CB11670 (0x8CB278F2, used only by 0x8CB11596): after a START switch (v98, sw = (F62 ^ A3B) & 1) the two
  pad words are swapped around the call, so track c always belongs to character c (pad word c ^ sw is the one c reads).
- RINIT on the 4 pools of the init 0x8CB274F4: RECORDING records only the character you play (F62, mode 1; the other 0) and
  keeps the other character's track (copied to SAVE before the init clears the buffer, back after; only if it was recorded:
  TV[c] = VAR+0x300+c); REPLAY replays only the dummy (F61 mode 3, F62 mode 0); the replay init 0x8CB27868 sets F62 / F61 back to the
  roles of the recording (header +0x3BFC) - RINIT keeps the current roles instead. Other modes: TV cleared (VERSUS uses the
  same buffer).
- DUMIN3 in front of DUMIN2 (v103): a dummy that is being replayed (A1F 3, its mode 3) gets no ACTION.
- RECM8 in front of RECM7 (v97, constant 0x8CD90094): confirm on row 2 = REPLAY also restarts from the neutral positions.
- TDW2 on the pool 0x8CB23350 in front of TDW (v97): the reset lock PR+2 = opponent of the training PAD (A3B), so the v74 /
  v102 lock sits on the character you play, not on the replaying dummy.
- RPW in front of SWS (v104) on the tick pools: no START switch during REPLAY (TAP flags cleared), like during RECORDING.
So: switch to 2P with START, RECORDING MODE records 2P; switch back, REPLAY plays 2P's recording while you play 1P (v106 adds
the choice to the menu rows).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v49 as v49
import make_patch_v60 as v60
import make_patch_v65 as v65
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v83 as v83
import make_patch_v104 as v104
import pay

VERSION = 105
BASE = base.BASE
RS = pay.VAR + 0x300            # +0/+1 TV (track of character c recorded), +2/+3 menu choices (v106)
SAVE = pay.VAR + 0x2000         # one track
TRK, TLEN = 0x8CE1951C, 0x1C1C
INIT_POOLS = (0x8CB1A080, 0x8CB1A400, 0x8CB23370, 0x8CB23F6C)
assert SAVE + TLEN <= 0x8CEE4000

SRC = r'''
; ======== v105: recording / replay per character
RECW:                       ; r4 = p, r5 = mode
    mov.l w105_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf w105_go
    mov.l w105_F62,r1
    mov.b @r1,r0
    mov.l w105_A3B,r1
    mov.b @r1,r1
    xor r1,r0
    tst #1,r0
    bt w105_go
    sts.l pr,@-r15
    bsr w105_sw
    nop
    mov.l w105_F,r0
    jsr @r0
    nop
    bsr w105_sw
    nop
    lds.l @r15+,pr
    rts
    nop
w105_sw:
    mov.l w105_PAD,r1
    mov.w @r1,r2
    mov.w @(4,r1),r0
    mov.w r0,@r1
    mov r2,r0
    rts
    mov.w r0,@(4,r1)
w105_go:
    mov.l w105_F,r0
    jmp @r0
    nop
    .align 4
w105_MODE: .long 0x8CE569F4
w105_F62:  .long 0x8CE50F62
w105_A3B:  .long 0x8CE56A3B
w105_PAD:  .long 0x8CE4FD9C
w105_F:    .long 0x8CB278F2

RINIT:
    mov.l i105_FE3,r1
    mov.b @r1,r0
    tst r0,r0
    bt i105_orig            ; the init does nothing
    mov.l i105_A1F,r1
    mov.b @r1,r0
    mov r0,r3
    mov.l i105_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bt i105_tr
    tst r3,r3
    bt i105_orig
    mov.l i105_RS,r1        ; VERSUS etc. record into the same buffer
    mov #0,r0
    mov.b r0,@r1
    mov.b r0,@(1,r1)
i105_orig:
    mov.l i105_F,r0
    jmp @r0
    nop
i105_tr:
    mov r3,r0
    cmp/eq #3,r0
    bt i105_rep
    cmp/eq #1,r0
    bf i105_orig
    sts.l pr,@-r15          ; ---- RECORDING
    mov.l i105_F62,r1
    mov.b @r1,r0
    and #1,r0
    xor #1,r0               ; the other character
    mov.l i105_RS,r1
    mov.b @(r0,r1),r1
    mov.l r0,@-r15
    mov.l r1,@-r15
    tst r1,r1
    bt i105_r1
    bsr i105_trk            ; r2 = its track
    nop
    mov r2,r5
    mov.l i105_SAVE,r4
    bsr i105_cpy
    nop
i105_r1:
    mov.l i105_F,r0
    jsr @r0
    nop
    mov.l @r15+,r1
    mov.l @r15+,r0
    tst r1,r1
    bt i105_r2
    mov.l r0,@-r15
    bsr i105_trk
    nop
    mov r2,r4
    mov.l i105_SAVE,r5
    bsr i105_cpy
    nop
    mov.l @r15+,r0
i105_r2:
    mov.l i105_MD,r1        ; modes: the other 0, the one you play 1
    mov #0,r2
    mov.b r2,@(r0,r1)
    xor #1,r0
    mov #1,r2
    mov.b r2,@(r0,r1)
    mov.l i105_RS,r1
    mov.b r2,@(r0,r1)       ; its track is recorded
    lds.l @r15+,pr
    rts
    nop
i105_rep:
    sts.l pr,@-r15          ; ---- REPLAY
    mov.l i105_F62,r2
    mov.b @r2,r0
    mov.l r0,@-r15          ; the roles you chose (the init 0x8CB27868 restores those of the recording)
    mov.l i105_F,r0
    jsr @r0
    nop
    mov.l @r15+,r0
    lds.l @r15+,pr
    and #1,r0
    mov.l i105_F62,r2
    mov.b r0,@r2
    xor #1,r0
    mov.l i105_F61,r2
    mov.b r0,@r2
    xor #1,r0
    mov.l i105_MD,r1
    and #1,r0
    mov #0,r2
    mov.b r2,@(r0,r1)
    xor #1,r0
    mov #3,r2
    rts
    mov.b r2,@(r0,r1)
i105_trk:                   ; r0 = character -> r2 = its track
    mov.l i105_TRK,r2
    tst r0,r0
    bt i105_t0
    mov.w i105_LEN,r1
    add r1,r2
i105_t0:
    rts
    nop
i105_cpy:                   ; r4 <- r5, TLEN bytes (longs)
    mov.w i105_LEN,r6
    shlr2 r6
i105_c1:
    mov.l @r5+,r1
    dt r6
    mov.l r1,@r4
    bf/s i105_c1
    add #4,r4
    rts
    nop
i105_LEN:  .word 0x%(TLEN)04X
    .align 4
i105_FE3:  .long 0x8CE54FE3
i105_A1F:  .long 0x8CE56A1F
i105_MODE: .long 0x8CE569F4
i105_F62:  .long 0x8CE50F62
i105_F61:  .long 0x8CE50F61
i105_MD:   .long 0x8CE5692C
i105_RS:   .long 0x%(RS)08X
i105_SAVE: .long 0x%(SAVE)08X
i105_TRK:  .long 0x%(TRK)08X
i105_F:    .long 0x8CB274F4

DUMIN3:
    mov.l d105_A1F,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf d105_go
    mov.l d105_EF9,r1
    mov.b @r1,r0
    and #1,r0
    mov.l d105_MD,r1
    mov.b @(r0,r1),r0
    cmp/eq #3,r0
    bf d105_go
    rts                     ; the dummy is being replayed
    nop
d105_go:
    mov.l d105_F,r0
    jmp @r0
    nop
    .align 4
d105_A1F: .long 0x8CE56A1F
d105_EF9: .long 0x8CE56EF9
d105_MD:  .long 0x8CE5692C
d105_F:   .long DUMIN2

RECM8:
    mov r6,r0
    cmp/eq #7,r0
    bt m105_main
    mov.l m105_F,r0
    jmp @r0
    nop
m105_main:
    sts.l pr,@-r15
    mov.l m105_F,r0
    jsr @r0                 ; RECM7 (v97) -> FRZM
    nop
    mov.l r0,@-r15
    mov.l m105_A04,r1
    mov.w @r1,r0
    extu.w r0,r0
    mov.w m105_80,r2
    cmp/eq r2,r0
    bt m105_ok
    mov.w m105_200,r2
    cmp/eq r2,r0
    bf m105_r
m105_ok:
    mov.l m105_CUR,r1
    mov.b @r1,r0
    cmp/eq #2,r0
    bf m105_r               ; not REPLAY
    mov.l m105_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf m105_r
    mov.l m105_HC,r1
    mov #1,r0
    mov.b r0,@(15,r1)       ; the restart code tears the round down first (v97 TDW)
m105_r:
    mov.l @r15+,r0
    lds.l @r15+,pr
    rts
    nop
m105_80:   .word 0x0080
m105_200:  .word 0x0200
    .align 4
m105_F:    .long RECM7
m105_A04:  .long 0x8CE56A04
m105_CUR:  .long 0x8CE56926
m105_MODE: .long 0x8CE569F4
m105_HC:   .long 0x%(HC)08X

TDW2:
    mov.l t105_HC,r1
    mov.b @(15,r1),r0
    tst r0,r0
    bf t105_menu
    mov.l t105_F,r0
    jmp @r0                 ; not the menu restart (e.g. a START + direction reset)
    nop
t105_menu:
    sts.l pr,@-r15
    mov.l t105_F,r0
    jsr @r0
    nop
    lds.l @r15+,pr
    mov.l t105_PR,r1
    mov.l t105_A3B,r2
    mov.b @r2,r2
    mov #1,r3
    xor r3,r2
    mov r0,r3
    mov r2,r0
    mov.b r0,@(2,r1)        ; opponent of the training pad
    rts
    mov r3,r0
    .align 4
t105_F:   .long TDW
t105_PR:  .long 0x%(PR)08X
t105_A3B: .long 0x8CE56A3B
t105_HC:  .long 0x%(HC)08X

RPW:
    mov.l p105_A1F,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf p105_go
    mov.l p105_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf p105_go
    mov.l p105_HC,r1
    mov #0,r0
    mov.b r0,@(2,r1)
    mov.b r0,@(3,r1)        ; no START switch while replaying
p105_go:
    mov.l p105_F,r0
    jmp @r0
    nop
    .align 4
p105_A1F:  .long 0x8CE56A1F
p105_MODE: .long 0x8CE569F4
p105_HC:   .long 0x%(HC)08X
p105_F:    .long SWS
''' % dict(TLEN=TLEN, RS=RS, SAVE=SAVE, TRK=TRK, HC=v83.HC, PR=v65.PR)
pay.SRC.append(SRC)

def build(o):
    o, labels = v104.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 19, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB11670, 0x8CB278F2, L['RECW'])
    for p in INIT_POOLS: put32(p, 0x8CB274F4, L['RINIT'])
    put32(0x8CB228E4, L['DUMIN2'], L['DUMIN3'])
    put32(0x8CD90094, L['RECM7'], L['RECM8'])
    put32(0x8CB23350, L['TDW'], L['TDW2'])
    for p in v49.POOLS: put32(p, L['SWS'], L['RPW'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
