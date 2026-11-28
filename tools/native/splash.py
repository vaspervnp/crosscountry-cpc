#!/usr/bin/env python3
"""The loading screen (src/native/loader.asm): the country in the morning,
far snowy mountains, fields on the hills, the road winding from the player
car to the far crest, and the title, CROSS COUNTRY, over the sky, drawn here
for the CPC (Mode 0, 160 x 200, its pixels twice as wide as tall) and shown
while the loader reads the banks.

The player car is its rear view going straight, frame 2 (tools/road/car.py,
its pens 7-14: the inks are the race's, tools/road/tables.py CAR_INKS);
pens 7-15 keep the race's sprites' inks, 0-6 are the picture's own.  The
title's letters are drawn here: CROSS arched over COUNTRY, cream, a red
block under them; under it LOADING..., the loading screen's only.  Flat
colours, so its ZX0 stays within LOADING.BIN's 3 blocks on the disc.

The title's card (tools/native/screens.py) is this picture too, without
LOADING... (card()).

LOADING.BIN: the 16 inks and the border (firmware colours, for SCR SET
INK), then the screen's 16 KB, ZX0.  With a third argument, a picture of
it (PNG, 4 x).

Usage: splash.py car.bin out.bin [preview.png]
"""
import math
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
import screens  # noqa: E402  (zx0)
from cpcref import mode0  # noqa: E402

W, H = 160, 200
MAX_ZX0 = 3 * 1024 - 128            # (3 blocks less the AMSDOS header)

# pens -> firmware inks: 7-15 the race's sprites' (tools/road/tables.py,
# tools/sprites/convert.py), the rest the country's
SKY, MIST, HAZE, DARK, LIME, WHEAT, FAR = 0, 1, 2, 3, 4, 5, 6
WHITE, PALE, BLACK, GREY, CYAN, ORANGE, RED, PINK = 7, 8, 9, 10, 11, 12, 13, 14
GREEN = 15
INKS = {SKY: 11, MIST: 23, HAZE: 14, DARK: 9, LIME: 21, WHEAT: 24, FAR: 22,
        WHITE: 26, PALE: 25, BLACK: 0, GREY: 13, CYAN: 20, ORANGE: 15, RED: 6, PINK: 16,
        GREEN: 18}
BORDER = 0

CAR_FRAME, CAR_ROWS, CAR_W = 2, 32, 20       # (1-3 straight, 4-6 and 7-9 turning)
CARD_TOP = 4                        # the title's card: lines 4-195 (24 rows)


class Pic:
    def __init__(self, pen):
        self.px = [[pen] * W for _ in range(H)]

    def put(self, x, y, p):
        if 0 <= x < W and 0 <= y < H:
            self.px[y][x] = p

    def rect(self, x0, y0, x1, y1, p):
        for y in range(max(0, y0), min(H, y1)):
            for x in range(max(0, x0), min(W, x1)):
                self.px[y][x] = p

    def ellipse(self, box, p):
        im = Image.new('L', (W, H), 0)
        ImageDraw.Draw(im).ellipse(box, fill=1)
        d = im.load()
        for y in range(H):
            for x in range(W):
                if d[x, y]:
                    self.px[y][x] = p


def picture(car):
    pic = Pic(SKY)
    # the sky: bands to the far hills, a checker of a line between two
    bands = [(0, SKY), (54, MIST), (76, PALE)]
    for i, (y0, p) in enumerate(bands):
        y1 = bands[i + 1][0] if i + 1 < len(bands) else 110
        q = bands[i + 1][1] if i + 1 < len(bands) else p
        for y in range(y0, y1):
            for x in range(W):
                pic.px[y][x] = q if y >= y1 - 1 and (x + y) & 1 else p
    # the sun, rising over the mountains on the right
    sx, sy, r = 124, 74, 7
    pic.ellipse((sx - r, sy - 2 * r, sx + r, sy + 2 * r), PALE)
    pic.ellipse((sx - r + 2, sy - 2 * r + 4, sx + r - 2, sy + 2 * r - 4), WHITE)
    # the mountains: a pale range behind, a blue one with snow on its peaks
    back = [(0, 92), (14, 85), (26, 88), (44, 80), (60, 87), (76, 83), (88, 88), (112, 81),
            (128, 86), (144, 79), (160, 85)]
    front = [(0, 100), (10, 95), (34, 76), (44, 84), (50, 82), (70, 98), (80, 95), (96, 72),
             (104, 80), (109, 77), (128, 97), (140, 93), (151, 86), (160, 92)]
    zig = (0, 1, 3, 4, 3, 1)
    for x in range(W):
        for y in range(int(ridge(back, x + 0.5) + 0.5), 110):
            pic.put(x, y, MIST)
        for y in range(int(ridge(front, x + 0.5) + 0.5), 110):
            pic.put(x, y, WHITE if y < 83 + zig[x % 6] else HAZE)
    # the far hills, pale
    far = [round(103 + wave(x, [(2.5, 13, 0.5), (1.2, 31, 2.0)])) for x in range(W)]
    for x in range(W):
        for y in range(far[x], H):
            pic.put(x, y, FAR)
    # the middle hills: strips of fields along the slope, hedges between
    mid = [round(111 + wave(x, [(3.5, 19, 1.0), (1.5, 41, 0.3)])) for x in range(W)]
    strips = [(0, GREEN), (4, WHEAT), (9, LIME), (15, PALE), (22, GREEN), (30, LIME)]
    cuts = [16, 104, 136]
    for x in range(W):
        for y in range(mid[x], H):
            v = y - mid[x]
            k = max(i for i, (v0, _) in enumerate(strips) if v >= v0)
            col = sum(1 for c in cuts if x + (v * (c - 80)) // 24 >= c)
            p = strips[(k + 2 * col) % len(strips)][1]
            if v in [v0 for v0, _ in strips[1:]] or any(x + (v * (c - 80)) // 24 == c for c in cuts):
                p = DARK
            pic.put(x, y, p)
    # the near meadows
    near = [round(128 + wave(x, [(3, 23, 2.4), (1, 9, 0.7)]) + (x - 60) ** 2 / 600) for x in range(W)]
    for x in range(W):
        for y in range(near[x], H):
            pic.put(x, y, GREEN)
    # the road: an S from the car to the far hills' crest, its verges pale,
    # the centre's dashes
    vy = 100
    path = [(199, 80), (178, 79), (156, 72), (138, 60), (126, 56), (118, 66), (112, 84),
            (107, 97), (104, 103)]
    prev = None
    for y in range(104, H):
        half = 52 * (y - vy) / (H - vy)
        c = spline(path, y)
        lo, hi = c - half, c + half
        if prev:                        # (no gap where it turns)
            lo, hi = min(lo, prev[0] + 0.5), max(hi, prev[1] - 0.5)
        prev = (c - half, c + half)
        rim = max(1, round(half * 0.07))
        dash = int(36 / (y - vy) * 6) % 2
        for x in range(W):
            if lo - rim <= x + 0.5 <= hi + rim:
                p = GREY if lo <= x + 0.5 <= hi else PALE
                if dash and abs(x + 0.5 - c) < max(0.6, half * 0.035):
                    p = WHITE
                pic.put(x, y, p)
    # trees along the hedges, two near ones
    for x in (22, 112, 151):
        tree(pic, x, mid[x] + 4 + x % 3, 2)
    for x, r in ((8, 6), (150, 5)):
        tree(pic, x, near[x] + 34 - r * 2, r)
    # the car: going straight, on the road
    base = (CAR_FRAME - 1) * CAR_ROWS * CAR_W
    cx0, cy0 = W // 2 - CAR_W, H - CAR_ROWS - 6
    for r in range(CAR_ROWS):
        for j in range(CAR_W):
            for k, p in enumerate(pens_of(car[base + r * CAR_W + j])):
                if p:
                    pic.put(cx0 + 2 * j + k, cy0 + r, p)
    # the title: CROSS arched over COUNTRY, cream, a red block under it
    def cream(h):
        return lambda x, y: WHITE if y < 3 else PALE if y < h - 4 else WHEAT
    m1, w1 = word('CROSS', 20, 22, 6, 5, 4, rnd=(4, 5), rin=(2, 2), arc=lambda t: 7 * t * t)
    m2, w2 = word('COUNTRY', 16, 18, 5, 5, 3, rnd=(4, 4), rin=(2, 2))
    block = [(0, 1, RED), (1, 1, RED), (1, 2, RED), (2, 2, RED)]
    place(pic, m1, (W - w1) // 2 - 1, 8, cream(22), BLACK, block)
    place(pic, m2, (W - w2) // 2 - 1, 40, cream(18), BLACK, block)
    return pic.px


def ridge(pts, x):
    """A polyline's y at x."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pts[-1][1]


def wave(x, terms):
    return sum(a * math.sin(x / p + ph) for a, p, ph in terms)


def spline(pts, t):
    """Catmull-Rom through pts [(t, v)], at t."""
    pts = sorted(pts)
    if t <= pts[0][0]:
        return pts[0][1]
    if t >= pts[-1][0]:
        return pts[-1][1]
    i = max(k for k in range(len(pts) - 1) if pts[k][0] <= t)
    p0 = pts[max(0, i - 1)]
    p1, p2 = pts[i], pts[i + 1]
    p3 = pts[min(len(pts) - 1, i + 2)]
    u = (t - p1[0]) / (p2[0] - p1[0])
    m1 = (p2[1] - p0[1]) / (p2[0] - p0[0]) * (p2[0] - p1[0])
    m2 = (p3[1] - p1[1]) / (p3[0] - p1[0]) * (p2[0] - p1[0])
    return ((2 * u ** 3 - 3 * u ** 2 + 1) * p1[1] + (u ** 3 - 2 * u ** 2 + u) * m1
            + (-2 * u ** 3 + 3 * u ** 2) * p2[1] + (u ** 3 - u ** 2) * m2)


def tree(pic, x, y, r):
    """A round tree: its crown r pixels wide (2r lines high) over a trunk,
    its foot at (x, y)."""
    trunk = max(1, round(r * 0.6))
    pic.rect(x - trunk // 2, y - trunk - 1, x - trunk // 2 + max(1, r // 3), y + 1, BLACK)
    cy = y - trunk - r * 2 + 1
    pic.ellipse((x - r, cy - r * 2 + 1, x + r, cy + r * 2 - 1), DARK)
    pic.ellipse((x - r + 1, cy - r * 2 + 1, x + r - max(1, r // 2), cy + r - 1), GREEN)


# --- the letters ----------------------------------------------------------------

class Mask:
    """A letter's pixels in its box (w x h), drawn from rectangles and
    polygons."""
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.on = [[False] * w for _ in range(h)]

    def rect(self, x0, y0, x1, y1, v=True):
        for y in range(max(0, y0), min(self.h, y1)):
            for x in range(max(0, x0), min(self.w, x1)):
                self.on[y][x] = v

    def poly(self, pts, v=True):
        im = Image.new('L', (self.w, self.h), 0)
        ImageDraw.Draw(im).polygon(pts, fill=1)
        d = im.load()
        for y in range(self.h):
            for x in range(self.w):
                if d[x, y]:
                    self.on[y][x] = v

    def corners(self, rx, ry, inner=False):
        """The pixels that round the convex corners (rx pixels across, ry
        lines): to take away; inner: those that round the concave ones (the
        convex corners of what is not drawn): to add."""
        out = set()
        if rx <= 0 or ry <= 0:
            return out
        pad = max(rx, ry) + 2
        w, h = self.w + 2 * pad, self.h + 2 * pad
        g = [[inner] * w for _ in range(h)]
        for y in range(self.h):
            for x in range(self.w):
                g[y + pad][x + pad] = self.on[y][x] != inner
        for y in range(h):
            for x in range(w):
                if not g[y][x]:
                    continue
                for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                    ex = 0
                    while 0 <= x + ex * dx < w and g[y][x + ex * dx] and ex <= rx:
                        ex += 1
                    ey = 0
                    while 0 <= y + ey * dy < h and g[y + ey * dy][x] and ey <= ry:
                        ey += 1
                    if ex <= rx and ey <= ry:
                        # (a corner of straight edges, not a staircase's step)
                        xe, ye = x + ex * dx, y + ey * dy
                        if not (0 <= xe < w and 0 <= ye < h):
                            continue
                        if any(0 <= y + j * dy < h and g[y + j * dy][xe]
                               for j in range(ey - ry, ey)):
                            continue
                        if any(0 <= x + i * dx < w and g[ye][x + i * dx]
                               for i in range(ex - rx, ex)):
                            continue
                        u = (rx - ex + 0.5) / rx
                        v = (ry - ey + 0.5) / ry
                        if u * u + v * v > 1.0 and 0 <= x - pad < self.w and 0 <= y - pad < self.h:
                            out.add((x - pad, y - pad))
        return out

    def round(self, outer, inner=(0, 0)):
        """Rounds the corners: outer (rx, ry) the convex, inner the concave."""
        cut = self.corners(*outer)
        add = self.corners(*inner, inner=True)
        for x, y in cut:
            self.on[y][x] = False
        for x, y in add:
            self.on[y][x] = True

    def pixels(self):
        return {(x, y) for y in range(self.h) for x in range(self.w) if self.on[y][x]}


def glyph(c, w, h, sx, sy):
    """A chunky letter w x h: stems sx pixels wide, bars sy lines high."""
    m = Mask(w, h)
    mid = (h - sy) // 2               # the middle bar's top
    cx = w // 2
    if c in 'OCDG':
        m.rect(0, 0, w, h)
        m.rect(sx, sy, w - sx, h - sy, False)
        if c == 'C':
            m.rect(w - sx, sy, w, h - sy, False)
        if c == 'G':
            m.rect(w - sx, sy, w, mid, False)
            m.rect(cx - sx // 4, mid, w, mid + sy)
    elif c == 'R':
        m.rect(0, 0, sx, h)
        m.rect(0, 0, w - sx // 2, sy)
        m.rect(w - sx, sy // 2, w, mid + sy // 2)
        m.rect(0, mid, w - sx // 2, mid + sy)
        top = cx - sx // 2
        m.poly([(top, mid + sy - 1), (top + sx, mid + sy - 1), (w - 1, h - 1), (w - sx - 1, h - 1)])
    elif c == 'S':
        m.rect(0, 0, w, sy)
        m.rect(0, 0, sx, mid + sy)
        m.rect(0, mid, w, mid + sy)
        m.rect(w - sx, mid, w, h)
        m.rect(0, h - sy, w, h)
    elif c == 'U':
        m.rect(0, 0, sx, h)
        m.rect(w - sx, 0, w, h)
        m.rect(0, h - sy, w, h)
    elif c == 'N':
        m.rect(0, 0, sx, h)
        m.rect(w - sx, 0, w, h)
        d = sx + sx // 3
        m.poly([(0, 0), (d - 1, 0), (w - 1, h - 1), (w - d, h - 1)])
    elif c == 'T':
        m.rect(0, 0, w, sy)
        m.rect(cx - sx // 2, 0, cx - sx // 2 + sx, h)
    elif c == 'Y':
        s0 = cx - sx // 2
        s1 = s0 + sx
        m.rect(0, 0, sx, sy // 2)
        m.rect(w - sx, 0, w, sy // 2)
        m.poly([(0, sy // 2), (sx - 1, sy // 2), (s1 - 1, mid + sy // 2), (s0, mid + sy // 2)])
        m.poly([(w - 1, sy // 2), (w - sx, sy // 2), (s0, mid + sy // 2), (s1 - 1, mid + sy // 2)])
        m.rect(s0, mid, s1, h)
    elif c == 'L':
        m.rect(0, 0, sx, h)
        m.rect(0, h - sy, w, h)
    elif c == 'A':
        m.rect(0, 0, w, h)
        m.rect(sx, sy, w - sx, mid, False)
        m.rect(sx, mid + sy, w - sx, h, False)
    elif c == 'I':
        m.rect(cx - sx // 2, 0, cx - sx // 2 + sx, h)
    elif c == '.':
        m.rect(0, h - sy, sx, h)
    return m


def word(text, w, h, sx, sy, gap, widths=None, rnd=(0, 0), rin=(0, 0), arc=None):
    """A word's letters (glyph's, their corners rounded: rnd the convex, rin
    the concave) as {pixel: its line in its letter}, and its width; arc(t):
    a letter's lines down, t its centre across the word (-1 to 1)."""
    out = {}
    x = 0
    total = sum((widths or {}).get(c, w) + gap for c in text) - gap
    for c in text:
        cw = (widths or {}).get(c, w)
        m = glyph(c, cw, h, sx, sy)
        m.round(rnd if c != '.' else (1, 1), rin)
        dy = round(arc(2 * (x + cw / 2) / total - 1)) if arc else 0
        out.update({(x + px, py + dy): py for px, py in m.pixels()})
        x += cw + gap
    return out, x - gap


def place(pic, mask, x0, y0, fill, outline, block=()):
    """A word (word()'s) at x0, y0: the block's steps (dx, dy, pen) under
    it, the outline's pen around it all (4 neighbours), its face's pen
    fill(x, its line in its letter)."""
    face = {(x0 + x, y0 + y): (x, ly) for (x, y), ly in mask.items()}
    body = set(face)
    for dx, dy, _ in block:
        body.update((x + dx, y + dy) for x, y in face)
    for x, y in body:
        for ddx, ddy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            if (x + ddx, y + ddy) not in body:
                pic.put(x + ddx, y + ddy, outline)
    for dx, dy, p in reversed(block):
        for x, y in face:
            if (x + dx, y + dy) not in face:
                pic.put(x + dx, y + dy, p)
    for (x, y), (lx, ly) in face.items():
        pic.put(x, y, fill(lx, ly))


def loading(px):
    """LOADING... under the title, centred, white letters."""
    pic = Pic(0)
    pic.px = px
    m, w = word('LOADING...', 7, 9, 2, 2, 1, widths={'.': 2, 'I': 2}, rnd=(2, 2))
    place(pic, m, (W - w) // 2, 63, lambda x, y: WHITE, BLACK)


def card(car_path):
    """screens.py's title card: 192 lines of pens (160 each) from CARD_TOP
    (screen A's &x780-&x7FF hold the flow's code: 24 rows), and the inks
    (firmware: pens 0-15, the border)."""
    px = picture(open(car_path, 'rb').read())
    return px[CARD_TOP:CARD_TOP + 192], [INKS[p] for p in range(16)] + [BORDER]


def pens_of(b):
    """A Mode 0 byte's two pens."""
    out = []
    for shift in (1, 0):
        p = 0
        for bit, pos in enumerate((7, 3, 5, 1)):
            if b >> (pos - 1 + shift) & 1:
                p |= 1 << bit
        out.append(p)
    return out


def screen(px):
    scr = bytearray(0x4000)
    for y in range(H):
        r, k = divmod(y, 8)
        at = k * 0x800 + r * 80
        scr[at:at + 80] = bytes(mode0(px[y][2 * j], px[y][2 * j + 1]) for j in range(80))
    return bytes(scr)


def main(car_path, out, preview=None):
    car = open(car_path, 'rb').read()
    assert all(mode0(*pens_of(b)) == b for b in range(256))
    px = picture(car)
    loading(px)
    z = screens.zx0(screen(px))
    assert len(z) + 17 <= MAX_ZX0, f'the loading screen: {len(z)} bytes, more than 3 blocks'
    open(out, 'wb').write(bytes(INKS[p] for p in range(16)) + bytes([BORDER]) + z)
    print(f'loading screen: {len(z)} bytes')
    if preview:
        lv = (0, 128, 255)
        im = Image.new('RGB', (W * 2, H))
        for y in range(H):
            for x in range(W):
                g, rest = divmod(INKS[px[y][x]], 9)
                r, b = divmod(rest, 3)
                im.putpixel((2 * x, y), (lv[r], lv[g], lv[b]))
                im.putpixel((2 * x + 1, y), (lv[r], lv[g], lv[b]))
        im.resize((W * 4, H * 2), Image.NEAREST).save(preview)


if __name__ == '__main__':
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
