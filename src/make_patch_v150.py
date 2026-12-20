"""
SF3 3rd Strike DC - v150 = v149 + the TRAINING MENU rows turn grey while the RECORDING start position choice is open.

User 2026-12-16: after A on RECORDING MODE only the bottom lines change (v123 START POSITION choice) with the confirm sound,
so it looks like nothing happened; e.g. dim every option except the lines at the bottom.
- The item handler hook at 0x8CB6F322 (v62: mov.l / jmp @r0 / nop / .long GREY) now jumps to DIMR: while the v123 choice is
  open (RP+0 = VAR+0x1E40 since v127, != 0) r13 = 1 (the game's grey colour set, as v62 / REPLAY without a recording), then on to GREY.
  The START POSITION lines (text fn, colour 25) stay bright.
"""
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v127 as v127
import make_patch_v149 as v149
import pay

VERSION = 150
BASE = base.BASE
HOOK = 0x8CB6F328           # the .long of the v62 jump

SRC = r'''
; ======== v150: grey menu while the start position choice is open
DIMR:
    mov.l d150_RP,r1
    mov.b @r1,r1
    tst r1,r1
    bt d150_go
    mov #1,r13
d150_go:
    mov.l d150_F,r1
    jmp @r1
    nop
    .align 4
d150_RP: .long 0x%(RP)08X
d150_F:  .long 0x%(GREY)08X
'''
GREY = [None]

def build(o):
    o, labels = v149.build(o)
    prev = o
    GREY[0] = g = struct.unpack_from('<I', o, HOOK - BASE)[0]
    assert 0x8CD90020 <= g < 0x8CD900F4, hex(g)
    src = SRC % dict(RP=v127.RP, GREY=g)
    if src not in pay.SRC: pay.SRC.append(src)
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    put32(HOOK, g, L['DIMR'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
