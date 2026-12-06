"""v9/v10 diag: dump the (possibly frozen) lag log: tag stats, resyncs, TA decisions, timeline.
usage: python freeze_report.py save.sav [timeline_entries]"""
import sys, struct, collections
from lag_report import load
from v5_src import TAGS, HDR, BUF
d, base = load(sys.argv[1])
ram = lambda a, n: d[base + a - 0x8C000000: base + a - 0x8C000000 + n]
idx, trig = struct.unpack('<II', ram(HDR + 8, 8))
stop = struct.unpack('<I', ram(0x8CEE3FE4, 4))[0]
print('write %04X  STOP %d  vblank counter now %d' % (idx, stop, struct.unpack('<H', ram(0x8CE4FDF4, 2))[0]))
buf = ram(BUF, 0x8000)
ents = []
for k in range(4096):
    o = (idx + 8 * k) & 0x7FF8
    tag, _, spg, fc, val = struct.unpack('<BBHHH', buf[o:o + 8])
    if tag: ents.append((o, tag, spg & 0x3FF, fc, val))
print('entries', len(ents), 'fc range', ents[0][3], '..', ents[-1][3])
print('tag counts', {TAGS.get(t, t): c for t, c in sorted(collections.Counter(e[1] for e in ents).items())})
rs = [e for e in ents if e[1] == 19]
print('RESYNC entries:', [(e[3], e[2]) for e in rs])
dec = collections.Counter((e[4] >> 8) for e in ents if e[1] == 18)
print('TA_DECIDE reasons:', dict(sorted(dec.items())))
sr = [e for e in ents if e[1] == 14]
print('STARTRENDER lines:', collections.Counter(e[2] // 50 * 50 for e in sr))
n = int(sys.argv[2]) if len(sys.argv) > 2 else 0
if n:
    first = rs[0] if rs else None
    i0 = ents.index(first) - n // 3 if first else len(ents) - n
    for o, tag, line, fc, val in ents[max(0, i0):max(0, i0) + n]:
        print('fc %5d line %3d %-11s %04X' % (fc, line, TAGS.get(tag, tag), val))
