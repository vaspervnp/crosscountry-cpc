#!/usr/bin/env python3
"""The race's signals in the scenery's sheet (CROSS COUNTRY: in the
roadside signs' style, the user's C, chevron boards: red, white, black),
drawn for the CPC by place as tools/sprites/scenery.py draws the stages'
objects, art/scenery.aseprite's tiles at their places (art.py BY_PLACE):

  the fork's sign   the sign a stage shows before its fork: set 17's block
                    (signs fork -> 2740), its six sizes (layouts $94-$99,
                    bank 3's: rows x columns of sprites, a cell's top 4 rows
                    its tile t, the 4 under them t + 1), each into its
                    layout's cells, nothing outside a cell, a tile two sizes
                    share drawn alike.  A red board in a black frame, on it
                    a white fork arrow (the road splitting, one arrow up to
                    the left, one up to the right: the way is the player's),
                    on a black-and-white striped post at its right end, on
                    the object's x (each layout's right edge; its foot on
                    the layout's, $99's on its row 4); pixel maps a size,
                    the smaller the arrow simpler.  CROSS COUNTRY's design
                    C ("Toy box"): the board rounded, its top edge lit
                    (pink, a white glint at its left), the arrow fat, the
                    post striped red and white in a black edge (black and
                    white alone at the far sizes).
  the start's lights the countdown's (cd_lights, v_lights: tools/native/texts.py,
                    src/native/texts.asm, from the sprite image), the start
                    set's tiles $17E-$192 (start set -> 2FC0; the rest of
                    that block is the waver's, gfx.py's): a toy traffic
                    light, a black head, its top edge lit grey, three round
                    lenses (off grey with a glint), by the sets
                    of 2 x 4 tiles txt_lights_words names (none lit, the top red, the
                    middle red, the bottom green; a tile shown flipped drawn
                    symmetric: asserted).

The race's sprite pens: 7 white, 8 pastel yellow, 9 black, 10 grey, 13
bright red, 14 pink, 15 bright green; 0 clear.  The sheet is the art the build reads
(these tiles alone are this drawing's: the scenery's objects are
scenery.py's); a module of the build's: drawn, tiles.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
sys.path.insert(0, os.path.join(HERE, '..', 'native'))
import art  # noqa: E402

PEN = {'.': 0, 'W': 7, 'y': 8, 'K': 9, 'g': 10, 'R': 13, 'p': 14, 'N': 15}

# --- the fork's sign ------------------------------------------------------------------
BLOCK = 'signs fork -> 2740'           # (set 17)
LAYOUTS = range(0x94, 0x9A)             # (sizes 0-5)

# per size: the board's left half (its rows; the right its mirror, the middle
# column once if its width is odd; 'p' its lit top edge, the first of them
# the glint, white), its width, its left column and top row; the post (its
# middle columns, its first and last row: striped by rows, white first, in
# a black edge but at the far sizes, black and white alone)
SIZES = {
    0: ("""
        ..KKKKKKKKKKKKKK
        .Kpppppppppppppp
        KRRWWWWWWWWRRRRR
        KRRWWWWWWRRRRRRR
        KRRWWWWWWWWRRRRR
        KRRWWRRRRWWWWRRR
        KRRRRRRRRRRWWWWR
        KRRRRRRRRRRRRWWW
        KRRRRRRRRRRRRRWW
        KRRRRRRRRRRRRRWW
        KRRRRRRRRRRRRRWW
        KRRRRRRRRRRRRRWW
        KRRRRRRRRRRRRRWW
        .KRRRRRRRRRRRRWW
        ..KKKKKKKKKKKKKK
        """, 32, 0, 0, (29, 30), 15, 39),
    1: ("""
        ..KKKKKKKKKK
        .Kpppppppppp
        KRWWWWWWRRRR
        KRWWWWRRRRRR
        KRWWRWWWRRRR
        KRRRRRRWWWRR
        KRRRRRRRRWWW
        KRRRRRRRRRWW
        KRRRRRRRRRWW
        KRRRRRRRRRWW
        .KRRRRRRRRWW
        ..KKKKKKKKKK
        """, 24, 0, 0, (21, 22), 12, 31),
    2: ("""
        ..KKKKKK
        .Kpppppp
        KRWWWRRR
        KRWRWWRR
        KRRRRWWW
        KRRRRRWW
        .KRRRRWW
        ..KKKKKK
        """, 16, 0, 0, (13, 14), 8, 23),
    3: ("""
        .KKKKK
        KWWRRR
        KWRWRR
        KRRRWW
        KRRRRW
        .KKKKK
        """, 11, 5, 2, (14,), 8, 15),
    4: ("""
        .KKK
        KWRR
        KRRW
        .KKK
        """, 7, 1, 1, (6,), 5, 7),
    5: ("""
        .KK
        KWR
        .KK
        """, 5, 3, 0, (6,), 3, 4),
}


def board(half, width):
    """A board's rows from its left half (mirrored), the glint at the
    left of its lit edge."""
    rows = [l.strip() for l in half.split('\n') if l.strip()]
    assert all(len(r) == (width + 1) // 2 for r in rows), width
    rows = [r + r[:width // 2][::-1] for r in rows]
    return [r.replace('p', 'W', 1) for r in rows]


class Size:
    """A layout ($94 + size): its rows and columns of sprites, its cells'
    tiles ({(row, column): tile}), its canvas (columns * 8 by rows * 8),
    its foot's row (-dy / 2 - 1) and x (-dx)."""

    def __init__(self, rom, size):
        self.size = size
        self.rows, self.cols, dy, dx, tiles = art.car_layout(rom, LAYOUTS[0] + size)
        self.w, self.h = 8 * self.cols, 8 * self.rows
        self.foot, self.x = -dy // 2 - 1, -dx
        self.cells = {(i // self.cols, i % self.cols): t for i, t in enumerate(tiles) if not t & 1}


def drawn(rom):
    """The six sizes: [(Size, its pixels: rows of pens)], nothing outside
    a cell, the post on the foot's row, at the object's x."""
    out = []
    for size, (half, width, x0, y0, posts, p0, p1) in SIZES.items():
        s = Size(rom, size)
        px = [[0] * s.w for _ in range(s.h)]
        for j, r in enumerate(board(half, width)):
            for i, ch in enumerate(r):
                px[y0 + j][x0 + i] = PEN[ch]
        for y in range(p0, p1 + 1):
            on = (y - p0) % 2 == 0
            for x in posts:
                px[y][x] = PEN['W' if on else ('R' if len(posts) == 2 else 'K')]
            if len(posts) == 2:
                px[y][posts[0] - 1] = px[y][posts[-1] + 1] = PEN['K']
        assert p1 == s.foot and s.x - 2 <= posts[-1] < s.x, f'size {size}: its post not on its foot'
        out_of = [(x, y) for y in range(s.h) for x in range(s.w)
                  if px[y][x] and (y // 8, x // 8) not in s.cells]
        assert not out_of, f'size {size}: drawn outside its cells at {out_of[0]}'
        out.append((s, px))
    return out


def first_tile(block):
    return (int(block.split()[-1], 16) - 0x2000) // 32


def fork_tiles(rom):
    """{tile: its 4 rows of 8 pens}: the block's tiles (a tile two sizes
    share drawn alike; the block's tiles no size shows blank)."""
    first = first_tile(BLOCK)
    n = len(art.block_tiles(art.manifest()['scenery'], BLOCK))
    out = {}
    for s, px in drawn(rom):
        for (r, c), t in s.cells.items():
            for half in range(2):
                rows = [px[8 * r + 4 * half + y][8 * c:8 * c + 8] for y in range(4)]
                assert out.get(t + half, rows) == rows, f'tile {t + half:02X} drawn two ways'
                out[t + half] = rows
    for t in range(first, first + n):
        out.setdefault(t, [[0] * 8 for _ in range(4)])
    assert sorted(out) == list(range(first, first + n)), 'a size\'s tile outside the block'
    return out


# --- the start's lights ----------------------------------------------------------------
LIGHTS_BLOCK = 'start set -> 2FC0'    # (the start's set: the flow's unpack)
LIGHTS_TILES = range(0x7E, 0x93)        # (its first 21, $17E-$192; the waver's after them)
HEAD = """
    .KKKKKKKKKKKKKK.
    KggggggggggggggK
    KKKKKKKKKKKKKKKK
    KKKKK111111KKKKK
    KKKKK111111KKKKK
    KKKKK111111KKKKK
    KKKKKKKKKKKKKKKK
    KKKKK222222KKKKK
    KKKKK222222KKKKK
    KKKKK222222KKKKK
    KKKKKKKKKKKKKKKK
    KKKKK333333KKKKK
    KKKKK333333KKKKK
    KKKKK333333KKKKK
    KKKKKKKKKKKKKKKK
    .KKKKKKKKKKKKKK.
    """
# a lamp's 6 x 3, a round lens ('.' its corners, the head's black): off grey,
# a white glint at its top left, lit its colour, its top its lighter pen with
# a white glint in the middle (the lights' tiles shown flipped: the top
# lamp's top rows and the bottom one's lower ones must be symmetric)
LAMP = {'off': ['.Wggg.', 'gggggg', '.gggg.'], 'red': ['.pWWp.', 'RRRRRR', '.RRRR.'],
        'green': ['.yWWy.', 'NNNNNN', '.NNNN.']}
LIGHTS = (('off', 'off', 'off'), ('red', 'off', 'off'), ('off', 'red', 'off'), ('off', 'off', 'green'))


def light(state):
    """A set of the lights: 16 rows of 16 pens (a lamp's '.' the head's black)."""
    rows = [l.strip() for l in HEAD.split('\n') if l.strip()]
    out = []
    for y, r in enumerate(rows):
        row = []
        for x, ch in enumerate(r):
            if ch in '123':
                top = min(j for j, q in enumerate(rows) if ch in q)
                c = LAMP[state[int(ch) - 1]][y - top][x - r.index(ch)]
                row.append(PEN['K' if c == '.' else c])
            else:
                row.append(PEN[ch])
        out.append(row)
    return out


def light_tiles(rom):
    """{tile: its 4 rows of 8 pens}: the lights' tiles, by the sets' words
    (texts.py's: 2 x 4 a set, a word's bit 9 flipped; the first set
    frozen.py lights0's, the start picture's own)."""
    import frozen
    import texts
    words = frozen.lights0() + texts.words(rom, 0x16D1, 24)
    out = {}
    for k, state in enumerate(LIGHTS):
        img = light(state)
        for i, w in enumerate(words[8 * k:8 * k + 8]):
            r, c = divmod(i, 2)
            rows = [img[4 * r + y][8 * c:8 * c + 8] for y in range(4)]
            if w & 0x200:
                rows = [row[::-1] for row in rows]
            t = (w & 0x1FF) - 0x100
            assert t in LIGHTS_TILES, f'the lights\' word {w:04X}'
            assert out.get(t, rows) == rows, f'the lights\' tile {t:02X} drawn two ways'
            out[t] = rows
    return out


def tiles(rom):
    """[(block, {tile: its 4 rows of 8 pens})]: what this draws."""
    return [(BLOCK, fork_tiles(rom)), (LIGHTS_BLOCK, light_tiles(rom))]
