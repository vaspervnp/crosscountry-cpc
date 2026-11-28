"""The ranking's picture (tools/native/screens.py): an honours board, plum
velvet between chequered flags' edges, HALL OF FAME in gold on a red
ribbon, each of the table's 7 lines a black plaque in a gold frame (medals
for the first three, gold numbers for the rest), a cup over the name's
plate.  Drawn for the CPC: Mode 0, 160 x 192 (24 rows of 8 lines, 32 cells
of 5 pixels), a pixel twice as wide as tall.

The cells the game writes (screens.py RANK_CELLS: the table's lines, the
alphabet's) are black in the picture: the game draws them, its words through
this board's own letters (cells(): the table's gold, the alphabet's on a gold
rail, its letter lit white over a red marker), the route icon a sprite (a
parchment card, the stages' dashes, the route's red), in the plaques' cells
18-19.
 The ranking's page as the game loads it (bank13(): its 768 words, then the
alphabet's 58, as bank 13 $0000-$0673, which rk_start puts at $D400 in the
logic's RAM; gfx.py's rank_c5.bin): ours. image(): the page before the game
writes its cells, a blank word in every cell (BLANK: the screen draws only
the cells the game writes, screen.asm's sync; its two bytes apart, so that a
byte copied out of its place shows, flow_diff.py's rub-out mutants);
letters(): the alphabet's words by a rule, the letter's table code c
(TABLE_TILES: the code the table, the cursor and hiscores.txt use): its top
$0900 | $40 + c, its bottom $0900 | $80 + c (the high byte the game's, the
cursor writing #01 or #09 into it; each tile a letter's own).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sprites'))
import screens  # noqa: E402

W, H = 160, 192
INKS = [0, 4, 3, 6, 16, 24, 15, 25, 12, 13, 26, 2, 20, 8, 5, 1]
BORDER = 0
(BLACK, PLUM, MAROON, RED, PINK, YELLOW, ORANGE, CREAM, OLIVE, GREY, WHITE,
 BLUE, CYAN, MAGENTA, VIOLET, NAVY) = range(16)       # (cyan, magenta, navy spare)
LINES = tuple(range(6, 19, 2))      # the table's rows

# HALL OF FAME's letters: 8 x 12, stems 2 pixels, bars 2 lines
BIG = {
    'A': ['..####..', '.######.', '###..###', '##....##', '##....##', '########', '########',
          '##....##', '##....##', '##....##', '##....##', '##....##'],
    'E': ['########', '########', '##......', '##......', '##......', '######..', '######..',
          '##......', '##......', '##......', '########', '########'],
    'F': ['########', '########', '##......', '##......', '##......', '######..', '######..',
          '##......', '##......', '##......', '##......', '##......'],
    'H': ['##....##'] * 5 + ['########'] * 2 + ['##....##'] * 5,
    'L': ['##......'] * 10 + ['########'] * 2,
    'M': ['##.....##', '###...###', '####.####', '##.###.##', '##..#..##', '##.....##',
          '##.....##', '##.....##', '##.....##', '##.....##', '##.....##', '##.....##'],
    'O': ['.######.', '########'] + ['##....##'] * 8 + ['########', '.######.'],
    ' ': ['....'] * 12,
}
# the headers' and the numbers' letters: 7 lines, stems 1 pixel
SMALL = {
    'A': ['.##.', '#..#', '#..#', '####', '#..#', '#..#', '#..#'],
    'C': ['.###', '#...', '#...', '#...', '#...', '#...', '.###'],
    'D': ['###.', '#..#', '#..#', '#..#', '#..#', '#..#', '###.'],
    'E': ['####', '#...', '#...', '###.', '#...', '#...', '####'],
    'M': ['#...#', '##.##', '#.#.#', '#.#.#', '#...#', '#...#', '#...#'],
    'N': ['#..#', '##.#', '##.#', '#.##', '#.##', '#..#', '#..#'],
    'O': ['.##.', '#..#', '#..#', '#..#', '#..#', '#..#', '.##.'],
    'R': ['###.', '#..#', '#..#', '###.', '#.#.', '#..#', '#..#'],
    'S': ['.###', '#...', '#...', '.##.', '...#', '...#', '###.'],
    'T': ['###', '.#.', '.#.', '.#.', '.#.', '.#.', '.#.'],
    'U': ['#..#', '#..#', '#..#', '#..#', '#..#', '#..#', '.##.'],
    '4': ['..#.', '.##.', '#.#.', '#.#.', '####', '..#.', '..#.'],
    '5': ['####', '#...', '###.', '...#', '...#', '#..#', '.##.'],
    '6': ['.##.', '#...', '#...', '###.', '#..#', '#..#', '.##.'],
    '7': ['####', '...#', '..#.', '..#.', '.#..', '.#..', '.#..'],
}
TINY = {'1': ['.#.', '##.', '.#.', '.#.', '###'], '2': ['##.', '..#', '.#.', '#..', '###'],
        '3': ['###', '..#', '.##', '..#', '###']}       # (on the medals)
MEDAL = ['..###..', '.#####.', '#######', '#######', '#######', '#######', '.#####.', '..###..']
CUP = ['.##########.', '#.########.#', '#.########.#', '#.########.#', '.#.######.#.',
       '..#.####.#..', '....####....', '.....##.....', '.....##.....', '....####....',
       '...######...', '..########..', '..########..']
STAR = ['..#..', '.###.', '#####', '.###.', '.#.#.']


class Pic:
    def __init__(self, fill=0):
        self.px = [[fill] * W for _ in range(H)]

    def put(self, x, y, p):
        if 0 <= x < W and 0 <= y < H:
            self.px[y][x] = p

    def rect(self, x0, y0, x1, y1, p):
        """(bounds inclusive)"""
        for y in range(max(0, y0), min(H, y1 + 1)):
            for x in range(max(0, x0), min(W, x1 + 1)):
                self.px[y][x] = p

    def paint(self, mask, p):
        """p: a pen, or (x, y) -> one."""
        for x, y in mask:
            self.put(x, y, p(x, y) if callable(p) else p)


def mask_of(rows, x0, y0):
    return {(x0 + dx, y0 + dy) for dy, row in enumerate(rows) for dx, c in enumerate(row) if c == '#'}


def text_mask(s, font, x0, y0, spacing=1):
    m, x = set(), x0
    for ch in s:
        m |= mask_of(font[ch], x, y0)
        x += len(font[ch][0]) + spacing
    return m


def text_width(s, font, spacing=1):
    return sum(len(font[ch][0]) for ch in s) + spacing * (len(s) - 1)


def edge(m):
    """The pixels beside the mask (not diagonally)."""
    return {(x + dx, y + dy) for x, y in m for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))} - m


def checks(pic, y0, a, b):
    """Two rows of a chequered flag's 2 x 3 squares from line y0."""
    for k in range(2):
        for x in range(0, W, 2):
            pic.rect(x, y0 + 3 * k, x + 1, y0 + 3 * k + 2, a if (x // 2 + k) % 2 == 0 else b)


def plaque(pic, x0, y0, x1, y1):
    """Black in a gold frame (1 pixel, 1 line)."""
    pic.rect(x0, y0, x1, y1, BLACK)
    pic.rect(x0, y0, x1, y0, YELLOW)
    pic.rect(x0, y1, x1, y1, ORANGE)
    pic.rect(x0, y0, x0, y1, YELLOW)
    pic.rect(x1, y0, x1, y1, ORANGE)
    pic.put(x0, y0, CREAM)


def picture():
    """192 rows of 160 pens, the game's cells black."""
    pic = Pic(PLUM)
    # the chequered edges and their gold rules
    checks(pic, 0, WHITE, BLACK)
    pic.rect(0, 6, W - 1, 6, YELLOW)
    pic.rect(0, 7, W - 1, 7, OLIVE)
    checks(pic, 186, BLACK, WHITE)
    pic.rect(0, 185, W - 1, 185, YELLOW)
    pic.rect(0, 184, W - 1, 184, OLIVE)
    # the velvet's buttons: a sparse diamond grid (none on the table's rows)
    for y in range(12, 184, 8):
        if y // 8 not in LINES:
            for x in range(W):
                if (x + (y // 8) * 4) % 8 == 0:
                    pic.put(x, y, VIOLET)
    # the ribbon: its swallowtail ends behind its band, folded under it
    by0, by1 = 9, 26
    for side in (0, 1):
        for y in range(by0 + 4, by1 + 5):
            for k in range(20):
                if not (k < 5 and abs(y - (by0 + by1 + 8) / 2) < 5 - k):
                    pic.put(2 + k if side == 0 else W - 3 - k, y, MAROON)
            if y > by1:
                for k in range(4):
                    if (k if side == 0 else 3 - k) <= y - by1 - 1:
                        pic.put((18 if side == 0 else W - 22) + k, y, BLACK)
    pic.rect(18, by0, W - 19, by1, RED)
    pic.rect(18, by0, W - 19, by0, PINK)
    pic.rect(18, by1, W - 19, by1, MAROON)
    # HALL OF FAME: gold (cream on its top line, yellow, orange below), a
    # maroon outline, a black shadow
    s, ty = 'HALL OF FAME', by0 + 3
    m = text_mask(s, BIG, (W - text_width(s, BIG)) // 2, ty)
    pic.paint(edge(m), MAROON)
    pic.paint({(x + 1, y + 1) for x, y in m} - m, BLACK)
    pic.paint(m, lambda x, y: CREAM if y == ty else YELLOW if y < ty + 7 else ORANGE)
    # the headers, gold, over the columns the game fills (the score 3-10,
    # the name 13-15, the icon 18-19, the time 23-29)
    for word, cx in (('SCORE', 37), ('NAME', 71), ('ROUTE', 99), ('RECORD', 133)):
        m = text_mask(word, SMALL, cx - text_width(word, SMALL) // 2, 32)
        pic.paint({(x + 1, y + 1) for x, y in m} - m, BLACK)
        pic.paint(m, YELLOW)
    # the plaques: the table's lines, the name's
    for r in LINES:
        plaque(pic, 9, r * 8 - 1, 155, r * 8 + 8)
    plaque(pic, 9, 167, 155, 184)
    pic.rect(9, 184, 155, 184, ORANGE)
    # the ranks: medals on ribbons for the first three, gold numbers then
    metals = ((CREAM, YELLOW, ORANGE), (WHITE, GREY, GREY), (YELLOW, ORANGE, MAROON))
    straps = (RED, BLUE, RED)
    for k, r in enumerate(LINES):
        y = r * 8
        if k < 3:
            hi, mid, lo = metals[k]
            for yy in range(y - 5, y):
                pic.put(2, yy, straps[k])
                pic.put(3, yy, WHITE)
                pic.put(4, yy, straps[k])
            mm = mask_of(MEDAL, 0, y)
            for (x, yy) in mm:
                if (x + 1, yy) not in mm or (x, yy + 1) not in mm:
                    pic.put(x, yy, lo)
                elif (x - 1, yy) not in mm or (x, yy - 1) not in mm:
                    pic.put(x, yy, hi)
                else:
                    pic.put(x, yy, mid)
            pic.paint(mask_of(TINY[str(k + 1)], 2, y + 2), BLACK)
        else:
            m = mask_of(SMALL[str(k + 1)], 2, y)
            pic.paint({(a + 1, b + 1) for a, b in m} - m, ORANGE)
            pic.paint(m, YELLOW)
    # the cup between the last plaque and the name's, stars either side
    tx = (W - len(CUP[0])) // 2
    m = mask_of(CUP, tx, 153)
    pic.paint({(x + 1, y + 1) for x, y in m} - m, BLACK)
    pic.paint(m, lambda x, y: CREAM if x <= tx + 3 and y < 158 else YELLOW if x <= tx + 7 else ORANGE)
    for sx in (54, 64, 95, 105):
        pic.paint(mask_of(STAR, sx - 2, 157), YELLOW)
        pic.put(sx, 158, CREAM)
    for i in screens.RANK_CELLS:        # the game's cells
        r, c = divmod(i, 32)
        pic.rect(c * 5, r * 8, c * 5 + 4, r * 8 + 7, BLACK)
    return pic.px


# --- the game's cells: the board's own letters, the route icons ---------------------
# (screens.py rank_screen: per key, the word's tile, its image, 8 rows of 5 pens
# through the pen map's first half, palette 0, or its second, palette 1; the
# sprites' 16 rows through the second, pen 0 none)
#
# the table's letters ($100-$129, the logic's order; palette 0): the headers' (SMALL:
# the board's numbers 4-7 as they are), gold on the plaques' black: its top line
# cream, then yellow, its lower lines orange, as HALL OF FAME; 7 lines, 4 pixels
# wide (M, W 5)
TABLE = {
    '0': ['.##.', '#..#', '#..#', '#..#', '#..#', '#..#', '.##.'],
    '1': ['.#..', '##..', '.#..', '.#..', '.#..', '.#..', '###.'],
    '2': ['.##.', '#..#', '...#', '..#.', '.#..', '#...', '####'],
    '3': ['###.', '...#', '...#', '.##.', '...#', '...#', '###.'],
    '4': SMALL['4'],
    '5': SMALL['5'],
    '6': SMALL['6'],
    '7': SMALL['7'],
    '8': ['.##.', '#..#', '#..#', '.##.', '#..#', '#..#', '.##.'],
    '9': ['.##.', '#..#', '#..#', '.###', '...#', '...#', '.##.'],
    'A': ['.##.', '#..#', '#..#', '####', '#..#', '#..#', '#..#'],
    'B': ['###.', '#..#', '#..#', '###.', '#..#', '#..#', '###.'],
    'C': ['.###', '#...', '#...', '#...', '#...', '#...', '.###'],
    'D': ['###.', '#..#', '#..#', '#..#', '#..#', '#..#', '###.'],
    'E': ['####', '#...', '#...', '###.', '#...', '#...', '####'],
    'F': ['####', '#...', '#...', '###.', '#...', '#...', '#...'],
    'G': ['.###', '#...', '#...', '#.##', '#..#', '#..#', '.###'],
    'H': ['#..#', '#..#', '#..#', '####', '#..#', '#..#', '#..#'],
    'I': ['###', '.#.', '.#.', '.#.', '.#.', '.#.', '###'],
    'J': ['..##', '...#', '...#', '...#', '...#', '#..#', '.##.'],
    'K': ['#..#', '#..#', '#.#.', '##..', '#.#.', '#..#', '#..#'],
    'L': ['#...', '#...', '#...', '#...', '#...', '#...', '####'],
    'M': ['#...#', '##.##', '#.#.#', '#.#.#', '#...#', '#...#', '#...#'],
    'N': ['#..#', '##.#', '##.#', '#.##', '#.##', '#..#', '#..#'],
    'O': ['.##.', '#..#', '#..#', '#..#', '#..#', '#..#', '.##.'],
    'P': ['###.', '#..#', '#..#', '###.', '#...', '#...', '#...'],
    'Q': ['.##.', '#..#', '#..#', '#..#', '#..#', '#.#.', '.#.#'],
    'R': ['###.', '#..#', '#..#', '###.', '#.#.', '#..#', '#..#'],
    'S': ['.###', '#...', '#...', '.##.', '...#', '...#', '###.'],
    'T': ['###', '.#.', '.#.', '.#.', '.#.', '.#.', '.#.'],
    'U': ['#..#', '#..#', '#..#', '#..#', '#..#', '#..#', '.##.'],
    'V': ['#.#', '#.#', '#.#', '#.#', '#.#', '.#.', '.#.'],
    'W': ['#...#', '#...#', '#...#', '#.#.#', '#.#.#', '##.##', '#...#'],
    'X': ['#..#', '#..#', '.##.', '.##.', '.##.', '#..#', '#..#'],
    'Y': ['#.#', '#.#', '#.#', '.#.', '.#.', '.#.', '.#.'],
    'Z': ['####', '...#', '..#.', '.#..', '.#..', '#...', '####'],
    '.': ['.', '.', '.', '.', '.', '#', '#'],
    '<': ['....', '.#..', '#...', '####', '#...', '.#..', '....'],     # (rub out)
    '/': ['###..', '#....', '##...', '###..', '..##.', '..#.#', '..##.'],    # (END: E over D)
    "'": ['..#', '..#', '.#.'],
    '"': ['.#.#', '.#.#', '#.#.'],
}
TABLE_TILES = ' 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.</\'"'    # $100 on (the logic's order)
TABLE_X = {'.': 1}                      # (a glyph's left pixel: 0 else)
# the alphabet (letters(), as the flow puts them at $D400's rows 21-22,
# cols 2-30: per letter its two cells' words, the top's then the bottom's;
# each its own tiles, a tile drawn one way: asserted): 9 lines from line 1
# of the top cell, the last two in the bottom cell, gold as the table's; a
# gold rail along the bottom cell's lines 4-5.  Lit (palette 0, its cells'
# words as the game writes them): the letter white, pink below, a red
# marker over the rail
ALPHABET = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ.</'
ALPHA = {
    'A': ['.##.', '#..#', '#..#', '#..#', '####', '#..#', '#..#', '#..#', '#..#'],
    'B': ['###.', '#..#', '#..#', '#..#', '###.', '#..#', '#..#', '#..#', '###.'],
    'C': ['.##.', '#..#', '#...', '#...', '#...', '#...', '#...', '#..#', '.##.'],
    'D': ['###.', '#..#', '#..#', '#..#', '#..#', '#..#', '#..#', '#..#', '###.'],
    'E': ['####', '#...', '#...', '#...', '###.', '#...', '#...', '#...', '####'],
    'F': ['####', '#...', '#...', '#...', '###.', '#...', '#...', '#...', '#...'],
    'G': ['.##.', '#..#', '#...', '#...', '#.##', '#..#', '#..#', '#..#', '.###'],
    'H': ['#..#', '#..#', '#..#', '#..#', '####', '#..#', '#..#', '#..#', '#..#'],
    'I': ['###', '.#.', '.#.', '.#.', '.#.', '.#.', '.#.', '.#.', '###'],
    'J': ['..##', '...#', '...#', '...#', '...#', '...#', '#..#', '#..#', '.##.'],
    'K': ['#..#', '#..#', '#.#.', '#.#.', '##..', '#.#.', '#.#.', '#..#', '#..#'],
    'L': ['#...', '#...', '#...', '#...', '#...', '#...', '#...', '#...', '####'],
    'M': ['#...#', '##.##', '#.#.#', '#.#.#', '#...#', '#...#', '#...#', '#...#', '#...#'],
    'N': ['#..#', '##.#', '##.#', '#.##', '#.##', '#..#', '#..#', '#..#', '#..#'],
    'O': ['.##.', '#..#', '#..#', '#..#', '#..#', '#..#', '#..#', '#..#', '.##.'],
    'P': ['###.', '#..#', '#..#', '#..#', '###.', '#...', '#...', '#...', '#...'],
    'Q': ['.##.', '#..#', '#..#', '#..#', '#..#', '#..#', '#.##', '#..#', '.##.'],
    'R': ['###.', '#..#', '#..#', '#..#', '###.', '#.#.', '#..#', '#..#', '#..#'],
    'S': ['.###', '#...', '#...', '#...', '.##.', '...#', '...#', '...#', '###.'],
    'T': ['###', '.#.', '.#.', '.#.', '.#.', '.#.', '.#.', '.#.', '.#.'],
    'U': ['#..#', '#..#', '#..#', '#..#', '#..#', '#..#', '#..#', '#..#', '.##.'],
    'V': ['#.#', '#.#', '#.#', '#.#', '#.#', '#.#', '#.#', '.#.', '.#.'],
    'W': ['#...#', '#...#', '#...#', '#...#', '#.#.#', '#.#.#', '#.#.#', '##.##', '#...#'],
    'X': ['#.#', '#.#', '#.#', '.#.', '.#.', '.#.', '#.#', '#.#', '#.#'],
    'Y': ['#.#', '#.#', '#.#', '#.#', '.#.', '.#.', '.#.', '.#.', '.#.'],
    'Z': ['####', '...#', '...#', '..#.', '.#..', '.#..', '#...', '#...', '####'],
    '.': ['.', '.', '.', '.', '.', '.', '.', '#', '#'],
    '<': ['....', '....', '.#..', '#...', '####', '#...', '.#..', '....', '....'],
    '/': ['###.', '#...', '##..', '###.', '....', '###.', '#..#', '#..#', '###.'],
}
ALPHA_X = {'.': 1, 'X': 1}
ALPHA_TOP = 1                           # (its first line in the top cell)
RAIL = (12, 13)                         # (the rail's lines of 16: yellow, orange)
MARK = (10, 11)                         # (the lit marker's, over the rail)
LETTERS_AT = 0x600                      # bank13()'s letters, after the image
BLANK = 0x00FF                          # image()'s word in every cell (its two bytes apart)


def image():
    """The ranking's page before the game writes its cells: 24 x 32 words."""
    return [BLANK] * (24 * 32)


def letters():
    """The alphabet's 58 words: the 29 letters' tops, then their bottoms."""
    codes = [TABLE_TILES.index(ch) for ch in ALPHABET]
    return [0x0900 | 0x40 + c for c in codes] + [0x0900 | 0x80 + c for c in codes]


def bank13():
    """The page and the alphabet as bank 13 $0000-$0673 holds them (bytes)."""
    out = b''.join(w.to_bytes(2, 'little') for w in image() + letters())
    assert len(out) == LETTERS_AT + 4 * len(ALPHABET)
    return out


def table_glyph(ch):
    """A table letter's cell: 8 rows of 5 pens (gold by its rows)."""
    img = [[BLACK] * 5 for _ in range(8)]
    x0 = TABLE_X.get(ch, 0)
    for y, r in enumerate(TABLE[ch]):
        for x, c in enumerate(r):
            if c == '#':
                img[y][x0 + x] = CREAM if y == 0 else YELLOW if y < 4 else ORANGE
    return img


# the alphabet's pens: per its own pen, palette 0's (lit) and 1's (as it shows)
# pen; the plate's black stays black, the rail gold
ALPHA_LIT = {'hi': WHITE, 'mid': WHITE, 'lo': PINK, 'mark': RED, 'rail': YELLOW, 'rail_lo': ORANGE}
ALPHA_OFF = {'hi': CREAM, 'mid': YELLOW, 'lo': ORANGE, 'mark': BLACK, 'rail': YELLOW, 'rail_lo': ORANGE}
ALPHA_PEN = {'hi': 1, 'mid': 2, 'lo': 3, 'mark': 9, 'rail': 5, 'rail_lo': 6}


def alpha_glyph(ch):
    """A letter of the alphabet: 16 rows of 5 of its pens (ALPHA_PEN; 0 the
    plate), its top cell's 8 then its bottom's."""
    img = [[0] * 5 for _ in range(16)]
    x0 = ALPHA_X.get(ch, 0)
    for y, r in enumerate(ALPHA[ch]):
        for x, c in enumerate(r):
            if c == '#':
                img[ALPHA_TOP + y][x0 + x] = ALPHA_PEN['hi' if y == 0 else 'mid' if y < 5 else 'lo']
    for x in range(5):
        img[RAIL[0]][x] = ALPHA_PEN['rail']
        img[RAIL[1]][x] = ALPHA_PEN['rail_lo']
    for y, row in zip(MARK, ('.##..', '####.')):
        for x, c in enumerate(row):
            if c == '#':
                img[y][x] = ALPHA_PEN['mark']
    return img


# the route icons (rk_route_icon: a table line's route byte, the layout of its two
# sprites, $9E-$BC: the stages reached and the way, routes()): a card of the
# atlas's parchment (atlas.py) with the stages' five columns, each its stages'
# dashes (1-5, a dash 2 pixels, 2 lines apart), the route's red, the others
# dark gold, a goal reached a chequered flag; 10 x 11 at the sprites' lines
# 5-15, the left sprite its pixels 0-4, the right 5-9 (a sprite two routes
# share drawn alike: asserted)
ROUTES = range(0x9E, 0xBD)
ICON_TOP = 5
ICON_PEN = {'card': 10, 'road': 11, 'route': 12, 'black': 13, 'white': 14}
ICON_INK = {'card': CREAM, 'road': OLIVE, 'route': RED, 'black': BLACK, 'white': WHITE}


def routes():
    """The route nodes' stages' places (0 the top), $9E on: by the stages
    reached, then the places from the last stage's back (the logic's order)."""
    out = []
    for depth in range(5):
        paths = [[sum(t >> (depth - 1 - k) & 1 for k in range(j)) for j in range(depth + 1)]
                 for t in range(2 ** depth)]
        out += sorted(paths, key=lambda r: r[::-1])
    return out


def icon(n):
    """Route node n's icon: 11 rows of 10 of its pens (0 clear)."""
    pen = ICON_PEN
    img = [[pen['card']] * 10 for _ in range(11)]
    for x, y in ((0, 0), (9, 0), (0, 10), (9, 10)):
        img[y][x] = 0
    route = routes()[n]
    for j in range(5):
        for p in range(j + 1):
            y = 5 - j + 2 * p
            on = j < len(route) and route[j] == p
            for x in (2 * j, 2 * j + 1):
                img[y][x] = pen['route'] if on else pen['road']
    if len(route) == 5:                         # a goal: its chequered flag
        y = 5 - 4 + 2 * route[4]
        img[y - 1][8], img[y - 1][9] = pen['white'], pen['black']
        img[y][8], img[y][9] = pen['black'], pen['white']
    return img


def icons(rom):
    """{top tile: 16 rows of 5 pens}: the route icons' sprites."""
    import art
    out = {}
    for c in ROUTES:
        rows, cols, _, _, tiles = art.car_layout(rom, c)
        assert (rows, cols) == (1, 2), hex(c)
        img = [[0] * 10 for _ in range(ICON_TOP)] + icon(c - ROUTES[0])
        for k, t in enumerate(tiles):
            half = [row[5 * k:5 * k + 5] for row in img]
            assert out.get(t, half) == half, f'route icon sprite {t:02X} drawn two ways'
            out[t] = half
    return out


def cells(rom):
    """The game's cells and sprites (screens.py rank_screen): {tile: its
    image, 8 rows of 5 pens} for the table's letters and the alphabet's,
    the pen map (32: palette 0's pens, then 1's), {top tile: its image}."""
    keys = {0x100 + k: table_glyph(ch) for k, ch in enumerate(TABLE_TILES) if ch != ' '}
    keys[0x100] = [[BLACK] * 5 for _ in range(8)]
    n = len(ALPHABET)
    words = letters()
    for k, ch in enumerate(ALPHABET):
        img = alpha_glyph(ch)
        for w, half in ((words[k], img[:8]), (words[n + k], img[8:])):
            assert w >> 8 & 7 == 1, f'the alphabet\'s word {w:03X}'
            assert keys.get(w & 0x1FF, half) == half, f'the alphabet\'s tile {w & 0x1FF:03X} drawn two ways'
            keys[w & 0x1FF] = half
    penmap = [None] * 32

    def put(i, ink):
        assert penmap[i] in (None, ink), f'pen {i}: two inks'
        penmap[i] = ink
    for k in range(0x100, 0x100 + len(TABLE_TILES)):
        for row in keys[k]:
            for p in row:
                put(p, p)                       # (the table's: the picture's pens)
    for name, p in ALPHA_PEN.items():
        put(p, ALPHA_LIT[name])
        put(16 + p, ALPHA_OFF[name])
    for name, p in ICON_PEN.items():
        put(16 + p, ICON_INK[name])
    put(16, BLACK)
    return keys, [BLACK if p is None else p for p in penmap], icons(rom)
