#!/usr/bin/env python3
"""The arches (src/native/arch.asm): the stages 2a and C have arches
over the road on their straights (course objects of type $1E, ro_arch_step:
sizes 9 far .. 1 near by the distance gone, ro_arch, 6 steps a size; arch_tiles
writes sizes 9-2 into its name table, v_arches_on on between two type $1C), a
few in a row.  CROSS COUNTRY's: the town's of whitewashed stone under a
coping of red tiles (its houses'); the tulips' a white wooden frame grown
over with leaves and tulips, on flower boxes; the stages' scenery's style
(B: no outlines, lit from the upper left, an in-between tone the art's
checker).

Per size an arch over the road's centre, its feet where the road is about
1.7 times narrower (the road's half width at line pair p ~2 (p - 18)
bytes), its half span the logic's (2's under the screen's edges, on), in
bytes (2 pixels) and line pairs: a byte and a pair are square.  The near
ones on the window (DEEP: 5, 6) seen in depth (traced: opening()): the
pillars' inner sides and the arch's underside as far as its back face
(smaller towards the road's vanishing point, pair 18) or the road; the
others their front face to the opening.  A row of it (from pair 10, the HUD over 0-9)
is its front face from -O to -I (bytes from its centre), its inner side to
-Ib, the opening, then the same mirrored; the bands (the coping, the
impost, the plinth) a byte wider (O + 1).  Its parts' tones (TONES:
scenery.py's letters, 4 rows by 4 pixels, a row's two bytes the same: one
byte a line pair, by the pair & 3) a design's own (DESIGNS: per part the
left half's outer edge, face, inner edge, inner side; the right's: the
edges not drawn, arch.asm's two pieces a half, its face and inner side).

  png out.png      the sizes on the two stages' pictures (a CPC pixel 4 x 2;
                   BACK=town.png,tulips.png: the emulator's shots of them)
  asm out.asm      the data arch.asm draws from

Usage: arches.py png out.png
       arches.py asm out.asm
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sprites'))
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
from cpcref import mode0  # noqa: E402
from scenery import TONE  # noqa: E402

SIZES = (9, 8, 7, 6, 5, 4, 3, 2)        # (drawn far first; arch_on's bits 7-0)
HALF = {9: 4, 8: 8, 7: 12, 6: 20, 5: 28, 4: 44, 3: 64, 2: 80}  # half span (bytes)
FEET = {9: 19, 8: 20, 7: 21, 6: 23, 5: 26, 4: 30, 3: 36, 2: 41}  # the last line pair
TOP = 10                                # (the HUD over pairs 0-9)
VP = 18                                 # the road's vanishing line pair
DEPTH = 0.015                           # its depth: the back face 1 / (1 + DEPTH * scale)
LINES, SCR_W = 50, 64
# the parts, as arch.asm takes them: a row's (I, Ib) none (0, 0: 0-1),
# one a group (2-4), an arch's the first row's then its steps (5: a byte,
# I's in the high nibble); the bands a byte wider
PARTS = ('beam', 'cope', 'pillar', 'impost', 'plinth', 'arch')
NONE = ('beam', 'cope')
BANDS = ('cope', 'impost', 'plinth')
DI = {'impost': 1, 'plinth': 1}         # (the bands into the opening)
DEEP = set(int(x) for x in os.environ.get('ARCH_DEEP', '5,6').split(',') if x)   # (the sizes seen in depth)


def frame(s):
    """Size s's front face: (O, Si, spring, crown, top, intrados(y))."""
    o = HALF[s]
    si = o - max(2, round(0.2 * o))
    f = FEET[s] + 1                     # (its feet's bottom edge)
    spring = f - max(2, round(0.3 * o))
    rise = max(1, round(0.5 * si))
    crown = spring - rise
    top = crown - max(1, round(0.15 * o)) - (1 if o >= 20 else 0)
    r = (si * si + rise * rise) / (2 * rise)

    def intrados(y):                    # (its half width at y: 0 above the crown)
        if y >= spring:
            return si
        if y <= crown:
            return 0
        return math.sqrt(max(0.0, r * r - (crown + r - y) ** 2))
    return o, si, spring, crown, top, intrados


def opening(s, x, y):
    """Byte x (from the centre: its middle x + 0.5), pair y (y + 0.5) of size
    s: 'front', 'open', or what of its inside the eye meets ('side' the
    pillar's inner side, 'soffit' the arch's underside)."""
    o, si, spring, crown, top, intrados = frame(s)
    f = FEET[s] + 1
    k = 1 / (1 + DEPTH * (f - VP))
    xc, yc = x + 0.5, y + 0.5
    if not (abs(xc) < intrados(yc) and yc > crown):
        return 'front'
    n = 64
    for i in range(1, n + 1):           # (into it: the front face's scale over
        t = 1 + (1 / k - 1) * i / n     # the depth's, 1 .. 1 / k)
        xf, yf = xc * t, VP + (yc - VP) * t
        if yf >= f:
            return 'open'               # (the road)
        if not (abs(xf) < intrados(yf) and yf > crown):
            return 'side' if yf >= spring else 'soffit'
    return 'open'


def shape(s):
    """Size s's rows from TOP: (pair, part, I, Ib), the bands' I theirs."""
    o, si, spring, crown, top, intrados = frame(s)
    ncope = 1 if o < 20 else 2
    out = []
    for y in range(max(TOP, math.floor(top)), FEET[s] + 1):
        kinds = [opening(s, x, y) for x in range(o)]
        nf = next((i for i, k in enumerate(kinds) if k == 'front'), o)
        nb = next((i for i, k in enumerate(kinds) if k != 'open'), o)
        assert all(k == 'front' for k in kinds[nf:]) and nb <= nf, (s, y, kinds)
        if y < top + ncope:
            part = 'cope'
        elif nf == 0:
            part = 'beam'
        elif y + 0.5 < spring:
            part = 'arch'
        elif y == math.floor(spring) and o >= 12:
            part = 'impost'
        elif y == FEET[s] and o >= 8:
            part = 'plinth'
        else:
            part = 'pillar'
        nf -= DI.get(part, 0)
        nb = min(nb, nf)                # (a band over the opening's edge)
        if s not in DEEP:
            nb = nf                     # (no inner side: its face to the opening)
        assert (nf == 0) == (part in NONE) and HALF[s] + (part in BANDS) - nf >= 2, (s, y, part)
        out.append((y, part, nf, nb))
    assert all(b[3] >= a[3] - 1 for k, a in enumerate(out) for b in out[k:]), s   # (arch.asm's: a row
    return out                          # off by more, the rest off too)


def groups(s):
    """Size s's rows as arch.asm reads them: per group part * 32 + rows,
    then (I, Ib): none, the group's, or an arch's first row's then a byte a
    row its steps (I's, Ib's: 0-15); #FF."""
    out, rows = [], shape(s)
    i = 0
    while i < len(rows):
        part = rows[i][1]
        n = 1
        while i + n < len(rows) and n < 31 and rows[i + n][1] == part and (
                part == 'arch' or rows[i + n][2:] == rows[i][2:]):
            n += 1
        out.append(PARTS.index(part) * 32 + n)
        if part not in NONE:
            out += rows[i][2:]
        if part == 'arch':
            for a, b in zip(rows[i:i + n - 1], rows[i + 1:i + n]):
                di, db = b[2] - a[2], b[3] - a[3]
                assert 0 <= di < 16 and 0 <= db < 16, (s, a, b)
                out.append(di << 4 | db)
        i += n
    return bytes(out + [0xFF])


# the tones: 4 line pairs (& 3) by 4 pixels (2 bytes: the one at an even
# distance from the centre first), scenery.py's letters (their checker by
# the pixel's place)
TONES = {
    # the town: whitewashed stone in courses, red tiles
    'stone': ('WWWW', 'WWWW', 'WWWW', 'gggg'),
    'white': ('WWWW',) * 4,
    'pale': ('gggg',) * 4,
    'grey': ('GGGG',) * 4,
    'deep': ('hhhh',) * 4,
    'tiles': ('RRRR',) * 4,
    'lit tiles': ('oooo',) * 4,
    'eave': ('rrrr',) * 4,
    # the tulips: leaves, the white frame, tulips, flower boxes
    'leaves': ('NNNN', 'lNlN', 'NNNN', 'dNdN'),
    'green': ('NNNN',) * 4,
    'shady': ('dddd',) * 4,
    'deep leaves': ('kkkk',) * 4,
    'tulips': ('RNRN', 'NNNN', 'YNYN', 'NPNP'),
    'box': ('OOOO',) * 4,
    'lit box': ('yyyy',) * 4,
    'box shade': ('bbbb',) * 4,
}
# per part: left (outer edge, face, inner edge, inner side), then the
# right's inner side, inner edge, outer edge (the faces' the same)
DESIGNS = {
    'town': {
        'beam': ('white', 'stone', 'stone', 'deep', 'grey', 'stone', 'pale'),
        'pillar': ('white', 'stone', 'white', 'grey', 'pale', 'pale', 'pale'),
        'arch': ('white', 'stone', 'white', 'deep', 'grey', 'pale', 'pale'),
        'cope': ('lit tiles', 'tiles', 'tiles', 'deep', 'grey', 'tiles', 'eave'),
        'impost': ('white', 'pale', 'pale', 'grey', 'pale', 'pale', 'grey'),
        'plinth': ('pale', 'grey', 'grey', 'grey', 'pale', 'grey', 'deep'),
    },
    'tulips': {
        'beam': ('white', 'leaves', 'leaves', 'deep leaves', 'shady', 'leaves', 'pale'),
        'pillar': ('white', 'leaves', 'white', 'shady', 'green', 'pale', 'pale'),
        'arch': ('white', 'leaves', 'white', 'deep leaves', 'shady', 'pale', 'pale'),
        'cope': ('tulips', 'tulips', 'tulips', 'deep leaves', 'shady', 'tulips', 'tulips'),
        'impost': ('white', 'white', 'white', 'shady', 'green', 'pale', 'pale'),
        'plinth': ('lit box', 'box', 'box', 'box shade', 'box', 'box', 'box shade'),
    },
}
STAGES = {1: 'town', 12: 'tulips'}      # (v_stage: the attract demo's 1)


def tone_bytes(name):
    """A tone's 4 bytes: per line pair & 3 its byte (a row's 4 pixels two
    of the same byte: arch.asm fills a piece with one)."""
    out = []
    for r, row in enumerate(TONES[name]):
        px = [TONE[ch](i, r) if callable(TONE[ch]) else TONE[ch] for i, ch in enumerate(row)]
        assert mode0(px[0], px[1]) == mode0(px[2], px[3]), (name, r)
        out.append(mode0(px[0], px[1]))
    return bytes(out)


def runs(s, part, i, ib, design):
    """A row's runs, the left half's then the right's, outside in: (length,
    tone); its outer half span.  Its face one tone (the design's edges not
    drawn: arch.asm's two pieces a half)."""
    o = HALF[s] + (part in BANDS)
    t = DESIGNS[design][part]
    left = ((o - i, t[1]), (i - ib, t[3]))
    right = ((o - i, t[1]), (i - ib, t[4]))
    return o, left, right


def draw(screen, s, dx, design):
    """Size s's arch onto screen (LINES rows of SCR_W bytes) at the shift dx
    (bytes), as arch.asm draws it; -> the pairs drawn on."""
    c = 32 + dx
    drawn = set()
    for y, part, i, ib in shape(s):
        o, left, right = runs(s, part, i, ib, design)
        for side, rr in ((0, left), (1, right)):
            x = -o                      # (from the centre, outside in;
            for n, t in rr:             # the right half mirrored)
                for j in range(x, x + n):
                    sx = c + j if side == 0 else c - 1 - j
                    if 0 <= sx < SCR_W:
                        screen[y][sx] = tone_bytes(t)[y & 3]
                        drawn.add(y)
                x += n
    return drawn


T5_ROOM = 0x12B                         # (ARCH_T5: after the car's big frames, to TXT_C5)
T5_CODE = 0x2F                          # (its end: arch.asm's arch_xrf, arch_xr)
R5_ROOM = 0xE0                          # (ARCH_R5: after the texts, to DEPTH_AT)
R5_CODE = 0x9D                          # (its end: arch.asm's arch_dput to arch_fill)


def asm(path):
    """arch_data.asm: the far sizes' records that fit after the code's first
    block (its feet's pair, its first row, its half span, its groups); at
    ARCH_T5 the tones (4 bytes each, in one page), more records, per size
    9-2 its record's address and its feet's rs_scroll; at ARCH_R5 per stage
    its parts (5 bytes: 1 for a band, then its pieces' tones' low bytes:
    the face, the left's inner side, the right's, the face) and the near
    sizes' records (as many as there is room for, far first; T5_CODE,
    R5_CODE left after them)."""
    names = sorted({t for d in DESIGNS.values() for p in d.values() for t in p})
    recs = {s: bytes((shape(s)[0][0], HALF[s])) + groups(s) for s in SIZES}
    t5, r5, c5 = [], [], []
    names = sorted({t for d in DESIGNS.values() for p in d.values() for t in (p[1], p[3], p[4])})
    room = [T5_ROOM - 4 * len(names) - 3 * len(SIZES) - T5_CODE, R5_ROOM - 5 * len(PARTS) * len(DESIGNS) - R5_CODE]
    for s in SIZES:
        for k, blk in enumerate((t5, r5)):
            if (not blk or blk[-1] == SIZES[SIZES.index(s) - 1]) and len(recs[s]) <= room[k] and \
                    (k == 0 or not c5) and (k == 1 or not r5):
                blk.append(s)
                room[k] -= len(recs[s])
                break
        else:
            c5.append(s)

    def rec(s):
        return [f'arch_s{s}:', '        db ' + ','.join(str(b) for b in recs[s][:2]),
                '        db ' + ','.join(f'#{b:02X}' for b in recs[s][2:])]
    out = ['; tools/native/arches.py: the arches\' data (src/native/arch.asm)', '']
    for s in c5:
        out += rec(s)
    out += ['arch_c5_end:', '        assert arch_c5_end <= CAR_C5', '',
            '        org ARCH_T5,ARCH_PHYS2', 'arch_t5_start:', 'arch_tones:']
    for n in names:
        out.append(f'        db {",".join(f"#{b:02X}" for b in tone_bytes(n))}   ; {n}')
    out.append('        assert arch_tones>>8 == ($-1)>>8')
    for s in t5:
        out += rec(s)
    out += ['arch_sizes:', '        dw ' + ','.join(f'arch_s{s}' for s in SIZES),
            'arch_feet:              ; (rs_scroll at each one\'s feet: its low byte)',
            '        db ' + ','.join(f'(rs_scroll+{FEET[s]})&#FF' for s in SIZES),
            'arch_t5_end:', f'T5_ROOM equ #{T5_ROOM:03X}', '        assert arch_t5_end <= ARCH_T5+T5_ROOM', '',
            '        org ARCH_R5,ARCH_PHYS3', 'arch_r5_start:']
    for d in ('town', 'tulips'):
        out.append(f'arch_{d}:')
        for p in PARTS:
            t = DESIGNS[d][p]
            out.append(f'        db {int(p in BANDS)},' + ','.join(
                f'(arch_tones+{4 * names.index(x)})&#FF' for x in (t[1], t[3], t[4], t[1])) + f'   ; {p}')
    for s in r5:
        out += rec(s)
    out += ['arch_r5_end:', f'R5_ROOM equ #{R5_ROOM:02X}',
            f'        assert arch_r5_end+{R5_CODE} <= ARCH_R5+R5_ROOM']
    open(path, 'w').write('\n'.join(out) + '\n')


def rgb(ink):
    g, rest = divmod(ink, 9)
    r, b = divmod(rest, 3)
    return tuple((0, 128, 255)[v] for v in (r, g, b))


def png(path):
    """Each size at shifts 0, 12 and -40 on a picture of each stage (a CPC
    pixel 4 x 2), its window as the emulator shows it."""
    from PIL import Image
    sys.path.insert(0, HERE)
    import convert
    from cpcref import mode0_pens
    pen = {q: rgb(i) for q, i in convert.INKS.items()}
    back = os.environ.get('BACK', '').split(',')
    shots = []
    for k, (st, design) in enumerate(sorted(STAGES.items())):
        bg = Image.open(back[k]).convert('RGB').crop((128, 72, 640, 472)) if len(back) > k and back[k] else None
        for s in SIZES:
            for dx in (0, 12, -40):
                scr = [[None] * SCR_W for _ in range(LINES)]
                draw(scr, s, dx, design)
                im = bg.copy() if bg else Image.new('RGB', (512, 400), (128, 255, 255))
                for y in range(LINES):
                    for x in range(SCR_W):
                        if scr[y][x] is not None:
                            for q, p in enumerate(mode0_pens(scr[y][x])):
                                im.paste(pen[p], (8 * x + 4 * q, 8 * y, 8 * x + 4 * q + 4, 8 * y + 8))
                shots.append(im)
    cols = 3
    out = Image.new('RGB', (cols * 520, (len(shots) + cols - 1) // cols * 408), (24, 24, 28))
    for i, im in enumerate(shots):
        out.paste(im, ((i % cols) * 520, (i // cols) * 408))
    out.save(path)


def main(cmd, *rest):
    if cmd == 'png' and len(rest) == 1:
        png(rest[0])
    elif cmd == 'asm' and len(rest) == 1:
        asm(rest[0])
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
