"""
SF3 3rd Strike DC - v80 = v79 + character data (/PLAYER/PLxx.BIN) made consistent with the arcade (sfiii3nr1, 990512).

User 2026-12-12: compare every attack with the arcade version (CPS3 emulator) and make the DC prototype consistent with the
arcade frame data and hitboxes. 1ST_READ.BIN is the same as v79; only the PL files change (same sizes, in place).

How the new files were made (work_sf3/arc, see v80_zmiany.txt there for the full list):
- make_plfix.py -> arc/pl_fix/PLxx.BIN (plpatch2.py):
  1. table 23 (attack data, 16-byte records copied byte for byte by the game, 0x8CB9A250 / arcade the same): arcade bytes
     wherever the DC record differs (mostly byte 1 bit 0x40, also a few other bytes);
  2. frames of animations in the attack tables (movement, throws, normals, specials, special follow-ups) whose effective
     boxes / durations / attack-data index differ: duration, table-16 index (bits 13..21 of the frame field) and attack-data
     index (bits 22..31) set to the arcade values - only when the animation then matches the arcade completely and no other
     animation changes;
  3. where no DC table-16 record has the arcade boxes: the DC table-16 record is rewritten in place (only records no frame
     outside that animation uses), each box set taken from the DC box tables.
- checked in the simulator against MAME logs (arc/cmp2.py, xtest.py): every buildable move of all 19 characters in whiff /
  hit / block, plus walking, jumps, super jump and dashes.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, HERE)
import make_patch_v3 as base
import make_patch_v79 as v79
import gdls

VERSION = 80
PLFIX = os.path.join(HERE, 'arc', 'pl_fix')

def build(o):
    return v79.build(o)

def pl_files():
    """[(name, lba, original bytes, new bytes)] for every PL file that changes"""
    out = []
    for name, lba, size in gdls.listing():
        n = name.split(';')[0]
        if not (n.startswith('/PLAYER/PL') and n.endswith('.BIN')): continue
        p = os.path.join(PLFIX, os.path.basename(n))
        bp = os.path.join(HERE, os.path.basename(PLFIX), os.path.basename(n)[:-4] + '.bps')
        if os.path.exists(p):
            ob = gdls.getfile(n); nb = open(p, 'rb').read()
        elif os.path.exists(bp):              # repository: the new PL files are stored as BPS patches
            import bps
            ob = gdls.getfile(n); nb = bps.apply_bytes(ob, open(bp, 'rb').read())
        else: continue
        assert len(ob) == size == len(nb), n
        if ob != nb: out.append((n, lba, ob, nb))
    return out

def write_pl(track):
    changed = 0
    with open(track, 'r+b') as f:
        for n, lba, ob, nb in pl_files():
            c = 0
            for i in range((len(nb) + 2047) // 2048):
                a, b = i * 2048, min(i * 2048 + 2048, len(nb))
                if ob[a:b] == nb[a:b]: continue
                pos = (lba - base.TRACK_BASE + i) * 2352
                f.seek(pos); s = bytearray(f.read(2352))
                assert bytes(s[16:16 + (b - a)]) == ob[a:b], (n, i)
                s[16:16 + (b - a)] = nb[a:b]
                base.fix_mode1(s)
                f.seek(pos); f.write(s); c += 1
            print('  %s: %d sectors' % (n, c)); changed += c
    print('PL sectors rewritten:', changed)

if __name__ == '__main__':
    base.VERSION = VERSION
    base.build = build
    base.main()
    write_pl(os.path.join(HERE, '..', 'Street Fighter III 3rd Strike (remap v%s)' % VERSION, 'track03.bin'))
