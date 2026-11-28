#!/usr/bin/env python3
"""Constant tables for the road renderer (src/native/core.asm's), as rasm source:

  road_full       16 bytes: the Mode 0 byte with both pixels in pen n
                  (ROAD_FULL_RED: the road's edges', pen 13)
  road_line_addr  the screen address of the first CPC scanline of each of
                  the 50 pairs of the logic's lines shown (92-191; the others are
                  +&800, +&1000, +&1800)
  ROAD_INK_*      hardware colour numbers (gate array &40 | n)
  stage_ink_table the native game's (src/native/core.asm stage_inks): per
                  colour (--BBGGRR) its ink, for the stages' sky and road

and, for the car (src/native/car.asm; car_tables.asm):

  CAR_INK_*       the player car's inks (pens 9-14; tools/road/car.py)
  car_mask        256 bytes: per car byte, the bits of the road's pixels it
                  leaves (its pen 0 is transparent)

The stages' colours (stage_inks) from the course set's image
(tools/native/setimage.py: the set's colours and fades, at their places
in the image).

Usage: tables.py set.img road_tables.asm car_tables.asm
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'sprites'))
import cpcref  # noqa: E402

# firmware colour (0-26) -> hardware colour number
HARDWARE = [0x14, 0x04, 0x15, 0x1C, 0x18, 0x1D, 0x0C, 0x05, 0x0D, 0x16, 0x06, 0x17,
            0x1E, 0x00, 0x1F, 0x0E, 0x07, 0x0F, 0x12, 0x02, 0x13, 0x1A, 0x19, 0x1B,
            0x0A, 0x03, 0x0B]

# stage 0's road (firmware colours; the nearest matches merge the two road
# shades, so these are picked by hand)
INKS = {
    'SKY': 11,          # sky blue ($38)
    'LIT': 13,          # light road, grey ($2A)
    'DARK': 10,         # dark road, cyan ($29)
    'WHITE': 26,        # marks ($3F)
    'SAND': 25,         # pastel yellow ($2F)
}


# the player car's pens 9-14 (white and pastel yellow are the road's pens 7
# and 8): nearest CPC colours to the sprite palette's, the reds picked by
# hand
CAR_INKS = {
    9: 0,               # black ($00)
    10: 13,             # grey ($2A)
    11: 20,             # bright cyan: the traffic's and scenery's blues
                        # and cyan (tools/sprites/convert.py); the car's
                        # dark red ($01) is black
    12: 15,             # brown ($06): orange
    13: 6,              # red ($13): bright red
    14: 16,             # light red ($1B): pink
}


SPRITE_INK_15 = 18      # bright green (tools/sprites/convert.py)


# the stages' colours, as stage_road_colours takes them (6 bytes: the sky, the ground,
# the road lit and dark, its marks lit and unlit): each stage's start (the
# set image's bank 10 $BF5B: the demo's), the fades after each fork
# (stage_fades: per stage and branch its list in bank 5, a count, then a
# step's every 8) and the race's start (a plain road)
def stage_colours(rom):
    out = [tuple(rom[10 * 0x4000 + 0x3F5B + 6 * s:10 * 0x4000 + 0x3F61 + 6 * s]) for s in range(15)]
    for k in range(20):
        a = 5 * 0x4000 + (rom[0x52FB + 2 * k] | rom[0x52FC + 2 * k] << 8) - 0x8000
        out += [tuple(rom[a + 1 + 6 * j:a + 7 + 6 * j]) for j in range(rom[a] // 8)]
    return out + [(0x38, 0x2F, 0x2A, 0x2A, 0x3F, 0x2A)]


def lab(rgb):
    """sRGB (0-255) -> CIELAB"""
    lin = [v / 255 / 12.92 if v <= 10 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in rgb]
    xyz = [sum(m * v for m, v in zip(row, lin)) / w for row, w in
           (((0.4124, 0.3576, 0.1805), 0.95047), ((0.2126, 0.7152, 0.0722), 1.0),
            ((0.0193, 0.1192, 0.9505), 1.08883))]
    f = [t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116 for t in xyz]
    return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])


def stage_inks(rom):
    """Per colour (--BBGGRR) its firmware colour: the nearest (CIELAB),
    but a sky not the ink of a sprite pen (7-15: the horizon, the sprites
    and the HUD over it) that shows another colour if one is about as
    near (10), and a stage's lit and dark road never one (the one nearer
    its next moved); kept: stage 0's INKS's, and stage 4's violet sky mauve
    (CIELAB's blue leans to violet: bright blue, stage 3's, by a hair)."""
    import convert
    lab64 = [lab([((c >> s) & 3) * 85 for s in (0, 2, 4)]) for c in range(64)]
    cpc = [lab([min(255, 128 * v) for v in (i % 9 // 3, i // 9, i % 3)]) for i in range(27)]

    def far(c, i):
        return sum((a - b) ** 2 for a, b in zip(lab64[c], cpc[i])) ** 0.5

    def nearest(c, avoid=()):
        return min((i for i in range(27) if i not in avoid), key=lambda i: far(c, i))
    pen_ink = {7: INKS['WHITE'], 8: INKS['SAND'], **CAR_INKS, 15: SPRITE_INK_15}
    sprites = [(convert.PAL64[i], pen_ink[p]) for i, p in convert.PEN.items()
               if 0 < i < len(convert.PAL64)]
    used = stage_colours(rom)
    skies = {u[0] for u in used}
    pairs = {u[2:4] for u in used if u[2] != u[3]}
    ink = [nearest(c) for c in range(64)]
    kept = {0x38: INKS['SKY'], 0x2A: INKS['LIT'], 0x29: INKS['DARK'], 0x3F: INKS['WHITE'],
            0x2F: INKS['SAND'], 0x31: 5}
    for c in skies - set(kept):
        i = nearest(c, {k for s, k in sprites if s != c})
        if far(c, i) <= far(c, ink[c]) + 10:
            ink[c] = i
    for c, i in kept.items():
        ink[c] = i
    while True:
        same = [p for p in sorted(pairs) if ink[p[0]] == ink[p[1]]]
        if not same:
            break
        moves = []
        for c in set(same[0]) - set(kept):
            i = nearest(c, {ink[b] for a, b in pairs if a == c} | {ink[a] for a, b in pairs if b == c})
            moves.append((far(c, i) - far(c, ink[c]), c, i))
        _, c, i = min(moves)
        ink[c] = i
    return ink


def car_tables(out):
    lines = ['; Generated by tools/road/tables.py', '']
    for pen, ink in CAR_INKS.items():
        lines.append('CAR_INK_%d equ #%02X    ; firmware %d' % (pen, 0x40 | HARDWARE[ink], ink))
    lines.append('SPRITE_INK_15 equ #%02X    ; firmware %d: the sprites\' greens '
                 '(tools/sprites/convert.py)' % (0x40 | HARDWARE[SPRITE_INK_15], SPRITE_INK_15))
    lines += ['', '    align 256', 'car_mask:']
    mask = [(0 if b & 0xAA else 0xAA) | (0 if b & 0x55 else 0x55) for b in range(256)]
    for i in range(0, 256, 16):
        lines.append('    db ' + ','.join('#%02X' % m for m in mask[i:i + 16]))
    open(out, 'w').write('\n'.join(lines) + '\n')


def main(img_path, out, car_out):
    rom = open(img_path, 'rb').read()
    assert len(rom) == 0x40000, f'tables.py: {img_path}: not a set\'s image (tools/native/setimage.py)'
    lines = ['; Generated by tools/road/tables.py', '']
    for name, ink in INKS.items():
        lines.append('ROAD_INK_%s equ #%02X    ; firmware %d' % (name, 0x40 | HARDWARE[ink], ink))
    lines.append('ROAD_FULL_RED equ #%02X    ; road_full\'s pen %d: the road\'s edges (build.py: $18 + k)'
                 % (cpcref.mode0(cpcref.RED, cpcref.RED), cpcref.RED))
    lines += ['', 'road_full:']
    lines.append('    db ' + ','.join('#%02X' % cpcref.mode0(p, p) for p in range(16)))
    lines += ['', '    ifndef NATIVE_GAME          ; (the native game\'s are its own)', 'road_line_addr:']
    addrs = [cpcref.screen_address(4 * i) for i in range(cpcref.PAIRS)]
    for i in range(0, cpcref.PAIRS, 10):
        lines.append('    dw ' + ','.join('#%04X' % a for a in addrs[i:i + 10]))
    lines.append('    endif')
    inks = stage_inks(rom)
    lines += ['', '    ifdef NATIVE_GAME', 'stage_ink_table:        ; per colour byte (--BBGGRR) its ink']
    for i in range(0, 64, 16):
        lines.append('    db ' + ','.join('#%02X' % (0x40 | HARDWARE[k]) for k in inks[i:i + 16]))
    lines.append('    endif')
    open(out, 'w').write('\n'.join(lines) + '\n')
    car_tables(car_out)


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
