"""Icons of the input display as lists of rectangles (x, y, w, h, colour), generated from ASCII art.
colours: 0 outline '#', 1 base 'B', 2 light 'L', 3 dark 'D'; layers: outline silhouette, base, then details on top."""
W, H = 13, 11
FIST = '''
..#########..
.#LL#LL#LL##.
#LBB#BB#BB#B#
#BBB#BB#BB#B#
#BBD#BD#BD#B#
#D##D##D##BB#
#BBBBBBB#BBB#
#BBBBBBBB#BB#
.#BBBBBBBBB#.
..#DBBBBBD#..
...#######...
'''
FOOT = '''
.#####.......
.#LBB#.......
.#LBB#.......
.#LBB##......
.#BBBBB##....
#BBBBBBBB##..
#BBBBBBBBBB#.
#DBBBBBBBBBB#
#DDBBDDBBB#B#
.###########.
.............
'''
A_R = '''
.............
......##.....
......#L##...
.######LL##..
.#LLLLLLLL##.
.#LLLLLLLLLL#
.#BBBBBBBB##.
.######BB##..
......#B##...
......##.....
.............
'''
A_U = '''
......#......
.....#L#.....
....#LLL#....
...#LLLLL#...
..#LLLLLLL#..
..####L####..
....#LLL#....
....#LLL#....
....#BBB#....
....#####....
.............
'''
A_UR = '''
.............
....#######..
....#LLLLL#..
....##LLLL#..
.....#LLLL#..
....#LLLLL#..
...#LLL##L#..
..#LLL#..##..
..#BB#.......
...##........
.............
'''
def grid(s):
    g = [r for r in s.strip('\n').split('\n')]; assert len(g) == H and all(len(r) == W for r in g), [len(r) for r in g]; return g
def hflip(g): return [r[::-1] for r in g]
def vflip(g):
    g = g[::-1]
    return g
def light(g):                                       # flipped arrows: shade at the bottom again
    return g
def cover(cells, allowed):
    """greedy cover of cells by rectangles inside allowed"""
    left = set(cells); out = []
    while left:
        best = None
        for (x, y) in left:
            for x2 in range(x, W):
                if (x2, y) not in allowed: break
                h = H
                y2 = y
                while y2 < H and all((i, y2) in allowed for i in range(x, x2 + 1)): y2 += 1
                # extend up/left is covered by other starts
                new = sum((i, j) in left for i in range(x, x2 + 1) for j in range(y, y2))
                k = (new, -(x2 - x + 1) * (y2 - y))
                if best is None or k > best[0]: best = (k, (x, y, x2 - x + 1, y2 - y))
        r = best[1]; out.append(r)
        left -= {(i, j) for i in range(r[0], r[0] + r[2]) for j in range(r[1], r[1] + r[3])}
    return out
def rects(g):
    C = {'#': 0, 'B': 1, 'L': 2, 'D': 3}
    px = {(x, y): C[g[y][x]] for y in range(H) for x in range(W) if g[y][x] != '.'}
    n = {k: sum(v == k for v in px.values()) for k in range(4)}
    sil = set(px); main = max((1, 2), key=lambda k: n[k])
    out = [r + (0,) for r in cover(sil, sil)]
    inner = {p for p, v in px.items() if v != 0}
    # main colour: may also cover the other inner colours (drawn later)
    out += [r + (main,) for r in cover([p for p in inner if px[p] == main], inner)]
    for k in (1, 2, 3):
        if k != main and n[k]: 
            c = [p for p, v in px.items() if v == k]; out += [r + (k,) for r in cover(c, set(c))]
    # check
    cv = {}
    for x, y, w, h, k in out:
        for i in range(x, x + w):
            for j in range(y, y + h): cv[(i, j)] = k
    assert cv == px
    return out
R, UP, UR = grid(A_R), grid(A_U), grid(A_UR)
ARROWS = {'U': UP, 'D': vflip(UP), 'L': hflip(R), 'R': R, 'UR': UR, 'UL': hflip(UR), 'DR': vflip(UR), 'DL': hflip(vflip(UR))}
ICONS = {k: rects(v) for k, v in ARROWS.items()}; ICONS['FIST'] = rects(grid(FIST)); ICONS['FOOT'] = rects(grid(FOOT))
WHITE = (0xFF101010, 0xFFC8D0D8, 0xFFFFFFFF, 0xFF909090)
PAL = {'L': (0xFF08101C, 0xFF30A0FF, 0xFFA8DCFF, 0xFF1460B0), 'M': (0xFF181000, 0xFFFFC820, 0xFFFFF0A0, 0xFFB87800), 'H': (0xFF1C0404, 0xFFFF4030, 0xFFFFB0A0, 0xFFA81410)}
if __name__ == '__main__':
    import sys
    from PIL import Image, ImageDraw
    for k, v in ICONS.items(): print(k, len(v), end=' ')
    print()
    S = 8; im = Image.new('RGB', (int(13 * 10.5 * 1.6 * S), 13 * 5 * S), (70, 100, 80)); d = ImageDraw.Draw(im)
    def ic(n, x, y, pal):
        for a, b, w, h, c in ICONS[n]:
            q = pal[c]; d.rectangle((round((x + a) * 1.2444 * S), (y + b) * S, round((x + a + w) * 1.2444 * S) - 1, (y + b + h) * S - 1), fill=((q >> 16) & 255, (q >> 8) & 255, q & 255))
    for i, n in enumerate(ARROWS): ic(n, 2 + i * 13, 1, WHITE)
    for i, p in enumerate('LMH'): ic('FIST', 2 + i * 13, 13, PAL[p]); ic('FOOT', 2 + i * 13, 25, PAL[p]); ic('FIST', 60 + i * 13, 13, PAL[p])
    im.save(sys.argv[1])
    im.resize((im.width // 4, im.height // 4), Image.BOX).save(sys.argv[1].replace('.png', '_s.png'))
