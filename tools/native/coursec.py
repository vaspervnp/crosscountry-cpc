#!/usr/bin/env python3
"""The courses as text (tools/native/courses/COURSES.md): a set of courses
is a directory, set.course (the stages' order, the profile sequences, the
hill sequences, the fork section, the colours' fades) with profiles.txt
(the curve profiles, as data), its road (`road FILE`: tools/native/roadc.py,
the shapes the hills name) and a file a stage (15: its time, traffic,
colours, horizon, route code, then its bends, shapes and objects),
compiled into the course data of the set's image, ROM-shaped
(tools/native/setimage.py: make's COURSES). A set
of our own vocabulary (COURSES.md: coursevocab.py) has a `pictures`
section instead of the profiles and sequences (made from the `bend` lines'
drives, on its road's shape 0), its stages' colours as CPC `inks`, its
fades generated.

  decompile IMAGE SETDIR  an image's courses as text (a set's image,
                          setimage.py's: its times carry make's TIME_PLUS)
  check SETDIR [--plus N] compile; the engine's limits (errors: exit 1) and
                          a play of each stage at top speed and as written
                          (warnings); the bytes each list takes, the room
                          left (N: make's TIME_PLUS, 10); on the set's
                          layouts (layouts.py's) and frozen.py's graphic
                          sets' jobs, as setimage.py checks a set
  plan SETDIR OUT.png     each stage from above (its bends at their radii,
                          the push's way), its hills under it

The ROM's regions the courses own (REGIONS; the rest of the ROM is not
touched): the stage table stage_table, the horizons' places stage_panoramas, the fades'
pointers stage_fades, the route codes stage_route_codes, the times and traffic stage_time_traffic, the
hill sequences shape_seqs (but its word 0, shape_delta's), cv_step's two literals (stage
0's lists: the course's end), stage_step's two (the fork section's lists),
cd_race_on's two (stage 1's road and marks in the race: its colours'),
bank 3's lists ($894C-$BFD1), bank 5 (the
profiles, the fades, the sequences' table at $BEF4, the sequences), bank
10's stage colours ($BF5B); and the road's, roadc.py REGIONS (the shape
records, the widenings, the depth tables, the off-road classes): a set
names its road (without one refused). check takes the
road's errors (the engine's limits), roadc.py check its consistency too.

Usage: coursec.py decompile IMAGE SETDIR
       coursec.py check SETDIR [--plus N]
       coursec.py plan SETDIR OUT.png
"""
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'sprites'))
sys.path.insert(0, HERE)
import coursevocab  # noqa: E402
import roadc  # noqa: E402

HEADER = 0x200                      # (the ROM file's copier header)
ROM_SIZE = 0x40000


def banked(bank, addr):
    """The ROM offset of a bank's address in the $8000 window."""
    return bank * 0x4000 + addr - 0x8000


# --- the ROM's places ------------------------------------------------------------------
HILLS_AT, HILLS_END = 0x48E5, 0x4A74    # shape_seqs's words 1-29, then their pairs (word 0: shape_delta's)
HILL_N = 29                         # (course.py reads 29)
STAGE_TABLE = 0x5230                # 16 x (profiles, physics, objects, shapes): bank 3 addresses
HORIZONS = 0x52B0                   # 15 x 5: name-table row, bank 4 panorama, rows
FADE_PTRS = 0x52FB                  # 20 x bank 5 address: (stage 0-9) x 2 + branch
ROUTES = 0x5323                     # 15: the ranking's route code, summed
TIMES = 0x5332                      # 3 rows (difficulty) of 16 x (time BCD, traffic); row 2's 16th not there
TIMES_END = 0x5390
END_LITERALS = (0x4FAA, 0x4FB0)     # cv_step: ld hl,#894C / ld hl,#8CAC (stage 0's lists)
FORK_LITERALS = (0x504D, 0x5053)    # stage_step: ld hl,#8C9D / ld hl,#9060 (the fork section's lists at
                                    # 1948: by address, not stage_table's 16th entry; the native's
                                    # FORK_PROFILES/FORK_PHYSICS are course.py's, from stage_table)
RACE_ROAD = (0x1786, 0x178C)        # cd_race_on: ld hl,#292A (v_road_lit: the road lit, dark) / ld hl,#293F
                                    # (v_marks_lit: the marks lit, dark) at the race's start: stage 1's
                                    # road in the race (its bank 10 colours' road the demo's only)
LISTS, LISTS_END = 0x894C, 0xBFD2   # bank 3: every list (course.py LIST_END)
PROFILES = 0x8000                   # bank 5: profile p at $8000 + 80p
SEQ_TABLE = 0xBEF4                  # bank 5: the sequences' table (cv_seq_start and course.asm's literal)
COLOURS = 0xBF5B                    # bank 10: 15 x 6
REGIONS = (                         # (name, ROM offset, end)
    ('hill sequences shape_seqs', HILLS_AT, HILLS_END),
    ('stage table stage_table', STAGE_TABLE, STAGE_TABLE + 128),
    ('horizons stage_panoramas', HORIZONS, HORIZONS + 75),
    ('fades stage_fades', FADE_PTRS, FADE_PTRS + 40),
    ('route codes stage_route_codes', ROUTES, ROUTES + 15),
    ('times stage_time_traffic', TIMES, TIMES_END),
    ('cv_step profiles', END_LITERALS[0], END_LITERALS[0] + 2),
    ('cv_step physics', END_LITERALS[1], END_LITERALS[1] + 2),
    ('stage_step fork profiles', FORK_LITERALS[0], FORK_LITERALS[0] + 2),
    ('stage_step fork physics', FORK_LITERALS[1], FORK_LITERALS[1] + 2),
    ('cd_race_on stage 1\'s road', RACE_ROAD[0], RACE_ROAD[0] + 2),
    ('cd_race_on stage 1\'s marks', RACE_ROAD[1], RACE_ROAD[1] + 2),
    ('bank 3 lists', banked(3, LISTS), banked(3, LISTS_END)),
    ('bank 5', banked(5, 0x8000), banked(5, 0xC000)),
    ('bank 10 colours', banked(10, COLOURS), banked(10, COLOURS + 90)),
)

# --- the engine's frame ------------------------------------------------------------
STAGE_N = 15
NAMES = ('1', '2a', '2b', '3a', '3b', '3c', '4a', '4b', '4c', '4d', 'A', 'B', 'C', 'D', 'E')
LEVEL = (0, 1, 1, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 4)
FORKS = 10                          # stages 0-9 fork (20 fades); 10-14 are goals
STAGE_LEN = 1948                    # stage_step's #079C: the fork
PROFILE_N = 204                     # p * 80 inside bank 5
SEQ_MAX = 64                        # the record's byte: (n * 2) | mirrored
SETS = 31                           # graphic sets (tools/sprites/sets.py SET_TABLE)
STAGE_AREA = 0x600                  # base 1's room for a stage's lists (course.py)
DISC_TRACKS, DISC_SECTORS = 4, 9    # tracks 12-15 (course.py STAGES_TRACK..STAGES_END)
BUILD = os.path.join(REPO, 'build', 'native')     # (base 1's room: core.sym)
RESIDENT_AS_BUILT = 1697            # base 1's resident lists' room when no build is there to
                                    # read (168 of them, and $8000 - LOGIC_END &7A07;
                                    # course_test.py holds it to the build's)
SLOTS = 6                           # roadside slots
TOP = 293 * 0x280 / 65536           # units a loop at top speed (v_speed 293): 2.86
FORK_END = 416                      # the fork section's gate (ro_gate_wait): the next stage soon after
SHAPES = 0x4A74                     # 22 shape records of 16 (byte 0: v_shape_rows, the shape's top row)
HORIZON_RANGE = (0, 2)              # horizon + v_shape_rows - 12: cv_bg_scroll copies v_panorama_rows less that many rows
                                    # (below 0 all of them; the decompiled set's pairs 0-2)
FRAMES_AS_BUILT = 248               # bank 3's sprite frames (its pointer table, rehost.py LAYOUTS)
WIDE = (19, 20, 21)                 # the six-lane shapes (a delta: v_shape_delta)
EDGE = 7                            # x/32 at the road's edge (x 200: st_edges)
PHASES = 8                          # the worst plays: top speed, the bends' x-200 edge, the
                                    # first loop's distance at 8 points of a loop
WAYS = {'L': 2, 'R': 1}             # the physics' way (v_bend); 0 straight
SIGN0, SIGN_STEP, SIGN_KINDS = 0x2E, 6, 4   # sign kind k: its first layout #2E + 6k (v_sign_frame)
FORK_SIGN = 0x94                    # set 17's sign, its first layout
TYPES = {'sign': (7, 8), 'scenery': (9, 10)}
ARCH_ZONE, ARCH = 28, 29
LAP_BOARD = 90                      # (the lap's time shows until the first curve or sign)
JUMP = 12                           # pixels the picture may jump at a sequence's start
WRONG_WAY = 0.25                    # of a curve the picture may bend the other way
LATE = 9                            # units an object may come out late at top speed


def families():
    """{name: first layout}, {name: stages}: tools/sprites/scenery.py's."""
    import scenery
    return ({name: first for name, first, _, _, _ in scenery.OBJECTS},
            {name: tuple(k for k, _ in st) for name, _, _, st, _ in scenery.OBJECTS})


FORK_BLOCK = ('signs fork', 0x2740)     # set 17's: the fork's sign (roadsigns.py BLOCK)


def set_jobs(fz):
    """Per graphic set: its sprite jobs (sets.py's, VRAM $2000 on) as
    (from, to, what): what a scenery family (scenery.py's blocks), 'fork'
    (the fork's sign, set 17's) or None (the signs', the traffic's ...);
    the sets and their streams' planes fz's (frozen.py gfx: the build's,
    setimage.py's), each block by its name (its label's, scenery.py
    OBJECTS)."""
    import scenery
    import sets
    blocks = {FORK_BLOCK: 'fork'}
    for name, _, label, _, _ in scenery.OBJECTS:
        block, _, d = label.rpartition(' -> ')
        blocks[(block, int(d, 16))] = name
    out = []
    for jobs in fz['sets']:
        out.append([])
        for b, d in jobs:
            if d >= sets.SPRITES:
                out[-1].append((d, d + 4 * max(fz['planes'][b]), blocks.get((b, d))))
    return out


def set_load(loaded, jobs):
    """loaded ({what: (from, to)}) after a set's jobs: what they overlap
    gone, theirs in."""
    for lo, hi, what in jobs:
        loaded = {w: r for w, r in loaded.items() if r[1] <= lo or r[0] >= hi}
        if what:
            loaded[what] = (lo, hi)
    return loaded


# --- the decompiled vocabulary (decompile's names) ----------------------------------------
SEQ_NAMES = ('gentle', 'gentle-out', 'medium', 'medium-out', 'standard', 'standard-out',
             'tight-a', 'tight-b', 'tight-out', 'double-a', 'double-b', 'double-c', 'double-out',
             'triple-a', 'triple-b', 'triple-c', 'triple-out', 's-a', 's-b', 's-out')
HILL_NAMES = ('widen', 'narrow') + tuple(
    f'{kind}{k}{half}' for k in (1, 2, 3)
    for kind, halves in (('rise', ('', '-up', '-down')), ('dip', ('', '-in', '-out')),
                         ('crest', ('', '-in', '-out')))
    for half in halves)
PLACES = ('the coast', 'the village', 'the farms at dusk', 'the desert', 'the snowy highlands',
          'the lake', 'the prairie', 'the night', 'the vineyards at sunset', 'the orchards',
          'the lodge under snowy peaks (goal A)', 'the castle on its hill (goal B)',
          'the windmills over the tulips (goal C)', 'the lighthouse on its headland (goal D)',
          'the lake and its boats (goal E)')     # (tools/native/skyline.py's)
def life(v):
    """Loops an object lives at v units a loop: z += speed x 6 / 256 a
    loop (2.4 v), out at z 48: 20 units whatever the speed."""
    return math.ceil(20 / v)


SET_NOTES = {0: 'the road\'s tiles', 1: 'the wide road\'s tiles',
             17: 'the fork\'s sign', 18: '2b\'s farm boards', 19: 'the arches\' tiles'}


class CourseError(Exception):
    pass


def text_of(path):
    if not os.path.isfile(path):
        raise CourseError(f'{path}: no such file')
    return open(path).read()


def where(path, line):
    return f'{os.path.basename(path)}:{line}' if path else '?'


# --- the model -----------------------------------------------------------------------------
class Stage:
    """A stage's (or the fork's) data: header values and the four lists,
    each record with its source line."""
    def __init__(self, name='', path=None):
        self.name, self.path = name, path
        self.time = self.traffic = self.colours = self.horizon = self.route = None
        self.inks = None        # the colours as CPC inks (an `inks` line; colours the image's ones)
        self.views = []         # (distance, byte, line): byte (seq << 1) | #80 mirrored; #FF the end
        self.drives = []        # (distance, way, R, line): way #FF the end
        self.shapes = []        # (distance, q, r, line): q 0 a graphic set r, else hill q at rate r
        self.objects = []       # (distance, type, param, line)
        self.bends = []         # the drives a `bend` line wrote (their pictures the set's)
        self.leads = []         # their pictures made: (line, start, drive, the change before's drive)
        self.lines = {}         # header keyword -> line


class CourseSet:
    def __init__(self, path=None):
        self.path = path
        self.name = ''
        self.stage_files = []
        self.stages = []
        self.fork = Stage('fork')
        self.profiles = []      # [80 signed]
        self.profiles_file = None
        self.seqs = []          # (n, name, way 'L'/'R', [p], line), in byte order
        self.hills = []         # (n, name, [(shape, horizon)], line), in byte order
        self.fades = []         # (stage, branch 0/1, [6 bytes], line), in byte order
        self.pictures = None    # coursevocab.Pictures: the profiles and sequences generated
        self.fade_inks = {}     # (stage, branch) -> its generated steps as inks
        self.road_file = None
        self.road = None        # roadc.Road: the set's road (None: the ROM's)

    def seq_by(self, key):
        for s in self.seqs:
            if key in (s[0], s[1]):
                return s
        return None

    def hill_by(self, key):
        for h in self.hills:
            if key in (h[0], h[1]):
                return h
        return None

    def stage_index(self, name):
        for k, st in enumerate(self.stages):
            if st.name == name:
                return k
        return None


# --- reading the text -----------------------------------------------------------------------
def tokens(text):
    """[(line number, [tokens])]: comments (# after a space or at the start) out."""
    out = []
    for n, line in enumerate(text.split('\n'), 1):
        line = re.split(r'(?:^|\s)#', line, maxsplit=1)[0]
        t = line.replace(',', ' , ').replace(':', ' : ').split()
        if t:
            out.append((n, t))
    return out


def num(tok, path, n, lo=0, hi=0xFFFF, what='a number'):
    try:
        v = int(tok, 10)
    except ValueError:
        raise CourseError(f'{where(path, n)}: {tok!r} is not {what}')
    if not lo <= v <= hi:
        raise CourseError(f'{where(path, n)}: {what} {v} is not in {lo}-{hi}')
    return v


def hexn(tok, path, n, hi=0xFF, what='a hex byte'):
    try:
        v = int(tok[1:] if tok.startswith('$') else tok, 16)
    except ValueError:
        raise CourseError(f'{where(path, n)}: {tok!r} is not {what}')
    if not 0 <= v <= hi:
        raise CourseError(f'{where(path, n)}: {what} {tok} is past {hi:X}')
    return v


def side(tok, path, n):
    if tok not in ('L', 'R'):
        raise CourseError(f'{where(path, n)}: {tok!r}: L or R')
    return tok


def bend_line(st, t, path, n):
    """'D see L|R NAME' / 'D see end' / 'D see raw XX' / 'D drive L|R R' /
    'D drive straight' / 'D drive end' / 'D drive raw WW R'; the views'
    names resolved later (seq_resolve)."""
    d = num(t[0], path, n, what='a distance')
    if len(t) >= 3 and t[1] == 'bend':      # (a drive and its picture: the set's pictures)
        if t[2:] == ['straight']:
            st.drives.append((d, 0, 0, n))
        elif len(t) == 4:
            st.drives.append((d, WAYS[side(t[2], path, n)], num(t[3], path, n, 0, 255, 'a radius'), n))
        else:
            raise CourseError(f'{where(path, n)}: "D bend L|R radius" or "D bend straight"')
        st.bends.append(len(st.drives) - 1)
        st.views.append((None, ('bend', len(st.drives) - 1), n))
        return
    if len(t) < 3 or t[1] not in ('see', 'drive'):
        raise CourseError(f'{where(path, n)}: a bend is "D see L|R sequence" or "D drive L|R radius" '
                          f'or "D drive straight" or "D bend L|R radius"')
    if t[1] == 'see':
        if t[2:] == ['end']:
            st.views.append((d, 0xFF, n))
        elif t[2] == 'raw' and len(t) == 4:
            st.views.append((d, hexn(t[3], path, n), n))
        elif len(t) == 4:
            st.views.append((d, (side(t[2], path, n), t[3]), n))
        else:
            raise CourseError(f'{where(path, n)}: "D see L|R sequence", "D see end"')
    else:
        if t[2:] == ['end']:
            st.drives.append((d, 0xFF, 0, n))
        elif t[2:] == ['straight']:
            st.drives.append((d, 0, 0, n))
        elif t[2] == 'raw' and len(t) == 5:
            st.drives.append((d, hexn(t[3], path, n), num(t[4], path, n, 0, 255, 'a radius'), n))
        elif len(t) == 4:
            st.drives.append((d, WAYS[side(t[2], path, n)], num(t[3], path, n, 0, 255, 'a radius'), n))
        else:
            raise CourseError(f'{where(path, n)}: "D drive L|R radius", "D drive straight", "D drive end"')


def shape_line(st, t, path, n, cs):
    d = num(t[0], path, n, what='a distance')
    if len(t) == 3 and t[1] == 'set':
        st.shapes.append((d, 0, num(t[2], path, n, 0, 255, 'a graphic set'), n))
    elif len(t) == 5 and t[1] == 'hill' and t[3] == 'rate':
        st.shapes.append((d, ('hill', t[2]), num(t[4], path, n, 0, 255, 'a rate'), n))
    else:
        raise CourseError(f'{where(path, n)}: a shape is "D set N" or "D hill NAME rate R"')


def object_item(t, path, n, fam):
    """An object's words (after its distance) -> (type, param)."""
    if t == ['fork'] or t == ['R', 'fork']:
        return (10, FORK_SIGN)
    if t == ['L', 'fork']:
        return (9, FORK_SIGN)
    if t == ['arches']:
        return (ARCH_ZONE, 0)
    if t == ['arch']:
        return (ARCH, 0)
    if len(t) == 3 and t[0] == 'raw':
        return (hexn(t[1], path, n), hexn(t[2], path, n))
    if len(t) == 3 and t[1] == 'sign':
        k = num(t[2], path, n, 0, SIGN_KINDS - 1, 'a sign kind')
        return (TYPES['sign'][side(t[0], path, n) == 'R'], SIGN0 + SIGN_STEP * k)
    if len(t) == 2:
        s = side(t[0], path, n) == 'R'
        if t[1].startswith("$"):
            return (TYPES['scenery'][s], hexn(t[1], path, n, what='a layout'))
        if t[1] not in fam:
            raise CourseError(f'{where(path, n)}: {t[1]!r} is no scenery family ({", ".join(fam)})')
        return (TYPES['scenery'][s], fam[t[1]])
    raise CourseError(f'{where(path, n)}: an object is "D L|R family", "D L|R sign K", "D L|R fork", '
                      f'"D arches", "D arch", "D raw TT PP"')


def object_line(st, t, path, n, fam):
    m = re.fullmatch(r'(\d+)-(\d+)', t[0])
    if m:                                   # a run: A-B every S: item, item, ...
        a, b = int(m.group(1)), int(m.group(2))
        if len(t) < 5 or t[1] != 'every' or t[3] != ':':
            raise CourseError(f'{where(path, n)}: a run is "A-B every S: item, item ..."')
        step = num(t[2], path, n, 1, 0xFFFF, 'a step')
        if b < a or (b - a) % step:
            raise CourseError(f'{where(path, n)}: {a}-{b} is not whole steps of {step}')
        items, cur = [], []
        for tok in t[4:] + [',']:
            if tok == ',':
                if not cur:
                    raise CourseError(f'{where(path, n)}: an empty item')
                items.append(object_item(cur, path, n, fam))
                cur = []
            else:
                cur.append(tok)
        for k, d in enumerate(range(a, b + 1, step)):
            st.objects.append((d, *items[k % len(items)], n))
        return
    if ':' in t:                            # a list: D D D ...: item
        k = t.index(':')
        item = object_item(t[k + 1:], path, n, fam)
        for tok in t[:k]:
            st.objects.append((num(tok, path, n, what='a distance'), *item, n))
        return
    d = num(t[0], path, n, what='a distance')
    st.objects.append((d, *object_item(t[1:], path, n, fam), n))


def read_stage(path, cs, fam):
    st = Stage(path=path)
    section = None
    for n, t in tokens(text_of(path)):
        k = t[0]
        if k in ('bends', 'shapes', 'objects') and len(t) == 1:
            section = k
        elif k == 'stage' and len(t) == 2:
            st.name, st.lines[k] = t[1], n
        elif k == 'time' and len(t) == 4:
            st.time, st.lines[k] = [num(x, path, n, 0, 99, 'a time in seconds') for x in t[1:]], n
        elif k == 'traffic' and len(t) == 4:
            st.traffic, st.lines[k] = [hexn(x, path, n) for x in t[1:]], n
        elif k in ('colours', 'inks') and len(t) == 7 and 'colours' in st.lines:
            raise CourseError(f'{where(path, n)}: the stage\'s colours a second time (line '
                              f'{st.lines["colours"]}): one "colours" (the image\'s) or "inks" (the CPC\'s) line')
        elif k == 'colours' and len(t) == 7:
            st.colours, st.lines[k] = [hexn(x, path, n, 0x3F, 'a colour byte') for x in t[1:]], n
        elif k == 'inks' and len(t) == 7:
            st.inks = [ink_tok(x, path, n) for x in t[1:]]
            st.colours, st.lines['colours'] = [coursevocab.palette_of(i) for i in st.inks], n
        elif k == 'horizon' and len(t) == 4:
            a, b, c = (hexn(x, path, n, hi) for x, hi in zip(t[1:], (0xFFFF, 0xFFFF, 0xFF)))
            st.horizon, st.lines[k] = [a & 255, a >> 8, b & 255, b >> 8, c], n
        elif k == 'route' and len(t) == 2:
            st.route, st.lines[k] = hexn(t[1], path, n), n
        elif section == 'bends':
            bend_line(st, t, path, n)
        elif section == 'shapes':
            shape_line(st, t, path, n, cs)
        elif section == 'objects':
            object_line(st, t, path, n, fam)
        else:
            raise CourseError(f'{where(path, n)}: {" ".join(t)!r}: not understood here')
    for k in ('stage', 'time', 'traffic', 'colours', 'horizon', 'route'):
        if k not in st.lines:
            raise CourseError(f'{where(path, 0)}: no "{k}" line')
    return st


def ink_tok(tok, path, n):
    i = coursevocab.ink_by(tok)
    if i is None:
        raise CourseError(f'{where(path, n)}: {tok!r} is no CPC ink (0-26, or '
                          f'{", ".join(coursevocab.INK_NAMES)})')
    return i


def ranges(toks, path, n, hi):
    """'1-10 0 20' -> [1..10, 0, 20]."""
    out = []
    for tok in toks:
        m = re.fullmatch(r'(\d+)-(\d+)', tok)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            out += list(range(a, b + 1)) if a <= b else list(range(a, b - 1, -1))
        else:
            out.append(num(tok, path, n, 0, hi, 'a profile'))
    return out


def read_profiles(path):
    out = []
    for n, t in tokens(text_of(path)):
        if t[1:2] != [':'] or num(t[0], path, n, what='a profile number') != len(out):
            raise CourseError(f'{where(path, n)}: "{len(out)}: values" (the profiles in order from 0)')
        vals = []
        for tok in t[2:]:
            m = re.fullmatch(r'(-?\d+)(?:\*(\d+))?', tok)
            if not m:
                raise CourseError(f'{where(path, n)}: {tok!r}: a value, or value*count')
            v, k = int(m.group(1)), int(m.group(2) or 1)
            if not -128 <= v <= 127:
                raise CourseError(f'{where(path, n)}: {v} is not a signed byte')
            vals += [v] * k
        if len(vals) != 80:
            raise CourseError(f'{where(path, n)}: profile {len(out)} has {len(vals)} values, not 80')
        out.append(vals)
    return out


def read_set(setdir):
    """The set's text -> CourseSet (names resolved; structure checked)."""
    path = os.path.join(setdir, 'set.course')
    cs = CourseSet(path)
    fam, _ = families()
    section, fade = None, None
    for n, t in tokens(text_of(path)):
        k = t[0]
        if k in ('sequences', 'hills', 'fork', 'fades', 'pictures') and len(t) == 1:
            section = k
            if k == 'pictures':
                cs.pictures = coursevocab.Pictures()
        elif k == 'set' and len(t) == 2:
            cs.name = t[1]
        elif k == 'stages':
            cs.stage_files = t[1:]
        elif k == 'profiles' and len(t) == 2:
            cs.profiles_file = t[1]
        elif k == 'road' and len(t) == 2:
            if cs.road_file:
                raise CourseError(f'{where(path, n)}: "road" twice (the set\'s road is one file)')
            cs.road_file = t[1]
        elif section == 'sequences':
            if len(t) < 4:
                raise CourseError(f'{where(path, n)}: "N name L|R profiles"')
            cs.seqs.append((num(t[0], path, n, 0, SEQ_MAX - 1, 'a sequence number'), t[1],
                            side(t[2], path, n), ranges(t[3:], path, n, 255), n))
        elif section == 'pictures':
            try:
                cs.pictures.set(k, t[1:])
            except (ValueError, IndexError) as e:
                raise CourseError(f'{where(path, n)}: {e or "a pictures line"}')
            cs.pictures.lines[k] = n
        elif section == 'hills':
            if len(t) < 3:
                raise CourseError(f'{where(path, n)}: "N name shape/horizon ..." or "N name = other"')
            if t[2] == '=' and len(t) == 4:         # (the other's bytes, shared)
                cs.hills.append((num(t[0], path, n, 1, 255, 'a hill number'), t[1], t[3], n))
                continue
            if t[2] == '=' and len(t) == 6 and t[4] == 'from':     # (its pairs from the K-th on)
                cs.hills.append((num(t[0], path, n, 1, 255, 'a hill number'), t[1],
                                 (t[3], num(t[5], path, n, 1, 255, 'a pair')), n))
                continue
            pairs = []
            for tok in t[2:]:
                m = re.fullmatch(r'(\d+)/(\d+)', tok)
                if not m:
                    raise CourseError(f'{where(path, n)}: {tok!r} is not shape/horizon')
                pairs.append((num(m.group(1), path, n, 0, 21, 'a shape'),
                              num(m.group(2), path, n, 0, 254, 'a horizon')))
            cs.hills.append((num(t[0], path, n, 1, 255, 'a hill number'), t[1], pairs, n))
        elif section == 'fork':
            bend_line(cs.fork, t, path, n)
        elif section == 'fades':
            if k == 'fade' and len(t) == 3:
                fade = [t[1], side(t[2], path, n), [], n]
                cs.fades.append(fade)
            elif k == 'fade' and len(t) == 4:       # (generated: N steps, from the stages' inks)
                cs.fades.append([t[1], side(t[2], path, n), num(t[3], path, n, 1, 31, 'a fade\'s steps'), n])
                fade = None
            elif len(t) == 6 and fade is not None:
                fade[2].append([hexn(x, path, n, 0x3F, 'a colour byte') for x in t])
            else:
                raise CourseError(f'{where(path, n)}: "fade STAGE L|R", then its steps (6 colours a line)')
        else:
            raise CourseError(f'{where(path, n)}: {" ".join(t)!r}: not understood here')
    if len(cs.stage_files) != STAGE_N:
        raise CourseError(f'{where(path, 0)}: "stages" names {len(cs.stage_files)} files, not {STAGE_N}')
    if cs.pictures is not None:
        if cs.profiles_file or cs.seqs:
            raise CourseError(f'{where(path, 0)}: "pictures" (generated) or "profiles" and "sequences" '
                              f'(data), not both')
        if not cs.pictures.classes:
            raise CourseError(f'{where(path, 0)}: pictures: no "classes"')
    elif not cs.profiles_file:
        raise CourseError(f'{where(path, 0)}: no "profiles FILE" line (or a "pictures" section)')
    else:
        cs.profiles = read_profiles(os.path.join(setdir, cs.profiles_file))
    if cs.road_file:
        try:
            cs.road = roadc.read_road(os.path.join(setdir, cs.road_file))
        except roadc.RoadError as e:
            raise CourseError(f'the road: {e}')
    for f in cs.stage_files:
        cs.stages.append(read_stage(os.path.join(setdir, f + '.course'), cs, fam))
    resolve(cs)
    return cs


def resolve(cs):
    """Names to bytes: the views' sequences (mirrored when the way
    differs from the sequence's own), the hills, the fades' stages."""
    seen = set()
    for s in cs.seqs:
        if s[0] in seen or s[1] in seen:
            raise CourseError(f'{where(cs.path, s[4])}: sequence {s[0]} {s[1]} twice')
        seen |= {s[0], s[1]}
    seen = set()
    for h in cs.hills:
        if h[0] in seen or h[1] in seen:
            raise CourseError(f'{where(cs.path, h[3])}: hill {h[0]} {h[1]} twice')
        seen |= {h[0], h[1]}
    for i, (n_, name, pairs, n) in enumerate(cs.hills):
        if isinstance(pairs, (str, tuple)):     # "= other [from K]": its pairs, its bytes
            key, k0 = (pairs, 1) if isinstance(pairs, str) else pairs
            other = cs.hill_by(int(key) if key.isdigit() else key)
            if other is None or isinstance(other[2], (str, tuple)) or cs.hills.index(other) > i \
                    or len(other) > 4:
                raise CourseError(f'{where(cs.path, n)}: hill {name} = {key}: a hill written before it '
                                  f'(with its own pairs)')
            if k0 > len(other[2]):
                raise CourseError(f'{where(cs.path, n)}: hill {name} = {key} from {k0}: it has '
                                  f'{len(other[2])} pairs')
            cs.hills[i] = (n_, name, other[2][k0 - 1:], n, other[0], k0)
    if cs.pictures is not None:
        pictures_resolve(cs)
    for st in cs.stages + [cs.fork]:
        out = []
        for d, b, n in st.views:
            if d is None:                       # (a `bend` line: pictures_resolve's)
                raise CourseError(f'{where(st.path or cs.path, n)}: a "bend" line, but the set has no '
                                  f'"pictures" (set.course): "see" and "drive" lines with its sequences')
            if isinstance(b, tuple):
                way, name = b
                s = cs.seq_by(int(name) if name.isdigit() else name)
                if s is None:
                    raise CourseError(f'{where(st.path or cs.path, n)}: no sequence {name!r} (set.course)')
                b = s[0] * 2 | (0x80 if way != s[2] else 0)
            out.append((d, b, n))
        st.views = out
        out = []
        for d, q, r, n in st.shapes:
            if isinstance(q, tuple):
                h = cs.hill_by(int(q[1]) if q[1].isdigit() else q[1])
                if h is None:
                    raise CourseError(f'{where(st.path, n)}: no hill {q[1]!r} (set.course)')
                q = h[0]
            out.append((d, q, r, n))
        st.shapes = out
    out = []
    for name, way, steps, n in cs.fades:
        k = cs.stage_index(name)
        if k is None or k >= FORKS:
            raise CourseError(f'{where(cs.path, n)}: fade {name}: not a stage with a fork')
        b = 0 if way == 'L' else 1
        if isinstance(steps, int):              # (generated from the two stages' inks)
            dest = cs.stages[(k + LEVEL[k] + 1 + b) & 15]
            if cs.stages[k].inks is None or dest.inks is None:
                raise CourseError(f'{where(cs.path, n)}: fade {name} {way} {steps}: generated from '
                                  f'the stages\' inks ({cs.stages[k].name}\'s and {dest.name}\'s "inks" lines)')
            ink_steps = coursevocab.fade_steps(cs.stages[k].inks, dest.inks, steps)
            cs.fade_inks[(k, b)] = ink_steps
            steps = [[coursevocab.palette_of(i) for i in s_] for s_ in ink_steps]
        out.append((k, b, steps, n))
    cs.fades = out


def pictures_resolve(cs):
    """A set's `pictures`: each `bend` line's picture (the change from the
    drive before it: an entry, an exit, an S, a same-way change between the
    radius classes; none when the class and way stay), the lead before it;
    the sequences those and the `see` lines name, made (coursevocab.py:
    their profiles from the curvature, shared where the same), on the
    set's road's shape 0 (a set without its road refused)."""
    pic = cs.pictures
    if not cs.road:
        raise CourseError('pictures: the set names no road (set.course\'s `road`: its shape 0\'s depth table)')
    depth = coursevocab.byte_depth(*roadc.shape0(cs.road))
    want = []                                   # the changes, in order of first use

    def need(ch):
        if ch not in want:
            want.append(ch)
    for st in cs.stages + [cs.fork]:
        prev = before = None
        made = {}
        for i, (d, w, r, n) in enumerate(st.drives):
            if w == 0xFF:
                continue
            cur = None if w == 0 else ('L' if w == 2 else 'R', pic.klass(r))
            if i in st.bends:
                if cur == prev:
                    made[i] = None
                else:
                    if d - pic.lead < 0:
                        raise CourseError(f'{where(st.path or cs.path, n)}: bend at {d}: its picture '
                                          f'{pic.lead} units before it, before 0')
                    way = cur[0] if cur else prev[0]
                    a = None if prev is None else ('L' if prev[0] == way else 'R', prev[1])
                    b = None if cur is None else ('L' if cur[0] == way else 'R', cur[1])
                    if a and b and a[0] != b[0]:        # (an S stored from L into R: its way the R's)
                        a, b = ('L', a[1]), ('R', b[1])
                    name = coursevocab.change_name(a, b)
                    need((a, b))
                    made[i] = (d - pic.lead, (way, name))
                    st.leads.append((n, d - pic.lead, d, before))
                    before = d
            prev = cur
        views = []
        for d, b, n in st.views:
            if d is None:
                m = made.get(b[1])
                if m is not None:
                    views.append((m[0], m[1], n))
            else:
                if isinstance(b, tuple):
                    ch = coursevocab.parse_change(b[1], pic.classes)
                    if ch is None:
                        raise CourseError(f'{where(st.path or cs.path, n)}: no sequence {b[1]!r} (the '
                                          f'pictures\' classes {", ".join(c[0] for c in pic.classes)}: '
                                          f'NAME, NAME-out, NAME~NAME, NAME>NAME)')
                    need(ch)
                views.append((d, b, n))
        # (a bend's picture in the views by distance among the see lines)
        st.views = sorted([v for v in views if v[1] != 0xFF], key=lambda v: v[0]) + \
            [v for v in views if v[1] == 0xFF]
    order = {'enter': 0, 'exit': 1, 'S': 2, 'same': 3}
    cls = [c[0] for c in pic.classes]

    def key(ch):
        a, b = ch
        kind = 'enter' if a is None else 'exit' if b is None else 'S' if a[0] != b[0] else 'same'
        return (order[kind], cls.index((b or a)[1]) if a is None or b is None else cls.index(a[1]),
                cls.index(b[1]) if a and b else 0)
    profiles, index, seqs = [], {}, []
    for j, (a, b) in enumerate(sorted(want, key=key)):
        k1 = pic.kappa(a[0] if a else None, a[1] if a else None)
        k2 = pic.kappa(b[0] if b else None, b[1] if b else None)
        ps = []
        for prof in pic.sequence(depth, k1, k2):
            t = tuple(prof)
            if t not in index:
                index[t] = len(profiles)
                profiles.append(list(prof))
            ps.append(index[t])
        name = coursevocab.change_name(a, b)
        way = b[0] if b else a[0]
        seqs.append((j, name, way, ps, pic.lines.get('classes', 0)))
    cs.profiles, cs.seqs = profiles, seqs


# --- compiling -----------------------------------------------------------------------------
class Image:
    """The compiled bytes: {ROM offset: bytes}, and where each list went."""
    def __init__(self):
        self.parts = {}
        self.lists = {}             # (stage index or 15, kind) -> (bank 3 address, bytes)
        self.bank3_used = self.bank5_low = self.bank5_high = 0
        self.hills_used = 0

    def put(self, offset, data):
        self.parts[offset] = bytes(data)

    def apply(self, rom):
        rom = bytearray(rom)
        for o, data in self.parts.items():
            rom[o:o + len(data)] = data
        return rom


def w16(v):
    return [v & 255, v >> 8]


def list_bytes(st):
    """The four lists' bytes: profiles, physics, objects, shapes."""
    prof = b''.join(bytes(w16(d) + [b]) for d, b, _ in st.views)
    phys = b''.join(bytes(w16(d) + [w, r]) for d, w, r, _ in st.drives)
    objs = b''.join(bytes(w16(d) + [t, p]) for d, t, p, _ in st.objects) + b'\xFF\xFF'
    shps = b''.join(bytes(w16(d) + [q, r]) for d, q, r, _ in st.shapes) + b'\xFF\xFF'
    return prof, phys, objs, shps


def to_bcd(v):
    return (v // 10) << 4 | v % 10


def compile_set(cs):
    """CourseSet -> Image; CourseError where it can't be laid out."""
    img = Image()
    if len(cs.stages) != STAGE_N:
        raise CourseError(f'{STAGE_N} stages, not {len(cs.stages)}')
    lists = [list_bytes(st) for st in cs.stages] + [list_bytes(cs.fork)]
    # bank 3: all profiles, all physics (the 15 and the fork's), then per stage its shapes, objects
    at = LISTS
    addr = [[0] * 4 for _ in range(16)]
    for kind in (0, 1):
        for k in range(16):
            addr[k][kind] = at
            img.lists[(k, kind)] = (at, lists[k][kind])
            at += len(lists[k][kind])
    for k in range(STAGE_N):
        for kind in (3, 2):
            addr[k][kind] = at
            img.lists[(k, kind)] = (at, lists[k][kind])
            at += len(lists[k][kind])
    addr[15][2], addr[15][3] = addr[0][2], addr[0][3]      # (the fork's: stage 0's, never read)
    img.bank3_used = at - LISTS
    if at > LISTS_END:
        raise CourseError(f'bank 3: the lists take {at - LISTS} bytes, {at - LISTS_END} more than '
                          f'its {LISTS_END - LISTS}')
    blob = bytearray(b'\xFF' * (LISTS_END - LISTS))
    for (k, kind), (a, data) in img.lists.items():
        blob[a - LISTS:a - LISTS + len(data)] = data
    img.put(banked(3, LISTS), blob)
    img.put(STAGE_TABLE, b''.join(bytes(w16(addr[k][0]) + w16(addr[k][1]) + w16(addr[k][2]) +
                                        w16(addr[k][3])) for k in range(16)))
    img.put(END_LITERALS[0], w16(addr[0][0]))
    img.put(END_LITERALS[1], w16(addr[0][1]))
    img.put(FORK_LITERALS[0], w16(addr[15][0]))
    img.put(FORK_LITERALS[1], w16(addr[15][1]))
    # the per-stage tables
    img.put(HORIZONS, b''.join(bytes(st.horizon) for st in cs.stages))
    img.put(ROUTES, bytes(st.route for st in cs.stages))
    times = bytearray()
    for row in range(3):
        for st in cs.stages:
            times += bytes([to_bcd(st.time[row]), st.traffic[row]])
        if row < 2:
            times += b'\x00\x00'                    # (the 16th, never read; row 2's is tile_script's code)
    img.put(TIMES, times)
    img.put(banked(10, COLOURS), b''.join(bytes(st.colours) for st in cs.stages))
    img.put(RACE_ROAD[0], cs.stages[0].colours[2:4])    # (stage 1's road and marks in the race: cd_race_on)
    img.put(RACE_ROAD[1], cs.stages[0].colours[4:6])
    # bank 5: the profiles, the fades, the sequences' table, the sequences
    if len(cs.profiles) > PROFILE_N:
        raise CourseError(f'{cs.profiles_file or "the pictures"}: {len(cs.profiles)} profiles, at most {PROFILE_N}')
    b5 = bytearray(b'\xFF' * 0x4000)
    for p, vals in enumerate(cs.profiles):
        b5[80 * p:80 * p + 80] = bytes(v & 255 for v in vals)
    at = PROFILES + 80 * len(cs.profiles)
    fade_at = {}
    for k, b, steps, n in cs.fades:
        if (k, b) in fade_at:
            raise CourseError(f'{where(cs.path, n)}: fade {NAMES[k]} {"LR"[b]} twice')
        if not 1 <= len(steps) <= 31:
            raise CourseError(f'{where(cs.path, n)}: a fade is 1-31 steps (its count 8 a step)')
        fade_at[(k, b)] = at
        data = bytes([8 * len(steps)]) + b''.join(bytes(s) for s in steps)
        b5[at - 0x8000:at - 0x8000 + len(data)] = data
        at += len(data)
    missing = [f'{cs.stages[k].name} {"LR"[b]}' for k in range(FORKS) for b in (0, 1) if (k, b) not in fade_at]
    if missing:
        raise CourseError(f'set.course: no fade for {", ".join(missing)}')
    img.bank5_low = at - 0x8000
    if at > SEQ_TABLE:
        raise CourseError(f'bank 5: the profiles and fades take {at - 0x8000} bytes, {at - SEQ_TABLE} '
                          f'more than the {SEQ_TABLE - 0x8000} below the sequences\' table')
    nums = sorted(s[0] for s in cs.seqs)
    if nums != list(range(len(nums))):
        raise CourseError(f'set.course: the sequences are numbered 0-{len(nums) - 1} without a gap')
    at = SEQ_TABLE + 2 * len(nums)
    seq_at = {}
    for n_, name, way, profs, n in cs.seqs:
        if not profs:
            raise CourseError(f'{where(cs.path, n)}: sequence {name}: no profiles')
        for p in profs:
            if p >= len(cs.profiles):
                raise CourseError(f'{where(cs.path, n)}: sequence {name}: profile {p}: there are '
                                  f'{len(cs.profiles)}')
        seq_at[n_] = at
        data = bytes(profs) + b'\xFF'
        if at + len(data) <= 0xC000:
            b5[at - 0x8000:at - 0x8000 + len(data)] = data
        at += len(data)
    img.bank5_high = at - SEQ_TABLE
    if at > 0xC000:
        raise CourseError(f'bank 5: the sequences\' table and sequences take {at - SEQ_TABLE} bytes, '
                          f'{at - 0xC000} more than its {0xC000 - SEQ_TABLE}')
    for n_ in nums:
        b5[SEQ_TABLE - 0x8000 + 2 * n_:SEQ_TABLE - 0x8000 + 2 * n_ + 2] = bytes(w16(seq_at[n_]))
    img.put(banked(5, 0x8000), b5)
    img.put(FADE_PTRS, b''.join(bytes(w16(fade_at[(k, b)])) for k in range(FORKS) for b in (0, 1)))
    # the hill sequences: 29, their pairs in file order (a sequence the same as one before shares it)
    if sorted(h[0] for h in cs.hills) != list(range(1, HILL_N + 1)):
        raise CourseError(f'set.course: the hills are numbered 1-{HILL_N}, each once')
    hb = bytearray(b'\xFF' * (HILLS_END - HILLS_AT))
    at = HILLS_AT + 2 * HILL_N
    hill_at = {}
    for h in cs.hills:
        n_, name, pairs, n = h[:4]
        if len(h) > 4:                              # ("= other [from K]": its bytes)
            hill_at[n_] = hill_at[h[4]] + 2 * (h[5] - 1 if len(h) > 5 else 0)
            continue
        if not pairs:
            raise CourseError(f'{where(cs.path, n)}: hill {name}: no pairs')
        data = b''.join(bytes(p) for p in pairs) + b'\xFF'
        hill_at[n_] = at
        if at + len(data) <= HILLS_END:
            hb[at - HILLS_AT:at - HILLS_AT + len(data)] = data
        at += len(data)
    img.hills_used = at - HILLS_AT
    if at > HILLS_END:
        raise CourseError(f'the hill sequences take {at - HILLS_AT} bytes, {at - HILLS_END} more than '
                          f'shape_seqs\'s {HILLS_END - HILLS_AT}')
    for n_ in range(1, HILL_N + 1):
        hb[2 * (n_ - 1):2 * n_] = bytes(w16(hill_at[n_]))
    img.put(HILLS_AT, hb)
    # the road's (roadc.py), if the set names it
    for _, a, data in roadc.regions(cs.road) if cs.road else ():
        img.put(a, data)
    return img


# --- decompiling ---------------------------------------------------------------------------
def word(rom, a):
    return rom[a] | rom[a + 1] << 8


def load_image(path):
    data = open(path, 'rb').read()
    if len(data) == ROM_SIZE + HEADER:
        data = data[HEADER:]
    if len(data) != ROM_SIZE:
        raise CourseError(f'{path}: not a 256 KB image')
    return data


def signed(b):
    return b - 256 if b > 127 else b


def decompile(rom):
    """The image's course regions -> CourseSet (names from the decompiled vocabulary)."""
    cs = CourseSet()
    cs.name = 'decompiled'
    fam, _ = families()
    layout_of = {v: k for k, v in fam.items()}
    b3 = lambda a: banked(3, a)
    b5 = lambda a: rom[banked(5, a)]
    table = [[word(rom, STAGE_TABLE + 8 * k + 2 * j) for j in range(4)] for k in range(16)]
    for lits, k in ((END_LITERALS, 0), (FORK_LITERALS, 15)):
        assert [word(rom, a) for a in lits] == table[k][:2], 'cv_step\'s, stage_step\'s literals: stage_table\'s lists'
    for k in range(16):
        st = Stage(NAMES[k] if k < STAGE_N else 'fork')
        prof, phys, objs, shps = table[k]
        p = b3(prof)
        while True:
            d, b = word(rom, p), rom[p + 2]
            st.views.append((d, b, 0))
            p += 3
            if b == 0xFF:
                break
        p = b3(phys)
        while True:
            d, w, r = word(rom, p), rom[p + 2], rom[p + 3]
            st.drives.append((d, w, r, 0))
            p += 4
            if w == 0xFF:
                break
        if k < STAGE_N:
            p = b3(shps)
            while word(rom, p) != 0xFFFF:
                st.shapes.append((word(rom, p), rom[p + 2], rom[p + 3], 0))
                p += 4
            p = b3(objs)
            while word(rom, p) != 0xFFFF:
                st.objects.append((word(rom, p), rom[p + 2], rom[p + 3], 0))
                p += 4
            st.time = [int(f'{rom[TIMES + 32 * r + 2 * k]:02X}') for r in range(3)]
            st.traffic = [rom[TIMES + 32 * r + 2 * k + 1] for r in range(3)]
            st.colours = list(rom[banked(10, COLOURS) + 6 * k:banked(10, COLOURS) + 6 * k + 6])
            st.horizon = list(rom[HORIZONS + 5 * k:HORIZONS + 5 * k + 5])
            st.route = rom[ROUTES + k]
            cs.stages.append(st)
            cs.stage_files.append(f's{k:02d}_{NAMES[k]}')
        else:
            cs.fork = st
    # bank 5: the sequences (table at $BEF4), in the order of their bytes
    used = set(b & 0x7F for st in cs.stages + [cs.fork] for _, b, _ in st.views if b != 0xFF)
    n_seq = max(used) // 2 + 1
    first = min(word(rom, banked(5, SEQ_TABLE) + 2 * i) for i in range(n_seq))
    assert first == SEQ_TABLE + 2 * n_seq, 'the sequences right after their table'
    seqs = []
    for i in range(n_seq):
        a = word(rom, banked(5, SEQ_TABLE) + 2 * i)
        profs = []
        while b5(a) != 0xFF:
            profs.append(b5(a))
            a += 1
        seqs.append((word(rom, banked(5, SEQ_TABLE) + 2 * i), i, profs))
    n_prof = max(p for _, _, ps in seqs for p in ps) + 1
    cs.profiles = [[signed(rom[banked(5, PROFILES) + 80 * p + j]) for j in range(80)] for p in range(n_prof)]
    for _, i, profs in sorted(seqs):
        cs.seqs.append((i, SEQ_NAMES[i] if i < len(SEQ_NAMES) else f'seq{i}', natural(cs, profs), profs, 0))
    # the fades
    for _, k, b in sorted((word(rom, FADE_PTRS + 2 * (2 * k + b)), k, b) for k in range(FORKS) for b in (0, 1)):
        a = word(rom, FADE_PTRS + 2 * (2 * k + b))
        count = b5(a)
        assert count % 8 == 0, (k, b, count)
        cs.fades.append((k, b, [[b5(a + 1 + 6 * j + i) for i in range(6)] for j in range(count // 8)], 0))
    # the hills (one at another's first pair: "= other"; at a later pair of another's, its tail:
    # "= other from K")
    spans = {}                                  # own bytes: start -> (hill, end: its #FF)
    for _, i in sorted((word(rom, HILLS_AT + 2 * (i - 1)), i) for i in range(1, HILL_N + 1)):
        a = word(rom, HILLS_AT + 2 * (i - 1))
        if a in spans:                          # (another's bytes)
            cs.hills.append((i, HILL_NAMES[i - 1], None, 0, spans[a][0]))
            continue
        inside = [(s, h) for s, (h, e) in spans.items() if s < a < e]
        if inside:                              # (another's from its K-th pair)
            s, h = inside[0]
            if (a - s) % 2:
                raise CourseError(f'decompile: hill {i} at ${a:04X}: inside hill {h}\'s bytes, not at a pair')
            cs.hills.append((i, HILL_NAMES[i - 1], None, 0, h, (a - s) // 2 + 1))
            continue
        a0, pairs = a, []
        while True:
            pairs.append((rom[a], rom[a + 1]))
            a += 2
            if rom[a] == 0xFF:
                break
        spans[a0] = (i, a)
        cs.hills.append((i, HILL_NAMES[i - 1], pairs, 0))
    # in the order of their numbers, but a hill sharing another's after it (they take no bytes)
    cs.hills.sort(key=lambda h: h[0] if len(h) == 4 else max(h[0], h[4] + 0.5))
    cs.hills = [h if len(h) == 4 else (h[0], h[1], cs.hill_by(h[4])[2][h[5] - 1 if len(h) > 5 else 0:], 0)
                + h[4:] for h in cs.hills]
    own = [word(rom, HILLS_AT + 2 * (h[0] - 1)) for h in cs.hills if len(h) == 4]
    assert own == sorted(own), 'the hills\' bytes in the order of their numbers (as the text lays them)'
    assert all(rom[TIMES + 32 * r + 30:TIMES + 32 * r + 32] == b'\x00\x00' for r in (0, 1))
    return cs


def natural(cs, profs):
    """The way a sequence bends as stored: its last profile's at the
    horizon, or (ending straight) its first's; negative is left."""
    last = cs.profiles[profs[-1]]
    v = last[79] if any(last) else cs.profiles[profs[0]][79]
    return 'L' if v <= 0 else 'R'


# --- writing the text ------------------------------------------------------------------------
def view_text(cs, b):
    if b == 0xFF:
        return 'see end'
    s = cs.seq_by((b & 0x7F) // 2) if not b & 1 else None
    if s is None:
        return f'see raw {b:02X}'
    way = s[2] if not b & 0x80 else ('R' if s[2] == 'L' else 'L')
    return f'see {way} {s[1]}'


def drive_text(w, r):
    if w == 0xFF and r == 0:
        return 'drive end'
    if w == 0 and r == 0:
        return 'drive straight'
    if w in (1, 2):
        return f'drive {"R" if w == 1 else "L"} {r}'
    return f'drive raw {w:02X} {r}'


def bends_text(cs, st, indent='  '):
    """Both lists by distance, each in its own order (a record before an
    earlier distance stays after the one before it)."""
    out, i, j = [], 0, 0
    while i < len(st.views) or j < len(st.drives):
        if j >= len(st.drives) or (i < len(st.views) and st.views[i][0] <= st.drives[j][0]):
            d, b, _ = st.views[i]
            out.append(f'{indent}{d:4d} {view_text(cs, b)}')
            i += 1
        else:
            d, w, r, _ = st.drives[j]
            out.append(f'{indent}{d:4d} {drive_text(w, r)}')
            j += 1
    return out


def object_text(t, p, layout_of):
    if (t, p) == (10, FORK_SIGN):
        return 'R fork'
    if (t, p) == (9, FORK_SIGN):
        return 'L fork'
    if (t, p) == (ARCH_ZONE, 0):
        return 'arches'
    if (t, p) == (ARCH, 0):
        return 'arch'
    if t in TYPES['sign'] and p >= SIGN0 and (p - SIGN0) % SIGN_STEP == 0 and (p - SIGN0) // SIGN_STEP < SIGN_KINDS:
        return f'{"LR"[t - 7]} sign {(p - SIGN0) // SIGN_STEP}'
    if t in TYPES['scenery']:
        return f'{"LR"[t - 9]} {layout_of.get(p, f"${p:02X}")}'
    return f'raw {t:02X} {p:02X}'


def runs(objs, layout_of, least=4):
    """Objects -> lines: runs (A-B every S: items, the items in turn: a
    pattern of 1-4) of `least` records or more; the rest a record a line,
    or 3 or more of one item one after the other a list (D D D: item)."""
    items = [object_text(t, p, layout_of) for _, t, p, _ in objs]
    ds = [d for d, _, _, _ in objs]
    out, singles, i = [], [], 0

    def flush():
        j = 0
        while j < len(singles):
            k = j
            while k + 1 < len(singles) and singles[k + 1][1] == singles[j][1] and \
                    singles[k + 1][0] > singles[k][0]:
                k += 1
            if k - j >= 2:
                out.append(f'  {singles[j][0]:4d} {" ".join(str(d) for d, _ in singles[j + 1:k + 1])}: '
                           f'{singles[j][1]}')
            else:
                out.extend(f'  {d:4d} {it}' for d, it in singles[j:k + 1])
            j = k + 1
        singles.clear()
    while i < len(objs):
        best = (1, 1)
        if i + 1 < len(objs) and ds[i + 1] > ds[i]:
            step = ds[i + 1] - ds[i]
            for per in (1, 2, 3, 4):
                j = i + 1
                while j < len(objs) and ds[j] - ds[j - 1] == step and items[j] == items[i + (j - i) % per]:
                    j += 1
                n = j - i
                if n >= per * 2 and n > best[0]:
                    best = (n, per)
        n, per = best
        if n >= least:
            flush()
            pat = items[i:i + min(per, n)]
            out.append(f'  {ds[i]:4d}-{ds[i + n - 1]} every {ds[i + 1] - ds[i]}: {", ".join(pat)}')
            i += n
        else:
            singles.append((ds[i], items[i]))
            i += 1
    flush()
    return out


def hill_text(cs, d, q, r):
    if q == 0:
        note = SET_NOTES.get(r)
        line = f'  {d:4d} set {r}'
        return f'{line:28s}# {note}' if note else line
    h = cs.hill_by(q)
    return f'  {d:4d} hill {h[1] if h else q} rate {r}'


def stage_text(cs, k):
    st = cs.stages[k]
    fam, _ = families()
    layout_of = {v: name for name, v in fam.items()}
    h = st.horizon
    head = [(f'stage    {st.name}', f'index {k}: {PLACES[k]}' if k < len(PLACES) else f'index {k}'),
            (f'time     {st.time[0]} {st.time[1]} {st.time[2]}',
             'seconds given, difficulty 0, 1, 2 (make adds TIME_PLUS)'),
            (f'traffic  {st.traffic[0]:02X} {st.traffic[1]:02X} {st.traffic[2]:02X}',
             'loops between the traffic\'s tries, difficulty 0, 1, 2'),
            (f'colours  {" ".join(f"{c:02X}" for c in st.colours)}',
             'the image\'s: sky, ground, road lit, dark, marks lit, dark'),
            (f'horizon  {h[1]:02X}{h[0]:02X} {h[3]:02X}{h[2]:02X} {h[4]:02X}',
             'the panorama\'s place (horizon.py\'s)'),
            (f'route    {st.route:02X}', 'the ranking\'s route code (summed)')]
    out = [f'# {cs.stage_files[k]}.course: stage {st.name}'] + \
          [f'{a:28s}# {b}' for a, b in head] + ['', 'bends'] + bends_text(cs, st) + ['', 'shapes']
    out += [hill_text(cs, d, q, r) for d, q, r, _ in st.shapes]
    out += ['', 'objects'] + runs(st.objects, layout_of)
    return '\n'.join(out) + '\n'


def profile_line(p, vals):
    out, i = [], 0
    while i < 80:
        j = i
        while j < 80 and vals[j] == vals[i]:
            j += 1
        out.append(f'{vals[i]}*{j - i}' if j - i > 2 else ' '.join([str(vals[i])] * (j - i)))
        i = j
    return f'{p:3d}: ' + ' '.join(out)


def compact(ps):
    """[1, 2, 3, 0] -> '1-3 0'."""
    out, i = [], 0
    while i < len(ps):
        j = i
        while j + 1 < len(ps) and ps[j + 1] == ps[j] + 1:
            j += 1
        out.append(f'{ps[i]}-{ps[j]}' if j - i >= 2 else ' '.join(str(p) for p in ps[i:j + 1]))
        i = j + 1
    return ' '.join(out)


def set_text(cs):
    out = [f'set {cs.name}', '', 'stages  ' + ' '.join(cs.stage_files), '',
           'profiles profiles.txt', '', 'sequences']
    for n, name, way, profs, _ in cs.seqs:
        out.append(f'  {n:2d} {name:12s} {way}  {compact(profs)}')
    out += ['', 'hills']
    for h in cs.hills:
        n, name, pairs = h[:3]
        if len(h) > 5:
            out.append(f'  {n:2d} {name:12s} = {cs.hill_by(h[4])[1]} from {h[5]}')
        elif len(h) > 4:
            out.append(f'  {n:2d} {name:12s} = {cs.hill_by(h[4])[1]}')
        else:
            out.append(f'  {n:2d} {name:12s} ' + ' '.join(f'{s}/{h}' for s, h in pairs))
    out += ['', 'fork'] + bends_text(cs, cs.fork) + ['', 'fades']
    for k, b, steps, _ in cs.fades:
        out.append(f'  fade {cs.stages[k].name} {"LR"[b]}')
        out += ['    ' + ' '.join(f'{c:02X}' for c in s) for s in steps]
    return '\n'.join(out) + '\n'


def write_set(cs, setdir):
    os.makedirs(setdir, exist_ok=True)
    open(os.path.join(setdir, 'set.course'), 'w').write(set_text(cs))
    open(os.path.join(setdir, 'profiles.txt'), 'w').write(
        '\n'.join(profile_line(p, v) for p, v in enumerate(cs.profiles)) + '\n')
    for k in range(STAGE_N):
        open(os.path.join(setdir, cs.stage_files[k] + '.course'), 'w').write(stage_text(cs, k))


# --- playing a stage (the course part of the race loop, at a set speed) --------------------
class Play:
    """A stage played at v units a loop: per loop its distance, shape,
    horizon, picture (the profile at the horizon), way and radius; the
    objects' spawns; the graphic sets' loads. bend: in a bend each loop
    covers v x (R + 7) / R, the x-200 edge's (st_bend_distance: R + x/32, x up to
    200); phase: the distance at the first loop."""
    def __init__(self, cs, k, v=TOP, length=STAGE_LEN, bend=False, phase=0.0):
        st = cs.stages[k] if k < STAGE_N else cs.fork
        self.loops = []                 # (distance, shape, horizon, picture, way, R)
        self.spawns = []                # (record index, loop, distance at spawn)
        self.sets = []                  # (record index, distance, loop)
        self.takes = []                 # (view record index, distance, jump at the horizon)
        self.cut = None                 # (shape, horizon) a hill left at the fork
        dist = phase
        vi = di = si = oi = 0
        seq, seq_step = None, 0
        hill, hill_step, hill_left, hill_rate = None, 0, 0, 0
        shape, horizon = 0, 4
        picture = [0] * 80
        way, rad = 0, 0
        slots = []
        loop = 0
        while True:
            d = int(dist)
            if d >= length:
                break
            # the spawner (job #12: the previous loop's, at this one's start)
            slots = [s for s in slots if s > loop]
            if oi < len(st.objects) and d >= st.objects[oi][0] and len(slots) < SLOTS:
                t = st.objects[oi][1]
                slots.append(loop + (1 if t == ARCH_ZONE else life(v)))
                self.spawns.append((oi, loop, d))
                oi += 1
            # the shapes (gs_step)
            if hill is None:
                if si < len(st.shapes) and d >= st.shapes[si][0]:
                    rd, q, r, _ = st.shapes[si]
                    si += 1
                    if q == 0:
                        self.sets.append((si - 1, d, loop))
                    else:
                        h = cs.hill_by(q)
                        pairs = h[2] if h else [(0, 4)]
                        shape, horizon = pairs[0]
                        if len(pairs) > 1:
                            hill, hill_step, hill_left, hill_rate = (pairs, 1), rd + 2, r, r
            elif d >= hill_step:
                hill_step += 2
                if hill_left:
                    hill_left -= 1
                else:
                    hill_left = hill_rate
                    pairs, j = hill
                    shape, horizon = pairs[j]
                    hill = (pairs, j + 1) if j + 1 < len(pairs) else None
            # the physics (cv_step), then the picture
            if di < len(st.drives) and d >= st.drives[di][0] and st.drives[di][1] != 0xFF:
                way, rad = st.drives[di][1], st.drives[di][2]
                di += 1
            if seq is None:
                if vi < len(st.views) and d >= st.views[vi][0] and st.views[vi][1] != 0xFF:
                    rd, b, _ = st.views[vi]
                    s = cs.seq_by((b & 0x7F) // 2)
                    profs = s[3] if s else [0]
                    sign = -1 if b & 0x80 else 1
                    new = [sign * x for x in cs.profiles[profs[0]]] if profs[0] < len(cs.profiles) else picture
                    self.takes.append((vi, d, max(abs(a - b_) for a, b_ in zip(new, picture))))
                    picture = new
                    seq, seq_step = (profs, 1, sign), rd + 2
                    vi += 1
            elif d >= seq_step:                 # (cv_seq_step: a step a loop at most)
                seq_step += 2
                profs, j, sign = seq
                if j == len(profs):             # (its #FF read: a step too, cv_seq_end)
                    seq = None
                else:
                    if profs[j] < len(cs.profiles):
                        picture = [sign * x for x in cs.profiles[profs[j]]]
                    seq = (profs, j + 1, sign)
            self.loops.append((d, shape, horizon, picture[79], way, rad))
            dist += v * ((rad + EDGE) / rad if bend and way else 1)
            loop += 1
        if (shape, horizon) != (0, 4) or hill is not None:
            self.cut = (shape, horizon)
        self.shape = shape
        self.seq_open = seq is not None         # (v_profile_seq: the fork's reset leaves it, stage_step)
        self.unspawned = len(st.objects) - oi
        self.v = v
        self.label = 'at top speed' if v == TOP else f'at {v:g} units a loop'


# --- checking --------------------------------------------------------------------------------
class Report:
    def __init__(self):
        self.errors, self.warnings, self.lines = [], [], []
        self.road = None            # roadc.check's

    def error(self, msg):
        self.errors.append(msg)

    def warn(self, msg):
        self.warnings.append(msg)


def resident_room(build=None):
    """Base 1's room for the resident lists (the fork's pictures and drives,
    stage 1's), from one build's core.sym (build: its native/ directory,
    the set's own; BUILD, cross/'s, by default): theirs from FORK_PROFILES
    to SHAPE_RECS (course.py's course_data.asm: FORK_PHYSICS,
    START_PROFILES, START_PHYSICS between, shape_recs next), and $8000 -
    LOGIC_END (logic.asm asserts LOGIC_END <= $8000); with no build,
    RESIDENT_AS_BUILT. -> (room, where it came from)."""
    try:
        sym = {}
        for line in open(os.path.join(build or BUILD, 'core.sym')):
            p = line.split()
            if len(p) >= 2 and p[1].startswith('#'):
                sym[p[0]] = int(p[1][1:], 16)
        order = [sym[n] for n in ('FORK_PROFILES', 'FORK_PHYSICS', 'START_PROFILES', 'START_PHYSICS',
                                  'SHAPE_RECS', 'LOGIC_END')]
        if order != sorted(order) or order[-1] > 0x8000:
            raise ValueError(f'core.sym: the resident lists\' labels out of order: {order}')
        return order[4] - order[0] + 0x8000 - order[5], 'the build\'s core.sym'
    except (OSError, KeyError, ValueError):
        return RESIDENT_AS_BUILT, 'no build: as built on 2026-11-04'


def bend_factor(st, d, length=STAGE_LEN):
    """The most a loop's distance grows from d to length: (R + EDGE) / R on the
    x-200 edge of the tightest bend still on there (1 on the straight)."""
    return max([1.0] + [(r + EDGE) / r for i, (dd, w, r, _) in enumerate(st.drives[:-1])
                        if w and dd < length and st.drives[i + 1][0] > d])


def worst_reads(st, recs, length=STAGE_LEN):
    """A list's records read in turn (each when the one before is done, one a
    loop), at the worst over every speed: recs (distance, steps) -> per
    record (distance, read by, done by). A record is read a loop late at
    most (u: top speed on the bends' x-200 edge), its steps one a loop at most
    (n u) and one each 2 units as written (2n + 1 below 2 units a loop:
    cv_seq_step, gs_step, v_profile_dist from the record's distance)."""
    out, done = [], -1.0
    for d, n in recs:
        u = TOP * bend_factor(st, d, length)
        take = max(d, done) + u
        done = take + (max(n * u, 2 * n + 1) if n else 0)
        out.append((d, take, done))
    return out


def seq_late(cs, st, at, length=STAGE_LEN):
    """The picture sequences that may still run at length (any speed): their messages."""
    recs = [(d, len(cs.seq_by((b & 0x7F) // 2)[3]), n) for d, b, n in st.views[:-1]
            if d < length and cs.seq_by((b & 0x7F) // 2)]
    return [f'{at(n)}: "see" at {d}: its {steps} steps (its profiles but the first, and #FF) done by '
            f'{done:.1f} at the worst (taken a loop late at top speed on the bends\' x-200 edge, a step a '
            f'loop; or 2 units a step slowly)'
            for (d, steps, n), (_, _, done) in zip(recs, worst_reads(st, [r[:2] for r in recs], length))
            if done >= length]


def lead_late(cs, st, slow, at):
    """Our vocabulary's bends (`bend` lines) whose picture isn't `lead`
    before its drive as written (slow: the play at 2 units a loop, a step
    each 2 units): one that starts before the bend before it drives (drawn
    as if the car were in that bend already), or one held back by the
    sequence before it (a record waits for it to end): their messages."""
    taken = {st.views[vi][2]: d for vi, d, _ in slow.takes}
    out = []
    for n, start, d, before in st.leads:
        if before is not None and start < before:
            out.append(f'{at(n)}: bend at {d}: its picture starts at {start} ({d - start} before it), before '
                       f'the bend before it drives (at {before}): drawn as if the car were in that bend')
        elif taken.get(n, start) > start + 2:
            out.append(f'{at(n)}: bend at {d}: its picture (at {start}) held back to {taken[n]} by the sequence '
                       f'before it (as written, a step each 2 units): {taken[n] - start} units late, '
                       f'{"after" if taken[n] > d else "before"} its drive')
    return out


def worst_plays(cs, k, length=STAGE_LEN):
    """The plays at their worst for what must be done by the fork: top
    speed on the x-200 edge of every bend, the first loop at PHASES points."""
    out = []
    for i in range(PHASES):
        p_ = Play(cs, k, TOP, length=length, bend=True, phase=TOP * i / PHASES)
        p_.label = f'at top speed on the bends\' x-200 edge, phase {i}/{PHASES}'
        out.append(p_)
    return out


def check_set(cs, img, rom, plus, fz, build=None):
    """The engine's limits (errors) and the play's findings (warnings);
    plus: make's TIME_PLUS (added to the times); rom: the image's layouts
    (bank 3: the set's as setimage.py puts them); fz: the graphic sets and
    their jobs, frozen.py gfx's (setimage.py's; required); build: the
    set's own build's native/ (base 1's room by its core.sym:
    resident_room)."""
    rep = Report()
    pic = cs.pictures
    if pic is not None and pic.lead != pic.s_from:
        rep.warn(f'{where(cs.path, pic.lines.get("lead", pic.lines.get("from", 0)))}: pictures: lead {pic.lead}, '
                 f'from {pic.s_from:g}: a bend\'s picture starts `lead` before its drive and shows its change '
                 f'`from` ahead at its first profile: drawn {abs(pic.s_from - pic.lead):g} units '
                 f'{"beyond" if pic.s_from > pic.lead else "short of"} its drive (the same, or the picture runs '
                 f'off the physics)')
    fam, fam_stages = families()
    first_of = {v: k for k, v in fam.items()}
    jobs = set_jobs(fz)
    frames = (word(rom, banked(3, 0x8000)) - 0x8000) // 2       # (the frames' pointers, then the layouts)
    top_row = [sh.rows for sh in cs.road.shapes] if cs.road else \
        [rom[SHAPES + 16 * i] for i in range(22)]               # (v_shape_rows: the set's road's)
    if cs.road:                                 # (its errors; its consistency's warnings roadc.py check's)
        rep.road = roadc.check(cs.road)
        rep.errors += [f'the road: {e}' for e in rep.road.errors]
    for n_, name, pairs, n in [h[:4] for h in cs.hills]:
        for sh, hz in pairs:
            hp = hz + top_row[sh] - 12
            if not HORIZON_RANGE[0] <= hp <= HORIZON_RANGE[1]:
                rep.error(f'{where(cs.path, n)}: hill {name}\'s {sh}/{hz}: the horizon {hz} with shape {sh} '
                          f'(its top row {top_row[sh]}) hides {hp} rows; {HORIZON_RANGE[0]}-{HORIZON_RANGE[1]} '
                          f'(cv_bg_scroll: all of them below 0; {12 - top_row[sh]}-'
                          f'{14 - top_row[sh]} with this shape)')
    for k, st in enumerate(cs.stages + [cs.fork]):
        fork = k == STAGE_N
        name = 'the fork' if fork else f'stage {st.name}'
        at = lambda n: where(st.path or cs.path, n)
        errs, warns = [], []                    # (each once: the plays at two speeds)
        error = lambda m: m in errs or errs.append(m)
        warn = lambda m: m in warns or warns.append(m)
        # the lists' ends
        if not st.views or st.views[-1][1] != 0xFF or any(b == 0xFF for _, b, _ in st.views[:-1]):
            error(f'{name}: the picture\'s list ends with one "see end", last')
        elif st.views[-1][0] < STAGE_LEN:
            error(f'{at(st.views[-1][2])}: "see end" at {st.views[-1][0]}: before {STAGE_LEN} it starts '
                  f'stage 1\'s lists again (cv_step)')
        if not st.drives or st.drives[-1][1] != 0xFF or any(w == 0xFF for _, w, _, _ in st.drives[:-1]):
            error(f'{name}: the drive\'s list ends with one "drive end", last')
        else:
            if st.drives[-1][0] < STAGE_LEN or st.drives[-1][2] != 0:
                error(f'{at(st.drives[-1][3])}: "drive end" at {STAGE_LEN} or later')
            if len(st.drives) < 2 or st.drives[-2][1] != 0:
                error(f'{name}: the last drive before its end is straight (the horizon comes home '
                      f'before the fork, st_scroll_back)')
        for d, b, n in st.views[:-1]:
            if b & 1 or cs.seq_by((b & 0x7F) // 2) is None:
                error(f'{at(n)}: picture byte {b:02X}: no such sequence')
            if d >= STAGE_LEN:
                error(f'{at(n)}: see at {d}: past the fork ({STAGE_LEN})')
        for d, w, r, n in st.drives[:-1]:
            if w not in (0, 1, 2):
                error(f'{at(n)}: way {w:02X}: 0 straight, 1 right, 2 left')
            elif w and r < 8:
                error(f'{at(n)}: radius {r}: at least 8 (the push divides by it; the inside edge, '
                      f'x/32 up to ~6, takes it off)')
            elif w and r < 39:
                warn(f'{at(n)}: radius {r}: tighter than 39 (the inside edge '
                     f'loses its progress)')
            if d >= STAGE_LEN:
                error(f'{at(n)}: drive at {d}: past the fork ({STAGE_LEN})')
        if fork:
            # the fork section: its picture done by the gate (the next stage's lists: sg_gate)
            late = seq_late(cs, st, at, FORK_END) + [
                f'the fork: {pl.label}' for pl in [Play(cs, k, v, length=FORK_END) for v in (TOP, 2.0, 1.0)] +
                worst_plays(cs, k, FORK_END) if pl.seq_open]
            if late:
                error(f'a picture sequence still running at {FORK_END} (the gate; {late[0]}): the next '
                      f'stage\'s reset leaves it (v_profile_seq), the picture frozen')
            for d, n in [(d, n) for d, _, n in st.views[:-1]] + [(d, n) for d, _, _, n in st.drives[:-1]]:
                if d >= FORK_END:
                    warn(f'{at(n)}: the fork\'s record at {d}: never reached (the next stage from ~436)')
            for m in lead_late(cs, st, Play(cs, k, 2.0, length=FORK_END), at):
                warn(m)
            rep.errors += errs
            rep.warnings += warns
            continue
        # header
        for row in range(3):
            if st.time[row] + plus > 99:
                error(f'{at(st.lines["time"])}: stage {st.name}\'s time {st.time[row]} at difficulty {row}: '
                      f'with make\'s TIME_PLUS {plus}, {st.time[row] + plus}: 99 at most')
            if k == 0 and st.time[row] + plus == 0:
                error(f'{at(st.lines["time"])}: stage 1\'s time 0 at difficulty {row} (and TIME_PLUS 0): '
                      f'the race over at its start')
        # shapes
        for d, q, r, n in st.shapes:
            if d >= STAGE_LEN:
                error(f'{at(n)}: shape at {d}: past the fork ({STAGE_LEN})')
            if q == 0 and r >= SETS:
                error(f'{at(n)}: graphic set {r}: there are {SETS}')
            if q and cs.hill_by(q) is None:
                error(f'{at(n)}: hill {q}: no such hill')
        # objects
        zones = 0
        for d, t, p, n in st.objects:
            if d >= STAGE_LEN:
                error(f'{at(n)}: object at {d}: past the fork ({STAGE_LEN})')
            if t not in (7, 8, 9, 10, ARCH_ZONE, ARCH):
                error(f'{at(n)}: type {t}: not a course\'s (signs 7 8, scenery 9 10, arches 28 29)')
            if t == ARCH_ZONE:
                zones += 1
            if t == ARCH and zones % 2 == 0:
                error(f'{at(n)}: an arch outside an arch zone ("arches" before and after)')
            if t in TYPES['scenery'] and p == FORK_SIGN and k >= FORKS:
                error(f'{at(n)}: the fork\'s sign on a goal\'s stage')
            if t in TYPES['scenery'] and p + 5 >= frames:
                error(f'{at(n)}: layout ${p:02X} at {d}: its sizes to ${p + 5:02X}, past the {frames} frames '
                      f'(bank 3\'s pointers: a garbage layout)')
            elif t in TYPES['scenery'] and p != FORK_SIGN:
                f = first_of.get(p)
                if f is None:
                    warn(f'{at(n)}: layout ${p:02X} at {d}: no family\'s first (shown with the tiles '
                         f'that happen to be in)')
                elif k not in fam_stages[f]:
                    error(f'{at(n)}: {f} is not stage {st.name}\'s (scenery.py: '
                          f'{", ".join(NAMES[j] for j in fam_stages[f])})')
            if t in TYPES['sign'] and not (p >= SIGN0 and (p - SIGN0) % SIGN_STEP == 0 and
                                           (p - SIGN0) // SIGN_STEP < SIGN_KINDS):
                error(f'{at(n)}: sign layout ${p:02X}: kinds 0-3 ($2E $34 $3A $40)')
        if zones % 2:
            error(f'stage {st.name}: {zones} "arches": a zone opens and closes')
        if k < FORKS and not any(t in TYPES['scenery'] and p == FORK_SIGN for _, t, p, _ in st.objects):
            warn(f'stage {st.name}: no fork\'s sign')
        starts = [d for d, _, _ in st.views[:-1]] + [d for d, w, _, _ in st.drives[:-1] if w] + \
            [d for d, q, _, _ in st.shapes if q]
        if k == 0 and 0 in starts:
            error(f'stage {st.name}: a bend or hill at 0: the start line\'s picture is the '
                  f'countdown on a flat straight road')
        firsts = [d for d, w, _, _ in st.drives[:-1] if w] + [d for d, t, _, _ in st.objects if t in TYPES['sign']]
        if firsts and min(firsts) < LAP_BOARD:
            warn(f'stage {st.name}: a bend or sign at {min(firsts)}: the lap\'s time (the banner, '
                 f'lap_shown) shows until the first; give it {LAP_BOARD} units')
        # the plays, at top speed and as written (2 units a loop)
        plays = [(Play(cs, k, TOP), 'at top speed'), (Play(cs, k, 2.0), 'at 2 units a loop')]
        worsts = [(p_, p_.label) for p_ in worst_plays(cs, k)]
        for pl, label in plays + worsts:
            if pl.shape in WIDE:
                error(f'stage {st.name}: {label} six lanes at the fork (shape {pl.shape}): the flat road four '
                      f'at once under the car, and the width\'s offset (v_shape_delta) left for the next stage\'s '
                      f'first shape (gs_flat_road): "hill narrow" before')
            elif pl.cut and (pl, label) in plays:
                warn(f'stage {st.name}: {label} the fork cuts a hill (shape {pl.cut[0]}, horizon '
                     f'{pl.cut[1]}): the road flat at once')
            if pl.unspawned and (pl, label) in plays:
                warn(f'stage {st.name}: {label} {pl.unspawned} objects not out by the fork')
        pl, slow = plays[0][0], plays[1][0]
        for m in lead_late(cs, st, slow, at):
            warn(m)
        # the picture done by 1948 at every speed: as written (a record taken at its distance at
        # a crawl, its #FF read 2 units a profile on), and the plays (the worst: top speed, the
        # x-200 edge of the bends, the loop's phase)
        open_at = seq_late(cs, st, at)
        open_at += [f'stage {st.name}: {p_.label}' for p_, _ in plays + worsts if p_.seq_open]
        if open_at:
            say = (f'a picture sequence still running at {STAGE_LEN} ({open_at[0]}): the fork\'s reset '
                   f'leaves it (v_profile_seq: stage_step), the picture frozen ')
            if k < FORKS:
                error(say + 'through the fork and the next stage')
            else:
                warn(say + 'on the goal\'s approach')
        for vi, d, jump in pl.takes:
            if jump > JUMP:
                warn(f'{at(st.views[vi][2])}: the picture jumps {jump} pixels at the horizon '
                     f'(from what the sequence before left)')
        late, prev, high = [], -1, -1
        for oi, _, pd in pl.spawns:
            d, n = st.objects[oi][0], st.objects[oi][3]
            if d < prev:
                warn(f'{at(n)}: the object at {d} after one at {prev}: out at once after it')
            elif d >= high:
                late.append((pd - d, oi))
            prev, high = d, max(high, d)
        worst = max(late, default=(0, 0))
        if worst[0] > LATE:
            n = sum(1 for x, _ in late if x > LATE)
            warn(f'stage {st.name}: at top speed {n} objects out more than {LATE} units late, the worst '
                 f'{worst[0]} (at {st.objects[worst[1]][0]}): the 6 slots, one a loop')
        # the picture bends the drive's way (as written: 2 units a loop)
        for i, (d, w, r, n) in enumerate(st.drives[:-1]):
            if w in (1, 2):
                want = -1 if w == 2 else 1
                vals = [lp[3] * want for lp in slow.loops if d <= lp[0] < st.drives[i + 1][0]]
                other = sum(1 for x in vals if x < -10)
                if vals and other > len(vals) * WRONG_WAY:
                    warn(f'{at(n)}: drive {"LR"[w == 1]} at {d}: the picture bends the other way for '
                         f'{100 * other // len(vals)}% of it')
        tiles_wrong = set()
        for p_, label in plays + worsts:
            # arches on the flat (arches.py's feet), over their life
            for oi, loop, sd in (p_.spawns if (p_, label) in plays else []):
                d, t, p, n = st.objects[oi]
                if t == ARCH:
                    hills = [lp[1] for lp in p_.loops[loop:loop + life(p_.v)] if lp[1] not in (0,) + WIDE]
                    if hills:
                        warn(f'{at(n)}: the arch at {d} is out on a hill (shape {hills[0]}): its feet are '
                             f'the flat road\'s')
            # signs: one kind's tiles at a time
            alive = []
            for oi, loop, _ in (p_.spawns if (p_, label) in plays else []):
                d, t, p, n = st.objects[oi]
                alive = [(e, kind) for e, kind in alive if e > loop]
                if t in TYPES['sign']:
                    kind = (p - SIGN0) // SIGN_STEP
                    other = [kd for _, kd in alive if kd != kind]
                    if other and p_ is pl:
                        warn(f'{at(n)}: sign {kind} at {d} while sign {other[0]}\'s are out (their tiles '
                             f'change)')
                    alive.append((loop + life(p_.v), kind))
            # the tiles the stage's sets have in (VRAM: a set's jobs over what they overlap; set 17's
            # sign over every family's)
            loaded = set_load({}, jobs[k + 2])
            last = f'set {k + 2} (the stage\'s)'
            out = []                            # (the loop it leaves, what, record index)
            # (a loop's spawn, the previous loop's job #12, before its set: gs_step)
            events = sorted([(lp, 1, si, d) for si, d, lp in p_.sets] +
                            [(lp, 0, oi, sd) for oi, lp, sd in p_.spawns])
            for lp, kind, i, d in events:
                out = [o for o in out if o[0] > lp]
                if kind == 1:
                    r = st.shapes[i][2]
                    if r < len(jobs) and jobs[r]:
                        for _, what, oi in out:     # (its tiles overwritten under it)
                            od, t, p, n = st.objects[oi]
                            if what in loaded and (n, what) not in tiles_wrong and \
                                    any(not (hi <= loaded[what][0] or lo >= loaded[what][1]) and w != what
                                        for lo, hi, w in jobs[r]):
                                error(f'{at(n)}: {what} at {od} still out ({label}) when set {r} loads at '
                                      f'{d}: drawn with its tiles (an object lives 20 units)')
                                tiles_wrong.add((n, what))
                        loaded = set_load(loaded, jobs[r])
                        last = f'set {r} at {d}'
                    continue
                od, t, p, n = st.objects[i]
                if t in TYPES['scenery'] and (p == FORK_SIGN or p in first_of):
                    out.append((lp + life(p_.v), 'fork' if p == FORK_SIGN else first_of[p], i))
                have = ', '.join(sorted(w for w in loaded if w != 'fork')) or 'no family'
                what = 'fork' if p == FORK_SIGN else first_of.get(p)
                if t not in TYPES['scenery'] or what is None or (n, what) in tiles_wrong:
                    continue
                if p == FORK_SIGN and 'fork' not in loaded:
                    error(f'{at(n)}: the fork\'s sign at {od} comes out ({label}) before set 17\'s tiles are in '
                          f'(the sprite tiles\' last load: {last}): drawn with others\' tiles')
                elif p != FORK_SIGN and what not in loaded:
                    error(f'{at(n)}: {what} at {od} comes out ({label}) while the sets have {have} in (the '
                          f'sprite tiles\' last load: {last}): drawn with others\' tiles')
                else:
                    continue
                tiles_wrong.add((n, what))      # (a line's first only)
        # the same at the worst over every speed: a set read up to a loop late at top speed on the
        # bends' x-200 edge, after the hills before it (a step a loop at most); an object out from its
        # distance for 20 units (ceil(20 / v) loops, (20 + v) x the bend's factor at most)
        recs = []
        for d, q, r, n in st.shapes:
            h = cs.hill_by(q) if q else None
            recs.append((d, (len(h[2]) - 1) * (r + 1) if h and len(h[2]) > 1 else 0))
        loaded = set_load({}, jobs[k + 2])
        for (d, q, r, sn), (_, read, _) in zip(st.shapes, worst_reads(st, recs)):
            if q or d >= STAGE_LEN or r >= len(jobs) or not jobs[r]:
                continue
            after = set_load(loaded, jobs[r])
            for od, t, p, n in st.objects:
                what = 'fork' if p == FORK_SIGN else first_of.get(p)
                if t not in TYPES['scenery'] or what is None or (n, what) in tiles_wrong or od > read:
                    continue
                thing = 'the fork\'s sign' if what == 'fork' else what
                if what not in loaded and what in after and od >= d:
                    error(f'{at(n)}: {thing} at {od} comes out (at the worst) before set {r}\'s tiles are in: '
                          f'set {r} at {d} read as late as {read:.1f} (a loop late at top speed on the bends\' '
                          f'x-200 edge, after the hills before it): drawn with others\' tiles')
                elif what in loaded and od + (20 + TOP) * bend_factor(st, od) > d and \
                        any(not (hi <= loaded[what][0] or lo >= loaded[what][1]) and w != what
                            for lo, hi, w in jobs[r]):
                    error(f'{at(n)}: {thing} at {od} still out (at the worst: 20 units from its distance, '
                          f'{(20 + TOP) * bend_factor(st, od):.1f} at top speed on the bends\' x-200 edge) '
                          f'when set {r} loads at {d}-{read:.1f}: drawn with its tiles')
                else:
                    continue
                tiles_wrong.add((n, what))
            loaded = after
        rep.errors += errs
        rep.warnings += warns
    # room
    blocks = stage_sizes(img)
    for k, st in enumerate(cs.stages):
        if blocks[k] > STAGE_AREA:
            rep.error(f'stage {st.name}: its lists take {blocks[k]} bytes, past base 1\'s stage area '
                      f'({STAGE_AREA})')
    sizes = sorted(blocks, reverse=True)
    free = [DISC_SECTORS] * DISC_TRACKS
    for size in sizes:
        n = -(-size // 512)
        t = next((t for t, left in enumerate(free) if left >= n), None)
        if t is None:
            rep.error(f'the disc: the stages\' lists don\'t fit tracks 12-15 ({DISC_TRACKS} x {DISC_SECTORS} '
                      f'sectors, a stage\'s within a track)')
            break
        free[t] -= n
    resident = sum(len(img.lists[(k, kind)][1]) for k in (0, 15) for kind in (0, 1))
    room, source = resident_room(build) if build else resident_room()
    if resident > room:
        rep.error(f'base 1: stage 1\'s and the fork\'s pictures and drives take {resident} bytes, '
                  f'{resident - room} more than it has ({room}: {source})')
    # fades: each ends on its destination's colours
    for k, b, steps, n in cs.fades:
        dest = (k + LEVEL[k] + 1 + b) & 15
        if steps[-1] != cs.stages[dest].colours:
            rep.error(f'{where(cs.path, n)}: fade {cs.stages[k].name} {"LR"[b]} ends on '
                      f'{" ".join(f"{c:02X}" for c in steps[-1])}, not {cs.stages[dest].name}\'s colours')
    ink_checks(cs, img, rom, rep)
    # sequences: the way as stored
    for n_, name, way, profs, n in cs.seqs:
        if all(p < len(cs.profiles) for p in profs) and natural(cs, profs) != way:
            rep.warn(f'{where(cs.path, n)}: sequence {name} is written {way}, its profiles bend '
                     f'{natural(cs, profs)}')
    rep.sizes = sizes
    rep.disc_sectors = sum(-(-s // 512) for s in sizes)
    rep.resident, rep.resident_room = resident, room
    return rep


def art_inks(k):
    """The inks stage k's horizon is drawn with (tools/native/skyline.py:
    its pens 7-15's)."""
    import convert
    import skyline
    p = skyline.panorama(k)
    return {convert.INKS[q] for row in p.px for q in row if q}


def ink_checks(cs, img, rom, rep):
    """Stages given as CPC inks (and their generated fades): the native
    shows them in those inks (tools/road/tables.py stage_inks on this ROM:
    the sky, the road lit and dark; core.asm stage_inks), the lit marks
    white or none (the native's two: the lit road's ink, or bright white);
    a sky not an ink its horizon is drawn with (warned of)."""
    names = coursevocab.INK_NAMES
    staged = [(k, st) for k, st in enumerate(cs.stages) if st.inks is not None]
    if not staged and not cs.fade_inks:
        return
    table = coursevocab.native_inks(bytes(img.apply(rom)))

    def shown(what, inks, colours64, at):
        for i, label in ((0, 'sky'), (2, 'road lit'), (3, 'road dark')):
            if table[colours64[i]] != inks[i]:
                rep.error(f'{at}: {what}\'s {label} {names[inks[i]]} (colour ${colours64[i]:02X}) shown '
                          f'{names[table[colours64[i]]]} by the native (tools/road/tables.py stage_inks: a sky in '
                          f'a sprite\'s ink moves to one near it, a road\'s lit and dark never one)')
        if inks[4] not in (coursevocab.BRIGHT_WHITE, inks[2]):
            rep.error(f'{at}: {what}\'s lit marks {names[inks[4]]}: the native\'s are bright-white or none '
                      f'(the lit road\'s ink: {names[inks[2]]})')
    for k, st in staged:
        at = where(st.path, st.lines['colours'])
        shown(f'stage {st.name}', st.inks, st.colours, at)
        art = art_inks(k)
        if st.inks[0] in art:
            rep.warn(f'{at}: stage {st.name}\'s sky {names[st.inks[0]]}: its horizon is drawn with it too '
                     f'(tools/native/skyline.py)')
    for (k, b), steps in cs.fade_inks.items():
        n = next(f[3] for f in cs.fades if f[:2] == (k, b))
        for j, inks in enumerate(steps):
            shown(f'fade {cs.stages[k].name} {"LR"[b]} step {j + 1}', inks,
                  [coursevocab.palette_of(i) for i in inks], where(cs.path, n))


def stage_sizes(img):
    """Each stage's block as course.py reads it: its lists, each to its
    terminator."""
    return [sum(len(img.lists[(k, kind)][1]) for kind in range(4)) for k in range(STAGE_N)]


def summary(cs, img, rep):
    out = ['stage  pictures drives shapes objects (records)  total  sectors']
    blocks = stage_sizes(img)
    for k, st in enumerate(cs.stages):
        s = [len(img.lists[(k, kind)][1]) for kind in range(4)]
        total = blocks[k]
        out.append(f'{st.name:5s} {s[0]:8d} {s[1]:6d} {s[3]:6d} {s[2]:7d} ({len(st.objects):3d}) '
                   f'{total:7d} {-(-total // 512):6d}')
    out.append(f'fork  {len(img.lists[(15, 0)][1]):8d} {len(img.lists[(15, 1)][1]):6d}')
    out.append(f'bank 3: {img.bank3_used} of {LISTS_END - LISTS} bytes ({LISTS_END - LISTS - img.bank3_used} '
               f'left); the disc {rep.disc_sectors} of {DISC_TRACKS * DISC_SECTORS} sectors; the largest '
               f'stage {max(rep.sizes)} of {STAGE_AREA}; base 1\'s resident lists {rep.resident} of '
               f'{rep.resident_room}')
    out.append(f'bank 5: profiles and fades {img.bank5_low} of {SEQ_TABLE - 0x8000}, the sequences\' table '
               f'and sequences {img.bank5_high} of {0xC000 - SEQ_TABLE}; the hills {img.hills_used} of '
               f'{HILLS_END - HILLS_AT}')
    if rep.road:
        out += [line + f'; its consistency roadc.py check\'s ({len(rep.road.warnings)} warnings)'
                for line in roadc.summary(cs.road, rep.road)]
    return out


# --- the plans -----------------------------------------------------------------------------
def plan(cs, out_png):
    """Each stage from above: the heading turned 1/R a unit (drive L
    counter-clockwise), the push's radius coloured; its horizon offset
    under it (the hills at 2 units a step: as the course is written)."""
    from PIL import Image as PImage, ImageDraw
    cols, cw, chh = 4, 330, 360
    panels = list(range(STAGE_N)) + [STAGE_N]
    rows = -(-len(panels) // cols)
    W, H = cols * cw, rows * chh + 40
    img = PImage.new('RGB', (W, H), (245, 240, 225))
    dr = ImageDraw.Draw(img)
    dr.text((10, 8), f'{cs.name}: each stage from above (the start a blue dot, the fork an arrow), '
            'radius green >= 120, amber 70-119, red < 70, straight grey; under it the horizon '
            'offset (4 level: up the road rises ahead)', fill=(0, 0, 0))
    for slot, k in enumerate(panels):
        ox, oy = (slot % cols) * cw, (slot // cols) * chh + 30
        if k < STAGE_N:
            pl = Play(cs, k, 1.0)
            ways = [(lp[4], lp[5]) for lp in pl.loops]
            hz = [lp[2] for lp in pl.loops]
            title = f'{cs.stages[k].name} ({k})'
        else:
            pl = Play(cs, k, 1.0, length=436)
            ways = [(lp[4], lp[5]) for lp in pl.loops]
            hz = None
            title = 'the fork: its left and right'
        tracks = [ways] if k < STAGE_N else [ways, [((3 - w) % 3 if w else 0, r) for w, r in ways]]
        allpts = []
        for ws in tracks:
            x = y = 0.0
            hd = -math.pi / 2
            pts = [(0.0, 0.0, 0, 0)]
            for w, r in ws:
                if w == 2:
                    hd -= 1 / r
                elif w == 1:
                    hd += 1 / r
                x += math.cos(hd)
                y += math.sin(hd)
                pts.append((x, y, w, r))
            allpts.append(pts)
        xs = [p[0] for pts in allpts for p in pts]
        ys = [p[1] for pts in allpts for p in pts]
        span = max(max(xs) - min(xs), max(ys) - min(ys), 1)
        sc = 250 / span
        mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
        cx, cy = ox + cw // 2, oy + 150
        P = lambda p: (cx + (p[0] - mx) * sc, cy + (p[1] - my) * sc)
        for pts in allpts:
            for a, b in zip(pts, pts[1:]):
                w, r = b[2], b[3]
                col = (90, 90, 90) if not w else (40, 150, 60) if r >= 120 else \
                    (225, 150, 20) if r >= 70 else (205, 30, 30)
                dr.line([P(a), P(b)], fill=col, width=3)
            e, f = pts[-2], pts[-1]
            ang = math.atan2(f[1] - e[1], f[0] - e[0])
            tip = P(f)
            dr.polygon([tip, (tip[0] - 9 * math.cos(ang - 0.45), tip[1] - 9 * math.sin(ang - 0.45)),
                        (tip[0] - 9 * math.cos(ang + 0.45), tip[1] - 9 * math.sin(ang + 0.45))],
                       fill=(0, 0, 0))
        s0 = P(allpts[0][0])
        dr.ellipse([s0[0] - 5, s0[1] - 5, s0[0] + 5, s0[1] + 5], fill=(0, 0, 200))
        turn = sum(1 / r for w, r in tracks[0] if w) * 180 / math.pi
        rs = [r for w, r in tracks[0] if w]
        dr.text((ox + 8, oy), f'{title}  turns {turn:.0f} deg, R {min(rs, default=0)}-{max(rs, default=0)}',
                fill=(0, 0, 0))
        if hz:
            st = cs.stages[k]
            dr.text((ox + 8, oy + 12), f'time {st.time[1]} s, traffic {st.traffic[1]:02X} (difficulty 1)',
                    fill=(60, 60, 60))
            by, x0, wd = oy + 305, ox + 25, cw - 50
            X = lambda u: x0 + u * wd / STAGE_LEN
            dr.line([(x0, by), (x0 + wd, by)], fill=(0, 0, 0))
            for u in range(0, len(hz), 2):
                h = hz[u]
                if h != 4:
                    dr.line([(X(u), by), (X(u), by - (h - 4) * 4)], fill=(120, 90, 60))
                if pl.loops[u][1] >= 19:            # (the widening: shapes 19-21)
                    dr.line([(X(u), by + 3), (X(u), by + 6)], fill=(60, 90, 200))
            zone = None                             # (the arch zones)
            for d, t, _, _ in st.objects:
                if t == ARCH_ZONE:
                    if zone is None:
                        zone = d
                    else:
                        dr.rectangle([X(zone), by + 8, X(d), by + 11], fill=(150, 60, 160))
                        zone = None
            dr.text((x0, by + 16), 'hills; blue 6 lanes; purple arches', fill=(110, 110, 110))
    img.save(out_png)


# --- the command line ------------------------------------------------------------------------
def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    cmd = argv[0]
    try:
        if cmd == 'decompile' and len(argv) == 3:
            cs = decompile(load_image(argv[1]))
            write_set(cs, argv[2])
            print(f'{argv[2]}: {STAGE_N} stages, the fork, {len(cs.seqs)} sequences of {len(cs.profiles)} '
                  f'profiles, {len(cs.hills)} hills, {len(cs.fades)} fades')
        elif cmd == 'check' and len(argv) in (2, 4):
            opts = dict(zip(argv[2::2], argv[3::2]))
            if set(opts) - {'--plus'}:
                raise SystemExit(__doc__)
            import frozen
            import layouts
            cs = read_set(argv[1])
            img = compile_set(cs)
            base = bytearray(ROM_SIZE)          # (as setimage.py checks a set: its layouts, the jobs frozen)
            base[layouts.B3:layouts.B3 + layouts.SIZE] = layouts.bank3(argv[1])
            rep = check_set(cs, img, bytes(base), int(opts.get('--plus', 10)), frozen.gfx())
            print('\n'.join(summary(cs, img, rep)))
            for w in rep.warnings:
                print(f'warning: {w}')
            for e in rep.errors:
                print(f'error: {e}')
            print(f'{argv[1]}: {len(rep.errors)} errors, {len(rep.warnings)} warnings')
            return 1 if rep.errors else 0
        elif cmd == 'plan' and len(argv) == 3:
            cs = read_set(argv[1])
            compile_set(cs)
            plan(cs, argv[2])
            print(f'{argv[2]}: {cs.name}\'s plans')
        else:
            raise SystemExit(__doc__)
    except CourseError as e:
        print(f'coursec.py: {e}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
