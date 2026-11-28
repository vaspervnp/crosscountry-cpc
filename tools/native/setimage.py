#!/usr/bin/env python3
"""A course set's image: the set's own data in a ROM-shaped buffer, 256 KB,
every byte the set doesn't give 0, so that the build's readers (course.py,
tools/road/tables.py, rehost.py, gfx.py) read the set at the logic's bank
addresses:

  - the courses (coursec.py compile_set: its regions, the stage table, the
    lists of bank 3, bank 5's profiles and sequences, the hills, the
    per-stage tables, the colours, the road's tables);
  - the time a stage gives, PLUS seconds more (stage_time_traffic: three rows of 16
    entries, the time in BCD, then the traffic's byte; the 15 stage
    indices' times the set's plus PLUS);
  - the high scores (hiscores.py: the set's hiscores.txt, or cross/'s
    without one) at bank 2's $BEC0, the route icons by the set's route
    codes;
  - the objects' sizes by depth (sizes.py: the set's sizes.txt, or ours,
    tools/native/data/sizes.txt, without one) at their four tables;
  - the pictures' layouts (layouts.py: the set's layouts.txt, taken only
    as our art's, or cross/'s without one) at bank 3's $8000-$894C.

Not in it (no byte of the set's there): the traffic's and the physics'
numbers, which are the code's operands (the readers take traffic.py's and
physics.py's of_set: the set's texts, cross/'s without them), and
every other constant the readers take (frozen.py: tools/native/data/).
The set's check (coursec.py check_set, its graphic sets' jobs frozen.py's
and the layouts the set's; base 1's room by the set's own build's
core.sym, OUT's directory's, where one is) refuses a set: nothing
written; and a set without its road.txt, or whose layouts.txt is not our
art's.

Usage: setimage.py SETDIR PLUS OUT
"""
import os
import sys

import coursec
import frozen
import hiscores
import layouts
import sizes

SIZE = 0x40000
TIMES = 0x5332                  # stage_time_traffic: per row (3, by the difficulty) 32 bytes, per stage index 2
ROWS, INDICES = 3, 15


def bcd(v):
    return (v >> 4) * 10 + (v & 15)


def plus_times(z, plus):
    """z's times (the set's), plus seconds more, in place."""
    for row in range(ROWS):
        for i in range(INDICES):
            a = TIMES + 32 * row + 2 * i
            new = bcd(z[a]) + plus
            if not 0 <= new <= 99:
                raise SystemExit(f'setimage.py: {plus:+d} s: row {row} index {i} {z[a]:02X} -> {new}')
            z[a] = (new // 10) << 4 | new % 10


def image(setdir, plus=10, build=None):
    """The set's image (bytes, 256 KB); SystemExit where the set can't be
    compiled or its texts are refused (their words); build: the set's own
    build's native/ (check_set's)."""
    if not os.path.exists(os.path.join(setdir, 'road.txt')):
        raise SystemExit(f'setimage.py: {setdir}: no road.txt (the build takes no ROM, and a set names its '
                         'road: COURSES.md, "The road")')
    try:
        lay = layouts.bank3(setdir)
    except layouts.LayoutsError as e:
        raise SystemExit(f'setimage.py: {e}')
    try:
        cs = coursec.read_set(setdir)
        img = coursec.compile_set(cs)
        base = bytearray(SIZE)                      # (the check's layouts: the set's)
        base[layouts.B3:layouts.B3 + layouts.SIZE] = lay
        rep = coursec.check_set(cs, img, bytes(base), plus, frozen.gfx(), build)
    except coursec.CourseError as e:
        raise SystemExit(f'setimage.py: {setdir}: {e}')
    if rep.errors:
        raise SystemExit(f'setimage.py: {setdir}: coursec.py check refuses it:\n  ' + '\n  '.join(rep.errors))
    z = bytearray(SIZE)
    for o, data in img.parts.items():
        z[o:o + len(data)] = data
    plus_times(z, plus)
    try:
        scores = hiscores.of_set(setdir, [st.route for st in cs.stages])
    except hiscores.TableError as e:
        raise SystemExit(f'setimage.py: {e}')
    z[hiscores.AT:hiscores.AT + hiscores.SIZE] = scores
    try:
        tables = sizes.of_set(setdir)
    except sizes.SizesError as e:
        raise SystemExit(f'setimage.py: {setdir}: {e}')
    for kind, t in tables.items():
        at = sizes.KINDS[kind][0]
        z[at:at + sizes.DEPTHS] = t
    z[layouts.B3:layouts.B3 + layouts.SIZE] = lay
    return bytes(z), cs, img


def main(setdir, plus, out):
    data = image(setdir, int(plus), os.path.dirname(os.path.abspath(out)))[0]
    if os.path.exists(out) and open(out, 'rb').read() == data:
        return
    with open(out, 'wb') as f:
        f.write(data)


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
