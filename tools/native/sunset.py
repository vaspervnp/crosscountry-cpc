#!/usr/bin/env python3
"""The endings' pictures (tools/native/endings.py): the five goals at sunset.
A stitched canvas banner, cream with a red hem and chequered ends, GOAL
painted on it in a leaning slab letter, sags on ropes between posts that
are the goal's own: A two black pines, B the castle gate's towers, C
maypoles in garlands, D harbour piles with lifebuoys, E two birches.  Under
a mauve to yellow sky and a low sun the goal's landmark stands warm or
dark against it (the lodge under the peaks, the castle on its hill, the
windmill over the tulip fields, the lighthouse on its headland over the
sea, the lake and its boats), the road runs to it, the car is parked on
it, side on (the race's red roadster as a toy, design C, "Toy box": big
round wheels, round haunches, black outlines, flat fills); the HUD's
labels on a black band.  Drawn for the CPC: Mode 0,
160 x 192 (24 rows of 8 lines, 32 cells of 5 pixels), a pixel twice as
wide as tall, in firmware colours (endings.py gives them pens).

What the ending moves over it is left to it (src/native/ending.asm):
the HUD's values (lines 0-15: here as the goal leaves them), the car where
the logic's stands (CAR_X, CAR_Y: rows 19-23), the ground under it for the
people, the sky over it for A's toss; at B its script takes the car apart
(apart: the hood and the boot up, steam, smoke, the wheels off).

Usage: sunset.py out.png        (the five, a pixel 4 x 2)
"""
import math
import random
import sys

from PIL import Image, ImageDraw

W, H = 160, 192
HUD_LINES = 16
HORIZON = 120                   # the landmarks' foot, the ground's top
GOALS = 'ABCDE'                 # (the endings 0-4: stages 10-14)

# the 27 firmware colours (9 G + 3 R + B, levels 0-2)
(BLACK, BLUE, BBLUE, RED, MAGENTA, MAUVE, BRED, PURPLE, BMAGENTA, GREEN, CYAN,
 SKY, YELLOW, GREY, PBLUE, ORANGE, PINK, PMAGENTA, BGREEN, SEAGREEN, BCYAN, LIME,
 PGREEN, PCYAN, BYELLOW, PYELLOW, WHITE) = range(27)


def firmware_rgb(f):
    g, rest = divmod(f, 9)
    r, b = divmod(rest, 3)
    return r * 127, g * 127, b * 127


class Pic:
    """160 x 192 firmware colours; the shapes PIL's (its polygons', ellipses'
    and lines' pixels), stamped in a colour."""
    def __init__(self, ink):
        self.px = [[ink] * W for _ in range(H)]

    def put(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            self.px[y][x] = c

    def hline(self, x0, x1, y, c):
        for x in range(max(0, x0), min(W, x1)):
            self.put(x, y, c)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(max(0, y0), min(H, y1)):
            self.hline(x0, x1, y, c)

    def stamp(self, draw, c, where=None):
        """The pixels draw(ImageDraw) sets, in c, where where(x, y) holds."""
        im = Image.new('L', (W, H), 0)
        draw(ImageDraw.Draw(im))
        d = im.load()
        for y in range(H):
            for x in range(W):
                if d[x, y] and (where is None or where(x, y)):
                    self.px[y][x] = c

    def poly(self, pts, c, where=None):
        self.stamp(lambda d: d.polygon(pts, fill=1), c, where)

    def ellipse(self, cx, cy, rx, ry, c, where=None):
        self.stamp(lambda d: d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=1), c, where)

    def line(self, pts, c):
        self.stamp(lambda d: d.line(pts, fill=1), c)

    def sprite(self, rows, c, x, y):
        """A pixel map (strings: '#' c)."""
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch == '#':
                    self.put(x + i, y + j, c)


def vgrad(p, y0, y1, bands, dither=3):
    """Bands of colour top to bottom, each band's last `dither` lines
    checkered with the next."""
    n = len(bands)
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0) * n
        k = min(n - 1, int(t))
        c = bands[k]
        if k + 1 < n and t - k > 1 - dither / max(1, (y1 - y0) / n):
            for x in range(W):
                p.put(x, y, bands[k + 1] if (x + y) % 2 else c)
        else:
            p.hline(0, W, y, c)


# --- the HUD's band: its labels, its values as the goal leaves them (the
# code draws the score's, the time's and the gear's cells) ---------------------------
FONT = {
    'S': ['.###', '#...', '#...', '.##.', '...#', '...#', '###.'],
    'C': ['.###', '#...', '#...', '#...', '#...', '#...', '.###'],
    'O': ['.##.', '#..#', '#..#', '#..#', '#..#', '#..#', '.##.'],
    'R': ['###.', '#..#', '#..#', '###.', '#.#.', '#..#', '#..#'],
    'E': ['####', '#...', '#...', '###.', '#...', '#...', '####'],
    'T': ['####', '.#..', '.#..', '.#..', '.#..', '.#..', '.#..'],
    'I': ['###.', '.#..', '.#..', '.#..', '.#..', '.#..', '###.'],
    'M': ['#..#', '####', '####', '#..#', '#..#', '#..#', '#..#'],
    'P': ['###.', '#..#', '#..#', '###.', '#...', '#...', '#...'],
    'D': ['###.', '#..#', '#..#', '#..#', '#..#', '#..#', '###.'],
    'L': ['#...', '#...', '#...', '#...', '#...', '#...', '####'],
    '0': ['.##.', '#..#', '#.##', '##.#', '#..#', '#..#', '.##.'],
    '1': ['.#..', '##..', '.#..', '.#..', '.#..', '.#..', '###.'],
    '2': ['.##.', '#..#', '...#', '..#.', '.#..', '#...', '####'],
    '4': ['#..#', '#..#', '#..#', '####', '...#', '...#', '...#'],
    '5': ['####', '#...', '###.', '...#', '...#', '#..#', '.##.'],
    '6': ['.##.', '#...', '###.', '#..#', '#..#', '#..#', '.##.'],
    '7': ['####', '...#', '..#.', '..#.', '.#..', '.#..', '.#..'],
    '8': ['.##.', '#..#', '#..#', '.##.', '#..#', '#..#', '.##.'],
}
GEAR = ['.#..', '.###', '.#..', '.#..', '.#..', '###.', '###.']


def text(p, s, x, y, c):
    for ch in s:
        p.sprite(FONT[ch], c, x, y)
        x += 5


def hud(p):
    """Score row 1 cols 0-7, time 12-13, the gear col 17, the speed's digit
    col 27."""
    p.rect(0, 0, W, HUD_LINES, BLACK)
    for s, x in (('SCORE', 10), ('TIME', 55), ('SPEED', 95), ('L', 86)):
        text(p, s, x, 0, BYELLOW)
    text(p, '24871650', 0, 8, WHITE)
    text(p, '17', 60, 8, WHITE)
    p.sprite(GEAR, WHITE, 86, 8)
    text(p, '0', 135, 0, WHITE)


# --- the car: the toy roadster from the side, parked, its nose right (design C,
# "Toy box": the race's red car, chibi: big round wheels, round haunches, a
# frog-eyed lamp, black outlines, flat fills, one glint top left) -----------------
CAR_X, CAR_Y = 56, 154          # its box: 52 x 17 rows of 2 lines (to line 188)
CAR_INK = {'K': BLACK, 'R': BRED, 'r': RED, 'P': PINK, 'W': WHITE, 'G': GREY, 'C': BCYAN,
           'Y': PYELLOW, 'O': ORANGE}
# a row 2 lines, a pixel as wide as tall: the rear haunch over the rear wheel
# (its top row 2), the cockpit behind the door (its top row 7: the seats'
# backs over it, the people's frames' heads there, people.py CAR), the
# windscreen, the cowl (row 5) and the front haunch over the front wheel,
# its lamp; the tail lamp, the bumpers; the wheels (rows 6-16) yellow hubs
CAR = """
....................................................
....................................................
.....KKKKKK.............KK..........................
...KKPPPPPPK............KWK.........................
..KPWRRRRRRPK...........KWCK.........KKKKKKKK.KKK...
.KPRRRRRRRRRPK.KK...KK..KKKKKKKKKKKKPPPPPPPPKKWYYK..
KWRRRRRKKKRRRPKKK...KK..KPPPPPPPPPPPPWRKKKRRRKYYYK..
KRRRRKKKKKKKRRPKKKKKKKKKKRRRRRRRRRRRRKKKKKKKRRKKK...
.KRRKKKKKKKKKRRPPPPPPPPPKRRRRRRRRRRRKKKKKKKKKRRRK...
WWRRKKKWYYKKKRRRWGRRRRRRKRRRRRRRRRRRKKKWYYKKKRRRWWW.
GGRKKKWYYYYKKKRRRRRRRRRRKRRRRRRRRRRKKKWYYYYKKKRRGGG.
.KrKKKYYKYOKKKrrrrrrrrrrKrrrrrrrrrrKKKYYKYOKKKrrrK..
..KKKKYYYOOKKKKKKKKKKKKKKKKKKKKKKKKKKKYYYOOKKKKKK...
....KKKYOOKKK.......................KKKYOOKKK.......
....KKKKKKKKK.......................KKKKKKKKK.......
.....KKKKKKK.........................KKKKKKK........
.......KKK.............................KKK..........
""".split()
WHEELS = (8, 40)                # (the wheels' centres' columns, row 11)


def art(p, rows, col, row, back=None):
    """A pixel map over the car's box (CAR_INK's letters, a row 2 lines;
    '.' nothing, 'x' the picture behind the car: back)."""
    for j, line in enumerate(rows):
        for i, ch in enumerate(line):
            if ch == '.':
                continue
            x, y = CAR_X + col + i, CAR_Y + 2 * (row + j)
            for yy in (y, y + 1):
                if 0 <= x < W and 0 <= yy < H:
                    p.px[yy][x] = back[yy][x] if ch == 'x' else CAR_INK[ch]


def car(p):
    for yy, hw in ((188, 25), (189, 23)):                # its shadow
        p.hline(CAR_X + 25 - hw, CAR_X + 26 + hw, yy, BLACK)
    art(p, CAR, 0, 0)


# B's script takes the roadster apart (tools/native/endings.py, its steps):
# 1 the hood up (the engine), the boot up (a suitcase), steam; 2 smoke; 3 the
# wheels off (the hubs bare, the tyres flat on the road beside it); all of it
# in the car's rows (lines 152-191: the script's cells), so from row -1
OPEN = [
    (0, -1, ['.KK...........',          # the boot's lid up (hinged at the
             'KPRK..........',          # back), a suitcase in the boot
             'KPRK..........',
             'KPRKxxxKKKxxx.',
             'KPRKKOOOOOOK..',
             '.KPKKOWOOOOKK.',
             '.KKKKKKKKKKKKK']),
    (29, -1, ['..............KKK...',    # the hood up (hinged by the
              '............KKPPK...',    # windscreen), the engine in its bay
              '.........KKKPPRK....',
              '......KKKPPRRKK.....',
              '...KKKPPRRKKKxxxx...',
              'KKKPPRRKKKKGWGGKK...',
              'KRRKKKKKGGGGGGOOGK..',
              'KKKKKKKKKKKKKKKKKKK.']),
]
STEAM = [(45, 0, ['.KK.', 'KWWK', 'KWGK', '.KK.'])]
SMOKE = [(36, -1, ['...KK..KKK...',
                   '..KWWKKWWWK..',
                   '.KWWWWWWWWGK.',
                   'KWWWWWWWWGGK.',
                   '.KGGWWGGGGK..',
                   '..KKKKKKKK...'])]
BARE = ['.KKKKKKKKK.',                  # a wheel off: its arch, the drum
        'KKKKKKKKKKK',
        'KKKKGGGKKKK',
        'KKKGWGGGKKK',
        'KKKGGKGGKKK',
        'KKKKGGGKKKK',
        'KKKKKKKKKKK',
        'xxxxxxxxxxx',
        'xxxxxxxxxxx',
        'xxxxxxxxxxx',
        'xxxxxxxxxxx']
TYRE = ['.KKKKKKKKK.', 'KKGGGGGGGKK', '.KKKKKKKKK.']


def apart(p, level, back):
    """The roadster (car()) taken apart as far as level (1-3); back: the
    picture without it."""
    for col, row, rows in OPEN + STEAM + (SMOKE if level >= 2 else []):
        art(p, rows, col, row, back)
    if level < 3:
        return
    for wc in WHEELS:                                   # the wheels off: the arches bare
        art(p, BARE, wc - 5, 6, back)
    for col in (-11, 53):                               # the tyres, flat on the road
        art(p, TYRE, col, 14, back)


# --- the scenery ------------------------------------------------------------------

def ridge(p, pts, c, y_bottom, where=None):
    """A range: its outline's points left to right, filled down."""
    p.poly([(pts[0][0], y_bottom)] + pts + [(pts[-1][0], y_bottom)], c, where)


def snowcaps(p, peaks, snow, shade):
    """Per peak (x, y, half width, depth) a cap, its right half shaded."""
    for x, y, hw, dep in peaks:
        rnd = random.Random(x * 7 + y)
        for yy in range(y, y + dep):
            half = hw * (yy - y) / dep
            jag = rnd.randint(-1, 1) if yy > y + 2 else 0
            for xx in range(int(x - half) + jag, int(x + half) + 1):
                p.put(xx, yy, snow if xx < x + 1 else shade)


def pine(p, x, base, h, c):
    """Tiers of triangles, x its centre."""
    for k in range(4):
        top = base - h + k * h // 5
        hw = max(1, h // 6 + k * h // 14)
        bot = top + h * 2 // 5
        p.poly([(x, top), (x - hw, bot), (x + hw, bot)], c)
        p.poly([(x + 1, top + 2), (x + 1, bot), (x + hw, bot)], c)     # (its shade)


def road(p, x_top, w_top):
    """From the horizon (centre x_top, width w_top) to the bottom (150 wide,
    centred): grey, its edges and a dashed centre line pale yellow."""
    for y in range(HORIZON, H):
        t = (y - HORIZON) / (H - HORIZON)
        cx = x_top + (80 - x_top) * t
        hw = (w_top + (150 - w_top) * t) / 2
        x0, x1 = int(cx - hw), int(cx + hw)
        p.hline(x0, x1, y, GREY)
        ew = max(1, int(1 + 2 * t))
        p.hline(x0, x0 + ew, y, PYELLOW)
        p.hline(x1 - ew, x1, y, PYELLOW)
        seg = int(6 + 20 * t * t)
        if (y - HORIZON) % max(4, seg) < max(2, seg // 2):
            p.hline(int(cx - 0.5 - t), int(cx + 0.5 + t) + 1, y, PYELLOW)


# the landmarks: each from the sky's foot to the horizon
def pines(p):
    """A: snowy peaks, a black pine wood, the lodge at the road's end."""
    ridge(p, [(0, 92), (14, 82), (26, 90), (44, 66), (60, 86), (74, 78), (92, 94), (108, 70),
              (124, 88), (140, 76), (160, 92)], MAGENTA, HORIZON)
    snowcaps(p, [(14, 82, 6, 6), (44, 66, 10, 12), (74, 78, 6, 7), (108, 70, 9, 11), (140, 76, 7, 9)],
             PINK, PURPLE)
    rnd = random.Random(3)
    p.rect(0, 104, W, HORIZON, BLACK)
    for x in range(-2, W + 4, 5):
        pine(p, x + rnd.randint(-1, 1), 108 + rnd.randint(-1, 2), 12 + rnd.randint(0, 6), BLACK)
    x0, x1, y0 = 104, 132, 104
    p.rect(x0, y0, x1, HORIZON, RED)
    for y in range(y0 + 1, HORIZON, 3):
        p.hline(x0, x1, y, BLACK)
    mx = (x0 + x1) // 2
    p.poly([(x0 - 5, y0 + 1), (mx, y0 - 11), (x1 + 5, y0 + 1)], BLACK)
    p.poly([(x0 - 3, y0 - 1), (mx, y0 - 11), (x1 + 3, y0 - 1)], PINK)
    p.hline(x0 - 5, x1 + 5, y0 + 1, BLACK)
    p.rect(x1 - 7, y0 - 13, x1 - 4, y0 - 6, BLACK)      # the chimney, its smoke
    p.rect(mx - 3, y0 + 6, mx + 3, HORIZON, BYELLOW)
    p.rect(x0 + 3, y0 + 5, x0 + 8, y0 + 10, BYELLOW)
    p.rect(x1 - 8, y0 + 5, x1 - 3, y0 + 10, BYELLOW)
    for k, (x, y) in enumerate(((x1 - 5, 86), (x1 - 2, 80), (x1 + 2, 75))):
        p.ellipse(x, y, 2 + k, 2 + k, PINK)


def castle(p):
    """B: the castle on its green hill, lit orange, its gate black."""
    ridge(p, [(0, 100), (30, 94), (60, 100), (100, 96), (130, 90), (160, 98)], MAGENTA, HORIZON)
    p.ellipse(84, 112, 56, 22, GREEN)
    p.rect(0, 112, W, HORIZON, GREEN)
    p.rect(58, 84, 112, 104, ORANGE)                    # the curtain wall
    for x in range(58, 112, 4):
        p.rect(x, 81, x + 2, 84, ORANGE)
    p.rect(58, 100, 112, 104, RED)
    p.rect(74, 60, 96, 104, ORANGE)                     # the keep
    p.rect(90, 60, 96, 104, RED)
    for x in range(74, 96, 4):
        p.rect(x, 56, x + 2, 60, ORANGE)
    p.rect(84, 42, 85, 57, BLACK)
    p.poly([(85, 42), (93, 45), (85, 48)], BYELLOW)
    for tx in (54, 116):                                # the round towers
        p.rect(tx - 5, 70, tx + 5, 104, ORANGE)
        p.rect(tx + 2, 70, tx + 5, 104, RED)
        p.poly([(tx - 6, 70), (tx, 52), (tx + 6, 70)], BRED)
        p.poly([(tx, 52), (tx + 6, 70), (tx + 2, 70)], RED)
        p.rect(tx, 46, tx + 1, 53, BLACK)
        p.poly([(tx + 1, 46), (tx + 6, 48), (tx + 1, 50)], BYELLOW)
        p.rect(tx - 1, 78, tx + 1, 84, BLACK)
    for wx in (79, 86):
        p.rect(wx, 66, wx + 2, 72, BLACK)
    p.rect(82, 78, 84, 84, BLACK)
    p.ellipse(85, 98, 5, 6, BLACK)                      # the gate, the path down
    p.rect(80, 98, 91, 104, BLACK)
    p.poly([(80, 104), (90, 104), (96, HORIZON), (76, HORIZON)], GREY)


def flowers(p):
    """C: tulip fields in rows to the vanishing point, the windmill black."""
    p.rect(0, 100, W, HORIZON, MAGENTA)
    ridge(p, [(0, 104), (40, 98), (90, 104), (130, 97), (160, 102)], MAGENTA, HORIZON)
    rnd = random.Random(5)
    for x in range(0, W, 7):                            # the far tree line
        r = rnd.randint(2, 3)
        p.ellipse(x + rnd.randint(0, 3), 103, r, r * 2 - 1, BLACK)
    rows = [BRED, BYELLOW, PINK, ORANGE]
    for y in range(106, H):                             # a row of blooms, a furrow
        for x in range(W):                              # (a third of its width) green
            f = (x - 80) / (y - 92) * 7 + 100.5
            k = int(math.floor(f))
            if f - k < 0.3:
                p.put(x, y, GREEN)
            else:
                p.put(x, y, GREEN if (y <= 110 and (x + y) % 2) else rows[k % len(rows)])
    mx, top = 30, 66
    p.poly([(mx - 6, 112), (mx - 3, top), (mx + 3, top), (mx + 6, 112)], BLACK)
    p.poly([(mx + 1, top), (mx + 3, top), (mx + 6, 112), (mx + 2, 112)], BLACK)
    p.poly([(mx - 5, top + 1), (mx, top - 6), (mx + 5, top + 1)], BLACK)
    p.rect(mx - 1, 102, mx + 2, 112, BLACK)
    p.rect(mx - 1, 82, mx + 1, 86, BYELLOW)
    hub = (mx, top - 1)
    for a in (0.6, 0.6 + math.pi / 2, 0.6 + math.pi, 0.6 + 3 * math.pi / 2):
        ex, ey = hub[0] + 13 * math.cos(a), hub[1] + 26 * math.sin(a)
        p.line([hub, (ex, ey)], BLACK)
        nx, ny = -math.sin(a) * 2.5, math.cos(a) * 5     # the sail beside the arm
        qx, qy = hub[0] + 0.25 * (ex - hub[0]), hub[1] + 0.25 * (ey - hub[1])
        p.poly([(qx, qy), (ex, ey), (ex + nx, ey + ny), (qx + nx, qy + ny)], BLACK)
    p.put(hub[0], hub[1], BLACK)


def lighthouse(p, lx=120, top=66):
    """D: the sea to the horizon, the headland right, the lighthouse on it."""
    p.rect(0, 98, W, HORIZON + 4, MAGENTA)
    rnd = random.Random(9)
    for y in range(100, HORIZON + 4, 3):                # the sun's glints
        for _ in range(5):
            x = rnd.randrange(W)
            p.hline(x, x + rnd.randint(2, 5), y, BYELLOW)
    p.poly([(88, HORIZON + 4), (96, 102), (108, 97), (160, 94), (160, HORIZON + 4)], RED)
    p.poly([(88, HORIZON + 4), (96, 102), (100, 101), (98, HORIZON + 4)], BLACK)
    p.poly([(96, 101), (108, 96), (160, 93), (160, 97), (108, 99)], GREEN)
    hx = lx + 12 if lx + 30 < W else lx - 26            # the keeper's house
    p.rect(hx, 86, hx + 14, 95, PINK)
    p.poly([(hx - 2, 87), (hx + 7, 80), (hx + 16, 87)], BRED)
    p.rect(hx + 4, 89, hx + 7, 93, BYELLOW)
    base = 96
    p.poly([(lx - 5, base), (lx - 3, top), (lx + 3, top), (lx + 5, base)], PINK)
    for y in range(top + 4, base, 8):                   # its bands
        p.poly([(lx - 3 - (y - top) // 16, y), (lx + 3 + (y - top) // 16, y),
                (lx + 3 + (y + 4 - top) // 16, y + 4), (lx - 3 - (y + 4 - top) // 16, y + 4)], BRED)
    p.poly([(lx + 1, top), (lx + 3, top), (lx + 5, base), (lx + 2, base)], MAGENTA)
    p.rect(lx - 5, top - 2, lx + 6, top, BLACK)         # the gallery, the lamp
    p.rect(lx - 3, top - 9, lx + 4, top - 2, BYELLOW)
    p.rect(lx - 1, top - 9, lx + 1, top - 2, WHITE)
    p.poly([(lx - 4, top - 9), (lx, top - 14), (lx + 5, top - 9)], BLACK)
    p.put(lx, top - 15, BLACK)


def lakeside(p):
    """E: peaks over the lake and their mirror, the jetty, two sailing boats."""
    pts = [(0, 90), (18, 78), (34, 88), (52, 70), (70, 86), (88, 76), (104, 90), (122, 72),
           (142, 86), (160, 80)]
    ridge(p, pts, MAGENTA, 100)
    snowcaps(p, [(18, 78, 6, 6), (52, 70, 8, 9), (88, 76, 6, 7), (122, 72, 8, 9)], PINK, PURPLE)
    p.rect(0, 100, W, HORIZON + 2, PURPLE)
    p.poly([(0, 100)] + [(x, 200 - y) for x, y in pts] + [(160, 100)], MAGENTA,
           where=lambda x, y: y < HORIZON + 2)
    rnd = random.Random(4)
    for y in range(102, HORIZON + 2, 3):                # the sun's glints
        for _ in range(4):
            x = rnd.randrange(W)
            p.hline(x, x + rnd.randint(3, 7), y, BYELLOW)
    for x in range(0, W, 4):                            # the far shore's trees
        p.rect(x, 98, x + 3, 101, BLACK)
        p.put(x + 1, 97, BLACK)
    p.rect(98, 108, 150, 110, RED)                      # the jetty, the boats
    for x in range(100, 150, 8):
        p.rect(x, 110, x + 1, 115, BLACK)
    for bx, h in ((112, 22), (134, 18)):
        p.poly([(bx - 6, 104), (bx + 7, 104), (bx + 5, 108), (bx - 4, 108)], BLACK)
        p.rect(bx, 104 - h, bx + 1, 104, BLACK)
        p.poly([(bx - 1, 104 - h + 2), (bx - 1, 102), (bx - 9, 102)], PYELLOW)
        p.poly([(bx + 2, 104 - h + 4), (bx + 2, 102), (bx + 7, 102)], PYELLOW)
    p.rect(0, HORIZON + 2, W, H, GREEN)


LANDMARKS = {'A': pines, 'B': castle, 'C': flowers, 'D': lighthouse, 'E': lakeside}
ROADS = {'A': (80, 10), 'B': (86, 10), 'C': (80, 8), 'D': (104, 8), 'E': (90, 8)}   # its top's x, width


# --- the banner: GOAL in a slab letter, a row 2 lines, leaning right -----------------
GOAL = {
    'G': ['.#######.', '###...###', '###......', '###......', '###..####', '###...###',
          '###...###', '.#######.'],
    'O': ['.#######.', '###...###', '###...###', '###...###', '###...###', '###...###',
          '###...###', '.#######.'],
    'A': ['..#####..', '.###.###.', '###...###', '###...###', '#########', '###...###',
          '###...###', '###...###'],
    'L': ['####.....', '.###.....', '.###.....', '.###.....', '.###.....', '.###....#',
          '.###...##', '#########'],
}
BANNER = (26, 134, 25, 24)              # the canvas: x0, x1, its top, its depth


def lean(rows, slope=3):
    """A glyph leaning right: row j shifted by (rows - 1 - j) // slope."""
    n = len(rows)
    pad = (n - 1) // slope
    return ['.' * ((n - 1 - j) // slope) + row + '.' * (pad - (n - 1 - j) // slope)
            for j, row in enumerate(rows)]


def word(p, s, cx, y, face, shadow, gap=2):
    """s centred on cx from line y, a glyph's row on 2 lines: its drop shadow
    (+1, +2, the face's pixels and their neighbours) under the face."""
    m, x = set(), 0
    for ch in s:
        g = lean(GOAL[ch])
        m |= {(x + i, 2 * j + k) for j, row in enumerate(g) for i, c in enumerate(row) if c == '#'
              for k in (0, 1)}
        x += len(g[0]) + gap
    x0 = cx - (x - gap) // 2
    near = {(a + dx, b + dy) for a, b in m for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    for a, b in near:
        p.put(x0 + a + 1, y + b + 2, shadow)
    for a, b in m:
        p.put(x0 + a, y + b, face)


def canvas(p, ties):
    """The canvas sagging between the posts' ties ((x, y) left, right) on two
    ropes each: cream, a red hem stitched white, chequered ends, GOAL painted
    red with a dark drop shadow."""
    x0, x1, top, dep = BANNER

    def sag(x):
        return top + round(3 * (1 - ((x - (x0 + x1) / 2) / ((x1 - x0) / 2)) ** 2))
    (lx, ly), (rx, ry) = ties
    p.line([(lx, ly), (x0, sag(x0) + 1)], BLACK)
    p.line([(rx, ry), (x1 - 1, sag(x1 - 1) + 1)], BLACK)
    p.line([(lx, ly + 2), (x0, sag(x0) + dep - 2)], BLACK)
    p.line([(rx, ry + 2), (x1 - 1, sag(x1 - 1) + dep - 2)], BLACK)
    for x in range(x0, x1):
        t = sag(x)
        p.rect(x, t, x + 1, t + dep, PYELLOW)
        p.put(x, t, RED)
        p.put(x, t + dep - 1, RED)
        p.put(x, t + 2, BRED)
        p.put(x, t + dep - 3, BRED)
        if x % 3 == 0:
            p.put(x, t + 1, WHITE)
            p.put(x, t + dep - 2, WHITE)
        if x < x0 + 9 or x >= x1 - 9:
            for y in range(t + 4, t + dep - 4):
                p.put(x, y, BLACK if ((x - x0) // 3 + (y - t - 4) // 4) % 2 else WHITE)
    for x in (x0, x1 - 1):
        p.rect(x, sag(x), x + 1, sag(x) + dep, RED)
        p.put(x, sag(x) + 1, BLACK)
        p.put(x, sag(x) + dep - 2, BLACK)
    word(p, 'GOAL', 81, top + 6, BRED, RED)


def posts(p, goal):
    """The goal's own posts at the screen's sides: the ropes' ties."""
    if goal == 'A':                                     # two black pines
        for x in (7, 152):
            p.rect(x - 1, 20, x + 2, 152, BLACK)
            for k, y in enumerate(range(14, 140, 16)):
                hw = 5 + k
                p.poly([(x, y), (x - hw, y + 18), (x + hw, y + 18)], BLACK)
                p.poly([(x + 1, y + 2), (x + hw, y + 18), (x + 1, y + 18)], BLACK)
        return (9, 30), (150, 30)
    if goal == 'B':                                     # the gate's round towers
        for x0 in (0, 144):
            p.rect(x0, 26, x0 + 16, 152, ORANGE)
            p.rect(x0 + 11, 26, x0 + 16, 152, RED)
            for y in range(32, 150, 8):                 # the courses
                for x in range(x0 + (y // 8) % 2 * 4, x0 + 16, 8):
                    p.rect(x, y, x + 1, y + 4, RED)
                p.hline(x0, x0 + 16, y, RED)
            for x in range(x0, x0 + 16, 5):
                p.rect(x, 20, x + 3, 26, ORANGE)
            p.rect(x0 + 6, 44, x0 + 9, 54, BLACK)
            p.rect(x0 + 7, 16, x0 + 8, 21, BLACK)
            p.poly([(x0 + 8, 16), (x0 + 15, 18), (x0 + 8, 20)], BYELLOW)
        return (16, 34), (144, 34)
    if goal == 'C':                                     # maypoles in garlands
        bloom = [BRED, BYELLOW, PINK, WHITE]
        for x in (8, 151):
            p.rect(x - 1, 22, x + 2, 152, RED)
            for k, y in enumerate(range(24, 150, 4)):
                p.put(x - 1 + (k % 3), y, bloom[k % len(bloom)])
                p.put(x - 1 + (k + 1) % 3, y + 1, GREEN)
            p.ellipse(x, 20, 5, 6, GREEN)
            for k, (dx, dy) in enumerate(((-3, -3), (2, -4), (4, 1), (-4, 2), (0, 5), (1, -1))):
                p.put(x + dx, 20 + dy, bloom[k % len(bloom)])
            for k in range(3):                          # the ribbons
                p.line([(x, 26), (x - 4 + 4 * k, 46 + 2 * k)], bloom[k])
        return (10, 30), (149, 30)
    if goal == 'D':                                     # harbour piles, a lifebuoy each
        for x in (8, 151):
            p.rect(x - 3, 22, x + 4, 152, RED)
            p.rect(x + 2, 22, x + 4, 152, BLACK)
            for y in range(40, 150, 14):
                p.rect(x - 3, y, x + 4, y + 2, ORANGE)
            p.rect(x - 4, 18, x + 5, 22, BLACK)
            p.ellipse(x, 70, 5, 9, BRED)
            p.ellipse(x, 70, 2, 4, GREEN)
            for dy in (-8, 7):
                p.rect(x - 1, 70 + dy, x + 2, 70 + dy + 2, WHITE)
            p.rect(x - 5, 69, x - 3, 71, WHITE)
            p.rect(x + 4, 69, x + 6, 71, WHITE)
        return (11, 30), (148, 30)
    for x, flip in ((8, 1), (151, -1)):                 # E: two birches, their crowns
        p.rect(x - 2, 20, x + 2, 152, PINK)             # in the corners
        rnd = random.Random(x)
        for y in range(24, 150, 6):
            p.hline(x - 2 + rnd.randint(0, 2), x + rnd.randint(0, 2), y + rnd.randint(0, 2), BLACK)
        p.ellipse(x + 4 * flip, 22, 11, 10, GREEN)
        p.ellipse(x + 8 * flip, 30, 7, 6, GREEN)
        for k in range(14):
            rx = x + flip * rnd.randint(-4, 14)
            p.put(rx, rnd.randint(16, 34), ORANGE)
    return (10, 34), (149, 34)


# --- the sky: mauve to yellow, the sun low (its place per goal), hazed --------------
SKY_BANDS = [MAUVE, PURPLE, PINK, ORANGE, BYELLOW]
SUN = {'A': (66, 96), 'B': (40, 98), 'C': (100, 102), 'D': (58, 94), 'E': (80, 92)}


def sun(p, x, y):
    p.ellipse(x, y, 9, 17, BYELLOW, where=lambda xx, yy: (xx + yy) % 2 == 0)
    p.ellipse(x, y, 7, 13, PYELLOW)
    p.ellipse(x - 1, y - 2, 4, 7, WHITE)
    for yy in (y + 4, y + 8, y + 11):
        p.hline(x - 9, x + 10, yy, ORANGE)


def picture(goal, with_car=True, wreck=0):
    """Goal goal's (A-E) picture: 192 rows of 160 firmware colours (without
    the car: what is behind it; wreck: the car taken apart so far, apart)."""
    p = Pic(MAUVE)
    vgrad(p, HUD_LINES, HORIZON, SKY_BANDS)
    sun(p, *SUN[goal])
    p.rect(0, HORIZON, W, H, GREEN)
    LANDMARKS[goal](p)
    road(p, *ROADS[goal])
    canvas(p, posts(p, goal))
    if with_car:
        car(p)
    if wreck:
        apart(p, wreck, picture(goal, with_car=False))
    hud(p)
    return p.px


def image(px, sx=4, sy=2):
    im = Image.new('RGB', (W, H))
    im.putdata([firmware_rgb(c) for row in px for c in row])
    return im.resize((W * sx, H * sy), Image.NEAREST)


def main(out):
    sheet = Image.new('RGB', (3 * W * 4, 2 * H * 2))
    for k, g in enumerate(GOALS):
        sheet.paste(image(picture(g)), (k % 3 * W * 4, k // 3 * H * 2))
    sheet.save(out)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
