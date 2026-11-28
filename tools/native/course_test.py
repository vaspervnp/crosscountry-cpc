#!/usr/bin/env python3
"""The courses' compiler (tools/native/coursec.py; COURSES.md), in seconds:

  - cross/ decompiled (the cases' base: cross/'s set image, setimage.py's
    at TIME_PLUS 0, decompiled into the decompiled vocabulary, see/drive
    pairs, profiles and sequences, the image's colours, the fades' steps,
    the hills by the decompiled names; its road and its other texts
    cross/'s) compiled onto a blank image is
    cross/'s set image, region by region (coursec.py REGIONS: every byte
    written); course.py's lists (each to its terminator: bank 3's free
    bytes no stage's) are the compiler's; with stage 1's pictures 3 bytes
    longer, cv_step's and stage_step's literals follow stage_table's table (the fork's
    lists moved);
  - check: no errors and no warnings on cross/ decompiled; no errors on
    COURSES;
  - the cases: each edit to cross/ decompiled refused (a CourseError, or
    one of check's errors) with its reason, warned of by check's play, or
    taken (no error: bank 3's free bytes E's; its blocks check's). They
    edit cross/ decompiled by its literal lines (`   304 drive L 57`,
    `time     85 83 81`, ...), so a change to cross/ re-bases them: their anchors, and the words that quote them, found
    again by hand. The room cases (the hills, bank 3's lists, bank 5's
    profiles and fades, base 1's stage area, the disc, base 1's resident
    lists) follow the base's own room: each edit made from what the base's
    compile takes there (Room), just past the engine's room (ROOMS:
    course.py's and frozen.py's numbers, not coursec.py's, so that a limit
    of coursec.py's a byte off is told by its case), 1 byte past where the
    records allow (4 bytes an object or a drive, 3 a picture, 2 a hill's
    pair; bank 5's records all even: 2 past), the disc a sector past (each
    stage it takes a sector longer a byte into it), the resident lists past
    CASE_ROOM's fixed 175; their words computed to match;
  - plan draws (a PNG);
  - our own vocabulary (cross/: design_b.py's layouts with vocab.py's
    pictures, hills and inks): coursegen.py writes cross/ as it is, byte for
    byte; cross/'s set image is CROSS_IMG (setimage.py's, TIME_PLUS 10:
    make's set.img; a change to cross/, the compiler or the vocabulary's
    generators moves it, and is pinned again once looked at); check finds
    no errors and no warnings on it; its image decompiles and compiles back
    to it (onto a blank image region
    by region, and whole); its compiled bytes read back against the text,
    the text parsed here on its own (not by coursec.read_set) and the
    pictures drawn afresh by the vocabulary (coursevocab.Pictures): each
    stage's and the fork's drives, in order; its pictures, in order, at
    their places (a `bend` line's `lead` before its drive where the way or
    the class changes, from the drive before; a `see` line's at its own),
    each as the player sees it (its sequence's profiles, mirrored by the
    view) the change the text makes there, ending at the horizon its way's
    whole bend (gain x (60 / R)^radius pixels); the sequences laid out
    entries, exits, S's, same-way, by class, each a change the text makes,
    once, the profiles the same shared; the hills' pairs as written (`=
    other from K` the other's from the K-th); each fade its steps, a channel
    a level a step toward the next stage's inks, the lit marks the first
    stage's till half way, the last the next stage's own, the sky on none of
    the sprites' inks where another would do; each picture sequence begins
    on what the change leaves (its first profile within a few pixels of the
    bend before it) and ends on its bend's whole picture; and OUR_CASES
    (edits to cross/) are each refused, warned of or taken for their reason.

No ROM read: cross/ decompiled, its cases, COURSES and cross/ checked as
setimage.py checks a set (the set's layouts, layouts.py's, and frozen.py's
graphic sets' jobs), coursegen.py's own check the same; course.py's lists
and the moved ones compiled onto cross/'s set image; the rest of our
vocabulary's checks on that image.

Usage: course_test.py [--ours] [COURSES]
"""
import io
import os
import re
import shutil
import sys
import tempfile
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
import course  # noqa: E402
import coursec  # noqa: E402
import frozen  # noqa: E402

OURS = os.path.join(HERE, 'courses', 'cross')     # (our own vocabulary: coursegen.py with vocab.py)
CROSS_IMG = 'e385413d'                              # (--ours: cross/'s set image, setimage.py's at TIME_PLUS 10:
                                                    # make's build/native/set.img's md5)

# the room the resident lists' case is checked against: base 1's (coursec.py
# resident_room) moves with every change to its code (our own logic's
# steps), which the case's edit (made from the base's resident bytes,
# resident_past) would have to follow: the case holds the check to a fixed
# room, and its edit 1 byte past it
CASE_ROOM = {'base 1\'s resident lists': (175, 'the case\'s room')}

# the rooms the room cases are made against: the engine's, by numbers of the test's own (course.py's, which lays
# the lists out for the build, and frozen.py's), not coursec.py's, so that a limit of coursec.py's a byte off is
# told by its case
ROOMS = {
    'bank 3': course.LIST_END - frozen.LAYOUTS[1],      # bank 3's lists: from the layouts' end to LIST_END
    'bank 5': 0xBEF4 - 0x8000,                          # bank 5's profiles and fades: below the sequences' table
    'stage': course.STAGE_AREA,                         # base 1's stage area
    'hills': course.SHAPES - course.SHAPE_SEQS - 2,     # shape_seqs's words 1-29 and their pairs: to the shapes
    'disc': [course.SECTORS] * (course.STAGES_END - course.STAGES_TRACK),     # tracks 12-15, sectors each
}


def records(a, n, item):
    """A run of n objects from a, a unit apart (4 bytes each, in bank 3 and the stage's block): the room cases'."""
    return f'{a:6d}-{a + n - 1} every 1: {item}'


def fill(n):
    """The least m >= n bytes that 4-byte records (objects, drives) and at most three 3-byte ones (pictures)
    make: -> (fours, threes, m)."""
    m = n
    while 3 * (-m % 4) > m:
        m += 1
    return (m - 3 * (-m % 4)) // 4, -m % 4, m


def fits(sectors, tracks):
    """The stages' lists on the disc as course.py lays them: the largest first, each within a track."""
    free = list(tracks)
    for n in sorted(sectors, reverse=True):
        t = next((t for t, left in enumerate(free) if left >= n), None)
        if t is None:
            return False
        free[t] -= n
    return True


class Room:
    """The base's room as its compile has it (cross/ decompiled's: the room cases' edits are made from it), and
    the room cases' notes (each its bytes, past its room by how many, and its records)."""
    def __init__(self, d, cs, img):
        self.dir, self.notes = d, []
        self.bank3, self.bank5, self.hills = img.bank3_used, img.bank5_low, img.hills_used
        self.blocks = coursec.stage_sizes(img)
        self.resident = sum(len(img.lists[(k, kind)][1]) for k in (0, 15) for kind in (0, 1))
        self.files = [os.path.basename(st.path)[:-len('.course')] for st in cs.stages]
        self.names = [st.name for st in cs.stages]
        self.profiles = len(cs.profiles)
        self.fades = [(f'  fade {cs.stages[k].name} {"LR"[b]}\n', len(steps)) for k, b, steps, _ in cs.fades]

    def line(self, f, pattern):
        """The base's file f's first line matching pattern: an edit's anchor."""
        m = re.search(pattern, open(file_of(self.dir, f)).read(), re.M)
        assert m, f'{f}: no line {pattern!r}'
        return m.group(0)

    def grow(self, f, n, drives=False):
        """Stage file f n bytes longer (at the least, fill's): objects (drives: straight drives after its last)
        and pictures (its first `see` line again: shown again at its own place, check's play warns of the jump,
        no error) -> ([(file, old, new)], bytes, its records)."""
        fours, threes, m = fill(n)
        edits = []
        if fours and drives:
            end = self.line(f, r'^ *\d+ drive end$')
            last = max(int(x) for x in re.findall(r'^ *(\d+) drive (?!end)', open(file_of(self.dir, f)).read(),
                                                  re.M))
            assert last + fours < int(end.split()[0])
            edits.append((f, end, ''.join(f'{last + 1 + i:6d} drive straight\n' for i in range(fours)) + end))
        elif fours:
            edits.append((f, '\nobjects\n', '\nobjects\n' + records(1, fours, 'R sign 0') + '\n'))
        if threes:
            first = self.line(f, r'^ *\d+ see [LR] \S+$')
            edits.append((f, f'\n{first}\n', f'\n{first}' * (threes + 1) + '\n'))
        what = [f'{fours} {"drive" if drives else "object"}{"s" * (fours > 1)}'] * bool(fours) + \
            [f'{threes} picture{"s" * (threes > 1)}'] * bool(threes)
        return edits, m, ', '.join(what)

    def note(self, what, used, m, room, records):
        self.notes.append(f'{what} {used} + {m} of {room} ({used + m - room} past: {records})')


def case(name, edits, want):
    """A case of edits [(file, old, new)]: CASES' shape."""
    return (name, *edits[0], want, edits[1:])


# the room cases: each a function of the base's room (Room), made in main once the base is
def hills_past(r):
    """The hills a byte past shape_seqs's room: pairs (2 bytes each) on hill 1, and where that leaves a byte a hill
    of another's bytes (`= other [from K]`) given its own pair (3, its #FF)."""
    n, edits, what, m = ROOMS['hills'] + 1 - r.hills, [], [], 0
    if n % 2 and n > 1:
        line = r.line('set', r'^ +\d+ +\S+ += \S+( from \d+)?$')
        edits.append(('set', line, re.sub(r'= .*$', '0/4', line)))
        what.append(f'{line.split()[1]} its own pair')
        m = 3
    pairs = -(-(n - m) // 2)                    # (1 byte to go: a pair, 2)
    if pairs:
        one = r.line('set', r'^ +1 +\S+( +\d+/\d+)+$')
        edits.insert(0, ('set', one, one + ' 0/4' * pairs))
        what.insert(0, f'{pairs} pairs on hill 1')
    m += 2 * pairs
    r.note('the hills', r.hills, m, ROOMS['hills'], ', '.join(what))
    return case('the hills past shape_seqs', edits, ('E', f'the hill sequences take {r.hills + m} bytes'))


def bank3_past(r):
    """Bank 3's lists a byte past their room: stage 1's objects and pictures."""
    edits, m, what = r.grow(r.files[0], ROOMS['bank 3'] + 1 - r.bank3)
    r.note('bank 3', r.bank3, m, ROOMS['bank 3'], what)
    return case('bank 3 past its room', edits, ('E', f'bank 3: the lists take {r.bank3 + m} bytes'))


def bank5_past(r):
    """Bank 5's profiles and fades past their room: profiles (80 bytes each) and fade steps (6 each), bytes all
    even (the 20 fades' counts too: each fork stage's L and R once), so 2 past where the room left is even: 1
    past no set makes (at > SEQ_TABLE and at > SEQ_TABLE + 1 the same on every set)."""
    n = ROOMS['bank 5'] + 1 - r.bank5
    n += n % 2
    a = min(n // 80, coursec.PROFILE_N - r.profiles)
    while (n - 80 * a) % 6:
        a -= 1
    steps, edits = (n - 80 * a) // 6, []
    assert a >= 0
    if a:
        edits.append(('profiles', None, '\n'.join(f'{r.profiles + k}: 0*80' for k in range(a))))
    for head, have in r.fades:
        k = min(steps, 31 - have)               # (a fade's steps 1-31)
        if k:
            edits.append(('set', head, head + '    00 00 00 00 00 00\n' * k))
            steps -= k
    assert not steps and edits
    r.note('bank 5', r.bank5, n, ROOMS['bank 5'], f'{a} profiles, {(n - 80 * a) // 6} fade steps')
    return case('bank 5 past its room', edits, ('E', f'bank 5: the profiles and fades take {r.bank5 + n} bytes'))


def stage_past(r):
    """Base 1's stage area a byte past: stage 1's objects and pictures."""
    edits, m, what = r.grow(r.files[0], ROOMS['stage'] + 1 - r.blocks[0])
    r.note(f'stage {r.names[0]}', r.blocks[0], m, ROOMS['stage'], what)
    return case('a stage past base 1\'s area', edits,
                ('E', f'its lists take {r.blocks[0] + m} bytes, past base 1\'s stage area'))


def disc_past(r):
    """The disc a sector past its room: a stage a sector longer at a time (the one the fewest bytes take there,
    within the stage area), till the stages' lists don't fit the disc as course.py lays them; then each that
    the disc doesn't fit without left out (each stage left a byte short of its last sector, the disc fits);
    each stage a byte into its last sector where its records allow."""
    sec = lambda b: -(-b // 512)
    want = [sec(b) for b in r.blocks]
    step = lambda k: 512 * want[k] + 1 - max(r.blocks[k], 512 * (want[k] - 1) + 1)    # (bytes to a sector more)
    order = []
    while fits(want, ROOMS['disc']):
        k = min((k for k in range(len(want)) if 512 * want[k] + 1 <= ROOMS['stage']), key=step)
        want[k] += 1
        order.append(k)
    for k in order:                             # (each needed: the disc fits a sector short)
        want[k] -= 1
        if not fits(want, ROOMS['disc']):
            continue
        want[k] += 1
    assert not fits(want, ROOMS['disc']) and all(fits(want[:k] + [want[k] - 1] + want[k + 1:], ROOMS['disc'])
                                                 for k in range(len(want)) if want[k] > sec(r.blocks[k]))
    edits, what = [], []
    for k in range(len(want)):
        if want[k] > sec(r.blocks[k]):
            e, m, w = r.grow(r.files[k], 512 * (want[k] - 1) + 1 - r.blocks[k])
            edits += e
            what.append(f'{r.names[k]} {r.blocks[k]} + {m} ({w})')
    r.notes.append(f'the disc {sum(want)} of {sum(ROOMS["disc"])} sectors, a stage\'s within a track: '
                   + '; '.join(what))
    return case('the disc past its 36 sectors', edits, ('E', 'the disc: the stages'))


def resident_past(r):
    """Base 1's resident lists (stage 1's and the fork's pictures and drives) a byte past CASE_ROOM's: stage 1's
    drives and pictures."""
    name = 'base 1\'s resident lists'
    room = CASE_ROOM[name][0]
    edits, m, what = r.grow(r.files[0], room + 1 - r.resident, drives=True)
    r.note('base 1\'s resident lists', r.resident, m, room, what)
    return case(name, edits, ('E', f'take {r.resident + m} bytes, {r.resident + m - room} more than it has ({room}'))


# the cases' base: cross/ decompiled (decompiled()). The cases edit it
# by its literal lines, so a change to cross/ re-bases them (their anchors and words found again by hand); the room
# cases (functions of the base's room: Room) follow its room as its compile has it (on cross/ today bank 3's lists
# 10,752 of 13,958 bytes, bank 5's profiles (106) and fades 9,460 of 16,116, the hills 290 of 399, the disc 29 of 36
# sectors (every stage 2 but 3a's 1: 365 bytes), stage 1's lists 709 of base 1's 1,536, its resident lists 168)
# (name, file, old text, new text (None: the line out), expected: ('E', word) a refusal,
# ('W', word) a warning, ('OK', '') taken with no error[, more edits]; or a room case's function of the base's room)
CASES = [
    ('a radius under 8', 's00_1', '   304 drive L 57', '   304 drive L 4', ('E', 'radius 4: at least 8')),
    ('no straight before the end', 's00_1', '  1628 drive straight', None,
     ('E', 'the last drive before its end is straight')),
    ('the drives\' end before the fork', 's00_1', '  2048 drive end', '  1900 drive end',
     ('E', '"drive end" at 1948 or later')),
    ('the pictures\' end before the fork', 's00_1', '  2029 see end', '  1940 see end',
     ('E', 'it starts stage 1\'s lists again')),
    ('a sequence that isn\'t', 's00_1', '   286 see L gentle-out', '   286 see L wiggle',
     ('E', 'no sequence \'wiggle\'')),
    ('a hill that isn\'t', 's00_1', '   565 hill dip3 rate 3', '   565 hill dip9 rate 3', ('E', 'no hill \'dip9\'')),
    ('an object past the fork', 's00_1', '  1920 R fork', '  1960 R fork', ('E', 'object at 1960: past the fork')),
    ('the fork\'s sign on a goal', 's10_A', '  1921 R lodge', '  1920 R fork\n  1921 R lodge',
     ('E', 'the fork\'s sign on a goal\'s stage')),
    ('another stage\'s family', 's00_1', '    23 L palm', '    23 L oak', ('E', 'oak is not stage 1\'s')),
    ('a family its set has not loaded', 's02_2b', '    63 L poster', '    63 L farm', ('E', 'farm at 63 comes out')),
    ('an arch outside a zone', 's01_2a', '   560 arches', None, ('E', 'an arch outside an arch zone')),
    ('a graphic set that isn\'t', 's00_1', '  1880 set 17', '  1880 set 31', ('E', 'graphic set 31: there are 31')),
    ('a sign of a fifth kind', 's00_1', '   234-284 every 10: R sign 2', '   234-284 every 10: R sign 4',
     ('E', 'a sign kind 4')),
    ('a way that isn\'t', 's00_1', '   304 drive L 57', '   304 drive raw 03 57', ('E', 'way 03')),
    ('the gate in a list', 's00_1', '    23 L palm', '    23 raw 0B 00', ('E', 'type 11: not a course\'s')),
    ('stage 1 bending at 0', 's00_1', '   286 see L gentle-out', '     0 see L gentle\n   286 see L gentle-out',
     ('E', 'a bend or hill at 0')),
    ('a time past 99', 's00_1', 'time     85 83 81', 'time     85 100 81', ('E', 'a time in seconds 100')),
    ('a colour past $3F', 's00_1', 'colours  3B 2F', 'colours  40 2F', ('E', 'a colour byte 40')),
    ('a run of part steps', 's00_1', '   234-284 every 10', '   234-285 every 10', ('E', 'not whole steps of 10')),
    ('a line not understood', 's00_1', 'route    00', 'route    00\nmountains 3', ('E', 'not understood here')),
    ('a fade not ending on its stage\'s colours', 'set', '    3E 2D 25 2A 3F 2A\n  fade 1 R',
     '    3E 2D 25 2A 3F 2B\n  fade 1 R', ('E', 'not 2a\'s colours')),
    ('a fade twice', 'set', '  fade 4d R', '  fade 4d L', ('E', 'fade 4d L twice')),
    ('a profile that isn\'t', 'set', '   0 gentle       L  0-11', '   0 gentle       L  0-11 250',
     ('E', 'profile 250: there are 106')),
    ('a gap in the sequences', 'set', '   9 double-a', '  10 double-a', ('E', 'numbered 0-9 without a gap')),
    ('a hill left out', 'set', '  26 dip3-out     = dip3 from 4', None, ('E', 'the hills are numbered 1-29')),
    # the room cases (on cross/ today: the hills 55 pairs more, 400 bytes; bank 3 801 objects and a picture,
    # 13,959; bank 5 83 profiles and 3 fade steps, 16,118; stage 1 207 objects, 1,537; the disc 2a, 3a, 3b, 4b,
    # 4c and C a sector longer, 35 of the 36 sectors but a stage's within a track, a sector left on three
    # tracks; the resident lists 2 drives, 176)
    hills_past,
    bank3_past,
    bank5_past,
    stage_past,
    disc_past,
    resident_past,
    # check's play: warned, not refused
    ('a drive the other way', 's00_1', '   304 drive L 57', '   304 drive R 57',
     ('W', 'the picture bends the other way')),
    ('a hill into the fork', 's11_B', '  1574 hill dip2 rate 3', '  1574 hill dip2 rate 3\n  1900 hill dip3 rate 7',
     ('W', 'stage B: at top speed the fork cuts a hill')),
    ('objects too close', 's00_1', '   554 R palm', '   554-573 every 1: R palm', ('W', 'objects out more than')),
    ('signs of two kinds at once', 's00_1', '   632-682 every 10: R sign 2', '   632-682 every 10: R sign 2\n'
     '   690 L sign 1', ('W', 'sign 1 at 690 while sign 2\'s are out')),
    ('an arch on a hill', 's01_2a', '   704 hill crest1 rate 4',
     '   580 hill rise3-up rate 5\n   704 hill crest1 rate 4', ('W', 'is out on a hill')),
    ('a fork\'s record past its gate', 'set', '  2025 see end', '   450 see L gentle\n  2025 see end',
     ('W', 'never reached')),
    ('a picture still running at the fork', 's00_1', '  2029 see end', '  1935 see L standard\n  2029 see end',
     ('E', 'still running at 1948')),
    ('the fork\'s picture running at its gate', 'set', '   345 see R medium-out', '   400 see R medium-out',
     ('E', 'still running at 416')),
    ('scenery after set 17', 's00_1', '  1920 R fork', '  1900 1905 1910: L palm\n  1920 R fork',
     ('E', 'while the sets have no family in (the sprite tiles\' last load: set 17')),
    ('the fork\'s sign before set 17', 's00_1', '  1880 set 17', '  1925 set 17',
     ('E', 'the fork\'s sign at 1920 comes out')),
    ('a hill holding set 17 past the fork', 's00_1', '  1692 hill crest3 rate 4', '  1850 hill dip3 rate 7',
     ('E', 'the fork\'s sign at 1920 comes out')),
    ('a horizon past the engine\'s', 'set', '   3 rise1        11/7 11/7 11/7 11/7',
     '   3 rise1        11/7 11/7 11/7 11/200', ('E', 'hides 193 rows')),
    ('a horizon short of the engine\'s', 'set', '   1 widen        19/4', '   1 widen        19/3',
     ('E', 'hides -1 rows')),
    ('a layout past the frames', 's00_1', '    23 L palm', '    23 L $F4', ('E', 'past the 248 frames')),
    ('six lanes into the fork', 's04_3b', '  1506 hill dip3 rate 4',     # (a widening, no narrowing after it:
     '  1506 hill dip3 rate 4\n  1800 hill widen rate 5', ('E', 'six lanes at the fork')),    # cross/ has neither)
    ('a time past 99 with TIME_PLUS', 's00_1', 'time     85 83 81', 'time     85 95 81',
     ('E', 'with make\'s TIME_PLUS 10, 105')),
    # the worst over every speed, a loop late, the bends' outside
    ('a picture taken below top speed by the fork', 's00_1', '  2029 see end', '  1946 see L standard\n  2029 see end',
     ('E', '"see" at 1946: its 12 steps')),
    ('a picture taken below top speed a unit later', 's00_1', '  2029 see end',
     '  1947 see L standard\n  2029 see end', ('E', '"see" at 1947: its 12 steps')),
    ('a picture a loop late on the outside of a bend', 's00_1', '  2029 see end',
     '  1911 see L standard\n  2029 see end', ('E', '"see" at 1911: its 12 steps (its profiles but the first, '
                                                 'and #FF) done by 1954.7'),
     [('s00_1', '  2048 drive end', '  1890 drive L 40\n  1946 drive straight\n  2048 drive end')]),
    ('a picture a loop late on the straight', 's00_1', '  2029 see end', '  1911 see L standard\n  2029 see end',
     ('E', '"see" at 1911: its 12 steps (its profiles but the first, and #FF) done by 1948.2')),
    ('the fork\'s picture a loop late at its gate', 'set', '   345 see R medium-out',
     '   379 see R medium-out', ('E', '"see" at 379: its 12 steps')),
    ('scenery out when set 17 loads', 's00_1', '  1920 R fork', '  1866 1872 1878: L palm\n  1920 R fork',
     ('E', 'palm at 1866 still out')),             # (a line's first)
    ('a bend line without pictures', 's00_1', '   304 drive L 57', '   304 bend L 57',
     ('E', 'the set has no "pictures"')),
    ('scenery out when a set loads mid-stage', 's00_1', '  1156 hill crest1 rate 3',
     '   990 set 17\n  1000 set 2\n  1156 hill crest1 rate 3', ('E', 'palm at 975 still out')),
    ('bank 3\'s free bytes no stage\'s', 's00_1', '   293 303 312 322 331 341 351: R palm', None, ('OK', ''),
     [('s14_E', '   384-429 every 15: R blossom', None), ('s14_E', '   614-659 every 15: L blossom', None)]),
]


# edits to OURS[0] (our own vocabulary), as CASES
OUR_CASES = [
    ('a bend of no way', 's00_1', '   304 bend L 57', '   304 bend X 57', ('E', '\'X\': L or R')),
    ('a bend whose picture starts before 0', 's00_1', '   304 bend L 57', '    10 bend R 50\n    80 bend straight\n'
     '   304 bend L 57', ('E', 'its picture 18 units before it, before 0')),
    ('a sky not an ink', 's00_1', 'inks     pastel-magenta', 'inks     pastel-magent', ('E', '\'pastel-magent\' is no CPC ink')),
    ('marks neither white nor none', 's00_1', 'pastel-blue white bright-white white', 'pastel-blue white yellow white',
     ('E', 'lit marks yellow')),
    ('marks none', 's00_1', 'pastel-blue white bright-white white', 'pastel-blue white pastel-blue white', ('OK', '')),
    ('a sky the horizon is drawn in', 's00_1', 'inks     pastel-magenta', 'inks     bright-cyan',
     ('W', 'its horizon is drawn with it too')),
    ('a fade of no steps', 'set', '  fade 1 L 8', '  fade 1 L 0', ('E', 'a fade\'s steps 0')),
    ('a fade generated from colour bytes', 's00_1',
     'inks     pastel-magenta pastel-yellow pastel-blue white bright-white white', 'colours  3B 2F 25 2A 3F 2A',
     ('E', 'generated from the stages\' inks')),
    ('pictures and profiles both', 'set', 'pictures\n', 'profiles profiles.txt\npictures\n',
     ('E', 'not both')),                        # (refused before the file is read: cross/ has none)
    ('a class drawn under radius 8', 'set', 'tight 47 52', 'tight 4 52', ('E', 'radii 8-255')),
    ('classes not rising', 'set', 'tight 47 52  open 60 255', 'tight 47 255  open 60 52', ('E', 'limits rising')),
    ('pictures past bank 5\'s table', 'set', 'tight 47 52  open 60 255', 'hairpin 42 44  tight 47 50  medium 54 58  open 64 255',
     ('E', 'the sequences\' table and sequences take'), [('set', '  steps      12 ', '  steps      7  ')]),
    ('pictures past bank 5\'s profiles', 'set', '  steps      12 ', '  steps      23 ',
     ('E', 'the pictures: 205 profiles, at most 204')),
    ('a picture naming no change', 's00_1', '   304 bend L 57', '   286 see L wiggle\n   304 drive L 57',
     ('E', 'no sequence \'wiggle\'')),
    ('a picture naming a change, by hand', 's00_1', '   304 bend L 57', '   286 see L tight\n   304 drive L 57',
     ('OK', '')),
    ('a hill from past its end', 'set', 'crest1-out   = crest1 from 6', 'crest1-out   = crest1 from 40',
     ('E', 'it has 7 pairs')),
    ('colours and inks', 's00_1', 'inks     pastel-magenta', 'colours  38 2F 2A 29 3F 29\ninks     pastel-magenta',
     ('E', 'the stage\'s colours a second time')),
    ('a fade of one step, a channel two levels off', 'set', '  fade 2b L 8', '  fade 2b L 1', ('OK', '')),
    ('a picture before the bend before drives', 's00_1', '   304 bend L 57', '   304 bend L 57\n   308 bend R 51',
     ('W', 'its picture starts at 290 (18 before it), before the bend before it drives (at 304)')),
    ('a picture held back by the one before', 's00_1', '   304 bend L 57', '   304 bend L 57\n   325 bend R 51',
     ('W', 'its picture (at 307) held back to 312')),
    ('a lead not the change\'s from', 'set', '  lead       18', '  lead       16', ('W', 'lead 16, from 18')),
]


def edit(path, old, new):
    text = open(path).read()
    if old is None:
        text = text.rstrip('\n') + '\n' + new + '\n'
    else:
        assert old in text, f'{os.path.basename(path)}: {old!r} not there'
        k = text.index(old)
        if new is None:                         # (its line out)
            a = text.rfind('\n', 0, k) + 1
            b = text.index('\n', k) + 1
            text = text[:a] + text[b:]
        else:
            text = text[:k] + new + text[k + len(old):]
    open(path, 'w').write(text)


def judge(setdir):
    """('E', [messages]) refused, or ('W', [warnings]) taken: checked as
    setimage.py checks a set (its layouts, frozen.py's jobs, TIME_PLUS 10),
    not against a ROM."""
    try:
        cs = coursec.read_set(setdir)
        img = coursec.compile_set(cs)
    except coursec.CourseError as e:
        return 'E', [str(e)]
    import frozen
    import layouts
    base = bytearray(0x40000)
    try:
        base[layouts.B3:layouts.B3 + layouts.SIZE] = layouts.bank3(setdir)
    except layouts.LayoutsError as e:
        return 'E', [str(e)]
    rep = coursec.check_set(cs, img, bytes(base), 10, frozen.gfx())
    return ('E', rep.errors) if rep.errors else ('W', rep.warnings)


def file_of(setdir, name):
    return os.path.join(setdir, {'set': 'set.course', 'profiles': 'profiles.txt'}.get(name, name + '.course'))


def text_section(path, name):
    """A set file's section, read here on its own (not by coursec.read_set):
    its indented lines' words, the comments out."""
    out, on = [], False
    for raw in open(path):
        line = raw.split('#', 1)[0].rstrip()
        if line.strip():
            if not line[0].isspace():
                on = line.split() == [name]
            elif on:
                out.append(line.split())
    return out


def text_lists(lines, klass, lead, classes):
    """A stage's (or the fork's) `bends` lines, parsed here on their own:
    its drives in order (distance, way: L 2, R 1, straight 0, the end #FF,
    radius), its pictures in order of distance (distance, the change as the
    player sees it: (from, to), each None (straight) or (way, class); the
    `see end` last as (distance, None)): a `bend` line's where its way or
    class changes, `lead` before it, from the drive before (`bend` or
    `drive`); a `see` line's at its place, its sequence the way it says."""
    import coursevocab
    flip = lambda x: x and ('R' if x[0] == 'L' else 'L', x[1])
    drives, pics, end, prev = [], [], [], None
    for t in lines:
        d = int(t[0])
        if t[1:] == ['drive', 'end']:
            drives.append((d, 0xFF, 0))
        elif t[1:] == ['see', 'end']:
            end.append((d, None))
        elif t[1] == 'see' and len(t) == 4 and t[2] in 'LR':
            a, b = coursevocab.parse_change(t[3], classes)
            if t[2] != (b or a)[0]:             # (its way: the bend it ends in, or leaves)
                a, b = flip(a), flip(b)
            pics.append((d, (a, b)))
        elif t[1] in ('bend', 'drive') and (t[2:] == ['straight'] or len(t) == 4 and t[2] in ('L', 'R')):
            cur = None if t[2] == 'straight' else (t[2], klass(int(t[3])))
            drives.append((d, {'L': 2, 'R': 1}[t[2]] if cur else 0, int(t[3]) if cur else 0))
            if t[1] == 'bend' and cur != prev:
                pics.append((d - lead, (prev, cur)))
            prev = cur
        else:
            raise ValueError(f'{" ".join(t)}: not a line this test reads')
    return drives, sorted(pics, key=lambda p: p[0]) + end


def text_key(path, key):
    """A set file's `key` line's words (a stage's `inks`), read here on its own."""
    for raw in open(path):
        t = raw.split('#', 1)[0].split()
        if t and t[0] == key and not raw[0].isspace():
            return t[1:]
    return None


def rom_lists(xrom, k):
    """Stage k's (15: the fork's) pictures and drives as the ROM has them
    (stage_table's lists in bank 3): [(distance, byte)] to the #FF, [(distance,
    way, radius)] to the #FF."""
    w = lambda a: xrom[a] | xrom[a + 1] << 8
    p, views = coursec.banked(3, w(coursec.STAGE_TABLE + 8 * k)), []
    while not views or views[-1][1] != 0xFF:
        views.append((w(p), xrom[p + 2]))
        p += 3
    p, drives = coursec.banked(3, w(coursec.STAGE_TABLE + 8 * k + 2)), []
    while not drives or drives[-1][1] != 0xFF:
        drives.append((w(p), xrom[p + 2], xrom[p + 3]))
        p += 4
    return views, drives


def rom_seq(xrom, i):
    """Sequence i's profiles as the ROM has them (bank 5's table at $BEF4,
    profile p at $8000 + 80p), and their numbers."""
    w = lambda a: xrom[a] | xrom[a + 1] << 8
    a, ps = coursec.banked(5, w(coursec.banked(5, coursec.SEQ_TABLE) + 2 * i)), []
    while xrom[a] != 0xFF:
        ps.append(xrom[a])
        a += 1
    base = coursec.banked(5, coursec.PROFILES)
    return [[v - 256 if v > 127 else v for v in xrom[base + 80 * q:base + 80 * q + 80]] for q in ps], ps


def ours_image(setdir):
    """A set's image as the build makes it (setimage.py, TIME_PLUS 10: make's set.img), behind a copier header
    as a ROM file's (the vocabulary's checks read it so: the set's places are its)."""
    import setimage
    with redirect_stdout(io.StringIO()):
        return bytes(coursec.HEADER) + setimage.image(setdir, 10)[0]


def decompiled(tmp):
    """cross/ decompiled, the cases' base (tmp/base): cross/'s set image (setimage.py's at TIME_PLUS 0: its times
    its own) decompiled into the decompiled vocabulary (coursec.py decompile: see/drive pairs, profiles and
    sequences, the image's colours, the fades' steps, the hills by the decompiled names), its road cross/'s
    (`road road.txt`: a set names its road) and the texts coursec.py doesn't write cross/'s (checked as cross/
    is). -> (its directory, the image)."""
    import setimage
    d = os.path.join(tmp, 'base')
    with redirect_stdout(io.StringIO()):
        img = setimage.image(OURS, 0)[0]
    coursec.write_set(coursec.decompile(img), d)
    for f in ('road.txt', 'hiscores.txt', 'sizes.txt', 'layouts.txt', 'traffic.txt', 'physics.txt'):
        shutil.copy(os.path.join(OURS, f), d)
    edit(file_of(d, 'set'), 'profiles profiles.txt\n', 'profiles profiles.txt\nroad     road.txt\n')
    return d, img


def main(courses=None):
    bad = 0                                 # (no ROM read: on cross/'s set image, checked as setimage.py checks)

    def fail(msg):
        nonlocal bad
        bad += 1
        print(f'FAIL: {msg}')

    def say(before, msg):                   # (a section's line, if it failed nothing)
        if bad == before:
            print(msg)

    # base 1's room for the resident lists, read from the build's core.sym, as coursec.py
    # has it for a tree with no build (RESIDENT_AS_BUILT: its cases hold the check to CASE_ROOM)
    room, where = coursec.resident_room()
    if where == 'the build\'s core.sym' and room != coursec.RESIDENT_AS_BUILT:
        fail(f'base 1\'s resident lists\' room {room} ({where}), coursec.py\'s RESIDENT_AS_BUILT '
             f'{coursec.RESIDENT_AS_BUILT}: as built again')

    with tempfile.TemporaryDirectory() as tmp:
        # cross/ decompiled (the cases' base) is cross/'s set image, region by region (compiled onto a blank
        # image: every byte the compiler's)
        b0 = bad
        base, ximg = decompiled(tmp)
        cs = coursec.read_set(base)
        img = coursec.compile_set(cs)
        blank = img.apply(bytes(len(ximg)))
        for name, a, b in coursec.REGIONS:
            if blank[a:b] != ximg[a:b]:
                fail(f'cross/ decompiled: {name}: {sum(1 for x, y in zip(blank[a:b], ximg[a:b]) if x != y)} '
                     f'bytes not cross/\'s')
        owned = sum(b - a for _, a, b in coursec.REGIONS)
        say(b0, f'cross/ decompiled: {len(coursec.REGIONS)} regions, {owned} bytes (onto a blank image), cross/\'s '
            f'set image\'s byte for byte')
        # course.py's lists (each to its terminator: bank 3's free bytes, after E's, no stage's) are the
        # compiler's; compiled onto cross/'s set image
        under = ximg
        b0 = bad
        new = bytes(img.apply(under))
        stages, size, datas = course.stage_lists(new)
        for k in range(16):
            for kind in range(4):
                a, lst = img.lists[(k if kind < 2 or k < 15 else 0, kind)]
                if stages[k][kind] != a or size[a] != len(lst):
                    fail(f'course.py: stage {k} list {kind} at ${stages[k][kind]:04X}, {size[a]} bytes; the '
                         f'compiler\'s ${a:04X}, {len(lst)}')
        if [len(d) for d in datas] != coursec.stage_sizes(img):
            fail(f'course.py\'s blocks {[len(d) for d in datas]}, check\'s {coursec.stage_sizes(img)}')
        say(b0, f'course.py: the lists as compiled, the blocks as check counts them (E {len(datas[-1])}; bank 3\'s '
            f'{coursec.LISTS_END - coursec.LISTS - img.bank3_used} free bytes after it no stage\'s)')
        # the lists by address (cv_step: stage 1's; stage_step: the fork's) follow the lists when they move
        b0 = bad
        d = os.path.join(tmp, 'moved')
        shutil.copytree(base, d)
        edit(file_of(d, 's00_1'), '  2029 see end', '  1800 see L gentle\n  2029 see end')
        moved = coursec.compile_set(coursec.read_set(d)).apply(under)
        table = [[coursec.word(moved, coursec.STAGE_TABLE + 8 * k + 2 * j) for j in range(4)] for k in range(16)]
        lits = [coursec.word(moved, a) for a in coursec.END_LITERALS + coursec.FORK_LITERALS]
        was = [coursec.word(new, coursec.STAGE_TABLE + 8 * 15 + 2 * j) for j in range(2)]
        if lits != table[0][:2] + table[15][:2] or table[15][:2] != [a + 3 for a in was]:
            fail(f'the lists moved: cv_step\'s and stage_step\'s literals {[hex(x) for x in lits]}, stage_table\'s '
                 f'{[hex(x) for x in table[0][:2] + table[15][:2]]} (the fork\'s unmoved {[hex(x) for x in was]})')
        say(b0, f'stage 1\'s pictures 3 bytes longer: cv_step\'s and stage_step\'s literals follow '
            f'({", ".join(f"${x:04X}" for x in lits)}; the fork\'s 3 bytes on)')
        # check
        b0 = bad
        kind, msgs = judge(base)
        if kind == 'E' or msgs:
            fail(f'check on cross/ decompiled: {"errors" if kind == "E" else "warnings"}: ' + '; '.join(msgs))
        say(b0, 'check: cross/ decompiled 0 errors, 0 warnings')
        if courses:
            b0 = bad
            kind, msgs = judge(courses)
            if kind == 'E':
                fail(f'check on {courses}: ' + '; '.join(msgs))
            say(b0, f'check: {courses} 0 errors, {len(msgs)} warnings')
        # the cases (the room cases made from the base's room, as its compile has it)
        rooms = Room(base, cs, img)
        cases = [c(rooms) if callable(c) else c for c in CASES]
        print('the room cases on cross/ decompiled\'s room: ' + '; '.join(rooms.notes))
        for case in cases:
            name, f, old, new_, (want, word) = case[:5]
            d = os.path.join(tmp, re.sub(r'\W+', '_', name))
            shutil.copytree(base, d)
            for ff, o, n in [(f, old, new_)] + list(case[5] if len(case) > 5 else []):
                edit(file_of(d, ff), o, n)
            room = coursec.resident_room
            if name in CASE_ROOM:
                coursec.resident_room = lambda: CASE_ROOM[name]
            try:
                kind, msgs = judge(d)
            finally:
                coursec.resident_room = room
            hit = [m for m in msgs if word in m]
            if want == 'OK':
                if kind == 'E':
                    fail(f'{name}: refused: ' + '; '.join(msgs))
                    continue
                cimg = coursec.compile_set(coursec.read_set(d))     # (course.py's blocks check's: the free bytes)
                blocks = [len(x) for x in course.stage_lists(bytes(cimg.apply(under)))[2]]
                if blocks != coursec.stage_sizes(cimg):
                    fail(f'{name}: course.py\'s blocks {blocks}, check\'s {coursec.stage_sizes(cimg)}')
                else:
                    print(f'  {name}: taken ({len(msgs)} warnings; course.py\'s blocks check\'s: E\'s {blocks[-1]}, '
                          f'bank 3\'s {coursec.LISTS_END - coursec.LISTS - cimg.bank3_used} free bytes after it '
                          f'no stage\'s)')
            elif want == 'E' and kind != 'E':
                fail(f'{name}: not refused')
            elif want == 'W' and kind == 'E':
                fail(f'{name}: refused ({"; ".join(msgs)}), not warned of')
            elif not hit:
                fail(f'{name}: {"refused" if kind == "E" else "taken"}, but not for "{word}": ' + '; '.join(msgs))
            else:
                print(f'  {name}: {"refused" if want == "E" else "warned"}: {hit[0]}')
        # plan
        coursec.plan(cs, os.path.join(tmp, 'plan.png'))
        if not os.path.getsize(os.path.join(tmp, 'plan.png')):
            fail('plan wrote nothing')
    kinds = [c[4][0] for c in cases]
    print(f'{len(cases)} cases ({kinds.count("E")} refused, {kinds.count("W")} warned of, {kinds.count("OK")} '
          f'taken) on cross/ decompiled; plan drawn')
    # our own vocabulary
    CROSS_PIN, WHAT = CROSS_IMG, 'image'
    sys.path.insert(0, os.path.join(HERE, 'courses'))
    import coursegen
    import coursevocab
    import hashlib
    b0 = bad
    with tempfile.TemporaryDirectory() as tmp:
        with redirect_stdout(io.StringIO()):
            coursegen.main(['--to', os.path.join(tmp, 'cross')])
        for f in sorted(os.listdir(OURS)):
            if f in ('hiscores.txt', 'sizes.txt', 'layouts.txt', 'traffic.txt', 'physics.txt'):   # (not
                continue                # coursegen.py's: the set's high scores, hiscores.py; its sizes,
                                        # sizes.py; its pictures' layouts, layouts.py; its traffic and
                                        # crashes, traffic.py; its physics, physics.py)
            if open(os.path.join(OURS, f)).read() != open(os.path.join(tmp, 'cross', f)).read():
                fail(f'coursegen.py: cross/{f} not as it writes it')
    xdata = ours_image(OURS)
    md5 = hashlib.md5(xdata[coursec.HEADER:]).hexdigest()
    if not md5.startswith(CROSS_PIN):
        fail(f'cross/\'s {WHAT} {md5[:8]}, not {CROSS_PIN} (a change to cross/, the compiler or the vocabulary: '
             f'pin it again once its pictures, hills and fades are looked at)')
    kind, msgs = judge(OURS)
    if kind == 'E' or msgs:
        fail(f'check on cross/: {"errors" if kind == "E" else "warnings"}: ' + '; '.join(msgs))
    xrom = xdata[coursec.HEADER:]
    # decompile <-> rom on cross/'s ROM (the hills' "= other from K" tails)
    with tempfile.TemporaryDirectory() as tmp:
        coursec.write_set(coursec.decompile(xrom), os.path.join(tmp, 'x'))
        dcs = coursec.read_set(os.path.join(tmp, 'x'))
        dimg = coursec.compile_set(dcs)
        blank = dimg.apply(bytes(len(xrom)))
        for name, a, b in coursec.REGIONS:
            if blank[a:b] != xrom[a:b]:
                fail(f'cross/\'s ROM decompiled, compiled onto a blank ROM: {name}: '
                     f'{sum(1 for x, y in zip(blank[a:b], xrom[a:b]) if x != y)} bytes not its own')
        if bytes(dimg.apply(xrom)) != xrom:
            fail('cross/\'s ROM decompiled does not compile to it')
    # its bytes read back against the text, the text parsed here on its own (text_section, text_lists: not by
    # read_set) and the pictures drawn afresh by the vocabulary (coursevocab.Pictures from set.course's
    # `pictures` lines): each stage's and the fork's drives, in order; its pictures, in order, at their places,
    # each as the player sees it (the sequence's profiles, mirrored by the view's #80) the change the text
    # makes there (the drive before's way and class to the `bend` line's, the class by the radius; a `see`
    # line's its own), and ending at the horizon its way, a whole bend's gain x (60 / R)^radius pixels (R the
    # class's drawn radius; an exit straight)
    pic, inv = coursevocab.Pictures(), {coursevocab.palette_of(i): i for i in range(27)}
    for t_ in text_section(os.path.join(OURS, 'set.course'), 'pictures'):
        pic.set(t_[0], t_[1:])
    klass = lambda r: next((c for c, _, lim in pic.classes if r <= lim), pic.classes[-1][0])
    drawn_r = {c: r for c, r, _ in pic.classes}
    depth, made = coursevocab.byte_depth(*coursevocab.shape0(xrom)), {}

    def drawn(a, b):                            # a change's profiles as the player sees it
        if (a, b) not in made:
            made[(a, b)] = pic.sequence(depth, pic.kappa(*(a or (None, None))), pic.kappa(*(b or (None, None))))
        return made[(a, b)]
    used, n_drives, n_pics = set(), 0, 0
    files = sorted(f for f in os.listdir(OURS) if re.match(r's\d\d_.*\.course$', f))
    for k, f in enumerate(files + ['set.course']):
        where_ = f'cross/ {f[4:-7] if k < len(files) else "the fork"}'
        try:
            want_d, want_p = text_lists(text_section(os.path.join(OURS, f), 'bends' if k < len(files) else 'fork'),
                                        klass, pic.lead, pic.classes)
        except ValueError as e:
            fail(f'{where_}: {e}')
            continue
        views, drives = rom_lists(xrom, k)
        n_drives, n_pics = n_drives + len(want_d), n_pics + len(want_p) - 1
        if drives != want_d:
            i = next(i for i, (x, y) in enumerate(zip(drives + [None], want_d + [None])) if x != y)
            fail(f'{where_}: drive {i + 1} {drives[i] if i < len(drives) else "none"}, the text\'s '
                 f'{want_d[i] if i < len(want_d) else "none"} (distance, way, radius)')
        if [d for d, _ in views] != [d for d, _ in want_p] or views[-1][1] != 0xFF or \
                any(b == 0xFF for _, b in views[:-1]):
            fail(f'{where_}: pictures at {[d for d, _ in views][:8]}..., the text\'s {[d for d, _ in want_p][:8]}... '
                 f'(each `bend` line\'s {pic.lead} before its drive where the way or the class changes, the `see` '
                 f'lines\' at theirs)')
            continue
        wrong, side = [], []
        for (d, b), (_, (fr, to)) in zip(views[:-1], want_p[:-1]):
            profs, _ = rom_seq(xrom, (b & 0x7F) // 2)
            used.add((b & 0x7F) // 2)
            seen = [[-v if b & 0x80 else v for v in q] for q in profs]
            if seen != drawn(fr, to):
                wrong.append(f'at {d} not {fr} to {to}')
            want = 0 if to is None else (1 if to[0] == 'R' else -1) * pic.gain * (60 / drawn_r[to[1]]) ** pic.q
            if abs(seen[-1][79] - want) > 1:
                side.append(f'at {d} {seen[-1][79]} pixels, not {want:.1f}')
        if wrong:
            fail(f'{where_}: {len(wrong)} pictures not drawn as the text\'s change ({"; ".join(wrong[:3])})')
        if side:
            fail(f'{where_}: {len(side)} pictures end at the horizon not their way\'s whole bend '
                 f'({"; ".join(side[:3])})')
    # the sequences as laid out (COURSES.md: entries, exits, S's, same-way, by class), each a change the text
    # makes, once, stored leftward (an S from L into R); the profiles the same shared
    cls = [c for c, _, _ in pic.classes]
    flip = lambda x: x and ('R' if x[0] == 'L' else 'L', x[1])

    def stored(a, b):
        if a and b and a[0] != b[0]:
            return ('L', a[1]), ('R', b[1])
        return (a, b) if (b or a)[0] == 'L' else (flip(a), flip(b))
    kinds = {'enter': 0, 'exit': 1, 'S': 2, 'same': 3}

    def key(ch):
        a, b = ch
        kind = 'enter' if a is None else 'exit' if b is None else 'S' if a[0] != b[0] else 'same'
        return kinds[kind], cls.index((b or a)[1]) if a is None or b is None else cls.index(a[1]), \
            cls.index(b[1]) if a and b else 0
    order = sorted({stored(*ch) for ch in made}, key=key)
    laid = [rom_seq(xrom, i) for i in range(len(order))]
    if sorted(used) != list(range(len(order))) or [s[0] for s in laid] != [drawn(*ch) for ch in order]:
        fail(f'cross/: sequences {sorted(used)} used, laid out not as '
             f'{", ".join(coursevocab.change_name(*ch) for ch in order)}')
    nums = sorted({q for _, ps in laid for q in ps})
    base = coursec.banked(5, coursec.PROFILES)
    if len({bytes(xrom[base + 80 * q:base + 80 * q + 80]) for q in nums}) != len(nums):
        fail('cross/: profiles the same not shared')
    # the hills' pairs as the text writes them (`= other from K`: the other's from the K-th), each to its #FF
    hills = {}
    for t_ in text_section(os.path.join(OURS, 'set.course'), 'hills'):
        if t_[2] == '=':
            o = hills[t_[3]][1]
            pairs = o[int(t_[5]) - 1:] if t_[4:5] == ['from'] else o
        else:
            pairs = [tuple(int(x) for x in p_.split('/')) for p_ in t_[2:]]
        hills[t_[1]] = (int(t_[0]), pairs)
    for name, (i, pairs) in hills.items():
        a, got = coursec.word(xrom, coursec.HILLS_AT + 2 * (i - 1)), []
        while not got or xrom[a] != 0xFF:
            got.append((xrom[a], xrom[a + 1]))
            a += 2
        if got != pairs:
            fail(f'cross/ hill {name}: compiled {got}, written {pairs}')
    # the fades as the text asks (`fade NAME L|R N`: N steps from the stage's inks to the next one's, its
    # `inks` lines): each step a level a channel at most toward the next stage's inks, the last its own; the lit
    # marks the first stage's (white, or the lit road's: off) till half way, then the next one's, the dark the
    # dark road's; the skies off the sprites' inks where they can (coursevocab.fade_path): none on one where
    # another ink is a step from the step before and to the step after
    inks = [[coursevocab.ink_by(x) for x in text_key(os.path.join(OURS, f), 'inks')] for f in files]
    for t_ in text_section(os.path.join(OURS, 'set.course'), 'fades'):
        k, b, n_txt = coursec.NAMES.index(t_[1]), 'LR'.index(t_[2]), int(t_[3])
        o = coursec.banked(5, coursec.word(xrom, coursec.FADE_PTRS + 2 * (2 * k + b)))
        n = xrom[o] // 8
        steps = [[inv.get(c) for c in xrom[o + 1 + 6 * j:o + 7 + 6 * j]] for j in range(n)]
        src, to = inks[k], inks[(k + coursec.LEVEL[k] + 1 + b) & 15]
        why = [] if n == n_txt else [f'{n} steps, {n_txt} written']
        why += [] if steps[-1] == to else ['its last not the next stage\'s inks']
        for c, what in enumerate(('sky', 'ground', 'road lit', 'road dark')):
            was = src[c]
            for s in (steps if n > 1 else []):
                lv = [coursevocab.ink_levels(x) for x in (was, s[c], to[c])]
                if any(abs(q - p) > 1 or (q - p) * (z - p) < 0 for p, q, z in zip(*lv)):
                    why.append(f'its {what} {coursevocab.INK_NAMES[was]} -> {coursevocab.INK_NAMES[s[c]]}')
                    break
                was = s[c]
        for j, s in enumerate(steps[:-1]):
            first = j + 1 < (n + 1) / 2
            on = (src[4] != src[2]) if first else (to[4] != to[2])
            if s[4] != (coursevocab.BRIGHT_WHITE if on else s[2]) or s[5] != s[3]:
                why.append(f'step {j + 1}\'s marks not the {"first" if first else "next"} stage\'s')
                break
        sky, lt = [src[0]] + [s[0] for s in steps], coursevocab.ink_levels(to[0])
        ok = lambda s, u: all(abs(p - q) <= 1 and (z - p) * (q - p) >= 0 and (z - q) * (q - p) >= 0
                              for p, q, z in zip(s, u, lt))
        for j in range(1, len(sky) - 1):
            if sky[j] in coursevocab.SPRITE_INKS and sky[j] not in (sky[0], sky[-1]):
                lv = [coursevocab.ink_levels(x) for x in (sky[j - 1], sky[j + 1])]
                other = [i for i in range(27) if i not in coursevocab.SPRITE_INKS
                         and ok(lv[0], coursevocab.ink_levels(i)) and ok(coursevocab.ink_levels(i), lv[1])]
                if other:
                    why.append(f'step {j}\'s sky {coursevocab.INK_NAMES[sky[j]]}, a sprites\' ink, where '
                               f'{coursevocab.INK_NAMES[other[0]]} would do')
                    break
        if why:
            fail(f'cross/ fade {t_[1]} {t_[2]}: ' + '; '.join(why))
    # each sequence from the bend before to its own: it begins within a few pixels of what the change leaves
    # (the bend before's whole picture) and ends on its bend's (each drawn afresh: an entry's last)
    full = {c: drawn(None, ('L', c))[-1] for c in cls}
    for a, b in order:
        seq = drawn(a, b)
        sign = lambda w: -1 if w == 'R' else 1
        was = [sign(a[0]) * v for v in full[a[1]]] if a else [0] * 80
        to = [sign(b[0]) * v for v in full[b[1]]] if b else [0] * 80
        if max(abs(p - q) for p, q in zip(seq[0], was)) > 6 or seq[-1] != to:
            fail(f'cross/: {coursevocab.change_name(a, b)}: begins {max(abs(p - q) for p, q in zip(seq[0], was))} '
                 f'pixels off what the change leaves, or does not end on its bend')
    say(b0, f'our own vocabulary: coursegen.py writes cross/ byte for byte; its {WHAT} {CROSS_PIN}, 0 errors, 0 warnings, decompiled and compiled back; its {n_drives} '
        f'drives, {n_pics} pictures, hills and fades read back as written; {len(order)} picture sequences each from the bend before to '
        f'its own')
    with tempfile.TemporaryDirectory() as tmp:
        for case in OUR_CASES:
            name, f, old, new_, (want, word) = case[:5]
            d = os.path.join(tmp, re.sub(r'\W+', '_', name))
            shutil.copytree(OURS, d)
            for ff, o, n in [(f, old, new_)] + list(case[5] if len(case) > 5 else []):
                edit(file_of(d, ff), o, n)
            kind, msgs = judge(d)
            hit = [m for m in msgs if word in m]
            if want == 'OK':
                if kind == 'E':
                    fail(f'{name}: refused: ' + '; '.join(msgs))
                else:
                    print(f'  {name}: taken ({len(msgs)} warnings)')
            elif want == 'E' and kind != 'E':
                fail(f'{name}: not refused')
            elif want == 'W' and kind == 'E':
                fail(f'{name}: refused ({"; ".join(msgs)}), not warned of')
            elif not hit:
                fail(f'{name}: {"refused" if kind == "E" else "taken"}, but not for "{word}": ' + '; '.join(msgs))
            else:
                print(f'  {name}: {"refused" if want == "E" else "warned"}: {hit[0]}')
    kinds = [c[4][0] for c in OUR_CASES]
    print(f'{len(OUR_CASES)} cases on our vocabulary ({kinds.count("E")} refused, {kinds.count("W")} warned of, '
          f'{kinds.count("OK")} taken)')
    if bad:
        raise SystemExit(f'course_test.py: {bad} failed')
    print('course_test.py: all as expected')


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--ours']   # (--ours: the only way, its name kept)
    if len(args) > 1 or any(a.startswith('-') for a in args):
        raise SystemExit(__doc__)
    main(*args)
