#!/usr/bin/env python3
"""Course sets generated from a design (tools/native/courses/COURSES.md's
format): the machinery a design uses. design_b.py holds the game's (the
user's choice of three designs: B, "High Passes"): its
stages (their kind of bends, hills, scenery, signs and traffic, a seed
each, hand touches, the racing bot's measured times); this lays them out
on the stage, checks them against the engine's limits as it goes, fills
bank 3 and writes the set.

    python3 tools/native/courses/coursegen.py [design_b] [--to DIR]   # cross/

Each set checked as setimage.py checks one, with no ROM (coursec.py
check_set on the set's layouts, layouts.py's, cross/'s without a
layouts.txt, and frozen.py's graphic sets' jobs; TIME_PLUS 10: --no-rom's,
course_test.py --ours's).

A design is written in two steps: its layouts' stage files (see/drive
pairs, the picture sequences and hills by the decompiled names) into a
scratch directory; then our own vocabulary on them (vocab.py: the bends'
pictures, the hills, the inks and fades) into the set, checked. The first
step is no set of its own: it has no set.course, no profiles and no road,
and is neither compiled nor checked.

What every design keeps (the common frame, FRAME below): the 15 places, the
pyramid, the fork section's drives and the 1,948 units a stage. A stage's
horizon and route code are its place's, and the planner times its bends
and hills by the lengths of the decompiled picture sequences and hills
(SEQ_N, HILL_N): numbers frozen, so that the generator writes cross/ byte
for byte (its pictures, hills and fades vocab.py's, ours).

The layout, per stage:
  * bends: the design gives the stage's bend complexes (a simple bend, a
    tightening one, a double apex, an S, a triple, a chain of S's), each
    part a way, a radius and a turn; the ways are chosen (by the seed) so
    that the road's heading stays within the design's swing of the stage's
    own direction, and the plan never crosses itself (checked); the
    complexes are spread over the stage with straights between them, never
    into an arch zone; each part's picture 18 units before its drive, the
    exit's 18 before the straight;
  * shapes: graphic set 0 at the start, the widening (set 1 before it,
    set 0 after), the hills spread over what is left, each ending before
    the next starts at top speed (a step a race loop), none over an arch
    zone, the widening or the fork; set 17 at 1880 on stages 1-4d;
  * objects: the fork's sign at 1920 (stages 1-4d), the arch zones, the
    signs before the bends (the design's policy: on the bend's outside, a
    kind's tiles at a time), the scenery (the design's style), then the
    six slots played at top speed: a scenery object that would come out
    more than a loop late is left out (signs and arches never);
  * room: bank 3 filled, each stage at most 1,024 bytes (two sectors), its
    scenery by the design's weights;
  * the times: the racing bot's (tools/native/course_bot.py: the stage
    with its fork section, the game's own clock, a mean over its runs in
    the traffic of difficulty 1, given by the design a stage) and the
    margin the design wants it to make there (the first stage's, then each
    stage's, the margins left at the checkpoints adding up: but only to 99
    less the next stage's time, the game's clock held at 99 when a
    checkpoint adds a stage's time to what is left, the rest lost: a limit
    for designs), less make's TIME_PLUS: difficulty 1's; 0 two seconds
    more, 2 two less. The traffic: the design's for difficulty 1, 0 a row
    lighter, 2 denser (the decompiled rows).
"""
import math
import os
import random
import sys
import tempfile
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
NATIVE = os.path.normpath(os.path.join(HERE, '..'))
sys.path.insert(0, NATIVE)
sys.path.insert(0, os.path.join(NATIVE, '..', 'sprites'))
import coursec  # noqa: E402

NAMES = coursec.NAMES
LEVEL = coursec.LEVEL
STAGE_LEN = coursec.STAGE_LEN
TOP = coursec.TOP                       # units a race loop at top speed (2.86)
LIFE = coursec.life(TOP)                # loops an object lives at top speed
SLOTS = coursec.SLOTS
LEAD = 18                               # a picture's lead on its drive
FIRST = 150                             # the first drive (the lap's time, its signs before)
BEND_END = 1860                         # the last drive straight by here
HILL_FROM, HILL_END = 60, 1868          # hills inside these (at top speed)
SCEN_END = (1855, 1925)                 # scenery's last: before set 17 (1880), on a goal
STAGE_CAP = 1024                        # a stage's lists: two sectors
FORK_BYTES = 35
LISTS_ROOM = coursec.LISTS_END - coursec.LISTS
FAM, _ = coursec.families()
SIGN_SIDE = {0: 'R', 1: 'L', 2: 'R', 3: 'L'}
OTHER = {'L': 'R', 'R': 'L'}


# The common frame (FRAME), frozen: per place its stage file, its horizon (the panorama's place: horizon.py's five
# bytes) and its route code (the ranking's); the fork section's drives (distance, way: 2 L, 1 R, 0 straight,
# #FF the end; radius) and its split's picture (the fork's first `see`, 16); and the planner's lengths: each
# picture sequence's profiles (SEQ_N) and each hill's pairs (HILL_N), by the decompiled names, which
# design_b.py's layouts name (vocab.py renames them ours)
FRAME = (('s00_1', (128, 212, 0, 128, 10), 0), ('s01_2a', (0, 213, 0, 138, 8), 1),
         ('s02_2b', (128, 214, 0, 155, 2), 2), ('s03_3a', (192, 214, 0, 159, 1), 2),
         ('s04_3b', (64, 213, 0, 148, 7), 3), ('s05_3c', (0, 213, 0, 138, 8), 4),
         ('s06_4a', (192, 214, 0, 158, 1), 4), ('s07_4b', (128, 214, 0, 160, 2), 5),
         ('s08_4c', (128, 212, 0, 162, 10), 7), ('s09_4d', (192, 214, 0, 157, 1), 8),
         ('s10_A', (0, 214, 0, 172, 4), 8), ('s11_B', (64, 214, 0, 176, 3), 9),
         ('s12_C', (128, 214, 0, 179, 2), 12), ('s13_D', (192, 213, 0, 181, 5), 15),
         ('s14_E', (128, 214, 0, 146, 2), 16))
STAGE_FILES = tuple(f for f, _, _ in FRAME)
FORK_DRIVES = ((64, 2, 62, 0), (161, 0, 0, 0), (266, 1, 61, 0), (363, 0, 0, 0), (2048, 0xFF, 0, 0))
FORK_SPLIT = 16
SEQ_N = {'gentle': 10, 'gentle-out': 10, 'standard': 11, 'standard-out': 11, 'triple-a': 10, 'triple-b': 12,
         'triple-c': 11, 'triple-out': 9, 'medium': 10, 'medium-out': 10, 'tight-a': 10, 'tight-b': 10,
         'tight-out': 12, 'double-a': 11, 'double-b': 10, 'double-c': 8, 'double-out': 10, 's-a': 11, 's-b': 10,
         's-out': 7}
HILL_N = {'widen': 3, 'narrow': 3, 'rise1': 8, 'rise1-up': 4, 'rise1-down': 4, 'dip1': 10, 'dip1-in': 5,
          'dip1-out': 5, 'crest1': 10, 'crest1-in': 4, 'crest1-out': 6, 'rise2': 8, 'rise2-up': 4,
          'rise2-down': 4, 'dip2': 10, 'dip2-in': 5, 'dip2-out': 5, 'crest2': 10, 'crest2-in': 4,
          'crest2-out': 6, 'rise3': 8, 'rise3-up': 4, 'rise3-down': 4, 'dip3': 10, 'dip3-in': 5, 'dip3-out': 5,
          'crest3': 10, 'crest3-in': 4, 'crest3-out': 6}


def frame():
    """The frame as vocab.py takes a layouts' set (write's frame): its stage files and its fork's drives and
    pictures (the split's; the end's)."""
    import types
    return types.SimpleNamespace(stage_files=STAGE_FILES, fork=types.SimpleNamespace(
        drives=list(FORK_DRIVES), views=[(FORK_SPLIT, 0, 0), (2025, 0xFF, 0)]))


def entry_for(R):
    """A simple bend's picture by its radius (the decompiled vocabulary)."""
    return 'gentle' if R >= 130 else 'medium' if R >= 95 else 'standard'


# --- bends ---------------------------------------------------------------------------------------
class Complex:
    """A bend complex: parts (way, radius, length) and the picture
    sequences (one a part, then the exit)."""
    KINDS = ('simple', 'tight', 'double', 'S', 'triple', 'chain')

    def __init__(self, kind, radii, angles, note='', signs=None):
        self.kind, self.radii, self.angles, self.note = kind, list(radii), list(angles), note
        self.signs = signs                  # (None: the design's policy)
        self.way = 'L'
        self.start = None
        n = len(self.radii)
        if kind == 'simple':
            e = entry_for(self.radii[0])
            self.seqs = [e, e + '-out']
        elif kind == 'tight':
            self.seqs = ['tight-a', 'tight-b', 'tight-out']
        elif kind == 'double':
            self.seqs = ['double-a', 'double-b', 'double-c', 'double-out']
        elif kind == 'S':
            self.seqs = ['s-a', 's-b', 's-out']
        elif kind == 'triple':
            self.seqs = ['triple-a', 'triple-b', 'triple-c', 'triple-out']
        elif kind == 'chain':                   # s-a, s-b, triple-c, s-b, ...: L R L R ...
            self.seqs = ['s-a'] + [('s-b' if i % 2 else 'triple-c') for i in range(1, n)] + \
                        ['s-out' if n % 2 == 0 else 'triple-out']
        else:
            raise ValueError(kind)
        assert len(self.seqs) == n + 1, (kind, n)
        self.alternate = kind in ('S', 'triple', 'chain')
        self.scale = 1.0

    def ways(self):
        o = OTHER[self.way]
        return [(o if self.alternate and i % 2 else self.way) for i in range(len(self.radii))]

    def lengths(self):
        out = []
        for R, a, s in zip(self.radii, self.angles, self.seqs):
            least = 2 * SEQ_N[s] + 6
            out.append(max(least, round(R * math.radians(a) * self.scale)))
        return out

    def length(self):
        return sum(self.lengths())

    def turns(self):
        """The heading's change part by part (radians, left positive)."""
        return [(1 if w == 'L' else -1) * L / R for w, R, L in zip(self.ways(), self.radii, self.lengths())]

    def parts(self):
        return list(zip(self.ways(), self.radii, self.lengths()))

    def sign_kind(self):
        if self.alternate:
            return 2 if self.way == 'L' else 3
        return 0 if self.way == 'L' else 1

    def describe(self):
        ps = self.parts()
        deg = lambda w, R, L: f'{w} {R} ({math.degrees(L / R):.0f} deg)'
        name = {'simple': 'a bend', 'tight': 'a tightening bend', 'double': 'a double apex',
                'S': 'an S', 'triple': 'a triple S', 'chain': f'a chain of {len(ps)} bends'}[self.kind]
        s = f'{name}: ' + ', then '.join(deg(*p) for p in ps)
        return s + (f'; {self.note}' if self.note else '')


def path_points(drives, step=3):
    """The plan's points every `step` units (drive L counter-clockwise)."""
    pts, x, y, hd = [(0.0, 0.0)], 0.0, 0.0, -math.pi / 2
    j, way, R = 0, 0, 0
    for d in range(STAGE_LEN):
        while j < len(drives) and drives[j][0] <= d:
            way, R = drives[j][1], drives[j][2]
            j += 1
        if way == 'L':
            hd -= 1 / R
        elif way == 'R':
            hd += 1 / R
        x += math.cos(hd)
        y += math.sin(hd)
        if d % step == step - 1:
            pts.append((x, y))
    return pts


def crosses(pts):
    """Does the polyline cross itself (segments apart by 3 or more)?"""
    def inter(p1, p2, p3, p4):
        d = (p2[0] - p1[0]) * (p4[1] - p3[1]) - (p2[1] - p1[1]) * (p4[0] - p3[0])
        if abs(d) < 1e-12:
            return False
        t = ((p3[0] - p1[0]) * (p4[1] - p3[1]) - (p3[1] - p1[1]) * (p4[0] - p3[0])) / d
        u = ((p3[0] - p1[0]) * (p2[1] - p1[1]) - (p3[1] - p1[1]) * (p2[0] - p1[0])) / d
        return 0 <= t <= 1 and 0 <= u <= 1
    cell = 12.0
    grid = {}
    segs = list(zip(pts, pts[1:]))
    for i, (a, b) in enumerate(segs):
        for cx in range(int(min(a[0], b[0]) // cell), int(max(a[0], b[0]) // cell) + 1):
            for cy in range(int(min(a[1], b[1]) // cell), int(max(a[1], b[1]) // cell) + 1):
                grid.setdefault((cx, cy), []).append(i)
    for idx in grid.values():
        for p in range(len(idx)):
            for q in range(p + 1, len(idx)):
                i, j = idx[p], idx[q]
                if abs(i - j) >= 3 and inter(*segs[i], *segs[j]):
                    return True
    return False


def overlaps(a, b, zones):
    return any(a < z1 and z0 < b for z0, z1 in zones)


def choose_ways(cxs, rng, swing, theta0=0.0, fixed=()):
    """Each complex's first way: the heading kept within `swing` degrees of
    the stage's direction (as near as the turns allow)."""
    lim = math.radians(swing)
    th = math.radians(theta0)
    for c in cxs:
        if c.kind in fixed or getattr(c, 'fixed_way', None):
            c.way = c.fixed_way
        else:
            best = None
            for w in rng.sample(['L', 'R'], 2):
                c.way = w
                t, hi = th, 0.0
                for dt in c.turns():
                    t += dt
                    hi = max(hi, abs(t))
                score = max(0.0, hi - lim)
                if best is None or score < best[0] - 1e-9:
                    best = (score, w)
            c.way = best[1]
        th += sum(c.turns())
    return th


def place(cxs, rng, zones, first=FIRST, end=BEND_END, min_gap=40, sign_room=55, pins=(), weight=None):
    """Positions (drive starts) for the complexes in order: straights
    between them, none of a complex's stretch (its signs before it) in a
    zone. Complexes with a `pin` keep their start. False if they don't fit."""
    lens = [c.length() for c in cxs]
    free = end - first - sum(min(z1, end) - max(z0, first) for z0, z1 in zones if z1 > first and z0 < end)
    slack = free - sum(lens) - min_gap * len(cxs)
    if slack < 0:
        return False
    w = [(weight or (lambda r: r.uniform(0.4, 1.6)))(rng) for _ in range(len(cxs) + 1)]
    for shrink in [1.0, 0.85, 0.7, 0.55, 0.4, 0.25, 0.1, 0.0]:
        gaps = [min_gap + shrink * slack * x / sum(w) for x in w]
        pos = first + gaps[0] - min_gap * (1 if gaps[0] > min_gap else 0)
        ok = True
        for c, L, g in zip(cxs, lens, gaps[1:]):
            if getattr(c, 'pin', None) is not None:
                if c.pin < pos:
                    ok = False
                    break
                pos = c.pin
            for _ in range(len(zones) + 1):
                hit = [z for z in zones if pos - sign_room < z[1] and z[0] < pos + L + 8]
                if not hit:
                    break
                pos = max(z[1] for z in hit) + sign_room + 2
            c.start = int(round(pos))
            pos = c.start + L + g
        if ok and cxs and cxs[-1].start + lens[-1] <= end:
            return True
        if not cxs:
            return True
    return False


# --- hills ----------------------------------------------------------------------------------------
def hill_len(name, rate, v=TOP):
    """Units a hill sequence plays at v units a loop (a step a loop at most)."""
    return HILL_N[name] * (rate + 1) * max(2.0, v)


class Hill:
    """A hill: one sequence, or a held pair (the first half, held `hold`
    units, then its close)."""
    def __init__(self, name, rate, hold=0, close=None, note='', at=None):
        self.name, self.rate, self.hold, self.close, self.note, self.at = name, rate, hold, close, note, at
        self.start = None

    def length(self):
        n = hill_len(self.name, self.rate)
        if self.close:
            n += 2 + self.hold + hill_len(self.close, self.rate)
        return n

    def records(self):
        """Its records: the first half, then (held `hold` units after it has
        played at top speed) its close."""
        out = [(self.start, self.name, self.rate)]
        if self.close:
            out.append((self.start + round(hill_len(self.name, self.rate)) + 2 + self.hold, self.close,
                        self.rate))
        return out


def place_hills(hills, rng, zones, first=HILL_FROM, end=HILL_END):
    """The pinned hills (`at`) where they are, the rest spread in order over
    what the zones and they leave; False if they don't fit."""
    if not hills:
        return True
    zones = list(zones)
    for h in hills:
        if h.at is not None:
            h.start = int(h.at)
            if h.start < first or h.start + h.length() > end or overlaps(h.start, h.start + h.length(), zones):
                return False
    pinned = [(h.start - 4, h.start + h.length() + 6) for h in hills if h.at is not None]
    free = [h for h in hills if h.at is None]
    zones += pinned
    if not free:
        return True
    span = end - first
    n = len(free)
    for tries in range(60):
        pos = first
        ok = True
        for i, h in enumerate(free):
            L = h.length() + 6
            window = span / n
            lo = max(pos, first + i * window)
            hi = max(lo, first + (i + 1) * window - L)
            pos = rng.uniform(lo, hi) if tries < 40 else lo
            for _ in range(len(zones) + 1):
                hit = [z for z in zones if pos < z[1] and z[0] < pos + L]
                if not hit:
                    break
                pos = max(z[1] for z in hit) + 2
            h.start = int(round(pos))
            pos = h.start + L
            if pos > end:
                ok = False
                break
        if ok:
            return True
    return False


# --- objects --------------------------------------------------------------------------------------
class Obj:
    def __init__(self, d, item, kind, note=None):
        self.d, self.item, self.kind, self.note = int(d), item, kind, note

    def record(self):
        return coursec.object_item(self.item.split(), None, 0, FAM)


def capacity(objs):
    """The six slots at top speed, one out a loop: scenery that would come
    out more than a loop late is left out (signs, arches, the fork's sign
    kept). The objects in distance order."""
    objs = sorted(objs, key=lambda o: (o.d, o.kind == 'scenery'))
    out, slots, last = [], [], -1
    for o in objs:
        want = math.ceil(o.d / TOP)
        loop = max(want, last + 1)
        slots_now = sorted(e for e in slots if e > loop)
        while len(slots_now) >= SLOTS:
            loop = slots_now[0]
            slots_now = sorted(e for e in slots if e > loop)
        late = loop - want
        if o.kind == 'scenery' and late > 1:
            continue
        life = 1 if o.item == 'arches' else LIFE
        slots = slots_now + [loop + life]
        last = loop
        out.append(o)
    return out


# --- a stage --------------------------------------------------------------------------------------
class Stage:
    """A stage's design (the spec) and its layout."""
    def __init__(self, design, k, spec):
        self.design, self.k, self.spec = design, k, spec
        self.name = NAMES[k]
        self.goal = k >= coursec.FORKS
        self.rng = random.Random(spec.get('seed', k) * 7919 + design.seed)

    # ---- the layout
    def lay(self, scenery_n):
        """Bends, hills, objects with about `scenery_n` scenery objects (the
        same layout for any count: the seed's)."""
        if not getattr(self, 'cxs', None):
            self.lay_course()
        self.sign_windows = []
        self.objects = self.object_list(scenery_n)

    def lay_course(self):
        sp, des = self.spec, self.design
        base = sp.get('seed', self.k) * 7919 + des.seed
        why = []
        for attempt in range(60):
            rng = random.Random(base * 100 + attempt)
            self.zones = list(sp.get('arches', ()))          # (start, end) each
            self.widen = sp.get('widen')
            cxs = des.complexes(self, rng)
            zones = [(a - 10, b + 10) for a, b in self.zones] + list(sp.get('straights', ()))
            first = sp.get('first', FIRST)
            for c in cxs:
                c.scale = 1.0
            for sub in range(10):
                choose_ways(cxs, rng, sp.get('swing', des.swing), sp.get('theta0', 0.0))
                if place(cxs, rng, zones, first=first, min_gap=sp.get('min_gap', des.min_gap),
                         weight=des.gap_weight):
                    break
                for c in cxs:
                    c.scale *= 0.9
            else:
                why.append('place')
                continue
            self.cxs = cxs
            self.drives = self.drive_list()
            if not sp.get('cross_ok') and crosses(path_points(self.drives)):
                why.append('cross')
                continue
            # hills
            hz = [(a - 12, b + 12) for a, b in self.zones]
            if self.widen:
                w0, w1 = self.widen
                hz.append((w0 - 40, w1 + round(hill_len('narrow', 5)) + 60))
            if sp.get('swap'):
                hz.append((sp['swap'][0] - 8, sp['swap'][0] + 8))
            hills = des.hills(self, rng)
            for h in hills:
                if callable(h.at):
                    h.at = int(h.at(self))
            for fall in range(12):
                if place_hills(hills, rng, hz, first=100 if self.k == 0 else HILL_FROM):
                    break
                slow = [h for h in hills if h.rate > 3 and h.at is None]
                if slow and fall < 6:
                    for h in slow:
                        h.rate -= 1
                elif len(hills) > 1:
                    hills.pop(max(i for i, h in enumerate(hills) if h.at is None) if any(
                        h.at is None for h in hills) else -1)
            else:
                why.append('hills')
                continue
            self.hills = hills
            break
        else:
            raise SystemExit(f'{des.name} stage {self.name}: no layout fits ' + ', '.join(
                f'{x} {why.count(x)}' for x in sorted(set(why))))

    def drive_list(self):
        out = []
        for c in self.cxs:
            d = c.start
            for w, R, L in c.parts():
                out.append((d, w, R))
                d += L
            out.append((d, None, 0))
        return out

    def object_list(self, scenery_n):
        des, sp = self.design, self.spec
        objs = []
        if not self.goal:
            objs.append(Obj(1920, 'R fork', 'fork', 'the fork\'s sign (set 17\'s, from 1880)'))
        for a, b in self.zones:
            objs.append(Obj(a, 'arches', 'arch', 'an arch zone opens'))
            for d in range(a + 30, b - 14, sp.get('arch_step', 5)):
                objs.append(Obj(d, 'arch', 'arch'))
            objs.append(Obj(b, 'arches', 'arch', 'the arch zone closes'))
        # signs: a kind's tiles at a time
        last_kind, last_end = None, -100
        for c in self.cxs:
            n = c.signs if c.signs is not None else des.signs(self, c)
            if not n:
                continue
            kind = c.sign_kind()
            ds = [c.start - 20 - 10 * i for i in range(n)][::-1]
            if ds[0] < coursec.LAP_BOARD + 2:
                continue
            if kind != last_kind and ds[0] < last_end + 24:
                continue
            ways = c.ways()
            what = {0: 'a left bend\'s', 1: 'a right bend\'s', 2: 'an S\'s (on the right)',
                    3: 'an S\'s (on the left)'}[kind]
            self.sign_windows.append((ds[0] - 3, ds[-1] + 3, SIGN_SIDE[kind]))
            for i, d in enumerate(ds):
                objs.append(Obj(d, f'{SIGN_SIDE[kind]} sign {kind}', 'sign',
                                f'signs: {what}, before the {"left" if ways[0] == "L" else "right"} at '
                                f'{c.start}' if i == 0 else None))
            last_kind, last_end = kind, ds[-1]
        fixed = list(objs)
        end = SCEN_END[self.goal]
        self.srng = random.Random((sp.get('seed', self.k) * 7919 + des.seed) * 100 + 99)
        scen = des.scenery(self, scenery_n, end) if scenery_n > 0 else []
        scen = [o for o in scen if not any(a <= o.d <= b and o.item.split()[0] == side
                                           for a, b, side in self.sign_windows)]
        busy = [(a - 4, b + 22) for a, b in self.zones]
        scen = [o for o in scen if not overlaps(o.d, o.d + 1, busy) and 0 < o.d <= end]
        scen.sort(key=lambda o: o.d)
        last, kept = {}, []
        for o in scen:                          # (one a side every 4 units at most)
            side = o.item.split()[0]
            if o.d - last.get(side, -100) >= 4:
                kept.append(o)
                last[side] = o.d
        scen = kept
        return capacity(fixed + scen)

    # ---- the lists
    def bends(self):
        """[(distance, text, comment)] in each list's order (both merged)."""
        views, drives = [], []
        for c in self.cxs:
            d = c.start
            ps = c.parts()
            for (w, R, L), s in zip(ps, c.seqs):
                views.append((d - LEAD, f'see {w} {s}'))
                drives.append((d, f'drive {w} {R}'))
                d += L
            views.append((d - LEAD, f'see {ps[-1][0]} {c.seqs[-1]}'))
            drives.append((d, 'drive straight'))
        return views, drives

    def shapes(self):
        sp = self.spec
        out = [(10 if self.k == 0 else 0, 'set 0', 'the road\'s tiles')]
        if self.zones:
            out.append((min(a for a, _ in self.zones) - 40, 'set 19', 'the arches\' tiles'))
        if sp.get('swap'):
            d, s, note = sp['swap']
            out.append((d, f'set {s}', note))
        if self.widen:
            w0, w1 = self.widen
            out.append((w0 - 30, 'set 1', 'the wide road\'s tiles'))
            out.append((w0, 'hill widen rate 5', 'six lanes'))
            out.append((w1, 'hill narrow rate 5', 'back to four'))
            out.append((w1 + round(hill_len('narrow', 5)) + 10, 'set 0', 'the road\'s tiles'))
        for h in self.hills:
            for i, (d, name, rate) in enumerate(h.records()):
                out.append((d, f'hill {name} rate {rate}', h.note if i == 0 else ''))
        if not self.goal:
            out.append((1880, 'set 17', 'the fork\'s sign'))
        return sorted(out, key=lambda x: x[0])

    def text(self):
        des, sp, k = self.design, self.spec, self.k
        _, h, route = FRAME[k]
        t = self.time
        tr = self.traffic
        head = [
            f'# {STAGE_FILES[k]}.course: stage {self.name}, {des.title} (design {des.letter}),',
            f'# written by tools/native/courses/{des.module}.py (coursegen.py): seed {sp.get("seed", k)}',
            '#']
        for line in sp['note'].split('\n'):
            head.append(f'# {line}' if line else '#')
        head.append('#')
        head += [f'# {x}' for x in self.facts()]
        head += [
            f'stage    {self.name:18s}# index {k}: {coursec.PLACES[k]}',
            f'time     {t[0]} {t[1]} {t[2]:<12d}# seconds given, difficulty 0, 1, 2 (make adds TIME_PLUS)',
            f'traffic  {tr[0]:02X} {tr[1]:02X} {tr[2]:02X}{"":10s}# loops between the traffic\'s tries, difficulty 0, 1, 2',
            'colours',                          # (the inks' line: vocab.py writes it)
            f'horizon  {h[1]:02X}{h[0]:02X} {h[3]:02X}{h[2]:02X} {h[4]:02X}       # the panorama\'s place (horizon.py\'s)',
            f'route    {route:02X}                # the ranking\'s route code (summed)',
            '', 'bends']
        views, drives = self.bends()
        vi = di = 0
        for c in self.cxs:
            head.append('')
            head.append(f'  # {c.describe()}')
            n = len(c.parts()) + 1
            for _ in range(n):
                d, s = views[vi]
                head.append(f'  {d:4d} {s}')
                d, s = drives[di]
                head.append(f'  {d:4d} {s}')
                vi += 1
                di += 1
        head += ['', '  # the lists\' ends (never reached: the fork comes at 1948)',
                 '  2029 see end', '  2048 drive end', '', 'shapes']
        for d, s, note in self.shapes():
            line = f'  {d:4d} {s}'
            head.append(f'{line:30s}# {note}' if note else line)
        head += ['', 'objects']
        layout_of = {v: name for name, v in FAM.items()}
        seg = []

        def flush():
            if seg:
                recs = [(o.d, *o.record(), 0) for o in seg]
                head.extend(coursec.runs(recs, layout_of))
                seg.clear()
        for o in self.objects:
            if o.note:
                flush()
                head.append(f'  # {o.note}')
            seg.append(o)
        flush()
        return '\n'.join(head) + '\n'

    def facts(self):
        """The stage's numbers, for its header."""
        rs = [R for c in self.cxs for _, R, _ in c.parts()]
        turn = sum(abs(t) for c in self.cxs for t in c.turns())
        nb = sum(len(c.parts()) for c in self.cxs)
        kinds = {}
        for o in self.objects:
            kinds[o.kind] = kinds.get(o.kind, 0) + 1
        n_h = len(self.hills) + (1 if self.widen else 0)
        bot = (f'the racing bot {self.spec["bot"]:.1f} s '
               f'{"to the goal line" if self.goal else "with its fork section"} (course_bot.py, '
               f'difficulty 1: the mean of its runs){self.design.bot_on}; the times from it'
               if 'bot' in self.spec else
               f'the racing bot\'s lap by the model {self.model_time:.0f} s with its fork section; '
               f'the times from it')
        if 'bot_final' in self.spec:
            bot += (f'; on the ROM with them {self.spec["bot_final"]:.1f} s (difficulty 1\'s time with '
                    f'TIME_PLUS {self.time[1] + self.design.time_plus - self.spec["bot_final"]:+.1f} s '
                    f'on it)')
        return [f'{nb} bends (radius {min(rs)}-{max(rs)}, {math.degrees(turn):.0f} deg in all), '
                f'{n_h} hills' + (' (one the widening)' if self.widen else '') + ', '
                f'{kinds.get("scenery", 0)} scenery, {kinds.get("sign", 0)} signs'
                + (f', {kinds.get("arch", 0)} arch records' if self.zones else '')] + textwrap.wrap(bot, 76)


# --- scenery styles (the designs choose) ---------------------------------------------------------
def fam_at(fams, i, d):
    """fams: a list (taken in turn) or a function of (distance, i)."""
    return fams(d, i) if callable(fams) else fams[i % len(fams)]


def sections(rng, start, end, cover, sec=(300, 500)):
    """Spans inside start-end covering about `cover` units: sections of
    about `sec`, open stretches between them."""
    avail = end - start
    cover = min(cover, avail)
    if cover >= avail - 30:
        return [(start, end)]
    m = max(1, round(cover / ((sec[0] + sec[1]) / 2)))
    lens = [rng.uniform(0.7, 1.3) for _ in range(m)]
    lens = [cover * x / sum(lens) for x in lens]
    gaps = [rng.uniform(0.5, 1.5) for _ in range(m + 1)]
    gaps = [(avail - cover) * x / sum(gaps) for x in gaps]
    out, d = [], start + gaps[0]
    for L, g in zip(lens, gaps[1:]):
        out.append((round(d), round(d + L)))
        d += L + g
    return out


def avenue(st, n, end, fams, step=4, start=8, sec=(300, 500), both=True):
    """Avenues: sections lined both sides in turn every `step` units (or,
    both=False, one side a section, the sides in turn: rows), open views
    between; about n objects."""
    rng = st.srng
    spans = sections(rng, start, end, n * step, sec)
    out, i = [], 0
    side0 = rng.choice('LR')
    for k, (a, b) in enumerate(spans):
        side = side0 if k % 2 == 0 else OTHER[side0]
        d = a
        while d <= b:
            f = fam_at(fams, i, d)
            if f:
                out.append(Obj(d, f'{side} {f}', 'scenery'))
            if both:
                side = OTHER[side]
            d += step
            i += 1
    return out


def scattered(st, n, end, fams, start=8, least=6):
    """Singles, the sides in turn, evenly spread (at least `least` apart)."""
    if n <= 0:
        return []
    step = max(least, (end - start) / n)
    out, d, side, i = [], start + st.srng.uniform(0, step), st.srng.choice('LR'), 0
    while d <= end:
        f = fam_at(fams, i, round(d))
        if f:
            out.append(Obj(round(d), f'{side} {f}', 'scenery'))
        side = OTHER[side]
        d += step * st.srng.uniform(0.8, 1.2)
        i += 1
    return out


def groups(st, n, end, fams, size=(5, 8), step=4, start=20, both=True):
    """Groups (rings of stones, clumps): `size` objects every `step` units,
    both sides in turn (or one), the groups evenly spread."""
    rng = st.srng
    m = max(1, round(n / ((size[0] + size[1]) / 2)))
    span = (end - start) / m
    out, i = [], 0
    for g in range(m):
        k = rng.randint(*size)
        a = start + g * span + rng.uniform(0, max(0, span - k * step))
        side = rng.choice('LR')
        for j in range(k):
            d = round(a + j * step)
            if d > end:
                break
            f = fam_at(fams, i, d)
            if f:
                out.append(Obj(d, f'{side} {f}', 'scenery'))
            if both:
                side = OTHER[side]
            i += 1
    return out


def at_bends(st, n, end, fams, step=5, before=30, start=8):
    """Scenery close in the bends: on each part's outside, from `before`
    units before it to its end, every `step`; on the straights between,
    singles evenly spread (the sides in turn); about n."""
    rng = st.srng
    spans = []
    for c in st.cxs:
        d = c.start
        for i, (w, R, L) in enumerate(c.parts()):
            spans.append((d - (before if i == 0 else 0), d + L, OTHER[w]))
            d += L
    inside = sum(b - a for a, b, _ in spans)
    k_bend = inside / step
    if k_bend > n:
        step = max(step, inside / max(1, n * 0.8))
        k_bend = inside / step
    out, i = [], 0
    for a, b, side in spans:
        d = a
        while d <= min(b, end):
            f = fam_at(fams, i, round(d))
            if f:
                out.append(Obj(round(d), f'{side} {f}', 'scenery'))
            d += step
            i += 1
    rest = max(0, n - len(out))
    if rest:
        busy = [(a - 8, b + 8) for a, b, _ in spans]
        free = (end - start) - sum(max(0, min(b, end) - max(a, start)) for a, b in busy)
        cand = scattered(st, round(rest * (end - start) / max(1, free)), end, fams, start=start)
        out += [o for o in cand if not overlaps(o.d, o.d + 1, busy)]
    return out


def posters_then_farms(swap):
    """2b: the posters until set 18 (they must have passed), the farm
    boards after it."""
    return lambda d, i: 'poster' if d < swap - 24 else ('farm' if d > swap + 6 else None)


def pair(a, b):
    """Two families, two of each in turn."""
    return lambda d, i: a if (i // 2) % 2 == 0 else b


# --- the design and its set ---------------------------------------------------------------------
def traffic_rows(t1):
    """Difficulty 0 and 2 from 1: 0 a row lighter (#10 loops more between
    the tries: difficulty 0 is the easier), 2 much denser (the decompiled
    rows: 4F 1F, 3F 0F, 2F 07, 1F 03, 0F 00)."""
    pts = [(0x0F, 0x00), (0x1F, 0x03), (0x2F, 0x07), (0x3F, 0x0F), (0x4F, 0x1F), (0x5F, 0x2F), (0x6F, 0x3F)]
    if t1 <= 0x0F:
        t2 = 0
    else:
        t2 = next(round(b0 + (t1 - a0) * (b1 - b0) / (a1 - a0)) for (a0, b0), (a1, b1) in zip(pts, pts[1:])
                  if a0 <= t1 <= a1)
    return [min(0xFF, t1 + 0x10), t1, t2]


BOT_SLOW = 1.10                         # the racing bot's laps against the model's (measured on
                                        # the decompiled 1, 2a, 4c, C: 56.9 53.3 60.5 58.3 s)


def bot_accel(v):
    """The bot's speed gained a game second (measured: low gear to 190,
    then high: 260 in ~2.5 s more, 280 in 3 more, 290 slowly)."""
    return 70 if v < 190 else 27 if v < 260 else 6.5 if v < 280 else 1.0


def lap(drives, v0, length=STAGE_LEN):
    """Game seconds (15 race loops) for `length` units at the racing bot's
    pace: full throttle, but over 120 + 2R in a bend under
    90 it lifts (-30 a second), 15 over it brakes (-200)."""
    j, R, d, v, t = 0, 0, 0.0, float(v0), 0.0
    while d < length:
        while j < len(drives) and drives[j][0] <= d:
            R = drives[j][2] if drives[j][1] else 0
            j += 1
        fast = 120 + 2 * R if R and R < 90 else 300
        if v > fast + 15:
            v -= 200 / 15
        elif v > fast:
            v -= 30 / 15
        else:
            v = min(293, v + bot_accel(v) / 15)
        d += v * 0x280 / 65536
        t += 1 / 15
    return t, v


def model_time(stage):
    """The stage at the bot's pace (from standstill on stage 1, else from
    the gate at 260), then its fork section to the next stage (436 units)
    or the goal (220), times BOT_SLOW."""
    t, v = lap(stage.drives, 0 if stage.k == 0 else 260)
    t2, _ = lap([], v, 220 if stage.goal else 436)
    return (t + t2) * BOT_SLOW


class Design:
    """A design: its name, its stages' specs and its policies (overridden
    by design_b.py)."""
    name = letter = title = module = ''
    seed = 0
    swing = 95                  # the heading kept within this of the stage's direction
    min_gap = 40
    time_plus = 10              # make's TIME_PLUS, which the times assume
    bot_on = ''                 # (where the spec's `bot` was measured, if not on these times)
    margin_first = 14           # the racing bot's margin at the first checkpoint (difficulty 1)
    margin = -2                 # each later stage's on it (the margins tightening along a route)
    spread = 2                  # difficulty 0's seconds more a stage, 2's fewer

    def times(self, st):
        """[difficulty 0, 1, 2]: the racing bot's time on the stage with its
        fork section, a goal's to 1948 (the spec's `bot`: course_bot.py, in
        the game's traffic) and the design's margin there, less make's
        TIME_PLUS; with no bot's time, the model's (model_time) the same way."""
        bot = st.spec.get('bot', st.model_time)
        rule = math.floor(bot + (self.margin_first if st.k == 0 else self.margin) - self.time_plus + 0.5)
        top = 99 - self.time_plus - self.spread     # (difficulty 0's with TIME_PLUS: the clock's 99)
        t1 = min(top, max(40, rule))
        if rule >= top:
            print(f'{self.name} stage {st.name}: the rule\'s {rule} s, the most the clock takes {top} (difficulty '
                  f'0\'s {top + self.spread} + TIME_PLUS {self.time_plus} = 99): {rule - top} s lost, no TIME_PLUS '
                  f'above {self.time_plus}')
        elif rule < 40:
            print(f'{self.name} stage {st.name}: the rule\'s {rule} s, 40 at least: {40 - rule} s added')
        return [t1 + self.spread, t1, t1 - self.spread]
    total_margin = 40           # bank 3 left free at least
    density = 1.0               # scenery objects a weight

    @staticmethod
    def gap_weight(rng):
        """A straight's share of the stage's straights (before the least)."""
        return rng.uniform(0.4, 1.6)
    stages = []                 # 15 dicts

    def complexes(self, st, rng):
        raise NotImplementedError

    def hills(self, st, rng):
        """The spec's hills: (name, rate) or (name, rate, hold, close),
        each with an optional at=distance last (a dict)."""
        out = []
        for h in st.spec.get('hills', ()):
            at = h[-1].get('at') if isinstance(h[-1], dict) else None
            note = h[-1].get('note', '') if isinstance(h[-1], dict) else ''
            h = h[:-1] if isinstance(h[-1], dict) else h
            if len(h) == 2:
                out.append(Hill(h[0], h[1], note=note, at=at))
            else:
                out.append(Hill(h[0], h[1], hold=h[2], close=h[3], note=note, at=at))
        return out

    def signs(self, st, c):
        return 4

    def scenery(self, st, n, end):
        """The spec's style: scen=dict(style=avenue|rows|scattered|groups|
        bends, fams=[...] or a function of (distance, i), its options)."""
        sc = dict(st.spec.get('scen') or {})
        if not sc:
            return []
        style, fams = sc.pop('style'), sc.pop('fams')
        if style == 'avenue':
            return avenue(st, n, end, fams, **sc)
        if style == 'rows':
            return avenue(st, n, end, fams, both=False, **sc)
        if style == 'scattered':
            return scattered(st, n, end, fams, **sc)
        if style == 'groups':
            return groups(st, n, end, fams, **sc)
        if style == 'bends':
            return at_bends(st, n, end, fams, **sc)
        raise ValueError(style)


def bytes_of(st):
    views, drives = st.bends()
    return 3 * (len(views) + 1) + 4 * (len(drives) + 1) + 4 * len(st.shapes()) + 2 + 4 * len(st.objects) + 2


def scenery_count(st):
    return sum(1 for o in st.objects if o.kind == 'scenery')


def build(design, out_dir=None, verbose=True):
    """Lay out every stage, its scenery by its weight (the design's count of
    scenery objects, times `density`), each stage within its two sectors,
    bank 3 within its room; write its layouts' stage files (vocab.py's
    input: no set.course)."""
    out_dir = out_dir or os.path.join(HERE, design.name)
    stages = [Stage(design, k, spec) for k, spec in enumerate(design.stages)]
    room = LISTS_ROOM - FORK_BYTES - design.total_margin
    density = design.density
    for _ in range(12):
        for st in stages:
            want = round(st.spec.get('weight', 100) * density)
            n0, n1, best = 0, 4 * want + 40, 0
            while n0 <= n1:                     # (the input count whose kept scenery is about want)
                n = (n0 + n1) // 2
                st.lay(n)
                if scenery_count(st) <= want and bytes_of(st) <= STAGE_CAP:
                    best, n0 = n, n + 1
                else:
                    n1 = n - 1
            st.lay(best)
        used = sum(bytes_of(st) for st in stages)
        if used <= room:
            break
        density *= room / used * 0.99
    if verbose:
        print(f'{design.name}: bank 3 {used + FORK_BYTES} of {LISTS_ROOM} (the scenery x{density:.2f})')
    for st in stages:
        problems = validate(st)
        if problems:
            raise SystemExit(f'{design.name} stage {st.name}: ' + '; '.join(problems))
        st.model_time = model_time(st)
        st.time = design.times(st)
        st.traffic = traffic_rows(st.spec['traffic'])
    # the files
    os.makedirs(out_dir, exist_ok=True)
    for f in os.listdir(out_dir):
        if f.endswith('.course'):
            os.remove(os.path.join(out_dir, f))
    for st in stages:
        open(os.path.join(out_dir, STAGE_FILES[st.k] + '.course'), 'w').write(st.text())
    return stages


def seq_ends(st, v=TOP):
    """Where each picture sequence ends (its #FF read a step of its own), the
    list played at v units a loop: [(record distance, end distance)]."""
    views, _ = st.bends()
    recs = [(d, s.split()[2]) for d, s in views]
    out, dist, i, cur = [], 0.0, 0, None
    while dist < STAGE_LEN + 200 and (i < len(recs) or cur):
        if cur is None:
            if i < len(recs) and dist >= recs[i][0]:
                d0, name = recs[i]
                cur = [d0, d0 + 2, SEQ_N[name]]         # (its profiles, then the #FF step)
                i += 1
        elif dist >= cur[1]:
            cur[1] += 2
            cur[2] -= 1
            if cur[2] < 0:
                out.append((cur[0], dist))
                cur = None
        dist += v
    if cur:
        out.append((cur[0], float('inf')))
    return out


def validate(st):
    """The engine's limits check doesn't see yet (the courses' review): no
    picture sequence running at 1948 (F1: the picture would freeze), set 17
    in before the fork's sign and no scenery out after it (F2), no widening
    open at the fork (F6), scenery layouts under 248 (F5), times <= 89."""
    out = []
    for v in (TOP, 2.0):
        ends = seq_ends(st, v)
        late = [(d, e) for d, e in ends if e > STAGE_LEN - 30]
        if late:
            out.append(f'F1: the picture at {late[0][0]} still running at {late[0][1]:.0f} ({v:.2f} a loop)')
    if not st.goal:
        # the shapes at top speed: when set 17 loads (after any hill running)
        busy_to, at17 = 0.0, None
        for d, s, _ in st.shapes():
            start = max(d, busy_to)
            if s.startswith('hill'):
                name, rate = s.split()[1], int(s.split()[3])
                busy_to = start + hill_len(name, rate)
            elif s == 'set 17':
                at17 = start
        if at17 is None or at17 > 1900:
            out.append(f'F2: set 17 loads at {at17}')
        last = max((o.d for o in st.objects if o.kind == 'scenery'), default=0)
        if at17 is not None and last + 3 >= at17:
            out.append(f'F2: scenery at {last}, set 17 at {at17:.0f}')
    if st.widen and st.widen[1] > 1800:
        out.append('F6: the widening open late')
    for o in st.objects:
        t, p = o.record()
        if t in (9, 10) and p + 5 >= 248:
            out.append(f'F5: layout {p:02X}')
    return out


def check(out_dir):
    """The set as setimage.py checks it (coursec.py check_set on its
    layouts and frozen.py's graphic sets' jobs, TIME_PLUS 10)."""
    import frozen
    import layouts
    cs = coursec.read_set(out_dir)
    img = coursec.compile_set(cs)
    base = bytearray(0x40000)
    base[layouts.B3:layouts.B3 + layouts.SIZE] = layouts.bank3(out_dir)
    rep = coursec.check_set(cs, img, bytes(base), 10, frozen.gfx())
    return cs, img, rep


def main(argv):
    import importlib
    to = argv[argv.index('--to') + 1] if '--to' in argv else None
    names = [a for i, a in enumerate(argv) if not a.startswith('--') and (i == 0 or argv[i - 1] != '--to')]
    mod = importlib.import_module(names[0] if names else 'design_b')
    des = mod.DESIGN
    if '--layouts' in argv:
        raise SystemExit('--layouts: gone (the layouts alone, in the decompiled '
                         'vocabulary, are no set)')
    if not getattr(des, 'vocabulary', False):
        raise SystemExit(f'{des.name}: a design without our vocabulary (vocab.py) has no set.course to be '
                         'written with')
    out = to or os.path.join(HERE, des.name)
    import vocab
    with tempfile.TemporaryDirectory() as tmp:
        lay = os.path.join(tmp, des.name)
        build(des, lay)
        vocab.write(lay, out, frame=frame())
    cs, img, rep = check(out)
    print('\n'.join(coursec.summary(cs, img, rep)))
    for x in rep.warnings:
        print(f'warning: {x}')
    for x in rep.errors:
        print(f'error: {x}')
    print(f'{out}: {len(rep.errors)} errors, {len(rep.warnings)} warnings')
    if rep.errors:
        raise SystemExit(1)


if __name__ == '__main__':
    sys.path.insert(0, HERE)
    main(sys.argv[1:])
