"""
SF3 3rd Strike DC - v86 = v85 + throw / reaction data of Hugo and Yang (/PLAYER/PL06.BIN, PL10.BIN) made the same as the arcade.

Found by comparing all supers (120 runs, every SA of all 19 characters, whiff + hit), all throws (59) and plain movement
(152: jumps, super jumps, dashes) with MAME (work_sf3/arc: supers.py, throws.py, jumps.py, arc_sa.py, arc_run3.py, cmp4.py).
1ST_READ.BIN is the same as v85 (and v84); only PL06 (Hugo) and PL10 (Yang) change (same sizes, in place).
- Hugo Neck Hanging Three (t3 #5 / #6 / #7, the mash loop): the attack data of the first damage tick sat 3 frames later and the
  flags one record later than in the arcade -> the first tick (4 damage) was missing and every other tick came 2 frames late
  (17 vs 13 damage without mashing). Now 17 / 17, same frames.
- Yang Zenpou Tenshin (t3 #0 / #4): a DC-only control record (op 0x6A) kept Yang 12 frames longer in the throw state;
  the arcade goes to t0 #1 (actionable) 12 frames earlier. Record removed as in the arcade.
- Hugo t2 #15 (a hit reaction): landing animation t7 #7 as in the arcade (DC: t7 #51; both exist with the same data in both
  versions). Data check only: in the tests the opponent is always Ryu.
arc/make_plfix3.py: arc/pl_fix2 (v85) -> arc/pl_fix3; checked with PLFIX=3: Hugo / Yang normals (whiff / hit / block),
jump normals + air specials, supers, throws and movement all identical to MAME.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v85 as v85
import make_patch_v80 as v80

VERSION = 86

def build(o):
    return v85.build(o)

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    v80.PLFIX = os.path.join(HERE, 'arc', 'pl_fix3')
    v80.write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
