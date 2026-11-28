#!/usr/bin/env python3
"""The sprites' graphics as CPC Mode 0 bytes.

A tile is 8x8 pixels, 4 bytes (bitplanes) a row.  The CPC shows every
other line of the logic's (the road's half vertical resolution), so a tile
becomes 4 rows of 4 bytes: 16 bytes, rows 0, 2, 4 and 6.  Tile n of a block stays at
16 n, so a VRAM address a in the sprite area is at (a - $2000) / 2 in the
CPC's image of it.

Colours: the sprite palette is the same in every stage (entry 15 varies
but no sprite uses it).  Entries 1-8 are the player car's colours, pens 7-14
(tools/road/car.py), but for its dark red, black: pen 11 is sky blue, the
nearest ink to the blues and the cyan (the traffic's cars, the scenery).
The three greens share pen 15.  Pen 0 is transparent.

The traffic's cars are at full vertical resolution (traffic(): all 8 rows
of a tile, 32 bytes; src/native/hr.asm draws its rows 0, 2, 4, 6 on a
line's scanlines 0-1, its rows 1, 3, 5, 7 on 2-3).

A module of the build's (gfx.py, the art's readers: traffic(), crowd(),
signs(), scenery() by place).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
import cpcref  # noqa: E402
import sets  # noqa: E402

# the sprite palette (6-bit --BBGGRR), entries 1-14
PAL64 = bytes.fromhex('003f2a000106131b2f0c080420303c')

# CPC pens 7-15 and their inks (firmware colours: tools/road/tables.py)
INKS = {7: 26, 8: 25, 9: 0, 10: 13, 11: 20, 12: 15, 13: 6, 14: 16, 15: 18}
SPRITE_INK_15 = 18              # bright green

PEN = {0: 0, 1: 7, 2: 10, 3: 9, 4: 9, 5: 12, 6: 13, 7: 14, 8: 8,
       9: 15, 10: 15, 11: 15}   # (the car's, then the greens)

TRAFFIC = (0xC, 0x0000, 0x1E00)     # bank, start, end
CROWD = (9, 0x22E4, 0x2DA4)         # the crowd's pool of tiles (img_crowd)
SIGNS = (8, 0x02DD, 640, 5)         # bank, start, bytes each, how many (img_sign)


def firmware_rgb(ink):
    """A firmware colour's levels (0-2 each): 9 G + 3 R + B."""
    g, rest = divmod(ink, 9)
    r, b = divmod(rest, 3)
    return r, g, b


def pal64_rgb(c):
    """A colour's (--BBGGRR) levels on the CPC's scale (0-2)."""
    return tuple(((c >> s) & 3) * 2 / 3 for s in (0, 2, 4))


def nearest_pen(c):
    want = pal64_rgb(c)
    return min(INKS, key=lambda p: sum((a - b) ** 2 for a, b in zip(firmware_rgb(INKS[p]), want)))


PEN.update({12: 9, 13: 11, 14: 11})     # (the blues, cyan: bright cyan)

# the sprite palette's colours as the art's (tools/sprites/art.py): per
# index its pens on the checker's even and odd pixels (x + row): the greens
# shaded
PEN_ART = {0: (0, 0), 1: (7, 7), 2: (10, 10), 3: (9, 9), 4: (9, 9), 5: (12, 12),
           6: (13, 13), 7: (14, 14), 8: (8, 8), 9: (15, 8), 10: (15, 15), 11: (15, 9),
           12: (9, 9), 13: (11, 11), 14: (11, 11), 15: (0, 0)}
# the player car's big frames: its dark blue (the flip's underside, all
# black else) cyan and black by turns
CAR_PEN_ART = {**PEN_ART, 12: (11, 9)}


def tile(data, pens=None, full=False):
    """One 4-bit tile (32 bytes) -> 16 CPC bytes: its colours as the art's
    palette maps them (or pens): the sprite image's VRAM as the tests
    compare it (tools/native/flow_test.py, n1_test.py); the native's
    sprite graphics are the art's, by place (art.py by_place: traffic(),
    scenery(), tools/native/gfx.py).  full: all its 8 rows (32 bytes), its
    colours mapped (the checker by the rows' pairs)."""
    pens = pens or PEN_ART
    data = bytes(data)
    out = bytearray()
    for r in range(0, 8, 1 if full else 2):
        b = data[4 * r:4 * r + 4]
        px = [pens[sum(((b[k] >> (7 - x)) & 1) << k for k in range(4))][(x + r // 2) & 1]
              for x in range(8)]
        out += bytes(cpcref.mode0(px[2 * j], px[2 * j + 1]) for j in range(4))
    return bytes(out)


def block(vram, pens=None, full=False):
    """4-bit tiles -> CPC bytes (a last partial tile is padded)."""
    vram = bytes(vram) + bytes(-len(vram) % 32)
    return b''.join(tile(vram[i:i + 32], pens, full) for i in range(0, len(vram), 32))


def even_rows(data):
    """Tiles at full resolution (32 bytes each: traffic()'s) -> their rows 0,
    2, 4, 6 (16 bytes each: the image's, src/native/gfx.asm)."""
    return b''.join(data[i + 8 * r:i + 8 * r + 4] for i in range(0, len(data), 32) for r in range(4))


def odd_rows(data):
    """... -> their rows 1, 3, 5, 7 (src/native/hr.asm hr_odd's)."""
    return b''.join(data[i + 8 * r + 4:i + 8 * r + 8] for i in range(0, len(data), 32) for r in range(4))



def traffic(rom):
    """The traffic's models (TRAFFIC: 4 cars, 60 tiles each) in CPC bytes at
    full vertical resolution (32 a tile: its 8 rows), each tile as
    art/traffic.aseprite draws it in its place (art.py by_place: the
    manifest's tiles are these, in order), not by the 4-bit tile it is (one
    such tile can be drawn apart in two cars or sizes)."""
    import art
    bank, lo, hi = TRAFFIC
    drawn = art.by_place('traffic', rom[bank * 0x4000 + lo:bank * 0x4000 + hi])
    assert drawn is not None, 'art/traffic.aseprite: not there'
    return drawn


def scenery(name, dst, vram):
    """A graphic a set, a stage's script or the flow unpacks into the sprite
    area (its block's name -> VRAM address: art.py sources' scenery, a block
    each) in CPC bytes, each tile as art/scenery.aseprite draws it in its
    place (art.py by_place), not by the 4-bit tile it is (one such tile
    can be drawn apart in two objects or sizes: tools/sprites/scenery.py)."""
    import art
    drawn = art.by_place('scenery', vram, f'{name} -> {dst:04X}')
    assert drawn is not None, 'art/scenery.aseprite: not there'
    return drawn


def crowd(rom):
    bank, lo, hi = CROWD
    return block(rom[bank * 0x4000 + lo:bank * 0x4000 + hi])


def signs(rom):
    bank, lo, n, count = SIGNS
    at = bank * 0x4000 + lo
    return [block(rom[at + k * n:at + (k + 1) * n]) for k in range(count)]


def preview(blocks, path, cols=16):
    """The blocks' 8x16 pairs as an image, in the CPC's inks."""
    from PIL import Image
    pairs = []
    for b in blocks:
        for i in range(0, len(b) - 31, 32):
            pairs.append(b[i:i + 32])
    rows = (len(pairs) + cols - 1) // cols
    im = Image.new('RGB', (cols * 16, rows * 16), (255, 0, 255))
    for n, p in enumerate(pairs):
        ox, oy = (n % cols) * 16, (n // cols) * 16
        for r in range(8):
            for j in range(4):
                v = p[4 * r + j]
                for half, pen in enumerate(cpcref.mode0_pens(v)):
                    if pen:
                        rgb = tuple(l * 127 for l in firmware_rgb(INKS[pen]))
                        for dx in (0, 1):
                            for dy in (0, 1):
                                im.putpixel((ox + 4 * j + 2 * half + dx, oy + 2 * r + dy), rgb)
    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(path)
