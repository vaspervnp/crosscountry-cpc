#!/usr/bin/env python3
"""The endings: the five goals' scenes as static screens (kind 5 of
tools/native/screens.py's packs), each a picture drawn for the CPC
(tools/native/sunset.py: the goal at sunset, the banner on the goal's own
posts), what moves over it each goal's run as frozen.py's endings have it.

The ending (states $12-$13) rewrites its name table once, as state
$13 starts, then keeps it: what moves is its sprites (the people), and a
few cells whose tiles change (the car's: B's taken apart, its hood and
boot opened, its wheels off, the two out of it as cells too; C's crowd of
people in front of it at the end).  So an ending's pack holds:
  the picture      sunset.py's (Mode 0, its firmware colours the pack's
                   inks; the speed's 0 the HUD's)
  the script       (src/native/ending.asm) per event the timer ($C10E)
                   it comes at + 1, its target, its value: a cell of the
                   car's rows (CAR_ROWS) whose image changed (its word: a
                   key of its own, drawn in the picture's pens): ours at
                   the times the ending changes its car's cells
                   (frozen.py's steps, OURS: B's roadster taken apart, sunset.py
                   apart, and the two beside it; C's village round it:
                   tools/sprites/people.py b_two, c_crowd)
  the keys         the changed cells' images; and the HUD's tiles (the
                   score's and the time's digits, the blank, the gear's
                   lamps: the code draws them from the game's variables,
                   as the race's HUD) the rally dash's (rally.py hud(): at 5/8,
                   HUD_COLS; their pens the pen map's 16-31, HUD_PENS)
  the code         src/native/ending.asm, at END_CODE
The sprites (the people) are people.py's, from the native's image (by
place: art/scenery.aseprite's ending sets, art/other.aseprite's car
frames), through end_pens to the inks nearest theirs.  The inks: 16,
frozen (data/endings.txt) as a statistic picked them (the picture's,
then the colours of the cells, the sprites and the HUD
that gained most by an ink of their own; the 16th black where it stopped
at 15); any other colour as the nearest ink.

The endings' runs (the timers of their steps, the gear's words) and the
inks are numbers frozen (frozen.py endings: data/endings.txt, the inks
fixed, by hand if the art changes; the frozen texts pinned by the
reference, reference.py, and what they show held by flow_script.py's
screens).

Usage: endings.py ram_vars.asm outdir    (screen_end0.bin ... screen_end4.bin:
       by the ending's stage, $C1F6 - 10)
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
import frozen  # noqa: E402
import screens  # noqa: E402
import sunset  # noqa: E402
import rally  # noqa: E402
from screens import Pack, ROWS, COLS, packed, zx0  # noqa: E402
from cpcref import mode0, mode0_pens  # noqa: E402
sys.path.insert(0, os.path.join(HERE, '..', 'sprites'))
import convert  # noqa: E402
import people  # noqa: E402

from tables import HARDWARE  # noqa: E402

KIND = 5
END_CODE, END_CODE2 = 0xC800 + 55, 0xC800 + 0x800   # (src/native/screen_pack.asm's: the code's parts)
END_CHUNKS, END_CHUNK5 = 5, 512  # (block 6 the sprites', block 5 past its first 512 bytes:
#                                  src/native/ending.asm END_PRE, END_CHUNK5)
HUD_TILES = [0x100] + list(range(0x1B2, 0x1BC)) + [0x1AA, 0x1AB, 0x1FA, 0x1FB]
HUD_COLS = {'digit': (0, 2, 3, 5, 7),  # (the rally dash's glyphs at 5/8: a digit's
            'L': (0, 2, 3, 4, 6),      # segments 3 wide in its black window, the
            'H': (0, 1, 3, 5, 6)}      # lamps' letters whole in their discs)
HUD_PENS = '.KogGWR'            # a HUD key's pens (rally.py's; '.' the band's black)
SPEED_CELL = 27                 # (the speed's digit as the car stopped: a 0)
CAR_ROWS = range(19, 24)        # the script's cells (the car's rows)
BLACK = 0
# ours at the frozen steps (frozen.py's): per step the roadster taken apart so
# far (sunset.py apart) and the people (people.py)
OURS = {1: [(0, people.b_two(1)), (1, people.b_two(2)), (2, people.b_two(3)),
            (3, people.b_two(4)), (3, people.b_two(5))],
        2: [(0, people.c_crowd())]}


def code(vars_path, src):
    """ending.asm assembled (with the logic's variables): (bytes, its symbols)."""
    with tempfile.TemporaryDirectory() as tmp:     # (removed after)
        with open(os.path.join(tmp, 'e.asm'), 'w') as f:
            f.write(f'        include "{os.path.abspath(vars_path)}"\n')
            f.write(f'        include "{os.path.abspath(src)}"\n')
        subprocess.run(['rasm', 'e.asm', '-I', os.path.abspath(os.path.dirname(src)),
                        '-ob', 'e.bin', '-s', '-os', 'e.sym'], cwd=tmp, check=True, capture_output=True)
        out = {}
        for line in open(os.path.join(tmp, 'e.sym')):
            f = line.split()
            if len(f) >= 2 and f[1].startswith('#'):
                out[f[0].lower()] = int(f[1][1:], 16)
        return open(os.path.join(tmp, 'e.bin'), 'rb').read(), out


def level_dist(a, b):
    la = (a // 9, a // 3 % 3, a % 3)
    lb = (b // 9, b // 3 % 3, b % 3)
    return sum((x - y) ** 2 for x, y in zip(la, lb))


def hud_keys():
    """The HUD's tiles (HUD_TILES) as the rally dash draws them (rally.py
    hud(): its digits, the blank, the gear's lamps) at 5/8 (HUD_COLS),
    their pens HUD_PENS' (the words' palette 1: the pen map's 16-31)."""
    g = rally.hud()
    slots = [(rally.BLANK, 'digit')] + [(d, 'digit') for d in range(10)] + [
        (rally.L_OFF, 'L'), (rally.L_ON, 'L'), (rally.H_ON, 'H'), (rally.H_OFF, 'H')]
    return {t: [[HUD_PENS.index(row[x]) for x in HUD_COLS[kind]] for row in g[s]]
            for t, (s, kind) in zip(HUD_TILES, slots)}


def hud_ink(v):
    """A HUD key's pen v: its firmware colour."""
    return BLACK if HUD_PENS[v] == '.' else convert.INKS[rally.PEN[HUD_PENS[v]]]


def stamp(px, figures):
    """People (people.py's pictures: [(rows, x, line)]) into px, a row on
    two lines, in their pens' inks."""
    for rows, x, line in figures:
        for j, row in enumerate(people.pens(rows)):
            for i, p in enumerate(row):
                if p:
                    px[line + 2 * j][x + i] = px[line + 2 * j + 1][x + i] = convert.INKS[p]


def scenes(k, timers):
    """Ending k's picture as its pack shows it (192 rows of 160 firmware
    colours: sunset.py's, the speed's 0 the HUD's) and the script's events
    (timer + 1, cell, its image: 8 rows of 5 firmware colours: B's roadster
    taken apart and the two beside it, C's village, at the frozen times,
    timers: frozen.py's steps)."""
    goal = sunset.GOALS[k]
    pic = sunset.picture(goal)
    zero = hud_keys()[HUD_TILES[1]]             # (cell 27, as the car stopped)
    r, c = divmod(SPEED_CELL, COLS)
    for y in range(8):
        pic[8 * r + y][5 * c:5 * c + 5] = [hud_ink(p) for p in zero[y]]
    ours = OURS.get(k, [])
    assert len(timers) == len(ours), f'ending {k}: the frozen {len(timers)} steps, ours {len(ours)}'

    def cell(px, i):
        r, c = divmod(i, COLS)
        return tuple(tuple(px[8 * r + y][5 * c:5 * c + 5]) for y in range(8))
    shown = {i: cell(pic, i) for i in range(ROWS * COLS) if i // COLS in CAR_ROWS}
    events = []
    for timer, (wreck, figures) in zip(timers, ours):
        px = sunset.picture(goal, wreck=wreck) if wreck else [row[:] for row in pic]
        stamp(px, figures)
        for i in sorted(shown):
            img = cell(px, i)
            if img != shown[i]:
                shown[i] = img
                events.append((timer, i, img))
    return pic, events


def ending(k, end_code, end_syms):
    e = frozen.endings()[k]
    pic, events = scenes(k, e['steps'])
    keys = hud_keys()
    # the inks: frozen (the picture's colours among them, sunset.py's: asserted)
    pens = e['inks']
    must = {f for row in sunset.picture(sunset.GOALS[k]) for f in row}
    assert must <= set(pens), f'ending {k}: the picture\'s colours {sorted(must - set(pens))} not its inks'
    near = {f: min(range(len(pens)), key=lambda i: level_dist(pens[i], f)) for f in range(27)}
    end_pens = bytearray(16)                    # per left pixel (bits #AA: 7 5 3 1 as 3 1 2 0,
    #                                             src/native/ending.asm end_render) its pen here
    for i in range(0xAB):
        if i & 0x55:
            continue
        q = mode0_pens(i)[0]
        if q in convert.INKS:
            end_pens[i >> 1 & 5 | i >> 4 & 0x0A] = mode0(near[convert.INKS[q]], 0)
    # the car's keys: their images in the picture's pens (the pen map's
    # 0-15 the identity: their words palette 0)
    free = (t for t in range(0x3FF, 0, -1) if t not in keys)
    by_image, script, shown = {}, [], {}
    for timer, i, img in events:
        img = tuple(tuple(near[f] for f in row) for row in img)
        r, c = divmod(i, COLS)
        if shown.get(i, tuple(tuple(near[f] for f in pic[8 * r + y][5 * c:5 * c + 5])
                              for y in range(8))) == img:
            continue
        shown[i] = img
        if img not in by_image:
            by_image[img] = next(free)
            keys[by_image[img]] = img
        script.append((timer, i, by_image[img]))
    # the picture
    blocks = [bytearray(ROWS * 80) for _ in range(8)]
    for y in range(ROWS * 8):
        blocks[y & 7][(y >> 3) * 80:(y >> 3) * 80 + 80] = bytes(
            mode0(near[pic[y][2 * j]], near[pic[y][2 * j + 1]]) for j in range(80))
    pack = Pack()
    head = pack.chunks[0]
    gear_hi = e['gear']
    code_bytes = bytearray(end_code[:end_syms['end_code_end'] - END_CODE])
    code2 = end_code[END_CODE2 - END_CODE:end_syms['end_code2_end'] - END_CODE]
    at = end_syms['end_gear_hi'] - (screens.PACK_AT + screens.HEAD)
    code_bytes[at:at + 2] = gear_hi
    at = end_syms['end_pens'] - (screens.PACK_AT + screens.HEAD)
    code_bytes[at:at + len(end_pens)] = end_pens
    assert pack.add(bytes(code_bytes)) == screens.PACK_AT + screens.HEAD == END_CODE
    assert len(pack.chunks) == 1                # (its second part: the next chunk's first)
    pack.chunks.append(bytearray(code2))
    head[0] = KIND
    inks = [HARDWARE[f] | 0x40 for f in pens] + [HARDWARE[0] | 0x40] * (17 - len(pens))
    head[1:18] = bytes(inks[:16] + [HARDWARE[0] | 0x40])
    rows = b''.join(bytes(blocks[k][r * 80:r * 80 + 80]) for r in range(ROWS) for k in range(8))
    piece = screens.PIECE_ROWS * 640
    for n in range(ROWS // screens.PIECE_ROWS):
        a = pack.add(zx0(rows[n * piece:(n + 1) * piece]))
        head[18 + 2 * n:20 + 2 * n] = a.to_bytes(2, 'little')
    head[42:44] = pack.add(zx0(bytes(1536))).to_bytes(2, 'little')   # (no words)
    # the pen map: 0-15 the identity (the car's keys), 16-31 the HUD's keys'
    # pens (HUD_PENS: the rally dash's)
    penmap = bytes(mode0(c if c < 16 else near[hud_ink(c - 16)] if c - 16 < len(HUD_PENS) else 0, 0)
                   for c in range(32))
    head[48:50] = pack.add(penmap).to_bytes(2, 'little')
    keylist, placed = bytearray(), {}
    for t in sorted(keys):
        data = packed(keys[t])
        if data not in placed:
            placed[data] = pack.add(data)
        keylist += t.to_bytes(2, 'little') + placed[data].to_bytes(2, 'little')
    head[44:46] = pack.add(bytes(keylist)).to_bytes(2, 'little')
    head[46:48] = len(keys).to_bytes(2, 'little')
    head[50:52] = (0).to_bytes(2, 'little')    # (the sprites: ending.asm's)
    head[52] = 0
    script.sort(key=lambda e: -e[0])            # (the timer counts down)
    data = b''.join(t.to_bytes(2, 'little') + a.to_bytes(2, 'little') + w.to_bytes(2, 'little')
                    for t, a, w in script) + bytes(2)
    head[53:55] = pack.add(data).to_bytes(2, 'little')
    out = pack.image()
    if len(pack.chunks) > END_CHUNKS or len(pack.chunks) == END_CHUNKS and len(pack.chunks[-1]) > END_CHUNK5:
        raise SystemExit(f'endings.py: ending {k}: chunks of {[len(c) for c in pack.chunks]} bytes (block 6 '
                         f'the sprites\', block 5 past its first {END_CHUNK5}: src/native/ending.asm '
                         f'END_PRE, END_NEW)')
    return out, (blocks, pens), (len(script), len(keys), sum(len(c) for c in pack.chunks), len(pack.chunks))


def main(vars_path, outdir):
    src = os.path.join(HERE, '..', '..', 'src', 'native', 'ending.asm')
    end_code, end_syms = code(vars_path, src)
    for k in range(len(ROUTES)):
        assert frozen.endings()[k]['route'] == ROUTES[k]
        data, (blocks, pens), info = ending(k, end_code, end_syms)
        open(os.path.join(outdir, f'screen_end{k}.bin'), 'wb').write(data)
        print(f'ending {k}: {info[0]} events, {info[1]} keys, {info[2]} bytes in {info[3]} chunks, '
              f'{len(pens)} inks')
        if os.environ.get('ENDINGS_PREVIEW'):
            sys.path.insert(0, os.path.join(HERE, '..', 'sprites'))
            screens.preview(blocks, pens, os.path.join(os.environ['ENDINGS_PREVIEW'],
                                                       f'end{k}.png'))


ROUTES = ('LLLL', 'RLLL', 'RRLL', 'RRRL', 'RRRR')   # (stages 10-14: their R's)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
