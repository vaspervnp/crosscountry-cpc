#!/usr/bin/env python3
"""The CPC road data: the 22 road shapes as colour runs per screen line,
for the native's renderer (src/native/road.asm, road_draw.asm,
road_paint.asm).

encode() lays the shapes' lines out and checks them against the renderer;
make's road.bin is the course set's road text's (tools/native/roadc.py,
tools/native/courses/COURSES.md "The road"), through it. A line is 256
pens:

  1-6      the road of band class k (inks cycled per phase)
  $10 + k  a lane's mark of class k: pen 7 (white) while class k is lit,
           else pen k
  $18 + k  an edge's mark (the road's outer marks): pen 13 (red) while lit
  SAND     sand

Data (for CPC bank C6 at &4000, where the logic only uses offsets
&3680 up):
  &4000  directory: 22 x (dw lines, db first line, db line count (the logic's lines))
  lines  per shape and pair of lines (the renderer draws each pair from
         its first line): dw descriptor; the fork shapes ($13 up) then the
         same again for the row $200 on (what the road builder masks with)
  descriptor: db n (bit 7: a full line, else the left half of a symmetric
         one), db the classes whose marks the line shows (bit k-1: class
         k; bit 7: a fork shape's line the native's painter can't move by
         its marks, src/native/road_paint.asm: painted), then n x (db end,
         db colour): runs over x = 0..255 (an end of 256 is 0) or 0..127
         (mirrored for 128..255)
"""
import re

BASE = 0x4000           # where bank C6 is seen by the CPU
LIMIT = 0x1500          # the road data's room (road_buf after it: tools/native/banks.py)
RUNS_BUF = 1632         # road_buf (banks.py ROAD_BUF_END): one shape's lines, expanded,
                        # and (shapes below $13) their marks lists
SAND = 8
EDGE = 0x08             # a mark's pen | EDGE: one of the road's edges
SHAPES = 22


class Refused(Exception):
    """Lines the renderer can't take (encode's checks)."""


def runs(pens):
    out = []
    for x, p in enumerate(pens):
        if out and out[-1][1] == p:
            out[-1][0] = x + 1
        else:
            out.append([x + 1, p])
    return out


def pen_descriptor(pens):
    """A line's descriptor from its 256 pens (its marks' classes from
    their pens: $10 + k, an edge's $18 + k, bit k - 1)."""
    marks = 0
    for p in pens:
        if p >= 0x10:
            marks |= 1 << ((p & 7) - 1)
    if pens == pens[::-1]:
        half = runs(pens[:128])
        return bytes([len(half), marks]) + b''.join(bytes([e, p]) for e, p in half)
    full = runs(pens)
    return bytes([0x80 | len(full), marks]) + b''.join(bytes([e & 0xFF, p]) for e, p in full)


def expanded(d):
    """The bytes the renderer expands descriptor d to: its runs, mirrored."""
    n = d[0] & 0x7F
    if d[0] & 0x80 or n == 1:
        return 2 * n
    return 2 * (2 * n - 1)


def plain_ends(d):
    """The renderer's marks-only redraw (road_draw.asm) takes the
    first run's pen as the last's: true of the symmetric lines, if the first
    run is not a mark."""
    return not d[0] & 0x80 and d[3] < 0x10


def three_runs(d):
    """The renderer's line with its marks all unlit (src/native/road_draw.asm
    road_unlit) is drawn as sand to x1, road k to 256 - x1, sand (x1 its first
    run's end, k its second run's pen & 7): true if its runs, the marks in
    their class's pen, are just those."""
    runs = cpcref_runs(d)
    if len(runs) < 2:
        return False
    m = []
    for e, p in runs:
        q = p & 7 if p >= 0x10 else p
        if m and m[-1][1] == q:
            m[-1][0] = e
        else:
            m.append([e, q])
    x1 = runs[0][0]
    return m == [[x1, SAND], [256 - x1, runs[1][1] & 7], [256, SAND]]


def marks_list(d, check=True):
    """The bytes of a line's marks list (src/native/road_draw.asm
    road_lm_one): k | n << 3 (its road's pen, its marks), x1, then per mark
    its first column and its length | $10 an edge's | $20, $40 its left,
    right neighbour sand (else the road), then 0, 0.  Checks they fit (else,
    check False: None): at most 7 marks, each of 15 pixels at most, neither
    neighbour a mark, the first run not one."""
    runs = cpcref_runs(d)
    n, start = 0, 0
    for j, (end, pen) in enumerate(runs):
        if pen >= 0x10:
            left, right = runs[j - 1][1], runs[(j + 1) % len(runs)][1]
            if end - start > 15 or left >= 0x10 or right >= 0x10 or j == 0:
                if not check:
                    return None
                raise Refused(f'a mark that does not fit a marks list: {runs}')
            n += 1
        start = end
    if n > 7:
        if not check:
            return None
        raise Refused(f'a line with more marks than a marks list takes: {runs}')
    return 4 + 2 * n


def paintable(d):
    """A fork shape's main line the native's painter moves by its marks
    and sand edges (src/native/road_paint.asm): sand | road k | sand with
    its marks unlit (three_runs), or the road k all through (no sand, its
    first run not a mark), its marks of class k, fitting a marks list."""
    runs = cpcref_runs(d)
    if marks_list(d, False) is None:
        return False
    if three_runs(d):
        return True
    return runs[0][1] < 0x10 and runs[0][1] != SAND and all(
        (p & 7 if p >= 0x10 else p) == runs[0][1] for _, p in runs)


def cpcref_runs(d):
    """A descriptor's full runs [(end, pen)] (ends 1-256)."""
    n = d[0] & 0x7F
    pairs = [(d[2 + 2 * i], d[3 + 2 * i]) for i in range(n)]
    if d[0] & 0x80:
        return [(e or 256, p) for e, p in pairs]
    starts = [0] + [e for e, _ in pairs[:-1]]
    full = pairs[:-1] + [(256 - starts[-1], pairs[-1][1])]
    for i in range(len(pairs) - 2, -1, -1):
        full.append((256 - starts[i], pairs[i][1]))
    return full


def encode(shapes):
    """road.bin from the shapes' lines: per shape (its first line, [the 256
    pens of each pair's first line], the same of the other rows (shapes
    $13 up), else None). -> (bytes, distinct lines); Refused where the
    renderer can't take them."""
    descs = {}              # descriptor bytes -> offset
    blob = bytearray()

    def desc(pens):
        d = pen_descriptor(pens)
        if d not in descs:
            descs[d] = len(blob)
            blob.extend(d)
        return descs[d]

    tables = []
    for first, main, alt in shapes:
        tables.append((first, 2 * len(main), [desc(p) for p in main] + [desc(p) for p in alt or []]))
    for s, (first, n, offs) in enumerate(tables):     # (the painter's: bit 7)
        if s >= 0x13:
            for o in offs[:n // 2]:
                if not paintable(blob[o:]):
                    blob[o + 1] |= 0x80
    head = 4 * SHAPES
    out = bytearray(head)
    pos = head
    table_at = []
    for first, n, offs in tables:
        table_at.append(pos)
        pos += 2 * len(offs)
    desc_at = pos
    for s, (first, n, offs) in enumerate(tables):
        a = BASE + table_at[s]
        out[4 * s:4 * s + 4] = bytes([a & 0xFF, a >> 8, first, n])
        for o in offs:
            d = BASE + desc_at + o
            out += bytes([d & 0xFF, d >> 8])
    out += blob
    assert BASE + len(out) <= 0x8000        # (a plain line's word under #8000)
    keys = {}       # a fork's line as src/native/road.asm road_load keys it:
    for s, (first, n, offs) in enumerate(tables):      # its main's + its other's
        if s >= 0x13:
            assert len(offs) == n
            for i in range(n // 2):
                pair = (BASE + desc_at + offs[i], BASE + desc_at + offs[n // 2 + i])
                if keys.setdefault((first + 2 * i, sum(pair)), pair) != pair:
                    raise Refused(f'shape {s} line {first + 2 * i}: two forks\' lines keyed alike')
    for s, (first, n, offs) in enumerate(tables):
        size = 0
        for i, o in enumerate(offs):
            line = f'shape {s} line {first + 2 * (i % (n // 2))}' + (' (its other row)' if i >= n // 2 else '')
            if s < 0x13 and not plain_ends(blob[o:]):
                raise Refused(f'{line}: a line that does not start and end with the same plain run')
            if s < 0x13 and not three_runs(blob[o:]):
                raise Refused(f'{line}: a line that is not sand | road | sand with its marks unlit')
            kinds = ''.join('E' if p & EDGE else 'L' for _, p in cpcref_runs(blob[o:]) if p >= 0x10)
            if not re.fullmatch('E?L*E?', kinds):
                raise Refused(f'{line}: a line whose edges are not its outer marks: {kinds}')
            size += expanded(blob[o:])
            if s < 0x13 or i < n // 2 and not blob[o + 1] & 0x80:     # (a fork's: its main lines')
                try:
                    size += marks_list(blob[o:])
                except Refused as e:
                    raise Refused(f'{line}: {e}')
        if size > RUNS_BUF:
            raise Refused(f'shape {s} expands to {size} bytes, more than {RUNS_BUF}')
    if len(out) > LIMIT:
        raise Refused(f'road data is {len(out)} bytes, more than {LIMIT}')
    return bytes(out), len(descs)
