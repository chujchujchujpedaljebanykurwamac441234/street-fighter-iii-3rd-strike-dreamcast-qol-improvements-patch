"""
Street Fighter III 3rd Strike (Dreamcast, prototype T1213N) - remap v24 = v16 (early render
-2 frames, 240p from boot, no VMU warning screen) + FIT gate (v24_src.py): no slowdown on supers.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v11 as v11
import make_patch_v16 as v16
import v24_src

VERSION = 24
v11.v9_src = v24_src

if __name__ == '__main__':
    base.VERSION = '24 diag' if v11.LOG else VERSION
    base.build = v16.build
    base.main()
