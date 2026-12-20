"""
SF3 3rd Strike DC - v85 = v84 + more character data (/PLAYER/PLxx.BIN) made the same as the arcade (sfiii3nr1, 990512).

User 2026-12-12: frame data and hitboxes as close to the arcade as possible (the look of animation frames is secondary).
1ST_READ.BIN is the same as v84; only PL03 (Yun), PL07 (Ibuki), PL10 (Yang), PL14 (Akuma) change (same sizes, in place).

Found by comparing 222 more moves with MAME (work_sf3/arc: moves2.py, arc_run2.py, cmp3.py: jump normals neutral / forward,
air specials, generic P/K specials, charge moves) and then all goto / gosub control records of every animation
(arcade op 4 = goto (table, animation, frame), op 5 = gosub, op 6 = return; the DC has the same ops, u16 little endian):
- Yang, Yun: jumping normals call the landing sub-animation t8 #15 (landing t7 #32 / #44); the arcade calls t8 #12
  (landing t7 #53 / #54): Yang / Yun j.MK landed 2 frames too early. Yang t5 #44 #46 #56 #58, Yun t5 #44 #46(#47) #56 #58
  #244 #246 #256 #258.
- Akuma t5 #50 (forward jump MP) / Ibuki t5 #52 (forward jump HP): in the arcade only 'goto t5 #38' / 'goto t5 #40'; the DC
  had copies with another end record. Now the same goto; Ibuki t5 #88 #89 #100 #101 jump to #40 directly as in the arcade.
arc/make_plfix2.py: arc/pl_fix (v80) -> arc/pl_fix2; checked: every move of the 4 characters in the old compare (whiff / hit /
block) still identical, all their moves of the new compare identical (jump MP / HP / MK, landing included).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v84 as v84
import make_patch_v80 as v80

VERSION = 85

def build(o):
    return v84.build(o)

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix2')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
