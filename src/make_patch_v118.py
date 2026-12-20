"""
SF3 3rd Strike DC - v118 = v117 + REPLAY keeps the recorded timing through hitstop (parry / hit / block freeze).

User 2026-12-13: after a parry the replayed dummy loses / shifts its next attack: the tape runs on while the dummy is frozen
by the parry, so the recorded gaps between attacks get shorter. New TRAINING OPTION row "REPLAY HITSTOP" (ON / OFF,
default ON, kept until power-off like the other own rows).
Tape model (ON): the tape follows the character's own unfrozen time.
- RECORDING: for every recorded frame k of character p a bit "p was in hitstop" (player +0x44 > 0, read before the game
  logic, as the recorder runs) goes into BM[p] (bitmap, CAP frames; RK[p] = frames recorded, reset when the recorder starts
  a new tape: V 0x8CE56930[p] == 0xFFFF).
- REPLAY of p (mode 3), tape frame TK[p] (reset when the pointer 0x8CE56908[p] is at the start of track p with count 0):
    frozen now, tape not frozen   -> hold: the tape does not move, p gets the last value again (count 0x8CE56928[p] + 1)
    not frozen, tape frozen       -> the tape skips its frozen frames (up to 64), then plays one frame
    otherwise                     -> one frame (both frozen = lockstep, so inputs made during a hitstop (cancels) stay)
  So a recorded combo plays as recorded, and after a parry (longer / extra freeze) the next attack keeps its recorded gap.
  Old tapes / frames past the recording = not frozen (the tape just waits during a freeze).
- OFF = the game's tape (always one frame).
Code: RHS on the pool 0x8CB11670 in front of RECW3 (v112), training only, nothing while paused (0x8CE50F1A == 0x81, as the
recorder). Page: 8 rows ATTACK DATA, HITBOX DISPLAY, FRAME DATA, INPUT DISPLAY, REPLAY HITSTOP (OPT+3), S.A.GAUGE, DEFAULT
SETTING, EXIT: OPTIN4 / WCRE4 / HVAL3 (label of row 4 = type 6 string 5, the unused DAMAGE slot).
"""
import sys, os, struct, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v57 as v57
import make_patch_v60 as v60
import make_patch_v64 as v64
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v117 as v117
import pay

VERSION = 118
BASE = base.BASE
OPT = v64.OPT
Q = pay.VAR + 0x1000            # +0 RK[2] (words), +4 TK[2] (words)
BM = pay.VAR + 0x1010           # 2 bitmaps
BMSZ = 0x700
CAP = BMSZ * 8
assert BM + 2 * BMSZ <= pay.VAR + 0x2000
DEFAULT_ROW, EXIT_ROW = 6, 7

SRC = r'''
; ======== v118: REPLAY HITSTOP
RHS:                        ; r4 = p, r5 = mode
    mov.l u118_MODE,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf u118_go
    mov.l u118_FE3,r1
    mov.b @r1,r0
    tst r0,r0
    bt u118_go
    mov.l u118_F1A,r1
    mov.b @r1,r0
    extu.b r0,r0
    mov.w u118_81,r1
    cmp/eq r1,r0
    bt u118_go              ; paused: the recorder does nothing either
    mov r5,r0
    extu.b r0,r0
    cmp/eq #1,r0
    bt u118_rec
    cmp/eq #3,r0
    bt u118_rep
u118_go:
    mov.l u118_F,r0
    jmp @r0
    nop
u118_rec:
    sts.l pr,@-r15
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov r4,r0
    and #1,r0
    mov r0,r14
    add r0,r0
    mov.l u118_V,r1
    mov.w @(r0,r1),r2
    extu.w r2,r2
    mov.l u118_FFFF,r3
    cmp/eq r3,r2
    bf u118_r1
    mov.l u118_Q,r1         ; a new tape
    mov #0,r3
    mov.w r3,@(r0,r1)
u118_r1:
    bsr u118_froz
    mov r14,r4
    mov r0,r13
    mov r14,r4
    mov #1,r5
    mov.l u118_F,r0
    jsr @r0
    nop
    mov r14,r4
    bsr u118_setb
    mov r13,r5
    bra u118_pop
    nop
u118_rep:
    mov.l u118_OPT,r1
    mov.b @(3,r1),r0
    tst r0,r0
    bt u118_go              ; REPLAY HITSTOP off
    sts.l pr,@-r15
    mov.l r14,@-r15
    mov.l r13,@-r15
    mov.l r12,@-r15
    mov r4,r0
    and #1,r0
    mov r0,r14
    add r0,r0
    mov r0,r13              ; 2p
    mov.l u118_C,r1
    mov.w @(r0,r1),r2
    extu.w r2,r2
    tst r2,r2
    bf u118_p1
    mov.l u118_PT,r1
    mov r14,r0
    shll2 r0
    mov.l @(r0,r1),r2
    mov.l u118_TRK,r3
    tst r14,r14
    bt u118_p0
    mov.w u118_LEN,r1
    add r1,r3
u118_p0:
    cmp/eq r3,r2
    bf u118_p1
    mov.l u118_TK,r1        ; the tape starts
    mov #0,r2
    mov r13,r0
    mov.w r2,@(r0,r1)
u118_p1:
    bsr u118_froz
    mov r14,r4
    mov r0,r12              ; frozen now
    bsr u118_gett
    nop
    tst r12,r12
    bt u118_nf
    tst r0,r0
    bf u118_one             ; frozen on the tape too: lockstep
    mov.l u118_TK,r1
    mov r13,r0
    mov.w @(r0,r1),r2
    tst r2,r2
    bt u118_one             ; nothing played yet
    mov.l u118_C,r1         ; hold: the same value once more
    mov.w @(r0,r1),r2
    add #1,r2
    mov.w r2,@(r0,r1)
    bsr u118_call
    nop
    bra u118_out
    nop
u118_nf:
    mov #64,r12
u118_sk:
    tst r0,r0
    bt u118_one
    bsr u118_call           ; skip a frozen tape frame
    nop
    bsr u118_tinc
    nop
    mov.l u118_MD,r1
    mov r14,r0
    mov.b @(r0,r1),r0
    cmp/eq #3,r0
    bf u118_out             ; the tape ended
    dt r12
    bt u118_one
    bsr u118_gett
    nop
    bra u118_sk
    nop
u118_one:
    bsr u118_call
    nop
    bsr u118_tinc
    nop
u118_out:
    mov.l @r15+,r12
u118_pop:
    mov.l @r15+,r13
    mov.l @r15+,r14
    lds.l @r15+,pr
    rts
    nop
u118_call:                  ; one tape frame of p = r14
    sts.l pr,@-r15
    mov r14,r4
    mov #3,r5
    mov.l u118_F,r0
    jsr @r0
    nop
    lds.l @r15+,pr
    rts
    nop
u118_tinc:
    mov.l u118_TK,r1
    mov r13,r0
    mov.w @(r0,r1),r2
    add #1,r2
    rts
    mov.w r2,@(r0,r1)
u118_gett:                  ; r0 = tape bit at TK[p]
    mov r14,r4
    mov.l u118_TK,r1
    mov r13,r0
    mov.w @(r0,r1),r5
    bra u118_getb
    nop
u118_froz:                  ; r4 = p -> r0 = 1 if p is in hitstop
    mov.l u118_P1,r1
    tst r4,r4
    bt u118_f1
    mov.w u118_46C,r2
    add r2,r1
u118_f1:
    mov #0x44,r0
    mov.b @(r0,r1),r2
    cmp/pl r2
    rts
    movt r0
u118_getb:                  ; r4 = p, r5 = frame -> r0 = bit (0 past the recording)
    mov.l u118_Q,r1
    mov r4,r0
    add r0,r0
    mov.w @(r0,r1),r2
    extu.w r2,r2
    extu.w r5,r5
    cmp/hs r2,r5
    bt u118_g0
    mov r5,r3
    shlr2 r3
    shlr r3
    mov.l u118_BM,r1
    tst r4,r4
    bt u118_g1
    mov.w u118_BMSZ,r6
    add r6,r1
u118_g1:
    add r3,r1
    mov.b @r1,r2
    mov r5,r0
    and #7,r0
    neg r0,r0
    shld r0,r2
    mov r2,r0
    rts
    and #1,r0
u118_g0:
    rts
    mov #0,r0
u118_setb:                  ; r4 = p, r5 = frozen: bit RK[p], RK[p] + 1
    mov.l u118_Q,r1
    mov r4,r0
    add r0,r0
    mov.w @(r0,r1),r2
    extu.w r2,r2
    mov.w u118_CAP,r3
    cmp/hs r3,r2
    bt u118_s9
    mov r2,r6
    add #1,r6
    mov.w r6,@(r0,r1)
    mov r2,r3
    shlr2 r3
    shlr r3
    mov.l u118_BM,r1
    tst r4,r4
    bt u118_s1
    mov.w u118_BMSZ,r6
    add r6,r1
u118_s1:
    add r3,r1
    mov r2,r0
    and #7,r0
    mov #1,r6
    shld r0,r6
    mov.b @r1,r3
    tst r5,r5
    bt u118_s2
    bra u118_s3
    or r6,r3
u118_s2:
    not r6,r6
    and r6,r3
u118_s3:
    mov.b r3,@r1
u118_s9:
    rts
    nop
u118_81:   .word 0x0081
u118_LEN:  .word 0x1C1C
u118_46C:  .word 0x046C
u118_BMSZ: .word 0x%(BMSZ)04X
u118_CAP:  .word 0x%(CAP)04X
    .align 4
u118_MODE: .long 0x8CE569F4
u118_FE3:  .long 0x8CE54FE3
u118_F1A:  .long 0x8CE50F1A
u118_F:    .long RECW3
u118_V:    .long 0x8CE56930
u118_FFFF: .long 0x0000FFFF
u118_Q:    .long 0x%(Q)08X
u118_TK:   .long 0x%(TK)08X
u118_BM:   .long 0x%(BM)08X
u118_OPT:  .long 0x%(OPT)08X
u118_C:    .long 0x8CE56928
u118_PT:   .long 0x8CE56908
u118_TRK:  .long 0x8CE1951C
u118_MD:   .long 0x8CE5692C
u118_P1:   .long 0x8CEB195C

WCRE4:                      ; r5 type, r6 row, r7 value
    mov r5,r0
    cmp/eq #6,r0
    bf wc118_v
    mov r7,r0               ; labels: row -> string of type 6
    cmp/eq #4,r0
    bf wc118_a
    bra wc118_c
    mov #5,r7               ; REPLAY HITSTOP (old DAMAGE slot)
wc118_a:
    cmp/eq #5,r0
    bf wc118_b
    bra wc118_c
    mov #4,r7               ; S.A.GAUGE
wc118_b:
    cmp/eq #%(D)d,r0
    bf wc118_d
    bra wc118_c
    mov #7,r7               ; DEFAULT SETTING
wc118_d:
    cmp/eq #%(E)d,r0
    bf wc118_c
    mov #1,r5               ; EXIT = type 1, value 4
    bra wc118_c
    mov #4,r7
wc118_v:
    add #-7,r0
    cmp/pz r0
    bf wc118_c
    mov.l wc118_T,r1
    mov.b @(r0,r1),r5
wc118_c:
    mov.l wc118_C,r0
    jmp @r0
    nop
    .align 4
wc118_T:  .long O118TYP
wc118_C:  .long 0x8CB6F3B8

HVAL3:                      ; kind 103 handler: row 4 = REPLAY HITSTOP
    mov.b @(4,r4),r0
    cmp/eq #21,r0
    bf hv118_go
    mov.w hv118_392,r0
    mov.w @(r0,r4),r0
    cmp/eq #4,r0
    bf hv118_go
    mov.l hv118_OPT,r1
    mov.b @(3,r1),r0
    add #2,r0               ; 2 OFF, 3 ON
    mov r0,r2
    mov.w hv118_214,r0
    mov.b r2,@(r0,r4)
hv118_go:
    mov.l hv118_F,r0
    jmp @r0
    nop
hv118_392: .word 0x0392
hv118_214: .word 0x0214
    .align 4
hv118_OPT: .long 0x%(OPT)08X
hv118_F:   .long HVAL2
O118MAP:  .byte 1, -1, -2, -3, -4, 0, 0, 0
O118TYP:  .byte 8, 21, 21, 21, 21, 7, 0, 0
S_RHS:    .ascii "REPLAY HITSTOP$......"
          .byte 0
    .align 4
''' % dict(BMSZ=BMSZ, CAP=CAP, Q=Q, TK=Q + 4, BM=BM, OPT=OPT, D=DEFAULT_ROW, E=EXIT_ROW)

def optin4():
    s = v64.PAGE; s = s[s.index('OPTIN2:'):s.index('; WCRE2')]
    s = re.sub(r'[ \t]*;[^\n]*', '', s).replace('OPTIN2:', 'OPTIN4:').replace('o2_', 'o118_').replace('O2MAP', 'O118MAP')
    def sub(a, b):
        nonlocal s
        assert s.count(a) == 1, a; s = s.replace(a, b)
    sub('    mov #8,r6\n', '    mov #%d,r6\n' % EXIT_ROW)
    sub('    mov #7,r2\n    cmp/ge r2,r0\n', '    mov #%d,r2\n    cmp/ge r2,r0\n' % DEFAULT_ROW)
    sub('    cmp/eq #8,r0\n    bt o118_exit\n    cmp/eq #7,r0\n', '    cmp/eq #%d,r0\n    bt o118_exit\n    cmp/eq #%d,r0\n' % (EXIT_ROW, DEFAULT_ROW))
    sub('    bra o118_ret\n    mov.b r0,@(2,r1)\n', '    mov.b r0,@(2,r1)\n    bra o118_ret\n    mov.b r0,@(3,r1)\n')
    return '; ======== v118: TRAINING OPTION with 8 rows\n' + s

pay.SRC.append(SRC + optin4())

def build(o):
    o, labels = v117.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 21, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB11670, L['RECW3'], L['RHS'])
    i = OPT + 3 - BASE; assert o[i - 3:i + 1] == b'\x01\x01\x01\x00', o[i - 3:i + 1]; o[i] = 1; ok.add(i)   # default ON
    t6 = v57.STR + 32 * 6
    put32(t6 + 20, struct.unpack_from('<I', o, t6 + 20 - BASE)[0], L['S_RHS'])
    put16(0x8CB23920, 0xE800 | 7, 0xE800 | EXIT_ROW + 1)      # 8 labels
    put16(0x8CB2394E, 0xE800 | 5, 0xE800 | DEFAULT_ROW)       # 6 values
    put16(0x8CB2398C, 0x8800 | 5, 0x8800 | DEFAULT_ROW)       # DEFAULT SETTING row
    put32(0x8CB23A44, L['WCRE3'], L['WCRE4'])
    put32(0x8CB23A48, L['OPTIN3'], L['OPTIN4'])
    put32(0x8CCC95E4, L['HVAL2'], L['HVAL3'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
