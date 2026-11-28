#!/usr/bin/env python3
"""The player car's rear wheels turning (the user's "make the rear wheels
separate sprites so that they turn"): their tread as sprites of their own
over the car's rear views (src/native/wheels.asm, in bank C5).

The rear views (car.bin, tools/road/car.py: frames 1-9, 40 x 32, a row a line
of the logic's, the native's two scanlines) draw each tyre black with grey tread bars
across it, a bar every third row (rows 18, 21 and 24 on the level frames 2,
5 and 8; a hill's frames a row lower (1, 4, 7: uphill) or higher (3, 6, 9);
their top a line higher or lower, so that the tyres are where they are on
the screen).  The tread zone (ZONE rows from the zone's first, 17 on the
level frames) is the tyre's inside between its rims; on a steer's frames
the bars are its own columns (the straight's 3 pixels each side, a turned
tyre's front 3 and back 2 or the other way round): two bytes a side, the
same in its three hill frames, with the zone's other pixels in them the
same on every row of the zone (a lit edge, the sidewall).

A phase w of the tread is the zone's bytes with its bars moved up (the
tyre's back seen from behind as it rolls forward): per steer a strip of
scanlines, the zone's scanline s at phase w its strip's s + w x STEP (a
style's: STEPS phases, STEP scanlines each).  Every byte of a strip has no
pen 0 (the wheels opaque, as the frames' are there: car_cover's and
car_opq's rows hold for every phase), and its phase 0 is the frame's own
(asserted: the loading screen's and the title card's car, frame 2
still).

The phase: the road's band phase as the picture shows it (src/native/
sprites.asm road_dphase's road_dshow, 0-5: in the game the native's own,
forward only, at most 2 a picture, still while the logic's is; n1's harness
and the arches' test the render state's rs_phase), w = road_dshow x STEPS
/ 6: the tread goes as the road's bands do, a band cycle a bar's.

Styles (STYLE: the user's A, bars; the three previewed on the car at
speeds and on the game's pictures, the wheels' work's preview.py):
  bars    the frames' bars, a row a step: 3 phases (w = road_dshow / 2)
  half    the frames' bars, a scanline a step: 6 phases (w = road_dshow;
          wheels.asm draws a row a step only)
  chevron chevrons pointing up instead of the bars, a row a step: 3 phases

Output (asm): WHEEL_* equates and wheel_strips: per steer its tread's
place (the left's first byte in the car's window, from the left's second
to the right's first, from the right's second back to the left's first),
then its strip a row a line (4 bytes: the left's two, the right's two).
Model: the same for the tests' models of a picture (n1_test.py,
arch_test.py).

Usage: wheels.py car.bin out.asm [style]
       wheels.py check car.bin [style]          the frames' zones as above
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cpcref  # noqa: E402

ROWS, WIDTH, FRAMES = 32, 40, 9
CAR_BYTE = 22                   # (the car's window's first byte: src/native/road.asm)
K, G = 9, 10                    # (black, grey: the tyre's pens)
ZONE0 = 17                      # the zone's first row on a level frame
ZONE = 8                        # rows
BARS = (1, 4, 7)                # the bars' rows in the zone at phase 0
SIDES = (range(0, 10), range(30, 40))   # (where a side's tread can be)
STYLES = {                      # (steps a cycle, scanlines a step)
    'bars': (3, 2),
    'half': (6, 1),
    'chevron': (3, 2),
}
STYLE = 'bars'
CHEVRON = {3: ('.G.', 'G.G'), 2: ('G.', '.G')}     # (a bar's two rows)


def frames(data):
    """car.bin's 9 frames: [f][row][x] pens."""
    out = []
    w = WIDTH // 2
    for f in range(FRAMES):
        img = []
        for r in range(ROWS):
            row = []
            for b in data[(f * ROWS + r) * w:(f * ROWS + r + 1) * w]:
                row += cpcref.mode0_pens(b)
            img.append(row)
        out.append(img)
    return out


def zone0(f):
    """Frame f's (0-8) zone's first row."""
    return ZONE0 + 1 - f % 3


def bar_cols(img, z0, xs):
    """The columns in xs grey on the bars' rows and black on the zone's
    others."""
    return [x for x in xs if all(img[z0 + r][x] == (G if r in BARS else K) for r in range(ZONE))]


def geometry(data):
    """Per steer (0 straight, 1 left, 2 right): per side (the bar columns,
    the first of its two bytes, the zone's 4 rows of pens there: its
    pixels with the bars black).  Asserted: the same in the steer's three
    frames, the zone's other pixels in those bytes the same on every row,
    no pen 0 there."""
    fr = frames(data)
    out = []
    for s in range(3):
        sides = []
        for xs in SIDES:
            got = None
            for h in range(3):
                f = 3 * s + h
                img, z0 = fr[f], zone0(f)
                cols = bar_cols(img, z0, xs)
                assert len(cols) >= 2 and cols == list(range(cols[0], cols[-1] + 1)), \
                    f'frame {f + 1}: the tread\'s bars at {cols}'
                b0 = cols[0] // 2
                assert cols[-1] // 2 <= b0 + 1, f'frame {f + 1}: bars {cols} past two bytes'
                plain = [img[z0 + r][2 * b0:2 * b0 + 4] for r in range(ZONE)]
                plain = [[K if 2 * b0 + i in cols else p for i, p in enumerate(row)] for row in plain]
                assert all(row == plain[0] for row in plain), f'frame {f + 1}: the zone\'s rows differ'
                assert 0 not in plain[0], f'frame {f + 1}: pen 0 in the tread\'s bytes'
                this = (cols, b0, plain[0])
                assert got is None or got == this, f'frame {f + 1}: not as the steer\'s others'
                got = this
            sides.append(got)
        out.append(sides)
    return out


def strip(geo, style=STYLE):
    """Per steer its strip: scanlines of [left 4 pens, right 4 pens] (the
    zone's scanline s at phase w: s + w x step)."""
    steps, step = STYLES[style]
    n = 2 * ZONE + (steps - 1) * step
    out = []
    for sides in geo:
        rows = []
        for sc in range(n):
            line = []
            for side, (cols, b0, plain) in enumerate(sides):
                px = list(plain)
                if style == 'chevron':
                    r = sc // 2                     # (a row: 0, 1 the chevron, 2 none)
                    k = (r - BARS[0] + 1) % 3       # (its tip a row above the bar)
                    if k < 2:
                        pat = CHEVRON[len(cols)][k]
                        if side == 0 and len(cols) == 2:
                            pat = pat[::-1]
                        for i, x in enumerate(cols):
                            if pat[i] == 'G':
                                px[x - 2 * b0] = G
                else:
                    on = (sc - 2 * BARS[0]) % 6 in (0, 1) if step == 1 else (sc // 2 - BARS[0]) % 3 == 0
                    if on:
                        for x in cols:
                            px[x - 2 * b0] = G
                line.append(px)
            rows.append(line)
        out.append(rows)
    return out


def phase_pens(geo, strips, f, w, style=STYLE):
    """Frame f's (0-8) zone at phase w: per scanline (0-15) per side (b0,
    4 pens)."""
    steps, step = STYLES[style]
    s = f // 3
    return [[(geo[s][side][1], strips[s][sc + w * step][side]) for side in (0, 1)] for sc in range(2 * ZONE)]


def check(data, style=STYLE):
    geo = geometry(data)
    st = strip(geo, style)
    fr = frames(data)
    steps, step = STYLES[style]
    if style != 'chevron':                  # phase 0 is the frames' own
        for f in range(FRAMES):
            for sc, sides in enumerate(phase_pens(geo, st, f, 0, style)):
                for b0, px in sides:
                    assert fr[f][zone0(f) + sc // 2][2 * b0:2 * b0 + 4] == px, f'frame {f + 1}: phase 0 not its own'
    for rows in st:
        assert all(0 not in px for line in rows for px in line)
    return geo, st


def asm(data, out, style=STYLE):
    geo, st = check(data, style)
    steps, step = STYLES[style]
    units = [rows[::step] for rows in st]         # (a row: its first scanline's, step 2)
    n = len(units[0])
    lines = [f'; Generated by tools/road/wheels.py ({style}): the rear wheels\' tread',
             f'WHEEL_ZONE      equ {ZONE0}             ; the zone\'s first row (a level frame\'s)',
             f'WHEEL_ROWS      equ {ZONE}',
             f'WHEEL_STEPS     equ {steps}              ; phases a cycle (road_dshow x {steps} / 6)',
             f'WHEEL_STEP      equ {step}              ; scanlines a phase (2: a strip\'s a row)',
             f'WHEEL_STRIP     equ {n}             ; a strip\'s rows (scanlines, step 1)',
             f'WHEEL_SSIZE     equ 3+4*WHEEL_STRIP ; a steer\'s bytes',
             'wheel_strips:                   ; per steer: its tread\'s place (the left\'s first byte',
             '                                ; in the window, the left\'s second to the right\'s',
             '                                ; first, the right\'s second back), its strip']
    for s, (sides, rows) in enumerate(zip(geo, units)):
        bl, br = sides[0][1], sides[1][1]
        lines.append(f'        db {CAR_BYTE + bl},{br - bl - 1},{br + 1 - bl}         ; '
                     f'{("straight", "left", "right")[s]}: bytes {bl}-{bl + 1}, {br}-{br + 1}')
        for line in rows:
            bs = [cpcref.mode0(px[2 * j], px[2 * j + 1]) for px in line for j in range(2)]
            lines.append('        db ' + ','.join(f'#{b:02X}' for b in bs))
    open(out, 'w').write('\n'.join(lines) + '\n')


class Model:
    """The wheels as src/native/wheels.asm draws them, for the tests' models of
    a picture (n1_test.py, arch_test.py): rows(f, top, dshow) -> per zone row
    (its line less FIRST_LINE, [(its byte in the car's window, the
    byte)]); none if the car's frame (0-8) has no zone whole on the car's
    lines."""
    FIRST_LINE, CAR_P0, LINES = 92, 34, 50      # (src/native/road.asm, car.asm)

    def __init__(self, data, style=STYLE):
        self.geo, st = check(data, style)
        self.steps, self.step = STYLES[style]
        assert self.step == 2                   # (wheels.asm: a row a step)
        self.rows_ = [[[(b0 + j, cpcref.mode0(px[2 * j], px[2 * j + 1]))
                        for (b0, _), px in zip(((sides[0][1], 0), (sides[1][1], 0)), line) for j in range(2)]
                       for line in rows[::2]] for sides, rows in zip(self.geo, st)]

    def rows(self, f, top, dshow):
        assert 0 <= dshow < 6
        y0 = top + ZONE0 + 1 - f % 3 - self.FIRST_LINE
        if not 2 * self.CAR_P0 <= y0 <= 2 * self.LINES - ZONE:
            return []
        w = dshow * self.steps // 6
        return [(y0 + r, self.rows_[f // 3][r + w]) for r in range(ZONE)]


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['check'] and len(a) in (2, 3):
        geo, st = check(open(a[1], 'rb').read(), *a[2:])
        for s, sides in enumerate(geo):
            print(('straight', 'left', 'right')[s], [(cols, b0) for cols, b0, _ in sides])
    elif len(a) in (2, 3):
        asm(open(a[0], 'rb').read(), *a[1:])
    else:
        raise SystemExit(__doc__)
