#!/usr/bin/env python3
"""The bends' signs and GAME OVER (CROSS COUNTRY: design C, "Toy box"),
drawn for the CPC into art/signs.aseprite by place (art.py BY_PLACE, gfx.py
signs()): the sign's blocks (img_sign: v_sign_frame $28-$50, 20 tiles each, a row of
the sheet: block k at y 8 k, its sprites (8 x 8, a tile over its next) at
x 8 s).

  the bends   blocks 0-3, kinds 0-3 (v_sign_frame $28-$47: 0 a bend to the left,
              1 to the right, 2 a double one, right then left, 3 left then
              right; the first bend at the bottom): a toy chevron board,
              rounded, black edged, its top edge lit (pink, a white glint at
              its left), fat white chevrons on red (a double: two rows of
              them), on sturdy posts striped red and white in a black edge;
              its sizes as the layouts put the sprites: near ($2E,
              $2F, $34, $35: sprites 0, 1 over 2, 3, 16 x 16, its foot on
              row 15, two posts), medium ($30 on the left, $36 on the
              right: the board 4, 5 and its post 6 under the left or the
              right column, its foot on row 11, the post on the object's x
              either way: in the middle of its sprite), far ($31-$33, $37-
              $39: 7, 8, 9, 8 x 8, the post on the object's x, the foot on
              row 7).  The glint stays at the top left on both directions;
              a kind's chevrons are its mirror's.
  GAME OVER   block 5's sprites 0-7 (frame $9A: 64 x 8 in a row): chunky
              toy letters as the loading screen's title (tools/native/
              splash.py: cream faces lit white on top, a black outline, a
              red block shadow down and right), the stage's horizon through
              the letters' gaps; sprites 8 and 9 as they are.

Block 4 (EXTEND PLAY!'s tiles: tools/native/texts.py) is not drawn here.
The race's sprite pens: 7 white, 8 pastel yellow, 9 black, 13 bright red,
14 pink; 0 clear.  Each bend's block packs to SIGN_STEP bytes of ZX0 at
most (gfx.py: gfx_sign's places, its streams' asserts).

  write  draws them into art/signs.aseprite (its other tiles as they are)
  check  where the sheet is not this drawing
  png    a picture of each kind at each size and GAME OVER (8 x 16 a pixel:
         twice the game's 4 x 8), the sheet's above, the drawing's under

Usage: bends.py write|check
       bends.py png out.png
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
sys.path.insert(0, os.path.join(HERE, '..', 'native'))
import art  # noqa: E402

PATH = os.path.join(art.ART, 'signs.aseprite')
PEN = {'.': 0, 'W': 7, 'y': 8, 'K': 9, 'g': 10, 'R': 13, 'p': 14}
SIGN_STEP = 96                          # (gfx.py: a sign's ZX0 bytes at most, but the last's)
KINDS = 4
GAME_OVER = 5                           # (its block; its sprites 0-7)


def chevron_rows(offs, right, n=14, stroke=3, period=6, x0=2):
    """n pixels a row of fat white chevrons on red (stroke pixels wide,
    period apart: 3 bytes, so that ZX0 finds the rows' repeats), the rows'
    offsets offs (the point the least), pointing left (or right: mirrored)."""
    rows = []
    for o in offs:
        r = ''.join('W' if (x - x0 - o) % period < stroke else 'R' for x in range(n))
        rows.append(r[::-1] if right else r)
    return rows


TOP = '..' + 'K' * 12 + '..'            # (the board's corners rounded)
LIT = '.KW' + 'p' * 11 + 'K.'           # (its top edge lit, the glint at the left)
BOTTOM = '.' + 'K' * 14 + '.'
DIVIDE = 'K' * 16
POST = ('..KWWK..', '..KRRK..')         # (a post's rows, white first, down to its foot)

# the far sizes (sprites 7-9: 8 x 8, the post on x 3, 4, the foot on row 7):
# a bend to the left (kind 0; 1 its mirror), a double one right then left
# (kind 2; 3 its mirror: an S on the far 1)
FAR = {0: (['........', '.KKKKKK.', 'KRRWWWRK', 'KRWWWRRK', 'KRRWWWRK', '.KKKKKK.', '..KRRK..', '..KWWK..'],
           ['........', '........', '........', '.KKKKKK.', '.KRWWRK.', '.KWWRRK.', '.KRWWRK.', '..KWWK..'],
           ['........', '........', '........', '........', '..KKKK..', '..KWRK..', '..KKKK..', '...WW...']),
       2: (['.KKKKKK.', 'KRRWWRRK', 'KRRRWWRK', 'KRRWWRRK', 'KRRWWRRK', 'KRWWRRRK', 'KRRWWRRK', '..KRRK..'],
           ['........', '........', '.KKKKKK.', '.KRWWRK.', '.KRRWWK.', '.KRWWRK.', '.KWWRRK.', '..KWWK..'],
           ['........', '........', '........', '........', '..KKKK..', '..KWRK..', '..KRWK..', '...WW...'])}


def near_medium(kind):
    """The near size (16 x 16: two posts, the foot on row 15) and the medium
    (16 x 16: its post under the left column, sprite 6, the foot on row 11):
    rows of letters.  A bend: the board (8 rows: its top edge lit, five rows
    of chevrons) the same at both; a double: the board (9 rows: two rows of
    chevrons, a black line between), the medium's its first 8 (the post
    under it).  Kept alike so that the block packs (SIGN_STEP)."""
    if kind < 2:
        board = [TOP, LIT] + ['K' + r + 'K' for r in chevron_rows([2, 1, 0, 1, 2], kind == 1)] + [BOTTOM]
        medium = board
    else:
        up = ['K' + r + 'K' for r in chevron_rows([1, 0, 1], kind == 2)]
        down = ['K' + r + 'K' for r in chevron_rows([1, 0, 1], kind == 3)]
        board = [TOP] + up + [DIVIDE] + down + [BOTTOM]
        medium = board[:8]
    near = board + [POST[y % 2] * 2 for y in range(16 - len(board))]
    medium = medium + [POST[y % 2] + '.' * 8 for y in range(4)] + ['.' * 16] * 4
    return near, medium


def far(kind):
    """The far sizes 1-3 (rows of letters)."""
    rows = FAR[kind & 2]
    return [[r[::-1] for r in s] for s in rows] if kind & 1 else [list(s) for s in rows]


def kind_sprites(kind):
    """A bend's 10 sprites (8 x 8 each, rows of pens)."""
    def cut(g, x, y):
        return [[PEN[c] for c in row[x:x + 8]] for row in g[y:y + 8]]
    n, m = near_medium(kind)
    assert all(len(r) == 16 for r in n + m) and len(n) == len(m) == 16
    assert not any(c != '.' for row in m[8:] for c in row[8:]), 'medium: drawn under its right column'
    return [cut(n, 0, 0), cut(n, 8, 0), cut(n, 0, 8), cut(n, 8, 8), cut(m, 0, 0), cut(m, 8, 0),
            cut(m, 0, 8)] + [cut(f, 0, 0) for f in far(kind)]


# --- GAME OVER -------------------------------------------------------------------------
FONT = {        # 5 rows, stems 2 pixels, bars a row (each pixel twice as tall as wide)
    'G': ['.####.', '##....', '##.###', '##..##', '.####.'],
    'A': ['.####.', '##..##', '######', '##..##', '##..##'],
    'M': ['##...##', '###.###', '#######', '##.#.##', '##...##'],
    'E': ['#####', '##...', '####.', '##...', '#####'],
    'O': ['.####.', '##..##', '##..##', '##..##', '.####.'],
    'V': ['##..##', '##..##', '##..##', '.####.', '..##..'],
    'R': ['#####.', '##..##', '#####.', '##.##.', '##..##'],
}
BLOCK = ((1, 0), (0, 1), (1, 1))        # (the red block's steps: right, down)


def game_over(word='GAME OVER', gap=1, space=3):
    """64 x 8 (rows of letters): the word's faces on rows 1-5 (the top row
    white, the rest cream), the red block under and right of them, a black
    outline around it all (its holes black), centred; the rest clear."""
    face, x = set(), 0
    for c in word:
        if c == ' ':
            x += space
            continue
        face |= {(x + i, y) for y, row in enumerate(FONT[c]) for i, ch in enumerate(row) if ch == '#'}
        x += len(FONT[c][0]) + gap
    x0 = (64 - (x - gap) - 1) // 2
    face = {(fx + x0, fy + 1) for fx, fy in face}
    block = {(fx + dx, fy + dy) for fx, fy in face for dx, dy in BLOCK} - face
    body = face | block
    g = [['.'] * 64 for _ in range(8)]
    for bx, by in body:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if (bx + dx, by + dy) not in body:
                    assert 0 <= bx + dx < 64 and 0 <= by + dy < 8, 'GAME OVER: past its 64 x 8'
                    g[by + dy][bx + dx] = 'K'
    for bx, by in block:
        g[by][bx] = 'R'
    for fx, fy in face:
        g[fy][fx] = 'W' if fy == 1 else 'y'
    return g


def go_sprites():
    g = game_over()
    return [[[PEN[c] for c in row[8 * s:8 * s + 8]] for row in g] for s in range(8)]


def drawing():
    """{(block, sprite): its 8 rows of 8 pens}."""
    out = {}
    for k in range(KINDS):
        for s, spr in enumerate(kind_sprites(k)):
            out[(k, s)] = spr
    for s, spr in enumerate(go_sprites()):
        out[(GAME_OVER, s)] = spr
    return out


def sheet(write):
    """The sheet against the drawing (write: drawn into it): per block its
    pixels apart."""
    w, h, px = art.read_aseprite(PATH)
    apart = {}
    for (b, s), spr in drawing().items():
        for r in range(8):
            for i in range(8):
                at = (8 * b + r) * w + 8 * s + i
                apart[b] = apart.get(b, 0) + (px[at] != spr[r][i])
                px[at] = spr[r][i]
    if write:
        art.write_aseprite(PATH, w, h, px)
    return apart, w, px


def block_bytes(sprites):
    """A block's 320 CPC bytes from its 10 sprites (rows of pens): each
    sprite's top tile, then its bottom one."""
    from cpcref import mode0
    return bytes(mode0(spr[r][j], spr[r][j + 1]) for spr in sprites for r in range(8) for j in range(0, 8, 2))



def layouts(get):
    """Per kind its pictures as the layouts put them: [(name, rows of pens)]
    from get(block, sprite)."""
    out = []
    blank = [[0] * 8 for _ in range(8)]

    def join(rows_of):
        return [sum((get(*bs)[r] if bs else blank[r] for bs in row), []) for row in rows_of for r in range(8)]
    for k in range(KINDS):
        out.append((f'kind {k} near', join([[(k, 0), (k, 1)], [(k, 2), (k, 3)]])))
        out.append(('medium L', join([[(k, 4), (k, 5)], [(k, 6), None]])))
        out.append(('medium R', join([[(k, 4), (k, 5)], [None, (k, 6)]])))
        for s in (7, 8, 9):
            out.append((f'far {s - 6}', join([[(k, s)]])))
    out.append(('GAME OVER', join([[(GAME_OVER, s) for s in range(8)]])))
    return out


def png(path):
    from PIL import Image, ImageDraw
    import convert
    rgb = {p: tuple((0, 128, 255)[v] for v in convert.firmware_rgb(i)) for p, i in convert.INKS.items()}
    w, h, old = art.read_aseprite(PATH)
    new = drawing()

    def get_old(b, s):
        return [[old[(8 * b + r) * w + 8 * s + i] for i in range(8)] for r in range(8)]

    def get_new(b, s):
        return new.get((b, s)) or get_old(b, s)
    rows = []
    for get in (get_old, get_new):
        rows.append(layouts(get))
    sx, sy, gap = 8, 16, 6                    # (twice the game's: 4 x 8 a pixel)
    lines = []                                  # (the kinds two lines: 4 kinds' 6 pictures)
    for r in rows:
        lines += [r[0:12], r[12:24], r[24:]]
    width = max(sum(len(p[0]) + gap for _, p in ln) for ln in lines) + gap
    hl = 16 + 2 * gap
    im = Image.new('RGB', (width * sx, len(lines) * hl * sy), (28, 28, 34))
    d = ImageDraw.Draw(im)
    for li, ln in enumerate(lines):
        x0 = gap
        for name, pic in ln:
            ph = len(pic)
            y0 = li * hl + gap + 16 - ph
            for y in range(ph):
                for x in range(len(pic[0])):
                    p = pic[y][x]
                    col = rgb[p] if p else ((0, 128, 255) if y < ph - 3 else (255, 255, 128))
                    d.rectangle([(x0 + x) * sx, (y0 + y) * sy, (x0 + x) * sx + sx - 1,
                                 (y0 + y) * sy + sy - 1], fill=col)
            x0 += len(pic[0]) + gap
    im.save(path)


def main(cmd, *rest):
    if cmd == 'png' and len(rest) == 1:
        png(rest[0])
        return
    if cmd not in ('write', 'check') or rest:
        raise SystemExit(__doc__)
    apart, w, px = sheet(cmd == 'write')
    print(('drawn into the sheet, pixels changed: ' if cmd == 'write' else
           'the sheet\'s pixels apart from the drawing: ') +
          ', '.join(f'block {b} {n}' for b, n in sorted(apart.items())))


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
