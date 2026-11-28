#!/usr/bin/env python3
"""The sprites' art: the sprite graphics drawn for the CPC in Aseprite
(art/*.aseprite), at the native game's resolution: a tile is 8 pixels by
the logic's rows 0, 2, 4, 6 (tools/sprites/convert.py tile), a sprite two
tiles one over the other (8 x 8 here; each pixel twice as tall as wide on
the screen); the traffic's at full vertical resolution (TILE_HS:
src/native/hr.asm draws them so), a tile 8 by all its 8 rows, a sprite
8 x 16 (each pixel as tall as wide).

art/manifest.json: per sheet its blocks (each a graphic the game writes
into the sprite area: the traffic, the signs, the crowd, the ending's car
(other), the player car's big frames (car_big: each frame whole, its 20
tiles and what goes past them), and per stage and set its scenery (the
trees, rocks, the horizon's cells: the start line's; the race's horizon
is tools/native/horizon.py's own), its label, how many tiles) and per tile
its place in the sheet, [x, y], in the order the game writes the block's
tiles.

  check    the art read back, how many tiles it draws, by place

The art is read from art/<sheet>.aseprite as Aseprite saves it (indexed,
a pixel its CPC pen: 0, or 7-15; the visible layers of its first frame),
no export needed.  Every sheet is read by place (BY_PLACE): the traffic's
sheet holds bank C's 240 tiles in order (4 models, 60 tiles each), the
car's its 16 frames' 548 (each frame's from $2D40), the signs' their 6
blocks' 120 (the 4 bends and GAME OVER drawn for Cross Country), the
crowd's the flag waver's pool (the design's tiles at the first of its
86 places, the rest blank; its frames' table art/crowd.json), the
ending's car its 5 frames' 80 (the roadster's cockpit:
tools/sprites/people.py), the scenery's each set's, script's and unpack's
block (tools/sprites/scenery.py draws the stages' objects there, people.py
the endings' people), each drawn where it is (by_place(),
convert.traffic(), convert.scenery(), tools/native/gfx.py car_tiles(),
signs(), crowd(), ending()), so that a tile two models, two sizes,
two frames, two signs or two objects share (the blank one) is drawn for
each.  The car's rear views are
not the sprites' (the native draws them itself): a picture of their own
(art/car.aseprite, tools/road/car.py); nor are the start picture's
spectators (its background's cells: art/start.aseprite,
tools/native/start.py).

Usage: art.py check
"""
import json
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
ART = os.path.join(ROOT, 'art')
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'native'))
sys.path.insert(0, os.path.join(HERE, '..', 'road'))

COLS = 16                       # sprites a sheet's row
TILE_W, TILE_H = 8, 4
TILE_HS = {'traffic': 8}        # (the sheets at full vertical resolution:
                                # a tile's 8 rows, convert.traffic)


def tile_h(sheet):
    """A sheet's rows a tile: 4 (its rows 0, 2, 4, 6), or 8 (TILE_HS)."""
    return TILE_HS.get(sheet, TILE_H)


CAR_BIG = 'car_big'              # the player car's big frames' sheet (BY_PLACE)
CAR_BLOCK = 'car frame '         # (its frames' blocks' labels: CAR_BLOCK + v_car_frame in hex)


# the traffic (convert.py TRAFFIC: 4 cars, 60 tiles each): per frame
# ($C206/$C207 $1C-$24, its part: hr_model_parts) its first tile, its sprites (8 x
# 16 pixels, 8 x 8 at half resolution: x, y in the car's picture
# there), as the layouts put them on the screen
TRAFFIC_FRAMES = ((0, ((8, 0), (16, 0), (0, 8), (8, 8), (16, 8), (24, 8))),
                  (12, ((8, 0), (16, 0), (0, 8), (8, 8), (16, 8), (24, 8))),
                  (24, ((8, 0), (16, 0), (0, 8), (8, 8), (16, 8), (24, 8))),
                  (36, ((0, 0), (8, 0), (16, 0))), (42, ((0, 0), (8, 0), (16, 0))),
                  (48, ((0, 0), (8, 0))), (52, ((0, 0), (8, 0))),
                  (56, ((0, 0),)), (58, ((0, 0),)))
TRAFFIC_CARS, TRAFFIC_TILES = 4, 60


# --- Aseprite's files (github.com/aseprite/aseprite docs/ase-file-specs.md) ----
# the pens' inks (firmware colours): 0 the sky, 1-6 the road's, 7-15 the
# sprites' (src/native: tools/road/tables.py, tools/sprites/convert.py)
INK = (11, 13, 10, 13, 10, 13, 10, 26, 25, 0, 13, 20, 15, 6, 16, 18)


def chunk(kind, data):
    return struct.pack('<IH', 6 + len(data), kind) + data


def write_aseprite(path, w, h, pixels, th=TILE_H, grid=None):
    """An indexed sprite, one frame, one layer ("art"), the pens' palette
    (0 transparent), pixels 1:2 (as the screen shows them; th 8, at full
    vertical resolution: 1:1), its grid 2 x 2 sprites (or grid: w, h)."""
    pal = struct.pack('<III8x', 16, 0, 15)
    for p, f in enumerate(INK):
        g, rest = divmod(f, 9)
        r, b = divmod(rest, 3)
        lv = (0, 128, 255)
        pal += struct.pack('<HBBBB', 0, lv[r], lv[g], lv[b], 0 if p == 0 else 255)
    name = b'art'
    chunks = [chunk(0x2007, struct.pack('<HHI8x', 1, 0, 0)),          # sRGB
              chunk(0x2019, pal),
              chunk(0x2004, struct.pack('<HHHHHHB3xH', 3, 0, 0, 0, 0, 0, 255, len(name)) + name),
              chunk(0x2005, struct.pack('<HhhBHh5xHH', 0, 0, 0, 255, 2, 0, w, h)
                    + zlib.compress(bytes(pixels), 9))]
    body = b''.join(chunks)
    frame = struct.pack('<IHHH2xI', 16 + len(body), 0xF1FA, len(chunks), 100, len(chunks)) + body
    head = struct.pack('<IHHHHHIHII', 128 + len(frame), 0xA5E0, 1, w, h, 8, 1, 100, 0, 0)
    head += struct.pack('<B3xHBBhhHH', 0, 16, 1, 2 * TILE_H // th, 0, 0, *(grid or (16, 4 * th)))
    head += bytes(128 - len(head))
    with open(path, 'wb') as f:
        f.write(head + frame)


def read_aseprite(path):
    """(width, height, pixels): an indexed sprite's first frame, its visible
    layers over each other (its transparent index left through)."""
    d = open(path, 'rb').read()
    size, magic, frames, w, h, depth = struct.unpack_from('<IHHHHH', d, 0)
    assert magic == 0xA5E0, f'{path}: not an Aseprite file'
    assert depth == 8, f'{path}: not indexed (its pixels: the CPC pens)'
    clear = d[28]
    out = [clear] * (w * h)
    fsize, fmagic, old_n = struct.unpack_from('<IHH', d, 128)
    n = struct.unpack_from('<I', d, 128 + 12)[0] or old_n
    layers, cels, at = [], {}, 128 + 16
    for _ in range(n):
        csize, kind = struct.unpack_from('<IH', d, at)
        c = at + 6
        if kind == 0x2004:                      # a layer: visible if it and its groups are
            flags, ltype, level = struct.unpack_from('<HHH', d, c)
            shown = bool(flags & 1) and all(v for lv, v in layers if lv < level)
            layers = [(lv, v) for lv, v in layers if lv < level] + [(level, shown)]
            cels.setdefault('order', []).append((ltype, shown))
        elif kind == 0x2005:                    # a cel
            li, x, y, _, ctype = struct.unpack_from('<HhhBH', d, c)
            if ctype in (0, 2):
                cw, ch = struct.unpack_from('<HH', d, c + 16)
                raw = d[c + 20:at + csize]
                px = raw if ctype == 0 else zlib.decompress(raw)
                cels[li] = (x, y, cw, ch, px)
            else:
                raise SystemExit(f'{path}: a cel of type {ctype} (linked, tilemap): not read')
        at += csize
    for li, (ltype, shown) in enumerate(cels.get('order', [])):
        if not shown or ltype != 0 or li not in cels:
            continue
        x, y, cw, ch, px = cels[li]
        for j in range(ch):
            for i in range(cw):
                p = px[j * cw + i]
                if p != clear and 0 <= x + i < w and 0 <= y + j < h:
                    out[(y + j) * w + x + i] = p
    return w, h, out


# the sheets, each read by place (by_place: convert.traffic, gfx.py
# car_tiles, signs, crowd, ending, convert.scenery)
BY_PLACE = ('traffic', CAR_BIG, 'signs', 'crowd', 'other', 'scenery')


def cpc_tile(art, w, px, x, y, th=TILE_H):
    """The tile at (x, y) of a sheet (its pixels px, w wide, th rows a
    tile): its 4 * th CPC bytes."""
    from cpcref import mode0
    data = bytearray()
    for r in range(th):
        pens = [px[(y + r) * w + x + i] for i in range(8)]
        assert all(p == 0 or 7 <= p <= 15 for p in pens), (art, x, y, pens)
        data += bytes(mode0(pens[2 * j], pens[2 * j + 1]) for j in range(4))
    return bytes(data)


def manifest():
    """art/manifest.json: per sheet its blocks, its tiles' places."""
    return json.load(open(os.path.join(ART, 'manifest.json')))


def block_tiles(m, label):
    """A sheet's manifest m: its block label's tiles."""
    at = 0
    for b, n in m['blocks']:
        if b == label:
            return m['tiles'][at:at + n]
        at += n
    raise KeyError(label)


def sheet_size(sheet):
    """A sheet's width and height by its manifest: COLS sprites a row, each
    block from a row of its own (its tiles in pairs, one over the other)."""
    th = tile_h(sheet)
    m = manifest()[sheet]
    return COLS * TILE_W, max(y for _, y in m['tiles']) // (2 * th) * 2 * th + 2 * th


def by_place(sheet, vram=None, block=None):
    """A BY_PLACE sheet's tiles in CPC bytes, 16 each (32 at full
    resolution: TILE_HS), each from its place in the art, in the manifest's
    order (or its block's alone), as many as vram's tiles (the 4-bit ones
    the game writes there, 32 bytes each: their number alone checked, if
    given); None if the sheet is not drawn."""
    path = os.path.join(ART, 'manifest.json')
    art = os.path.join(ART, f'{sheet}.aseprite')
    if not os.path.exists(path) or not os.path.exists(art):
        return None
    m = manifest()[sheet]
    m = m['tiles'] if block is None else block_tiles(m, block)
    assert vram is None or len(vram) == 32 * len(m), \
        f'{sheet}: {len(m)} tiles in the manifest, {len(vram) // 32} in the ROM'
    w, h, px = read_aseprite(art)
    assert (w, h) == sheet_size(sheet), f'{art}: {w} x {h}, not its manifest\'s {sheet_size(sheet)}'
    return b''.join(cpc_tile(art, w, px, x, y, tile_h(sheet)) for x, y in m)


IMAGE_END = 0x3540              # (tools/native/gfx.py's: the sprite area's end in the image)
ENDING = (0xC, 0x2ED3)          # (gfx.py's: the ending's car's frames, bank, start)


# --- the player car's layouts ------------------------------------------------
def car_layout(rom, c):
    """v_car_frame c's layout (bank 3's table at $8000 + 2 c): its rows and
    columns of 8 x 16 sprites, its place (dy, dx: signed), their tiles
    (row by row; odd: none there)."""
    b3 = 3 * 0x4000
    p = b3 + (rom[b3 + 2 * c] | rom[b3 + 2 * c + 1] << 8) - 0x8000
    rows, cols, dy, dx = rom[p:p + 4]
    return rows, cols, dy - (dy & 0x80) * 2, dx - (dx & 0x80) * 2, list(rom[p + 4:p + 4 + rows * cols])


def check():
    """How many tiles the art draws, by place."""
    m = manifest()
    places = [f'{sheet} {len(by_place(sheet) or b"") // (4 * tile_h(sheet))}' for sheet in BY_PLACE if sheet in m]
    print(f'by place: {", ".join(places) or "none"}')


if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == 'check':
        check()
    else:
        raise SystemExit(__doc__)
