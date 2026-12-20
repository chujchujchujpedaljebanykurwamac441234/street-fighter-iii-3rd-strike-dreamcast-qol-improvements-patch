"""
SF3 3rd Strike DC - v104 = v103 + the START switch of the controlled character (v98) plays the BUTTON CONFIG "assigned" sound.

User 2026-12-12: the switch should be signalled with the same sound as assigning a button in BUTTON CONFIG (the line
"NOW PLAYING AS nP" stays).
- SWS in front of ADEF (v99) on the 4 tick pools: notes the trainee byte 0x8CE50F62, runs ADEF (-> the tick), and when the
  byte changed and the v98 line has just been set (HC+22 = 100) calls 0x8CB1367E (sound 0x157, the one INPUT of v1 / v3 / v69 plays on an assignment).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v49 as v49
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v103 as v103
import make_patch_v98 as v98
import pay

VERSION = 104
BASE = base.BASE
SND = 0x8CB1367E

SRC = r'''
; ======== v104: sound on the START switch
SWS:
    sts.l pr,@-r15
    mov.l s104_F62,r1
    mov.b @r1,r0
    mov.l r0,@-r15
    mov.l s104_F,r0
    jsr @r0                 ; ADEF (v99) -> SWT (v98) -> the tick
    nop
    mov.l @r15+,r1
    mov.l r0,@-r15
    mov.l s104_F62,r2
    mov.b @r2,r2
    cmp/eq r1,r2
    bt s104_ret
    mov.l s104_LN,r1
    mov.b @r1,r0
    extu.b r0,r0
    add #-%(T1)d,r0
    mov #1,r1
    cmp/hi r1,r0
    bt s104_ret             ; not the v98 switch (its line was just set: 100, or 99 after this tick)
    mov.l s104_SND,r0
    jsr @r0
    nop
s104_ret:
    mov.l @r15+,r0
    lds.l @r15+,pr
    rts
    nop
    .align 4
s104_F62: .long 0x8CE50F62
s104_F:   .long ADEF
s104_SND: .long 0x%(SND)08X
s104_LN:  .long 0x%(LN)08X
''' % dict(SND=SND, T1=v98.TIME - 1, LN=v98.HC + 22)
pay.SRC.append(SRC)

def build(o):
    o, labels = v103.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    assert n == 19, n
    ok = set(pay.OK)
    put16, put32 = v60.patcher(o, ok)
    for p in v49.POOLS: put32(p, L['ADEF'], L['SWS'])
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
