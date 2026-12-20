"""
SF3 3rd Strike DC - v68 = v67 + rest of the menu audit (re/aud3.py, re/aud5.py press every button on every screen).

Rule everywhere: A / R (keyboard Enter) = confirm, B (Esc) = back, START opens / closes the pause. Exceptions found:
- TRAINING MENU, main page (NORMAL TRAINING and PARRYING TRAINING): B and START did nothing. Now they close the menu = start the
  fight: NORMAL MODE, or REPLAY if that mode was running (never RECORDING: it would erase the recording); parrying: PARRYING
  TRAINING if there is a recording, otherwise nothing. Like v62 only after the entrances are over.
- TRAINING MENU > EXIT (YES / NO, 0x8CB23578) ignored START and the keyboard's Enter (= START + A, exact compare); memory card
  YES / NO (0x8CB1747E) ignored START. The pause menu's YES / NO takes START, now all do.
- messages that wait for any button ("Save complete!", errors ...) took A, B, R: now START too.
TMBACK = wrapper in front of MOVEW (v62), TMYN / VMYN = entry stubs of the two dialogs.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v67 as v67
import pay

VERSION = 68
BASE = base.BASE
MOVEW = 0x8CD90020                      # v62
MSG = (0x8CB160E8, 0x8CB16572, 0x8CB16962, 0x8CB16AC8, 0x8CB170A8, 0x8CB2228A, 0x8CB24EE8)      # "any button" masks
SRC = r'''
; ======== v68: TMBACK(r4 = new presses / repeats, r5, r6 = last row (7 normal, 5 parrying), r7) -> MOVEW
TMBACK:
    extu.w r4,r0
    mov.w tb_500,r1
    tst r1,r0
    bt tb_go
    mov.w tb_280,r1
    tst r1,r0
    bf tb_go
    mov #0,r4
    mov.l tb_RDY,r1
    mov.w @r1,r2
    mov #2,r3
    cmp/ge r3,r2
    bf tb_go                ; entrances still running
    mov.l tb_A36,r1
    mov.b @r1,r2            ; is there a recording?
    mov r6,r0
    cmp/eq #7,r0
    bt tb_norm
    tst r2,r2
    bt tb_go
    bra tb_set
    mov #1,r3
tb_norm:
    tst r2,r2
    bt/s tb_set
    mov #0,r3
    mov.l tb_A1F,r1
    mov.b @r1,r0
    cmp/eq #3,r0
    bf tb_set
    mov #2,r3
tb_set:
    mov.l tb_CUR,r1
    mov.b r3,@r1
    mov.w tb_080,r4
tb_go:
    mov.l tb_MOV,r0
    jmp @r0
    nop

; YNST(r0 = player): START just pressed -> A in the menu word; returns r3 = address, r2 = old value
YNST:
    extu.b r0,r0
    shll r0
    mov.l tb_A24,r1
    mov.w @(r0,r1),r1
    not r1,r1
    mov.l tb_A20,r3
    add r0,r3
    mov.w @r3,r2
    and r2,r1
    mov.w tb_400,r0
    tst r0,r1
    bt yn_r
    mov.w tb_080,r0
    mov.w r0,@r3
yn_r:
    rts
    nop

TMYN:
    sts.l pr,@-r15
    mov.l tb_A3B,r1
    bsr YNST
    mov.b @r1,r0
    mov.l r3,@-r15
    bsr tm_org
    mov.l r2,@-r15
    bra yn_end
    nop
tm_org:                     ; the replaced start of 0x8CB23578
    mov.l r14,@-r15
    mov.l r12,@-r15
    mov.l r11,@-r15
    mov.l r10,@-r15
    sts.l pr,@-r15
    mov.l tb_TMO,r1
    jmp @r1
    add #-8,r15

VMYN:
    sts.l pr,@-r15
    bsr YNST
    mov r4,r0
    mov.l r3,@-r15
    bsr vm_org
    mov.l r2,@-r15
yn_end:                     ; r0 = result of the dialog
    mov.l @r15+,r2
    mov.l @r15+,r3
    mov.w r2,@r3
    lds.l @r15+,pr
    rts
    nop
vm_org:                     ; the replaced start of 0x8CB1747E
    exts.w r4,r6
    mov.l tb_A24,r0
    shll r6
    mov.l r14,@-r15
    mov.l tb_VMO,r1
    jmp @r1
    exts.w r4,r4
tb_500: .word 0x0500
tb_280: .word 0x0280
tb_400: .word 0x0400
tb_080: .word 0x0080
    .align 4
tb_RDY: .long 0x8CE5A098
tb_A36: .long 0x8CE56A36
tb_A1F: .long 0x8CE56A1F
tb_CUR: .long 0x8CE56926
tb_MOV: .long 0x%08X
tb_A20: .long 0x8CE56A20
tb_A24: .long 0x8CE56A24
tb_A3B: .long 0x8CE56A3B
tb_TMO: .long 0x8CB23584
tb_VMO: .long 0x8CB17488
''' % MOVEW
pay.SRC.append(SRC)

def build(o):
    o, labels = v67.build(o)
    assert labels.get('MOVEW', MOVEW) == MOVEW
    prev = o
    o, L = pay.install(o, {k: v for k, v in labels.items() if not 0x8CED0000 <= v < 0x8CEE0000})
    v67.same_payload(labels, L)
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(0x8CB2324C, MOVEW, L['TMBACK'])
    put32(0x8CB23D64, MOVEW, L['TMBACK'])
    def stub(a, old, f):
        i = a - BASE; n = 2 * len(old)
        assert struct.unpack_from('<%dH' % len(old), o, i) == old, [hex(x) for x in struct.unpack_from('<%dH' % len(old), o, i)]
        k = (a + 6 + 2) & ~3                 # pool
        c = struct.pack('<HHH', 0xD000 | (k - ((a & ~3) + 4)) // 4, 0x402B, 0x0009); c += b'\x09\x00' * ((k - a - 6) // 2) + struct.pack('<I', f)
        assert len(c) <= n; c += b'\x09\x00' * ((n - len(c)) // 2)
        o[i:i + n] = c; ok.update(range(i, i + n))
    stub(0x8CB23578, (0x2FE6, 0x2FC6, 0x2FB6, 0x2FA6, 0x4F22, 0x7FF8), L['TMYN'])
    stub(0x8CB1747E, (0x664F, 0xD02C, 0x4600, 0x2FE6, 0x644F), L['VMYN'])
    for a in MSG: put16(a, 0x0380, 0x0780)
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
