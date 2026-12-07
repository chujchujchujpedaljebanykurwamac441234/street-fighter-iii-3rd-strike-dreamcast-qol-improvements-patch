"""
SF3 3rd Strike DC - v47 = v46 + keyboard Enter accepts in the pause YES/NO dialog (e.g. QUIT TRAINING?).

Dialog handler 0x8CB20C90 (bra from 0x8CB20C7A, pools 0x8CB22CB0, 0x8CB25548) reads the pausing player's
menu word A20/A24 itself (not via REP) and compares exactly (4, 8, 0x80, 0x100, 0x200, 0x400): Enter 0x480 failed.
Entry -> KYN: for a keyboard pauser whose A20 has A, Start is cleared in A20 while the handler runs, then the
word is restored. Displaced head (6 instrs) runs in KYNO, which continues at 0x8CB20C9C.
Code after v46 in 0x8CB2E9AC..0x8CB2EA92.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
from sh4asm import assemble
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v46 as v46

VERSION = 47
BASE = base.BASE
YN = 0x8CB20C90
SRC = r'''
KYN:
    sts.l pr,@-r15
    mov.l Y_PAUS,r1
    mov.b @r1,r6
    extu.b r6,r6
    mov.l Y_A20,r7
    add r6,r7
    add r6,r7
    mov.w @r7,r2
    mov.l r7,@-r15
    mov.l r2,@-r15
    mov.l Y_KPL,r1
    add r6,r1
    mov.b @r1,r1
    tst r1,r1
    bt y_call
    mov r2,r0
    tst #0x80,r0
    bt y_call
    mov.w Y_NST,r1
    and r1,r0
    mov.w r0,@r7
y_call:
    mov.l Y_ORIG,r0
    jsr @r0
    nop
    mov.l @r15+,r2
    mov.l @r15+,r7
    mov.w r2,@r7
    lds.l @r15+,pr
    rts
    nop
KYNO:
    mov.l r14,@-r15
    sts.l pr,@-r15
    add #-4,r15
    mov.l Y_PAUS,r3
    mov.l Y_A24,r0
    mov.b @r3,r5
    mov.l Y_BACK,r1
    jmp @r1
    nop
Y_NST:  .word 0xFBFF
    .align 4
Y_PAUS: .long 0x8CE568AE
Y_A20:  .long 0x8CE56A20
Y_A24:  .long 0x8CE56A24
Y_KPL:  .long %d
Y_ORIG: .long KYNO
Y_BACK: .long 0x8CB20C9C
'''
HEAD = bytes.fromhex('e62f224ffc7f1fd31fd03065')

def build(o):
    o, labels = v46.build(o)
    prev = o
    o = bytearray(o)
    orig = open(os.path.join(HERE, 'files', '1ST_READ.BIN'), 'rb').read()
    def off(a): return a - BASE
    lo = (labels['KSB'] + 32 + 3) & ~3; hi = v46.R_I[1]
    blobs, L = assemble({lo: SRC % labels['KPL']})
    b = blobs[lo]
    assert o[off(lo):off(hi)] == orig[off(lo):off(hi)], 'space used'
    assert lo + len(b) <= hi, hex(lo + len(b))
    o[off(lo):off(lo) + len(b)] = b
    print('blob %08X..%08X (limit %08X)' % (lo, lo + len(b), hi))
    assert bytes(o[off(YN):off(YN) + 12]) == HEAD, bytes(o[off(YN):off(YN) + 12]).hex()
    # mov.l @(1,pc),r0 ; jmp @r0 ; nop ; nop ; .long KYN   (literal at YN + 8, 4-aligned)
    assert (YN + 8) % 4 == 0
    o[off(YN):off(YN) + 12] = struct.pack('<HHHHI', 0xD001, 0x402B, 0x0009, 0x0009, L['KYN'])
    ok = set(range(off(YN), off(YN) + 2))
    v43.DEAD_SRC[:] = [v46.R_I]
    v43.check_refs(prev, o, ok)
    labels.update(L)
    return bytes(o), labels

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
