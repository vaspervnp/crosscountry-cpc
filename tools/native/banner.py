#!/usr/bin/env python3
"""The start banner (src/native/banner.asm): the start line's banner (a
cloth, two poles), shown under the HUD, drawn for the CPC:
art/banner.aseprite (92 x 14, a pixel a CPC pixel, a row a line of the
logic's; the race's pens, drawn as they are:
its pen 0 the sky's), at x 18-109 (bytes 9-54) of line pairs 9-15, at full
vertical resolution as the HUD's: its rows 2k and 2k + 1 on pair 9 + k's
scanlines 0-1 and 2-3.  Its last row holds the poles' tops (x 0-3 and
88-91): the poles under it are their two bytes.

CROSS COUNTRY's (design C, "Toy box"): a red cloth, black edged, its top
corners rounded, its top edge lit, chequered flags at its ends, START in
the loading screen's title's chunky letters (cream, a black outline, a red
block); the poles grey and white.  `write` draws it into the art
(design()), the art the build reads.

Its rows 0, 2, .. 12 (the first rows) are in the screens' tails with its
code (banner.asm); rows 1, 3, .. 13 (the second rows) come with stage 0's
horizon (into_horizon, tools/native/horizon.py), in T4-T7 where its images
end (every start reads it: stage_objects).

Writes banner_data.asm: per pair its first row (a macro, BAN_BYTES<pair>:
rasm's names are case-insensitive, its label is ban_row<pair>), where its
second row is (BAN_ODD<pair>), the poles' bytes, its place (BAN_P0, BAN_X,
the poles' bytes and ends: BAN_PL, BAN_PL1, BAN_PR, BAN_PR1); and asserts
the core's values the flows' test reads (CORE).

Usage: banner.py banner_data.asm
       banner.py write
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sprites'))
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
import art  # noqa: E402
import cpcref  # noqa: E402

ART = os.path.join(art.ART, 'banner.aseprite')
W, H = 92, 14                   # (pixels; rows: the logic's lines)
P0 = 9                          # its first line pair (pair 8 the sky's: the HUD's digits)
X = 9                           # its first byte (x 18: centred on the road)
PL, PL1 = X, 26                 # the left pole's byte, the pair after it (its flag under it)
PR, PR1 = X + W // 2 - 2, 28    # the right one's (the crowd's heads under it)
STAGE = 0                       # the start line's horizon (horizon.py)
HZ_T = 0x8640                   # (src/native/horizon.asm: T k at + k * #800)
HZ_AT = 228                     # the second rows in T4-T7: past the stage's
IMAGES = HZ_AT // 4             # images (horizon.py: 4 bytes each, 57 at most)
HZ_ROWS = ((4, 0), (5, 0), (5, 1), (6, 0), (6, 1), (7, 0), (7, 1))   # per pair: T, its
                                # 46 bytes' place there
POLE = 4                        # (a pole's pixels)
# the core's values the flows' test reads (tools/native/flow_test.py Banner:
# the sym has no equs), banner_data.asm asserting them
TK_LIGHT = 1                    # (texts.asm txt_kind's: the lights shown)
TXT_SHOWN = HZ_T + 0x800 + 54   # (texts.asm txt_shown: per screen, A then B, 3 bytes)
HZ_MAGIC = HZ_T + 57            # (horizon.asm: stage 0's horizon in, the second rows)
HZ_MAGIC_V = 0xC35A
CRTC_A = 0x20                   # (core.asm: shown, flip for screen A)
CORE = (('TK_LIGHT', TK_LIGHT), ('txt_shown', TXT_SHOWN), ('HZ_T', HZ_T), ('HZ_MAGIC', HZ_MAGIC),
        ('HZ_MAGIC_V', HZ_MAGIC_V), ('CRTC_A', CRTC_A))


# the design: START's chunky letters (8 x 8, stems 2 pixels, bars 2 rows), the
# pens
START = {
    'S': ['.#######', '########', '##......', '#######.', '.#######', '......##', '########', '#######.'],
    'T': ['########', '########', '...##...', '...##...', '...##...', '...##...', '...##...', '...##...'],
    'A': ['.######.', '########', '##....##', '########', '########', '##....##', '##....##', '##....##'],
    'R': ['#######.', '########', '##....##', '########', '#######.', '##..##..', '##...##.', '##....##'],
}
CLEAR, CREAM, WHITE, BLACK, GREY, RED, PINK = 0, 8, 7, 9, 10, 13, 14
POLE_TOP = (BLACK, WHITE, GREY, BLACK)
BLOCK = ((1, 1),)                       # (the letters' red block: down right)


def design():
    """The banner: H rows of W pens.  CROSS COUNTRY's toy cloth (design C):
    red, black edged, its top corners rounded (the sky through them), its
    top edge lit (pink, a white glint at the left), chequered flags at its
    ends, START in the loading screen's title's letters (tools/native/
    splash.py: cream, their top row white, a black outline, a red block
    down and right)."""
    px = [[RED] * W for _ in range(H)]
    for x in range(W):
        px[0][x] = px[H - 1][x] = BLACK
        px[1][x] = PINK
    for y in range(H):
        px[y][0] = px[y][W - 1] = BLACK
    for x, y in ((0, 0), (1, 0), (0, 1), (W - 1, 0), (W - 2, 0), (W - 1, 1)):
        px[y][x] = CLEAR
    px[1][1] = px[1][W - 2] = BLACK
    px[1][2] = WHITE
    for x0 in (3, W - 11):                      # the chequered flags
        for y in range(3, H - 3):
            for x in range(x0, x0 + 8):
                px[y][x] = BLACK if ((x - x0) // 2 + (y - 3) // 2) % 2 else WHITE
    face, x = set(), 0
    for ch in 'START':
        face |= {(x + i, y) for y, r in enumerate(START[ch]) for i, c in enumerate(r) if c == '#'}
        x += len(START[ch][0]) + 3
    x0 = (W - (x - 3) - 1) // 2
    face = {(a + x0, b + 3) for a, b in face}
    block = {(a + dx, b + dy) for a, b in face for dx, dy in BLOCK} - face
    body = face | block
    for a, b in body:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if (a + dx, b + dy) not in body:
                    px[b + dy][a + dx] = BLACK
    for a, b in block:
        px[b][a] = RED
    for a, b in face:
        px[b][a] = WHITE if b == 3 else CREAM
    for k, p in enumerate(POLE_TOP):            # the poles' tops
        px[H - 1][k] = px[H - 1][W - POLE + k] = p
    return px


def write():
    art.write_aseprite(ART, W, H, [p for row in design() for p in row], 8, (W, H))
    print(f'art/banner.aseprite: {W} x {H}')


def pens():
    """The art's rows (H of W pens)."""
    w, h, px = art.read_aseprite(ART)
    assert (w, h) == (W, H), f'{ART}: {w} x {h}, not {W} x {H}'
    assert all(p == 0 or 7 <= p <= 15 for p in px), f'{ART}: a pen not 0 or 7-15 (the sprites\')'
    return [px[W * y:W * (y + 1)] for y in range(H)]


def rows():
    """(first rows, second rows): per pair its rows 2k and 2k + 1, W // 2
    bytes each."""
    rs = [bytes(cpcref.mode0(r[2 * j], r[2 * j + 1]) for j in range(W // 2)) for r in pens()]
    return rs[0::2], rs[1::2]


def pole():
    """A pole's two bytes: the last row's first pixels (the right pole's
    top as the left's)."""
    last = pens()[-1]
    assert last[:POLE] == last[W - POLE:], f'{ART}: the poles\' tops differ'
    return bytes(cpcref.mode0(last[j], last[j + 1]) for j in range(0, POLE, 2))


def odd_at(k):
    """Pair P0 + k's second row's address (in T4-T7)."""
    t, j = HZ_ROWS[k]
    at = HZ_T + 0x800 * t + HZ_AT + W // 2 * j
    assert at >> 8 == (at + W // 2 - 1) >> 8      # (banner.asm: no row crosses a page)
    return at


def into_horizon(streams):
    """Stage STAGE's 8 streams (horizon.py stage) with the second rows past
    its images (none there: zeros)."""
    out = list(streams)
    for k, row in enumerate(rows()[1]):
        t, j = HZ_ROWS[k]
        s = bytearray(out[t])
        at = HZ_AT + len(row) * j
        assert len(s) >= at + len(row) and not any(s[at:at + len(row)])
        s[at:at + len(row)] = row
        out[t] = bytes(s)
    return out


def main(out):
    first, second = rows()
    lines = ['; generated by tools/native/banner.py: the start\'s banner (art/banner.aseprite)',
             f'BAN_P0          equ {P0}',
             f'BAN_X           equ {X}',
             f'BAN_PL          equ {PL}',
             f'BAN_PL1         equ {PL1}',
             f'BAN_PR          equ {PR}',
             f'BAN_PR1         equ {PR1}',
             f'BAN_W           equ {W // 2}',
             f'BAN_PAIRS       equ {len(first)}',
             'BAN_POLE0       equ #%02X' % pole()[0],
             'BAN_POLE1       equ #%02X' % pole()[1]]
    for k in range(len(first)):
        lines.append(f'{"BAN_ODD" + str(P0 + k):16s}equ #{odd_at(k):04X}     ; (its second row: stage {STAGE}\'s horizon)')
    lines.append('        ; (the flows\' test\'s: banner.py CORE)')
    lines += [f'        assert {n} == #{v:X}' for n, v in CORE]
    for k, row in enumerate(first):
        lines += [f'macro BAN_BYTES{P0 + k}',
                  '        db ' + ','.join(f'#{b:02X}' for b in row[:23]),
                  '        db ' + ','.join(f'#{b:02X}' for b in row[23:]),
                  'mend']
    open(out, 'w').write('\n'.join(lines) + '\n')
    print(f'{W} x {H}: {len(first)} pairs, {sum(map(len, first))} bytes here, '
          f'{sum(map(len, second))} with the horizon')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    if sys.argv[1] == 'write':
        write()
    else:
        main(*sys.argv[1:])
