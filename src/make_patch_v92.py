"""
SF3 3rd Strike DC - v92 = v91 + FREEZE FRAME is a row of the TRAINING MENU; new controls while frozen.

User request 2026-12-12 evening: the freeze should not start with a short START press any more (it was easy to hit a position
reset instead, START + direction); it becomes an item of the TRAINING MENU (the menu still opens with START held ~1 s).
While frozen every button and direction goes to the game (all specials and moves can be put in frame by frame):
  START pressed            one frame forward
  START held               after DELAY frames one frame every RATE frames (as v89 with A)
  LK + MP + HK + START     all held together (assigned buttons, BUTTON CONFIG of that pad, extra buttons too): back to the
                           game; the game runs again once every button is released (so nothing comes out as an attack)
  START + direction and START held do nothing while frozen (no reset, no menu): leave the freeze first.
Two text lines at the bottom (rows 26 / 27) while frozen.

TRAINING MENU main page (NORMAL TRAINING): 9 rows, FREEZE FRAME = row 7 above EXIT (row 8):
- FRZI on pool 0x8CB231A8 (item creator 0x8CB6F3B8, only the main page loop): for row 7 it creates FREEZE FRAME (type 0
  string 7: the table entry 0x8CD44974 now points to "FREEZE FRAME") and EXIT as row 8 (type 1 string 4 = "EXIT" of DUMMY
  SETTING, same look), 16 px lower.
- FRZM in place of the cursor function 0x8CB2053A behind MOVEW (v62 constant M_MOV): last row 7 -> 8; a confirm (A / R) on
  row 7 once the entrances are over -> cursor 0 (the game starts the fight as NORMAL MODE) + pending flag HC+12.
- 0x8CB23228 cmp/eq #7 -> #8 (confirm on row 8 = EXIT), 0x8CB23392 mov #7 -> #8 (EXIT dialog returns to row 8).
- FZT4 (in place of FZT3 behind RSTX, constant rx_F): the TAP of v82 does nothing; the pending flag freezes the fight in the
  first tick it runs (task 10 / 1).
- PRS6 in front of PRS5 (v84, pool 0x8CB229B8): while frozen PRS5 / PRS4 get no START press (no reset) and a held START
  marks the hold counter done (no menu, no TAP when it is released after the freeze).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v65 as v65
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v82 as v82
import make_patch_v83 as v83
import make_patch_v91 as v91
import pay

VERSION = 92
BASE = base.BASE
HC = v83.HC                 # +4 FZ, +5 step pad + 1, +6 saved battle word, +8 repeat counter, +12 pending (v92)
DELAY, RATE = 15, 2
TXT1 = 'START: NEXT FRAME   HOLD START: PLAY'
TXT2 = 'LK+MP+HK+START: RESUME'
TX1, TX2 = (48 - len(TXT1)) // 2, (48 - len(TXT2)) // 2
COMBO = 0x2A0               # LK 0x80 + MP 0x20 + HK 0x200 (action bits of the battle mapper)
STR7 = 0x8CD44974           # string table type 0 entry 7 (was "EXIT" 0x8CCD3570)

SRC = r'''
; ======== v92: freeze from the TRAINING MENU, START steps / plays, LK+MP+HK+START resumes
FZT4:
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l r8,@-r15
    mov.l r9,@-r15
    mov.l z4_HC,r9
    mov #0,r0
    mov.b r0,@(5,r9)        ; no step in this tick
    mov.w r0,@(2,r9)        ; START taps (v82) do nothing now
    mov.l z4_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf z4_offm
    mov.l z4_SCN,r1
    mov.w @r1,r0
    mov.w z4_22,r1
    cmp/eq r1,r0
    bf z4_off
    mov.l z4_PR,r1
    mov.w @r1,r0
    tst r0,r0
    bf z4_off               ; a position reset is running
    mov.l z4_TASK,r1
    mov.b @(8,r1),r0
    cmp/eq #10,r0
    bf z4_menu
    mov.b @(9,r1),r0
    cmp/eq #1,r0
    bf z4_menu
    mov.b @(4,r9),r0
    tst r0,r0
    bf z4_on
    mov.b @(12,r9),r0       ; FREEZE FRAME chosen in the TRAINING MENU
    tst r0,r0
    bt z4_go
    mov #0,r0
    mov.b r0,@(12,r9)
    mov #1,r0
    bra z4_set
    mov.b r0,@(4,r9)
z4_on:
    cmp/eq #2,r0
    bt z4_wait
    mov #0,r8
z4_cl:                      ; LK + MP + HK + START held on a pad: back to the game
    mov.l z4_PAD,r1
    mov r8,r0
    shll2 r0
    mov.w @(r0,r1),r0
    mov.w z4_400,r1
    tst r1,r0
    bt z4_cn
    mov.l z4_MAP,r0
    jsr @r0
    mov r8,r4
    mov.w z4_CMB,r1
    and r1,r0
    cmp/eq r1,r0
    bt z4_res
z4_cn:
    add #1,r8
    mov r8,r0
    cmp/eq #2,r0
    bf z4_cl
    mov.l z4_PAD,r1         ; START pressed now: one frame
    mov #0,r5
z4_pl:
    mov.w @r1,r2
    mov.w @(2,r1),r0
    not r0,r0
    and r0,r2
    mov.w z4_400,r0
    tst r0,r2
    bf z4_a
    add #4,r1
    add #1,r5
    mov r5,r0
    cmp/eq #2,r0
    bf z4_pl
    mov.l z4_PAD,r1         ; START held: frames one after another
    mov #0,r5
z4_hl:
    mov.w @r1,r2
    mov.w z4_400,r0
    tst r0,r2
    bf z4_hd
    add #4,r1
    add #1,r5
    mov r5,r0
    cmp/eq #2,r0
    bf z4_hl
    bra z4_set
    nop
z4_hd:
    mov.b @(8,r9),r0
    add #-1,r0
    cmp/pl r0
    bt/s z4_set
    mov.b r0,@(8,r9)
    mov #%(RATE)d,r0
    bra z4_step
    mov.b r0,@(8,r9)
z4_a:
    mov #%(DELAY)d,r0
    mov.b r0,@(8,r9)
z4_step:
    mov r5,r0
    add #1,r0
    bra z4_set
    mov.b r0,@(5,r9)        ; step pad + 1
z4_res:
    mov #2,r0
    mov.b r0,@(4,r9)
z4_wait:
    mov.l z4_PAD,r1         ; resuming: frozen until no button is held on either pad
    mov.w @r1,r2
    mov.w @(4,r1),r0
    or r0,r2
    mov.w z4_FFF0,r0
    tst r0,r2
    bf z4_set
    mov #0,r0
    mov.b r0,@(4,r9)
z4_clr:
    mov.l z4_F1A,r1
    mov #0,r0
    bra z4_go
    mov.b r0,@r1
z4_offm:
    mov #0,r0
    mov.b r0,@(12,r9)       ; left TRAINING: no pending freeze
z4_off:
    mov.b @(4,r9),r0
    tst r0,r0
    bt z4_go
    mov #0,r0
    bra z4_clr
    mov.b r0,@(4,r9)
z4_menu:
    mov #0,r0
    bra z4_go
    mov.b r0,@(4,r9)
z4_set:
    mov.b @(5,r9),r0
    tst r0,r0
    bf z4_stp
    mov.l z4_F1A,r1
    mov #0x81,r0
    bra z4_go
    mov.b r0,@r1
z4_stp:
    add #-1,r0
    shll2 r0
    mov.l z4_BP,r1
    add r0,r1
    mov.w @r1,r0
    mov.w r0,@(6,r9)        ; battle word saved
    mov.w z4_MSK,r2
    and r2,r0
    mov.w r0,@r1            ; everything but START this frame
    mov.l z4_F1A,r1
    mov #0,r0
    mov.b r0,@r1
    mov.l z4_E87,r1
    mov #1,r0
    mov.b r0,@r1            ; one logic frame
z4_go:
    mov.l @(8,r15),r4
    mov.l z4_F,r0
    jsr @r0
    nop
    mov.l r0,@-r15
    mov.b @(5,r9),r0
    tst r0,r0
    bt z4_ns
    add #-1,r0
    shll2 r0
    mov.l z4_BP,r1
    add r0,r1
    mov.w @(6,r9),r0
    mov.w r0,@r1            ; battle word back
    mov.l z4_F1A,r1
    mov #0x81,r0
    mov.b r0,@r1            ; frozen again
z4_ns:
    mov.b @(4,r9),r0
    tst r0,r0
    bt z4_ret
    mov.l z4_SKIP,r1
    mov.b @r1,r0
    tst r0,r0
    bf z4_ret
    mov #%(TX1)d,r4
    mov #26,r5
    mov #25,r6
    mov.l z4_T1,r7
    mov.l z4_TXT,r0
    jsr @r0
    nop
    mov #%(TX2)d,r4
    mov #27,r5
    mov #25,r6
    mov.l z4_T2,r7
    mov.l z4_TXT,r0
    jsr @r0
    nop
z4_ret:
    mov.l @r15+,r0
    mov.l @r15+,r9
    mov.l @r15+,r8
    add #4,r15
    lds.l @r15+,pr
    rts
    nop
z4_22:   .word 0x0202
z4_400:  .word 0x0400
z4_CMB:  .word 0x%(COMBO)04X
z4_FFF0: .word 0xFFF0
z4_MSK:  .word 0xFBFF
    .align 4
z4_HC:   .long 0x%(HC)08X
z4_MODE: .long 0x8CE569F4
z4_SCN:  .long 0x8CE54F8E
z4_PR:   .long 0x%(PR)08X
z4_TASK: .long 0x8CE17868
z4_PAD:  .long 0x8CE4FDF8
z4_BP:   .long 0x8CE4FD9C
z4_F1A:  .long 0x8CE50F1A
z4_E87:  .long 0x8CE17E87
z4_SKIP: .long 0x8CE17E84
z4_MAP:  .long MAPX
z4_F:    .long TKW2
z4_TXT:  .long 0x8CB3635E
z4_T1:   .long T_FZ4A
z4_T2:   .long T_FZ4B
T_FZ4A:  .ascii "%(TXT1)s"
    .byte 0
T_FZ4B:  .ascii "%(TXT2)s"
    .byte 0
T_FRZ:   .ascii "FREEZE FRAME"
    .byte 0
    .align 4

; PRS6(r4 = player): training "did player r4 ask for the pause / a reset"; while frozen: neither
PRS6:
    mov.l p6_HC,r1
    mov.b @(4,r1),r0
    tst r0,r0
    bf p6_fz
    mov.l p6_F,r0
    jmp @r0                 ; v84 PRS5 -> v82 PRS4
    nop
p6_fz:
    sts.l pr,@-r15
    mov.l r8,@-r15
    mov.l r9,@-r15
    mov r4,r8
    add r4,r1               ; hold counter of this player
    mov.l p6_PAD,r9
    mov r4,r0
    shll2 r0
    add r0,r9
    mov.w @r9,r0
    mov.w p6_400,r2
    tst r2,r0
    bt p6_q
    mov #%(HOLD)d,r0
    mov.b r0,@r1            ; START held while frozen: counted as done (no menu, no TAP)
p6_q:
    mov.w @(2,r9),r0
    mov.l r0,@-r15
    or r2,r0
    mov.w r0,@(2,r9)        ; no START press: no reset, and the counter above means no menu (PRS5: pads that are there)
    mov.l p6_G,r0
    jsr @r0
    mov r8,r4
    mov r0,r1
    mov.l @r15+,r0
    mov.w r0,@(2,r9)
    mov r1,r0
    mov.l @r15+,r9
    mov.l @r15+,r8
    lds.l @r15+,pr
    rts
    nop
p6_400:  .word 0x0400
    .align 4
p6_HC:   .long 0x%(HC)08X
p6_PAD:  .long 0x8CE4FDF8
p6_F:    .long PRS5
p6_G:    .long PRS5

; FRZI: item creator of the TRAINING MENU main page loop; row 7 = FREEZE FRAME + EXIT as row 8
FRZI:
    mov r6,r0
    cmp/eq #7,r0
    bt fi_7
    mov.l fi_F,r0
    jmp @r0
    nop
fi_7:
    sts.l pr,@-r15
    mov.l r14,@-r15
    mov r15,r14
    add #-16,r15
    mov.l @(8,r14),r0
    mov.l r0,@r15
    mov.l @(12,r14),r0
    mov.l r0,@(4,r15)
    mov.l @(16,r14),r0
    mov.l r0,@(8,r15)
    mov.l @(20,r14),r0
    mov.l r0,@(12,r15)
    mov.l fi_F,r0
    jsr @r0                 ; row 7, type 0 string 7 = FREEZE FRAME
    nop
    mov.l @(8,r15),r0
    add #16,r0
    mov.l r0,@(8,r15)       ; y of the next row
    mov #0,r4
    mov #1,r5
    mov #8,r6
    mov #4,r7
    mov.l fi_F,r0
    jsr @r0                 ; row 8, type 1 string 4 = EXIT
    nop
    add #16,r15
    mov.l @r15+,r14
    lds.l @r15+,pr
    rts
    nop
    .align 4
fi_F:    .long 0x8CB6F3B8

; FRZM: cursor move of the main pages (behind MOVEW); NORMAL TRAINING page (last row 7) -> 9 rows, confirm on FREEZE FRAME
FRZM:
    mov r6,r0
    cmp/eq #7,r0
    bt fm_n
    mov.l fm_F,r0
    jmp @r0
    nop
fm_n:
    sts.l pr,@-r15
    mov.l fm_F,r0
    jsr @r0
    mov #8,r6
    mov.l r0,@-r15
    mov.l fm_A04,r1
    mov.w @r1,r0
    extu.w r0,r0
    mov.w fm_80,r2
    cmp/eq r2,r0
    bt fm_ok
    mov.w fm_200,r2
    cmp/eq r2,r0
    bf fm_r
fm_ok:
    mov.l fm_CUR,r1
    mov.b @r1,r0
    cmp/eq #7,r0
    bf fm_r
    mov.l fm_RDY,r2
    mov.w @r2,r0
    cmp/pl r0
    bf fm_r                 ; entrances still running (0 / 1: MOVEW only blocks rows 0..2)
    mov #1,r2
    cmp/gt r2,r0
    bf fm_r
    mov #0,r0
    mov.b r0,@r1            ; the game starts the fight as NORMAL MODE
    mov.l fm_HC,r1
    mov #1,r0
    mov.b r0,@(12,r1)       ; ... frozen in its first tick
fm_r:
    mov.l @r15+,r0
    lds.l @r15+,pr
    rts
    nop
fm_80:   .word 0x0080
fm_200:  .word 0x0200
    .align 4
fm_F:    .long 0x8CB2053A
fm_A04:  .long 0x8CE56A04
fm_CUR:  .long 0x8CE56926
fm_RDY:  .long 0x8CE5A098
fm_HC:   .long 0x%(HC)08X
''' % dict(HC=HC, PR=v65.PR, RATE=RATE, DELAY=DELAY, TX1=TX1, TX2=TX2, TXT1=TXT1, TXT2=TXT2, COMBO=COMBO, HOLD=v82.HOLD)
pay.SRC.append(SRC)

def build(o):
    o, labels = v91.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 9, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    v70.pconst(o, L, 'rx_F', L['FZT3'], L['FZT4'])
    put32(0x8CB229B8, L['PRS5'], L['PRS6'])
    put32(0x8CB231A8, 0x8CB6F3B8, L['FRZI'])
    put32(0x8CD90094, 0x8CB2053A, L['FRZM'])      # v62 MOVEW constant M_MOV
    put32(STR7, 0x8CCD3570, L['T_FRZ'])
    put16(0x8CB23228, 0x8807, 0x8808)       # cmp/eq #7,r0 -> #8: confirm on row 8 = EXIT
    put16(0x8CB23392, 0xE207, 0xE208)       # mov #7,r2 -> #8: the EXIT dialog returns to row 8
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
