#!/usr/bin/env python3
"""A course set's own vocabulary, generated (tools/native/coursec.py reads
it; tools/native/courses/COURSES.md "Our own vocabulary"): what the
decompiled data holds as tables, made from what it means.

  pictures  the bends' pictures (bank 5's profiles and their sequences)
            from the road's curvature ahead, projected on shape 0's lines
            (its depth table: the course's distance ahead at each line);
            a sequence a change of bend, by the radius classes the set
            names (an entry, an exit, an S from one class into another,
            a same-way change), made for the changes the stages drive
  inks      the CPC's 27 colours by name, and the 6-bit colour written for
            each (the native's conversion, tools/road/tables.py
            stage_inks, turns it back: coursec.py check proves it)
  fades     the fork's colour fades generated from two stages' inks

Usage (a look at a set's pictures): coursevocab.py SETDIR
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
sys.path.insert(0, os.path.join(HERE, '..', 'sprites'))


# --- inks ----------------------------------------------------------------------------------------
INK_NAMES = ('black', 'blue', 'bright-blue', 'red', 'magenta', 'mauve', 'bright-red', 'purple',
             'bright-magenta', 'green', 'cyan', 'sky-blue', 'yellow', 'white', 'pastel-blue', 'orange',
             'pink', 'pastel-magenta', 'bright-green', 'sea-green', 'bright-cyan', 'lime', 'pastel-green',
             'pastel-cyan', 'bright-yellow', 'pastel-yellow', 'bright-white')
SPRITE_INKS = (26, 25, 0, 13, 20, 15, 6, 16, 18)    # pens 7-15's (tools/sprites/convert.py INKS)
WHITE, BRIGHT_WHITE = 13, 26


def ink_levels(i):
    """A firmware colour's levels (r, g, b), 0-2 each: 9 g + 3 r + b."""
    return (i % 9 // 3, i // 9, i % 3)


def ink_of_levels(r, g, b):
    return 9 * g + 3 * r + b


def ink_rgb(i):
    return tuple(min(255, 128 * v) for v in ink_levels(i))


def ink_by(tok):
    """'sky-blue' or '11' -> 11; None if it is neither."""
    if tok in INK_NAMES:
        return INK_NAMES.index(tok)
    if tok.isdigit() and int(tok) < 27:
        return int(tok)
    return None


def _lab(rgb):
    import tables
    return tables.lab(rgb)


def _pal_of_ink():
    """Per ink the 6-bit colour written for it: tables.stage_inks's kept six
    where it keeps one, else the 6-bit colour nearest it among those whose
    nearest ink it is (CIELAB, as stage_inks measures)."""
    lab64 = [_lab([((c >> s) & 3) * 85 for s in (0, 2, 4)]) for c in range(64)]
    cpc = [_lab(ink_rgb(i)) for i in range(27)]

    def far(c, i):
        return sum((a - b) ** 2 for a, b in zip(lab64[c], cpc[i])) ** 0.5
    nearest = [min(range(27), key=lambda i: far(c, i)) for c in range(64)]
    kept = {11: 0x38, 13: 0x2A, 10: 0x29, 26: 0x3F, 25: 0x2F, 5: 0x31}   # (tables.py's kept)
    out = []
    for i in range(27):
        if i in kept:
            out.append(kept[i])
            continue
        mine = [c for c in range(64) if nearest[c] == i]
        out.append(min(mine, key=lambda c: far(c, i)))
    return out


_PAL64 = None


def palette_of(ink):
    global _PAL64
    if _PAL64 is None:
        _PAL64 = _pal_of_ink()
    return _PAL64[ink]


def native_inks(rom):
    """The native's ink per 6-bit colour for this image's courses (tools/road/
    tables.py stage_inks: core.asm's stage_ink_table)."""
    import tables
    return tables.stage_inks(rom)


# --- fades ---------------------------------------------------------------------------------------
def fade_path(a, b, n, sky=False):
    """n inks from a (not in it) to b (the last), each channel's level
    moving one at a time at most and only toward b's, nearest (CIELAB) to the
    straight blend at each step; a sky keeps off the sprites' inks where it
    can (the horizon's pens). One step is b at once (a channel two levels
    off can't move a level a step in one)."""
    if n == 1:
        return [b]
    la, lb = ink_levels(a), ink_levels(b)
    A, B = _lab(ink_rgb(a)), _lab(ink_rgb(b))
    lo = [min(x, y) for x, y in zip(la, lb)]
    hi = [max(x, y) for x, y in zip(la, lb)]
    states = [(r, g, bb) for r in range(lo[0], hi[0] + 1) for g in range(lo[1], hi[1] + 1)
              for bb in range(lo[2], hi[2] + 1)]

    def cost(s, t):
        i = ink_of_levels(*s)
        L = _lab(ink_rgb(i))
        want = [x + (y - x) * t for x, y in zip(A, B)]
        c = sum((p - q) ** 2 for p, q in zip(L, want)) ** 0.5
        if sky and i in SPRITE_INKS and i not in (a, b):
            c += 60
        return c

    def step_ok(s, u):
        return all(abs(p - q) <= 1 and (min(x, y) <= q <= max(x, y))
                   and ((y - x) * (q - p) >= 0) for p, q, x, y in zip(s, u, la, lb))
    best = {tuple(la): (0.0, [])}
    for k in range(1, n + 1):
        t = k / n
        nxt = {}
        for s, (c, path) in best.items():
            for u in states:
                if not step_ok(s, u):
                    continue
                # reachable from u to b in the steps left (a level a step a channel)
                if max(abs(p - q) for p, q in zip(u, lb)) > n - k:
                    continue
                cc = c + cost(u, t)
                if u not in nxt or cc < nxt[u][0]:
                    nxt[u] = (cc, path + [ink_of_levels(*u)])
        best = nxt
    return best[tuple(lb)][1]


def fade_steps(a, b, n):
    """A fade's n steps of six inks (sky, ground, road lit, dark, marks lit,
    dark) from stage inks a to b: each colour its fade_path; the marks lit
    white or the lit road's (off), a's until half way, then b's; the marks
    dark the dark road's; the last step b's own (n 1: b at once)."""
    sky = fade_path(a[0], b[0], n, sky=True)
    ground = fade_path(a[1], b[1], n)
    lit = fade_path(a[2], b[2], n)
    dark = fade_path(a[3], b[3], n)
    on_a, on_b = a[4] != a[2], b[4] != b[2]
    out = []
    for k in range(n):
        on = on_a if k + 1 < (n + 1) / 2 else on_b
        if k == n - 1:
            out.append(list(b))
            continue
        out.append([sky[k], ground[k], lit[k], dark[k], BRIGHT_WHITE if on else lit[k], dark[k]])
    return out


# --- pictures -----------------------------------------------------------------------------------
SHAPE0 = 0x4A74                 # shape 0's record (roadc.py RECORDS: its scroll lines, its profile's step)
DEPTH_AT = (2, 0xB680)          # bank 2: the shapes' depth tables (course.py DEPTH), shape 0's first
HORIZON_LEAD = 20.0             # units from the horizon to the car (z 0 to 48: an object's life)


def depth_lines(rom):
    """Shape 0's depth table: per depth n (0-47) its line."""
    a = DEPTH_AT[0] * 0x4000 + DEPTH_AT[1] - 0x8000
    return [rom[a + 2 * n] for n in range(48)]


def shape0(rom):
    """Shape 0 as a ROM has it, for byte_depth: its depths' lines, the
    profile's first line (the scroll table's, 192 - v_shape_lines: scroll.asm's
    tb_build reads v_profile from there for its L lines), the profile's
    bytes a line (1 + v_shape_profile_step / 256; a set's road: roadc.py shape0)."""
    rec = rom[SHAPE0:SHAPE0 + 16]
    return depth_lines(rom), 192 - rec[1], 1 + rec[13] / 256


def byte_depth(lines, top, per_line):
    """Per profile byte (0 nearest, 79 the horizon) the course's distance
    ahead (units) of the line shape 0 draws it on (shape0's): the line by
    the scroll table's step (per_line bytes a line from the profile's first
    line, top, down: the decompiled road's a byte and a half from 128), the
    depth by its depths' lines (an object at depth n is 20 (48 - n) / 48
    units ahead), the far end the nearest depth on the horizon's line."""
    out = []
    for b in range(80):
        line = top + (79 - b) / per_line
        n = None
        for k in range(47):
            l0, l1 = lines[k], lines[k + 1]
            if l0 <= line <= l1 and l1 > l0:
                n = k + (line - l0) / (l1 - l0)
                break
        if n is None:
            n = max(k for k in range(48) if lines[k] <= line) if line >= lines[0] else 0
        out.append(HORIZON_LEAD * (48 - n) / 48)
    return out


class Pictures:
    """The bends' pictures (set.course's `pictures`): its parameters ->
    profiles and sequences.

      classes NAME R LIMIT ...  the radius classes: a drive of radius up to
                                LIMIT is drawn as one of radius R (the
                                tightest first)
      gain V                    a whole bend of radius 60 V pixels off at
                                the horizon
      radius Q                  the picture as (60 / R)^Q (1: as the
                                curvature)
      projection P [camera C]   a whole bend d^P pixels at the distance d
                                ahead (1: the perspective of the depth
                                table's distances, the offset
                                (d - d0)^2 / d; above 1 the far road
                                swings out more, the near less); camera C:
                                the eye C units behind the car, the
                                offset over (d + C)^(2 - P) (the depth
                                table's near lines are a perspective from
                                ~2.8 units behind the car: the road under
                                the car then hardly moves)
      steps N                   a sequence's profiles (one each 2 units,
                                or a race loop)
      from S0 to S1             the change's distance ahead at the first
                                profile and at the last
      ramp L                    the curvature changes over L units (a
                                clothoid; 0: at once)
      lead D                    a picture starts D units before its drive
    """
    KEYS = ('classes', 'gain', 'radius', 'projection', 'steps', 'from', 'ramp', 'lead')

    def __init__(self):
        self.classes = []       # (name, R drawn, largest R)
        self.gain, self.q, self.p = 69.0, 1.0, 1.0
        self.steps, self.s_from, self.s_to = 9, 18.0, 0.0
        self.ramp, self.lead = 0.0, 18
        self.camera = 0.0
        self.lines = {}

    def set(self, key, vals):
        if key == 'classes':
            if len(vals) % 3:
                raise ValueError('classes: NAME R LIMIT ...')
            for i in range(0, len(vals), 3):
                self.classes.append((vals[i], int(vals[i + 1]), int(vals[i + 2])))
            lims = [c[2] for c in self.classes]
            if lims != sorted(lims) or len(set(lims)) != len(lims):
                raise ValueError('classes: their limits rising')
            if any(not 8 <= c[1] <= 255 for c in self.classes):
                raise ValueError('classes: radii 8-255')
        elif key == 'gain':
            self.gain = float(vals[0])
        elif key == 'radius':
            self.q = float(vals[0])
        elif key == 'projection':
            self.p = float(vals[0])
            if len(vals) == 3 and vals[1] == 'camera':
                self.camera = float(vals[2])
            elif len(vals) != 1:
                raise ValueError('projection P [camera C]')
        elif key == 'steps':
            self.steps = int(vals[0])
            if not 2 <= self.steps <= 40:
                raise ValueError('steps: 2-40')
        elif key == 'from':
            if len(vals) != 3 or vals[1] != 'to':
                raise ValueError('from S0 to S1')
            self.s_from, self.s_to = float(vals[0]), float(vals[2])
        elif key == 'ramp':
            self.ramp = float(vals[0])
        elif key == 'lead':
            self.lead = int(vals[0])
        else:
            raise ValueError(f'{key}: not a pictures\' key ({", ".join(self.KEYS)})')

    def klass(self, R):
        for name, r, lim in self.classes:
            if R <= lim:
                return name
        return self.classes[-1][0]

    def drawn(self, name):
        return next(r for n, r, _ in self.classes if n == name)

    def kappa(self, way, name):
        """The signed curvature drawn for a class (way 'L' -: the profile's
        left), scaled to the picture's gain law."""
        if way is None:
            return 0.0
        R = self.drawn(name)
        k = (60.0 / R) ** self.q / 60.0
        return -k if way == 'L' else k

    def profile(self, depth, k1, k2, s0):
        """The road's centre on each line, the curvature k1 to s0 ahead and
        k2 beyond (over the ramp), projected."""
        # X(d): the curvature integrated twice, on a fine grid
        ds = 0.05
        dmax = max(depth) + ds
        xs, x, slope, s = [0.0], 0.0, 0.0, 0.0
        while s < dmax:
            mid = s + ds / 2
            if self.ramp > 0:
                t = min(1.0, max(0.0, (mid - (s0 - self.ramp / 2)) / self.ramp))
            else:
                t = 1.0 if mid >= s0 else 0.0
            k = k1 + (k2 - k1) * t
            x += slope * ds + k * ds * ds / 2
            slope += k * ds
            s += ds
            xs.append(x)
        dh = depth[79]
        # v(d) = C X(d) (d + camera)^(p - 2), C so that a whole bend of radius 60 (X = d^2 / 120)
        # is `gain` pixels off at the horizon
        cam = self.camera
        C = self.gain * 120 / (dh ** 2 * (dh + cam) ** (self.p - 2))
        out = []
        for d in depth:
            i = d / ds
            j = int(i)
            f = i - j
            X = xs[j] * (1 - f) + xs[min(j + 1, len(xs) - 1)] * f
            v = C * X * (d + cam) ** (self.p - 2)
            out.append(max(-127, min(127, int(round(v)))))
        return out

    def sequence(self, depth, k1, k2):
        """A change's profiles: the change from s_from ahead to s_to, steps."""
        n = self.steps
        out = []
        for i in range(n):
            s0 = self.s_from + (self.s_to - self.s_from) * i / (n - 1)
            if i == n - 1:
                s0 = min(s0, -self.ramp / 2 - 0.01)
            out.append(self.profile(depth, k1, k2, s0))
        return out


def change_name(a, b):
    """A change's sequence name: a and b (way, class) or None (straight),
    the stored way L: 'tight' (an entry), 'tight-out', 'tight~hairpin' (an S
    from a tight bend into a hairpin), 'tight>hairpin' (the same way)."""
    if a is None:
        return b[1]
    if b is None:
        return a[1] + '-out'
    if a[0] == b[0]:
        return f'{a[1]}>{b[1]}'
    return f'{a[1]}~{b[1]}'


def parse_change(name, classes):
    """A sequence name -> (from, to) each None or (way, class), stored
    way L (an S: from L to R); None if it is no change's."""
    names = [c[0] for c in classes]
    if name in names:
        return (None, ('L', name))
    if name.endswith('-out') and name[:-4] in names:
        return (('L', name[:-4]), None)
    for sep, other in (('~', 'R'), ('>', 'L')):
        if sep in name:
            a, b = name.split(sep, 1)
            if a in names and b in names:
                return (('L', a), (other, b))
    return None


def main(argv):
    import coursec
    if len(argv) != 1:
        raise SystemExit(__doc__)
    cs = coursec.read_set(argv[0])
    if not cs.pictures:
        raise SystemExit(f'{argv[0]}: no pictures section')
    for n, name, way, profs, _ in cs.seqs:
        print(f'{n:2} {name:18} {way} ' + ' '.join(f'{cs.profiles[p][79]:4d}' for p in profs))


if __name__ == '__main__':
    sys.path.insert(0, HERE)
    main(sys.argv[1:])
