#!/usr/bin/env python3
"""The road as text (tools/native/courses/COURSES.md, "The road"): a course
set's road (set.course's `road FILE`) is its 22 shapes, each its rows, its
scroll lines, the car's pitch, its widening, its
depth table and its lines as runs of pens, and the off-road classes;
compiled into the road data of the set's image (REGIONS: coursec.py puts
them with the courses) and into road.bin, the native's pictures of the
shapes (tools/road/build.py's encoder: make's build/road/road.bin), so
that the logic and the native's pictures drive the same road.

  bin ROAD OUT.bin             road.bin (make's; written only when its
                               bytes change)
  check ROAD                   the engine's limits (errors: exit 1) and the
                               road's own consistency (warnings: the
                               objects against the lines and against the
                               sprites' sizes, the bands, the scroll); the
                               room
  sheet ROAD OUT.png           the shapes as road.bin draws them, the depth
                               tables' points over them (a contact sheet)

ROAD: a road file, or a set's directory (its set.course's `road`; a set
that names none refused).

The ROM's regions the road owns (REGIONS; the rest is not touched): the
shape records shape_recs, the widenings shape_delta (to shape_seqs's word 0: the hill
sequences after it are the courses'), the depth tables (bank 2, $B680),
the off-road classes st_sand.

Usage: roadc.py decompile ROM ROAD.BIN OUT
       roadc.py bin ROAD OUT.bin
       roadc.py check ROAD
       roadc.py sheet ROAD OUT.png
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
import build  # noqa: E402
import sizes  # noqa: E402  (the set's traffic sizes: PERSPECTIVE's)


# --- the ROM's places --------------------------------------------------------------------
ROM_SIZE = 0x40000                  # (an image's size: ROM-shaped, as the set's image, setimage.py's)
RECORDS = 0x4A74                    # 22 x 16: copied to $C192-$C1A1 on a shape change (gs_shape_set)
DELTAS = 0x48CF                     # 22: the road's widening, v_shape_delta (gs_step; 20 and shape_seqs's word 0)
DEPTH = 2 * 0x4000 + 0xB680 - 0x8000    # bank 2: 22 x 48 x (line, 127 - scale) (pr_car4)
OFFROAD = 0x2A4A                    # 4 x (on the road, the shoulder): shapes 0-18, 19, 20, 21 (st_sand_class)
SHAPES = 22
DEPTHS = 48
REGIONS = (                         # (name, ROM offset, end)
    ('shape records shape_recs', RECORDS, RECORDS + 16 * SHAPES),
    ('widenings shape_delta', DELTAS, DELTAS + SHAPES),
    ('depth tables (bank 2)', DEPTH, DEPTH + 2 * DEPTHS * SHAPES),
    ('off-road classes st_sand', OFFROAD, OFFROAD + 8),
)

# --- the engine's frame ------------------------------------------------------------------
WIDE = (19, 20, 21)                 # the six lanes (cp #13): their other rows, their off-road classes
ROWS = (4, 12)                      # n: lines 192 - 8n on: the scroll's page (96 on), the logic's row
                                    # cache ($CD00 + 12 - n), road.asm's road_sky_i (2-34)
SCROLL = (48, 96)                   # L, even: the profile's step 96 / L (1-2 bytes a line), the page;
                                    # at least 8n (the scroll table's L lines from 192 - L: the road's
                                    # lines above it a stale scroll, course_out's and the masks')
PITCHES = 3                         # 0 the nose up, 1 level, 2 down: added to the steering frame
CAR = (191, 151)                    # depth 47: the player's line, and the traffic's collision's scale
                                    # (tc_touch) on shapes 0-18
# a shape's record's display bytes, read by nothing of the native's: its rows (+3/+4, $C195-$C196) and its
# name table's copy (+9/+10, $C19B-$C19C, $DA00 - 64n): 0

# --- the consistency (check's warnings: the road's own, the decompiled crests break them) ----
HALF = 0.85                         # the road's half width a scale (the flat road's: 128 at 151)
WIDTH_OFF = (6, 0.10)               # a depth's scale within 6, or 10%, of its line's half width's
PERSPECTIVE = (926.8, 4.5, 37.2)    # the decompiled flat road, scale by distance d (units): A / (d + B) - C
                                    # (its depth table within 4; the sprites' sizes by depth, tc_pics,
                                    # drawn for it); the six lanes' times their car's scale / 151; a
                                    # fit by hand, the one copy of tc_pics that wouldn't follow a set's
                                    # sizes.txt (roadvocab.py's perspective fitted to it): check
                                    # refuses a set whose traffic sizes aren't tc_pics's (refit it then)
SPRITES_OFF = (6, 0.10)             # a depth's scale within 6, or 10%, of the perspective's there
UNITS_A_DEPTH = 20 / 48             # depth n is 20 (48 - n) / 48 units ahead
CAMERA = 111                        # the camera's offset (pixels at line 191: the off-road edge)
SCROLL_OFF = 8                      # pixels the depths may stray from the scroll's spread with the
                                    # camera CAMERA off, more than they would with the best L
BANDS_AHEAD = (0, 1)                # a depth's band class this many on from the perspective's
CLASSES_A_DEPTH = 2.4 * UNITS_A_DEPTH   # (0 or 1); the bands: 2.4 phases a unit, so one class a depth

# --- the pens ----------------------------------------------------------------------------
SAND = build.SAND
PENS = {'sand': SAND}               # roadK the road of band class K, markK a lane's mark (white
for k in range(1, 7):               # while K is lit), edgeK an edge's mark (red while lit)
    PENS[f'road{k}'], PENS[f'mark{k}'], PENS[f'edge{k}'] = k, 0x10 + k, 0x18 + k
PEN_NAMES = {v: k for k, v in PENS.items()}

SHAPES_NAMED = (                    # the shapes' names (decompile's): what each shows
    ('flat', 'the flat road: three lanes, 4 pixels wider a line'),
    ('climb-a', 'the road climbing ahead, its far part steeper (2 pixels a line): the top 120'),
    ('climb-b', 'climbing more: the top 112'),
    ('climb-c', 'more: 104'),
    ('climb-d', 'the most: 96'),
    ('brow-a', 'a climb\'s brow, the road beyond it hidden: the top 120, 16 wide'),
    ('brow-b', 'higher: 112, 16 wide'),
    ('brow-c', 'nearer: 112, 32 wide'),
    ('over-a', 'over the top: the far road gone, the top 128, 64 wide'),
    ('over-b', '144, 96 wide'),
    ('over-c', '160, 128 wide'),
    ('drop', 'the road dropping away ahead: the top 144, 6 pixels wider a line'),
    ('hump-a', 'a low crest ahead: the top 136, 16 wide'),
    ('hump-b', '144, 32 wide'),
    ('hump-c', '152, 48 wide'),
    ('hump-d', '160, 64 wide'),
    ('beyond-a', 'the far road seen again beyond a dip (lines 152-159), hump-d below'),
    ('beyond-b', 'the far side of a dip: the far road from 144, the near road wide'),
    ('level', 'near flat, the far road narrower: the top 128, 2 wide'),
    ('six-a', 'the road widening to six lanes'),
    ('six-b', 'wider'),
    ('six-c', 'the six lanes'),
)


class RoadError(Exception):
    pass


def where(path, line):
    return f'{os.path.basename(path)}:{line}' if path else '?'


# --- the model -----------------------------------------------------------------------------
class Shape:
    def __init__(self, num, name='', line=0):
        self.num, self.name, self.line = num, name, line
        self.note = ''
        self.rows = self.scroll = self.pitch = self.delta = None
        self.offroad = None         # (on the road, the shoulder): the six lanes' own
        self.depth = []             # 48 x (line, scale): line 0 hidden (behind a crest), its scale None
        self.lines = []             # per pair from the top: its first line's 256 pens
        self.other = None           # the six lanes' other rows: the same
        self.at = {}                # keyword -> its line in the text

    @property
    def top(self):
        return 192 - 8 * self.rows

    def pairs(self):
        return list(range(self.top, 192, 2))

    def pens_at(self, line):
        """The pens of line's pair."""
        return self.lines[(line - self.top) // 2]

    def profile_step(self):
        """The curve profile's bytes a line (v_shape_profile_step: 1 + its byte / 256)."""
        return 1 + record(self)[13] / 256


class Road:
    def __init__(self, path=None):
        self.path = path
        self.name = ''
        self.offroad = None         # shapes 0-18's
        self.shapes = []
        self.at = {}

    def shape_by(self, key):
        for sh in self.shapes:
            if key in (str(sh.num), sh.name):
                return sh
        return None


# --- the compiled bytes ----------------------------------------------------------------------
def w16(v):
    return [v & 255, v >> 8]


def record(sh):
    """A shape's 16 bytes ($C192-$C1A1): the rows; the scroll lines; the
    line interrupt 191 - 8n (v_shape_line_irq: jobs.asm's); 0 0 (the
    display rows); the scroll table's first entry ($CB00 + 2 (191 - L) &
    $FF, the table a page by 2 (y - 1)); the masks' first row (the same at
    192 - 8n); 0 0 (the name table's copy, $DA00 - 64n); the scroll's
    step 65536 / L; the profile's, 256 (96 / L - 1) (at most $FF); the
    pitch."""
    n, sl = sh.rows, sh.scroll
    return bytes([n, sl, 191 - 8 * n, 0, 0] + w16(0xCB00 + (2 * (192 - sl - 1) & 0xFF)) +
                 w16(0xCB00 + (2 * (192 - 8 * n - 1) & 0xFF)) + [0, 0] + w16(65536 // sl) +
                 w16(min(0xFF, 256 * 96 // sl - 256)) + [sh.pitch])


def depth_bytes(sh):
    return bytes(b for line, s in sh.depth for b in ((0, 0) if not line else (line, (127 - s) & 0xFF)))


def regions(road):
    """[(name, ROM offset, bytes)] in REGIONS' order."""
    off = list(road.offroad) + [v for s in WIDE for v in road.shapes[s].offroad]
    data = (b''.join(record(sh) for sh in road.shapes), bytes(sh.delta for sh in road.shapes),
            b''.join(depth_bytes(sh) for sh in road.shapes), bytes(off))
    return [(name, a, d) for (name, a, _), d in zip(REGIONS, data)]


def apply(road, rom):
    """rom (256 KB, no header) with the road's regions."""
    rom = bytearray(rom)
    for _, a, data in regions(road):
        rom[a:a + len(data)] = data
    return bytes(rom)


def shape0(road):
    """Shape 0 for the courses' pictures (coursevocab.byte_depth): its
    depths' lines, the profile's first line (the scroll table's, 192 - L:
    scroll.asm's tb_build reads v_profile from there for L lines) and its
    bytes a line."""
    sh = road.shapes[0]
    return [ln for ln, _ in sh.depth], 192 - sh.scroll, sh.profile_step()


def road_bin(road):
    """road.bin (build.py's encoder) and its distinct lines; RoadError where
    the renderer can't take the lines."""
    try:
        return build.encode([(sh.top, sh.lines, sh.other) for sh in road.shapes])
    except build.Refused as e:
        m = re.match(r'shape (\d+)', str(e))           # (at its lines, or its other rows)
        sh = road.shapes[int(m.group(1))] if m and int(m.group(1)) < len(road.shapes) else None
        at = sh.at.get('other' if 'other row' in str(e) else 'lines', sh.line) if sh else 0
        raise RoadError(f'{where(road.path, at)}: {e}')


def room(data):
    """road.bin's bytes, and per shape what road_load expands it to (its
    runs and marks lists: road_buf's)."""
    out = []
    for s in range(SHAPES):
        table, n = (data[4 * s] | data[4 * s + 1] << 8) - build.BASE, data[4 * s + 3]
        offs = [(data[table + 2 * i] | data[table + 2 * i + 1] << 8) - build.BASE
                for i in range(n // 2 * (2 if s in WIDE else 1))]
        size = sum(build.expanded(data[o:]) for o in offs)
        size += sum(build.marks_list(data[o:]) for o in offs[:n // 2] if s not in WIDE or not data[o + 1] & 0x80)
        out.append(size)
    return len(data), out


# --- reading the text --------------------------------------------------------------------------
def tokens(text):
    """[(line number, [tokens])]: comments (# after a space or at the start) out."""
    out = []
    for n, line in enumerate(text.split('\n'), 1):
        line = re.split(r'(?:^|\s)#', line, maxsplit=1)[0]
        t = line.replace(':', ' : ').split()
        if t:
            out.append((n, t))
    return out


def num(tok, path, n, lo, hi, what):
    try:
        v = int(tok[1:], 16) if tok.startswith('$') else int(tok, 10)
    except ValueError:
        raise RoadError(f'{where(path, n)}: {tok!r} is not {what}')
    if not lo <= v <= hi:
        raise RoadError(f'{where(path, n)}: {what} {tok} is not in {lo}-{hi}')
    return v


def runs_line(toks, path, n):
    """PEN*W runs -> the line's 256 pens: the left half (widths summing to
    128, mirrored) or the whole line (256)."""
    pens = []
    for tok in toks:
        m = re.fullmatch(r'([a-z]+\d?)\*(\d+)', tok)
        if not m or m.group(1) not in PENS or not int(m.group(2)):
            raise RoadError(f'{where(path, n)}: {tok!r}: a run, PEN*WIDTH (the pens: sand, roadK, markK, edgeK, '
                            f'K 1-6)')
        pens += [PENS[m.group(1)]] * int(m.group(2))
    if len(pens) == 128:
        return pens + pens[::-1]
    if len(pens) != 256:
        raise RoadError(f'{where(path, n)}: the runs\' widths sum to {len(pens)}: 128 (the left half, '
                        f'mirrored) or 256 (the whole line)')
    return pens


def depth_entries(toks, path, n):
    out = []
    for tok in toks:
        m = re.fullmatch(r'(?:(-)|(\d+)/(\d+))(?:\*(\d+))?', tok)
        if not m:
            raise RoadError(f'{where(path, n)}: {tok!r}: a depth, LINE/SCALE or - (hidden), *K K times')
        if m.group(1):
            e = (0, None)
        else:
            line = num(m.group(2), path, n, 0, 191, 'a depth\'s line')
            if line < 2:
                raise RoadError(f'{where(path, n)}: line {line}: hidden (pr_car4 skips lines 0 and 1): write -')
            e = (line, num(m.group(3), path, n, 0, 255, 'a scale'))
        out += [e] * (int(m.group(4)) if m.group(4) else 1)
    return out


def line_entry(t, path, n):
    """`Y[-Y2] RUNS` or `Y[-Y2] = S[:Y']` -> (Y, Y2, pens or (S, Y'), n)."""
    m = re.fullmatch(r'(\d+)(?:-(\d+))?', t[0])
    y = int(m.group(1))
    y2 = int(m.group(2)) if m.group(2) else y
    if y2 < y or (y2 - y) % 2:
        raise RoadError(f'{where(path, n)}: lines {t[0]}: the pairs Y to Y2, Y2 after Y by twos')
    if t[1:2] == ['=']:
        if len(t) == 3:
            return y, y2, (t[2], None), n
        if len(t) == 5 and t[3] == ':':
            return y, y2, (t[2], num(t[4], path, n, 0, 191, 'a line')), n
        raise RoadError(f'{where(path, n)}: "{t[0]} = S" (shape S\'s lines there) or "{t[0]} = S:Y" (from its Y)')
    return y, y2, runs_line(t[1:], path, n), n


def resolve(road, sh, kind, entries, path):
    """A shape's `lines` (or `other`) entries -> its pens per pair (a
    reference to a shape written before it, or to this one's lines before)."""
    ys, out = sh.pairs(), []
    for y, y2, what, n in entries:
        if len(out) >= len(ys) or y != ys[len(out)]:
            want = f'line {ys[len(out)]} next' if len(out) < len(ys) else f'its {len(ys)} pairs done at 190'
            raise RoadError(f'{where(path, n)}: lines {y}: {want} (shape {sh.num}: the pairs from its top, '
                            f'{sh.top}, in order)')
        if y2 > 190:
            raise RoadError(f'{where(path, n)}: lines {y}-{y2}: past 190')
        for i in range((y2 - y) // 2 + 1):
            if isinstance(what, list):
                out.append(what)
                continue
            src = sh if what[0] in (str(sh.num), sh.name) else road.shape_by(what[0])
            if src is None:
                raise RoadError(f'{where(path, n)}: = {what[0]}: a shape written before it (or this one)')
            lines = out if src is sh else getattr(src, kind)
            yy = (y if what[1] is None else what[1]) + 2 * i
            k = (yy - src.top) // 2
            if lines is None or yy % 2 or not 0 <= k < len(lines):
                raise RoadError(f'{where(path, n)}: = {what[0]}: shape {src.num} has no line {yy}'
                                + (' in its other rows' if kind == 'other' else '')
                                + (' written before it' if src is sh else ''))
            out.append(lines[k])
    if len(out) != len(ys):
        raise RoadError(f'{where(path, sh.at.get(kind, sh.line))}: shape {sh.num}\'s {kind}: {len(out)} pairs, '
                        f'not its {len(ys)} (rows {sh.rows}: lines {sh.top}-191)')
    return out


def finish(road, sh, blocks, path):
    for k in ('rows', 'scroll', 'pitch', 'delta', 'depth', 'lines'):
        if k not in sh.at:
            raise RoadError(f'{where(path, sh.line)}: shape {sh.num}: no "{k}"')
    wide = sh.num in WIDE
    for k in ('other', 'offroad'):
        if (k in sh.at) != wide:
            raise RoadError(f'{where(path, sh.at.get(k, sh.line))}: shape {sh.num}: "{k}" ' +
                            ('is the six lanes\' (19-21), theirs alone' if not wide else
                             'missing (a six-lane shape\'s: the road beyond the window, and its classes)'))
    if len(sh.depth) != DEPTHS:
        raise RoadError(f'{where(path, sh.at["depth"])}: shape {sh.num}: {len(sh.depth)} depths, not {DEPTHS}')
    sh.lines = resolve(road, sh, 'lines', blocks['lines'], path)
    if wide:
        sh.other = resolve(road, sh, 'other', blocks['other'], path)


def read_road(path):
    """The road's text -> Road (structure and ranges checked; check() the rest)."""
    if not os.path.isfile(path):
        raise RoadError(f'{path}: no such file')
    road = Road(path)
    sh, block, blocks = None, None, None
    for n, t in tokens(open(path).read()):
        k = t[0]
        if block and re.fullmatch(r'\d+(?:-\d+)?', k):
            blocks[block].append(line_entry(t, path, n))
            continue
        block = None
        if k == 'road' and len(t) == 2 and sh is None:
            road.name = t[1]
        elif k == 'offroad' and len(t) == 3:
            pair = tuple(num(x, path, n, 0, 255, 'an off-road class\'s edge') for x in t[1:])
            if 'offroad' in (sh or road).at:
                raise RoadError(f'{where(path, n)}: "offroad" twice' + (f' (shape {sh.num})' if sh else ''))
            if sh is None:
                road.offroad, road.at['offroad'] = pair, n
            else:
                sh.offroad, sh.at['offroad'] = pair, n
        elif k == 'shape' and len(t) == 3:
            if sh is not None:
                finish(road, sh, blocks, path)
            num(t[1], path, n, len(road.shapes), len(road.shapes), 'the next shape\'s number')
            if road.shape_by(t[2]) or t[2].isdigit():
                raise RoadError(f'{where(path, n)}: shape {t[1]} {t[2]}: a name of its own (not a number)')
            sh = Shape(len(road.shapes), t[2], n)
            road.shapes.append(sh)
            blocks = {'lines': [], 'other': []}
        elif sh is None:
            raise RoadError(f'{where(path, n)}: {" ".join(t)!r}: not understood here (before the shapes: "road '
                            f'NAME", "offroad B C")')
        elif k in sh.at and k != 'depth':
            raise RoadError(f'{where(path, n)}: shape {sh.num}: "{k}" twice')
        elif k in ('lines', 'other') and len(t) == 1:
            block, sh.at[k] = k, n
        elif k == 'rows' and len(t) == 2:
            sh.rows, sh.at[k] = num(t[1], path, n, *ROWS, 'rows'), n
        elif k == 'scroll' and len(t) == 2:
            sh.scroll, sh.at[k] = num(t[1], path, n, *SCROLL, 'scroll lines'), n
            if sh.scroll % 2:
                raise RoadError(f'{where(path, n)}: scroll {sh.scroll}: even (the scroll table\'s lines go in pairs)')
        elif k == 'pitch' and len(t) == 2:
            sh.pitch, sh.at[k] = num(t[1], path, n, 0, PITCHES - 1, 'a pitch'), n
        elif k == 'delta' and len(t) == 2:
            sh.delta, sh.at[k] = num(t[1], path, n, 0, 255, 'a widening'), n
        elif k == 'depth' and len(t) >= 4 and t[2] == ':':
            num(t[1], path, n, len(sh.depth), len(sh.depth), 'the next depth')
            sh.depth += depth_entries(t[3:], path, n)
            sh.at.setdefault('depth', n)
        else:
            raise RoadError(f'{where(path, n)}: {" ".join(t)!r}: not understood here')
    if sh is not None:
        finish(road, sh, blocks, path)
    if len(road.shapes) != SHAPES:
        raise RoadError(f'{where(path, 0)}: {len(road.shapes)} shapes, not {SHAPES} (0-18, the six lanes 19-21)')
    if road.offroad is None:
        raise RoadError(f'{where(path, 0)}: no "offroad B C" (the shapes 0-18\'s) before the shapes')
    return road


def set_road(setdir):
    """A set's road file (set.course's `road FILE`, once; coursec.py's
    too), or None: it names none."""
    path = os.path.join(setdir, 'set.course')
    if not os.path.isfile(path):
        raise RoadError(f'{setdir}: no set.course')
    found = [(n, t[1]) for n, t in tokens(open(path).read()) if t[0] == 'road' and len(t) == 2]
    if len(found) > 1:
        raise RoadError(f'{where(path, found[1][0])}: "road" twice (the set\'s road is one file)')
    return os.path.join(setdir, found[0][1]) if found else None


def road_path(arg):
    """A road file, or a set's directory: its set.course's `road`; a set
    naming none refused (by coursec.py too)."""
    if not os.path.isdir(arg):
        return arg
    path = set_road(arg)
    if path is None:
        raise RoadError(f'{arg}: its set.course names no road (a set names its road.txt: COURSES.md, "The road")')
    return path


# --- decompiling -------------------------------------------------------------------------------
def signed(b):
    return b - 256 if b > 127 else b


def decompile(rom, data):
    """The image's road regions and road.bin's lines -> Road (the decompiled names)."""
    road = Road()
    road.name = 'decompiled'
    off = rom[OFFROAD:OFFROAD + 8]
    road.offroad = (off[0], off[1])
    for s in range(SHAPES):
        rec = rom[RECORDS + 16 * s:RECORDS + 16 * s + 16]
        sh = Shape(s, SHAPES_NAMED[s][0])
        sh.note = SHAPES_NAMED[s][1]
        sh.rows, sh.scroll, sh.pitch = rec[0], rec[1], rec[15]
        sh.delta = rom[DELTAS + s]
        if record(sh) != rec:
            k = next(i for i in range(16) if record(sh)[i] != rec[i])
            raise RoadError(f'decompile: shape {s}\'s record: byte {k} ${rec[k]:02X}, not what its rows and scroll '
                            f'make (${record(sh)[k]:02X})')
        t = rom[DEPTH + 96 * s:DEPTH + 96 * s + 96]
        if any(t[2 * i] < 2 and t[2 * i:2 * i + 2] != b'\x00\x00' for i in range(DEPTHS)):
            raise RoadError(f'decompile: shape {s}\'s depth table: a hidden depth not (0, 0)')
        sh.depth = [(t[2 * i], 127 - signed(t[2 * i + 1])) if t[2 * i] else (0, None) for i in range(DEPTHS)]
        if s in WIDE:
            sh.offroad = (off[2 * (s - 18)], off[2 * (s - 18) + 1])
        table, first, count = (data[4 * s] | data[4 * s + 1] << 8) - build.BASE, data[4 * s + 2], data[4 * s + 3]
        if (first, count) != (sh.top, 8 * sh.rows):
            raise RoadError(f'decompile: road.bin\'s shape {s} from line {first}, {count} lines; the ROM\'s rows '
                            f'{sh.rows}')
        offs = [(data[table + 2 * i] | data[table + 2 * i + 1] << 8) - build.BASE
                for i in range(count // 2 * (2 if s in WIDE else 1))]
        lines = []
        for o in offs:
            pens = []
            for e, p in build.cpcref_runs(data[o:]):
                pens += [p] * (e - len(pens))
            lines.append(pens)
        sh.lines = lines[:count // 2]
        sh.other = lines[count // 2:] if s in WIDE else None
        road.shapes.append(sh)
    return road


def runs_text(pens):
    """A line's runs: its left half's if it is symmetric, else all of it."""
    pens = pens[:128] if pens == pens[::-1] else pens
    out = []
    for p in pens:
        if out and out[-1][0] == p:
            out[-1][1] += 1
        else:
            out.append([p, 1])
    return ' '.join(f'{PEN_NAMES[p]}*{w}' for p, w in out)


def block_text(road, sh, kind):
    """A shape's lines (or other rows), each pair its runs or a reference:
    the longest stretch of a shape's before it (or of its own lines before),
    the same places first; where the line repeats longer than that, its runs
    for the pairs."""
    mine, ys, out, i = getattr(sh, kind), sh.pairs(), [], 0
    while i < len(mine):
        best = None
        for src in road.shapes[:sh.num + 1]:
            lines = getattr(src, kind)
            if lines is None:
                continue
            limit = i if src is sh else len(lines)
            for j in range(limit):
                k = 0
                while i + k < len(mine) and j + k < limit and lines[j + k] == mine[i + k]:
                    k += 1
                key = (k, src.top + 2 * j == ys[i], -src.num, -j)
                if k and (best is None or key > best[0]):
                    best = (key, src, src.top + 2 * j, k)
        r = 1
        while i + r < len(mine) and mine[i + r] == mine[i]:
            r += 1
        span = lambda c: f'{ys[i]}-{ys[i + c - 1]}' if c > 1 else f'{ys[i]}'
        if best and best[3] >= r:
            _, src, y0, k = best
            out.append(f'    {span(k):8s} = {src.num}' + ('' if y0 == ys[i] else f':{y0}'))
            i += k
        else:
            out.append(f'    {span(r):8s} {runs_text(mine[i])}')
            i += r
    return out


def depth_text(sh):
    groups = []
    for e in sh.depth:
        if groups and groups[-1][0] == e:
            groups[-1][1] += 1
        else:
            groups.append([e, 1])
    out, line, at, d = [], [], 0, 0
    for (ln, s), k in groups:
        if len(line) == 8:
            out.append(f'  depth {at:2d}: ' + ' '.join(line))
            line, at = [], d
        line.append(('-' if not ln else f'{ln}/{s}') + (f'*{k}' if k > 1 else ''))
        d += k
    out.append(f'  depth {at:2d}: ' + ' '.join(line))
    return out


HEAD = '''\
# road.txt: a road decompiled (roadc.py decompile: an image's road regions and its
# road.bin). The format: tools/native/courses/COURSES.md, "The road".
#
# 22 shapes (a hill pair's shape: set.course's hills; 19-21 the six lanes), each:
#   rows    n: the road on lines 192 - 8n to 191 (v_shape_rows, 4-12; the line
#           interrupt v_shape_line_irq follows it, and the masks' v_shape_masks)
#   scroll  L: the camera's offset spread over the L lines up from 191, and the
#           curve's profile over them at 96 / L bytes a line (v_shape_lines, even, 48-96,
#           at least 8n; the scroll table's start and steps v_shape_scroll, v_shape_slope, v_shape_profile_step
#           follow it)
#   pitch   the car's nose: 0 up, 1 level, 2 down (v_shape_pitch: its frame)
#   delta   the road's widening (shape_delta: v_shape_delta, the player's x moved by the change)
#   depth   per depth, 0 (20 units ahead) to 47 (the car's), where an object is
#           drawn: LINE/SCALE (screen x 128 + the scroll + x SCALE / 256), - hidden
#           (behind a crest); *K: K times
#   lines   the pairs of lines from the top (each pair drawn from its first line):
#           runs of pens over the left half (x 0-127, mirrored: the widths sum to
#           128) or the whole line (256): sand, roadK (the road of band class K,
#           1-6, lit or dark as the bands turn), markK (a lane's mark: white while
#           K is lit), edgeK (an edge's: red while lit). Y-Y2: the pairs Y to Y2
#           each that line; = S: shape S's lines at the same places; = S:Y from
#           its line Y on
#   other   the six lanes' other rows: the road beyond the 256 pixels, where the
#           masks show it (the same form); and offroad, their off-road classes
'''


def road_text(road, head=HEAD):
    """The road as text (head: its header's comment, decompile's HEAD)."""
    b, c = road.offroad
    out = [head.rstrip('\n'), '', f'road {road.name}', '',
           f'{f"offroad  {b} {c}":28s}# st_sand, the shapes 0-18\'s (the six lanes\' their own): the',
           f'{"":28s}# player\'s |x| (pixels at line 191) under {b} on the road, under',
           f'{"":28s}# {c} on the shoulder, else off it']
    for sh in road.shapes:
        out += ['', f'{f"shape {sh.num} {sh.name}":28s}# {sh.note}' if sh.note else f'shape {sh.num} {sh.name}',
                f'{"  rows     %d" % sh.rows:28s}# lines {sh.top}-191',
                f'  scroll   {sh.scroll}', f'  pitch    {sh.pitch}', f'  delta    {sh.delta}']
        if sh.offroad:
            out.append(f'  offroad  {sh.offroad[0]} {sh.offroad[1]}')
        out += depth_text(sh) + ['  lines'] + block_text(road, sh, 'lines')
        if sh.other is not None:
            out += ['  other'] + block_text(road, sh, 'other')
    return '\n'.join(out) + '\n'


# --- checking --------------------------------------------------------------------------------
class Report:
    def __init__(self):
        self.errors, self.warnings = [], []
        self.size, self.expanded, self.distinct = 0, [], 0


def depths(n):
    return f'{n} depth' + ('s' if n > 1 else '')


def perspective(n):
    """The decompiled flat road's scale at depth n (PERSPECTIVE)."""
    a, b, c = PERSPECTIVE
    return a / ((DEPTHS - n) * UNITS_A_DEPTH + b) - c


def scroll_stray(sh, sl):
    """[(pixels, depth)]: how far each depth shown strays, the camera CAMERA
    pixels off, between the scroll (spread over sl lines up from 191: none
    above them) and its scale (against the car's)."""
    s47 = sh.depth[-1][1] or CAR[1]
    return [(abs(CAMERA * (max(0.0, (ln - 191 + sl) / sl) - sc / s47)), n)
            for n, (ln, sc) in enumerate(sh.depth) if ln]


def klass(pens):
    """A line's band class (its road's, marks' and edges'), or None (none, or several)."""
    ks = {p & 7 for p in pens if p != SAND}
    return ks.pop() if len(ks) == 1 else None


def check(road):
    """The engine's limits (errors) and the road's own consistency (warnings)."""
    rep = Report()
    setdir = os.path.dirname(os.path.abspath(road.path))
    tables = sizes.of_set(setdir)               # (PERSPECTIVE is tc_pics's: the set's traffic sizes)
    if tables['traffic'] != sizes.table(sizes.defaults()['traffic']):
        rep.errors.append(f'{os.path.join(setdir, sizes.FILE)}: the traffic\'s sizes not ours ({sizes.DEFAULT}: '
                          'the steps the game draws at, tc_pics), which roadc.py\'s PERSPECTIVE '
                          'is fitted to (and roadvocab.py\'s perspective to it): refit it')
    at = lambda sh, k: where(road.path, sh.at.get(k, sh.line))
    for sh in road.shapes:
        name = f'shape {sh.num} {sh.name}'
        # the engine's
        line, s = sh.depth[-1]
        if line != CAR[0] or sh.num not in WIDE and s != CAR[1]:
            rep.errors.append(f'{at(sh, "depth")}: {name}: depth 47 {f"{line}/{s}" if line else "-"}: the car\'s, '
                              f'{CAR[0]}/'
                              + (f'{CAR[1]} (the player\'s line; the traffic\'s collision, tc_touch)' if sh.num not in WIDE
                                 else 'S (the player\'s line)'))
        if sh.scroll < 8 * sh.rows:
            rep.errors.append(f'{at(sh, "scroll")}: {name}: scroll {sh.scroll}, less than its {8 * sh.rows} lines '
                              f'(rows {sh.rows}): the scroll table\'s L lines from {192 - sh.scroll} leave its lines '
                              f'{sh.top}-{191 - sh.scroll} a stale scroll (course_out, the masks)')
        # the consistency: each depth on a line of its own shape, nearer lower and larger
        vis = [(n, ln, sc) for n, (ln, sc) in enumerate(sh.depth) if ln]
        off = [(n, ln) for n, ln, _ in vis if not sh.top <= ln <= 191]
        if off:
            rep.warnings.append(f'{at(sh, "depth")}: {name}: depth {off[0][0]} at line {off[0][1]}: not one of its '
                                f'lines ({sh.top}-191; {depths(len(off))})')
        back = [(b[0], what) for a, b in zip(vis, vis[1:]) for what, i in (('line', 1), ('scale', 2)) if b[i] < a[i]]
        if back:
            rep.warnings.append(f'{at(sh, "depth")}: {name}: depth {back[0][0]}\'s {back[0][1]} less than the one '
                                f'before\'s: a nearer object higher or smaller ({depths(len(back))})')
        on = [(n, ln, sc) for n, ln, sc in vis if sh.top <= ln <= 191]
        # its scale the road's half width there over HALF (where the road's edges are on the line)
        wide_off = []
        for n, ln, sc in on:
            pens = sh.pens_at(ln)
            road_x = [x for x in range(256) if pens[x] != SAND]
            if road_x and pens[0] == pens[-1] == SAND:
                half = (road_x[-1] + 1 - road_x[0]) / 2
                d = half / HALF - sc
                if abs(d) > max(WIDTH_OFF[0], WIDTH_OFF[1] * sc):
                    wide_off.append((abs(d), n, ln, sc, half))
        if wide_off:
            _, n, ln, sc, half = max(wide_off)
            rep.warnings.append(f'{at(sh, "depth")}: {name}: depth {n} (line {ln}) at scale {sc}, the road\'s half '
                                f'width there {half:g} (scale {half / HALF:.0f}): {depths(len(wide_off))} off by '
                                f'more than {WIDTH_OFF[0]} or {WIDTH_OFF[1]:.0%} (objects off their lanes)')
        # the sprites: its scale the perspective's at its distance (on a hill too: the scale is the
        # distance's, not the line's): the logic sizes the objects by depth (tc_pics), for the decompiled flat road
        s47 = sh.depth[-1][1] or CAR[1]
        far = []
        for n, ln, sc in vis:
            ref = perspective(n) * (s47 / CAR[1] if sh.num in WIDE else 1)
            if abs(sc - ref) > max(SPRITES_OFF[0], SPRITES_OFF[1] * ref):
                far.append((abs(sc - ref), n, sc, ref))
        if far:
            _, n, sc, ref = max(far)
            rep.warnings.append(f'{at(sh, "depth")}: {name}: depth {n} at scale {sc}, the perspective\'s {ref:.0f} '
                                f'there ({(DEPTHS - n) * UNITS_A_DEPTH:.1f} units ahead): {depths(len(far))} off by '
                                f'more than {SPRITES_OFF[0]} or {SPRITES_OFF[1]:.0%} (the sprites, sized by depth by '
                                f'tc_pics, too wide or narrow for the lanes)')
        # the bands: a depth on a line of its own one class on a depth from the car's (or one more)
        k47 = klass(sh.pens_at(191)) if sh.top <= 191 else None
        if k47:
            bands = []
            for n, ln, sc in on:
                if (n and sh.depth[n - 1][0] == ln) or (n < DEPTHS - 1 and sh.depth[n + 1][0] == ln):
                    continue
                want = round((k47 - 1 + (DEPTHS - 1 - n) * CLASSES_A_DEPTH)) % 6 + 1
                k = klass(sh.pens_at(ln))
                if k is None or (k - want) % 6 not in BANDS_AHEAD:
                    bands.append((n, ln, k, want))
            if bands:
                n, ln, k, want = bands[0]
                rep.warnings.append(f'{at(sh, "depth")}: {name}: depth {n} on a line of band class {k} ({ln}), '
                                    f'{want} there (the car\'s {k47}, one more a depth) or the one after: the bands '
                                    f'not where the objects are ({depths(len(bands))})')
        # the scroll: its spread over the L lines up against the depths' scale, at its worst depth,
        # against the best L's (the shape's own bend no L straightens)
        if vis:
            stray, n = max(scroll_stray(sh, sh.scroll))
            best = min((max(scroll_stray(sh, sl))[0], sl)
                       for sl in range(max(SCROLL[0], 8 * sh.rows), SCROLL[1] + 1, 2))
            if stray - best[0] > SCROLL_OFF:
                rep.warnings.append(f'{at(sh, "scroll")}: {name}: scroll {sh.scroll}: depth {n} {stray:.1f} pixels '
                                    f'from where its scale puts it, the camera {CAMERA} pixels off; scroll {best[1]} '
                                    f'{best[0]:.1f} at worst ({stray - best[0]:.1f} better, more than {SCROLL_OFF}: '
                                    f'the road bends as the car moves across)')
    try:
        data, rep.distinct = road_bin(road)
        rep.size, rep.expanded = room(data)
    except RoadError as e:
        rep.errors.append(str(e))
    return rep


def summary(road, rep):
    if not rep.expanded:
        return []
    big = max(range(SHAPES), key=lambda s: rep.expanded[s])
    return [f'the road {road.name}: road.bin {rep.size} of {build.LIMIT} bytes ({rep.distinct} distinct lines); '
            f'the largest shape expanded {rep.expanded[big]} of {build.RUNS_BUF} (shape {big} {road.shapes[big].name})']


# --- the sheet -------------------------------------------------------------------------------
def sheet(road, out_png):
    """The shapes as road.bin draws them (the band phase 0, the native's
    lines 92-191), each depth's points (its line, 128 +- 0.85 scale) cyan."""
    from PIL import Image as PImage, ImageDraw
    import cpcref
    colour = {0: (110, 170, 255), 7: (255, 255, 255), 8: (235, 225, 150), 13: (220, 40, 40)}
    cols, cw, chh, pad = 4, 264, 118, 16
    img = PImage.new('RGB', (cols * cw, -(-SHAPES // cols) * chh + 20), (20, 20, 24))
    dr = ImageDraw.Draw(img)
    dr.text((4, 4), f'{road.name}: the shapes as road.bin draws them (phase 0), the depths cyan (line, 128 +- '
            f'{HALF} scale)', fill=(230, 230, 230))
    for sh in road.shapes:
        ox, oy = (sh.num % cols) * cw + 4, (sh.num // cols) * chh + 20
        dr.text((ox, oy), f'{sh.num} {sh.name}: rows {sh.rows} scroll {sh.scroll} pitch {sh.pitch}',
                fill=(230, 230, 230))
        for y in range(cpcref.FIRST_LINE, 192):
            row = [0] * 256 if y < sh.top else sh.pens_at(y)
            for x in range(256):
                p = row[x]
                if p >= 0x10:
                    p = (13 if p & 8 else 7) if cpcref.lit(p & 7, 0) else p & 7
                c = colour.get(p) or ((150, 150, 150) if p % 2 else (120, 120, 120))
                img.putpixel((ox + x, oy + pad + y - cpcref.FIRST_LINE), c)
        for ln, sc in sh.depth:
            if ln and ln >= cpcref.FIRST_LINE:
                for x in (128 - HALF * sc, 128 + HALF * sc):
                    if 0 <= x < 256:
                        img.putpixel((ox + int(x), oy + pad + ln - cpcref.FIRST_LINE), (0, 230, 255))
    img.save(out_png)


# --- the command line ------------------------------------------------------------------------
def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    cmd = argv[0]
    try:
        if cmd == 'bin' and len(argv) == 3:
            road = read_road(road_path(argv[1]))
            data, n = road_bin(road)
            if not (os.path.exists(argv[2]) and open(argv[2], 'rb').read() == data):
                open(argv[2], 'wb').write(data)
                print(f'{argv[2]}: {road.name}\'s road, {n} distinct lines, {len(data)} bytes')
        elif cmd == 'check' and len(argv) == 2:
            road = read_road(road_path(argv[1]))
            rep = check(road)
            print('\n'.join(summary(road, rep)))
            for w in rep.warnings:
                print(f'warning: {w}')
            for e in rep.errors:
                print(f'error: {e}')
            print(f'{road.path}: {len(rep.errors)} errors, {len(rep.warnings)} warnings')
            return 1 if rep.errors else 0
        elif cmd == 'sheet' and len(argv) == 3:
            road = read_road(road_path(argv[1]))
            sheet(road, argv[2])
            print(f'{argv[2]}: {road.name}\'s shapes')
        else:
            raise SystemExit(__doc__)
    except RoadError as e:
        print(f'roadc.py: {e}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
