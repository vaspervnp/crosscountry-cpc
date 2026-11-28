"""The course map's picture (tools/native/screens.py): a road atlas, a
folded parchment page burnt at its edges, the sea in the west and north,
a cartouche (ROUTE MAP, CROSS COUNTRY on a ribbon), a compass rose, a
scale; the 15 stages' roads red highways in an ink casing, a pictogram over
each, the goals' route shields A-E.  Drawn for the CPC: Mode 0, 160 x 192
(24 rows of 8 lines, 32 cells of 5 pixels), a pixel twice as wide as tall.

The roads (15 bars, their caps, 20 forks: ROAD_BARS, ROAD_FORKS) are at
the logic's map's pixels (x * 5 / 8, its lines), where the marker drives:
the logic's sprite pairs, its three frames (right, down,
up: CAR_TILES), drawn here as 10 x 16 CPC pixels (CAR_FRAMES, marker()).
"""
import math
import random

W, H = 160, 192
INKS = [25, 12, 15, 3, 0, 6, 26, 14, 11, 9, 22, 13, 24, 16, 1, 21]
BORDER = 3
(PAPER, SHADE, AGED, INK, BLACK, RED, WHITE, SEA, SEALINE, GREEN, LEAF, GREY,
 YELLOW, PINK, DEEP, OLIVE) = range(16)

# --- the roads ------------------------------------------------------------------
# the bars: the first line, per line (9) the left and right pixel
ROAD_BARS = {
    '1': (83, [19, 19, 19, 18, 18, 18, 18, 18, 18], [41] * 9),
    '2a': (65, [44, 44, 44, 44, 44, 43, 43, 43, 43], [67, 67, 67, 67, 67, 66, 66, 66, 66]),
    '2b': (101, [41, 40, 40, 40, 40, 39, 39, 39, 39], [62, 62, 62, 61, 61, 61, 61, 60, 60]),
    '3a': (46, [70, 70, 70, 70, 70, 70, 69, 69, 69], [91, 90, 90, 90, 90, 90, 90, 90, 90]),
    '3b': (83, [65, 65, 65, 65, 65, 64, 64, 64, 64], [85] * 9),
    '3c': (119, [60, 59, 59, 59, 59, 59, 59, 59, 59], [80, 81, 81, 81, 80, 80, 80, 80, 79]),
    '4a': (27, [93, 93, 93, 93, 93, 93, 92, 92, 92], [115, 115, 115, 115, 115, 116, 116, 115, 115]),
    '4b': (65, [88, 88, 88, 88, 88, 87, 87, 87, 87], [110] * 9),
    '4c': (101, [83, 83, 83, 83, 83, 82, 82, 82, 82], [105, 105, 105, 106, 106, 105, 105, 105, 105]),
    '4d': (137, [79, 79, 78, 78, 78, 78, 78, 78, 78], [101, 101, 101, 101, 101, 100, 100, 100, 100]),
    'A': (8, [119, 119, 119, 118, 118, 118, 118, 118, 118], [132, 132, 132, 132, 132, 131, 131, 131, 131]),
    'B': (46, [114, 114, 113, 113, 113, 113, 112, 112, 112], [126, 126, 127, 127, 127, 126, 126, 126, 126]),
    'C': (83, [108] * 9, [122, 122, 122, 122, 122, 121, 121, 121, 121]),
    'D': (120, [103, 103, 103, 103, 102, 102, 102, 102, 102], [117, 117, 117, 117, 117, 116, 116, 116, 115]),
    'E': (156, [98] * 9, [110] * 9),
}
GOALS = 'ABCDE'
CAP_W = 4                       # a bar's cap: the 4 pixels left of it (a goal's: right too)
# the forks: (first line, last line, left, right)
ROAD_FORKS = {
    '1-2a': [(74, 82, 39, 42)], '1-2b': [(92, 100, 37, 40)],
    '2a-3a': [(55, 60, 64, 68), (61, 64, 63, 67)], '2a-3b': [(74, 82, 62, 65)],
    '2b-3b': [(92, 100, 59, 62)], '2b-3c': [(110, 118, 57, 60)],
    '3a-4a': [(36, 37, 89, 92), (38, 42, 88, 92), (43, 45, 87, 91)],
    '3a-4b': [(55, 60, 86, 89), (61, 64, 85, 88)],
    '3b-4b': [(74, 76, 83, 86), (77, 82, 82, 86)],
    '3b-4c': [(92, 95, 81, 84), (96, 100, 80, 83)],
    '3c-4c': [(110, 118, 77, 80)], '3c-4d': [(128, 130, 75, 79), (131, 136, 74, 78)],
    '4a-A': [(16, 19, 114, 117), (20, 24, 113, 116), (25, 26, 112, 115)],
    '4a-B': [(36, 42, 111, 114), (43, 45, 110, 113)],
    '4b-B': [(55, 60, 108, 112), (61, 64, 107, 111)],
    '4b-C': [(74, 78, 106, 109), (79, 82, 105, 108)],
    '4c-C': [(92, 95, 103, 107), (96, 100, 103, 106)],
    '4c-D': [(110, 114, 101, 104), (115, 118, 100, 103)],
    '4d-D': [(129, 132, 98, 101), (133, 136, 97, 100)],
    '4d-E': [(146, 151, 96, 99), (152, 154, 95, 98), (155, 155, 94, 97)],
}
START_PAD = (13, 17)            # where the marker waits (x 13-22), left of the first bar


def road_parts():
    """{'bar', 'cap', 'fork', 'pad'}: their pixels, (x, y)."""
    bar, cap, fork, pad = set(), set(), set(), set()
    for name, (r0, ls, rs) in ROAD_BARS.items():
        for i in range(9):
            bar.update((x, r0 + i) for x in range(ls[i], rs[i] + 1))
            if name != '1':
                cap.update((x, r0 + i) for x in range(ls[i] - CAP_W, ls[i]))
            if name in GOALS:
                cap.update((x, r0 + i) for x in range(rs[i] + 1, rs[i] + 1 + CAP_W))
    for spans in ROAD_FORKS.values():
        for a, b, left, right in spans:
            fork.update((x, y) for y in range(a, b + 1) for x in range(left, right + 1))
    y0, ls, _ = ROAD_BARS['1']
    for i in range(9):
        pad.update((x, y0 + i) for x in range(START_PAD[0], ls[i]))
    fork -= bar
    cap -= bar | fork
    return {'bar': bar, 'cap': cap, 'fork': fork, 'pad': pad}


PARTS = road_parts()
ROAD = PARTS['bar'] | PARTS['cap'] | PARTS['fork']


def dashes():
    """The roads' centre lines: on each bar's middle line, down each fork."""
    out = set()
    for r0, ls, rs in ROAD_BARS.values():
        left, right = ls[4], rs[4]
        out |= {(x, r0 + 4) for x in range(left + 2, right - 1) if (x - left - 2) % 5 < 3}
    for spans in ROAD_FORKS.values():
        k = 0
        for a, b, left, right in spans:
            for y in range(a, b + 1):
                if 1 <= k % 4 < 3:
                    out.add((left + (right - left) // 2, y))
                k += 1
    return out


def neighbours(mask, diag=True):
    """The pixels next to the mask, on the screen, not in it."""
    d = [(-1, 0), (1, 0), (0, -1), (0, 1)] + ([(-1, -1), (1, -1), (-1, 1), (1, 1)] if diag else [])
    out = set()
    for x, y in mask:
        for dx, dy in d:
            q = (x + dx, y + dy)
            if q not in mask and 0 <= q[0] < W and 0 <= q[1] < H:
                out.add(q)
    return out


def grow(mask, n=1, diag=True):
    m = set(mask)
    for _ in range(n):
        m |= neighbours(m, diag)
    return m


# --- the marker -----------------------------------------------------------------
# 10 x 16 (the logic's two 8 x 16 sprites, 5 pixels each): k outline, b body,
# d its shade, w glass, h highlight, l lamp, t tyre
CAR_FRAMES = {
    'R': ['..........'] * 9 + [
        '...kkkk...',
        '..kwwkwwk.',
        '.kbbbbbbbk',
        'kbhhbbbbbl',
        'kddddddddk',
        '.kttkkttk.',
        '..kk..kk..'],
    'D': ['..........'] * 3 + [         # (seen from above, its front down,
        '.....kkkk.',                   # leaning as the forks)
        '....tkbbkt',
        '.....kbbk.',
        '.....kwwk.',
        '.....khbk.',
        '....kbbk..',
        '....kwwk..',
        '...tkbbkt.',
        '....kbbk..',
        '....kllk..',
        '....kkkk..',
        '..........', '..........'],
    'U': ['..........'] * 3 + [         # (its front up)
        '...kkkk...',
        '...kllk...',
        '..tkbbkt..',
        '...kwwk...',
        '...khbk...',
        '..kbbk....',
        '..kwwk....',
        '.tkbbkt...',
        '..kbbk....',
        '..kddk....',
        '..kkkk....',
        '..........', '..........'],
}
CAR_TILES = {'R': (0xC6, 0xC8), 'D': (0xBE, 0xC0), 'U': (0xC2, 0xC4)}     # (left, right)
CAR_PENS = {'k': BLACK, 'b': YELLOW, 'd': AGED, 'w': SEA, 'h': WHITE, 'l': WHITE, 't': BLACK}


def marker():
    """{the logic's top tile: its sprite, 16 rows of 5 pens (-1: none)}"""
    out = {}
    for f, rows in CAR_FRAMES.items():
        for half, t in enumerate(CAR_TILES[f]):
            out[t] = [[CAR_PENS.get(c, -1) for c in row[5 * half:5 * half + 5]] for row in rows]
    return out


# --- drawing --------------------------------------------------------------------

class Pic:
    def __init__(self, fill=0):
        self.px = [[fill] * W for _ in range(H)]

    def put(self, x, y, p):
        if 0 <= x < W and 0 <= y < H:
            self.px[y][x] = p

    def get(self, x, y):
        return self.px[y][x] if 0 <= x < W and 0 <= y < H else None

    def rect(self, x0, y0, x1, y1, p):
        """(bounds inclusive)"""
        for y in range(max(0, y0), min(H, y1 + 1)):
            for x in range(max(0, x0), min(W, x1 + 1)):
                self.px[y][x] = p

    def fill(self, mask, p):
        for x, y in mask:
            self.put(x, y, p)

    def blit(self, rows, x0, y0, legend):
        """Rows of characters, legend: character -> pen ('.' clear)."""
        for r, row in enumerate(rows):
            for i, c in enumerate(row):
                if c != '.':
                    self.put(x0 + i, y0 + r, legend[c])


def ellipse_set(cx, cy, rx, ry):
    out = set()
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                out.add((x, y))
    return out


def poly_set(pts):
    """A polygon's pixels (even-odd)."""
    out = set()
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        xs = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if y0 <= y < y1 or y1 <= y < y0:
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for a, b in zip(xs[::2], xs[1::2]):
            for x in range(math.ceil(a - 0.5), math.floor(b - 0.5) + 1):
                if 0 <= x < W:
                    out.add((x, y))
    return out


def icon_mask(rows, x0, y0):
    return {(x0 + i, y0 + r) for r, row in enumerate(rows) for i, c in enumerate(row) if c != '.'}


def noise(seed, cell):
    """Smooth value noise in [0, 1): f(x, y)."""
    rnd = random.Random(seed)
    grid = {}

    def v(i, j):
        if (i, j) not in grid:
            grid[(i, j)] = rnd.random()
        return grid[(i, j)]

    def f(x, y):
        gx, gy = x / cell[0], y / cell[1]
        i, j = math.floor(gx), math.floor(gy)
        fx, fy = gx - i, gy - j
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        a = v(i, j) + (v(i + 1, j) - v(i, j)) * fx
        b = v(i, j + 1) + (v(i + 1, j + 1) - v(i, j + 1)) * fx
        return a + (b - a) * fy
    for j in range(-1, H // cell[1] + 3):      # (its grid made in this order)
        for i in range(-1, W // cell[0] + 3):
            v(i, j)
    return f


BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def dither(x, y, level):
    """On a fraction level (0-1) of the pixels."""
    return BAYER[y & 3][x & 3] < level * 16


# --- the letters ----------------------------------------------------------------
# small: 3 x 5, drawn 3 x 7 (rows 1 and 3 twice)
SMALL = {
    'A': ['.#.', '#.#', '###', '#.#', '#.#'], 'C': ['.##', '#..', '#..', '#..', '.##'],
    'K': ['#.#', '#.#', '##.', '#.#', '#.#'], 'M': ['#.#', '###', '###', '#.#', '#.#'],
    'N': ['##.', '#.#', '#.#', '#.#', '#.#'], 'O': ['.#.', '#.#', '#.#', '#.#', '.#.'],
    'R': ['##.', '#.#', '##.', '#.#', '#.#'], 'S': ['.##', '#..', '.#.', '..#', '##.'],
    'T': ['###', '.#.', '.#.', '.#.', '.#.'], 'U': ['#.#', '#.#', '#.#', '#.#', '###'],
    'Y': ['#.#', '#.#', '.#.', '.#.', '.#.'], '0': ['###', '#.#', '#.#', '#.#', '###'],
    '5': ['###', '#..', '##.', '..#', '##.'], ' ': ['.', '.', '.', '.', '.'],
}
SMALL_ROWS = (0, 1, 1, 2, 3, 3, 4)
# the cartouche's roman capitals: stems 2 pixels, hairlines 1, serifs
ROMAN = {
    'R': ['######..', '.##..##.', '.##...##', '.##...##', '.##..##.', '.#####..', '.##.##..',
          '.##..##.', '.##...##', '####..##'],
    'O': ['..####..', '.##..##.', '##....##', '##....##', '##....##', '##....##', '##....##',
          '##....##', '.##..##.', '..####..'],
    'U': ['###..###', '.##...#.', '.##...#.', '.##...#.', '.##...#.', '.##...#.', '.##...#.',
          '.##...#.', '..##.#..', '...###..'],
    'T': ['########', '#..##..#', '...##...', '...##...', '...##...', '...##...', '...##...',
          '...##...', '...##...', '..####..'],
    'E': ['#######', '.##...#', '.##....', '.##..#.', '.#####.', '.##..#.', '.##....', '.##....',
          '.##...#', '#######'],
    'M': ['##.....##', '.##...##.', '.###.###.', '.##.#.##.', '.##.#.##.', '.##...##.', '.##...##.',
          '.##...##.', '.##...##.', '###...###'],
    'A': ['...##...', '...##...', '..#.##..', '..#.##..', '.#...##.', '.#...##.', '.######.',
          '#.....##', '#.....##', '##...###'],
    'P': ['######..', '.##..##.', '.##...##', '.##...##', '.##..##.', '.#####..', '.##.....',
          '.##.....', '.##.....', '####....'],
    ' ': ['....'] * 10,
}
# the shields' letters: 5 x 7
LETTERS = {
    'A': ['.###.', '##.##', '##.##', '#####', '##.##', '##.##', '##.##'],
    'B': ['####.', '##.##', '##.##', '#####', '##.##', '##.##', '####.'],
    'C': ['.####', '##...', '##...', '##...', '##...', '##...', '.####'],
    'D': ['####.', '##.##', '##.##', '##.##', '##.##', '##.##', '####.'],
    'E': ['#####', '##...', '##...', '####.', '##...', '##...', '#####'],
}


def text_small(pic, s, x, y, pen):
    for c in s:
        pic.blit([SMALL[c][r] for r in SMALL_ROWS], x, y, {'#': pen})
        x += len(SMALL[c][0]) + 1


def small_width(s):
    return sum(len(SMALL[c][0]) + 1 for c in s) - 1


# --- the stages' pictograms: their scenery ----------------------------------------
STAGE_THEME = {
    '1': 'palm', '2a': 'town', '2b': 'tree', '3a': 'cactus', '3b': 'wheat', '3c': 'lake',
    '4a': 'mesa', '4b': 'peak', '4c': 'vine', '4d': 'orchard',
    'A': 'pine', 'B': 'castle', 'C': 'flower', 'D': 'lighthouse', 'E': 'boat',
}
# o ink, a b c fills, h highlight
ICONS = {
    'palm': ['.aaa...aaa.', 'aa.aa.aa.aa', 'a...aoa...a', '.....o.....', '....o......',
             '....o......', '...o.......', '...o.......', 'bbbbbbb....'],
    'town': ['......o....', '.....ooo...', '..o..oho.o.', '.ooo.oho.oo', 'occco.o.occ',
             'ohhho.o.ohh', 'ohoho.o.oho', 'ohhhoooooho', 'ooooooooooo'],
    'tree': ['..aaa......', '.aaaaa.aa..', 'aaaaaaaaaa.', 'aaaaaaaaaaa', '.aaaaaaaaaa',
             '..aoa.aaaa.', '...o...oa..', '...o...o...', 'bbbbbbbbbb.'],
    'cactus': ['....aa.....', '....aa..a..', '.a..aa..a..', '.a..aa..a..', '.a..aaaaa..',
               '.aaaaa.....', '....aa.....', '....aa.....', 'bbbbbbbbbb.'],
    'wheat': ['..a..a..a..', '.aa.aa.aa..', '.aa.aa.aa..', '..a.aa.a...', '...a.a.a...',
              '....aaa....', '...ooooo...', '...a.a.a...', '..a..a..a..'],
    'lake': ['...........', '..ooooooo..', '.oaaaaaaao.', 'oahhaaaaaao', 'oaaaaahhaao',
             '.oaaaaaaao.', '..ooooooo..', '.c.c....c..', '.c.c...cc..'],
    'mesa': ['...........', '..oooooo...', '..oaaaaao..', '..obbbbbo..', '.oaaaaaaao.',
             '.obbbbbbbo.', 'oaaaaaaaaao', 'oaaaaaaaaao', 'ooooooooooo'],
    'peak': ['.....o.....', '....ohh....', '...ohhhh...', '..ohhaahh..', '..oaaaabb..',
             '.oaaaabbbb.', '.oaaaabbbbb', 'oaaaaabbbbb', 'ooooooooooo'],
    'vine': ['.....o.....', '....o.aaa..', '...o.aaaaa.', '.hchc.aa...', '.chchc.....',
             '..hchc.....', '..chc......', '...hc......', '...c.......'],
    'orchard': ['..aaa......', '.acaaa.aaa.', 'aaaacaacaaa', 'acaaaaaaaca', '.aaaca.aaa.',
                '..aoa..aoa.', '...o....o..', '...o....o..', 'bbbbbbbbbbb'],
    'pine': ['...a.......', '..aaa...a..', '...a...aaa.', '..aaa...a..', '.aaaaa.aaa.',
             '..aaa.aaaaa', '.aaaaa.aaa.', 'aaaaaaaaaaa', '...o....o..'],
    'castle': ['o.o....o.o.', 'ooo....ooo.', 'oao.o.ooao.', 'oaoooooaao.', 'oaaaaaaaao.',
               'oaaaoooaao.', 'oaaao.oaao.', 'oaaao.oaao.', 'ooooo.ooooo'],
    'flower': ['.c...c...c.', 'chc.chc.chc', '.c...c...c.', '.a...a...a.', '.aa..a..aa.',
               '..a..a..a..', '..a..a..a..', '...........', 'bbbbbbbbbbb'],
    'lighthouse': ['....ccc....', '...ooooo...', '....oho....', '....ooo....', '....oco....',
                   '....oho....', '...oocoo...', '..ooooooo..', 'bbbbbbbbbbb'],
    'boat': ['....o......', '....oh.....', '....ohh....', '....ohhh...', '....ohhhh..',
             '....ohhhhh.', '.ooooooooo.', '..ooooooo..', 'aaaaaaaaaaa'],
}
ICON_PENS = {
    'palm': {'a': GREEN, 'o': INK, 'b': AGED},
    'town': {'o': INK, 'h': WHITE, 'c': RED},
    'tree': {'a': GREEN, 'o': INK, 'b': OLIVE},
    'cactus': {'a': GREEN, 'b': AGED},
    'wheat': {'a': AGED, 'o': INK},
    'lake': {'o': INK, 'a': SEA, 'h': WHITE, 'c': GREEN},
    'mesa': {'o': INK, 'a': AGED, 'b': RED},
    'peak': {'o': INK, 'a': GREY, 'b': SHADE, 'h': WHITE},
    'vine': {'a': GREEN, 'o': INK, 'c': DEEP, 'h': SEALINE},
    'orchard': {'a': GREEN, 'c': RED, 'o': INK, 'b': SHADE},
    'pine': {'a': GREEN, 'o': INK},
    'castle': {'o': INK, 'a': GREY},
    'flower': {'c': RED, 'h': YELLOW, 'a': GREEN, 'b': OLIVE},
    'lighthouse': {'o': INK, 'h': WHITE, 'c': RED, 'b': AGED},
    'boat': {'o': INK, 'h': WHITE, 'a': SEA},
}


def icon_slot(name, w=11, h=9):
    """Where a stage's pictogram goes: over its bar (under it, no room
    there), as near its middle as the roads leave room."""
    r0, ls, rs = ROAD_BARS[name]
    y0 = r0 - h - 1
    if y0 < 4:
        y0 = r0 + 10
    busy = grow(ROAD | PARTS['pad'], 1)
    cx = (ls[0] + rs[0]) // 2 - w // 2
    best = None
    for x in range(0, W - w + 1):
        if all((x + i, y) not in busy for i in range(w) for y in range(y0, y0 + h)):
            if best is None or abs(x - cx) < abs(best - cx):
                best = x
    return best, y0


def coastline():
    """The coast's x on each line (the sea west of it)."""
    ctrl = [(0, 108), (8, 100), (16, 90), (26, 74), (36, 62), (46, 50), (56, 36), (64, 26),
            (72, 17), (80, 10), (92, 7), (104, 6), (116, 4), (130, 2), (150, 0), (192, 0)]
    wobble = noise(3, (6, 8))
    xs = []
    for y in range(H):
        for (y0, x0), (y1, x1) in zip(ctrl, ctrl[1:]):
            if y0 <= y <= y1:
                t = (y - y0) / (y1 - y0)
                t = t * t * (3 - 2 * t)
                x = x0 + (x1 - x0) * t
                break
        xs.append(int(x + (wobble(0, y) - 0.5) * 4))
    return xs


def compass(pic, cx, cy, size, ring):
    """An 8-point compass rose (square units: a pixel 2 wide), its long
    points size lines, a ring at ring; ink and white, north red."""
    def unit(x, y):
        return (x - cx) * 2 + 0.5, (y - cy)

    w, r2, w2 = size * 0.24, size * 0.62, size * 0.16
    main = [(0, -size), (w, -w), (size, 0), (w, w), (0, size), (-w, w), (-size, 0), (-w, -w)]
    k = r2 / math.sqrt(2)
    minor = [(k, -k), (w2, 0), (k, k), (0, w2), (-k, k), (-w2, 0), (-k, -k), (0, -w2)]

    def inside(pts, u, v):
        c = False
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if (y0 <= v < y1 or y1 <= v < y0) and u < x0 + (v - y0) * (x1 - x0) / (y1 - y0):
                c = not c
        return c
    star = set()
    for y in range(cy - size - 1, cy + size + 2):
        for x in range(cx - size // 2 - 1, cx + size // 2 + 2):
            u, v = unit(x, y)
            if abs(math.hypot(u, v) - ring) < 0.75:
                pic.put(x, y, INK)
            if inside(main, u, v):
                star.add((x, y))
                if abs(v) >= abs(u):        # (the points' halves: one lit, one dark)
                    dark = (u < 0) if v < 0 else (u >= 0)
                    p = RED if v < 0 else INK if dark else WHITE
                else:
                    dark = (v < 0) if u > 0 else (v >= 0)
                    p = INK if dark else WHITE
                pic.put(x, y, p)
            elif inside(minor, u, v):
                pic.put(x, y, INK)
    for x, y in neighbours(star, diag=False):
        if math.hypot(*unit(x, y)) > 2:
            pic.put(x, y, INK)


def plaque(pic, x0, y0, x1, y1):
    """A label: white, a double ink rule, its corners cut, a shadow."""
    body = {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
    body -= {(x0, y0), (x1, y0), (x0, y1), (x1, y1)}
    pic.fill(neighbours(body, diag=False), INK)
    pic.fill(body, WHITE)
    for x in range(x0 + 1, x1 + 1):
        pic.put(x + 1, y1 + 2, AGED)
    for y in range(y0 + 1, y1 + 2):
        pic.put(x1 + 2, y + 1, AGED)
    for x in range(x0 + 2, x1 - 1):
        pic.put(x, y0 + 2, INK)
        pic.put(x, y1 - 2, INK)
    for y in range(y0 + 2, y1 - 1):
        pic.put(x0 + 2, y, INK)
        pic.put(x1 - 2, y, INK)
    for x, y in ((x0 + 1, y0 + 1), (x1 - 1, y0 + 1), (x0 + 1, y1 - 1), (x1 - 1, y1 - 1)):
        pic.put(x, y, INK)


def clear(pic, x0, y0, x1, y1):
    """Paper under a label, but the roads."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if (x, y) not in ROAD:
                pic.put(x, y, PAPER)


def shield(pic, g):
    """Goal g's route shield, right of its bar; a finish line on its cap."""
    r0, _, rs = ROAD_BARS[g]
    rows = ['ooooooooooo'] + ['owwwwwwwwwo'] * 8 + ['.owwwwwwwo.', '..owwwwwo..', '...ooooo...']
    x0, y0 = min(rs[0] + CAP_W + 7, W - 14), r0 - 2
    for x, y in grow(icon_mask(rows, x0, y0), 1, diag=False):
        if (x, y) not in ROAD:
            pic.put(x, y, PAPER)
    pic.blit(rows, x0, y0, {'o': INK, 'w': WHITE})
    for x in range(x0 + 1, x0 + 10):
        pic.put(x, y0 + 1, RED)
    pic.blit(LETTERS[g], x0 + 3, y0 + 3, {'#': INK})
    for y in range(r0, r0 + 9):
        for x in range(rs[y - r0] + 1, rs[y - r0] + 1 + CAP_W):
            pic.put(x, y, BLACK if (x + (y - r0) // 2) % 2 == 0 else WHITE)


# --- the picture ----------------------------------------------------------------

def picture():
    """192 rows of 160 pens."""
    pic = Pic(PAPER)
    stain = noise(21, (14, 20))         # the paper: stains, then burnt edges
    for y in range(H):
        for x in range(W):
            s = stain(x, y)
            if s > 0.8 and dither(x, y, (s - 0.8) * 0.5):
                pic.px[y][x] = AGED
    edge = noise(11, (10, 14))

    def burnt(x, y):
        return min(x * 2, (W - 1 - x) * 2, y, H - 1 - y) + edge(x, y) * 6 - 3

    # the sea (west and north-west): water lines along the coast, waves
    coast = coastline()
    sea = {(x, y) for y in range(H) for x in range(W) if x < coast[y]}
    pic.fill(sea, SEA)
    shore = {(x, y) for (x, y) in sea if (x + 1, y) not in sea or (x, y + 1) not in sea or (x, y - 1) not in sea}
    for k, (dx, keep) in enumerate(((3, 1.0), (6, 0.7), (10, 0.45))):
        for y in range(H):
            x = coast[y] - dx
            if (x, y) in sea and (y // 2 + 3 * k) % 6 < 6 * keep:
                pic.px[y][x] = SEALINE
    pic.fill(shore, INK)
    rnd = random.Random(5)
    waves = []
    for _ in range(400):
        x, y = rnd.randrange(4, 110), rnd.randrange(4, 160)
        if all((x + i, y + j) in sea and coast[y + j] - (x + i) > 13 for i in range(-2, 6) for j in range(-2, 4)) \
                and all(abs(x - a) > 9 or abs(y - b) > 7 for a, b in waves):
            waves.append((x, y))
            pic.blit(['.ss..', 's..ss'], x, y, {'s': SEALINE})

    # the land: marks away from the roads, the pictograms and the labels
    slots = {n: icon_slot(n) for n in ROAD_BARS}
    busy = grow(ROAD | PARTS['pad'], 2)
    for x, y in slots.values():
        busy |= {(x + i, y + j) for i in range(-1, 12) for j in range(-1, 10)}
    busy |= {(x, y) for x in range(0, 100) for y in range(0, 36)}      # (the cartouche)
    busy |= {(x, y) for x in range(0, 50) for y in range(124, 192)}    # (the compass)
    busy |= {(x, y) for x in range(4, 34) for y in range(70, 104)}     # (the start)
    for g in GOALS:
        r0, _, rs = ROAD_BARS[g]
        busy |= {(x, y) for x in range(rs[0], W) for y in range(r0 - 4, r0 + 13)}

    def free(x, y):
        return (x, y) not in busy and (x, y) not in sea and pic.get(x, y) in (PAPER, AGED, SHADE, LEAF)

    def stamp(rows, x, y, legend):
        m = icon_mask(rows, x, y)
        if all(free(a, b) for a, b in grow(m, 1, diag=False)):
            pic.blit(rows, x, y, legend)
            busy.update(grow(m, 1))
            return True
        return False

    woods = noise(9, (8, 10))           # woods: leaf green in patches
    near = grow(ROAD | PARTS['pad'], 1)
    for x, y in slots.values():
        near |= {(x + i, y + j) for i in range(-1, 12) for j in range(-1, 10)}
    for x, y in ellipse_set(24, 116, 16, 9) | ellipse_set(54, 150, 14, 24) | ellipse_set(140, 12, 16, 12):
        if (x, y) not in near and (x, y) not in sea and pic.get(x, y) in (PAPER, AGED) \
                and woods(x, y) > 0.3 and y > 2:
            pic.put(x, y, LEAF)
    tree = ['.aa.', 'aaaa', 'aaaa', '..o.']
    pine = ['.a.', 'aaa', 'aaa', '.o.']
    hill = ['..oo..', '.o..o.', 'o....o']
    ridge = ['...o...', '..owo..', '.oggwo.', 'ogggggo']
    dunes = ['.oo....', 'o..oo..', '.....oo']
    field = ['oooooo', '......', 'oooooo']
    marks = [  # (the mark, its pens, the region's polygon, how many)
        (tree, {'a': GREEN, 'o': INK}, [(14, 108), (66, 112), (70, 136), (54, 160), (60, 186), (30, 186), (12, 150)], 26),
        (pine, {'a': GREEN, 'o': INK}, [(112, 0), (156, 0), (156, 30), (134, 30), (118, 24)], 14),
        (ridge, {'o': INK, 'g': GREY, 'w': WHITE}, [(90, 40), (134, 54), (150, 78), (120, 82), (92, 64)], 14),
        (dunes, {'o': AGED}, [(62, 32), (100, 22), (104, 46), (66, 46)], 12),
        (field, {'o': SHADE}, [(110, 90), (140, 92), (136, 120), (104, 118)], 10),
        (field, {'o': SHADE}, [(84, 108), (106, 110), (104, 136), (82, 134)], 8),
        (hill, {'o': GREEN}, [(60, 136), (120, 150), (120, 186), (60, 186)], 7),
    ]
    for rows, legend, poly, n in marks:
        area = sorted(poly_set(poly))
        for _ in range(n * 30):
            if n <= 0:
                break
            x, y = rnd.choice(area)
            if stamp(rows, x, y, legend):
                n -= 1
    lake = ellipse_set(128, 176, 9, 6)  # a lake in the south (E's lakeside)
    if all(free(x, y) or (x, y) in lake for x, y in lake):
        pic.fill(grow(lake, 1, diag=False), INK)
        pic.fill(lake, SEA)
        pic.blit(['ss..', '..ss'], 124, 175, {'s': SEALINE})

    for y in range(H):                  # the burnt edge
        for x in range(W):
            d = burnt(x, y)
            if d < 3:
                pic.px[y][x] = INK
            elif d < 5:
                pic.px[y][x] = AGED
            elif d < 7 and pic.px[y][x] == PAPER and dither(x, y, 0.25):
                pic.px[y][x] = AGED
    for fx in (53, 106):                # the folds, down and across
        for y in range(H):
            if burnt(fx, y) >= 3 and (fx, y) not in ROAD and pic.px[y][fx] in (PAPER, AGED, SHADE):
                pic.px[y][fx] = WHITE
    for x in range(W):
        if burnt(x, 96) >= 3 and (x, 96) not in ROAD and pic.px[96][x] in (PAPER, AGED, SHADE):
            pic.px[96][x] = WHITE

    # the roads: red in an ink casing, a paper centre line; each bar's cap
    # (where the forks meet it) a stage's milestone, ink, a white post
    pic.fill(neighbours(ROAD | PARTS['pad'], diag=True), INK)
    pic.fill(PARTS['bar'] | PARTS['fork'], RED)
    pic.fill(dashes(), PAPER)
    pic.fill(PARTS['cap'], INK)
    for name, (r0, ls, rs) in ROAD_BARS.items():
        if name != '1':
            for i in range(2, 7):
                pic.put(ls[i] - 2, r0 + i, WHITE)
    for x, y in PARTS['pad']:           # the start pad: a chequer
        pic.put(x, y, BLACK if (x + (y - 83) // 2) % 2 == 0 else WHITE)

    for name, theme in STAGE_THEME.items():     # the stages' pictograms
        x, y = slots[name]
        for a, b in grow(icon_mask(ICONS[theme], x, y), 1, diag=False):
            if (a, b) not in ROAD and pic.get(a, b) != INK:
                pic.put(a, b, PAPER)
        pic.blit(ICONS[theme], x, y, ICON_PENS[theme])

    # the cartouche: ROUTE MAP on a plaque, the game's name on a ribbon
    title = 'ROUTE MAP'
    x0, y0 = 6, 5
    plaque(pic, x0, y0, x0 + sum(len(ROMAN[c][0]) + 1 for c in title) + 8, 24)
    x = x0 + 5
    for c in title:
        pic.blit(ROMAN[c], x, y0 + 5, {'#': INK})
        x += len(ROMAN[c][0]) + 1
    name = 'CROSS COUNTRY'
    rx0, rx1, ry0 = 16, 16 + small_width(name) + 9, 27
    ribbon = {(x, y) for x in range(rx0, rx1 + 1) for y in range(ry0, ry0 + 9)}
    ribbon -= {(rx0, ry0 + 4), (rx0 + 1, ry0 + 4), (rx1, ry0 + 4), (rx1 - 1, ry0 + 4),
               (rx0, ry0 + 3), (rx0, ry0 + 5), (rx1, ry0 + 3), (rx1, ry0 + 5)}     # (its ends notched)
    pic.fill(neighbours(ribbon, diag=False), INK)
    pic.fill(ribbon, WHITE)
    for x in range(rx0 + 3, rx1 - 2):
        pic.put(x, ry0 + 9, AGED)
    text_small(pic, name, rx0 + 5, ry0 + 1, RED)

    # the compass rose, N over it; the scale
    cx, cy = 22, 160
    for x, y in ellipse_set(cx, cy, 11.5, 22.5):
        if burnt(x, y) >= 6:
            pic.put(x, y, PAPER)
    compass(pic, cx, cy, 20, 13.5)
    pic.fill(ellipse_set(cx, cy, 0.6, 1.2), YELLOW)
    clear(pic, cx - 2, cy - 31, cx + 2, cy - 23)
    text_small(pic, 'N', cx - 1, cy - 30, INK)
    sx, sy = 44, 176
    clear(pic, sx - 3, sy - 2, sx + 33, sy + 11)
    for k in range(4):
        pic.rect(sx + 5 * k, sy, sx + 5 * k + 4, sy + 1, INK if k % 2 == 0 else WHITE)
    for x in range(sx - 1, sx + 21):
        pic.put(x, sy - 1, INK)
        pic.put(x, sy + 2, INK)
    pic.rect(sx - 1, sy - 1, sx - 1, sy + 2, INK)
    pic.rect(sx + 20, sy - 1, sx + 20, sy + 2, INK)
    text_small(pic, '0', sx - 2, sy + 4, INK)
    text_small(pic, '50', sx + 17, sy + 4, INK)
    text_small(pic, 'KM', sx + 26, sy + 4, INK)

    # the start: a chequered flag, START
    flag = ['okkwwkk', 'owwkkww', 'okkwwkk', 'owwkkww', 'o......', 'o......', 'o......', 'o......',
            'oo.....']
    for a, b in grow(icon_mask(flag, 12, 73), 1, diag=False):
        if (a, b) not in ROAD and pic.get(a, b) != INK:
            pic.put(a, b, PAPER)
    pic.blit(flag, 12, 73, {'o': INK, 'w': WHITE, 'k': BLACK})
    clear(pic, 7, 94, 8 + small_width('START'), 102)
    text_small(pic, 'START', 8, 95, INK)

    for g in GOALS:                     # the goals' shields
        shield(pic, g)
    return pic.px
