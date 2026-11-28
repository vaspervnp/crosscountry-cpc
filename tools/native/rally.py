#!/usr/bin/env python3
"""CROSS COUNTRY's HUD and texts, the rally dash (the user's choice of three
designs): what the race shows over its picture
and the title card's words, drawn here as pixel maps, in the formats the
game draws them in.

  the HUD     26 glyphs of 8 x 8 (src/native/hud.asm, at full vertical
              resolution: a row on a line pair's two scanline pairs),
              drawn opaque, '.' pen 0 (the stage's sky): the values amber
              seven-segment digits in black windows (the blank glyph black,
              so leading blanks fill them), the labels small white capitals
              outlined in black, the gear a lamp (green, a black letter, in
              use; black, a grey letter, not).  Slots: 0-9 the digits, 10-18
              S C R E T I M P D, 19 O (SCORE's, not the digit 0), 20
              none, 21 L off, 22 L on, 23 H on, 24 H off, 25 blank
              (hud_glyphs(); the label row's cells TEMPLATE)
  the texts   over the race (src/native/texts.asm, tools/native/texts.py),
              '.' not drawn: the thin rows' images (8 x 8, full resolution:
              the lap's time, LAP on a black tab, the HUD's digits; the
              time bonus's line, big digits two cells tall, SEC x on a tab),
              EXTEND PLAY! a toy board (design C, "Toy box", as GAME OVER:
              tools/sprites/bends.py): chunky letters as the loading
              screen's title (cream faces lit white on top, a red block a
              big pixel right and down) on a black plate, its corners cut,
              a red "+" mark with a white glint at each end; BONUS POINTS.
              a toy board too, without the marks, its plate as wide as
              EXTEND PLAY!'s and in the same place (8 rows each: cut into
              cells of 8 x 4 at half resolution, a row on a line pair's four
              scanlines, a pixel twice as tall as wide)
  the title   PUSH / START / BUTTON on the title card: per letter (the
              top tile, TITLE_TILES) 5 x 16 card pixels, amber LED
              letters on black plates with a grey rim (tools/native/
              screens.py title_screen)

The pens: '.' 0, 'W' 7 white, 'y' 8 pastel yellow, 'K' 9 black, 'g' 10
grey, 'o' 12 orange, 'R' 13 bright red, 'G' 15 bright green (the race's
sprite pens, the same on every stage; the card's pens 7-15 are the race's).

With an argument, a picture of it all (8 x 8 a HUD pixel, the sky pastel
cyan); the counts.  check: EXTEND PLAY!'s tiles (the sign's and TXT_C5's:
tools/native/texts.py lay) and BONUS POINTS.'s tiles (set 20's and
TXT_C5's) against texts.py's room (its block's ZX0 bytes against
SIGN_STEP: gfx.py's streams assert it at the build).

Usage: rally.py [preview.png]
       rally.py check
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
from cpcref import mode0  # noqa: E402

PEN = {'.': 0, 'W': 7, 'y': 8, 'K': 9, 'g': 10, 'o': 12, 'R': 13, 'G': 15}

# the HUD's slots (endings.py HUD_TILES', but O), the label row's cells
# (hud.asm hud_cells: NONE not drawn, the sky between the words)
LABELS = 'SCRETIMPD'                    # 10-18
O, L_OFF, L_ON, H_ON, H_OFF, BLANK = 19, 21, 22, 23, 24, 25
NONE = 0xFF
TEMPLATE = [10, 11, O, 12, 13, NONE, NONE, NONE, 14, 15, 16, 13, L_OFF, 10, 17, 18]

# small capitals, 5 x 5 (the labels, LAP, SEC)
SMALL = {
    'S': ['.####', '#....', '.###.', '....#', '####.'],
    'C': ['.####', '#....', '#....', '#....', '.####'],
    'O': ['.###.', '#...#', '#...#', '#...#', '.###.'],
    'R': ['####.', '#...#', '####.', '#..#.', '#...#'],
    'E': ['#####', '#....', '####.', '#....', '#####'],
    'T': ['#####', '..#..', '..#..', '..#..', '..#..'],
    'I': ['.###.', '..#..', '..#..', '..#..', '.###.'],
    'M': ['#...#', '##.##', '#.#.#', '#...#', '#...#'],
    'P': ['####.', '#...#', '####.', '#....', '#....'],
    'D': ['####.', '#...#', '#...#', '#...#', '####.'],
    'L': ['#....', '#....', '#....', '#....', '#####'],
    'A': ['.###.', '#...#', '#####', '#...#', '#...#'],
}
# the digits: seven segments, 6 x 7, the verticals 2 pixels
SEG = {
    '0': ['.####.', '##..##', '##..##', '##..##', '##..##', '##..##', '.####.'],
    '1': ['..##..', '..##..', '..##..', '..##..', '..##..', '..##..', '..##..'],
    '2': ['.####.', '....##', '....##', '.####.', '##....', '##....', '.####.'],
    '3': ['.####.', '....##', '....##', '..###.', '....##', '....##', '.####.'],
    '4': ['##..##', '##..##', '##..##', '.#####', '....##', '....##', '....##'],
    '5': ['.####.', '##....', '##....', '.####.', '....##', '....##', '.####.'],
    '6': ['.####.', '##....', '##....', '.####.', '##..##', '##..##', '.####.'],
    '7': ['######', '....##', '....##', '....##', '....##', '....##', '....##'],
    '8': ['.####.', '##..##', '##..##', '.####.', '##..##', '##..##', '.####.'],
    '9': ['.####.', '##..##', '##..##', '.#####', '....##', '....##', '.####.'],
}
# the toy boards' letters (EXTEND PLAY!, BONUS POINTS.): 6 x 5, the stems
# and bars a big pixel (2 pixels on a row: square on the screen), N's
# diagonal in pixels (and BONUS POINTS.'s O and S rounded); each letter
# in its cell's pixels 0-5 (whole bytes but N's: ZX0 finds the repeats), its
# red block in 6-7; the "+" mark 6 x 3
TOY = {
    'E': ['######', '##....', '####..', '##....', '######'],
    'X': ['##..##', '##..##', '..##..', '##..##', '##..##'],
    'T': ['######', '..##..', '..##..', '..##..', '..##..'],
    'N': ['##..##', '###.##', '######', '##.###', '##..##'],
    'D': ['####..', '##..##', '##..##', '##..##', '####..'],
    'P': ['####..', '##..##', '####..', '##....', '##....'],
    'L': ['##....', '##....', '##....', '##....', '######'],
    'A': ['..##..', '##..##', '######', '##..##', '##..##'],
    'Y': ['##..##', '##..##', '..##..', '..##..', '..##..'],
    '!': ['..##..', '..##..', '..##..', '......', '..##..'],
    'B': ['####..', '##..##', '####..', '##..##', '####..'],
    'O': ['.####.', '##..##', '##..##', '##..##', '.####.'],
    'U': ['##..##', '##..##', '##..##', '##..##', '######'],
    'S': ['.#####', '##....', '.####.', '....##', '#####.'],
    'I': ['######', '..##..', '..##..', '..##..', '######'],
    '.': ['......', '......', '......', '......', '..##..'],
    ' ': ['......'] * 5,
}
TOY_PLUS = ['..##..', '######', '..##..']
TOY_BLOCK = ((2, 0), (2, 1), (1, 1))   # (the red block: a big pixel right, a row down)
# the title's letters, 4 x 10, the bars 2 rows (on the card's rows, each
# twice as tall as wide)
TITLE = {
    'P': ['####', '####', '#..#', '#..#', '####', '####', '#...', '#...', '#...', '#...'],
    'U': ['#..#'] * 8 + ['####', '####'],
    'S': ['####', '####', '#...', '#...', '####', '####', '...#', '...#', '####', '####'],
    'H': ['#..#'] * 4 + ['####', '####'] + ['#..#'] * 4,
    'T': ['####', '####'] + ['.##.'] * 8,
    'A': ['####', '####', '#..#', '#..#', '####', '####', '#..#', '#..#', '#..#', '#..#'],
    'R': ['####', '####', '#..#', '#..#', '####', '###.', '#.#.', '#..#', '#..#', '#..#'],
    'B': ['###.', '####', '#..#', '#..#', '###.', '####', '#..#', '#..#', '####', '###.'],
    'O': ['####', '####'] + ['#..#'] * 6 + ['####', '####'],
    'N': ['#..#', '##.#', '##.#', '##.#', '#.##', '#.##', '#.##', '#..#', '#..#', '#..#'],
}
TITLE_TILES = {'P': 180, 'U': 188, 'S': 184, 'H': 174, 'T': 186, 'A': 170, 'R': 182,
               'B': 172, 'O': 178, 'N': 176}    # (our keys: the
                                                # alphabet's order from $AA, past the image)


def grid(w, h, c='.'):
    return [[c] * w for _ in range(h)]


def rows_of(g):
    return [''.join(r) for r in g]


def blit(g, shape, x0, y0, pen):
    """A shape's '#' pixels into grid g in pen."""
    for dy, row in enumerate(shape):
        for dx, c in enumerate(row):
            if c == '#':
                g[y0 + dy][x0 + dx] = pen


def outline(g, pen='K'):
    """Each '.' next to a pixel (diagonals too) in pen."""
    h, w = len(g), len(g[0])
    src = [r[:] for r in g]
    for y in range(h):
        for x in range(w):
            if src[y][x] == '.' and any(
                    0 <= y + dy < h and 0 <= x + dx < w and src[y + dy][x + dx] != '.'
                    for dy in (-1, 0, 1) for dx in (-1, 0, 1)):
                g[y][x] = pen
    return g


# --- the HUD --------------------------------------------------------------------
def label(ch):
    """A white capital outlined in black, over the sky."""
    g = grid(8, 8)
    blit(g, SMALL[ch], 1, 2, 'W')
    return rows_of(outline(g))


def lamp(letter, on, top, ground):
    """The gear: a 7 x 7 disc from row top, green and the letter black (in
    use) or black and the letter grey."""
    disc = ['.#####.'] + ['#######'] * 5 + ['.#####.']
    shape = {'L': ['#..', '#..', '#..', '#..', '###'],
             'H': ['#...#', '#...#', '#####', '#...#', '#...#']}[letter]
    g = grid(8, 8, ground)
    blit(g, disc, 0, top, 'G' if on else 'K')
    blit(g, shape, 2 if letter == 'L' else 1, top + 1, 'K' if on else 'g')
    return rows_of(g)


def digit(d):
    """A digit in its window: amber on black."""
    g = grid(8, 8, 'K')
    blit(g, SEG[d], 1, 0, 'o')
    return rows_of(g)


def hud():
    """The 26 glyphs: 8 rows of 8 pens each."""
    out = [digit(d) for d in '0123456789'] + [label(ch) for ch in LABELS]
    out += [label('O'), rows_of(grid(8, 8)),
            lamp('L', False, 1, '.'), lamp('L', True, 1, '.'),     # (the label row's)
            lamp('H', True, 0, 'K'), lamp('H', False, 0, 'K'),     # (in the speed's window)
            ['KKKKKKKK'] * 8]
    return out


def full_bytes(img):
    """An 8 x 8 image at full resolution: 32 Mode 0 bytes, 4 a row."""
    return bytes(mode0(PEN[row[x]], PEN[row[x + 1]]) for row in img for x in range(0, 8, 2))


def half_bytes(img):
    """An 8 x 4 cell at half resolution (the sprite image's): 16 bytes."""
    return full_bytes(img)


def hud_glyphs():
    """The HUD's glyphs as C5 holds them (HUD_GLYPHS): 32 bytes each."""
    return b''.join(full_bytes(g) for g in hud())


# --- the texts ------------------------------------------------------------------
def tab(ch):
    """A white capital on a black tab (LAP, SEC)."""
    g = grid(8, 8, 'K')
    blit(g, SMALL[ch], 1, 1, 'W')
    return rows_of(g)


def lap():
    """The lap's row (its words: tools/native/texts.py LAP): LAP, the
    marks amber, the HUD's digits."""
    out = {ch: tab(ch) for ch in 'LAP'}
    out["'"] = ['KKKooKKK', 'KKKooKKK', 'KKKoKKKK'] + ['KKKKKKKK'] * 5
    out['"'] = ['KKooKooK', 'KKooKooK', 'KKoKKoKK'] + ['KKKKKKKK'] * 5
    out.update((d, digit(d)) for d in '0123456789')
    return out


def line():
    """The time bonus's line: per digit its two cells (top, bottom), big
    LED digits (the verticals stretched to 6 rows); the point's two (the
    top a black plate), SEC and x on tabs."""
    big = {}
    for d, s in SEG.items():
        g = grid(8, 16, 'K')
        blit(g, [s[0]] + [s[1]] * 6 + [s[3]] + [s[4]] * 6 + [s[6]], 1, 0, 'o')
        r = rows_of(g)
        big[d] = (r[:8], r[8:])
    parts = {'.': (['KKKKKKKK'] * 8, ['KKKKKKKK'] * 5 + ['KKKooKKK', 'KKKooKKK', 'KKKKKKKK'])}
    parts.update((ch, tab(ch)) for ch in 'SEC')
    parts['x'] = ['KKKKKKKK', 'KoKKKoKK', 'KKoKoKKK', 'KKKoKKKK', 'KKoKoKKK', 'KoKKKoKK',
                  'KKKKKKKK', 'KKKKKKKK']
    return big, parts


def toy_board(text, x0, cells, marks, pad=0):
    """A toy board (8 rows, cells of 8 wide): a black plate from x0, its
    corners cut, a cell a letter after pad pixels (and a "+" mark's at each
    end: marks): the letter's face on rows 1-5, cream, its top row white,
    the red block a big pixel right and a row down in the plate's black
    (TOY_BLOCK: the cell's pixels 6-7, row 6); the marks red, 2 pixels in
    from the plate's ends, a white glint on the top arm's left."""
    n = len(text) + 2 * marks
    g = grid(8 * cells, 8)
    x1 = x0 + 8 * n + 2 * pad - 1
    for y in range(8):
        for x in range(x0, x1 + 1):
            g[y][x] = 'K'
    for x in (x0, x1):
        g[0][x] = g[7][x] = '.'
    face = set()
    for i, ch in enumerate(text):
        x = x0 + pad + 8 * (i + marks)
        face |= {(x + j, 1 + y) for y, row in enumerate(TOY[ch]) for j, c in enumerate(row) if c == '#'}
    for x, y in face:
        for dx, dy in TOY_BLOCK:
            if (x + dx, y + dy) not in face:
                assert g[y + dy][x + dx] in 'KR', 'rally.py: the block past the plate'
                g[y + dy][x + dx] = 'R'
    for x, y in face:
        g[y][x] = 'W' if y == 1 else 'y'
    if marks:
        for x in (x0 + 2, x1 - 7):
            blit(g, TOY_PLUS, x, 2, 'R')
            g[2][x + 2] = 'W'
    return rows_of(g)


def extend():
    """EXTEND PLAY!: 2 rows of 15 cells (texts.asm's place: x 0), a toy
    board from x 8."""
    return toy_board('EXTEND PLAY!', 8, 15, True)


def bonus():
    """BONUS POINTS.: 2 rows of 15 cells (texts.asm's place: x 4), a toy
    board from x 4, its plate 112 pixels as EXTEND PLAY!'s (the screen's
    x 8-119 both), the letters 4 pixels in: each in a cell of its own, so
    that a letter's cells are alike wherever it is (set 20's room: texts.py
    BONUS_AT), the plate's ends' 4 pixels in the first cell and the last."""
    return toy_board('BONUS POINTS.', 4, 15, False, 4)


def cells(canvas):
    """A board's cells, row by row: 8 x 4 each (its 8 rows: 2 rows of cells)."""
    return [[[r[x:x + 8] for r in canvas[y:y + 4]] for x in range(0, len(canvas[0]), 8)]
            for y in range(0, len(canvas), 4)]


# --- the title's words ----------------------------------------------------------
def title():
    """Per letter its 16 rows of 5 card pixels: a black plate (rows 1-14)
    with a grey rim top and bottom, the letter amber from row 3."""
    out = {}
    for ch, shape in TITLE.items():
        g = grid(5, 16)
        for y in range(1, 15):
            g[y] = ['g' if y in (1, 14) else 'K'] * 5
        blit(g, shape, 0, 3, 'o')
        out[ch] = rows_of(g)
    return out


# --- a picture ------------------------------------------------------------------
INK = {7: (255, 243, 249), 8: (243, 243, 109), 9: (0, 2, 1), 10: (110, 125, 107), 12: (243, 125, 13),
       13: (243, 5, 6), 15: (2, 240, 1)}        # (the emulator's colours of the inks)
SKY = (113, 243, 244)


def preview(path):
    """The HUD's glyphs, the thin rows' images, the boards and the title's
    letters, on a pastel cyan sky (the HUD 8 x 8 a pixel, the boards 8 x 16,
    the title 8 x 4)."""
    from PIL import Image
    im = Image.new('RGB', (1280, 800), SKY)

    def put(img, x0, y0, pw, ph):
        for y, row in enumerate(img):
            for x, ch in enumerate(row):
                if ch != '.':
                    im.paste(INK[PEN[ch]], (x0 + pw * x, y0 + ph * y, x0 + pw * x + pw, y0 + ph * y + ph))
    for i, g in enumerate(hud()):
        put(g, 72 * (i % 13), 72 * (i // 13), 8, 8)
    big, parts = line()
    thin = list(lap().values()) + [c for t in big.values() for c in t]
    thin += [c for v in parts.values() for c in (v if isinstance(v, tuple) else (v,))]
    for i, g in enumerate(thin):
        put(g, 44 * (i % 29), 160 + 44 * (i // 29), 5, 5)
    put(extend(), 0, 290, 8, 16)
    put(bonus(), 0, 430, 8, 16)
    for i, ch in enumerate('PUSHTARBON'):
        put(title()[ch], 48 * i, 580, 8, 4)
    im.save(path)


def distinct(cs):
    """The cells drawn (not blank), a mirror one with the other."""
    out = []
    for c in cs:
        if any(ch != '.' for r in c for ch in r) and c not in out and [r[::-1] for r in c] not in out:
            out.append(c)
    return out


def check():
    """EXTEND PLAY!'s tiles against texts.py's room, BONUS POINTS.'s tiles
    against set 20's room (texts.py BONUS_AT); the block's ZX0 bytes
    gfx.py's (its streams, SIGN_STEP: asserted at the build)."""
    import texts
    (_, tiles), (_, btiles) = texts.boards()
    c5 = [img for t, img in tiles.items() if t >= texts.IMAGE_END]
    bc5 = [img for t, img in btiles.items() if t >= texts.IMAGE_END]
    assert all(ch != '.' for img in c5 + bc5 for r in img for ch in r), 'rally.py: a cell in TXT_C5 not opaque'
    room = texts.IMAGE_END - (texts.BONUS_AT & 0xFF)
    if len(btiles) - len(bc5) > room:
        raise SystemExit('rally.py: BONUS POINTS. past set 20\'s tiles')
    print(f'EXTEND PLAY!: {len(tiles)} tiles, {len(tiles) - len(c5)} the sign\'s '
          f'(of {texts.IMAGE_END - (texts.SIGN_AT & 0xFF)}), {len(c5)} TXT_C5\'s (opaque); '
          f'BONUS POINTS.: {len(btiles)} tiles, {len(btiles) - len(bc5)} set 20\'s (of {room}), '
          f'{len(bc5)} TXT_C5\'s (opaque)')


def main(*args):
    big, parts = line()
    thin = {full_bytes(g) for g in lap().values()}
    thin |= {full_bytes(c) for t in big.values() for c in t}
    thin |= {full_bytes(c) for v in parts.values() for c in (v if isinstance(v, tuple) else (v,))}
    print(f'HUD: {len(hud())} glyphs, {len(hud_glyphs())} bytes; the thin rows: {len(thin)} images; '
          f'EXTEND PLAY!: {len(distinct([c for r in cells(extend()) for c in r]))} cells, '
          f'BONUS POINTS.: {len(distinct([c for r in cells(bonus()) for c in r]))}')
    if args:
        preview(args[0])


if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == 'check':
        check()
    elif len(sys.argv) > 2:
        raise SystemExit(__doc__)
    else:
        main(*sys.argv[1:])
