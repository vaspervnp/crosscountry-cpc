#!/usr/bin/env python3
"""The pictures' layouts, a course set's own, its text the source.

bank 3's $8000-$894C: a word a picture $00-$F7, its layout's place, then
the layouts: rows, columns, dy, dx (the feet: where the picture stands
from its object's y and x), then a tile a cell, row by row; an even tile
a sprite (8 x 16: the sprite image's tile over the one after it), FILL
($FF) no sprite there. The native's sat_out (src/native/sprite_out.asm)
reads it from C6 at &4000 (rehost.py's layouts_c6.bin).

A set's layouts.txt (cross/'s; a set without one: cross/'s) gives the
region (the pictures' places, then each layout at its place: its rows
and columns, its feet, its rows of tiles); a layout whose place is past
the end of the one before it leaves the bytes between FILL (read by
nothing). The text is ours (each layout cut to the box of the sprites
our art draws, its feet where every sprite stands; the layouts in the
order of their first picture, one written once for the pictures
alike). The build takes it only as our art's (check()):
  - every sprite of a layout lies on our art: the art behind it (below)
    draws something there, in one of the pictures the layout serves
    (both its tiles not all pen 0; in one of the traffic's 4 models, one
    of the bends' 5 signs);
  - nothing the art draws is left out: every sprite the art behind a
    group draws (a family's block, a sign's, a big frame's, a pack's) is
    in a layout of the group's; an ending's picture is a pose of
    people.py's, the pose's sprites not in it blank (NO_POSE: none);
  - each layout cut to its sprites (its first and last rows and columns
    each a sprite's), every other cell FILL;
  - the pictures never drawn what the logic needs: $00 (no picture) and
    the smoke ($1A, $1B) one cell, no sprite; the rear views ($01-$09:
    the native draws the car whole, src/native/car.asm) one sprite,
    CAR_TOP (objects.asm sprites_out takes the car's top line from it).
What the check can't tell: where in its layout a sprite drawn is (the
art says what a tile draws, not where the picture has it), so a sprite
moved or repeated in a layout passes. What guards where the sprites are:
the reference's pins (the set's layouts.txt's md5, the disc's) and
n1_test's records; native-test's view holds the sprite table's ends, not
its contents, so no test of it compares the sprites' places.
The art behind a cell, by the picture's group (GROUPS):
  scenery $3A-$93   art/scenery.aseprite, the family's block (scenery.py
                    OBJECTS) by place, half resolution
  fork sign $94-$99 the same, roadsigns.py BLOCK
  traffic $1C-$2D   art/traffic.aseprite, full resolution: the size's
                    frame (art.TRAFFIC_FRAMES), each of the 4 models
  bend signs        art/signs.aseprite's blocks 0-4 as gfx.py packs
  $2E-$39           them, the texts' images in their places (gfx.txt's,
                    frozen.py gfx), each block
  GAME OVER $9A     art/signs.aseprite's block 5
  big frames        art/car_big.aseprite, the frame's own block (from
  $0A-$19           $6A: art.CAR_BLOCK)
  ending car        art/other.aseprite's 'ending car k' (from $9A:
  $BD-$C1           people.py BLOCKS)
  endings $C2-$F4   the endings' blocks by the pose of people.py's the
                    picture is (ENDING_BLOCK where two blocks' are):
                    each tile its owner block's
  map marker        the map's pack (atlas.py marker, by top tile)
  $9B-$9D
  route icons       the ranking's pack (honours.py icons, by top tile)
  $9E-$BC
  logo $F5-$F7      the title card's pack (screens.py title_sprites: PUSH
                    START BUTTON, by top tile)

Usage: layouts.py check SETDIR   (the set's text our art's, or where not)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _d in ('../sprites', '../road'):
    if os.path.join(HERE, _d) not in sys.path:
        sys.path.insert(0, os.path.join(HERE, _d))
import frozen  # noqa: E402

FILE = 'layouts.txt'
DEFAULT = os.path.join(HERE, 'courses', 'cross')   # (a set without its own layouts.txt: cross/'s)
LAYOUTS = frozen.LAYOUTS        # bank 3's region ($8000-$894C)
PICTURES = frozen.PICTURES
SIZE = LAYOUTS[1] - LAYOUTS[0]
B3 = 3 * 0x4000 + LAYOUTS[0] - 0x8000           # (the region's place in a 256 KB image)
FILL = 0xFF
CAR_TOP = 0x6A                  # (the rear views' first tile: objects.asm CAR_TOP_TILE's range)
SIGN_TILE = 0x96                # (the signs' sprites: tile $96 + 2 s, the image's sprite s of a block;
                                # the art's there: texts.py SIGN_ORDER)
TRAFFIC = (0x1C, 0x25)          # (slot 3's and slot 4's first picture, 9 sizes each)
ENDING_BLOCK = {0xBD: 'car0', 0xBE: 'car1', 0xBF: 'car2', 0xC0: 'car3', 0xC1: 'car4',
                0xC4: 'CDE', 0xD2: 'A'}          # (where two blocks' poses are the picture: by its type)
NO_POSE = (0xE9, 0xEA)          # (the endings' pictures no pose of people.py's is: no sprite)
GROUPS = (                      # (name, pictures, how drawn)
    ('none', range(0x00, 0x01), 'never'),
    ('rear views', range(0x01, 0x0A), 'never'),
    ('big frames', range(0x0A, 0x1A), 'image'),
    ('smoke', range(0x1A, 0x1C), 'never'),
    ('traffic', range(0x1C, 0x2E), 'image'),
    ('bend signs', range(0x2E, 0x3A), 'image'),
    ('scenery', range(0x3A, 0x94), 'image'),
    ('fork sign', range(0x94, 0x9A), 'image'),
    ('GAME OVER', range(0x9A, 0x9B), 'image'),
    ('map marker', range(0x9B, 0x9E), 'pack'),
    ('route icons', range(0x9E, 0xBD), 'pack'),
    ('ending car', range(0xBD, 0xC2), 'image'),
    ('endings', range(0xC2, 0xF5), 'image'),
    ('logo', range(0xF5, 0xF8), 'pack'),
)
NEVER = {'none': (), 'smoke': (), 'rear views': (CAR_TOP,)}    # (the pictures never drawn: their sprites)
HEAD = """\
# CROSS COUNTRY's pictures' layouts (tools/native/layouts.py: bank 3's
# $8000-$894C, which rehost.py writes into C6's layouts_c6.bin): per
# picture 00-F7 its layout's place, then each layout at its place: its
# rows and columns, its feet (dy, dx: where the picture stands from its
# object), its rows of tiles (an even tile a sprite, the sprite image's
# tile over the one after it; FF no sprite there).
# Ours, the source: each layout the box of the sprites our art draws,
# the layouts in the order of their first picture, one written once for
# the pictures alike. The build takes it
# only as our art's (layouts.py check: every sprite on our art, nothing
# the art draws left out, each layout cut to its sprites).
"""


class LayoutsError(Exception):
    pass


def group(pic):
    return next((name, how) for name, r, how in GROUPS if pic in r)


def parse(lay):
    """{picture: (place, rows, cols, dy, dx, tiles)} of the region's bytes."""
    out = {}
    for p in range(PICTURES):
        a = lay[2 * p] | lay[2 * p + 1] << 8
        o = a - LAYOUTS[0]
        r, c, dy, dx = lay[o:o + 4]
        out[p] = (a, r, c, dy, dx, list(lay[o + 4:o + 4 + r * c]))
    return out


# --- the text ----------------------------------------------------------------------------
def read(path):
    """The region's bytes from a set's text; LayoutsError with the line."""
    rows = []
    for n, line in enumerate(open(path), 1):
        words = line.split('#', 1)[0].split()
        if words:
            rows.append((n, words))

    def hexes(n, words, what):
        try:
            vs = [int(w, 16) for w in words]
        except ValueError:
            raise LayoutsError(f'{path}:{n}: {what} in hex')
        if any(not 0 <= v <= 0xFFFF for v in vs):
            raise LayoutsError(f'{path}:{n}: {what} out of range')
        return vs
    if not rows or rows[0][1] != ['pictures']:
        raise LayoutsError(f'{path}: no "pictures" first')
    ptr, k = [], 1
    while k < len(rows) and rows[k][1][0] != 'layout':
        ptr += hexes(rows[k][0], rows[k][1], 'the pictures\' places')
        k += 1
    if len(ptr) != PICTURES:
        raise LayoutsError(f'{path}: {len(ptr)} pictures\' places, not {PICTURES}')
    out = bytearray()
    for p in ptr:
        out += bytes((p & 0xFF, p >> 8))
    starts = set()
    while k < len(rows):
        n, words = rows[k]
        if words[0] != 'layout' or len(words) != 6:
            raise LayoutsError(f'{path}:{n}: not "layout PLACE ROWS COLS DY DX"')
        try:
            at, r, c = int(words[1], 16), int(words[2]), int(words[3])
            dy, dx = int(words[4], 16), int(words[5], 16)
        except ValueError:
            raise LayoutsError(f'{path}:{n}: not "layout PLACE ROWS COLS DY DX" (the place and feet in hex)')
        if not (1 <= r <= 255 and 1 <= c <= 255 and 0 <= dy <= 255 and 0 <= dx <= 255):
            raise LayoutsError(f'{path}:{n}: rows and columns 1-255, the feet a byte each')
        if at < LAYOUTS[0] + len(out):
            raise LayoutsError(f'{path}:{n}: layout {at:04X} over the one before (to {LAYOUTS[0] + len(out):04X})')
        out += bytes([FILL]) * (at - LAYOUTS[0] - len(out))
        starts.add(at)
        out += bytes((r, c, dy, dx))
        for j in range(r):
            if k + 1 + j >= len(rows) or rows[k + 1 + j][1][0] in ('layout', 'pictures'):
                raise LayoutsError(f'{path}:{n}: {r} rows of tiles, not {j}')
            n2, cells = rows[k + 1 + j]
            ts = hexes(n2, cells, 'tiles')
            if len(ts) != c or any(t > 0xFF for t in ts):
                raise LayoutsError(f'{path}:{n2}: {len(ts)} tiles (bytes), not {c}')
            out += bytes(ts)
        k += 1 + r
    if len(out) > SIZE:
        raise LayoutsError(f'{path}: past {LAYOUTS[1]:04X} (to {LAYOUTS[0] + len(out):04X})')
    out += bytes([FILL]) * (SIZE - len(out))
    bad = sorted({p for p in ptr if p not in starts})
    if bad:
        raise LayoutsError(f'{path}: pictures\' places no layout\'s: {" ".join(f"{p:04X}" for p in bad)}')
    return bytes(out)


def text(lay, head=HEAD):
    """The region's bytes as a set's text (read()'s inverse where each
    layout is a picture's: anything else FILL)."""
    pics = parse(lay)
    ptr = [pics[p][0] for p in range(PICTURES)]
    out = [head.rstrip('\n'), 'pictures']
    for k in range(0, PICTURES, 12):
        out.append(' '.join(f'{p:04X}' for p in ptr[k:k + 12]))
    for a in sorted(set(ptr)):
        _, r, c, dy, dx, tiles = pics[ptr.index(a)]
        out.append(f'layout {a:04X} {r} {c} {dy:02X} {dx:02X}')
        out += ['  ' + ' '.join(f'{t:02X}' for t in tiles[j * c:(j + 1) * c]) for j in range(r)]
    return '\n'.join(out) + '\n'


def traffic_at(m):
    """A traffic part of m sprites: its run's first pair in its object (hr.asm hr_load's: a part of 3 sprites or
    fewer ends at the object's third pair; every part's sprite j at the object's pair (2, 1, 0, 5, 4, 3)[j])."""
    return 3 - m if m <= 3 else 0


# --- the art behind the cells ------------------------------------------------------------
class Art:
    """What the native shows behind each cell of a set's layouts (lay: the
    region's bytes); fz (frozen.py gfx: the build's texts' places)."""

    def __init__(self, lay, fz=None):
        import art
        self.art = art
        self.lay = lay
        self.pics = parse(lay)
        self.fz = fz if fz is not None else frozen.gfx()
        self.sheets = {}
        self._lit = {}
        self.canvas = bytearray(0x40000)        # (the packs' readers take an image: the layouts at bank 3)
        self.canvas[B3:B3 + SIZE] = lay
        self.canvas = bytes(self.canvas)

    def sheet(self, name):
        if name not in self.sheets:
            self.sheets[name] = self.art.read_aseprite(os.path.join(self.art.ART, f'{name}.aseprite'))
        return self.sheets[name]

    def tile_rows(self, name, x, y, th):
        w, _, px = self.sheet(name)
        return [[px[(y + r) * w + x + i] for i in range(8)] for r in range(th)]

    def places(self, name, label, first):
        return {first + i: (x, y) for i, (x, y) in
                enumerate(self.art.block_tiles(self.art.manifest()[name], label))}

    def half(self, name, places, t, pic):
        """A half-resolution sprite's pens (tiles t and t + 1 by place)."""
        if t not in places or t + 1 not in places:
            raise LayoutsError(f'picture {pic:02X}: tile {t:02X} not its block\'s ({name})')
        th = self.art.tile_h(name)
        return self.tile_rows(name, *places[t], th) + self.tile_rows(name, *places[t + 1], th)

    def signs(self):
        """The signs' blocks as gfx.py packs them: the bends' 0-4 (the
        texts placed), GAME OVER's 5; each 10 sprites of 32 bytes."""
        if not hasattr(self, '_signs'):
            import bends
            import convert
            import texts
            _, gw, gpx = bends.sheet(False)
            bank, lo, n, count = convert.SIGNS
            out = []
            for b in range(count + 1):
                data = bends.block_bytes([[[gpx[(8 * b + r) * gw + 8 * s + i] for i in range(8)] for r in range(8)]
                                          for s in range(10)])
                if b < count:
                    data = texts.placed_at(texts.SIGN_AT, data, self.fz['texts'][('sign', b)])
                out.append(texts.sign_order(data))
            self._signs = out
        return self._signs

    # --- the endings: a picture a pose of people.py's ----------------------------------------
    def lit_ending(self, block, t, pic):
        """Whether block's sprite t (its owner's tiles t, t + 1) draws something."""
        import people
        key = (block, t)
        if key not in self._lit:
            if block.startswith('car'):
                name, label = people.BLOCKS[block]
                rows = self.half(name, self.places(name, label, people.FIRST_OTHER), t, pic)
            else:
                owner = people.owner(block, t)
                rows = self.half(people.BLOCKS[owner][0], people.places(owner), t, pic)
            self._lit[key] = lit(rows)
        return self._lit[key]

    def poses(self):
        """{picture: [(pose name, block)]}: people.py's poses the picture
        is: its sprites (rows, columns, tiles) the pose's at one offset, the
        pose's other sprites blank."""
        if not hasattr(self, '_poses'):
            import people
            self._poses = {}
            for p in range(0xBD, 0xF5):
                _, r, c, _, _, tiles = self.pics[p]
                cells = [(i // c, i % c, t) for i, t in enumerate(tiles) if not t & 1]
                found = []
                for block, name, pose, _ in people.POSES:
                    if not cells:
                        break
                    q = set(pose)
                    r0, c0, t0 = cells[0]
                    for qr, qc, qt in pose:
                        if qt != t0:
                            continue
                        moved = {(y + qr - r0, x + qc - c0, t) for y, x, t in cells}
                        if moved <= q and not any(self.lit_ending(block, t, p) for _, _, t in q - moved):
                            found.append((name, block))
                            break
                self._poses[p] = found
        return self._poses

    def ending_block(self, pic):
        m = self.poses()[pic]
        if pic in ENDING_BLOCK:
            if ENDING_BLOCK[pic] not in [b for _, b in m]:
                raise LayoutsError(f'picture {pic:02X}: no pose of {ENDING_BLOCK[pic]}\'s it is')
            return ENDING_BLOCK[pic]
        if not m:
            return None
        if len({b for _, b in m}) != 1:
            raise LayoutsError(f'picture {pic:02X}: poses of {sorted({b for _, b in m})}')
        return m[0][1]

    def packs(self):
        if not hasattr(self, '_packs'):
            import atlas
            import honours
            import screens
            self._packs = {'map marker': atlas.marker(), 'route icons': honours.icons(self.canvas),
                           'logo': screens.title_sprites()}
        return self._packs

    # --- the art behind a group ---------------------------------------------------------------
    def scenery_block(self, pic):
        """(the family's first picture, its block's tile places) of a scenery or fork sign picture."""
        import scenery
        import roadsigns
        fams = [(o[1], o[2]) for o in scenery.OBJECTS] + [(0x94, roadsigns.BLOCK)]
        family, block = next((f, b) for f, b in fams if f <= pic < f + 6)
        return family, self.places('scenery', block, (int(block.split()[-1], 16) - 0x2000) // 32)

    def drawn(self, pic):
        """The cells (their indices) of picture pic our art draws something
        in (its sprites', even tiles'), or None: a picture never drawn."""
        g, how = group(pic)
        if how == 'never':
            return None
        _, r, c, _, _, tiles = self.pics[pic]
        even = [(i, t) for i, t in enumerate(tiles) if not t & 1]
        out = set()
        if g in ('scenery', 'fork sign'):
            _, pl = self.scenery_block(pic)
            out = {i for i, t in even if lit(self.half('scenery', pl, t, pic))}
        elif g == 'traffic':
            base = max(b for b in TRAFFIC if b <= pic)
            first, sprites = self.art.TRAFFIC_FRAMES[pic - base]
            if len(even) != len(sprites):
                raise LayoutsError(f'traffic picture {pic:02X}: {len(even)} sprites, its frame {len(sprites)}')
            tt = self.art.manifest()['traffic']['tiles']
            th = self.art.tile_h('traffic')
            obj = (0x7E, 0x8A)[base == TRAFFIC[1]] + 2 * traffic_at(len(sprites))    # (the part's first tile,
            for i, t in even:                                               # its run's: its sprites by the tile)
                if not 0 <= t - obj < 2 * len(sprites):
                    raise LayoutsError(f'traffic picture {pic:02X}: tile {t:02X} not its part\'s')
                if any(lit(self.tile_rows('traffic', *tt[car * self.art.TRAFFIC_TILES + first + (t - obj) + h][:2], th))
                       for car in range(self.art.TRAFFIC_CARS) for h in (0, 1)):
                    out.add(i)
        elif g in ('bend signs', 'GAME OVER'):
            blocks = self.signs()[:-1] if g == 'bend signs' else self.signs()[-1:]
            for i, t in even:
                s = (t - SIGN_TILE) // 2
                if not 0 <= s < 10:
                    raise LayoutsError(f'picture {pic:02X}: tile {t:02X} not a sign\'s sprite')
                if any(any(d[32 * s:32 * s + 32]) for d in blocks):
                    out.add(i)
        elif g == 'big frames':
            pl = self.places('car_big', f'{self.art.CAR_BLOCK}{pic:02X}', CAR_TOP)
            out = {i for i, t in even if lit(self.half('car_big', pl, t, pic))}
        elif g in ('ending car', 'endings'):
            block = self.ending_block(pic)
            if block is None:
                return set()
            out = {i for i, t in even if self.lit_ending(block, t, pic)}
        elif how == 'pack':
            images = self.packs()[g]
            out = {i for i, t in even if t in images and lit(images[t])}
        return out

    def left_out(self):
        """What the art draws that no layout has: [(where, top tiles)]."""
        pics = self.pics
        sprites = {p: {t for t in pics[p][5] if not t & 1} for p in range(PICTURES)}
        out = []

        def gone(where, drawn, used):
            if drawn - used:
                out.append((where, sorted(drawn - used)))
        done = set()
        for p in range(0x3A, 0x9A):                     # (a family's block: in one of its 6 pictures)
            family, pl = self.scenery_block(p)
            if family in done:
                continue
            done.add(family)
            drawn = {t for t in pl if not t & 1 and t + 1 in pl and lit(self.half('scenery', pl, t, p))}
            gone(f'scenery ${family:02X}-${family + 5:02X}', drawn,
                 set().union(*(sprites[q] for q in range(family, family + 6))))
        for g, blocks, r in (('bend signs', self.signs()[:-1], range(0x2E, 0x3A)),
                             ('GAME OVER', self.signs()[-1:], range(0x9A, 0x9B))):
            drawn = {SIGN_TILE + 2 * s for s in range(10) if any(any(d[32 * s:32 * s + 32]) for d in blocks)}
            gone(g, drawn, set().union(*(sprites[q] for q in r)))
        for p in range(0x0A, 0x1A):                     # (a big frame's block: in its picture)
            pl = self.places('car_big', f'{self.art.CAR_BLOCK}{p:02X}', CAR_TOP)
            drawn = {t for t in pl if not t & 1 and t + 1 in pl and lit(self.half('car_big', pl, t, p))}
            gone(f'big frame ${p:02X}', drawn, sprites[p])
        for p in range(0xBD, 0xF5):                     # (an ending's picture: a pose's, NO_POSE none)
            if p in NO_POSE:
                if sprites[p]:
                    out.append((f'ending ${p:02X} (NO_POSE)', sorted(sprites[p])))
            elif self.ending_block(p) is None:
                out.append((f'ending ${p:02X}: no pose of people.py\'s it is', sorted(sprites[p])))
        for g, r, _ in GROUPS:
            if g in self.packs():
                images = self.packs()[g]
                gone(g, {t for t, rows in images.items() if lit(rows)}, set().union(*(sprites[q] for q in r)))
        return out


def lit(rows):
    return any(any(p > 0 for p in row) for row in rows)


def check(lay, fz=None):
    """Where a set's layouts are not our art's (the module's words): []
    if they are."""
    a = Art(lay, fz)
    pics = a.pics
    by_place = {}
    for p in range(PICTURES):
        by_place.setdefault(pics[p][0], []).append(p)
    out = []
    for at, ps in sorted(by_place.items()):
        groups = {group(p)[0] for p in ps}
        name = f'layout {at:04X} (${ps[0]:02X}' + (f' and {len(ps) - 1} more)' if len(ps) > 1 else ')')
        _, r, c, dy, dx, tiles = pics[ps[0]]
        even = [(i, t) for i, t in enumerate(tiles) if not t & 1]
        if any(t & 1 and t != FILL for t in tiles):
            out.append(f'{name}: an odd tile not FILL')
        if not even and (r, c) == (1, 1) and all(group(p)[0] in ('none', 'smoke') or p in NO_POSE for p in ps):
            continue                            # (no sprite: $00, the smoke, NO_POSE's; one layout alike)
        if len(groups) != 1:
            out.append(f'{name}: pictures of {sorted(groups)}')
            continue
        g = groups.pop()
        if g in NEVER:
            if (r, c) != (1, 1) or tuple(t for _, t in even) != NEVER[g]:
                out.append(f'{name}: not one cell, {" ".join(f"{t:02X}" for t in NEVER[g]) or "FILL"}')
            continue
        if even:
            ys, xs = {i // c for i, _ in even}, {i % c for i, _ in even}
            if min(ys) or max(ys) != r - 1 or min(xs) or max(xs) != c - 1:
                out.append(f'{name}: not cut to its sprites')
        elif (r, c) != (1, 1):
            out.append(f'{name}: no sprite, not one cell')
        keep = set()
        for p in ps:
            keep |= a.drawn(p)
        blank = [t for i, t in even if i not in keep]
        if blank:
            out.append(f'{name}: sprites our art leaves blank: {" ".join(f"{t:02X}" for t in blank)}')
    for where, ts in a.left_out():
        out.append(f'{where}: drawn, in no layout: {" ".join(f"{t:02X}" for t in ts)}')
    return out


def of_set(setdir, fz=None):
    """The set's layouts (the region's bytes), checked (check), or None:
    the set has no layouts.txt."""
    path = os.path.join(setdir, FILE)
    if not os.path.exists(path):
        return None
    lay = read(path)
    bad = check(lay, fz if fz is not None else frozen.gfx())
    if bad:
        raise LayoutsError(f'{path}: not our art\'s:\n  ' + '\n  '.join(bad[:12]) +
                           (f'\n  ({len(bad) - 12} more)' if len(bad) > 12 else ''))
    return lay


def bank3(setdir, fz=None):
    """The set's layouts, or cross/'s without its own."""
    lay = of_set(setdir, fz)
    if lay is None:
        lay = of_set(DEFAULT, fz)
    if lay is None:
        raise LayoutsError(f'{os.path.join(DEFAULT, FILE)}: missing (the layouts a set without its own takes)')
    return lay


def counts(lay):
    """Per group: its layouts, its sprites (its pictures')."""
    o = parse(lay)
    out = {}
    for name, r, _ in GROUPS:
        out[name] = (len({o[p][0] for p in r}), sum(sum(1 for t in o[p][5] if not t & 1) for p in r))
    return out


def main(cmd, setdir):
    if cmd != 'check':
        raise SystemExit(__doc__)
    try:
        lay = of_set(setdir)
    except LayoutsError as e:
        raise SystemExit(f'layouts.py: {e}')
    if lay is None:
        print(f'{setdir}: no {FILE}: cross/\'s')
        lay = bank3(setdir)
    else:
        print(f'{os.path.join(setdir, FILE)}: our art\'s')
    for name, (n, s) in counts(lay).items():
        print(f'  {name:12s} {n:4d} layouts, {s:4d} sprites')


def read_text(s):
    """read() on a text in memory."""
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, FILE)
        open(p, 'w').write(s)
        return read(p)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
