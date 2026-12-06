"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v13 = v12 (v11 early render +
240p default) with the safer resync policy of v13_src.py (no stutter loops in super animations).
`python make_patch_v13.py log` = diagnostic variant (folder "v13 diag").
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v11 as v11
import make_patch_v12 as v12
import v13_src

VERSION = 13
v11.v9_src = v13_src          # v12.build -> v11.build assembles v13_src

if __name__ == '__main__':
    base.VERSION = '13 diag' if v11.LOG else VERSION
    base.build = v12.build
    base.main()
