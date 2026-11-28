"""The music select's picture (tools/native/screens.py): the countryside
through the windscreen, seen from the driver's seat (hills, patchwork
fields, a barn, telegraph poles, the road over a crest; the mirror, fuzzy
dice on it), and the car radio on the dashboard: a 16 x 2 character LCD (a
4 x 7 letter a cell, black on lime), three preset buttons that light amber,
an LED bar.  Drawn for the CPC: Mode 0, 160 x 192 (24 rows of 8 lines, 32
cells of 5 pixels), a pixel twice as wide as tall.

What the game changes is whole cells, in rectangles (row, column, rows,
columns): the song's title on the LCD and the preset lit by the choice
(v_music_choice, 0-2: CHOICE), the meter by the level (v_bars, 0-7: LEVEL, level k
k + 1 segments lit).
"""
import math

W, H = 160, 192
CW, CH = 5, 8                       # a cell
INKS = [0, 1, 11, 14, 23, 26, 13, 9, 18, 21, 25, 12, 3, 6, 15, 24]
BORDER = 0
(BLACK, NAVY, SKY, PALE_BLUE, PALE_CYAN, WHITE, GREY, GREEN, BRIGHT_GREEN, LIME,
 PALE_YELLOW, OLIVE, RED, BRIGHT_RED, ORANGE, YELLOW) = range(16)
TITLE, PRESETS, METER = (16, 8, 2, 16), (19, 8, 1, 11), (19, 20, 1, 5)
CHOICE, LEVEL = (TITLE, PRESETS), (METER,)
# the songs' titles
SONGS = (('OPEN', 'ROAD'), ('SUNDAY', 'DRIVE'), ('DREAM', 'MILES'))
HZ = 58                             # the plain's horizon

# the LCD's letters: 4 x 7 in a 5 x 8 cell
LCD_FONT = {
    'A': ['.##.', '#..#', '#..#', '####', '#..#', '#..#', '#..#'],
    'B': ['###.', '#..#', '#..#', '###.', '#..#', '#..#', '###.'],
    'C': ['.##.', '#..#', '#...', '#...', '#...', '#..#', '.##.'],
    'D': ['###.', '#..#', '#..#', '#..#', '#..#', '#..#', '###.'],
    'E': ['####', '#...', '#...', '###.', '#...', '#...', '####'],
    'G': ['.##.', '#..#', '#...', '#.##', '#..#', '#..#', '.###'],
    'H': ['#..#', '#..#', '#..#', '####', '#..#', '#..#', '#..#'],
    'I': ['###.', '.#..', '.#..', '.#..', '.#..', '.#..', '###.'],
    'L': ['#...', '#...', '#...', '#...', '#...', '#...', '####'],
    'M': ['#..#', '####', '####', '#..#', '#..#', '#..#', '#..#'],
    'N': ['#..#', '##.#', '##.#', '#.##', '#.##', '#..#', '#..#'],
    'O': ['.##.', '#..#', '#..#', '#..#', '#..#', '#..#', '.##.'],
    'P': ['###.', '#..#', '#..#', '###.', '#...', '#...', '#...'],
    'R': ['###.', '#..#', '#..#', '###.', '#.#.', '#..#', '#..#'],
    'S': ['.###', '#...', '#...', '.##.', '...#', '...#', '###.'],
    'T': ['###.', '.#..', '.#..', '.#..', '.#..', '.#..', '.#..'],
    'U': ['#..#', '#..#', '#..#', '#..#', '#..#', '#..#', '.##.'],
    'V': ['#..#', '#..#', '#..#', '#..#', '#..#', '.##.', '.##.'],
    'W': ['#..#', '#..#', '#..#', '#..#', '####', '####', '#..#'],
    'Y': ['#.#.', '#.#.', '#.#.', '.#..', '.#..', '.#..', '.#..'],
    'Z': ['####', '...#', '..#.', '.##.', '.#..', '#...', '####'],
    ' ': ['....'] * 7,
}
# the presets' numbers
DIGITS = {
    '1': ['.#.', '##.', '.#.', '.#.', '###'],
    '2': ['##.', '..#', '.#.', '#..', '###'],
    '3': ['##.', '..#', '.#.', '..#', '##.'],
}


class Pic:
    def __init__(self, fill=0):
        self.px = [[fill] * W for _ in range(H)]

    def put(self, x, y, p):
        if p is not None and 0 <= x < W and 0 <= y < H:
            self.px[y][x] = p

    def rect(self, x0, y0, x1, y1, p):
        """(bounds inclusive)"""
        for y in range(max(0, y0), min(H - 1, y1) + 1):
            for x in range(max(0, x0), min(W - 1, x1) + 1):
                self.px[y][x] = p

    def hline(self, x0, x1, y, p):
        self.rect(x0, y, x1, y, p)

    def vline(self, x, y0, y1, p):
        self.rect(x, y0, x, y1, p)

    def frame(self, x0, y0, x1, y1, p):
        self.hline(x0, x1, y0, p)
        self.hline(x0, x1, y1, p)
        self.vline(x0, y0, y1, p)
        self.vline(x1, y0, y1, p)

    def fill(self, f, x0, y0, x1, y1):
        """f(x, y) -> a pen (None: kept)"""
        for y in range(max(0, y0), min(H - 1, y1) + 1):
            for x in range(max(0, x0), min(W - 1, x1) + 1):
                p = f(x, y)
                if p is not None:
                    self.px[y][x] = p

    def poly(self, pts, p):
        """A polygon filled (the pixels' centres in it)."""
        ys = [q[1] for q in pts]
        for y in range(max(0, int(min(ys))), min(H - 1, int(max(ys)) + 1) + 1):
            yc = y + 0.5
            xs = []
            for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
                if ya <= yc < yb or yb <= yc < ya:
                    xs.append(xa + (yc - ya) * (xb - xa) / (yb - ya))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for x in range(max(0, math.ceil(xs[i] - 0.5)), min(W - 1, math.floor(xs[i + 1] - 0.5)) + 1):
                    self.px[y][x] = p

    def ellipse(self, cx, cy, rx, ry, p):
        for y in range(max(0, int(cy - ry - 1)), min(H - 1, int(cy + ry + 1)) + 1):
            for x in range(max(0, int(cx - rx - 1)), min(W - 1, int(cx + rx + 1)) + 1):
                if in_ellipse(x, y, cx, cy, rx, ry):
                    self.px[y][x] = p

    def line(self, x0, y0, x1, y1, p):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.put(x0, y0, p)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def blit(self, x, y, rows, legend):
        """Rows of characters, legend: character -> pen ('.' clear)."""
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != '.':
                    self.put(x + i, y + j, legend[ch])


def in_ellipse(x, y, cx, cy, rx, ry):
    dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
    return dx * dx + dy * dy <= 1.0


def bayer(x, y):
    return ((0, 2), (3, 1))[y & 1][x & 1]


# --- the windscreen's view -------------------------------------------------------

def far(x):
    return 55 + 3.5 * math.sin(x * 0.045 + 0.5) + 1.6 * math.sin(x * 0.12 + 2.0)


def mid(x):
    return 64 + 3.5 * math.sin(x * 0.032 + 3.9) + 1.5 * math.sin(x * 0.09 + 1.0)


def road(y):
    """The road's centre and half width on line y (None: not shown)."""
    if y >= 76:
        t = (y - 76) / 38.0
        return 104 - 22 * t * (2 - t), 3 + 34 * t ** 1.3
    if y >= 66:
        t = (y - 66) / 10.0
        return 108 - 4 * t, 1.2 + 1.8 * t
    return None


def sky(p):
    def f(x, y):
        if y < 30:
            return SKY
        if y < 38:                      # (8 lines of sky blue to pale cyan)
            return PALE_CYAN if bayer(x, y) < (y - 29) // 2 else SKY
        return PALE_CYAN
    p.fill(f, 0, 0, W - 1, 80)
    # clouds: puffs, their bottoms flat, shaded under and on the right
    for cx, cy, s in ((34, 21, 1.0), (124, 30, 0.8), (84, 44, 0.45)):
        puffs = [(-9, 0, 6, 5), (-2, -3, 7, 7), (6, -1, 6, 6), (12, 1, 4, 4), (-14, 2, 4, 3)]
        mask = set()
        for dx, dy, rx, ry in puffs:
            ex, ey, erx, ery = cx + dx * s, cy + dy * s, rx * s, ry * s
            for y in range(int(ey - ery) - 1, int(ey + ery) + 2):
                for x in range(int(ex - erx) - 1, int(ex + erx) + 2):
                    if in_ellipse(x, y, ex, ey, erx, ery) and y <= cy + 3 * s:
                        mask.add((x, y))
        bottom = max(y for _, y in mask)
        for (x, y) in mask:
            p.put(x, y, PALE_BLUE if y >= bottom - 1 or (x, y + 1) not in mask else WHITE)
        for (x, y) in mask:
            if (x + 1, y) not in mask and y < bottom - 1 and (x, y - 1) in mask:
                p.put(x, y, PALE_CYAN if s < 0.6 else PALE_BLUE)


def land(p):
    vx = 80                             # (the plain's vanishing point: vx, HZ)
    for x in range(W):                  # far hills, hazy
        for y in range(int(far(x) + 0.5), 90):
            p.put(x, y, PALE_BLUE)
    # the middle hills: fields in curved bands, hedges between
    cols = [BRIGHT_GREEN, LIME, BRIGHT_GREEN, PALE_YELLOW, LIME, BRIGHT_GREEN, LIME, PALE_YELLOW]
    for x in range(W):
        top = int(mid(x) + 0.5)
        for y in range(top, 90):
            band = int((y - mid(x) + 0.06 * x) / 3.4)
            strip = int((x + 5 * math.sin(y * 0.4)) / 26)
            p.put(x, y, cols[(band * 3 + strip * 5) % len(cols)])
        p.put(x, top, GREEN)
    for x in range(W):
        for y in range(int(mid(x) + 0.5), 80):
            xx = x + 5 * math.sin(y * 0.4)
            if int(xx / 26) != int((xx - 1) / 26):
                p.put(x, y, GREEN)
    # the plain: big fields in perspective, furrows where wide enough
    rows = [76, 81, 89, 114]
    fields = [[LIME, BRIGHT_GREEN, PALE_YELLOW, LIME, BRIGHT_GREEN, PALE_YELLOW, LIME],
              [BRIGHT_GREEN, PALE_YELLOW, LIME, BRIGHT_GREEN, LIME, BRIGHT_GREEN, PALE_YELLOW],
              [PALE_YELLOW, BRIGHT_GREEN, OLIVE, LIME, PALE_YELLOW, LIME, BRIGHT_GREEN]]
    for y in range(76, 114):
        j = max(i for i in range(3) if y >= rows[i])
        for x in range(W):
            u = (x - vx) / (y - HZ) / 1.3 + 3.5
            c = fields[j][int(math.floor(u)) % 7]
            if c in (OLIVE, PALE_YELLOW) and y >= 89 and int(u * 7) % 2 == 0:
                c = RED if c == OLIVE else YELLOW
            p.put(x, y, c)
    for y in range(76, 114):
        for x in range(W):
            if math.floor((x - vx) / (y - HZ) / 1.3 + 3.5) != math.floor((x + 1 - vx) / (y - HZ) / 1.3 + 3.5):
                p.put(x, y, GREEN)
    for y in rows[:-1]:
        p.hline(0, W - 1, y, GREEN)
    # trees along the hedges
    for tx, ty, r in ((8, 75, 3), (14, 75, 2), (49, 75, 3), (55, 75, 2), (126, 75, 3),
                      (132, 75, 2.5), (138, 75, 2), (24, 65, 2), (66, 67, 2), (144, 63, 2),
                      (150, 63, 1.6), (40, 88, 4), (146, 88, 4), (88, 75, 2)):
        p.ellipse(tx, ty - r * 0.9, r * 0.8, r * 1.25, GREEN)
        p.put(int(tx - r * 0.35), int(ty - r * 1.5), BRIGHT_GREEN)
        p.put(int(tx - r * 0.35) + 1, int(ty - r * 1.5), BRIGHT_GREEN)
        p.put(int(tx - r * 0.5), int(ty - r * 1.0), BRIGHT_GREEN)
        p.vline(int(tx), int(ty - 1), int(ty), RED)
    # a barn and its silo on the left
    barn = ['....RR....', '...RRRR...', '..RRRRRR..', '.RRRRRRRR.', 'WWWWWWWWWW',
            '.BBBBBBBB.', '.BBWWWWBB.', '.BBWRRWBB.', '.BBWRRWBB.', '.BBWRRWBB.']
    p.blit(20, 70, barn, {'R': RED, 'W': WHITE, 'B': BRIGHT_RED})
    silo = ['.WW.', 'WGGW', 'GGGG', 'GWGG', 'GGGG', 'GWGG', 'GGGG', 'GGGG', 'GGGG', 'GGGG']
    p.blit(31, 70, silo, {'W': WHITE, 'G': GREY})
    # the road: its dashes, its verges
    for y in range(64, 114):
        r = road(y)
        if r is None:
            continue
        xc, hw = r
        for x in range(int(xc - hw + 0.5), int(xc + hw + 0.5) + 1):
            p.put(x, y, GREY)
        if int(1.0 / (y - HZ) * 240) % 2 == 0:
            w = 0 if y < 96 else 1
            for x in range(int(xc + 0.5) - w, int(xc + 0.5) + w + 1):
                p.put(x, y, WHITE)
        p.put(int(xc - hw + 0.5) - 1, y, GREEN)
        p.put(int(xc + hw + 0.5) + 1, y, GREEN)
    # telegraph poles on its right, far to near
    for d in (0.12, 0.3, 0.55, 0.9):
        y = int(76 + d * 36)
        xc, hw = road(y)
        x = int(xc + hw * 1.6 + 3)
        h = int(4 + 26 * d * d + 3 * d)
        p.vline(x, y - h, y, RED)
        p.hline(x - 1 - int(2 * d), x + 1 + int(2 * d), y - h + 1, RED)


# --- the car ---------------------------------------------------------------------

def dash_top(x):
    y = 111 - 5 * ((x - 80) / 80.0) ** 2
    hood = 111 - 12 * math.sqrt(max(0.0, 1 - ((x - 6) / 46.0) ** 2))
    return min(y, hood)


def interior(p):
    # the roof and the pillars
    p.rect(0, 0, W - 1, 3, BLACK)
    p.hline(0, W - 1, 4, NAVY)
    p.poly([(0, 0), (19, 0), (5, 116), (0, 116)], BLACK)
    p.poly([(160, 0), (141, 0), (155, 116), (160, 116)], BLACK)
    for y in range(4, 112):
        p.put(int(19 - 14 * y / 116.0), y, NAVY)
        p.put(int(141 + 14 * y / 116.0), y, NAVY)
    # the mirror on its stem: the road behind in it
    p.rect(78, 0, 81, 7, BLACK)
    p.rect(59, 7, 100, 20, BLACK)
    for x, y in ((59, 7), (100, 7), (59, 20), (100, 20)):
        p.put(x, y, NAVY)
    p.rect(61, 9, 98, 18, SKY)
    p.rect(61, 13, 98, 15, PALE_CYAN)
    p.rect(61, 16, 98, 18, BRIGHT_GREEN)
    p.poly([(74, 18.9), (86, 18.9), (81, 15.5), (79, 15.5)], GREY)
    p.hline(61, 98, 9, PALE_CYAN)
    # fuzzy dice on a string
    p.vline(66, 21, 23, WHITE)
    p.line(66, 23, 63, 26, WHITE)
    p.line(66, 23, 69, 27, WHITE)
    dice = {'B': BRIGHT_RED, 'r': RED, 'W': WHITE}
    p.blit(60, 27, ['.BBBr', 'BWBBr', 'BBBBr', 'BBBBr', 'BBBWr', 'BBBBr', '.rrr.'], dice)
    p.blit(67, 28, ['.BBBr', 'BBBBr', 'BBWBr', 'BBBBr', 'BWBBr', 'BBBBr', '.rrr.'], dice)
    # the dashboard
    for x in range(W):
        top = int(dash_top(x) + 0.5)
        p.put(x, top, GREY)
        p.put(x, top + 1, BLACK)
        for y in range(top + 2, H):
            p.put(x, y, NAVY)
        p.put(x, top + 2, BLACK)
        if (x + top + 3) % 2 == 0:
            p.put(x, top + 3, BLACK)
    # the console round the radio
    p.rect(26, 117, 133, H - 1, BLACK)
    p.vline(25, 118, H - 1, GREY)
    p.vline(134, 118, H - 1, GREY)
    p.hline(27, 132, 116, GREY)
    # air vents: slats in a dark frame
    for x0, x1, y0 in ((140, 156, 121), (3, 20, 118)):
        p.rect(x0, y0, x1, y0 + 13, BLACK)
        for y in range(y0 + 2, y0 + 12, 3):
            p.hline(x0 + 1, x1 - 1, y, GREY)
        p.hline(x0, x1, y0 + 13, GREY)
    # the steering wheel's rim, bottom left
    cx, cy = 4, 226
    for y in range(120, H):
        for x in range(0, 50):
            if in_ellipse(x, y, cx, cy, 36, 92) and not in_ellipse(x, y, cx, cy, 28, 78):
                p.put(x, y, BLACK if in_ellipse(x, y, cx + 1, cy + 3, 36, 92) else GREY)


def radio(p):
    x0, y0, x1, y1 = 30, 121, 129, 184
    p.rect(x0, y0, x1, y1, BLACK)
    p.frame(x0, y0, x1, y1, GREY)
    p.hline(x0 + 1, x1 - 1, y0, WHITE)
    for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        p.put(x, y, BLACK)
    # the LCD
    p.rect(37, 125, 122, 146, NAVY)
    p.rect(39, 126, 120, 145, LIME)
    p.hline(37, 122, 147, GREY)
    # the knobs
    for kx in (33.5, 126.5):
        p.ellipse(kx, 136, 3.2, 8, GREY)
        p.ellipse(kx - 0.6, 134, 1.8, 4.5, WHITE)
        p.ellipse(kx, 137.5, 2.6, 5.5, GREY)
        p.vline(int(kx), 129, 133, BLACK)
    # the presets and the meter, unlit
    for k in range(3):
        button(p, k, False)
    for i in range(8):
        segment(p, i, False)
    # the cassette door, eject, a tape arrow
    p.rect(42, 165, 117, 178, NAVY)
    p.frame(42, 165, 117, 178, GREY)
    p.hline(43, 116, 165, WHITE)
    p.rect(48, 170, 111, 172, BLACK)
    p.hline(48, 111, 173, GREY)
    p.blit(121, 168, ['..#..', '.###.', '#####', '.....', '#####'], {'#': GREY})
    p.blit(33, 168, ['#..', '##.', '###', '##.', '#..'], {'#': GREY})


def button(p, k, lit):
    x = 40 + 20 * k
    face, hi, shade = (ORANGE, YELLOW, RED) if lit else (GREY, WHITE, NAVY)
    p.rect(x, 152, x + 14, 158, face)
    p.hline(x + 1, x + 13, 152, hi)
    p.hline(x, x + 14, 158, shade)
    p.blit(x + 6, 153, DIGITS[str(k + 1)], {'#': BLACK})


def segment(p, i, lit):
    x = 101 + 3 * i
    on = (BRIGHT_GREEN,) * 5 + (YELLOW, YELLOW, BRIGHT_RED)
    off = (GREEN,) * 5 + (OLIVE, OLIVE, RED)
    p.rect(x, 152, x + 1, 158, (on if lit else off)[i])


def picture(choice=None, level=None):
    """192 rows of 160 pens: the picture, the choice's title and preset
    (0-2) and the level's meter (0-7) drawn if given."""
    p = Pic(BLACK)
    sky(p)
    land(p)
    interior(p)
    radio(p)
    if choice is not None:
        r0, c0, _, n = TITLE
        for j, text in enumerate(SONGS[choice]):
            col = c0 + (n - len(text)) // 2
            for i, ch in enumerate(text):
                p.blit((col + i) * CW, (r0 + j) * CH, LCD_FONT[ch], {'#': BLACK})
        for k in range(3):
            button(p, k, k == choice)
    if level is not None:
        for i in range(8):
            segment(p, i, i <= level)
    return p.px
