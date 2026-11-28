#!/usr/bin/env python3
"""Our own course vocabulary: what the bends and hills look like and the colours,
the game's (the user's choice of three designs, C for each of its three
parts), applied to a set's layouts (every bend, drive, hill, object, sign
and time where it is):

  bends    smooth: every change of curvature eased in and out over 8 units
           (a clothoid), the picture soft ((60 / R)^0.8, 56 pixels at the
           horizon at radius 60) and spread over the road (the offset as
           d^1.25), two classes (tight to radius 52, open), 12 profiles a
           change (set.course's `pictures`: coursevocab.py makes them)
  road     true land (the user's design A of three; roadvocab.py makes
           it): today's camera, a real perspective, the hills' vertical
           curves with exact occlusion, three lanes with thin separators
           and narrow red edges; 18 snapshots of the hills' terrains
           (cross/road.txt: roadc.py's text); the panorama on the road's
           top (the user's choice)
  hills    swells with a view: a slow climb, a quick drop over the crest,
           the road seen again far below; the dips a drop and a long,
           gentle climb out (the user's: a broad climb, not a spire, the
           valley still seen); drives through
           their terrains on the road's snapshots (the 29 hill sequences:
           shape/horizon pairs), E's switchbacks down a held descent
  colours  a day's journey: dawn on the coast, the morning on level 2 (2b
           at dusk), the day high on level 3, the afternoon golden on level
           4 (4b at night, 4c at sunset), the evening at the goals; the
           roads pale in the morning, darker as the day goes; fades of 8
           steps generated from the inks

cross/ is written in one go by coursegen.py: design_b.py's layouts (in
the decompiled vocabulary: see/drive pairs; the stage files alone, a bare
`colours` line in each for this to write) into a scratch directory, then
this rewrites them into cross/:
each `see` 18 units before its drive becomes the drive's `bend` line, the
colours the place's inks, set.course this vocabulary (the fork section's
drives where they are, `bend` lines too, each picture 18 units before, but
the split's: at 16, the fork's own picture shown
early);
the road road.txt ours (ROAD: roadvocab.py), the hills on its shapes (the
layouts' rise1, a held hill no stage of ours climbs, is E's held descent:
`descent`, its halves `descent-in`, `descent-out`).

    python3 tools/native/courses/coursegen.py      # cross/ (design_b.py's layouts, this vocabulary)
    python3 tools/native/courses/vocab.py FROM TO [ROAD]  # FROM's layouts (see/drive pairs: a set in
                                                          # the decompiled vocabulary, coursec.py
                                                          # decompile's say) with this vocabulary
                                                          # (ROAD: another road's text, the hills then
                                                          # C's on the decompiled shapes, its rows')

The two designs not chosen: A, true perspective, rolling, natural; B,
arcade, dramatic, vivid.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NATIVE = os.path.normpath(os.path.join(HERE, '..'))
sys.path.insert(0, NATIVE)
import coursec  # noqa: E402
import coursevocab  # noqa: E402

NAMES = coursec.NAMES
LEAD = 18


# --- the bends ------------------------------------------------------------------------------------
PICTURES = dict(title='smooth', lines=[
        ('classes', 'tight 47 52  open 60 255', 'drawn at radius 47, 60'),
        ('gain', '56', 'a whole bend of radius 60: 56 pixels off at the horizon'),
        ('radius', '0.8', 'gentler with the radius: (60 / R)^0.8'),
        ('projection', '1.25', 'between the perspective and the arcade'),
        ('steps', '12', 'profiles a change, the finest'),
        ('from', '18 to -4', 'the change comes down 2 units a step, past the car'),
        ('ramp', '8', 'the curvature eased in and out over 8 units (a clothoid)'),
        ('lead', '18', 'a picture starts 18 units before its drive'),
    ], note='Eased: every change of curvature spread over 8 units (a clothoid), the\n'
            'picture softer (56 pixels at radius 60) and spread over the road, two\n'
            'classes and 12 profiles a change: the bends breathe in and out.')


# --- the road -------------------------------------------------------------------------------------
# Design A, "true land" (roadvocab.py: what each part means). The terrains are
# grades (eye heights a unit) at knots, eased between them; the drives the
# hills' (a pair every `step` units, `hold` pixels of picture a pair redrawn);
# the snapshots the shapes 1-18, each a place on a terrain (roadvocab.py
# choose: the 18 whose pictures are nearest the drives' steps, their tops on
# rows; the hills use 16: rise-e and fall-f none, the Viterbi weighing the
# redraws and the end on the flat road too).
ROAD = dict(
    title='true land', name='true-land',
    perspective=(921.1, 4.5),       # s(d) = A / (d + C) - B through s(20/48) = 151 (the flat road the
                                    # sprites' sizes were drawn for: within 3.2 of the decompiled table)
    cross_section=(3, 0.07, 0.035),     # lanes; the edges, the separators: fractions of the half width
    car=20,                         # the car's half width (its 40 pixels): the off-road classes
    six=dict(scale=4 / 3, lanes=6, names=(('wide-a', 'the road widening'), ('wide-b', 'wider'),
                                          ('six-lanes', 'each lane split in two'))),
                                    # the six lanes (19-21: `widen`, `narrow`): 4/3 the flat road's lateral
                                    # scale at the end (its lanes 2/3 as wide), in three even steps
    step=9.0, hold=5.0,
    terrains={
        'crest1': [(0, 0), (8, 0.035), (16, 0.035), (24, 0.065), (41, 0.065), (47, -0.12), (52, -0.12), (62, 0),
                   (66, 0)],
        'crest2': [(0, 0), (8, 0.035), (20, 0.035), (28, 0.075), (50, 0.075), (56, -0.12), (61, -0.12), (71, 0),
                   (75, 0)],
        'crest3': [(0, 0), (8, 0.035), (18, 0.035), (26, 0.06), (36, 0.06), (44, 0.09), (59, 0.09), (65, -0.12),
                   (71, -0.12), (81, 0), (85, 0)],
        'dip1': [(0, 0), (9.5, 0), (14.5, -0.06), (17, -0.06), (23, 0.03), (36, 0.03), (42, 0), (46, 0)],
        'dip2': [(0, 0), (9.5, 0), (14.5, -0.08), (17, -0.08), (24, 0.035), (44, 0.035), (50, 0), (52, 0)],
        'dip3': [(0, 0), (9.5, 0), (14.5, -0.09), (18.5, -0.09), (26, 0.035), (54, 0.035), (60, 0), (62, 0)],
        'rise2': [(0, 0), (14, 0.075), (40, 0.075), (52, 0), (56, 0)],
        'rise3': [(0, 0), (14, 0.09), (40, 0.09), (52, 0), (56, 0)],
        'descent': [(0, 0), (9, -0.075), (40, -0.075), (52, 0), (56, 0)],     # (E's: its first pair the drop)
    },
    drives={                        # (the hill slots in the decompiled order: rise1's the descent)
        'descent': dict(terrain='descent', hold=30, kind='held'),
        'dip1': dict(terrain='dip1', kind='dip'), 'crest1': dict(terrain='crest1', kind='crest'),
        'rise2': dict(terrain='rise2', hold=30, kind='held'),
        'dip2': dict(terrain='dip2', kind='dip'), 'crest2': dict(terrain='crest2', kind='crest'),
        'rise3': dict(terrain='rise3', hold=30, kind='held'),
        'dip3': dict(terrain='dip3', kind='dip'), 'crest3': dict(terrain='crest3', kind='crest'),
    },
    snapshots=[                     # (name, terrain, place, what it shows): roadvocab.py choose's 18
        ('rise-a', 'crest3', 31.5, 'climbing a steady grade, the road rising ahead to 104'),
        ('rise-b', 'crest1', 12.5, 'the foot of a gentle climb: the top 112'),
        ('rise-c', 'rise3', 34.5, 'a steep climb easing to its top far ahead: 112'),
        ('rise-d', 'dip2', 30.0, 'climbing out of a hollow, a broad climb: the top 120'),
        ('rise-e', 'dip3', 22.5, 'at a valley\'s floor, its far side a broad climb ahead: the top 120'),
        ('rise-f', 'dip2', 43.5, 'the climb out of a hollow easing, level beyond: the top 128'),
        ('crest-a', 'crest3', 43.0, 'a steep climb to a brow far ahead, the road beyond it hidden: 104'),
        ('crest-b', 'crest2', 37.0, 'climbing to a brow, the road beyond it hidden: its edge 112'),
        ('crest-c', 'crest1', 31.5, 'a gentle climb to a brow, the road beyond it hidden: its edge 120'),
        ('beyond-a', 'crest3', 59.0, 'a crest\'s top: the near road to its edge at 152, the road seen again far '
                                     'below beyond'),
        ('fall-a', 'descent', 25.0, 'a steady descent, the road falling away ahead: the top 152'),
        ('fall-b', 'crest1', 49.5, 'over a crest, dropping, the sag below: the top 144'),
        ('fall-c', 'descent', 34.5, 'the descent easing to the level far ahead: the top 144'),
        ('fall-d', 'dip2', 4.789, 'a hollow\'s brow just ahead, its far side beyond: the top 136'),
        ('fall-e', 'dip3', 13.5, 'dropping into a valley, its far side a broad climb beyond: the top 136'),
        ('fall-f', 'crest1', 58.5, 'the drop easing, the road nearly level: the top 128'),
        ('fall-g', 'dip1', 13.5, 'into a hollow, its far side rising ahead: the top 128'),
        ('fall-h', 'dip2', 13.869, 'into a hollow, its far side a broad climb ahead: the top 128'),
    ])

# --- the hills ------------------------------------------------------------------------------------
# Our road's: each slot a drive through its terrain on the road's shapes
# (ROAD's drives: roadvocab.py Design.hills); the layouts' rise1 (no stage
# of ours climbs it) E's held descent. With another road's text (vocab.py
# FROM TO ROAD), C's on the decompiled shapes: shape/horizon pairs, a shape's
# horizon 12 - its rows .. 14 - its rows (coursec.py HORIZON_RANGE), the
# rows that road's.
RENAME = {'rise1': 'descent', 'rise1-up': 'descent-in', 'rise1-down': 'descent-out'}
HILL_TITLE = 'swells with a view'
HILL_NOTE = ('Swells with a view: a slow climb steepening, a quick drop over the crest,\n'
             'and the road seen again far below; dips seen whole from their brow;\n'
             'held climbs, and E\'s held descent (the switchbacks down).')


def hill_set(tops, rises, crests, dips):
    """C's 29 (the decompiled shapes) in the decompiled order: the six lanes (shapes
    19-21), then per k 1-3 a rise, a dip, a crest, each whole and its halves
    (the first half its own bytes, the second the whole's from where it
    starts: `= whole from K`); a shape's horizon from tops (its rows), +k:
    k rows of the panorama hidden."""
    def pairs(spec):
        out = []
        for tok in spec.split():
            sh, _, extra = tok.partition('+')
            out.append(f'{sh}/{12 - tops[int(sh)] + int(extra or 0)}')
        return ' '.join(out)
    hills = [('widen', '19/4 20/4 21/4'), ('narrow', '20/4 19/4 0/4')]
    for k in range(3):
        for kind, halves, (h1, h2) in (('rise', ('-up', '-down'), rises[k]), ('dip', ('-in', '-out'), dips[k]),
                                       ('crest', ('-in', '-out'), crests[k])):
            whole = f'{kind}{k + 1}'
            hills.append((whole, pairs(h1 + ' ' + h2)))
            hills.append((whole + halves[0], pairs(h1)))
            hills.append((whole + halves[1], f'= {whole} from {len(h1.split()) + 1}'))
    return hills


def hills_c(road):
    """C's hills (swells with a view on the decompiled shapes) on a road's rows."""
    return dict(title=HILL_TITLE, hills=hill_set(
        [sh.rows for sh in road.shapes],
        rises=[('18 12', '18 0'), ('18 12 12 13', '12 18 0'), ('12 13 13 14', '13 18 0')],
        crests=[('1 1 2 2 3', '8 11 17 0'), ('1 2 2 3 3 4', '9 11 17 0'), ('1 2 3 3 4 4+1', '9 11 16 0')],
        dips=[('11 16 17', '18 1 2 0'), ('11 16 16 17', '1 2 3 1 0'), ('11 16 16 16 17', '2 3 3 1 0')]),
        notes={'crest2': 'the long climb, the drop, the view', 'dip3': 'the valley seen whole'},
        note='Swells with a view: a slow climb (1, 1, 2, 2, 3), a quick drop over the\n'
             'crest (8), and the road seen again far below (11, 16) before the next\n'
             'rise: asymmetric, long climbs and short descents.')


_OURS = {}


def our_road():
    """(roadc.Road, hills) of ROAD: its 22 shapes roadvocab.py's (the
    display rows the decompiled road's: a shape as tall's, the six lanes'
    their own), the
    off-road classes its; the hills each slot's drive, a shape's horizon 12
    - its rows + the panorama's rows it hides."""
    if 'road' in _OURS:
        return _OURS['road']
    import roadc
    import roadvocab
    des = roadvocab.Design(ROAD)
    shapes = des.shapes()
    road = roadc.Road()
    road.name, road.offroad = ROAD['name'], des.offroad(roadc.CAR[1])
    road.shapes = shapes + des.six_lanes()
    seqs = des.hills(shapes)
    hills = [('widen', '19/4 20/4 21/4'), ('narrow', '20/4 19/4 0/4')]
    for name in ROAD['drives']:
        seq, cut = seqs[name]
        kind = ROAD['drives'][name]['kind']
        halves = ('-in', '-out') if kind in ('dip', 'crest') or name == 'descent' else ('-up', '-down')
        pairs = [f'{s}/{12 - road.shapes[s].rows + road.shapes[s].hidden}' for s in seq]
        hills += [(name, ' '.join(pairs)), (name + halves[0], ' '.join(pairs[:cut])),
                  (name + halves[1], f'= {name} from {cut + 1}')]
    _OURS['road'] = road, dict(title=HILL_TITLE, hills=hills, note=HILL_NOTE,
                               notes={'crest2': 'the long climb, the drop, the view', 'dip3': 'the valley seen whole',
                                      'descent-in': 'E\'s switchbacks down'})
    return _OURS['road']


ROAD_HEAD = '''\
# road.txt: our own road, design A "true land" (the user's choice of three),
# generated: tools/native/courses/vocab.py's ROAD by tools/native/roadvocab.py
# (written by coursegen.py with the set). The format: tools/native/courses/
# COURSES.md, "The road" (roadc.py compiles it).
#
# The camera today's (the flat road's widths the decompiled road's pair for
# pair, its pens ours: the edges at the border, the bands by distance; its far
# end on line 128, the car's depth 47 on 191 at scale 151); a perspective
# whose lateral scale is the distance's, s(d) = 921.1 / (d + 4.5) - 36.34, the
# depths at it; the hills' terrains seen from places on them (each shape's
# note: the terrain, the place), the road hidden behind a crest and seen again
# where it rises above it; the panorama on the road's top (none of it hidden:
# the user's choice); three lanes, thin separators, narrow red edges at the
# border; the bands a class every 1/2.4 units. The six lanes (19-21: `widen`,
# `narrow`) the flat road with its lateral scale widened, in three even steps
# to 4/3 (three lanes wider, then each split in two), the road past the window
# in their other rows. `offroad` (st_sand) the car (40 pixels) wholly on the
# road, or touching it: the law's half width at the car's line, 191, less, and
# more, the car's half 20.
#
# 22 shapes (a hill pair's shape: set.course's hills), each its rows, scroll,
# pitch, delta, depth (LINE/SCALE, - hidden, *K) and lines (runs of pens,
# = S references); COURSES.md, "The road", says each in full.
'''


def road_text():
    import roadc
    return roadc.road_text(our_road()[0], ROAD_HEAD)


# --- the colours ----------------------------------------------------------------------------------
def palette(rows):
    """15 rows 'sky ground lit dark marks' (marks on: bright white; off: the
    lit road's) -> 15 x 6 inks (the marks dark the dark road's)."""
    out = []
    for row in rows:
        sky, ground, lit, dark, marks = row.split()
        i = [coursevocab.ink_by(x) for x in (sky, ground, lit, dark)]
        assert None not in i, row
        out.append(i + [coursevocab.BRIGHT_WHITE if marks == 'on' else i[2], i[3]])
    return out


# (a sky never an ink the place's horizon is drawn with: coursec.py check warns;
# the game's ground is pen 8, pastel yellow, whatever the ground's ink)
COLOURS = dict(title='a day\'s journey', fade=8, note='A day\'s journey: the dawn on the coast, the morning on level 2 (but\n'
                    '2b\'s dusk), the day high on level 3, the afternoon going golden on level\n'
                    '4 (4b\'s night, 4c\'s sunset), the evening at the goals; the roads pale\n'
                    'in the morning, darker as the day goes, blue and black at night.',
                    inks=palette([
    'pastel-magenta pastel-yellow  pastel-blue  white        on',    # 1 dawn
    'pastel-cyan    pastel-green   pastel-blue  white        on',    # 2a morning
    'orange         yellow         red          black        on',    # 2b dusk
    'bright-blue    pastel-yellow  white        yellow       off',   # 3a midday
    'sky-blue       green          white        blue         on',    # 3b the day
    'pastel-blue    pastel-green   white        cyan         on',    # 3c afternoon
    'bright-yellow  yellow         white        red          off',   # 4a golden afternoon
    'blue           black          blue         black        on',    # 4b night
    'orange         yellow         pink         red          on',    # 4c sunset
    'pastel-magenta pastel-green   pink         magenta      on',    # 4d the light going
    'mauve          bright-white   pastel-blue  magenta      on',    # A evening on the snow
    'purple         green          pink         magenta      on',    # B evening
    'magenta        lime           pastel-magenta purple     on',    # C dusk over the tulips
    'blue           pastel-green   pastel-blue  blue         on',    # D nightfall, the light
    'mauve          pastel-yellow  pastel-magenta magenta    on',    # E twilight on the lake
]))


# --- writing a set --------------------------------------------------------------------------------
TITLE = (f'the bends {PICTURES["title"]}, the hills {HILL_TITLE}, the colours {COLOURS["title"]}')


def stage_text(path, inks, rename=None):
    """A stage file of the layouts' set with our vocabulary: its colours as
    inks, its see/drive pairs as bend lines (the picture the set's), its
    hills renamed (rename: the layouts' name -> ours)."""
    lines = open(path).read().split('\n')
    out = []
    pending = None
    for i, ln in enumerate(lines):
        t = ln.split('#')[0].split()
        if i == 1 and ln.startswith('# written by'):
            out.append(ln)
            out.append(f'# with our own vocabulary (tools/native/courses/vocab.py): {TITLE}')
            continue
        if t[:1] == ['colours']:
            names = ' '.join(coursevocab.INK_NAMES[x] for x in inks)
            out.append(f'{"inks     " + names:<28s}  # the CPC\'s: sky, ground, road lit, dark, marks lit, dark')
            continue
        if len(t) == 4 and t[1] == 'see' and t[2] in 'LR':
            pending = (int(t[0]), ln)
            continue
        if len(t) >= 3 and t[1] == 'drive' and t[2:] != ['end']:
            d = int(t[0])
            if pending is None or d - pending[0] != LEAD:
                raise SystemExit(f'{path}: {ln.strip()}: no picture {LEAD} units before it')
            out.append(f'  {d:4d} bend {" ".join(t[2:])}')
            pending = None
            continue
        if pending is not None:
            out.append(pending[1])
            pending = None
        if len(t) >= 4 and t[1] == 'hill' and t[2] in (rename or {}):
            new = ln.replace(f' hill {t[2]} rate', f' hill {rename[t[2]]} rate')
            if '#' in ln:                       # (its comment where it was)
                code, note = new.split('#', 1)
                new = f'{code.rstrip():{ln.index("#") - 1}s} #{note}'
            ln = new
        out.append(ln)
    return '\n'.join(out)


def split_class(r):
    """The class a drive of radius r is drawn in (PICTURES' classes)."""
    pic = coursevocab.Pictures()
    pic.set('classes', next(v for k, v, _ in PICTURES['lines'] if k == 'classes').split())
    return pic.klass(r)


def set_text(cs_src, name, hills, ours=True):
    out = ['# set.course: High Passes (design B: its layouts, design_b.py) with our own',
           f'# vocabulary (tools/native/courses/vocab.py): {TITLE}',
           '# (the user\'s choice of three designs: C for each part); written by',
           '# coursegen.py',
           f'set {name}', '',
           '# the stages in their order (index 0-14: 1, 2a 2b, 3a-3c, 4a-4d, the',
           '# goals A-E), each a file <name>.course',
           'stages  ' + ' '.join(cs_src.stage_files), '',
           '# the road (tools/native/roadc.py, COURSES.md "The road"): the 22 shapes the',
           '# hills name, the bends\' pictures drawn on its shape 0; ' +
           (f'ours, {ROAD["title"]} (vocab.py\'s ROAD, roadvocab.py)' if ours else 'another road\'s'),
           'road road.txt', '',
           '# the bends\' pictures, generated (coursec.py, coursevocab.py): a stage\'s',
           '# "D bend L|R R" drives from D and its picture starts `lead` before it, the',
           '# change from the drive before (an entry, an exit, an S, a same-way change',
           '# between the radius classes: NAME, NAME-out, NAME~NAME, NAME>NAME); the',
           '# profiles the road\'s centre on shape 0\'s lines from the curvature ahead',
           '# (its depth table: the distance ahead of each line)']
    out += ['# ' + x for x in PICTURES['note'].split('\n')]
    out.append('pictures')
    for k, v, note in PICTURES['lines']:
        out.append(f'  {k:10s} {v:34s} # {note}')
    out += ['', '# the hill sequences (shape_seqs, 1-29): shape/horizon pairs, each held',
            '# 2 x (rate + 1) units; the shape\'s horizon its top row\'s (12 - top: none of',
            '# the panorama hidden; +1, +2 a row or two); "= other": its bytes, "= other',
            '# from K": its pairs from the K-th']
    out += ['# ' + x for x in hills['note'].split('\n')]
    out.append('hills')
    for n, (hname, val) in enumerate(hills['hills'], 1):
        note = hills.get('notes', {}).get(hname)
        line = f'  {n:2d} {hname:12s} {val}'
        out.append(f'{line:58s} # {note}' if note else line)
    out += ['', '# the fork section (the stage table\'s 16th): its drives ours (a left bend, a',
            '# right one); the split\'s picture at 16, a `see` (in the split, to 63',
            '# where the branch is the player\'s side, both roads, the picture one way and',
            '# the other: shown early, the player chooses by it), the others each `lead`',
            '# before their drive (`bend` lines, as a stage\'s)', 'fork']
    split = next(v for v in cs_src.fork.views if v[1] != 0xFF)[0]
    first = True
    for d, w, r, _ in cs_src.fork.drives:
        if w == 0xFF:
            continue
        way = 'straight' if w == 0 else f'{"R" if w == 1 else "L"} {r}'
        if first and w:                         # (the split's: its own picture, early)
            out.append(f'  {split:4d} see {way[0]} {split_class(r)}')
            out.append(f'  {d:4d} drive {way}')
        else:
            out.append(f'  {d:4d} bend {way}')
        first = False
    out += ['  2025 see end', '  2048 drive end', '']
    out += ['# the colours\' fades at each fork (stage_fades: stage, branch), generated from the',
            '# two stages\' inks: N steps, a step every 8 band phases, the last the next',
            '# stage\'s colours (coursevocab.py fade_steps: each colour a level a channel',
            '# at a time, nearest the blend; the sky off the sprites\' inks)']
    out += ['# ' + x for x in COLOURS['note'].split('\n')]
    out.append('fades')
    for k in range(coursec.FORKS):
        for br in (0, 1):
            dest = (k + coursec.LEVEL[k] + 1 + br) & 15
            out.append(f'  fade {NAMES[k]} {"LR"[br]} {COLOURS["fade"]:<4d}  # {NAMES[k]} to {NAMES[dest]}')
    return '\n'.join(out) + '\n'


def write(src, dst, road=None, frame=None):
    """src's layouts (see/drive pairs; 6-bit colours, or coursegen.py's bare
    `colours` lines) with our vocabulary into
    dst (its set's name dst's; not src itself: its stage files go first):
    our road (ROAD) and the hills on it; or road, another road's text, and
    C's hills on its rows (the decompiled shapes). frame: the layouts' stage
    files and fork (coursegen.py's, whose layouts are stage files alone);
    else src's set.course's (a set of its own)."""
    import roadc
    if not os.path.isdir(src):
        raise SystemExit(f'vocab.py: {src}: no set there')
    if os.path.exists(dst) and os.path.samefile(src, dst):
        raise SystemExit(f'vocab.py: {dst} is {src}: write the set elsewhere (its stage files are removed first)')
    cs_src = frame or coursec.read_set(src)
    if road is None:
        text, hills, rename = road_text(), our_road()[1], RENAME
    else:
        text, hills, rename = open(road).read(), hills_c(roadc.read_road(road)), None
    os.makedirs(dst, exist_ok=True)
    for f in os.listdir(dst):
        if f.endswith('.course'):
            os.remove(os.path.join(dst, f))
    for k, f in enumerate(cs_src.stage_files):
        txt = stage_text(os.path.join(src, f + '.course'), COLOURS['inks'][k], rename)
        open(os.path.join(dst, f + '.course'), 'w').write(txt)
    open(os.path.join(dst, 'road.txt'), 'w').write(text)
    open(os.path.join(dst, 'set.course'), 'w').write(
        set_text(cs_src, os.path.basename(os.path.normpath(dst)), hills, road is None))


def main(argv):
    if len(argv) not in (2, 3):
        raise SystemExit(__doc__)
    write(*argv)
    print(f'{argv[1]}: {argv[0]}\'s layouts with our vocabulary ({TITLE})')


if __name__ == '__main__':
    main(sys.argv[1:])
