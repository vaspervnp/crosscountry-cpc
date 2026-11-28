#!/usr/bin/env python3
"""A course set's objects' sizes: the size an object takes by its depth,
as text in the set's directory (sizes.txt; a set without one takes ours,
tools/native/data/sizes.txt, DEFAULT: the game's steps, cross/'s too),
which the set's image (setimage.py) puts where the native's code reads
it.

The sizes: an object's depth (its +10) runs from 0 at the horizon to #2F
at the car; a table of 48 bytes, one a depth, gives its size there, and
its picture is its base (+19) plus that size (the bigger the size, the
smaller the picture). Four tables (ROM address, the native's copy):
  roadside  $3751, roadside.asm ro_pics: the signs (types 5-8) and the
            roadside objects (9, #0A); 6 pictures a kind, sizes 5-0
  traffic   $39A6, traffic.asm tc_pics: the traffic's cars (#0F-#12); 9
            pictures, sizes 8-0
  gate      $3582, roadside.asm ro_gate: the checkpoint's gate (v_gate_size, the
            size gate.asm draws it at), 8-1
  arch      $3606, roadside.asm ro_arch: an arch's (its +1, arch.asm's), 9-1
A line a table, the sizes from the farthest to the nearest:
  KIND SIZE@DEPTH ...
each the size from that depth on: the first at depth 0, the sizes one down
each time, the depths up, the last the kind's smallest (roadside and
traffic 0, gate and arch 1). The native's copies (base 1's: the logic's
own tables, in their places in roadside.asm and traffic.asm) are
rehost.py's, from the ROM (sizes_ro.asm, sizes_tc.asm).

The layouts are a set's own layouts.txt (tools/native/layouts.py, every
picture's): a layouts line here is refused, its words saying so.

check() refuses a table the game can't take: not 48 depths, a size out
of its kind's range, a size not one down from the one before, the first
not at depth 0, the depths not up, the last not the smallest; a kind
twice or a layouts line.

Usage: sizes.py check SETDIR   (the tables against ours, DEFAULT; or its
                                errors)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = 'sizes.txt'
DEPTHS = 48
# kind: (ROM address, the native's copy, the biggest size (the farthest), the smallest)
KINDS = {'roadside': (0x3751, 'roadside.asm ro_pics', 5, 0),
         'traffic': (0x39A6, 'traffic.asm tc_pics', 8, 0),
         'gate': (0x3582, 'roadside.asm ro_gate', 8, 1),
         'arch': (0x3606, 'roadside.asm ro_arch', 9, 1)}
# a set without its sizes.txt, or a kind its text leaves out: ours
DEFAULT = os.path.join(HERE, 'data', FILE)


class SizesError(Exception):
    pass


def table(steps):
    """A kind's 48 bytes from its steps [(size, depth)]."""
    out = []
    for k, (size, depth) in enumerate(steps):
        end = steps[k + 1][1] if k + 1 < len(steps) else DEPTHS
        out += [size] * (end - depth)
    return bytes(out)


def steps(t):
    """A kind's 48 bytes as its steps [(size, depth)]: each size from the
    depth it starts at (table()'s inverse)."""
    return [(t[0], 0)] + [(t[d], d) for d in range(1, DEPTHS) if t[d] != t[d - 1]]


def kind_at(address):
    """The kind whose table is at the ROM address."""
    return next(k for k, v in KINDS.items() if v[0] == address)


def read(path):
    """The file's lines: {kind: [(size, depth)]}; a line's errors raised
    with its number."""
    kinds = {}
    for n, line in enumerate(open(path), 1):
        t = line.split('#', 1)[0].split()
        if not t:
            continue
        where = f'{path}:{n}'
        if t[0] == 'layouts':
            raise SizesError(f'{where}: the layouts are the set\'s layouts.txt '
                             '(tools/native/layouts.py check SETDIR), not a line here')
        if t[0] not in KINDS:
            raise SizesError(f'{where}: {t[0]!r}: a kind is one of {", ".join(KINDS)}')
        if t[0] in kinds:
            raise SizesError(f'{where}: {t[0]} twice')
        steps = []
        for w in t[1:]:
            try:
                size, depth = (int(x) for x in w.split('@'))
            except ValueError:
                raise SizesError(f'{where}: {w!r}: SIZE@DEPTH')
            steps.append((size, depth))
        kinds[t[0]] = steps
    return kinds


def check(kinds):
    """Each kind's steps as the game can take them; raises SizesError."""
    for kind, steps in kinds.items():
        _, _, big, small = KINDS[kind]
        if not steps:
            raise SizesError(f'{kind}: no sizes')
        if steps[0] != (big, 0):
            raise SizesError(f'{kind}: the first {steps[0][0]}@{steps[0][1]}, not {big}@0 (its farthest '
                             'picture from the horizon on)')
        for (s0, d0), (s1, d1) in zip(steps, steps[1:]):
            if s1 != s0 - 1:
                raise SizesError(f'{kind}: {s1}@{d1} after {s0}@{d0}: the sizes one down each time')
            if not d0 < d1 < DEPTHS:
                raise SizesError(f'{kind}: {s1}@{d1}: the depths up, under {DEPTHS}')
        if steps[-1][0] != small:
            raise SizesError(f'{kind}: the last {steps[-1][0]}, not {small} (its nearest picture)')


def defaults():
    """Ours, DEFAULT's {kind: [(size, depth)]}: every kind given."""
    kinds = read(DEFAULT)
    check(kinds)
    assert set(kinds) == set(KINDS), f'{DEFAULT}: not every kind ({", ".join(KINDS)})'
    return kinds


def of_set(setdir):
    """The set's {kind: 48 bytes} of every kind: its sizes.txt's, ours
    (DEFAULT) without one, and a kind its text has no line for ours."""
    path = os.path.join(setdir, FILE)
    kinds = defaults()
    if os.path.exists(path):
        own = read(path)
        check(own)
        kinds.update(own)
    return {k: table(kinds[k]) for k in KINDS}


def report(tables):
    """Lines: the tables, each against ours (DEFAULT)."""
    lines = []
    ours = defaults()
    for k, t in tables.items():
        d = table(ours[k])
        lines.append(f'{k:9s} ' + ' '.join(f'{s}@{d}' for s, d in steps(t))
                     + ('  (ours)' if t == d else f'  ({sum(a != b for a, b in zip(t, d))} bytes not ours)'))
    return lines


def main(cmd, setdir):
    if cmd != 'check':
        raise SystemExit(__doc__)
    try:
        data = of_set(setdir)
    except SizesError as e:
        raise SystemExit(f'sizes.py: {e}')
    if not os.path.exists(os.path.join(setdir, FILE)):
        print(f'{setdir}: no {FILE}: ours ({DEFAULT})')
    print('\n'.join(report(data)))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
