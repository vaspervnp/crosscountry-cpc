#!/usr/bin/env python3
"""The start line's people (CROSS COUNTRY: design C, "Toy box"): chibi
figures, big round heads on small bodies, black edged, flat fills, drawn
for the CPC at the start picture's half vertical resolution (a pixel 1 x 2:
each twice as tall as wide on the screen).

  the waver   the flag waver (img_crowd, v_slot0_frame 0-10: art/crowd.aseprite by
              place, art/crowd.json its frames' table; tools/native/gfx.py
              crowd(), crowd_frames()): the start picture's 4 x 5 cells at
              x 8-39 of line pairs 26-45, a frame 32 x 20, its cells row by
              row.  A lady in a red polka-dot dress, a white collar and a
              wide white sun hat with a red band, waving a chequered flag:
              frame 0 at rest, the flag held down (the countdown's first
              half; frame 5 the same), 7 up (its second half), 1-10 at the
              green in turn (up left, right, low left, up left, up right,
              up, low right, right, straight up).  Behind her the road's
              edge (the sand above its slant, the road's grey, its dashes): every pixel drawn.  The
              frames' cells are told apart (a cell two frames share one
              tile): the pool in the sheet's first places, the table in
              crowd.json.
  the crowd   the spectators (art/start.aseprite: x 0-127 of line pairs
              22-45, the start picture's own 25 cells it draws, each over
              one of the picture's background cells: tools/native/
              start.py): at the left edge a lady in green under a striped
              parasol; at the right a granny in cyan, a grandpa in a red
              boater, a boy with pink candy floss and a balloon seller,
              his balloons rising into the cell above.

The race's sprite pens: 7 white, 8 pastel yellow (the sand), 9 black, 10
grey (the road), 11 bright cyan, 12 orange, 13 bright red, 14 pink (the
skin), 15 bright green; every cell opaque (the picture's).

  write  draws them into art/crowd.aseprite (the pool; its other places
         blank), art/crowd.json and art/start.aseprite
  check  where the art is not this drawing
  png    a picture: the waver's 11 frames, the spectators, the start
         picture's people together (4 x 8 a pixel, as the game shows them)

Usage: crowd.py write|check
       crowd.py png out.png
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
import art  # noqa: E402

PEN = {'W': 7, 'y': 8, 'K': 9, 'g': 10, 'C': 11, 'O': 12, 'R': 13, 'p': 14, 'N': 15}
CROWD = os.path.join(art.ART, 'crowd.aseprite')
CROWD_JSON = os.path.join(art.ART, 'crowd.json')
START = os.path.join(art.ART, 'start.aseprite')
FRAMES = 11
FW, FH = 32, 20                 # (a frame: its cells 4 x 5, row by row)
FX, FP = 8, 26                  # (its place: x, line pair)
SW, SH, SP = 128, 24, 22        # (start.aseprite: x 0-127 from line pair 22)


def ground(x, pair):
    """The start picture's ground at x, a line pair (26 on): the sand above
    the road's edges (the left's and the right's slants), the road's grey."""
    if pair < 26:
        return 'y'
    left = 30 - 4 * (pair - 26)
    right = 98 + 4 * (pair - 26)
    return 'y' if x < left or x >= right else 'g'


# the road's marks behind the waver: (x, line pair, run)
MARKS = ((25, 28, 3), (8, 33, 2), (39, 36, 1), (31, 42, 3), (30, 43, 3), (28, 44, 4), (27, 45, 4))


def backdrop(x0, p0, w, h):
    """The ground (and the marks) under a w x h picture at x0, line pair p0."""
    g = [[ground(x0 + x, p0 + y) for x in range(w)] for y in range(h)]
    for x, p, n in MARKS:
        for i in range(n):
            if 0 <= x + i - x0 < w and 0 <= p - p0 < h:
                g[p - p0][x + i - x0] = 'W'
    return g


def over(g, rows, x0=0, y0=0):
    """rows (letters, '.' none) over g at x0, y0."""
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch != '.' and 0 <= y0 + j < len(g) and 0 <= x0 + i < len(g[0]):
                g[y0 + j][x0 + i] = ch
    return g


# --- the waver -------------------------------------------------------------------------
# her, without the arm that holds the flag (frame's x 0-31, rows 0-19)
LADY = [
    '................................',
    '.........KKKKKK.................',
    '........KWWWWWWK................',
    '.......KRRRRRRRRK...............',
    '...KKKKWWWWWWWWWWKKKK...........',
    '...KWWWWWWWWWWWWWWWWK...........',
    '....KKKppppppppppKKK............',
    '......KppKppppKppK..............',
    '......KpRppppppRpK..............',
    '.......KppppppppK...............',
    '.......KRWWWWWWRK...............',
    '....KpKRRWRRRRWRRK..............',
    '....KpKRRRRRRRRRRK..............',
    '....KpKRWRRRWRRRWRK.............',
    '.....pKRRRRRRRRRRRRK............',
    '....KRRRWRRRRWRRRRRK............',
    '....KKKKKKKKKKKKKKKK............',
    '........KppKKppK................',
    '........KppKKppK................',
    '........KRRKKRRK................',
]

FLAG = ('KKWWKK', 'WWKKWW', 'KKWWKK')            # (its squares 2 x 1: square on the screen)

# per frame: her other arm and the flag ([(x, y, rows)] over her)
ARMS = {        # (x, y, rows[, 'behind': drawn before her])
    'down': [(17, 11, ['Kp', 'Kp.', '.KpK', '..pK', '...K']),
             (20, 13, FLAG)],
    'up': [(17, 6, ['..Kp', '..Kp', '..Kp', '.Kp.', 'Kp..']),
           (19, 1, ['K', 'K', 'K', 'K', 'K']), (20, 1, FLAG)],
    'up right': [(17, 6, ['...Kp', '..Kp.', '..Kp.', '.Kp..', 'Kp...']),
                 (22, 2, ['K', 'K', 'K', 'K']), (23, 0, ['K', 'K']), (24, 0, FLAG)],
    'right high': [(17, 8, ['...Kpp', '..Kp..', '.Kp...', 'Kp....']),
                   (23, 4, ['K', 'K', 'K', 'K']), (24, 3, FLAG)],
    'right': [(17, 10, ['KKKK', 'Kppp', 'KKKK']),
              (21, 7, ['K', 'K', 'K', 'K', 'K']), (22, 6, FLAG)],
    'right low': [(17, 11, ['Kp..', 'KKp.', '..Kp', '...p']),
                  (21, 12, ['.K', 'K.']), (22, 12, FLAG)],
    'up left': [(8, 0, ['.KKKKKKKKKK', '...........KK', '.............KK', '...............KK'], 'behind'),
                (2, 0, FLAG, 'behind'),
                (17, 4, ['..Kp', '..Kp', '..Kp', '..Kp', '.Kp.', '.Kp.', 'Kp..'])],
    'low left': [(9, 11, ['KKKKKKKKK', 'pppppppKK', 'KKKKKKKK.']),
                 (8, 12, ['K', 'K']), (2, 12, FLAG)],
    'straight up': [(17, 4, ['..Kp', '..Kp', '..Kp', '..Kp', '.Kp.', '.Kp.', 'Kp..']),
                    (19, 0, ['K', 'K', 'K', 'K']), (13, 0, FLAG, 'behind')],
}
POSES = ('down', 'up left', 'right high', 'low left', 'up left', 'down', 'up right', 'up', 'right low',
         'right', 'straight up')                # (v_slot0_frame 0-10)


def frame(f):
    """Frame f: FH rows of FW letters."""
    g = backdrop(FX, FP, FW, FH)
    for x, y, rows, *behind in ARMS[POSES[f]]:
        if behind:
            over(g, rows, x, y)
    over(g, LADY)
    for x, y, rows, *behind in ARMS[POSES[f]]:
        if not behind:
            over(g, rows, x, y)
    return g


def pool():
    """(the pool: tiles, 4 rows of 8 pens each; the table: per frame its
    20 tiles' numbers), a tile two cells share once."""
    tiles, table = [], []
    for f in range(FRAMES):
        g = frame(f)
        row = []
        for k in range(20):
            cy, cx = divmod(k, 4)
            t = tuple(tuple(PEN[c] for c in g[4 * cy + r][8 * cx:8 * cx + 8]) for r in range(4))
            if t not in tiles:
                tiles.append(t)
            row.append(tiles.index(t))
        table.append(row)
    return tiles, table


# --- the spectators --------------------------------------------------------------------
# the left edge (x 0-7, line pairs 22-45): a lady in green, her parasol
LEFT = [
    'KKKKKKKK',
    'WRRWWRRK',
    'RRWWRRWK',
    'KKKKKKKK',
    '......K.',
    '......K.',
    '......K.',
    '.KKKKKK.',
    'KKKKKKKK',
    'KpppppKK',
    'KpKppKpK',
    'KRppppRK',
    '.KKppKK.',
    'KNNWWNNK',
    'KNNNNNNK',
    'KNNNNNNK',
    'KNNNNNNK',
    '.KKKKKK.',
    '.KpKKpK.',
    '.KKKKKK.',
    '........',
    '........',
    '........',
    '........',
]

# the right (x 96-127, line pairs 22-45: x 120-127 from 22, 96-127 from 26,
# 112-127 from 42): each its rows at (x, row)
GRANNY = (0, 7, [
    '..KggK..',
    '.KWgggK.',
    'KgppppgK',
    'KpKppKpK',
    'KRppppRK',
    '.KKppKK.',
    'KCCWWCCK',
    'KCCCCCCK',
    'KCCCCCCK',
    'KCCCCCCK',
    '.KKKKKK.',
    '.KpKKpK.',
    '.KKKKKK.',
])
GRANDPA = (8, 5, [
    '.KKKKKK.',
    '.KyyyyK.',
    'KKRRRRKK',
    'KyyyyyyK',
    '.KppppK.',
    'KpKppKpK',
    'KpWWWWpK',
    '.KppppK.',
    'KKKWWKKK',
    'KKKWRKKK',
    'KKKWRKKK',
    'KKKKKKKK',
    '.KKKKKK.',
    '.KK..KK.',
    '.KK..KK.',
])
BOY = (15, 4, [
    '.KKK.....',
    'KWppK....',
    'KpppK....',
    '.KKK.....',
    '..K......',
    '..K.KKKK.',
    '..pKKKKKK',
    '..KpppppK',
    '..KKppKpK',
    '..KppppRK',
    '.KKKppKK.',
    '.pKRRRRK.',
    '..KRWRRK.',
    '..KRRRRK.',
    '...KKKK..',
    '...KpKp..',
    '...KpKp..',
    '...KRKR..',
])
SELLER = (23, 0, [
    '..KK..KK.',
    '.KWRKKWCK',
    '.KRRKKCCK',
    '..KK..KK.',
    '....K.K..',
    '.....KK..',
    '..KKKpp..',
    '.KKKKKpK.',
    'KpppppKpK',
    'KpKppKKpK',
    'KppppppKK',
    '.KKppKKK.',
    'KRRRRRRK.',
    'KWWWWWWK.',
    'KRRRRRRK.',
    'KKKKKKKK.',
    '.KKKKKK..',
    '.KKKKKK..',
    '.KK..KK..',
    '.KK..KK..',
    '.KK..KK..',
    'KKK.KKK..',
])
RIGHT_PEOPLE = (GRANNY, BOY, GRANDPA, SELLER)   # (back to front)


def spectators():
    """art/start.aseprite's picture: SH rows of SW letters ('.' outside the
    cells drawn)."""
    g = backdrop(0, SP, SW, SH)
    over(g, LEFT, 0, 0)
    for x, y, rows in RIGHT_PEOPLE:
        over(g, rows, 96 + x, y)
    return g


def cells_drawn():
    """The cells start.aseprite draws (x, its row; 8 x 4 each): the start
    picture's background cells the spectators stand in (start.py takes a
    cell drawn here in place of the background's tile: each one of the
    picture's, asserted there)."""
    return ({(0, y) for y in range(0, SH, 4)} | {(120, 0)} |
            {(x, y) for x in range(96, SW, 8) for y in range(4, 20, 4)} | {(112, 20), (120, 20)})


def start_pixels(cells):
    """start.aseprite's pixels: the spectators in the cells drawn, 0 else."""
    g = spectators()
    return [PEN[g[y][x]] if (x // 8 * 8, y // 4 * 4) in cells else 0 for y in range(SH) for x in range(SW)]


# --- the sheets ------------------------------------------------------------------------
def crowd_pixels():
    """crowd.aseprite's pixels: the pool's tiles at the manifest's places
    (a tile at its place's 8 x 4), the rest blank."""
    m = art.manifest()['crowd']['tiles']
    tiles, _ = pool()
    assert len(tiles) <= len(m), f'the pool {len(tiles)} tiles, the sheet {len(m)} places'
    w, h, _ = art.read_aseprite(CROWD)
    px = [0] * (w * h)
    for t, (x, y) in zip(tiles, m):
        for r in range(4):
            for i in range(8):
                px[(y + r) * w + x + i] = t[r][i]
    return w, h, px


def main(cmd, *rest):
    if cmd == 'png' and len(rest) == 1:
        png(rest[0])
        return
    if cmd not in ('write', 'check') or rest:
        raise SystemExit(__doc__)
    tiles, table = pool()
    w, h, px = crowd_pixels()
    cells = cells_drawn()
    spx = start_pixels(cells)
    old_c = art.read_aseprite(CROWD)[2]
    old_s = art.read_aseprite(START)[2]
    old_t = json.load(open(CROWD_JSON))['crowd_table'] if os.path.exists(CROWD_JSON) else None
    apart = (sum(a != b for a, b in zip(px, old_c)), sum(a != b for a, b in zip(spx, old_s)), old_t != table)
    if cmd == 'write':
        art.write_aseprite(CROWD, w, h, px)
        with open(CROWD_JSON, 'w') as f:
            f.write('{"crowd_table": [\n' + ',\n'.join(' ' + json.dumps(r) for r in table) + ']}\n')
        art.write_aseprite(START, SW, SH, spx)
    print(f'{"written" if cmd == "write" else "apart from the drawing"}: crowd.aseprite {apart[0]} pixels, '
          f'start.aseprite {apart[1]} pixels, crowd.json {"its table" if apart[2] else "the same"}; '
          f'the pool {len(tiles)} tiles ({16 * len(tiles)} bytes), the spectators {len(cells)} cells')


def png(path):
    from PIL import Image, ImageDraw
    import convert
    rgb = {p: tuple((0, 128, 255)[v] for v in convert.firmware_rgb(i)) for p, i in convert.INKS.items()}
    sx, sy, gap = 4, 8, 4
    frames = [frame(f) for f in range(FRAMES)]
    scene = [[PEN[c] for c in row] for row in spectators()]
    for y, row in enumerate(frames[0]):
        for x, c in enumerate(row):
            scene[FP - SP + y][FX + x] = PEN[c]
    W = max(FRAMES * (FW + gap), SW + gap)
    im = Image.new('RGB', (W * sx, (FH + SH + 3 * gap) * sy), (28, 28, 34))
    d = ImageDraw.Draw(im)

    def put(g, x0, y0, pens=False):
        for y, row in enumerate(g):
            for x, c in enumerate(row):
                p = c if pens else PEN[c]
                d.rectangle([(x0 + x) * sx, (y0 + y) * sy, (x0 + x) * sx + sx - 1, (y0 + y) * sy + sy - 1],
                            fill=rgb[p])
    for f, g in enumerate(frames):
        put(g, f * (FW + gap), gap)
    put(scene, 0, FH + 2 * gap, pens=True)
    im.save(path)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
