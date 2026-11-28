#!/usr/bin/env python3
"""The road's compiler (tools/native/roadc.py; COURSES.md "The road"), in
seconds, on cross/'s road (tools/native/courses/cross/road.txt, our
own), no ROM read:

  - cross/'s road compiled onto a blank buffer (256 KB, ROM-shaped) writes
    its regions (roadc.py REGIONS: every byte written, CROSS_REGIONS their
    md5) and nothing else; its road.bin CROSS_ROAD;
  - decompile of that buffer and road.bin compiles back to both, and
    decompile of what its text compiles to is its text again (cross/'s
    road.txt is not decompile's text: its own comments); a road with a
    line of the whole width (none of cross/'s: the six lanes' other rows
    may) the same (decompile and the compiler each other's inverse);
  - road_load's room (roadc.room) cross/'s per shape (CROSS_ROOM); shape 0
    for the pictures (roadc.shape0, coursevocab.shape0) the buffer's as
    the logic reads it (the depths' lines, v_shape_scroll's line, v_shape_profile_step's step), on
    cross/'s road and with shape 0's scroll moved;
  - check: cross/'s road 0 errors, 0 warnings (its consistency its
    design's); no errors on COURSES's road;
  - our road's design (cross/: roadvocab.py on vocab.py's ROAD): no depth
    hidden where its geometry shows its road on a line drawn as wide
    (SEEN_HIDDEN: none) and none shown behind a crest, a brow one hidden
    run (no run seen between two hidden ones all on one line: an object
    over it gone, back for a line, gone again), every line of shapes 0-18
    drawn from road the geometry shows, at the law's width at its
    distance, the car's line band class 1, shape 0's road the flat road's
    pair for pair (the gate, the arches and the start's art stand on it:
    FLAT_ROAD),
    each pitch the slope's sign and the pitches PITCHES (the threshold's
    choice: the guard takes it from roadvocab.py); the six lanes: each
    line with its other row the road at the widened scale's width (one
    run, the edges at its border, past the window where it is wider), the
    lanes 3, 3 and 6 at the car's line, the depths each at the widened
    law's scale (the car's too), `delta` even steps to the six lanes'
    outer lane's centre; the off-road classes the car's half width (20)
    inside and outside the road's half width at the car's line, on 0-18
    and each six-lane shape; the hills: every pair's horizon its
    shape's top row's (12 - rows: no panorama row hidden, the user's
    choice), each whole hill ending on the flat road (0/4), each half the
    whole's (the first its first pairs, the second `= whole from` the
    next) (the display rows: no field, roadc.py's rule);
  - the cases: each edit to cross/'s road refused (a RoadError, or one of
    check's errors) with its reason (the encoder's at the shape's lines or
    other rows), warned of by check's consistency (each warning the edit's:
    cross/'s road has none), or taken; each part of each consistency
    threshold passed by one case by less than a step (WIDTH_OFF's floor: 6.29
    pixels off at scale 51, the road narrower, its 10% 5.1, and 6.53 at 57,
    wider, its 10% 5.7; its 10%: 15.71 at the car's 151, 10.40%, narrower,
    and 12.47 at 124, 10.06%, wider; SPRITES_OFF's floor: 6.03 off the
    perspective's 40.0, its 10% 4.0; its 10%: 14.43 off its 136.6, 10.56%;
    SCROLL_OFF: 8.2 pixels worse than the best scroll's, over 8;
    BANDS_AHEAD: a band two classes on, past (0, 1)), so that each part a
    step looser (a pixel, a point, a class), a mutant's, loses its warning:
    a floor loosened to 6.3 pixels or more, a ratio to 10.6% or more,
    SCROLL_OFF to 8.2 or more, or a band two on taken, fails a case; and
    each two-sided check passed on each side it can be (the widths, the road narrower or wider than its
    depth's scale; the sprites, drawn narrow or wide; the bands, a class
    back or two on; a nearer depth higher or smaller; depth 47's scale less
    or more than the car's; the reader's ranges, under them or past them,
    rows 3 or 13), so that the check made one-sided, a mutant's, fails a
    case; the sides none can write none's (a depth's line past 191, which
    the reader refuses: depth 47's line below the car's, a depth below its
    shape's lines; SCROLL_OFF one-sided by its own terms, the best scroll's
    stray the least of a range that holds the shape's own);
  - the courses take the set's road: setimage.py writes it into the set's
    image (a shape's pitch moved), and refuses a set whose road check
    refuses, as coursec.py check does; coursec.py check the hills'
    horizons against its rows; the pictures are drawn on its shape 0
    (cross/ with another flat road's depths, or scroll, compiles other
    profiles); a set naming its road twice refused by both; a set naming
    none refused (roadc.py, its bin, setimage.py, and coursec.py, its
    pictures with no shape 0, a stub's here);
  - the mutants: each a change to the compiler (roadc.py, build.py's
    encoder) that the pins, the round trips or the cases catch; among them
    each consistency threshold's part a step looser (WIDTH_OFF's and
    SPRITES_OFF's floor 7 and ratio 11%, SCROLL_OFF 9, BANDS_AHEAD (0, 1,
    2)), each lost by its case above; and each two-sided check made
    one-sided, a side at a time (the widths' and the sprites' abs() one
    way or the other, a nearer depth's line or its scale alone, depth 47's
    scale less or more alone, the reader's ranges' top or bottom alone),
    each caught by its other side's case;
  - sheet draws (a PNG).

Usage: road_test.py [COURSES]
"""
import hashlib
import io
import os
import re
import shutil
import sys
import tempfile
import types
from contextlib import redirect_stderr, redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
import coursec  # noqa: E402
import coursevocab  # noqa: E402
import frozen  # noqa: E402
import layouts  # noqa: E402
import roadc  # noqa: E402
import setimage  # noqa: E402

OURS = os.path.join(HERE, 'courses', 'cross')
BLANK = bytes(roadc.ROM_SIZE)           # (the canvas: 256 KB, ROM-shaped, every byte 0; no ROM read)
CROSS_REGIONS = 'ed7b3521'              # (the md5 of cross/'s road's REGIONS, in their order, compiled onto
                                        # BLANK: 2,494 bytes; the records' unused bytes 0)
CROSS_ROAD = '0fb47f0a'                  # (cross/'s road.bin: our own, design A: roadvocab.py on vocab.py's
                                        # ROAD; 4,904 bytes, 268 distinct lines)
CROSS_ROOM = (4904, [942, 1290, 1188, 1200, 1080, 1068, 960, 1320, 1200, 1080, 588, 588, 708, 708, 798, 816, 930,
                     930, 918, 978, 966, 1480])     # (road.bin's bytes; each shape expanded: road_buf's)
# the flat road ours_design() holds cross/'s shape 0 to, frozen: its shape 0's rows and its half widths on its
# lines 128-190, a pair each (2 to 126, 4 more a pair)
FLAT_ROAD = (8, tuple(range(2, 127, 4)))
LINE190 = '    190      sand*2 edge1*9 road1*73 mark1*4 road1*40'     # (shape 0's)
SCROLL0 = '  scroll   64\n  pitch    1\n  delta    0\n  depth  0: 128/1 128/2 128/3'
                                        # (shape 0's: shape 16's the same but its depths)
DEPTH0 = '  depth  0: 128/1 128/2 128/3*2 128/4'                # (shape 0's first depths)
CAR0 = '185/136 191/151\n  lines\n    128      sand*126'        # (shape 0's depths 46-47, its first line)
PITCH5 = '  scroll   72\n  pitch    1\n  delta    0'        # (shape 5's)
FLAT0 = '144/40 145/43 147/46 147/49'                   # (cross/'s shape 0's depths 30-33: the first)
SEEN_HIDDEN = {}                        # (cross/'s depths hidden though seen and drawn as wide, by shape: none)
PITCHES = '1000010000022212122'               # (cross/'s shapes 0-18: 0 nose up, 1 level, 2 down)
FLAT0_MOVED = '144/40 145/43 146/46 148/49'


def many_marks(text):
    """Shape 7's 32 pairs from 128 one line of more runs (road_buf's room)."""
    return text.replace('    128-190  = 3',
                        '    128-190  sand*100 road1*2 edge1*2 road1*4 mark1*1 road1*4 mark1*1 road1*14')


def many_lines(text):
    """Shape 4's 24 pairs from 144 and shape 7's 32 from 128 each a line
    of its own (road.bin's room)."""
    k = 0
    for old, y0, n in (('    144-190  = 2', 144, 24), ('    128-190  = 3', 128, 32)):
        text = text.replace(old, '\n'.join(f'    {y0 + 2 * i:<8d} sand*{100 - k - i} edge1*1 road1*{10 + k + i} '
                                           f'mark1*1 road1*16' for i in range(n)))
        k += n
    return text


def no_six_lanes(text):
    return text[:text.index('\nshape 21 ')] + '\n'


# (name, old text, new text (None: the line out; a function: the text made), expected: ('E', word)
# refused, ('W', word) a warning (naming its shape: the edit's own, cross/'s road has none), ('OK', '')
# taken with no error[, at: (shape, 'lines' or 'other'): the refusal at that keyword's line])
CASES = [
    # read: the structure and the ranges
    ('rows past 12', '  rows     11               # lines 104-191\n  scroll   88', '  rows     13\n  scroll   88',
     ('E', 'rows 13 is not in 4-12')),
    ('rows under 4', '  rows     11               # lines 104-191\n  scroll   88', '  rows     3\n  scroll   88',
     ('E', 'rows 3 is not in 4-12')),
    ('scroll lines odd', SCROLL0, SCROLL0.replace('64', '63'), ('E', 'scroll 63: even')),
    ('scroll lines past 96', SCROLL0, SCROLL0.replace('64', '98'), ('E', 'scroll lines 98 is not in 48-96')),
    ('a pitch of 3', PITCH5, PITCH5.replace('1', '3', 1), ('E', 'a pitch 3 is not in 0-2')),
    ('a depth on line 1', DEPTH0, DEPTH0.replace('128/1', '1/1'), ('E', 'line 1: hidden')),
    ('a depth below the screen', CAR0, CAR0.replace('191/151', '192/151'), ('E', 'line 192 is not in 0-191')),
    ('47 depths', DEPTH0, DEPTH0.replace('128/3*2', '128/3'), ('E', 'the next depth 10')),
    ('a pen that isn\'t', '    128      sand*126 edge4*2', '    128      sand*126 edge7*2',
     ('E', '\'edge7*2\': a run')),
    ('a line 127 wide', '    128      sand*126 edge4*2', '    128      sand*125 edge4*2', ('E', 'widths sum to 127')),
    ('a pair left out', LINE190, None, ('E', 'shape 0\'s lines: 31 pairs, not its 32')),
    ('a reference to a later shape', '    104      = 0:128', '    104      = 5:128',
     ('E', 'a shape written before it')),
    ('a reference past a shape\'s lines', '    122-128  = 1:116', '    122-128  = 1:186',
     ('E', 'shape 1 has no line 192')),
    ('other rows on the flat road', LINE190, LINE190 + '\n  other\n    128-190  sand*128',
     ('E', '"other" is the six lanes\'')),
    ('no off-road classes on wide-a', '  offroad  123 163\n', None, ('E', 'shape 19: "offroad" missing')),
    ('21 shapes', None, no_six_lanes, ('E', '21 shapes, not 22')),
    ('a shape out of its place', 'shape 1 rise-a', 'shape 2 rise-a', ('E', 'the next shape\'s number 2')),
    ('a pitch twice', PITCH5, PITCH5.replace('\n', '\n  pitch    1\n', 1), ('E', 'shape 5: "pitch" twice')),
    # check: the engine's limits
    ('the car\'s depth scaled', CAR0, CAR0.replace('191/151', '191/150'), ('E', 'depth 47 191/150: the car\'s')),
    ('the car\'s depth scaled up', CAR0, CAR0.replace('191/151', '191/152'), ('E', 'depth 47 191/152: the car\'s')),
    ('the car\'s depth on another line', CAR0, CAR0.replace('191/151', '190/151'),
     ('E', 'depth 47 190/151: the car\'s')),
    ('scroll lines short of the rows', '  scroll   72', '  scroll   64',
     ('E', 'shape 5 rise-e: scroll 64, less than its 72 lines')),
    ('a field no road has', PITCH5,
     PITCH5 + '\n  base     $8E00', ('E', "'base $8E00': not understood here")),
    ('ten marks on a line', LINE190,
     '    190      sand*2 road1*6 edge1*8 road1*10 mark1*2 road1*10 mark1*2 road1*10 mark1*2 road1*10 mark1*2 '
     'road1*64', ('E', 'shape 0 line 190: a line with more marks than a marks list takes'), (0, 'lines')),
    ('a line of two classes', LINE190, LINE190.replace('road1*40', 'road2*40'),
     ('E', 'not sand | road | sand with its marks unlit')),
    ('an edge inside', LINE190, '    190      sand*2 mark1*9 road1*73 edge1*4 road1*40',
     ('E', 'edges are not its outer marks')),
    ('an edge inside six-lanes\' other rows', '    178      edge3*8 sand*120\n',
     '    178      road3*1 mark3*1 edge3*1 road3*5 sand*120\n',
     ('E', 'shape 21 line 178 (its other row): a line whose edges are not its outer marks'), (21, 'other')),
    ('a flat road line not symmetric', LINE190, '    190      sand*3 road1*251 sand*2',
     ('E', 'does not start and end with the same plain run')),
    ('road_buf past its room', None, many_marks, ('E', 'shape 7 expands to')),
    ('road.bin past its room', None, many_lines, ('E', 'road data is')),
    # check: the consistency (warned of: each the edit's alone, cross/'s road has none); each part of each
    # threshold passed by one case by less than its step, so that the part a step looser, a mutant's, takes it
    ('a narrower road at the car', LINE190, '    190      sand*13 edge1*9 road1*62 mark1*4 road1*40',
     ('W', 'shape 0 flat: depth 47 (line 191) at scale 151, the road\'s half width there 115')),
                                        # (15.71 off, 10.40%: WIDTH_OFF's 10%, 15.1, binds)
    ('an object at 6.25 units wider than its road', '147/46 147/49', '147/46 147/51',
     ('W', 'shape 0 flat: depth 33 (line 147) at scale 51, the road\'s half width there 38')),
                                        # (6.29 off: WIDTH_OFF's 6 binds, its 10% 5.1)
    ('a wider road at 1.25 units', '    178      sand*26 edge3*7 road3*59 mark3*4 road3*32',
     '    178      sand*12 edge3*7 road3*73 mark3*4 road3*32',
     ('W', 'shape 0 flat: depth 45 (line 179) at scale 124, the road\'s half width there 116')),
                                        # (12.47 off the other way, 10.06%: WIDTH_OFF's 10%, 12.4, binds)
    ('an object at 5.4 units narrower than its road', '    150      sand*82 edge1*3 road1*27 mark1*2 road1*14',
     '    150      sand*74 edge1*3 road1*35 mark1*2 road1*14',
     ('W', 'shape 0 flat: depth 35 (line 151) at scale 57, the road\'s half width there 54')),
                                        # (6.53 off the other way: WIDTH_OFF's 6 binds, its 10% 5.7)
    ('a nearer object higher', '141/33 142/35', '142/33 141/35',
     ('W', 'shape 0 flat: depth 28\'s line less than the one before\'s')),
    ('a nearer object smaller', '144/40 145/43', '144/40 145/39',
     ('W', 'shape 0 flat: depth 31\'s scale less than the one before\'s')),
    ('a depth above its shape', DEPTH0, DEPTH0.replace('128/1', '120/1'),
     ('W', 'shape 0 flat: depth 0 at line 120: not one of its lines')),
    ('a line\'s band a class back', '    184      sand*14 edge2*8 road2*66 mark2*4 road2*36',
     '    184      sand*14 edge1*8 road1*66 mark1*4 road1*36',
     ('W', 'shape 0 flat: depth 46 on a line of band class 1 (185), 2 there')),
    ('a line\'s band two classes on', '    184      sand*14 edge2*8 road2*66 mark2*4 road2*36',
     '    184      sand*14 edge4*8 road4*66 mark4*4 road4*36',
     ('W', 'shape 0 flat: depth 46 on a line of band class 4 (185), 2 there')),
                                        # (BANDS_AHEAD (0, 1): two on not taken)
    ('the flat road\'s scroll from 96', SCROLL0, SCROLL0.replace('64', '96'),
     ('W', 'shape 0 flat: scroll 96: depth 0 37.4 pixels')),
    ('crest-c\'s scroll fit to its far line alone', '  scroll   84', '  scroll   74',
     ('W', 'shape 9 crest-c: scroll 74: depth 24')),
    ('rise-b\'s scroll 10 lines past its best', '  scroll   80', '  scroll   90',
     ('W', 'shape 2 rise-b: scroll 90: depth 25 13.2 pixels')),
                                        # (8.2 worse than scroll 80's: SCROLL_OFF 8)
    ('an object at 7.5 units drawn narrow', '144/40 145/43', '144/34 145/43',
     ('W', 'shape 0 flat: depth 30 at scale 34, the perspective\'s 40')),
                                        # (6.03 off: SPRITES_OFF's 6 binds, its 10% 4.0)
    ('an object at 0.8 units on rise-c drawn wide', '182/136\n  depth 47: 191/151', '182/151\n  depth 47: 191/151',
     ('W', 'shape 3 rise-c: depth 46 at scale 151, the perspective\'s 137')),
                                        # (14.43 off, 10.56%: SPRITES_OFF's 10%, 13.7, binds)
    # taken
    ('a whole-width line in six-lanes\' other rows', '    176      edge3*3 sand*125\n',
     '    176      road3*3 sand*251 road3*2\n', ('OK', '')),
]
WHOLE = CASES[-1][1:3]                  # (a road with a line of the whole width: the round trip's)


def edit(path, old, new):
    text = open(path).read()
    if callable(new):
        edited = new(text)
        assert edited != text, f'{os.path.basename(path)}: the edit changed nothing'
        text = edited
    else:
        assert text.count(old) == 1, f'{os.path.basename(path)}: {old!r} not there once'
        if new is None:                         # (its lines out)
            a = text.rfind('\n', 0, text.index(old)) + 1
            b = text.index('\n', text.index(old) + len(old) - 1) + 1
            text = text[:a] + text[b:]
        else:
            text = text.replace(old, new)
    open(path, 'w').write(text)


def located(path, shape, kind):
    """`path:N:` of shape's `kind` keyword line in a road file."""
    n, inside = 0, False
    for n, line in enumerate(open(path), 1):
        if line.startswith('shape '):
            inside = line.split()[1] == str(shape)
        elif inside and line.strip() == kind:
            break
    return f'{os.path.basename(path)}:{n}:'


def judge(rc, path):
    """('E', [messages]) refused, or ('W', [warnings]) taken."""
    try:
        road = rc.read_road(path)
    except rc.RoadError as e:
        return 'E', [str(e)]
    rep = rc.check(road)
    return ('E', rep.errors) if rep.errors else ('W', rep.warnings)


def md5(data):
    return hashlib.md5(data).hexdigest()[:8]


def golden(rc, tmp):
    """cross/'s road through the compiler rc: [what is not as it should be]
    (its regions and road.bin the pinned ones, the round trips, the room,
    shape 0, check)."""
    out = []
    road = rc.read_road(os.path.join(OURS, 'road.txt'))
    blank = rc.apply(road, BLANK)
    regions = b''.join(blank[a:b] for _, a, b in rc.REGIONS)
    if md5(regions) != CROSS_REGIONS:
        out.append(f'its regions {md5(regions)}, not cross/\'s {CROSS_REGIONS}: '
                   + ', '.join(f'{name} {md5(blank[a:b])}' for name, a, b in rc.REGIONS))
    rest = bytearray(blank)
    for _, a, b in rc.REGIONS:
        rest[a:b] = bytes(b - a)
    if any(rest):
        out.append(f'{sum(1 for x in rest if x)} bytes written outside its regions')
    data, _ = rc.road_bin(road)
    if md5(data) != CROSS_ROAD:
        out.append(f'road.bin {md5(data)}, not cross/\'s {CROSS_ROAD}')
    # decompile <-> the compiler (cross/'s, and a road with a whole-width line): what decompile writes
    # compiles back to the bytes, and decompile of those is its text again (cross/'s road.txt is not
    # decompile's text: its own comments)
    variant = os.path.join(tmp, 'variant.txt')
    open(variant, 'w').write(open(os.path.join(OURS, 'road.txt')).read())
    edit(variant, *WHOLE)
    for what, path in (('cross/\'s', None), ('a whole-width line\'s', variant)):
        src = rc.read_road(path) if path else road
        sdata, _ = rc.road_bin(src)
        text = rc.road_text(rc.decompile(rc.apply(src, BLANK), sdata))
        back = os.path.join(tmp, 'back.txt')
        open(back, 'w').write(text)
        again = rc.read_road(back)
        adata, _ = rc.road_bin(again)
        if adata != sdata or rc.apply(again, BLANK) != rc.apply(src, BLANK):
            out.append(f'decompile of {what} road does not compile back to it')
        elif rc.road_text(rc.decompile(rc.apply(again, BLANK), adata)) != text:
            out.append(f'decompile of what {what} road\'s decompiled text compiles to is not that text')
    # road_load's room
    if rc.room(data) != CROSS_ROOM:
        out.append(f'room: {rc.room(data)}, not cross/\'s {CROSS_ROOM}')
    # shape 0 for the pictures as the logic reads it from the buffer: its depths' lines, the scroll table's
    # first line (v_shape_scroll's entry, a page by 2 (y - 1): lines 96-191), the profile's step (v_shape_profile_step)
    moved = os.path.join(tmp, 'scroll.txt')
    open(moved, 'w').write(open(os.path.join(OURS, 'road.txt')).read())
    edit(moved, SCROLL0, SCROLL0.replace('64', '72'))
    for what, src in (('cross/\'s', road), ('shape 0\'s scroll 72', rc.read_road(moved))):
        xrom = rc.apply(src, BLANK)
        rec = xrom[rc.RECORDS:rc.RECORDS + 16]
        first = rec[5] // 2 + (1 if rec[5] >= 190 else 129)
        want = ([xrom[rc.DEPTH + 2 * n] for n in range(rc.DEPTHS)], first, 1 + rec[13] / 256)
        for who, got in (('roadc.shape0', rc.shape0(src)), ('coursevocab.shape0', coursevocab.shape0(xrom))):
            if list(got) != list(want):
                out.append(f'{what}: {who} {got[1:]}, the buffer\'s scroll table from line {want[1]}, {want[2]} '
                           f'a line')
    # check on cross/'s road: no errors, no warnings (its consistency its design's)
    rep = rc.check(road)
    if rep.errors or rep.warnings:
        out.append(f'check on cross/\'s road: {len(rep.errors)} errors, {len(rep.warnings)} warnings: '
                   + '; '.join((rep.errors + rep.warnings)[:3]))
    return out


def cases(rc, tmp, say=None):
    """CASES through the compiler rc: [what is not as it should be] (say:
    each one's outcome; else the first failure ends them)."""
    out = []
    for case in CASES:
        name, old, new, (want, word) = case[:4]
        path = os.path.join(tmp, re.sub(r'\W+', '_', name) + '.txt')
        shutil.copyfile(os.path.join(OURS, 'road.txt'), path)
        edit(path, old, new)
        kind, msgs = judge(rc, path)
        hit = [m for m in msgs if word in m]
        at = located(path, *case[4]) if len(case) > 4 else ''
        if want == 'OK':
            if kind == 'E':
                out.append(f'{name}: refused: ' + '; '.join(msgs))
            elif say:
                say(f'  {name}: taken ({len(msgs)} warnings)')
        elif want == 'E' and kind != 'E':
            out.append(f'{name}: not refused')
        elif want == 'W' and kind == 'E':
            out.append(f'{name}: refused ({"; ".join(msgs)}), not warned of')
        elif not hit:
            out.append(f'{name}: {"refused" if kind == "E" else "taken"}, but not for "{word}": ' + '; '.join(msgs))
        elif not hit[0].startswith(at):
            out.append(f'{name}: refused at {hit[0].split(" ")[0]}, not {at} (its shape\'s {case[4][1]})')
        elif say:
            say(f'  {name}: {"refused" if want == "E" else "warned"}: {hit[0]}')
        if out and not say:
            break
    return out


def module(path, name, old=None, new=None):
    """path's module afresh, old changed to new (a mutant)."""
    src = open(path).read()
    if old is not None:
        assert src.count(old) == 1, f'{os.path.basename(path)}: {old!r} not there once'
        src = src.replace(old, new)
    mod = types.ModuleType(name)
    mod.__file__ = path
    exec(compile(src, path, 'exec'), mod.__dict__)
    return mod


ROADC = os.path.join(HERE, 'roadc.py')
BUILD = os.path.join(HERE, '..', 'road', 'build.py')
MUTANTS = [                             # (what, file, old, new)
    ('the scroll\'s step', ROADC, 'w16(65536 // sl)', 'w16(65536 // sl + 1)'),
    ('the profile\'s step uncapped', ROADC, 'min(0xFF, 256 * 96 // sl - 256)', '(256 * 96 // sl - 256) & 0xFF'),
    ('the line interrupt', ROADC, '[n, sl, 191 - 8 * n, 0, 0]', '[n, sl, 192 - 8 * n, 0, 0]'),
    ('a scale\'s sign', ROADC, '(line, (127 - s) & 0xFF)', '(line, (s - 127) & 0xFF)'),
    ('a hidden depth on line 1', ROADC, '((0, 0) if not line', '((1, 0) if not line'),
    ('the right half not mirrored', ROADC, 'return pens + pens[::-1]', 'return pens + pens'),
    ('a reference a pair on', ROADC, 'yy = (y if what[1] is None else what[1]) + 2 * i',
     'yy = (y if what[1] is None else what[1] + 2) + 2 * i'),
    ('a repeat a pair short', ROADC, 'for i in range((y2 - y) // 2 + 1):', 'for i in range(max(1, (y2 - y) // 2)):'),
    ('the widenings reversed', ROADC, 'bytes(sh.delta for sh in road.shapes)',
     'bytes(sh.delta for sh in road.shapes[::-1])'),
    ('the six lanes\' classes reversed', ROADC, 'for s in WIDE for v in road.shapes[s].offroad',
     'for s in WIDE[::-1] for v in road.shapes[s].offroad'),
    ('marks and edges swapped', ROADC, "= k, 0x10 + k, 0x18 + k", "= k, 0x18 + k, 0x10 + k"),
    ('a whole line written as its half', ROADC, 'pens = pens[:128] if pens == pens[::-1] else pens',
     'pens = pens[:128]'),
    ('the profile from the top row', ROADC, '192 - sh.scroll, sh.profile_step()', 'sh.top, sh.profile_step()'),
    ('the profile\'s step the flat road\'s', ROADC, '192 - sh.scroll, sh.profile_step()', '192 - sh.scroll, 1.5'),
    ('road_load\'s runs uncounted', ROADC, 'size = sum(build.expanded(data[o:]) for o in offs)', 'size = 0'),
    ('other rows read from the lines', ROADC, 'lines = out if src is sh else getattr(src, kind)',
     'lines = out if src is sh else src.lines'),
    ('depth 47\'s line unchecked', ROADC, 'if line != CAR[0] or sh.num not in WIDE and s != CAR[1]:',
     'if sh.num not in WIDE and s != CAR[1]:'),
    ('scroll lines short of the rows taken', ROADC, 'if sh.scroll < 8 * sh.rows:', 'if False:'),
    ('a band a class back taken', ROADC, 'BANDS_AHEAD = (0, 1)', 'BANDS_AHEAD = (5, 0, 1)'),
    ('a band two classes on taken', ROADC, 'BANDS_AHEAD = (0, 1)', 'BANDS_AHEAD = (0, 1, 2)'),
    ('the sprites\' perspective loose', ROADC, 'SPRITES_OFF = (6, 0.10)', 'SPRITES_OFF = (6, 0.25)'),
    ('the sprites\' floor a pixel loose', ROADC, 'SPRITES_OFF = (6, 0.10)', 'SPRITES_OFF = (7, 0.10)'),
    ('the sprites\' ratio a point loose', ROADC, 'SPRITES_OFF = (6, 0.10)', 'SPRITES_OFF = (6, 0.11)'),
    ('the scroll\'s far line only', ROADC, 'stray, n = max(scroll_stray(sh, sh.scroll))',
     'stray, n = scroll_stray(sh, sh.scroll)[0]'),
    ('the scroll a pixel loose', ROADC, 'SCROLL_OFF = 8', 'SCROLL_OFF = 9'),
    ('the widths loose', ROADC, 'WIDTH_OFF = (6, 0.10)', 'WIDTH_OFF = (20, 0.10)'),
    ('the widths\' floor a pixel loose', ROADC, 'WIDTH_OFF = (6, 0.10)', 'WIDTH_OFF = (7, 0.10)'),
    ('the widths\' ratio a point loose', ROADC, 'WIDTH_OFF = (6, 0.10)', 'WIDTH_OFF = (6, 0.11)'),
    # (each two-sided check one-sided, a side at a time)
    ('the widths: a road too wide alone', ROADC, 'if abs(d) > max(WIDTH_OFF[0]', 'if d > max(WIDTH_OFF[0]'),
    ('the widths: a road too narrow alone', ROADC, 'if abs(d) > max(WIDTH_OFF[0]', 'if -d > max(WIDTH_OFF[0]'),
    ('the sprites: drawn too wide alone', ROADC, 'if abs(sc - ref) > max(SPRITES_OFF[0]',
     'if sc - ref > max(SPRITES_OFF[0]'),
    ('the sprites: drawn too narrow alone', ROADC, 'if abs(sc - ref) > max(SPRITES_OFF[0]',
     'if ref - sc > max(SPRITES_OFF[0]'),
    ('a nearer depth\'s line alone', ROADC, "for what, i in (('line', 1), ('scale', 2))",
     "for what, i in (('line', 1),)"),
    ('a nearer depth\'s scale alone', ROADC, "for what, i in (('line', 1), ('scale', 2))",
     "for what, i in (('scale', 2),)"),
    ('depth 47\'s scale less than the car\'s alone', ROADC, 'sh.num not in WIDE and s != CAR[1]:',
     'sh.num not in WIDE and s < CAR[1]:'),
    ('depth 47\'s scale more than the car\'s alone', ROADC, 'sh.num not in WIDE and s != CAR[1]:',
     'sh.num not in WIDE and s > CAR[1]:'),
    ('the reader\'s ranges\' top alone', ROADC, 'if not lo <= v <= hi:', 'if v > hi:'),
    ('the reader\'s ranges\' bottom alone', ROADC, 'if not lo <= v <= hi:', 'if v < lo:'),
    ('a refusal located at 0', ROADC, "at = sh.at.get('other' if 'other row' in str(e) else 'lines', sh.line) if sh "
     "else 0", 'at = 0'),
    ('the painter\'s bit lost', BUILD, 'blob[o + 1] |= 0x80', 'blob[o + 1] |= 0x00'),
    ('a mark\'s class a bit on', BUILD, 'marks |= 1 << ((p & 7) - 1)', 'marks |= 1 << (p & 7)'),
]


def spans(flags):
    """The runs of equal flags, as (first, past) pairs."""
    out, n = [], 0
    while n < len(flags):
        m = n
        while m < len(flags) and flags[m] == flags[n]:
            m += 1
        out.append((n, m))
        n = m
    return out


def ours_design():
    """cross/'s road against what its design says (failures): the depths,
    the lines, the flat road, the pitch, the hills."""
    sys.path.insert(0, os.path.join(HERE, 'courses'))
    import roadvocab
    import vocab
    out = []
    road, _ = vocab.our_road()                          # (with its views: course_test, cross/ as written)
    des = roadvocab.Design(vocab.ROAD)
    text = roadc.read_road(os.path.join(OURS, 'road.txt'))
    for sh in road.shapes[:19]:
        seen = des.seen_hidden(sh)
        if seen != SEEN_HIDDEN.get(sh.name, []):
            out.append(f'shape {sh.num} {sh.name}: depths {seen} hidden though the geometry shows their road on a '
                       f'line drawn as wide')
        behind = [n for n, (ln, _) in enumerate(sh.depth[:-1]) if ln and not sh.view.visible(
            (roadc.DEPTHS - n) * roadvocab.D0)]
        if behind:
            out.append(f'shape {sh.num} {sh.name}: depths {behind[:6]} shown though behind a crest')
        runs = [(n, m) for n, m in spans([bool(ln) for ln, _ in sh.depth])
                if sh.depth[n][0] and n and m < roadc.DEPTHS and len({ln for ln, _ in sh.depth[n:m]}) == 1]
        if runs:
            out.append(f'shape {sh.num} {sh.name}: depths {runs[0][0]}-{runs[0][1] - 1} seen on one line between '
                       f'hidden ones (a brow not one hidden run)')
        unseen = [y for y in range(sh.top, 191, 2) if not sh.view.visible(sh.view.lines[y])]
        if unseen:
            out.append(f'shape {sh.num} {sh.name}: lines {unseen[:4]} drawn from road the geometry hides')
        if roadc.klass(sh.pens_at(190)) != 1:
            out.append(f'shape {sh.num} {sh.name}: the car\'s line of band class {roadc.klass(sh.pens_at(190))}, not 1')
        wrong = [y for i, y in enumerate(range(sh.top, 191, 2))
                 if roadvocab.half_width(sh.lines[i]) != max(1, min(127, int(round(des.law.halfwidth(
                     sh.view.lines[y]) + 1e-9))))]
        if wrong:
            out.append(f'shape {sh.num} {sh.name}: lines {wrong[:4]} not drawn at the law\'s width where the '
                       f'geometry draws them ({len(wrong)})')
        g = sh.view.slope()
        want = 1 if sh.num == 0 else 0 if g > roadvocab.PITCH_SLOPE else 2 if g < -roadvocab.PITCH_SLOPE else 1
        if sh.pitch != want:
            out.append(f'shape {sh.num} {sh.name}: pitch {sh.pitch}, the slope {g:+.3f}\'s {want}')
    pitches = ''.join(str(sh.pitch) for sh in road.shapes[:19])
    if pitches != PITCHES:
        out.append(f'the pitches {pitches}, not {PITCHES}')
    # the six lanes (as written): the flat road at a lateral scale widened in three even steps to `six`'s,
    # each line with its other row (x 256 + c in a column c under 128, c - 256 from 128) one road of that
    # width, symmetric, its edges at its border; the lanes at the car's line; the depths at that scale on
    # lines as wide; the car in an outer lane carried to the six lanes' outer lane's centre in even steps
    six, level = vocab.ROAD['six'], roadvocab.View(des.law, roadvocab.FLAT, 0.0)
    move = roadc.HALF * ((1 - 1 / six['lanes']) * round(six['scale'] * roadc.CAR[1]) - 2 / 3 * roadc.CAR[1])
    for k, sh in enumerate(text.shapes[19:], 1):
        f = 1 + k * (six['scale'] - 1) / 3
        hw, wrong = {}, []
        for i, y in enumerate(range(sh.top, 191, 2)):
            line = sh.other[i][128:] + sh.lines[i] + sh.other[i][:128]         # (x -128 to 383)
            xs = [x for x, p in enumerate(line) if p != roadc.SAND]
            want = max(1, int(round(f * des.law.halfwidth(level.lines[y]) + 1e-9)))
            hw[y] = len(xs) / 2
            if line != line[::-1] or len(xs) != 2 * want or xs[-1] + 1 - xs[0] != len(xs) or line[xs[0]] < 0x18:
                wrong.append((y, want))
        if wrong:
            out.append(f'shape {sh.num} {sh.name}: line {wrong[0][0]} with its other row not one road '
                       f'{wrong[0][1]} half wide, its edges at its border ({len(wrong)} lines)')
        if (sh.rows, sh.scroll, sh.pitch) != (8, 64, 1):
            out.append(f'shape {sh.num} {sh.name}: rows {sh.rows}, scroll {sh.scroll}, pitch {sh.pitch}: '
                       'not the flat road\'s 8, 64, 1')
        S = [int(round(f * des.law.scale((roadc.DEPTHS - n) * roadvocab.D0))) for n in range(roadc.DEPTHS)]
        off = roadc.WIDTH_OFF
        if sh.depth[-1] != (roadc.CAR[0], S[-1]) or any(
                not ln or sc != S[n] or abs(hw[ln & ~1] / roadc.HALF - sc) > max(off[0], off[1] * sc)
                for n, (ln, sc) in enumerate(sh.depth)):
            out.append(f'shape {sh.num} {sh.name}: a depth not at the scale {f:.3f} x the law\'s on a line as wide')
        if sh.delta != int(round(k * move / 3)):
            out.append(f'shape {sh.num} {sh.name}: delta {sh.delta}, not {k} / 3 of the six lanes\' {move:.1f}')
    # the cross-section on every line of every shape (as written, the six lanes' with their other rows): the
    # edges at the road's border, `edge` x its half width wide (all of it to 2), the separators where a lane
    # is at least 4 pixels wide, `sep` x it wide (the middle one of an even count twice its half's), each
    # centred within a pixel of its lanes' border, none where the lanes are narrower
    n3, edge, sep = vocab.ROAD['cross_section']
    for sh in text.shapes:
        lanes = six['lanes'] if sh.num == roadc.WIDE[-1] else n3
        for i, y in enumerate(range(sh.top, 191, 2)):
            line = sh.other[i][128:] + sh.lines[i] + sh.other[i][:128] if sh.other else \
                [roadc.SAND] * 128 + sh.lines[i] + [roadc.SAND] * 128        # (x -128 to 383)
            runs = []
            for x, p in enumerate(line):
                if runs and runs[-1][2] == p:
                    runs[-1][1] = x + 1
                else:
                    runs.append([x, x + 1, p])
            road = [x for x, p in enumerate(line) if p != roadc.SAND]
            hw = len(road) // 2
            edges = [(a, b) for a, b, p in runs if p >= 0x18]
            seps = [(a, b) for a, b, p in runs if 0x10 <= p < 0x18]
            e = max(1, min(15, int(round(edge * hw))))
            w = max(1, min(15, int(round(sep * hw))))
            want_edges = [(road[0], road[-1] + 1)] if hw <= 2 else [(road[0], road[0] + e), (road[-1] + 1 - e,
                                                                                                road[-1] + 1)]
            centres = [255.5 + hw * (2 * j / lanes - 1) for j in range(1, lanes)] if hw >= 2 * lanes else []
            widths = [2 * ((w + 1) // 2) if 2 * j == lanes else w for j in range(1, lanes)]
            if edges != want_edges or len(seps) != len(centres) or any(
                    abs((a + b - 1) / 2 - c) > 1 or b - a != wd for (a, b), c, wd in zip(seps, centres, widths)):
                out.append(f'shape {sh.num} {sh.name}: line {y}\'s marks {[(a - 128, b - a) for a, b in edges + seps]} '
                           f'(x, width), not {lanes} lanes\' over half width {hw}: edges {e} wide at its border, '
                           f'separators {w} wide at x {[round(c - 128, 1) for c in centres]}')
                break
    # the off-road classes: the car's half width inside and outside the law's half width at its line (191)
    car = vocab.ROAD['car']
    for what, got, s47 in [('0-18', text.offroad, roadc.CAR[1])] + [(str(sh.num), sh.offroad, sh.depth[-1][1])
                                                                   for sh in text.shapes[19:]]:
        want = (int(round(roadc.HALF * s47 - car)), int(round(roadc.HALF * s47 + car)))
        if got != want:
            out.append(f'the off-road classes of {what} {got}, not the law\'s half width at the car\'s line '
                       f'({roadc.HALF * s47:.1f}) -+ the car\'s {car}: {want}')
    a, (rows, halves) = text.shapes[0], FLAT_ROAD
    flat = [y for y, hw in zip(range(128, 191, 2), halves) if roadvocab.half_width(a.pens_at(y)) != hw]
    if a.rows != rows or flat:
        out.append(f'shape 0: not the flat road on lines {flat[:4]} (rows {a.rows}, the flat road\'s {rows})')
    cs = coursec.read_set(OURS)
    by = {h[1]: h for h in cs.hills}
    for h in cs.hills:
        num, name, pairs = h[:3]
        bad = [f'{s}/{z}' for s, z in pairs if z != 12 - text.shapes[s].rows]
        if bad:
            out.append(f'hill {name}: {bad[:3]}: a horizon not its shape\'s top row\'s (a panorama row hidden)')
        half = re.match(r'(.*)-(in|up|out|down)$', name)
        if not half and name != 'widen' and pairs[-1] != (0, 4):
            out.append(f'hill {name}: ends on {pairs[-1]}, not the flat road (0/4)')
        if half and half.group(2) in ('out', 'down'):
            whole = by[half.group(1)]
            first = by[half.group(1) + ('-in' if half.group(2) == 'out' else '-up')]
            k = len(first[2])
            if h[4:] != (whole[0], k + 1) or first[2] != whole[2][:k] or pairs != whole[2][k:]:
                out.append(f'hill {name}: not the rest of {whole[1]} after {first[1]}\'s {k} pairs')
    return out


def checked(d):
    """coursec.py check on set d as setimage.py runs it (its layouts the
    set's in a blank buffer, the graphic sets' jobs frozen.py's: no ROM)."""
    cs = coursec.read_set(d)
    base = bytearray(BLANK)
    base[layouts.B3:layouts.B3 + layouts.SIZE] = layouts.bank3(d)
    return coursec.check_set(cs, coursec.compile_set(cs), bytes(base), 10, frozen.gfx())


def main(courses=None):
    bad = 0

    def fail(msg):
        nonlocal bad
        bad += 1
        print(f'FAIL: {msg}')

    def say(before, msg):                   # (a section's line, if it failed nothing)
        if bad == before:
            print(msg)

    # cross/'s road: its regions and road.bin; decompile and back
    b0 = bad
    with tempfile.TemporaryDirectory() as tmp:
        for f in golden(roadc, tmp):
            fail(f)
    owned = sum(b - a for _, a, b in roadc.REGIONS)
    say(b0, f'cross/\'s road: {len(roadc.REGIONS)} regions, {owned} bytes (onto a blank buffer, nothing else '
        f'written) {CROSS_REGIONS}; road.bin {CROSS_ROAD}; decompiled and compiled back, its text again (and a '
        f'whole-width line\'s)')
    road = roadc.read_road(os.path.join(OURS, 'road.txt'))
    rep = roadc.check(road)
    big = max(range(roadc.SHAPES), key=lambda s: CROSS_ROOM[1][s])
    say(b0, f'road_load\'s room cross/\'s (road.bin {CROSS_ROOM[0]} bytes, shape {big} the largest expanded, '
        f'{CROSS_ROOM[1][big]}); shape 0 for the pictures the buffer\'s (its scroll moved too); check: cross/\'s '
        f'road {len(rep.errors)} errors, {len(rep.warnings)} warnings')
    if bad > b0:
        for w in rep.errors + rep.warnings:
            print(f'  {w}')
    if courses:
        b0 = bad
        try:
            path = roadc.road_path(courses)
            kind, msgs = judge(roadc, path)
            if kind == 'E':
                fail(f'check on {path}: ' + '; '.join(msgs))
            cdata, _ = roadc.road_bin(roadc.read_road(path)) if kind != 'E' else (b'', 0)
            if os.path.realpath(courses) == os.path.realpath(OURS) and md5(cdata) != CROSS_ROAD:
                fail(f'cross/\'s road.bin {md5(cdata)}, not {CROSS_ROAD} (a change to its road: pin it again once '
                     f'its sheet is looked at)')
            if os.path.realpath(courses) == os.path.realpath(OURS) and msgs:
                fail(f'cross/\'s road: {len(msgs)} warnings (none: its consistency its design\'s): '
                     + '; '.join(msgs[:3]))
            say(b0, f'check: {path} 0 errors, {len(msgs)} warnings; road.bin {md5(cdata)}')
        except roadc.RoadError as e:
            fail(f'{courses}: {e}')
    if courses and os.path.realpath(courses) == os.path.realpath(OURS):
        b0 = bad
        for f in ours_design():
            fail(f)
        say(b0, 'our road\'s design: no depth hidden where its road is seen on a line as wide; the lines the law\'s '
            'widths where the geometry draws them; shape 0 the flat road pair for pair; the pitch the slope\'s; the '
            'six lanes the flat road widened (their other rows its road past the window, their lanes, depths and '
            'deltas); the off-road classes the car\'s half width about the road\'s edge; the hills\' horizons their '
            'tops (no panorama row hidden), the wholes ending on the flat road, the halves the whole\'s')
    # the cases
    with tempfile.TemporaryDirectory() as tmp:
        for f in cases(roadc, tmp, print):
            fail(f)
        roadc.sheet(road, os.path.join(tmp, 'sheet.png'))
        if not os.path.getsize(os.path.join(tmp, 'sheet.png')):
            fail('sheet wrote nothing')
    kinds = [c[3][0] for c in CASES]
    print(f'{len(CASES)} cases ({kinds.count("E")} refused, {kinds.count("W")} warned of, {kinds.count("OK")} '
          f'taken); sheet drawn')
    # the courses take the set's road
    b0 = bad
    with tempfile.TemporaryDirectory() as tmp:
        d = os.path.join(tmp, 'pitch')
        shutil.copytree(OURS, d)
        edit(os.path.join(d, 'road.txt'), PITCH5, PITCH5.replace('1', '2', 1))
        with redirect_stdout(io.StringIO()):
            moved = setimage.image(d, 10)[0]
        if moved[roadc.RECORDS + 16 * 5 + 15] != 2:
            fail(f'setimage.py: shape 5\'s pitch 2 in the set\'s road, {moved[roadc.RECORDS + 16 * 5 + 15]} in '
                 f'the set\'s image')
        d = os.path.join(tmp, 'car')
        shutil.copytree(OURS, d)
        edit(os.path.join(d, 'road.txt'), *CASES[[c[0] for c in CASES].index('the car\'s depth scaled')][1:3])
        rep = checked(d)
        if not any(e.startswith('the road: road.txt:') and 'depth 47 191/150: the car\'s' in e for e in rep.errors):
            fail('coursec.py check: the set\'s road refused by its check (depth 47 191/150), not by the set\'s: '
                 + '; '.join(rep.errors[:3]))
        try:
            with redirect_stdout(io.StringIO()):
                setimage.image(d, 10)
            fail('setimage.py: a set whose road check refuses made an image')
        except SystemExit as e:
            if 'depth 47 191/150' not in str(e):
                fail(f'setimage.py: a set whose road check refuses refused, but not for it: {e}')
        d = os.path.join(tmp, 'twice')
        shutil.copytree(OURS, d)
        edit(os.path.join(d, 'set.course'), 'road road.txt\n', 'road road.txt\nroad road.txt\n')
        for who, f in (('coursec.py', lambda: coursec.read_set(d)), ('roadc.py', lambda: roadc.road_path(d))):
            try:
                f()
                fail(f'{who}: a set naming its road twice taken')
            except (coursec.CourseError, roadc.RoadError) as e:
                if '"road" twice' not in str(e):
                    fail(f'{who}: a set naming its road twice refused, but not for it: {e}')
        d = os.path.join(tmp, 'none')
        shutil.copytree(OURS, d)
        edit(os.path.join(d, 'set.course'), 'road road.txt\n', '')
        os.remove(os.path.join(d, 'road.txt'))
        try:
            coursec.read_set(d)
            fail('coursec.py: a set naming no road (its pictures with no shape 0) taken')
        except coursec.CourseError as e:
            if 'names no road' not in str(e):
                fail(f'coursec.py: a set naming no road refused, but not for it: {e}')
        try:
            roadc.road_path(d)
            fail('roadc.py: a set naming no road taken')
        except roadc.RoadError as e:
            if 'names no road' not in str(e):
                fail(f'roadc.py: a set naming no road refused, but not for it: {e}')
        out, err = os.path.join(tmp, 'none.bin'), io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(err):
            status = roadc.main(['bin', d, out])
        if status != 1 or os.path.exists(out) or 'names no road' not in err.getvalue():
            fail(f'roadc.py bin: a set naming no road: exit {status}, '
                 f'{"a road.bin written" if os.path.exists(out) else "none written"}: {err.getvalue().strip()}')
        try:
            with redirect_stdout(io.StringIO()):
                setimage.image(d, 10)
            fail('setimage.py: a set naming no road made an image')
        except SystemExit as e:
            if 'no road.txt' not in str(e):
                fail(f'setimage.py: a set naming no road refused, but not for it: {e}')
        d = os.path.join(tmp, 'rows')
        shutil.copytree(OURS, d)
        edit(os.path.join(d, 'road.txt'), '(dip2 at 13.869)\n  rows     8', '(dip2 at 13.869)\n  rows     7')
        edit(os.path.join(d, 'road.txt'), '    128      = 14:136\n    130      = 2:112\n    132-134  = 17:130\n', '')
        rep = checked(d)
        if not any('18/4: the horizon 4 with shape 18 (its top row 7) hides -1 rows' in e for e in rep.errors):
            fail('coursec.py check: shape 18 of 7 rows in the set\'s road, its hills\' 18/4 not refused: '
                 + '; '.join(rep.errors[:3]))
        d = os.path.join(tmp, 'flat')
        shutil.copytree(OURS, d)
        edit(os.path.join(d, 'road.txt'), None, lambda t: t.replace(FLAT0, FLAT0_MOVED, 1))
        b5 = coursec.banked(5, 0x8000)
        ours = coursec.compile_set(coursec.read_set(OURS)).parts[b5]
        if coursec.compile_set(coursec.read_set(d)).parts[b5] == ours:
            fail('coursec.py: cross/ with another flat road\'s depths compiles the same pictures (not its road\'s)')
        d = os.path.join(tmp, 'scroll')
        shutil.copytree(OURS, d)
        edit(os.path.join(d, 'road.txt'), None, lambda t: t.replace(SCROLL0, SCROLL0.replace('64', '72'), 1))
        if coursec.compile_set(coursec.read_set(d)).parts[b5] == ours:
            fail('coursec.py: cross/ with the flat road\'s scroll 72 compiles the same pictures (not its road\'s)')
    say(b0, 'the courses take the set\'s road: setimage.py writes it, and refuses it with its check (coursec.py '
        'check\'s); coursec.py check its rows; the pictures its shape 0 (its depths, its scroll); a set naming its '
        'road twice refused, naming none refused (roadc.py, its bin, setimage.py, coursec.py: its pictures with no '
        'shape 0)')
    # the mutants
    b0 = bad
    caught = 0
    with tempfile.TemporaryDirectory() as tmp:
        for what, path, old, new in MUTANTS:
            if path == BUILD:
                rc = module(ROADC, 'roadc_mutant')
                rc.build = module(BUILD, 'build_mutant', old, new)
            else:
                rc = module(ROADC, 'roadc_mutant', old, new)
            try:
                found = golden(rc, tmp) or cases(rc, tmp)
            except Exception as e:              # (a mutant may break the compiler outright)
                found = [f'{type(e).__name__}: {e}']
            if found:
                caught += 1
            else:
                fail(f'mutant "{what}" not caught')
    say(b0, f'{caught} of {len(MUTANTS)} mutants caught (roadc.py\'s compiler and check, build.py\'s encoder)')
    if bad:
        raise SystemExit(f'road_test.py: {bad} failed')
    print('road_test.py: all as expected')


if __name__ == '__main__':
    if len(sys.argv) not in (1, 2):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
