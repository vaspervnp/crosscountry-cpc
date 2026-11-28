#!/usr/bin/env python3
"""The player's car for the CPC (src/native/car.asm):
its rear views as CPC Mode 0 bytes, as art/car.aseprite draws them (the
art alone: the build reads no other source).

The art (ART): frames 1-9 (game variable $C321: 3 * steer + hill + 1, steer
0 straight, 1 left, 2 right; hill 0 uphill, 1 level, 2 downhill) in a grid
of 3 x 3, frame f at x 40 ((f - 1) // 3), y 32 ((f - 1) % 3): a column a
steer, a row a hill (place()); each 40 x 32, a pixel a Mode 0 pixel, a row
a line of the logic's (the native draws a row on two scanlines), a pixel its CPC pen:
0 (transparent) or the sprites' 7-14, whose inks are the same in every
stage (not 1-6: the road's, nor 15).  Its design:
art/car_design.json (tools/sprites/toycars.py).

A frame as 4-bit tiles (frame_pixels): 640 bytes per frame at (frame - 1)
* $280 for frames 1-9 (the rear views), shown as 10 sprites of 8x16: 5
across, 2 down (tiles $6A, $6C, ... from the frame's start; PEN maps their
colours).  Frames $0A-$19 (the crash's, the goal's) are sprites in the
sprite image (tools/native/gfx.py car_tiles); frame 0's pointer is not
one.

Output: 9 frames x 32 rows x 20 bytes (40 pixels), frame f at (f - 1) * 640
(bank C5 at &4000 in the native, tools/native/banks.py).  Pen 0
is transparent (the car has no sky blue).

With a second argument, car_opq.asm (src/native/core.asm car_row_opaque, car.asm car_row): per
frame, its rows with no pen 0 in them (the longest run: first, count), which
the native draws as they are, without the road's pixels (car_mask: none).

And with a third, car_cover.asm (src/native/hud_draw.asm car_prep): per
frame shown (0-8, the logic's 1-9) and frame drawn over it, 4 bytes: bit r
set if the old frame's row r has a pixel the new one's leaves (pen 0
there), so the road under it shows; elsewhere the new car hides all of
the old, and its rows are drawn without the road under them.

Usage: car.py out.bin [car_opq.asm [car_cover.asm]]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'sprites'))
import cpcref  # noqa: E402

FRAMES = 9                      # 1-9
ROWS, WIDTH = 32, 40
ART = os.path.normpath(os.path.join(HERE, '..', '..', 'art', 'car.aseprite'))
GRID = 3                        # (the art's frames a column: the hills)
PENS = {0} | set(range(7, 15))  # (the art's: transparent, the sprites' 7-14)

# sprite palette index -> CPC pen (inks: tools/road/tables.py CAR_INKS),
# for frames as 4-bit tiles (frame_pixels; no art)
PEN = {
    0: 0,                       # transparent
    1: 7,                       # $3F white (the road's marks' white)
    2: 10,                      # $2A grey
    3: 9,                       # $00 black
    4: 9,                       # $01 dark red: black (pen 11 is the
                                # traffic's blue)
    5: 12,                      # $06 brown
    6: 13,                      # $13 red
    7: 14,                      # $1B light red
    8: 8,                       # $2F pastel yellow (the road's sand)
    12: 11, 13: 11,             # two blue pixels: sky blue
}


def place(f):
    """Frame f's top left in the art."""
    return WIDTH * ((f - 1) // GRID), ROWS * ((f - 1) % GRID)


def frame_pixels(bank2, f):
    base = (f - 1) * 0x280
    img = [[0] * WIDTH for _ in range(ROWS)]
    for r in range(2):
        for c in range(5):
            o = base + 64 * (5 * r + c)
            for row in range(16):
                planes = bank2[o + row * 4:o + row * 4 + 4]
                for x in range(8):
                    img[16 * r + row][8 * c + x] = sum(((planes[k] >> (7 - x)) & 1) << k for k in range(4))
    return img


def art_frames():
    """The art's frames 1-9, each ROWS rows of WIDTH pens; None if no art."""
    if not os.path.exists(ART):
        return None
    import art
    w, h, px = art.read_aseprite(ART)
    assert (w, h) == (WIDTH * FRAMES // GRID, ROWS * GRID), f'{ART}: {w} x {h}'
    assert set(px) <= PENS, f'{ART}: pens {sorted(set(px) - PENS)} (only 0 and 7-14)'
    out = []
    for f in range(1, FRAMES + 1):
        x, y = place(f)
        out.append([px[(y + r) * w + x:(y + r) * w + x + WIDTH] for r in range(ROWS)])
    return out


def build():
    frames = art_frames()
    assert frames, f'car.py: no {ART}'
    out = bytearray()
    for img in frames:
        for pens in img:
            out += bytes(cpcref.mode0(pens[2 * j], pens[2 * j + 1]) for j in range(WIDTH // 2))
    return bytes(out)


def opaque_rows(data):
    """Per frame: (first, count) of its longest run of rows whose bytes all
    have no pen 0 (0, 0: none)."""
    out = []
    w = WIDTH // 2
    for f in range(FRAMES):
        opaque = [all(all(cpcref.mode0_pens(b)) for b in data[(f * ROWS + r) * w:(f * ROWS + r + 1) * w])
                  for r in range(ROWS)]
        best, start = (0, 0), None
        for r in range(ROWS + 1):
            if r < ROWS and opaque[r]:
                start = r if start is None else start
            elif start is not None:
                if r - start > best[1]:
                    best = (start, r - start)
                start = None
        out.append(best)
    return out


def cover(data):
    """Per frame shown f and frame drawn g (f * 9 + g): the rows r of f with
    a pixel g's row r leaves (a 32-bit mask, bit r)."""
    w = WIDTH // 2

    def shows(b):                           # (its pixels not pen 0)
        p = cpcref.mode0_pens(b)
        return (p[0] != 0, p[1] != 0)
    out = []
    for f in range(FRAMES):
        for g in range(FRAMES):
            m = 0
            for r in range(ROWS):
                old = data[(f * ROWS + r) * w:(f * ROWS + r + 1) * w]
                new = data[(g * ROWS + r) * w:(g * ROWS + r + 1) * w]
                if any(o and not n for a, b in zip(old, new) for o, n in zip(shows(a), shows(b))):
                    m |= 1 << r
            out.append(m)
    return out


def main(out, opq_out=None, cover_out=None):
    data = build()
    open(out, 'wb').write(data)
    print(f'car: {FRAMES} frames, {len(data)} bytes (art/car.aseprite)')
    if opq_out:
        lines = ['; Generated by tools/road/car.py: per frame (1-9), its rows with no pen 0',
                 '; (the longest run): first, count', 'car_opq:']
        opq = opaque_rows(data)
        assert all(n for _, n in opq), 'car.asm car_line: a frame with no opaque row'
        lines += ['    db %d,%d' % c for c in opq]
        open(opq_out, 'w').write('\n'.join(lines) + '\n')
    if cover_out:
        lines = ['; Generated by tools/road/car.py: per frame shown (0-8) and frame drawn',
                 '; over it, bit r: the old\'s row r has a pixel the new\'s leaves', 'car_cover:']
        for i, m in enumerate(cover(data)):
            lines.append('    db #%02X,#%02X,#%02X,#%02X     ; %d over %d' % (
                m & 0xFF, m >> 8 & 0xFF, m >> 16 & 0xFF, m >> 24, i % FRAMES, i // FRAMES))
        open(cover_out, 'w').write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3, 4):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
