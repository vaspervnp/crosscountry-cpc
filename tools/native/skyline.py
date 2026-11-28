#!/usr/bin/env python3
"""The stages' horizons drawn for the CPC (CROSS COUNTRY: the game's
look, design C "Toy box", the loading screen's country: tools/native/
splash.py): per stage its panorama, 1024 pixels round (128 cells,
scrolling round) by its kept rows (a row a cell, 8 pixels by 4 line pairs:
tools/native/horizon.py, the logic's rows, the bottom 8 at most; 3a's, 4a's
and 4d's more, horizon.py TALLER: the logic's one row a strip under the
HUD), a pixel its pen: the race's sprite pens 7-15 and 0, the stage's sky
(its ink; orange left out under 2b's and 4c's orange skies).

A toy landscape in flat colours: smooth rounded hills and mountains, each
a base tone, its lit side (the upper left) a lighter pen in a clean band
along its ridge, its shade a clean band (the snow's and the rock's faces
split under the summit); snow caps as clean scalloped shapes; forests as
rows of lollipop and cone trees; houses, castles, windmills, a lighthouse
and boats as small chunky pictures; puffy round clouds.  No checker, no
gradient: every tone a pen.  Black outlines where they help a shape read
(the trees, the buildings), the far things without.  A pixel shows twice
as tall as wide (a line is 4 scanlines): the pictures are drawn squat,
the hills low (most of a stage's things in its bottom 3 rows, under the
HUD's place; the rows over them mostly sky, cheap to scroll).  Each
stage the kind of place its scenery and sky are: the coast, the village,
the farms at dusk, the desert, the snowy highlands, the lake, the
prairie, the night, the vineyards at sunset, the orchards; the last five the
goals' country as the endings show it (A the lodge under snowy peaks, B
the castle on its hill, C the windmills over the tulips, D the lighthouse
on its headland, E the lake and its boats).

Drawn for its cells: the land as shapes (masks: domes, peaks, mesas) shaded
by their own edges (the lit band where the outside is up and to the left,
the shade's where it is to the right), the trees, buildings, clouds and
sails small pictures (pixel maps); each a few units put on the cells' grid
(x a multiple of 8, the rows' 4 lines) more than once, so a stage needs
few images (IMAGES, the sky the first; stage 0 57: its banner's rows past
them): asserted.  Stage 0's start: as the countdown shows it (the scroll
64: cells 8-23) its bottom row the sea's cell but cells 13-15 (an islet),
all sky above it; start.py draws those cells from the sprite image, the
stage's script's tiles 1-4 (START_TILES), which `write` puts into
art/scenery.aseprite (by place) and `check` checks (horizon.py asserts it).

  png out.png      the 15 panoramas (a pixel 2 x 4: as the screen shows
                   it) on their skies, each in two halves
  write            stage 0's start cells into art/scenery.aseprite
  check            the sheet's against them (horizon.py asserts it)

Usage: skyline.py png out.png
       skyline.py write|check
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sprites'))
sys.path.insert(0, os.path.join(HERE, '..', 'road'))

S = 0                           # the sky
W, Y, K, G, C, O, R, P, N = 7, 8, 9, 10, 11, 12, 13, 14, 15     # (the race's sprite pens)
WIDE = 1024                     # (pixels around)
ROWS = (8, 8, 2, 5, 7, 8, 5, 2, 8, 3, 4, 3, 2, 5, 2)    # kept rows (horizon.py; 3a, 4a, 4d taller)
IMAGES = 80                     # (horizon.py)
START = 0                       # (the start line's stage)
START_IMAGES = 57               # (its banner's rows past them: tools/native/banner.py)
START_CELLS = range(8, 24)      # the countdown's (the scroll 64: tools/native/start.py)
START_ISLE = (13, 14, 15)       # (the start's cells: its sea's tile 1, then 2-4)
START_BLOCK = 'stage 1 set -> 2000'     # (stage 0's script's: the sheet's block)
START_TILES = (1, 2, 3, 4)

PEN = {'W': W, 'Y': Y, 'K': K, 'G': G, 'C': C, 'O': O, 'R': R, 'P': P, 'N': N, 's': S}


def rows_of(text):
    """A pixel map from a block of text (its lines, the common indent off):
    PEN's letters, '.' none."""
    lines = [l for l in text.split('\n') if l.strip()]
    ind = min(len(l) - len(l.lstrip()) for l in lines)
    return [l[ind:].rstrip() for l in lines]


def tinted(art, pairs):
    """A picture with its letters changed (pairs: from, to)."""
    t = str.maketrans(dict(pairs))
    return [r.translate(t) for r in art]


class Pano:
    """A panorama: its lines (4 a row) of WIDE pens, x around."""

    def __init__(self, rows):
        self.rows, self.h = rows, 4 * rows
        self.px = [[S] * WIDE for _ in range(self.h)]

    def put(self, x, y, q):
        if q is not None and 0 <= y < self.h:
            self.px[y][x % WIDE] = q

    def get(self, x, y):
        return self.px[y][x % WIDE] if 0 <= y < self.h else S

    def blit(self, x, y, art):
        """A pixel map at x, y (y from the bottom if negative: its last line
        on line h + y)."""
        if y < 0:
            y += self.h - len(art) + 1
        for j, r in enumerate(art):
            for i, ch in enumerate(r):
                if ch not in '. ':
                    self.put(x + i, y + j, PEN[ch])

    def at(self, x, foot, art):
        """A pixel map with its last line on line foot (above the top: cut)."""
        for j, r in enumerate(art):
            for i, ch in enumerate(r):
                if ch not in '. ':
                    self.put(x + i, foot - len(art) + 1 + j, PEN[ch])

    def stand(self, art, xs, sink=1, ground=None):
        """A picture stood on the land (ground: its pens, else any) at each x
        (its foot sink lines into it, at its middle column)."""
        for x in xs:
            m = x + len(art[0]) // 2
            top = next((y for y in range(self.h) if self.get(m, y) != S
                        and (ground is None or self.get(m, y) in ground)), self.h)
            self.at(x, top + sink - 1, art)

    def cells(self):
        """Per row its 128 cells (32 pens: 4 lines of 8)."""
        return [[tuple(self.px[4 * r + j][8 * c + i] for j in range(4) for i in range(8))
                 for c in range(WIDE // 8)] for r in range(self.rows)]


# --- the land: shapes (masks: sets of (x, y), x around) and their paint ------------
def dome(cx, foot, rx, ry, k=2.0, floor=None):
    """A rounded hill: its middle at x cx (a pixel's left edge), its foot on
    line foot (the first line under it), rx pixels each side, ry lines
    high (a superellipse of power k: 2 round, more a flatter top), down to
    line floor (foot if None)."""
    floor = foot if floor is None else floor
    out = set()
    for i in range(-rx, rx):
        t = (i + 0.5) / rx
        h = ry * (1 - abs(t) ** k) ** (1 / k)
        top = foot - int(h + 0.5)
        for y in range(top, floor):
            out.add(((cx + i) % WIDE, y))
    return out


def peak(cx, foot, h, half, top=2, floor=None):
    """A mountain: its summit over x cx (between two pixels: cx - 1 and cx
    alike), h lines over its foot (line foot), half pixels wide each side at
    the foot; its summit rounded (top: the summit's pixels flat)."""
    floor = foot if floor is None else floor
    out = set()
    for i in range(-half, half):
        d = abs(i + 0.5) - 0.5                  # (0 for the middle two)
        d = max(0, d - top / 2)
        t = d / max(1, half - top / 2)
        hh = h * (1 - t) ** 1.15 if t < 1 else 0
        y0 = foot - int(hh + 0.5)
        for y in range(y0, floor):
            out.add(((cx + i) % WIDE, y))
    return out


def tops(shape):
    """{x: its first line} of a shape."""
    out = {}
    for x, y in shape:
        if y < out.get(x, 1 << 20):
            out[x] = y
    return out


LIGHT = ((-1, -1), (-1, 0), (0, -1), (-2, -1))  # (the outside there: the lit band)


def paint(p, shape, body, lit=None, rim=1, shade=None, srim=1, line=None, edge=None,
          light=LIGHT, split=None, litx=None):
    """A shape filled with body, its lit band lit (rim pixels: where the
    outside is up and to the left, light; litx: only where it holds of x),
    its shade band shade (srim pixels where the outside is to the right),
    an outline line where the outside touches it (edge: only those
    directions, of (dx, dy); below the panorama is inside), split: (x, its
    right side's body, lit) a face turned from the light (a mountain's)."""
    def out(x, y):
        return y < p.h and ((x % WIDE, y) not in shape)
    for x, y in shape:
        b, l = body, lit
        if split is not None:
            sx, sb, sl = split
            if (x - sx) % WIDE < WIDE // 2:
                b, l = sb, sl
        q = b
        if shade is not None and any(out(x + k, y) for k in range(1, srim + 1)):
            q = shade
        if l is not None and (litx is None or litx(x)) and any(
                out(x + k * dx, y + k * dy) for dx, dy in light for k in range(1, rim + 1)):
            q = l
        if line is not None and any(out(x + dx, y + dy)
                                    for dx, dy in (edge or ((0, -1), (-1, 0), (1, 0)))):
            q = line
        p.put(x, y, q)


def rel(x, cx):
    """x less cx, round (-WIDE / 2 .. WIDE / 2)."""
    return (x - cx + WIDE // 2) % WIDE - WIDE // 2


def hill(p, cx, foot, rx, ry, body, lit=None, rim=1, line=K, k=2.0, floor=None, past=0.3,
         shade=None):
    """A rounded hill (dome's) painted: body, its lit crescent on its upper
    left (to past of rx right of its middle), an outline (line) but at its
    foot; -> its shape."""
    m = dome(cx, foot, rx, ry, k, floor)
    paint(p, m, body, lit, rim, line=line, shade=shade,
          litx=lambda x: rel(x, cx) < past * rx)
    return m


def snow(shape, cx, line, teeth=(0, 1, 2, 1)):
    """The part of a shape over line (lines) less a scallop: per pixel from
    cx (teeth by its distance, round) the snow's edge lower."""
    out = set()
    for x, y in shape:
        d = abs((x - cx + WIDE // 2) % WIDE - WIDE // 2)
        if y < line + teeth[d % len(teeth)]:
            out.add((x, y))
    return out


# --- what stands on it: pictures --------------------------------------------------
# (a pixel twice as tall as wide on the screen: drawn squat, half the lines)
def put_all(p, art, xs, y):
    """A picture at each x, on line y (blit's)."""
    for x in xs:
        p.blit(x, y, art)


# clouds: puffy, flat bottomed, white; their bases a band of shade
CLOUD = rows_of("""
    .....WWWW...........
    ..WWWWWWWWW..WWWW...
    WWWWWWWWWWWWWWWWWWW.
    .CCCCCCCCCCCCCCCCC..
    """)
PUFF = rows_of("""
    ...WWWW.....
    .WWWWWWWWW..
    .CCCCCCCC...
    """)
LONG = rows_of("""
    .......WWWWW..............
    .WWWWWWWWWWWWWWWWWWWWWWW..
    ..CCCCCCCCCCCCCCCCCCCCC...
    """)

# trees: lollipops (a round crown on a stick), outlined, lit top left
LOLLY = rows_of("""
    .KKK.
    KYNNK
    .KKK.
    ..K..
    """)
LOLLY_BIG = rows_of("""
    .KKKKK.
    KYYNNNK
    KNNNNNK
    .KKKKK.
    ...K...
    """)
POPLAR = rows_of("""
    .K.
    KNK
    KNK
    .K.
    """)
HOUSE = rows_of("""
    ..KKKK..
    .KPRRRK.
    KPRRRRRK
    .KWWWGK.
    .KWKWGK.
    """)
CHURCH = rows_of("""
    ...K......
    ..KRK.....
    ..KWK.....
    .KPRRK....
    .KPRRKKKK.
    KPRRRRRRRK
    .KWWWWWGK.
    .KWKWKWGK.
    """)
BOAT = rows_of("""
    ..WK...
    .WWKW..
    WWWKWW.
    KRRRRRK
    """)


# --- the stages -------------------------------------------------------------------
def sea(p, lines=3, glint=None, period=32):
    """The sea (or a lake) on the bottom lines: flat cyan, a white glint
    every period pixels (glint: its line from the sea's top, its pixels)."""
    for x in range(WIDE):
        for j in range(lines):
            g = glint and j == glint[0] and x % period in glint[1]
            p.put(x, p.h - lines + j, W if g else C)


def cliff(p, x0, x1, top, foot, round_r=3):
    """A headland's chalk: from x0 to x1 its top on line top, its corners
    rounded (round_r), down to line foot; -> its shape."""
    m = set()
    for x in range(x0, x1):
        t = top
        for e in (x - x0, x1 - 1 - x):
            if e < round_r:
                t = max(t, top + round_r - int(math.sqrt(max(0, round_r ** 2 - (round_r - e - 0.5) ** 2))
                                               + 0.5))
        for y in range(t, foot):
            m.add((x % WIDE, y))
    return m


def chalk(p, x0, w, h, foot, cap=1):
    """A chalk cliff: w pixels from x0, h lines over line foot, its top
    corners rounded, white, grey at its right end, a cap of grass (cap
    lines, green under a black edge) on it, outlined; -> its shape."""
    m = cliff(p, x0, x0 + w, foot - h, foot, round_r=2)
    tp = tops(m)
    grass = {(x, y) for x, y in m if y < tp[x] + cap}
    paint(p, m - grass, W, None, shade=G, srim=3, line=K, edge=((-1, 0), (1, 0)))
    paint(p, grass, N, None, line=K, edge=((0, -1), (-1, 0), (1, 0)))
    return m


def coast(p):
    """1 (the beach): the sea, an islet with two palms (the start's), a far
    coast pale pink, a headland: a white chalk cliff at the sea, a round
    green hill in front of it, a farm and its trees on it, sailing boats,
    puffy clouds."""
    sea(p, 3)
    p.at(8 * 13, p.h - 2, rows_of("""
        .NNN.......NNN..........
        N.O.N.....N.O.N.........
        .YOYYYYYYYYYOYY.........
        """))
    for c in (32, 38, 44, 50):
        hill(p, 8 * c, p.h - 3, 28, 5, P, W, 1, line=None, past=0.0)
    x0 = 8 * 72
    chalk(p, x0, 72, 7, p.h - 3)
    hill(p, x0 + 104, p.h - 3, 64, 7, N, Y, 1, k=2.6)
    green = (N, Y, K)
    p.stand(HOUSE, (x0 + 84,), sink=1, ground=green)
    p.stand(LOLLY_BIG, (x0 + 100, x0 + 108), sink=1, ground=green)
    put_all(p, BOAT, (8 * 26, 8 * 58, 8 * 116), p.h - 4)
    for x, y, art in ((8 * 36, 4, CLOUD), (8 * 102, 4, CLOUD), (8 * 56, 8, PUFF),
                      (8 * 120, 8, PUFF), (8 * 70, 0, PUFF)):
        p.blit(x, y, art)


def village(p):
    """2a (the town): far hills pale cyan, round green hills nearer, lit
    from the left, lollipop trees and poplars on them, a village of white
    houses with red roofs round its church, puffy clouds."""
    green = (N, Y, K)
    for u in range(8):                  # (the far hills: 16 cells each)
        hill(p, 128 * u + 64, p.h, 48, 10, C, W, 1, line=None, past=0.2)
    for u in range(4):                  # (the near ones: 32 cells, two kinds)
        x0 = 256 * u
        hill(p, x0, p.h, 36, 6, N, Y, 1)
        hill(p, x0 + 72, p.h, 28, 4, N, Y, 1)
        hill(p, x0 + 128, p.h, 28, 5, N, Y, 1)
        hill(p, x0 + 192, p.h, 40, 7, N, Y, 1)
        p.stand(LOLLY_BIG, (x0 + 52, x0 + 84, x0 + 144), sink=1, ground=green)
        p.stand(POPLAR, (x0 + 66, x0 + 120, x0 + 124), sink=1, ground=green)
    for x0 in (0, 512):
        p.stand(HOUSE, (x0 + 104,), sink=1, ground=green)
        p.stand(CHURCH, (x0 + 113,), sink=1, ground=green)
        p.stand(HOUSE, (x0 + 124, x0 + 133), sink=1, ground=green)
        p.stand(HOUSE, (x0 + 176, x0 + 185), sink=1, ground=green)
        p.stand(LOLLY_BIG, (x0 + 196,), sink=1, ground=green)
    for x0 in (256, 768):
        p.stand(LOLLY_BIG, (x0 + 104, x0 + 112, x0 + 184, x0 + 192), sink=1, ground=green)
    for x, y, art in ((8 * 2, 4, PUFF), (8 * 34, 4, CLOUD), (8 * 56, 8, PUFF),
                      (8 * 98, 0, CLOUD), (8 * 116, 8, PUFF)):
        p.blit(x, y, art)


def farms(p):
    """2b (the farms at dusk, the sky orange): far hills red, lit pink, a
    line of dark lollipop trees lit pink against them, a red barn and its
    silo, a windpump."""
    for u in range(16):
        hill(p, 64 * u + 32, p.h, 28, 4, R, P, 1, line=None, past=0.2)
    tree = rows_of("""
        .KKK.
        KPKKK
        .KKK.
        ..K..
        """)
    xs = [64 * u + d for u in range(16) for d in (2, 8, 46) if u % 4 != 1]
    put_all(p, tree, xs, -1)
    barn = rows_of("""
        ...KKKKK.....KKK.
        .KKPRRRRKK..KWWGK
        KPRRRRRRRRK.KWWGK
        .KRWRKKRWRK.KWWGK
        .KRRWKKWRRK.KWWGK
        """)
    put_all(p, barn, (64 * 1 + 6, 64 * 9 + 6), -1)
    pump = rows_of("""
        .KKKKK...
        KWGWGWKKK
        .KKKKK.KK
        ..KGK....
        ..KGK....
        .KGGGK...
        """)
    put_all(p, pump, (64 * 5 + 8, 64 * 13 + 8), -1)


def mesa(p, c0, w, top, foot):
    """A mesa (a butte, a pillar: w cells) from cell c0, its flat top on
    line top, its cliffs sheer a pixel in from its cells' edges down to
    line foot, then its scree spreading a pixel a line each side: its face
    lit pink (its left two thirds), the rest red in the shade, its rim a
    line of white over the lit face, a band of red under it."""
    x0, x1 = 8 * c0 + 1, 8 * (c0 + w) - 1
    xt = x0 + (2 * (x1 - x0)) // 3
    for y in range(top, p.h):
        out = max(0, y - foot + 1)
        for x in range(x0 - out, x1 + out):
            if y == top:
                q = W if x < xt else P
            elif y == top + 2 and y < foot:
                q = R
            elif y >= foot:
                q = P if x < xt - out else R
            else:
                q = P if x < xt else R
            p.put(x, y, q)


SAGUARO = rows_of("""
    ...KK....
    K.KYNK.K.
    YKKYNKKNK
    KYYYNNNNK
    .KKYNKKK.
    ..KYNK...
    """)


def desert(p):
    """3a (the desert, no roadside objects): mesas and buttes rising sheer
    from their scree on the flat desert's edge, pink in the light, red in
    the shade, their rims white, in three groups with the clear desert
    wide between them (whole views of sky: cheap as it scrolls), a pillar
    the tallest; a saguaro by each group, a dune."""
    for c0, w, top in ((2, 1, 4), (4, 5, 8), (10, 1, 12),
                       (48, 3, 12), (52, 2, 8),
                       (90, 5, 8)):
        mesa(p, c0, w, top, foot=15)
    hill(p, 8 * 57, p.h, 16, 3, Y, W, 1, line=None, shade=O)
    put_all(p, SAGUARO, [8 * c for c in (0, 46, 96)], -1)


def mountains(p, spots, foot, snowline, rock=(C, None, G, None), cap=(W, None, C, None)):
    """Mountains (x, height, half width) on line foot: their rock (lit
    face, its edge, the shade face, its edge), their caps of snow over
    snowline(h) lines under the summit (lit face, edge, shade face, edge),
    the faces split under the summit; -> their shape."""
    out = set()
    for cx, h, hw in spots:
        m = peak(cx, foot, h, hw, top=2)
        paint(p, m, rock[0], rock[1], 1, split=(cx, rock[2], rock[3]))
        s = snow(m, cx, foot - h + snowline(h))
        paint(p, s, cap[0], cap[1], 1, split=(cx, cap[2], cap[3]))
        out |= m
    return out


def cones(xs, base, h, w=7, lines=None):
    """Cones: per x one w pixels wide, h lines high (h a list: by turns) over
    line base, down to lines (the bottom if None); -> their shape."""
    m = set()
    hs = h if isinstance(h, (list, tuple)) else (h,)
    for k, x0 in enumerate(xs):
        t = hs[k % len(hs)]
        for i in range(w):
            d = abs(i + 0.5 - w / 2)                # (0.5 .. w / 2)
            hh = t - int((d - 0.5) * 2 * (t - 1) / max(1, w - 1) + 0.5)
            for y in range(base - hh, lines if lines is not None else base + 64):
                m.add(((x0 + i) % WIDE, y))
    return m


def firs(p, xs, base, tall=(6, 4), back=5):
    """A fir wood: per x (a multiple of 8) a cone tall lines over line base
    (by turns), a row of cones back lines high behind them (between them,
    2 lines up), green, their lit edges yellow, outlined; -> its shape."""
    out = set()
    if back:
        m = cones([x + 4 for x in xs], base - 2, back, lines=p.h)
        paint(p, m, N, Y, 1, line=K, light=((-1, 0), (-1, -1)))
        out |= m
    m = cones(xs, base, tall, lines=p.h)
    paint(p, m, N, Y, 1, line=K, light=((-1, 0), (-1, -1)))
    return out | m


def highlands(p):
    """3b (the highlands, the standing stones): a snowy range, its rock
    cyan in the light, grey in the shade, its snow white and cyan; a fir
    wood on the foothills, a ring of stones on a bare knoll in a meadow."""
    spots = []
    for u in range(4):
        x0 = 256 * u
        spots += [(x0 + 40, 13, 30), (x0 + 104, 10, 22), (x0 + 168, 14, 32), (x0 + 224, 10, 22)]
    mountains(p, spots, p.h - 4, lambda h: h // 2)
    meadow = [c for c in range(128) if c % 32 in (11, 12, 13, 14)]
    firs(p, [8 * c for c in range(128) if c not in meadow], p.h - 1, tall=(5, 4), back=4)
    for c in range(0, 128, 32):
        hill(p, 8 * (c + 13), p.h, 22, 3, N, Y, 1)
    stones = rows_of("""
        KKKKKKK...KKKKKKK
        KWWWWGK.K.KWWWWGK
        KWGKWGKKGKKWGKWGK
        KWGKWGKWGKKWGKWGK
        """)
    p.stand(stones, [8 * (c + 12) for c in range(0, 128, 64)], sink=1, ground=(N, Y, K))


def lakeside(p):
    """3c (the lake, the broad trees): far hills pale cyan, round green
    hills, broad lollipop trees in rows on them, the lake at their feet
    with its glints, puffy clouds."""
    green = (N, Y, K)
    for u in range(8):
        hill(p, 128 * u + 72, p.h, 56, 10, C, W, 1, line=None, past=0.2)
    for u in range(8):
        x0 = 128 * u
        hill(p, x0 + 88, p.h, 48, 7, N, Y, 1)
        hill(p, x0 + 8, p.h, 48, 9, N, Y, 1)
        p.stand(LOLLY_BIG, (x0 - 12, x0 - 4, x0 + 4, x0 + 12), sink=1, ground=green)
        p.stand(LOLLY_BIG, (x0 + 84, x0 + 92), sink=1, ground=green)
    for x in range(WIDE):
        if (x // 8) % 32 < 20:
            for y in (p.h - 2, p.h - 1):
                p.put(x, y, W if y == p.h - 1 and x % 32 in (5, 6, 7) else C)
    for x, y, art in ((8 * 10, 4, CLOUD), (8 * 38, 4, LONG), (8 * 66, 8, PUFF), (8 * 92, 4, LONG),
                      (8 * 112, 8, PUFF)):
        p.blit(x, y, art)


def prairie(p):
    """4a (the prairie, the tussocks): under a big sky long clouds, far
    buttes in three groups rising from their scree as the desert's, pink in
    the light, red in the shade, the plain wide and clear between them
    (whole views of sky); a windpump, haystacks."""
    put_all(p, tinted(LONG, (('C', 'G'),)), [8 * c for c in (4, 88)], 0)
    for c0, w, top in ((3, 3, 8), (8, 1, 4), (47, 2, 12), (90, 3, 8)):
        mesa(p, c0, w, top, foot=14)
    pump = rows_of("""
        ..KKKKK.....
        .KWGWGWKKKKK
        KWGWKWGWKKWK
        .KWGWGWK..K.
        ..KKKKK.....
        ....K.......
        ...KGK......
        ...KGK......
        ..KGGGK.....
        .KGGKGGK....
        """)
    hay = rows_of("""
        .KKK...KKK..
        KYYOK.KYYOK.
        KYOOKKKYOOK.
        """)
    put_all(p, pump, (8 * 51,), -1)
    put_all(p, hay, (8 * 12, 8 * 94), -1)


def night(p):
    """4b (the night, the moonlit cypresses): the moon rising behind far
    hills black, their rims grey where the moon lights them, near ones
    black, their tops lit grey too, cypresses against the sky, a village's
    roofs lit grey and its windows yellow, stars."""
    p.blit(64 * 5 + 44, 0, rows_of("""
        .WWWW.
        WWWWGW
        .WWWW.
        """))
    star = rows_of("""
        .....W..
        ........
        W.......
        """)
    put_all(p, star, [8 * c for c in (8, 29, 57, 71, 96, 121)], 0)
    for u in range(16):
        hill(p, 64 * u + 36, p.h, 16, 4, K, G, 1, line=None, past=0.3)
    for u in range(16):
        hill(p, 64 * u + 8, p.h, 20, 2, K, G, 1, line=None, past=0.3)
    cypress = rows_of("""
        .K.
        GKK
        GKK
        GKK
        """)
    p.stand(cypress, [64 * u + d for u in range(16) for d in (30, 35) if u % 4 != 2], sink=1,
            ground=(K, G))
    town = rows_of("""
        ..G..........
        .GKK....G....
        .KYKK..GKK...
        .KKKKGKKYKK..
        """)
    p.stand(town, (64 * 2 + 26, 64 * 10 + 26), sink=1, ground=(K, G))


def vines(p, cx, rx, ry):
    """A vineyard's hill: round, green, lit yellow at its upper left,
    outlined, the vines' rows up it black (every fourth pixel); -> its
    shape."""
    m = dome(cx, p.h, rx, ry, k=2.0)
    paint(p, m, N, Y, 1, line=K, litx=lambda x: rel(x, cx) < 0)
    tp = tops(m)
    for x, y in m:
        if x % 4 == 1 and y > tp[x] + 1:
            p.put(x, y, K)
    return m


def vineyard(p):
    """4c (the vineyards at sunset, the sky orange): far hills pink, red
    ones nearer, near round green hills striped with the vines' rows,
    autumn lollipop trees, a farm; sunset clouds yellow and pink."""
    for u in range(8):
        hill(p, 128 * u + 72, p.h, 56, 10, P, W, 1, line=None, past=0.2)
    for u in range(8):
        hill(p, 128 * u + 8, p.h, 44, 7, R, P, 1, line=None, past=0.2)
    for u in range(8):
        vines(p, 128 * u + 56, 20, 4)
        vines(p, 128 * u + 96, 28, 6)
    tree = rows_of("""
        .KKK.
        KYRRK
        .KKK.
        ..K..
        """)
    p.stand(tree, [128 * u + d for u in range(8) for d in (16, 24)], sink=1, ground=(R, P))
    farm = rows_of("""
        ..KKKK..
        .KPRRRK.
        KPRRRRRK
        .KWWKGK.
        """)
    p.stand(farm, (8 * 3, 8 * 67), sink=1, ground=(R, P))
    glow = tinted(LONG, (('W', 'Y'), ('C', 'P')))
    puff = tinted(PUFF, (('W', 'Y'), ('C', 'P')))
    for x, y, art in ((8 * 4, 8, glow), (8 * 24, 4, puff), (8 * 50, 8, glow), (8 * 66, 0, glow),
                      (8 * 92, 8, puff), (8 * 112, 8, glow)):
        p.blit(x, y, art)


TOWER = rows_of("""
    ...KK...
    ..KPRK..
    .KPRRRK.
    KKKKKKKK
    .KWWWGK.
    .KWKKGK.
    .KWKKGK.
    """)


def orchard(p):
    """4d (the orchards, the stone tower): hills far in the haze, green
    meadows nearer lit from the left, in front three orchards, rows of
    round fruit trees, red apples in them, the meadow clear between them
    (whole views of sky); a round stone tower with a red cone, a farm."""
    for c in (8, 52, 94):
        hill(p, 8 * c, p.h, 56, 5, C, W, 1, line=None, past=0.2)
    for c in (12, 56, 98):
        hill(p, 8 * c, p.h, 44, 3, N, Y, 1)
    tree = rows_of("""
        .KKKK..
        KYNRNK.
        KNNNRK.
        .KKKK..
        ..K....
        """)
    for c0, n in ((6, 9), (50, 7), (92, 9)):
        for i in range(n):
            p.blit(8 * (c0 + i), -1, tree)
    p.blit(8 * 47 - 2, -1, TOWER)
    p.blit(8 * 101 + 1, -1, HOUSE)


def lodge(p):
    """A (the goal: the lodge under snowy peaks): white peaks, cyan in the
    shade, their rock cyan and grey, a fir wood, a lodge with a snowy roof
    and lit windows in its clearing."""
    spots = []
    for u in range(8):
        x0 = 128 * u
        spots += [(x0 + 32, 11, 24), (x0 + 88, 8, 20)]
    mountains(p, spots, p.h - 2, lambda h: h // 2)
    clear = [c for c in range(128) if c % 64 in (30, 31, 32)]
    firs(p, [8 * c for c in range(128) if c not in clear], p.h, tall=(5, 4), back=4)
    for c in range(31, 128, 64):
        hill(p, 8 * c + 4, p.h, 20, 2, N, Y, 1)
    cabin = rows_of("""
        ....KKKKKK.....
        ..KKWWWWWWKK...
        .KWWWWWWWWCCK..
        KKKKKKKKKKKKKK.
        .KOYKOOOKYOK...
        .KOOOOOOOOOK...
        """)
    p.stand(cabin, [8 * c - 3 for c in range(30, 128, 64)], sink=1, ground=(N, Y, K))


CASTLE = rows_of("""
    ..KK...............KK..
    .KPRK.............KPRK.
    KPRRRK.....K.....KPRRRK
    KKKKKK....KPK....KKKKKK
    .KWGK....KPRRK....KWGK.
    .KWGKKKKKKKKKKKKKKKWGK.
    .KWGKWKWWKWWKWWKWKKWGK.
    .KWGKWWWWWKKKWWWWGKWGK.
    """)


def castle(p):
    """B (the goal: the castle on its hill): round green hills with
    lollipop woods, the castle on the highest, white walls and round towers
    lit from the left, red cone roofs; long white clouds."""
    green = (N, Y, K)
    for u in range(8):
        hill(p, 128 * u + 64, p.h, 48, 6, C, W, 1, line=None, past=0.2)
    for u in range(8):
        hill(p, 128 * u, p.h, 40, 3, N, Y, 1)
    for c in (24, 88):
        hill(p, 8 * c + 12, p.h, 32, 4, N, Y, 1, k=2.5)
        p.stand(CASTLE, (8 * c,), sink=1, ground=green)
    p.stand(LOLLY, [128 * u + d for u in range(8) for d in (104, 112, 120)], sink=1, ground=green)
    for x, y, art in ((8 * 2, 0, LONG), (8 * 44, 0, LONG), (8 * 66, 0, PUFF), (8 * 100, 0, LONG)):
        p.blit(x, y, art)


MILL = rows_of("""
    KW.....WK
    .KW...WK.
    ..KKRKK..
    .KWWRGWK.
    KW.WWG.WK
    ..KWWGK..
    """)


def tulips(p):
    """C (the goal: the windmills over the tulips): fields in strips, red,
    yellow, pink and white tulips between green, a far line of lollipop
    trees and farms, windmills white with red caps and their sails."""
    fields = (R, Y, P, W)
    for x in range(WIDE):
        k = (x // 48) % 4
        for y, q in ((p.h - 4, N), (p.h - 3, fields[k]), (p.h - 2, N), (p.h - 1, fields[(k + 2) % 4])):
            p.put(x, y, q)
    far = rows_of("""
        .KKK..KKK....KKKK...
        KYNNKKYNNK..KPRRRK..
        .KKK..KKK...KWKWGK..
        """)
    put_all(p, far, [8 * c for c in (16, 46, 72, 100)], p.h - 7)
    put_all(p, LOLLY, [8 * c + 1 for c in range(128) if c % 32 in (3, 4, 5, 24, 25)], p.h - 5)
    put_all(p, MILL, [8 * c for c in (6, 30, 33, 61, 88, 112)], p.h - 7)


LIGHTHOUSE = rows_of("""
    ..KKK..
    .KRRRK.
    KKYYYKK
    .KKKKK.
    .KWWGK.
    .KPRRK.
    .KWWGK.
    KPRRRRK
    """)


def headland(p):
    """D (the goal: the lighthouse on its headland): the sea, white chalk
    cliffs and round green hills in front of them, the lighthouse red and
    white with its lamp lit on the highest, sailing boats, far islands,
    puffy clouds."""
    sea(p, 3)
    for c in (86, 92, 104):
        hill(p, 8 * c, p.h - 3, 20, 3, G, W, 1, line=None, past=0.0)
    green = (N, Y, K)
    chalk(p, 8 * 16, 64, 6, p.h - 3)
    hill(p, 8 * 16 + 96, p.h - 3, 56, 7, N, Y, 1, k=2.4)
    chalk(p, 8 * 56, 40, 4, p.h - 3)
    hill(p, 8 * 56 + 56, p.h - 3, 32, 4, N, Y, 1, k=2.4)
    p.at(8 * 17, p.h - 9, LIGHTHOUSE)
    p.stand(HOUSE, (8 * 24 + 4,), sink=1, ground=green)
    p.stand(LOLLY_BIG, (8 * 27, 8 * 28), sink=1, ground=green)
    put_all(p, BOAT, (8 * 44, 8 * 76, 8 * 120), p.h - 4)
    for x, y, art in ((8 * 4, 0, CLOUD), (8 * 44, 4, PUFF), (8 * 66, 0, LONG), (8 * 84, 0, CLOUD),
                      (8 * 112, 4, PUFF)):
        p.blit(x, y, art)


def lake(p):
    """E (the goal: the lake and its boats): the far shore's hills pink,
    round woods of lollipop trees on its green shore, blossom trees white
    and pink, the lake with its glints, white sails."""
    for u in range(8):
        hill(p, 128 * u + 40, p.h - 3, 28, 4, P, W, 1, line=None, past=0.2)
        hill(p, 128 * u + 100, p.h - 3, 22, 3, P, W, 1, line=None, past=0.2)
    for x in range(WIDE):
        p.put(x, p.h - 3, N)
    tree = rows_of("""
        .KKK.
        KYNNK
        .KKK.
        ..K..
        """)
    put_all(p, tree, [128 * u + d for u in range(8) for d in (8, 14, 20, 72, 78)], p.h - 6)
    blossom = rows_of("""
        .KKK.
        KWPPK
        .KKK.
        ..K..
        """)
    put_all(p, blossom, [128 * u + d for u in range(8) for d in (28, 96, 102)], p.h - 6)
    sea(p, 2, (1, (3, 4, 5)), 32)
    sail = rows_of("""
        ..W..
        .WWK.
        KRRRK
        """)
    put_all(p, sail, [8 * c for c in (20, 52, 84, 116)], -1)


STAGES = (coast, village, farms, desert, highlands, lakeside, prairie, night, vineyard, orchard,
          lodge, castle, tulips, headland, lake)


def panorama(st):
    """Stage st's panorama (a Pano), checked: its pens, its images."""
    p = Pano(ROWS[st])
    STAGES[st](p)
    assert all(q == S or 7 <= q <= 15 for r in p.px for q in r), st
    n = len({c for r in p.cells() for c in r} | {(S,) * 32})
    assert n <= (START_IMAGES if st == START else IMAGES), f'stage {st}: {n} images'
    if st == START:
        cs = p.cells()
        assert all(c == (S,) * 32 for r in cs[:-1] for c in (r[k] for k in START_CELLS))
        sea = [cs[-1][k] for k in START_CELLS if k not in START_ISLE]
        assert len(set(sea)) == 1, 'the start\'s sea not one cell'
    return p


def start_tiles():
    """{tile: its 4 rows of 8 pens}: the start's (START_TILES: the sea,
    then the islet's cells)."""
    cs = panorama(START).cells()[-1]
    sea = next(k for k in START_CELLS if k not in START_ISLE)
    out = {}
    for t, k in zip(START_TILES, (sea,) + START_ISLE):
        out[t] = [list(cs[k][8 * j:8 * j + 8]) for j in range(4)]
    return out


def rgb(ink):
    """A firmware colour's RGB (art.py write_aseprite's levels)."""
    g, rest = divmod(ink, 9)
    r, b = divmod(rest, 3)
    return tuple((0, 128, 255)[v] for v in (r, g, b))


def png(path, scale=2):
    """The 15 panoramas, a pixel scale x 2 scale (as the screen shows it: a
    line 4 scanlines), each on its sky over a strip of the ground (pen 8),
    in two halves, named as their drawing's docstring."""
    from PIL import Image, ImageDraw
    sys.path.insert(0, HERE)
    import convert
    import tables
    rom = open(os.environ.get('SET_IMG', os.path.join(HERE, '..', '..', 'build', 'native', 'set.img')),
               'rb').read()             # (the set's image: its stages' colours)
    inks = tables.stage_inks(rom)
    skies = [rgb(inks[c[0]]) for c in tables.stage_colours(rom)][:15]
    pen = {q: rgb(i) for q, i in convert.INKS.items()}
    half = WIDE // 2
    blocks = []
    for st in range(15):
        p = panorama(st)
        hh = 2 * scale * (p.h + 3)
        im = Image.new('RGB', (scale * half, 16 + 2 * hh + 8), (24, 24, 28))
        d = ImageDraw.Draw(im)
        n = len({c for r in p.cells() for c in r} | {(S,) * 32})
        doc = ' '.join(STAGES[st].__doc__.split())
        name = doc[:doc.index('):') + 1]
        d.text((2, 2), f'stage {st}, {name}: {p.rows} rows, {n} images', fill=(230, 230, 230))
        for k in range(2):
            y0 = 16 + k * (hh + 4)
            for y in range(p.h + 3):
                for x in range(half):
                    q = p.px[y][k * half + x] if y < p.h else Y
                    col = skies[st] if q == S else pen[q]
                    d.rectangle([scale * x, y0 + 2 * scale * y, scale * x + scale - 1,
                                 y0 + 2 * scale * y + 2 * scale - 1], fill=col)
        blocks.append(im)
    out = Image.new('RGB', (scale * half, sum(b.height for b in blocks)), (24, 24, 28))
    y = 0
    for b in blocks:
        out.paste(b, (0, y))
        y += b.height
    out.save(path)


def sheet(write):
    """art/scenery.aseprite's START_BLOCK tiles START_TILES against the
    start's cells (write: drawn into it); -> pixels apart."""
    import art
    path = os.path.join(art.ART, 'scenery.aseprite')
    w, h, px = art.read_aseprite(path)
    where = art.block_tiles(art.manifest()['scenery'], START_BLOCK)
    n = 0
    for t, rows in start_tiles().items():
        x, y = where[t][:2]
        for r in range(4):
            for i in range(8):
                n += px[(y + r) * w + x + i] != rows[r][i]
                if write:
                    px[(y + r) * w + x + i] = rows[r][i]
    if write:
        art.write_aseprite(path, w, h, px)
    return n


def main(cmd, *rest):
    if cmd == 'png' and len(rest) == 1:
        png(rest[0])
    elif cmd in ('write', 'check') and not rest:
        n = sheet(cmd == 'write')
        print(('drawn into the sheet: ' if cmd == 'write' else 'the sheet\'s start cells apart: ')
              + f'{n} pixels')
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
