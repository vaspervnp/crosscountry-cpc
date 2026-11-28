#!/usr/bin/env python3
"""A course set's own road, generated (tools/native/courses/COURSES.md
"The road"; roadc.py reads the text it writes): the 22
shapes and the hills' sequences on them made from what they mean, a
camera over a land of hills (vocab.py's ROAD: the user's design A, "true
land").

  the camera       the car's line (depth 47, d = 20/48 units ahead) on line
                   191 at scale 151; the flat road's far end (d 20) on line
                   128; its half width 2 (y - 127): 4 pixels wider a line
                   (the flat road's widths the decompiled road's, pair for
                   pair, so the gate, the arches and the start's art stay on
                   it; its pens ours: the edges at the border, the bands by
                   distance);
                   the eye one eye height over the road under the car, its
                   level, the horizon, on line 127 - 0.425 B (~111.6) (the
                   car's pitch frame shows the slope: its nose up climbing)
  the perspective  the lateral scale s(d) = A / (d + C) - B (a perspective
                   from C units behind the car, its far end pulled to the
                   horizon, through s = 151 at the car: A, C fitted once to
                   the flat road the sprites' sizes by depth were drawn for,
                   tc_pics's), the half width 0.85 s; heights by the true
                   perspective: a point z eye heights over the road under the
                   car K z / (d + C) lines higher (K = 0.425 A, the flat
                   road's own depression); the road hidden where a nearer
                   part of it is higher on the screen, seen again where it
                   rises above that (exact occlusion, a sample about a 26th
                   of a line); drawn to d 20 (where depth 0 is)
  the cross-section  lanes, their separators and the red edges as fractions
                   of the half width, the edges at the road's border
  the bands        6 classes by distance: a class every 1/2.4 units (one
                   cycle each 2.5 units, the bands' phase's 2.4 a unit),
                   class 1 at the car; a line spanning more than half a band
                   the class of the depth that stands on it alone
  the depths       depth n (d = 20 (48 - n) / 48) at the scale the law gives
                   its distance (the scale the distance's alone, on a hill
                   too: the sprites' sizes are by depth), on the line near
                   where the geometry draws d whose pair's road is as wide
                   (within roadc.py's 6 or 10%: an object in its lane on the
                   road it stands on) and whose band is d's or the next (as
                   the decompiled road's), or the depth before's line (far off, where a line
                   spans more than a band); hidden behind a crest, past the
                   top's cut (more than CUT_TIP lines above the shape's
                   first line), or where no line near d draws the road that
                   wide (d's road not drawn: a brow's drop seen edge-on
                   falls in a pair or two drawn at another distance's width,
                   as the decompiled road's beyond-a hides its dip); a brow one hidden run
                   (road_test.py: no run seen between two hidden ones all on
                   one line)
  the shapes       snapshots: the view from a place on a terrain, each with
                   its rows (its first line a row's, the road's top cut by
                   at most a line at an edge, 4 at a narrow tip: the
                   snapshots' places put their tops on rows), its scroll
                   lines (the even L >= 8n whose spread fits the depths'
                   scales best, roadc.py's measure, then the near road's), its
                   pitch (the slope at the car), its panorama's hidden rows
                   none (the panorama on the road's top: the
                   user's choice over the horizon's place, ~111.6, which a
                   climb whose top is above it hides)
  the terrain      a road's grade (eye heights a unit) between knots, eased
                   by a half cosine (a vertical curve: raised-cosine swells
                   and hollows), held after the last; its height the integral
  the hills        a drive through a hill's terrain, a pair every `step`
                   units (its view at the middle; a stage plays it at its
                   rate, 2 (rate + 1) units a pair: a terrain's lengths
                   stretched by that over `step`, its grades the same), each
                   step the snapshot
                   nearest its picture or the one before held, where the
                   change isn't worth its redraw (`hold` pixels of picture a
                   line pair redrawn: Viterbi over the drive); a held hill
                   (rise, descent) in two: its first half to its held view,
                   its second from there
  the six lanes    (19-21, the hills `widen` and `narrow`) the flat road with
                   its lateral scale widened, the depths' with it (the objects
                   and the traffic drawn at their x times each depth's scale,
                   as on the engine's six lanes: spread over the wider road;
                   depth 47's the traffic's collision's): in three even steps
                   to `six`'s scale, the first two our three lanes wider, the
                   last each lane split in two (six lanes); the lines past the
                   window's 256 pixels in their other rows (where the masks
                   show the road beyond: a column c under 128 the line's x
                   256 + c, from 128 its x c - 256), the depths at the widened
                   scale on lines as wide, the car's (depth 47) too; the car in
                   an outer lane carried to the six lanes' outer lane's centre
                   in three even steps (`delta`: v_shape_delta, its x moved by the
                   change)
  the off-road     (st_sand) the car (`car`: its half width) wholly on the road
                   while |x| < b, touching it while |x| < c: b, c the law's
                   half width at the car's line, 191 (depth 47's scale x 0.85;
                   the pair drawn there from line 190 is 2-3 pixels narrower:
                   the car may overhang its drawn edge by that), less and more
                   the car's half width; shapes 0-18 one pair (their car's
                   scale 151), each six-lane shape its own

Usage: roadvocab.py choose      the snapshots whose pictures are nearest
                                vocab.py's ROAD's drives' steps (greedy,
                                then swaps: its `snapshots`; by the picture
                                alone: the hills' Viterbi, weighing the
                                redraws and the end on the flat road too,
                                leaves some unused, 2 of the 18 today)
       roadvocab.py text OUT    the road's text (vocab.py's ROAD)
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
import build  # noqa: E402
import roadc  # noqa: E402

D0 = roadc.UNITS_A_DEPTH            # depth 47's distance: the car's line, line 191
DMAX = 20.0                         # depth 0's: the road's far end
EDGE_K = roadc.HALF                 # half width a scale
HW_LINE = 2.0                       # the flat road's half width a line
Y_VANISH = 127                      # the flat road's half width 0 there
BAND = 2.4                          # band classes a unit (stage.asm ph_step: a cycle each 2.5 units)
TIP_HW = 6                          # a road's top line this narrow is a tip (a row may cut 4 lines of it)
CUT_TIP, CUT_EDGE = 4, 1            # lines a row boundary may cut off the road's top: a tip, an edge
PITCH_SLOPE = 0.03                  # eye heights a unit at the car: its nose up above, down below the negative
MISS = 16                           # (the picture's error: a pair one road has and the other not, in pixels)


class Law:
    """The camera's perspective: s(d) = A / (d + C) - B through s(D0) = 151."""

    def __init__(self, a, c):
        self.a, self.c = a, c
        self.b = a / (D0 + c) - roadc.CAR[1]
        self.k = EDGE_K / HW_LINE * a

    def scale(self, d):
        return self.a / (d + self.c) - self.b

    def halfwidth(self, d):
        return EDGE_K * self.scale(d)

    def y_flat(self, d):
        return Y_VANISH + self.halfwidth(d) / HW_LINE

    def y(self, d, z):
        return self.y_flat(d) - self.k * z / (d + self.c)


def band_class(d):
    return int(math.floor(BAND * (d - D0) + 1e-9)) % 6 + 1


def frange(a, b, step):
    out = []
    while a < b - 1e-9:
        out.append(a)
        a += step
    return out


# --- the terrain ---------------------------------------------------------------------------------
class Terrain:
    """A road's height (eye heights) along the course (units) from its grade:
    knots (s, g), the grade eased between them by a half cosine, held after
    the last; 0 at the first knot (flat before it)."""

    def __init__(self, name, knots):
        self.name, self.knots = name, sorted(knots)
        self.base = [0.0]
        for (s0, g0), (s1, g1) in zip(self.knots, self.knots[1:]):
            self.base.append(self.base[-1] + (g0 + g1) / 2 * (s1 - s0))

    def z(self, s):
        k = self.knots
        if s <= k[0][0]:
            return k[0][1] * (s - k[0][0])
        for i, ((s0, g0), (s1, g1)) in enumerate(zip(k, k[1:])):
            if s <= s1:
                ln, x = s1 - s0, s - s0
                return self.base[i] + g0 * x + (g1 - g0) / 2 * (x - ln / math.pi * math.sin(math.pi * x / ln))
        return self.base[-1] + k[-1][1] * (s - k[-1][0])

    def slope(self, s, h=0.05):
        return (self.z(s + h) - self.z(s - h)) / (2 * h)

    def end(self):
        return self.knots[-1][0]


FLAT = Terrain('flat', [(0, 0.0), (1, 0.0)])


class View:
    """The road ahead from course position t (the car's line at t + D0): per
    display line its distance where the road is seen there (lines[y]), the road's
    top line, the places it comes out from behind a crest (occl)."""
    STEP = 0.003                    # (a sample's step at the car: about a 26th of a line, 0.039)

    def __init__(self, law, terrain, t):
        self.law, self.terrain, self.t = law, terrain, t
        self.z0 = terrain.z(t + D0)
        ds, d = [], D0
        while d < DMAX:
            ds.append(d)
            d += self.STEP * (d + law.c) ** 2 / 30
        ds.append(DMAX)
        self.samples = []           # (d, y, seen)
        ymin = 1e9
        for d in ds:
            y = law.y(d, terrain.z(t + d) - self.z0)
            seen = y < ymin + 1e-9
            if seen:
                ymin = y
            self.samples.append((d, y, seen))
        self.lines, self.occl = {}, []
        ys, prev, last = 192, None, None
        for d, y, seen in self.samples:
            if not seen:
                prev = None
                continue
            if prev is None and last is not None:       # (out from behind a crest)
                self.occl.append((ys, last[0], d))
            while ys - 1 >= y - 1e-9 and ys - 1 >= 0:
                ys -= 1
                if ys <= 191:
                    if prev and prev[1] > ys:           # (the crossing between two samples seen)
                        self.lines[ys] = prev[0] + (prev[1] - ys) / (prev[1] - y) * (d - prev[0])
                    else:
                        self.lines[ys] = d
            prev = last = (d, y)
        self.top = min(self.lines) if self.lines else 192

    def z(self, d):
        return self.terrain.z(self.t + d) - self.z0

    def y(self, d):
        return self.law.y(d, self.z(d))

    def visible(self, d, tol=0.05):
        """d is seen: no nearer road point higher on the screen by more than tol lines."""
        y = self.y(d)
        for dd, yy, _ in self.samples:
            if dd >= d - 1e-9:
                break
            if yy < y - tol:
                return False
        return True

    def hidden_end(self):
        return max(d for d, _, v in self.samples if v) < DMAX - 0.05

    def slope(self):
        return self.terrain.slope(self.t + D0)

    def first_line(self):
        """The shape's first line (a row's) and the lines it cuts off the
        road's top, or None (no row keeps the cut within CUT_TIP / CUT_EDGE,
        or the road shorter than 4 rows)."""
        T = self.top
        first = 96 if T < 96 else 8 * math.ceil(T / 8)
        if first > 192 - 8 * roadc.ROWS[0] or first not in self.lines:
            return None
        tip = self.law.halfwidth(self.lines[first]) <= TIP_HW
        if first - T > (CUT_TIP if tip or T < 96 else CUT_EDGE) and not (T < 96 and tip):
            return None
        return first

    def widths(self, first=None):
        """Per pair line 92-190 the road's half width (0: none), from `first`
        (a shape's) or the road's top."""
        lo = self.top if first is None else first
        return [self.law.halfwidth(self.lines[y]) if y >= lo and y in self.lines else 0.0 for y in range(92, 191, 2)]


def picture_error(wa, wb):
    """Two roads' difference: per pair their half widths', a pair one has
    road on and the other not MISS more (the outline: an edge, the far road)."""
    return sum(abs(a - b) + (MISS if (a > 0) != (b > 0) else 0) for a, b in zip(wa, wb))


# --- the shapes ------------------------------------------------------------------------------------
class Design:
    """vocab.py's ROAD: the camera, the cross-section, the terrains, the
    hills' drives and the snapshots -> the shapes and the hills."""

    def __init__(self, p):
        self.p = p
        self.law = Law(*p['perspective'])
        self.terrains = {k: Terrain(k, v) for k, v in p['terrains'].items()}

    # the cross-section
    def half_line(self, hw, k, lanes=None):
        """A line's left half from x -128 to 127 (index x + 128; the line
        symmetric about 127.5): the road 128 - hw .. 127 + hw of band class
        k, red edges at its border, the lanes' separators where a lane is at
        least 4 pixels wide (an even count's middle one on the centre, half a
        side), each with the road both sides."""
        n, edge, sep = self.p['cross_section']
        lanes = lanes or n
        hw = max(1, min(255, hw))
        left = 128 - hw
        half = [roadc.SAND] * (left + 128) + [k] * hw
        marks = []
        if hw <= 2:                                 # (the far tip: all edge)
            marks.append((left, hw, True))
        else:
            e = max(1, min(15, int(round(edge * hw))))
            marks.append((left, e, True))
            if hw >= 2 * lanes:
                w = max(1, min(15, int(round(sep * hw))))
                last = left + e
                for j in range(1, lanes // 2 + 1):
                    if 2 * j == lanes:              # (the centre's: mirrored)
                        x0, wj, fits = 128 - (w + 1) // 2, (w + 1) // 2, True
                    else:
                        x0, wj = int(round(128 - hw + 2 * hw * j / lanes - w / 2)), w
                        fits = x0 + w < 128
                    if x0 > last and fits:          # (the road both sides)
                        marks.append((x0, wj, False))
                        last = x0 + wj
        for x0, w, is_edge in marks:
            for x in range(x0, min(128, x0 + w)):
                half[x + 128] = (0x18 if is_edge else 0x10) + k
        return half

    def pens(self, hw, k, lanes=None):
        """A line's 256 pens (half_line's, x 0-255), and its other row's (the
        road past the window: its x 256-383 in columns 0-127, mirrored), or
        None where the road is within the window."""
        half = self.half_line(hw, k, lanes)
        main = half[128:] + half[:127:-1]
        out = half[127::-1] + half[:128]
        return main, (out if any(p != roadc.SAND for p in out) else None)

    def shape(self, num, name, view, note, wide=(1.0, None)):
        """A roadc.Shape from a view (wide: the lateral scale's widening and
        the lanes, the six lanes'; their road past the window in other rows)."""
        law = self.law
        scale, lanes = wide
        first = 128 if view.terrain is FLAT else view.first_line()
        if first is None:
            raise ValueError(f'{name}: no row for its top line {view.top}')
        sh = roadc.Shape(num, name)
        sh.note = note
        sh.rows, sh.delta = (192 - first) // 8, 0
        hws = {}
        for y in range(first, 191, 2):
            d = view.lines[y]
            hws[y] = (max(1, min(127 if scale == 1 else 255, int(round(scale * law.halfwidth(d) + 1e-9)))),
                      band_class(d))
        sh.depth = self.depths(view, first, hws, scale)
        # a pair spanning more than half a band draws one of its bands' classes: one the depths standing
        # on its lines alone take (their own or the next: the bands where the objects are, roadc.py's)
        allowed = {}
        for n, (ln, _) in enumerate(sh.depth[:-1]):
            if ln and not (n and sh.depth[n - 1][0] == ln) and sh.depth[n + 1][0] != ln:
                k0 = band_class((roadc.DEPTHS - n) * D0)
                ks = {(k0 - 1 + a) % 6 + 1 for a in roadc.BANDS_AHEAD}
                allowed[ln & ~1] = allowed.get(ln & ~1, ks) & ks
        for y, ks in allowed.items():
            ds = [view.lines[yy] for yy in (y - 1, y, y + 1) if yy in view.lines and yy >= first]
            if ks and hws[y][1] not in ks and (max(ds) - min(ds)) / (len(ds) - 1) > 0.5 / BAND:
                hws[y] = (hws[y][0], min(ks, key=lambda k: (k - hws[y][1]) % 6))
        rows = [self.pens(*hws[y], lanes) for y in range(first, 191, 2)]
        sh.lines = [main for main, _ in rows]
        if num in roadc.WIDE:
            sh.offroad = self.offroad(sh.depth[-1][1])
            sh.other = [other or [roadc.SAND] * 256 for _, other in rows]
        g = view.slope()
        sh.pitch = 0 if g > PITCH_SLOPE else 2 if g < -PITCH_SLOPE else 1
        sh.scroll = 64 if view.terrain is FLAT else self.scroll(sh, view, hws)
        sh.hidden = 0           # (the panorama on the road's top: the user's choice; at the
                                # horizon's place, ~111.6, a climb whose top is above it hides it)
        sh.view = view
        sh.widths = view.widths(first)
        return sh

    def depths(self, view, first, hws, scale=1.0):
        law = self.law
        out, last = [], first
        for n in range(roadc.DEPTHS):
            d = (roadc.DEPTHS - n) * D0
            S = int(round(scale * law.scale(d)))
            if n == roadc.DEPTHS - 1:
                out.append((roadc.CAR[0], S))
                continue
            y = view.y(d)
            if not view.visible(d) or y < first - CUT_TIP - 0.5:     # (behind a crest, past the top's cut)
                out.append((0, None))
                continue
            want, k0 = EDGE_K * S, band_class(d)

            def lane(ln):
                return abs(drawn(hws, ln)[0] / EDGE_K - S) <= max(roadc.WIDTH_OFF[0], roadc.WIDTH_OFF[1] * S)

            def score(ln):
                k = drawn(hws, ln)[1]
                band = ln == last or (k - k0) % 6 in roadc.BANDS_AHEAD     # (a line shared: no band of its own)
                return abs(drawn(hws, ln)[0] - want) + 0.5 * abs(ln - y) + (0 if band else 10)
            # a line near d's whose road is drawn at d (as wide: the objects in their lanes); none, d's road
            # isn't drawn: hidden (a brow's drop seen edge-on falls in a pair or two drawn at another
            # distance's width, as the decompiled road's beyond-a hides the dip's)
            cands = [ln for ln in range(int(math.floor(y)) - 2, max(int(math.floor(y)) + 2, first) + 1)
                     if last <= ln <= 191 and drawn(hws, ln) and lane(ln)]     # (in the top's cut: its first line)
            if not cands:
                out.append((0, None))
                continue
            ln = min(cands, key=score)
            last = ln
            out.append((ln, S))
        return out

    def seen_hidden(self, sh):
        """The depths a shape hides though its geometry shows their road
        and a line between its neighbours' draws it as wide (road_test.py
        allows those it names: depths() hides a depth only behind a crest,
        past the top's cut or where no line draws its road)."""
        law, view, first = self.law, sh.view, sh.top
        hws = {first + 2 * i: (half_width(p), None) for i, p in enumerate(sh.lines)}
        out = []
        for n, (ln, _) in enumerate(sh.depth[:-1]):
            if ln:
                continue
            d = (roadc.DEPTHS - n) * D0
            y, S = view.y(d), int(round(law.scale(d)))
            if not view.visible(d) or y < first - CUT_TIP - 0.5:
                continue
            lo = max([first] + [a for a, _ in sh.depth[:n] if a])
            hi = min(a for a, _ in sh.depth[n + 1:] if a)
            if any(lo <= yy <= hi and drawn(hws, yy) and abs(drawn(hws, yy)[0] / EDGE_K - S) <=
                   max(roadc.WIDTH_OFF[0], roadc.WIDTH_OFF[1] * S)
                   for yy in range(int(math.floor(y)) - 2, max(int(math.floor(y)) + 2, first) + 1)):
                out.append(n)
        return out

    def scroll(self, sh, view, hws):
        """The even L >= 8n whose spread fits the depths' scales within 4 pixels
        of the best (roadc.py scroll_stray), of them the one fitting the near
        road (191 up to its first crest's edge) best."""
        edge = view.occl[0][0] if view.occl else 0
        Ls = range(max(roadc.SCROLL[0], 8 * sh.rows), roadc.SCROLL[1] + 1, 2)
        stray = {L: max(roadc.scroll_stray(sh, L))[0] for L in Ls}
        best = min(stray.values())

        def near(L):
            return max(roadc.CAMERA * abs(hw / 128 - (y - 191 + L) / L) for y, (hw, _) in hws.items() if y > edge)
        return min((L for L in Ls if stray[L] <= best + 4), key=near)

    def kind(self, view, first):
        """beyond (the road seen again past a crest's edge), crest (the road
        ahead ends at a crest's edge), rise (higher than the flat road's: wider
        on the lines between), fall (lower), level."""
        if any(y >= first for y, _, _ in view.occl):
            return 'beyond'
        if view.hidden_end():
            return 'crest'
        diff = sum(self.law.halfwidth(view.lines[y]) - 2 * (y - 127) for y in range(max(first, 136), 176, 2))
        return 'rise' if diff > 20 else 'fall' if diff < -20 else 'level'

    # the drives
    def drive(self, name):
        """A hill's views: a pair every `step` units, its view at the middle,
        until the road ahead is flat again; a held hill's ([to its held
        view], [from there])."""
        h = self.p['drives'][name]
        ter, step = self.terrains[h['terrain']], self.p['step']
        end = ter.end()
        if 'hold' in h:
            hold = h['hold']
            up = [View(self.law, ter, t) for t in frange(step / 2, hold, step)] + [View(self.law, ter, hold)]
            return up, [View(self.law, ter, t) for t in frange(hold + step / 2, end - D0, step)]
        return [View(self.law, ter, t) for t in frange(step / 2, end - D0, step)]

    def shapes(self):
        """Shape 0 (the flat road) and the snapshots, numbered from 1 (the
        six lanes: six_lanes)."""
        out = [self.shape(0, 'flat', View(self.law, FLAT, 0.0), 'the flat road: three lanes, 4 pixels wider a line')]
        for i, (name, ter, t, note) in enumerate(self.p['snapshots'], 1):
            out.append(self.shape(i, name, View(self.law, self.terrains[ter], t),
                                  f'{note} ({ter} at {t:g})'))
        return out

    def six_lanes(self):
        """Shapes 19-21: the flat road, its
        lateral scale widened in three even steps to `six`'s, three lanes
        then six (each split in two); `delta` the car in an outer lane
        carried to the six lanes' outer lane's centre at the car's line in
        even steps, from the flat road's outer lane's."""
        six = self.p['six']
        lanes = self.p['cross_section'][0]
        hw0 = EDGE_K * roadc.CAR[1]                     # (the flat road's half width at the car's line)
        last = six['scale']
        move = (1 - 1 / six['lanes']) * EDGE_K * round(last * roadc.CAR[1]) - (1 - 1 / lanes) * hw0
        out = []
        for k, (name, note) in enumerate(six['names'], 1):
            scale = 1 + k * (last - 1) / 3
            n = six['lanes'] if k == 3 else lanes
            sh = self.shape(roadc.WIDE[k - 1], name, View(self.law, FLAT, 0.0),
                            f'{note}: {n} lanes, the lateral scale {scale:.3f} the flat road\'s',
                            (scale, n))
            sh.delta = int(round(k * move / 3))
            out.append(sh)
        return out

    def offroad(self, s47):
        """The off-road classes of a shape whose car's scale (depth 47) is
        s47: (b, c), the law's half width at the car's line, 191 (not the
        pair drawn there from 190's), less and more the car's half width (on
        the road while |x| < b, touching it while |x| < c: st_sand_class)."""
        half = EDGE_K * s47
        return int(round(half - self.p['car'])), int(round(half + self.p['car']))

    def hills(self, shapes):
        """{hill: (its pairs as shape numbers, its first half's length)}: each
        drive's steps the shapes the Viterbi chooses (the picture's error
        plus `hold` x the pairs a change redraws), a whole hill ending on the
        flat road (its last pair, held)."""
        hold = self.p['hold']
        descs = [{sh.top + 2 * i: build.pen_descriptor(p) for i, p in enumerate(sh.lines)} for sh in shapes]
        N = len(shapes)
        R = [[sum(1 for y in range(92, 191, 2) if (y in descs[a] or y in descs[b]) and
                  descs[a].get(y) != descs[b].get(y)) for b in range(N)] for a in range(N)]

        def viterbi(views, start, end_flat):
            cost, back = None, []
            for v in views:
                w = v.widths()
                e = [picture_error(w, sh.widths) for sh in shapes]
                if cost is None:
                    cost = [e[s] + hold * R[start][s] for s in range(N)]
                    continue
                nc, bk = [], []
                for s in range(N):
                    p = min(range(N), key=lambda q: cost[q] + hold * R[q][s])
                    nc.append(cost[p] + hold * R[p][s] + e[s])
                    bk.append(p)
                cost = nc
                back.append(bk)
            s = min(range(N), key=lambda q: cost[q] + (hold * R[q][0] if end_flat else 0))
            seq = [s]
            for bk in reversed(back):
                s = bk[s]
                seq.append(s)
            return seq[::-1]

        def trim(seq):
            while len(seq) > 1 and seq[-1] == seq[-2] == 0:
                seq = seq[:-1]
            return seq
        out = {}
        for name, h in self.p['drives'].items():
            st = self.drive(name)
            if isinstance(st, tuple):
                first = viterbi(st[0], 0, False)
                out[name] = (trim(first + (viterbi(st[1], first[-1], True) if st[1] else []) + [0]), len(first))
            else:
                seq = trim(viterbi(st, 0, True) + [0])
                cut = next((i for i, v in enumerate(st) if i and (v.slope() <= 0.01 if h['kind'] == 'crest'
                                                                    else v.slope() > 0.01)), len(st) // 2)
                out[name] = (seq, max(1, cut))
        return out

    # the design's own choice (roadvocab.py choose)
    def choose(self, n):
        """n snapshots for the least picture error over every drive's steps
        to the nearest snapshot or the flat road (greedy, then swaps): the
        candidates every half unit of each terrain, and where a top crosses a
        row's line (bisected: an edge on a row)."""
        targets = []
        for name in self.p['drives']:
            st = self.drive(name)
            targets += [v.widths() for v in (st[0] + st[1] if isinstance(st, tuple) else st)]
        pool, seen = [], set()

        def add(v):
            f = v.first_line()
            if f is None:
                return
            key = tuple(round(w) for w in v.widths(f))
            if key not in seen:
                seen.add(key)
                pool.append((v, f))
        used = {h['terrain'] for h in self.p['drives'].values()}
        for name in sorted(used):
            ter = self.terrains[name]
            grid = [View(self.law, ter, t) for t in frange(-4.0, ter.end() + 2, 0.5)]
            for a, b in zip(grid, grid[1:]):
                add(a)
                for row in range(96, 161, 8):
                    if (a.top > row) == (b.top > row):
                        continue
                    lo, hi = a, b
                    for _ in range(12):
                        m = View(self.law, ter, (lo.t + hi.t) / 2)
                        lo, hi = (m, hi) if (m.top > row) == (lo.top > row) else (lo, m)
                    add(lo)
                    add(hi)
        W = [v.widths(f) for v, f in pool]
        D = [[picture_error(t, w) for w in W] for t in targets]
        flat = View(self.law, FLAT, 0.0).widths(128)
        base = [picture_error(t, flat) for t in targets]
        T = range(len(targets))
        chosen, cur = [], base[:]
        for _ in range(n):
            c = max((c for c in range(len(pool)) if c not in chosen),
                    key=lambda c: sum(max(0.0, cur[i] - D[i][c]) for i in T))
            chosen.append(c)
            cur = [min(cur[i], D[i][c]) for i in T]
        improved = True
        while improved:
            improved = False
            for j in range(n):
                rest = [min([base[i]] + [D[i][o] for o in chosen[:j] + chosen[j + 1:]]) for i in T]
                c = min((c for c in range(len(pool)) if c not in chosen),
                        key=lambda c: sum(min(rest[i], D[i][c]) for i in T))
                if sum(min(rest[i], D[i][c]) for i in T) < sum(cur) - 1e-6:
                    chosen[j] = c
                    cur = [min(rest[i], D[i][c]) for i in T]
                    improved = True
        order = {'rise': 0, 'crest': 1, 'beyond': 2, 'fall': 3, 'level': 4}
        picks = sorted(((self.kind(pool[c][0], pool[c][1]), pool[c][1], pool[c][0]) for c in chosen),
                       key=lambda k: (order[k[0]], k[1] if k[0] != 'fall' else -k[1], k[2].terrain.name, k[2].t))
        return picks, sum(cur)


def half_width(pens):
    """A line's road half width from its 256 pens (the road's span over 2,
    as roadc.py's check measures it)."""
    road = [x for x, p in enumerate(pens) if p != roadc.SAND]
    return (road[-1] + 1 - road[0]) / 2 if road else 0


def drawn(hws, y):
    """The half width and band class a shape draws on line y: its pair's
    (the native draws a pair from its first line; roadc.py's check the
    same)."""
    return hws.get(y & ~1)


def main(argv):
    sys.path.insert(0, os.path.join(HERE, 'courses'))
    import vocab
    if argv[:1] == ['choose'] and len(argv) == 1:
        des = Design(vocab.ROAD)
        picks, err = des.choose(len(vocab.ROAD['snapshots']))
        print(f'# the picture\'s error over the drives\' steps: {err:.0f}')
        for kind, first, v in picks:
            print(f'        (\'{kind}\', \'{v.terrain.name}\', {v.t:.4f}),       # top {v.top}, first line {first}')
    elif argv[:1] == ['text'] and len(argv) == 2:
        open(argv[1], 'w').write(vocab.road_text())
        print(f'{argv[1]}: the road ({vocab.ROAD["title"]})')
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
