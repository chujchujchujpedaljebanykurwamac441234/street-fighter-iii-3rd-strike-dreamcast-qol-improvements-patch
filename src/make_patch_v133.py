"""
SF3 3rd Strike DC - v133 = v132 + the Enter fix also works after CHARACTER CHANGE from a pause / TRAINING menu.

User 2026-12-14 (HW, v132): after CHARACTER CHANGE in TRAINING the keyboard Enter (START) again confirmed the Super Art and the
dummy (the first character pick was fine: SELH). CAUSE: SELK skipped its work while 0x8CE56A32 != 0 ("BUTTON CONFIG open"),
but 0x8CE56A32 is the game's paused flag: CHARACTER CHANGE leaves it = 1 for the whole character select (dump m_vp_cc).
- SELK constant k132_CFG -> SELW state 0x8CB93F38 +0 (1 only while the select's own BUTTON CONFIG is open, v37/v100).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v43 as v43
import make_patch_v60 as v60
import make_patch_v70 as v70
import make_patch_v80 as v80
import make_patch_v132 as v132
import pay

VERSION = 133
BASE = base.BASE
SELW_ST = 0x8CB93F38

def build(o):
    o, labels = v132.build(o)
    prev = o
    o, L, n = v70.install(prev, labels)
    ok = set(pay.OK)
    o = bytearray(o)
    v70.pconst(o, L, 'k132_CFG', 0x8CE56A32, SELW_ST)
    put16, put32 = v60.patcher(o, ok)
    v43.check_refs(prev, o, ok)
    return bytes(o), L

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
