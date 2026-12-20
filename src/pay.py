"""
SF3 3rd Strike DC - "payload": room for new code (v63 and later).

The first 11 MB of 1ST_READ.BIN (0x8C010080..0x8CB11000) are zeros in the file (runtime heap for character data). New code is
stored there at PSRC and copied once at boot to PDST = 0x8CED0000, inside the 150 KB receive buffer of the modem TCP code
("custom\\tcp_disp.c", 0x8CECA094..0x8CEEF768, zero in all RAM dumps, only used by the online ranking menu).
BOOTCP hangs on pool 0x8CD510B0 (main 0x8CB1117C): runs after the BSS clear, before anything uses the heap; copies, writes the
data cache back (ocbwb) and jumps to main.

    pay.SRC.append(asm)          # each version adds its source (labels of older versions are visible)
    o, L = pay.install(o, labels)

RAM: code + initialised data PDST..PEND, zero-initialised variables VAR..0x8CEE4000.
"""
import struct
from sh4asm import assemble
BASE = 0x8C010000
PSRC, PDST, PEND, VAR = 0x8C020000, 0x8CED0000, 0x8CEE0000, 0x8CEE0000
MAINP, MAIN = 0x8CD510B0, 0x8CB1117C
SRC = []

BOOT = '''
BOOTCP:
    mov.l X_S,r4
    mov.l X_D,r5
    mov.l X_N,r6            ; 32-byte lines
x_l:
    mov #8,r7
x_w:
    mov.l @r4+,r0
    mov.l r0,@r5
    dt r7
    bf/s x_w
    add #4,r5
    mov r5,r0
    add #-32,r0
    .word 0x00B3            ; ocbwb @r0
    dt r6
    bf x_l
    mov.l X_M,r0
    jmp @r0
    nop
    .align 4
X_S:    .long 0x%08X
X_D:    .long 0x%08X
X_N:    .long %d
X_M:    .long 0x%08X
'''

def install(o, labels):
    """(re)assemble all sources; returns (bytearray, new labels)"""
    o = bytearray(o)
    blobs, L = assemble({PDST: '\n'.join(s if s.endswith('\n') else s + '\n' for s in SRC)}, extra_labels=dict(labels))
    p = blobs[PDST]; p = p + b'\x00' * (-len(p) % 32)
    assert PDST + len(p) <= PEND, 'payload too big'
    boot, _ = assemble({PSRC: BOOT % (PSRC + 0x80, PDST, len(p) // 32, MAIN)})
    boot = boot[PSRC]; assert len(boot) <= 0x80
    i = PSRC - BASE
    assert o[i:i + 4] != b'' and PSRC + 0x80 + len(p) < 0x8CB11000
    o[i:i + 0x20000] = bytes(0x20000)
    o[i:i + len(boot)] = boot; o[i + 0x80:i + 0x80 + len(p)] = p
    j = MAINP - BASE; assert struct.unpack_from('<I', o, j)[0] in (MAIN, PSRC)
    struct.pack_into('<I', o, j, PSRC)
    print('payload %08X..%08X (%d bytes)' % (PDST, PDST + len(p), len(p)))
    return o, L

OK = set(range(PSRC - BASE, PSRC - BASE + 0x20000)) | set(range(MAINP - BASE, MAINP - BASE + 4))

def image(o):
    """payload bytes as they are in RAM after boot (for the simulators)"""
    n = struct.unpack_from('<I', o, PSRC - BASE + o[PSRC - BASE:PSRC - BASE + 0x80].index(struct.pack('<I', PDST)) + 4)[0] * 32
    return bytes(o[PSRC + 0x80 - BASE:PSRC + 0x80 - BASE + n])
