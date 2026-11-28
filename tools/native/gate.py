#!/usr/bin/env python3
"""The checkpoints' gate (src/native/gate.asm), CROSS COUNTRY's: an
inflatable arch over the road, a toy's
(design C, "Toy box"): one red tube, black edged (not at the two farthest
sizes), its top lit pink with a white glint at the left shoulder, the
shoulders rounded (round on the screen: a pixel twice as tall as wide), the
near legs puffed segments (a seam at each cell's top, each lit at its left
with a glint), sandbag feet, a deep header with CHECKPOINT in white, a
black shadow to the right of the letters at the near sizes.

Per size (8 far .. 3 near, v_gate_size; 1 and 2 show 3's) it is drawn on the
race's window (128 pixels by its 50 line pairs, the HUD over pairs 0-9),
centred on the road, in the race's sprite pens (pen 0 none: the stage's
sky and road show), then cut into cells, 8 pixels on 4 line pairs, on a
grid from the size's first line pair (TOP), x on 8: cells(), which
tools/native/horizon.py gate_streams packs into the tails' streams.  The
near sizes are held at line pair 10, under the HUD; the feet stand where
the road is about as wide as the gate; 3 and 4 share the header's rows,
the shoulders, the leg and the foot (their legs 8 pixels at the same
offset in their cells).  The word: 7 x 6 a letter a cell at size 3, 6 x 5
at 4, 4 x 4 at pitch 5 at 5, a dash a letter at 6 and 7, a dotted line at
8; its rows placed so that letters repeat across cells (C and O alike
above at 3; H, K and N at 4).

With an argument, a picture of the six sizes (4 x 8 an art pixel, on a
cyan sky); the cells' counts.

Usage: gate.py [preview.png]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
from cpcref import mode0  # noqa: E402

W, PAIRS = 128, 50              # the window (pixels, line pairs)
CX = 64                         # the road's centre (between x 63 and 64)
SIZES = (3, 4, 5, 6, 7, 8)
PEN = {'W': 7, 'y': 8, '#': 9, 'O': 12, 'R': 13, 'p': 14}   # white, pastel yellow, black, orange, bright red, pink
WORD = 'CHECKPOINT'

# the letters ('#'), strokes 2 pixels: size 3's 7 x 6, 4's 6 x 5; 5's 4 x
# 4, strokes 1 pixel (legible at a pinch)
FONT3 = {
    'C': ['.#####.', '##...##', '##.....', '##.....', '##...##', '.#####.'],
    'H': ['##...##', '##...##', '#######', '##...##', '##...##', '##...##'],
    'E': ['#######', '##.....', '######.', '##.....', '##.....', '#######'],
    'K': ['##...##', '##..##.', '#####..', '##.##..', '##..##.', '##...##'],
    'P': ['######.', '##...##', '##...##', '######.', '##.....', '##.....'],
    'O': ['.#####.', '##...##', '##...##', '##...##', '##...##', '.#####.'],
    'I': ['.#####.', '..###..', '..###..', '..###..', '..###..', '.#####.'],
    'N': ['##...##', '###..##', '####.##', '##.####', '##..###', '##...##'],
    'T': ['#######', '..###..', '..###..', '..###..', '..###..', '..###..'],
}
FONT4 = {
    'C': ['.#####', '##....', '##....', '##....', '.#####'],
    'H': ['##..##', '##..##', '######', '##..##', '##..##'],
    'E': ['######', '##....', '#####.', '##....', '######'],
    'K': ['##..##', '##.##.', '####..', '##.##.', '##..##'],
    'P': ['#####.', '##..##', '#####.', '##....', '##....'],
    'O': ['.####.', '##..##', '##..##', '##..##', '.####.'],
    'I': ['.####.', '..##..', '..##..', '..##..', '.####.'],
    'N': ['##..##', '###.##', '######', '##.###', '##..##'],
    'T': ['######', '..##..', '..##..', '..##..', '..##..'],
}
FONT5 = {
    'C': ['.###', '#...', '#...', '.###'],
    'H': ['#..#', '####', '#..#', '#..#'],
    'E': ['####', '###.', '#...', '####'],
    'K': ['#..#', '###.', '#.#.', '#..#'],
    'P': ['###.', '#..#', '###.', '#...'],
    'O': ['.##.', '#..#', '#..#', '.##.'],
    'I': ['###.', '.#..', '.#..', '###.'],
    'N': ['#..#', '##.#', '#.##', '#..#'],
    'T': ['###.', '.#..', '.#..', '.#..'],
}
FONTS = {3: (FONT3, 8), 4: (FONT4, 8), 5: (FONT5, 5)}   # (its letters' pitch)

# per size: the cells' first line pair, the gate's half span (a leg's outer
# edge to the road's centre), its legs' width, its feet's last line pair
# (where the road's half width, ~4 (pair - 18) + 2, is about the half
# span; 3's and 4's on the same pair of their cells), its header's rows (a
# pen each, top down) and the word's first row in it
TOP = {3: 10, 4: 10, 5: 10, 6: 11, 7: 13, 8: 15}
SPAN = {3: 64, 4: 48, 5: 38, 6: 30, 7: 21, 8: 13}
LEGS = {3: 8, 4: 8, 5: 4, 6: 4, 7: 2, 8: 2}
FEET = {3: 33, 4: 29, 5: 27, 6: 25, 7: 23, 8: 21}
HEAD = {3: ('#pRRRRRR#', 2), 4: ('#pRRRRRR#', 3), 5: ('#pRRRR#', 2), 6: ('#pRR#', 2),
        7: ('pRR', 1), 8: ('pR', 1)}
# per legs' width: a leg's rows (from the cells' grid, a row each; repeated:
# at 8, puffed segments, a seam at the top of each cell, the lit side and a
# glint at the left of each; none see-through: gate.asm masks a cell that
# is), its sandbag's rows
LEG = {8: ('########', '#WpRRRR#', '#pRRRRR#', '#RRRRRR#'), 4: ('#pR#',), 2: ('pR',)}
FOOT = {8: ('#WyyyyO#', '########'), 4: ('#yO#', '####'), 2: ('##',)}
SHOULDER = {8: (4, 2, 1), 4: (2, 1)}     # (the header's corners: each row's inset)
SHADOW = (3, 4)                 # (the sizes whose letters cast a black shadow, right)


def draw(s):
    """Size s's picture: PAIRS rows of W pens."""
    px = [[0] * W for _ in range(PAIRS)]

    def put(x, y, row):
        for i, ch in enumerate(row):
            if ch != '.':
                assert 0 <= x + i < W and TOP[s] <= y < PAIRS, (s, x + i, y)
                px[y][x + i] = PEN[ch]
    lw, rows, ty = LEGS[s], *HEAD[s]
    x0, x1 = CX - SPAN[s], CX + SPAN[s] - 1         # (its outer edges)
    y0, y1 = TOP[s], TOP[s] + len(rows) - 1         # (the header's)
    for y, ch in enumerate(rows, y0):
        put(x0, y, ch * (x1 - x0 + 1))
    foot = FOOT[lw]
    for x in (x0, x1 - lw + 1):                     # the legs, on their sandbags
        for y in range(y1 + 1, FEET[s] - len(foot) + 1):
            leg = LEG[lw]
            put(x, y, leg[(y - TOP[s]) % len(leg)] if y > y1 + 1 else leg[-1])
        for y, row in enumerate(foot, FEET[s] - len(foot) + 1):
            put(x, y, row)
    if lw >= 4:                                     # black edged, the shoulders rounded
        for y in range(y0, y1 + 1):
            put(x0, y, '#')
            put(x1, y, '#')
        insets = SHOULDER[lw]                       # (round on the screen: a pixel
        for k, n in enumerate(insets):              # twice as tall as wide)
            for d in range(n):
                px[y0 + k][x0 + d] = px[y0 + k][x1 - d] = 0
            put(x0 + n, y0 + k, '#' * (insets[k - 1] - n if k else 1) or '#')
            put(x1 - n - max(insets[k - 1] - n if k else 1, 1) + 1, y0 + k,
                '#' * max(insets[k - 1] - n if k else 1, 1))
        put(x0 + lw, y1 + 1, '#')                   # (the header into the legs)
        put(x1 - lw, y1 + 1, '#')
        put(x0 + insets[0], y0 + 1, 'WW' if lw >= 8 else 'W')      # (the glint, top left)
    y = y0 + ty
    if s in FONTS:                                  # the word, centred
        font, pitch = FONTS[s]
        x = CX - (pitch * (len(WORD) - 1) + len(font[WORD[-1]][0]) + 1) // 2
        on = set()
        for i, ch in enumerate(WORD):
            for dy, row in enumerate(font[ch]):
                on |= {(x + i * pitch + dx, y + dy) for dx, c in enumerate(row) if c == '#'}
        if s in SHADOW:                             # (to the right: one more pixel
            for a, b in on:                         # each stroke, so that the gate's
                if (a + 1, b) not in on:            # first read packs to GFX_ZMAX)
                    put(a + 1, b, '#')
        for a, b in on:
            put(a, b, 'W')
    elif s < 8:                                     # a dash a letter (I's shorter)
        w = 3 if s == 6 else 2
        dash = '.'.join('W' * (w - (ch == 'I')) for ch in WORD)
        for dy in range(2 if s == 6 else 1):
            put(CX - (len(dash) + 1) // 2, y + dy, dash)
    else:
        put(CX - 5, y, ''.join('W' if x % 3 else '.' for x in range(CX - 5, CX + 5)))
    return px


def cells(s):
    """Size s's cells (those with a pen drawn), top down, left to right:
    (line pair, byte, image: its 4 line pairs' 4 Mode 0 bytes)."""
    px = draw(s)
    out = []
    for y in range(TOP[s], PAIRS, 4):
        for x in range(0, W, 8):
            g = [px[y + r][x:x + 8] if y + r < PAIRS else [0] * 8 for r in range(4)]
            if any(map(any, g)):
                assert y + 3 < PAIRS, (s, y)
                out.append((y, x // 2, bytes(mode0(row[i], row[i + 1]) for row in g
                                             for i in range(0, 8, 2))))
    return out


def preview(path):
    """The six sizes side by side, 4 x 8 an art pixel (the inks as the
    emulator shows them)."""
    from PIL import Image
    rgb = {7: (255, 243, 249), 8: (243, 243, 109), 9: (0, 2, 1), 12: (243, 125, 6), 13: (243, 5, 6), 14: (243, 125, 107)}
    im = Image.new('RGB', (len(SIZES) * (4 * W + 8), 8 * PAIRS), (113, 243, 244))
    for k, s in enumerate(SIZES):
        for y, row in enumerate(draw(s)):
            for x, p in enumerate(row):
                if p:
                    im.paste(rgb[p], (k * (4 * W + 8) + 4 * x, 8 * y, k * (4 * W + 8) + 4 * x + 4, 8 * y + 8))
    im.save(path)


def main(*args):
    images = set()
    for s in SIZES:
        c = cells(s)
        images |= {img for _, _, img in c}
        print(f'size {s}: {len(c)} cells, {len({img for _, _, img in c})} images')
    print(f'{len(images)} images in all')
    if args:
        preview(args[0])


if __name__ == '__main__':
    if len(sys.argv) > 2:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
