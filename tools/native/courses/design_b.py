#!/usr/bin/env python3
"""Design B, "High Passes": technical and hilly, the game's courses
(cross/; the user's choice of three designs). The road is the
opponent: switchbacks, chains of S-bends, bends that tighten into
hairpins, blind crests and dips, held climbs (radius 40-90, 45 at least on
stage 1; 14-19 bends a stage; 0-12 hills at rate 3-5), sparser scenery
close in the bends, a pair of chevrons before every bend and four before
the hairpins, light to medium traffic (#3F on stage 1 to #1F on the
goals), tight times: the racing bot's own (tools/native/course_bot.py)
with 14 seconds to spare at the first checkpoint, 2 fewer at each after.

    python3 tools/native/courses/coursegen.py        # writes cross/
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coursegen import Design, Complex, posters_then_farms, pair  # noqa: E402


def hairpin(rng, lo, hi):
    """A bend tightening into a hairpin: tight-a then tight-b (111 pixels)."""
    r2 = rng.randint(lo, min(hi, lo + 6))
    return Complex('tight', [min(r2 + rng.randint(14, 24), 90), r2], [rng.uniform(35, 50), rng.uniform(115, 135)])


def chain(rng, n, lo, hi, a=(55, 85)):
    kind = 'S' if n == 2 else 'chain'
    return Complex(kind, [rng.randint(lo, hi) for _ in range(n)], [rng.uniform(*a) for _ in range(n)])


def triple(rng, lo, hi, a=(55, 85)):
    return Complex('triple', [rng.randint(lo, hi) for _ in range(3)], [rng.uniform(*a) for _ in range(3)])


def double(rng, lo, hi):
    r = rng.randint(lo, hi)
    return Complex('double', [r, min(r + 30, 120), rng.randint(lo, hi)],
                   [rng.uniform(45, 65), rng.uniform(20, 30), rng.uniform(45, 70)])


def simple(rng, lo, hi, a=(70, 110)):
    return Complex('simple', [rng.randint(lo, hi)], [rng.uniform(*a)])


def menu(rng, n, lo, hi, weights):
    """Complexes for about n bends from a menu {kind: weight}."""
    out, got = [], 0
    kinds = list(weights)
    while got < n:
        k = rng.choices(kinds, [weights[x] for x in kinds])[0]
        left = n - got
        if k == 'hairpin':
            c = hairpin(rng, lo, hi)
        elif k == 'chain':
            c = chain(rng, min(left, rng.randint(3, 4)) if left >= 3 else 2, lo, hi) if left >= 2 else \
                simple(rng, lo, hi)
        elif k == 'S':
            c = chain(rng, 2, lo, hi) if left >= 2 else simple(rng, lo, hi)
        elif k == 'triple':
            c = triple(rng, lo, hi) if left >= 3 else simple(rng, lo, hi)
        elif k == 'double':
            c = double(rng, lo, hi) if left >= 3 else simple(rng, lo, hi)
        else:
            c = simple(rng, lo, hi)
        out.append(c)
        got += len(c.radii)
    return out


def hills_of(rng, n, kinds, rates=(3, 4)):
    """n hills from a menu: crest, dip, held (a rise held, then down)."""
    out = []
    for _ in range(n):
        k = rng.choice(kinds)
        r = rng.choice(rates)
        if k == 'held':
            m = rng.choice((2, 3))
            out.append((f'rise{m}-up', r, rng.randint(80, 160), f'rise{m}-down'))
        else:
            out.append((f'{k}{rng.choice((1, 2, 3))}', r))
    return out


class HighPasses(Design):
    name, letter, title, module = 'cross', 'B', 'High Passes', 'design_b'
    vocabulary = True       # (our own: vocab.py's, on these layouts; coursegen.py)
    margin_first = 16       # (judged on 100 games, ten seeds and ten more, five routes: 13 gave 76,
                            # 16 86 (the medians tightening at every checkpoint), 18 86: COURSES.md
                            # "The times")
    seed = 202
    swing = 100
    min_gap = 34

    def complexes(self, st, rng):
        sp = st.spec
        if 'cxs' in sp:
            return sp['cxs'](rng)
        return menu(rng, sp['n'], *sp['R'], sp['menu'])

    def hills(self, st, rng):
        sp = st.spec
        if 'hill_menu' in sp:
            n, kinds = sp['hill_menu']
            st.spec = dict(sp, hills=hills_of(random.Random(sp.get('seed', st.k) * 31), n, kinds,
                                              sp.get('rates', (3, 4))) + list(sp.get('hills', ())))
            out = Design.hills(self, st, rng)
            st.spec = sp
            return out
        return Design.hills(self, st, rng)

    def signs(self, st, c):
        """A pair of chevrons a bend (at most 6), four before a hairpin."""
        if c.kind == 'tight':
            return 4
        return min(6, 2 * len(c.radii))

    stages = [
        dict(seed=1, n=14, R=(45, 70), hill_menu=(6, ['crest', 'dip']),
             scen=dict(style='bends', fams=['palm']), weight=110, traffic=0x3F,
             note='The corniche: chains of S-bends along the cliff edge, palms at the bends,\n'
                  'crests and dips (stage 1\'s pictures and drives are resident in base 1:\n'
                  'four chains, 14 bends, within its room: check counts it).'),
        dict(seed=2, n=14, R=(45, 55), menu={'simple': 3, 'double': 1, 'S': 1},
             arches=[(560, 690), (1300, 1430)], hills=[('rise3-up', 4, 200, 'rise3-down',
                                                       dict(note='the steep climb to the square')),
                                                      ('crest1', 4), ('dip2', 3), ('crest2', 3)],
             scen=dict(style='bends', fams=['wall']), weight=80, traffic=0x3F,
             note='The hill town: 90-degree bends between the walls, a steep climb held to\n'
                  'the square, arches on its two flat straights.'),
        dict(seed=3, n=15, R=(50, 65), menu={'S': 2, 'chain': 2, 'simple': 1},
             swap=(980, 18, '2b\'s farm boards'), hill_menu=(10, ['crest', 'crest', 'dip']),
             scen=dict(style='bends', fams=posters_then_farms(980)), weight=90, traffic=0x3F,
             note='Farm lanes: blind crests and hedged S-bends; the posters, then the farm\n'
                  'boards (set 18 at 980).'),
        dict(seed=4, n=17, R=(40, 50), menu={'hairpin': 3, 'chain': 2, 'simple': 1}, hill_menu=(8, ['crest']),
             scen=None, weight=0, traffic=0x2F,
             note='The canyon: a chain of hairpins down between the mesas, crests between;\n'
                  'no scenery (the place has none): chevrons before every bend.'),
        dict(seed=5, n=17, R=(40, 50), cxs=None,
             hills=[('rise3-up', 4, 380, 'rise3-down', dict(at=60, note='switchbacks up to the col')),
                    ('crest2', 4, dict(note='the col')), ('dip3', 4)],
             scen=dict(style='bends', fams=['monolith']), weight=100, traffic=0x2F,
             note='The high pass: switchbacks up (held climbing), the col over a crest, then\n'
                  'switchbacks down; standing stones at the bends.'),
        dict(seed=6, n=16, R=(50, 65), menu={'chain': 3, 'triple': 2, 'S': 1}, hill_menu=(6, ['crest', 'dip']),
             scen=dict(style='bends', fams=['oak']), weight=110, traffic=0x2F,
             note='The lake\'s inlets: left-right along the bays, chains of S-bends, oaks.'),
        dict(seed=7, n=15, R=(50, 70), menu={'S': 3, 'chain': 1, 'simple': 1},
             hill_menu=(12, ['crest', 'dip']), rates=(3,),
             scen=dict(style='bends', fams=pair('clumps', 'tuft')), weight=90, traffic=0x2F,
             note='The badlands: crests and dips along the buttes\' feet, fast S-bends.'),
        dict(seed=8, n=16, R=(45, 60), menu={'hairpin': 2, 'double': 1, 'simple': 1, 'S': 1},
             hill_menu=(8, ['crest', 'dip', 'held']),
             scen=dict(style='bends', fams=['cypress']), weight=100, traffic=0x2F,
             note='The mountain road at night: bends tightening between the cypresses.'),
        dict(seed=9, n=17, R=(42, 55), menu={'hairpin': 3, 'S': 1, 'simple': 1},
             hill_menu=(10, ['held', 'held', 'crest']), rates=(3,),
             scen=dict(style='bends', fams=['autumn']), weight=100, traffic=0x2F,
             note='The terraces\' hairpins: held climbs up through the vines.'),
        dict(seed=10, n=15, R=(50, 65), menu={'S': 1, 'double': 1, 'simple': 2, 'triple': 1},
             hill_menu=(12, ['crest', 'dip']), rates=(3,),
             scen=dict(style='bends', fams=['tower']), weight=90, traffic=0x2F,
             note='The valley: crests and dips through the orchards, the towers at the top.'),
        dict(seed=11, n=18, R=(40, 45), menu={'hairpin': 4, 'chain': 1, 'simple': 1},
             hills=[('rise3-up', 4, 520, 'rise3-down', dict(note='the held climb to the pass'))],
             hill_menu=(5, ['crest', 'dip']),
             scen=dict(style='bends', fams=['lodge']), weight=80, traffic=0x1F,
             note='Goal A: the alpine pass to the lodge: the hardest switchbacks, a held\n'
                  'climb.'),
        dict(seed=12, n=16, R=(42, 55), cxs=None, hill_menu=(5, ['crest', 'dip']),
             hills=[('rise2-up', 4, 300, 'rise2-down', dict(at=lambda st: st.cxs[0].start - 30,
                                                            note='up the castle\'s spiral'))],
             scen=dict(style='bends', fams=['wall']), weight=100, traffic=0x1F,
             note='Goal B: the castle\'s spiral, a long left tightening round the hill,\n'
                  'then the descent.'),
        dict(seed=13, n=16, R=(45, 45), cxs=None, arches=[(330, 460), (1180, 1310)], hills=[],
             scen=dict(style='bends', fams=pair('spire', 'wall')), weight=80, traffic=0x1F,
             note='Goal C: the dikes: flat, zig-zag 90-degree bends along the canals,\n'
                  'arches on two straights; windmills.'),
        dict(seed=14, n=16, R=(45, 60), menu={'S': 2, 'chain': 2, 'simple': 1},
             hill_menu=(10, ['crest', 'crest', 'dip']), rates=(3,),
             scen=dict(style='bends', fams=pair('bush', 'tuft')), weight=100, traffic=0x1F,
             note='Goal D: the headland\'s cliff road, crests over the cliffs, S-bends.'),
        dict(seed=15, n=15, R=(42, 80), cxs=None,
             hills=[('rise1-up', 4, 360, 'rise1-down', dict(at=80, note='the switchbacks down')),
                    ('crest1', 4), ('dip1', 4), ('crest2', 5), ('dip2', 4), ('crest1', 5)],
             scen=dict(style='bends', fams=['blossom']), weight=100, traffic=0x1F,
             note='Goal E: a switchback descent to the lake, then a fast shoreline.'),
    ]


import random  # noqa: E402


def corniche(rng):
    """Stage 1: four chains of S-bends (the resident lists: 133 bytes)."""
    return [chain(rng, n, 45, 70, a=(45, 75)) for n in (4, 3, 4, 3)]


def high_pass(rng):
    """3b: switchbacks up, the col, switchbacks down."""
    up = [simple(rng, 45, 50, a=(80, 90))] + [hairpin(rng, 40, 45) for _ in range(3)]
    col = [chain(rng, 2, 45, 50)]
    down = [hairpin(rng, 40, 45) for _ in range(3)] + [simple(rng, 45, 50, a=(60, 80))]
    return up + col + down


def spiral(rng):
    """B: the castle's spiral: a long left tightening (tight-a, tight-b
    over about 250 degrees), then S-bends and hairpins down."""
    s = Complex('tight', [55, 42], [100, 150], note='the castle\'s spiral')
    s.fixed_way = 'L'
    rest = [chain(rng, 3, 42, 55), hairpin(rng, 42, 46), chain(rng, 4, 42, 55), double(rng, 45, 55),
            hairpin(rng, 42, 46)]
    return [s] + rest


def dikes(rng):
    """C: zig-zag 90-degree bends, left and right in turn (the canals)."""
    out = []
    for i in range(16):
        c = Complex('simple', [45], [88])
        c.fixed_way = 'LR'[i % 2]
        out.append(c)
    return out


def descent(rng):
    """E: switchbacks down to the lake, then the fast shoreline."""
    down = [simple(rng, 45, 50, a=(80, 90))] + [hairpin(rng, 42, 46) for _ in range(4)]
    shore = [simple(rng, 70, 80, a=(40, 60)) for _ in range(3)] + [chain(rng, 3, 65, 80, a=(35, 55))]
    return down + shore


HighPasses.stages[0]['cxs'] = corniche
HighPasses.stages[4]['cxs'] = high_pass
HighPasses.stages[11]['cxs'] = spiral
HighPasses.stages[11]['swing'] = 120
HighPasses.stages[11]['theta0'] = -60
HighPasses.stages[11]['cross_ok'] = True        # (the spiral passes over itself: a bridge)
HighPasses.stages[12]['cxs'] = dikes
HighPasses.stages[12]['min_gap'] = 30
HighPasses.stages[14]['cxs'] = descent
# the racing bot's time on each stage with its fork section (the time a
# checkpoint gives covers both; a goal's: to 1948, the timer stops at the goal
# line), game seconds (the timer's 60 handshakes): course_bot.py on the five
# routes, traffic seeds 0 4660 22136 39321 52428 1111 7777 12345 30000 60001,
# difficulty 1, the mean of its runs (10, 20 where two routes leave the stage
# by both branches); never a crash. Measured on the ROM before these times
# (the clock held: course_bot.py without --timed); the times come from it
# (Design.times, margin_first).
BOT = (77.4, 81.4, 77.5, 85.9, 83.2, 78.4, 78.5, 80.2, 82.7, 78.5, 74.1, 68.4, 71.3, 66.0, 67.6)
# the same runs on the ROM with these times (--timed, the game's own clock),
# the mean of those that finished the stage (a time up leaves its stage and those
# after it out: eight runs, out on 4a, 4b, 4c (three), A, D and E; 42 of the
# 50 games to the goal, the median time left at checkpoints 1-4 and the goal
# 15.5 / 14.3 / 12.4 / 9.2 / 7.5 s, a stage's time at its start less its
# section's, a time up 0; 45 of 50 on ten other seeds, 15.4 / 15.0 / 12.3 /
# 10.6 / 8.4 s): what the times give (each header's margin; COURSES.md "The
# times"), for the record only
BOT_FINAL = (77.4, 81.7, 77.8, 86.4, 83.8, 78.7, 77.7, 80.6, 83.0, 76.5, 73.3, 69.3, 71.0, 66.3, 67.6)
HighPasses.bot_on = ' on the ROM before these times'
for _k, (_t, _f) in enumerate(zip(BOT, BOT_FINAL)):
    HighPasses.stages[_k]['bot'] = _t
    HighPasses.stages[_k]['bot_final'] = _f
DESIGN = HighPasses()
