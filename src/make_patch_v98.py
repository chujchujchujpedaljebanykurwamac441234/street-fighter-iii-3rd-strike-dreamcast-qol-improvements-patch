"""
SF3 3rd Strike DC - v98 = v97 + a short START press in TRAINING switches the character you control (line at the bottom).

User 2026-12-12: the short START is free now (v92); it should change the active player, with a line like the reset line.
Meaning: the pad that trains takes over the other character, the character it had becomes the dummy (DUMMY SETTING, a second
pad, the position reset, the input lists ... all follow the new roles).
- Roles: the game keeps the trainee in 0x8CE50F62 and the dummy in 0x8CE50F61 / 0x8CE56EF9 (the dummy's ACTION), the training
  pad in 0x8CE56A3B (not changed). Switched = F62 != A3B.
- MAPSW = MAPX (battle mapper, v69) for the pad of a player: in TRAINING (mode 0x8CE569F4 = 3) player p reads pad
  p ^ (F62 ^ A3B). Used by MAPH (v74 constant mh_F: the game's input for both characters) and by the input lists (v77
  i3_MAP, v95 i5_MAP: the list of a character shows what its controller does).
- SWT in front of MMT (v97) on the tick pools: a short START (v82 TAP of either pad) in the training fight (task 10.1,
  mode 3, not frozen, no reset running, not in RECORDING MODE 0x8CE56A1F 1 / 2) swaps F61 / F62, sets EF9 = F61 and
  WHO 0x8CE568AE / 0x8CE56A33 = F62, then shows "NOW PLAYING AS 1P / 2P" in row 27 for 100 ticks (HC+22; the v91 reset
  line stops).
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
import make_patch_v97 as v97
import pay

VERSION = 98
BASE = base.BASE
HC = v83.HC
TIME = 100
TXT = 'NOW PLAYING AS 1P'

SRC = r'''
; ======== v98: short START = the other character
MAPSW:
    mov.l sw98_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf sw98_go
    mov.l sw98_F62,r1
    mov.b @r1,r0
    mov.l sw98_A3B,r1
    mov.b @r1,r1
    xor r1,r0
    and #1,r0
    xor r0,r4
sw98_go:
    mov.l sw98_F,r0
    jmp @r0
    nop
    .align 4
sw98_MODE: .long 0x8CE569F4
sw98_F62:  .long 0x8CE50F62
sw98_A3B:  .long 0x8CE56A3B
sw98_F:    .long MAPX

SWT:
    sts.l pr,@-r15
    mov.l r4,@-r15
    mov.l st98_HC,r2
    mov.b @(2,r2),r0
    mov r0,r3
    mov.b @(3,r2),r0
    or r0,r3
    tst r3,r3
    bt st98_tick            ; no short START
    mov.l st98_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf st98_tick
    mov.l st98_TASK,r1
    mov.b @(8,r1),r0
    cmp/eq #10,r0
    bf st98_tick
    mov.b @(9,r1),r0
    cmp/eq #1,r0
    bf st98_tick            ; not the running fight
    mov.b @(4,r2),r0
    tst r0,r0
    bf st98_tick            ; frozen
    mov.l st98_PR,r1
    mov.b @r1,r0
    tst r0,r0
    bf st98_tick            ; a reset is running
    mov.l st98_A1F,r1
    mov.b @r1,r0
    cmp/eq #1,r0
    bt st98_tick
    cmp/eq #2,r0
    bt st98_tick            ; RECORDING MODE
    mov.l st98_F61,r1
    mov.b @r1,r3            ; old dummy = new trainee
    mov.l st98_F62,r4
    mov.b @r4,r0            ; old trainee = new dummy
    mov.b r0,@r1
    mov.b r3,@r4
    mov.l st98_EF9,r1
    mov.b r0,@r1
    mov.l st98_WHO,r1
    mov.b r3,@r1
    mov.l st98_A33,r1
    mov.b r3,@r1
    mov.l st98_LN,r1
    mov #%(TIME)d,r0
    mov.b r0,@r1            ; the line
    mov #0,r0
    mov.b r0,@(9,r2)        ; no reset line now
st98_tick:
    mov.l @r15,r4
    mov.l st98_F,r0
    jsr @r0                 ; MMT (v97) -> RSTX -> FZT4 -> the tick
    nop
    mov.l r0,@-r15
    mov.l st98_LN,r2
    mov.b @r2,r0
    extu.b r0,r0
    tst r0,r0
    bt st98_ret
    mov.l st98_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf st98_off
    mov.l st98_SCN,r1
    mov.w @r1,r0
    mov.w st98_22,r1
    cmp/eq r1,r0
    bf st98_off             ; not the fight
    mov.l st98_F1A,r1
    mov.b @r1,r0
    tst r0,r0
    bf st98_ret             ; paused / frozen: the line waits
    mov.l st98_SKIP,r1
    mov.b @r1,r0
    tst r0,r0
    bf st98_ret
    mov.b @r2,r0
    add #-1,r0
    mov.b r0,@r2
    mova st98_T,r0
    mov r0,r7
    mov.l st98_F62,r1
    mov.b @r1,r1
    add #49,r1
    mov #%(DIG)d,r0
    mov.b r1,@(r0,r7)
    mov #%(X)d,r4
    mov #27,r5
    mov #25,r6
    mov.l st98_TXT,r0
    jsr @r0
    nop
    bra st98_ret
    nop
st98_off:
    mov #0,r0
    mov.b r0,@r2
st98_ret:
    mov.l @r15+,r0
    add #4,r15
    lds.l @r15+,pr
    rts
    nop
st98_22:  .word 0x0202
    .align 4
st98_HC:   .long 0x%(HC)08X
st98_LN:   .long 0x%(LN)08X
st98_MODE: .long 0x8CE569F4
st98_TASK: .long 0x8CE17868
st98_PR:   .long 0x%(PR)08X
st98_A1F:  .long 0x8CE56A1F
st98_F61:  .long 0x8CE50F61
st98_F62:  .long 0x8CE50F62
st98_EF9:  .long 0x8CE56EF9
st98_WHO:  .long 0x8CE568AE
st98_A33:  .long 0x8CE56A33
st98_F:    .long MMT
st98_SCN:  .long 0x8CE54F8E
st98_F1A:  .long 0x8CE50F1A
st98_SKIP: .long 0x8CE17E84
st98_TXT:  .long 0x8CB3635E
st98_T:    .ascii "%(TXT)s"
    .byte 0
    .align 4
''' % dict(HC=HC, LN=HC + 22, PR=v65.PR, TIME=TIME, TXT=TXT, DIG=TXT.index('1P'), X=(48 - len(TXT)) // 2)
pay.SRC.append(SRC)

def build(o):
    o, labels = v97.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 15, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for k in ('mh_F', 'i3_MAP', 'i5_MAP'): v70.pconst(o, L, k, L['MAPX'], L['MAPSW'])
    for p in v49.POOLS: put32(p, L['MMT'], L['SWT'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
