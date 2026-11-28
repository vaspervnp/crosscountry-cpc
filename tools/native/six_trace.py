#!/usr/bin/env python3
"""The six lanes through the masks (n1_test.py's test of a road's shapes
19-21, our own road): a trace of render records made from another, its
first flat stretch driven through a widening as the hills `widen` and
`narrow` play it (shapes 19, 20, 21 held, 20, 19, then the flat road)
with the camera swung to -PEAK, across to +PEAK and back (the player's x
at line 191, spread over the L = 64 lines up from it as the flat road's
scroll is), the masks taken again as rm_build takes them (row r of
a shape of n rows: the scroll at line 192 - 8n + 8r + 4, its low byte >> 2
& $3E the bytes masked, the side its sign), so that the road past the
window's 256 pixels, a six-lane shape's other rows, comes into the CPC's
window on both sides. No set need widen: the course set's race trace
does. n1_test.py plays it against the road.bin it was made for; this
counts the window's pixels the other rows give it that are not sand (at
least MIN_OTHER, or it fails: the camera never took the road past the
window into view).

The trace a native's records (ref_record.py's rec_F.bin, in.nimg beside
it, refused if it is not in.bin's: out.nimg written, the stretch's images
and odd rows, its records' md5 the new ones').

Usage: six_trace.py road.bin in.bin out.bin   (in.nimg beside: out.nimg)
"""
import hashlib
import json
import os
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
import cpcref  # noqa: E402

RECORD = 283                        # (a render record: n1_test.py's, ref_record.py's)
IMAGE, ODD = 0xAA0, 0x180           # (a .nimg's sprite image and odd rows: ref_record.py's)
RACE = 0x0B
SHAPES = [19] * 6 + [20] * 7 + [21] * 91 + [20] * 6 + [19] * 7 + [0] * 5   # (cross/'s widen, narrow at rate 5)
LEAD = 4                            # flat records before them in the stretch
PEAK = 190                          # the camera's swing (x is held within 200: st_edges)
SPREAD = 64                         # the flat road's scroll lines (its L)
LEFT, WIDTH = 64, 128               # the CPC's window: the logic's columns 64-191 (road.asm)
MIN_OTHER = 2000


def camera(k, n):
    """0 -> -PEAK -> +PEAK -> 0 over n records."""
    pts = [(0, 0), (n * 0.15, -PEAK), (n * 0.40, -PEAK), (n * 0.65, PEAK), (n * 0.85, PEAK), (n, 0)]
    for (a, va), (b, vb) in zip(pts, pts[1:]):
        if a <= k <= b:
            return va + (vb - va) * (k - a) / max(b - a, 1)
    return 0


def s8(b):
    return b - 256 if b > 127 else b


def other_pixels(data, rec):
    """The window's pixels of a record that a six-lane shape's other rows
    give it, not sand."""
    shape = rec[1]
    d = data[4 * shape:4 * shape + 4]
    table, first, n = d[0] | d[1] << 8, d[2], d[3]
    count = 0
    for y in range(first, 192, 2):
        i = (y - first) // 2
        mb, neg = rec[53 + 2 * (i // 4)], rec[54 + 2 * (i // 4)]
        if not mb:
            continue
        m = 256 - 4 * mb
        lo, hi = (0, m) if neg else (m, 256)
        t = table - cpcref.BASE + 2 * (i + n // 2)
        runs = cpcref.runs_at(data, data[t] | data[t + 1] << 8)
        hs = rec[3 + (y - cpcref.FIRST_LINE) // 2]
        for x in range(LEFT, LEFT + WIDTH):
            vx = (x - hs) & 0xFF
            if lo <= vx < hi and cpcref.pen_at(runs, vx, 0) != cpcref.SAND:
                count += 1
    return count


def nimg_span(path, trace, k0, need, span):
    """The .nimg (ref_record.py's) of the records span, records k0 on of
    trace's: its images and odd rows those the span's records take."""
    line, rest = zlib.decompress(open(path, 'rb').read()).split(b'\n', 1)
    head = json.loads(line)
    if head['n'] * RECORD != len(trace) or head.get('records') != hashlib.md5(trace).hexdigest():
        raise SystemExit(f'{path}: not the images of {len(trace) // RECORD} records it names')
    ni = head['images']
    index = head['index'][k0:k0 + need]
    imgs = sorted({i for i, _ in index})
    odds = sorted({o for _, o in index})
    head.update(n=need, images=len(imgs), odds=len(odds), index=[[imgs.index(i), odds.index(o)] for i, o in index],
                records=hashlib.md5(b''.join(span)).hexdigest(), six=f'{os.path.basename(path)} from {k0}')
    body = (b''.join(rest[i * IMAGE:(i + 1) * IMAGE] for i in imgs)
            + b''.join(rest[ni * IMAGE + o * ODD:ni * IMAGE + (o + 1) * ODD] for o in odds))
    return zlib.compress(json.dumps(head, sort_keys=True).encode() + b'\n' + body, 9)


def main(road_path, src, out):
    data = open(road_path, 'rb').read()
    trace = open(src, 'rb').read()
    nimg = os.path.splitext(src)[0] + '.nimg'
    if not os.path.exists(nimg):
        raise SystemExit(f'{src}: no .nimg beside it (ref_record.py\'s)')
    recs = [bytearray(trace[k * RECORD:(k + 1) * RECORD]) for k in range(len(trace) // RECORD)]
    need = LEAD + len(SHAPES)
    k0 = run = 0
    for k, r in enumerate(recs):
        run = run + 1 if r[0] == RACE and r[1] == 0 else 0
        if run == need:
            k0 = k + 1 - need
            break
    else:
        raise SystemExit(f'{src}: no flat stretch of {need} race records')
    span = recs[k0:k0 + need]
    seen = 0
    for k, r in enumerate(span):
        c = camera(k, need)
        if k >= LEAD:
            r[1] = SHAPES[k - LEAD]
        rows = data[4 * r[1] + 3] // 8
        top = 192 - 8 * rows
        full = {}
        for i in range(50):
            y = cpcref.FIRST_LINE + 2 * i
            s = s8(r[3 + i]) + (int(round(c * (y - 191 + SPREAD) / SPREAD)) if y > 191 - SPREAD else 0)
            full[y] = s
            r[3 + i] = s & 0xFF
        for row in range(rows):
            s = full[(top + 8 * row + 4) & ~1]
            r[53 + 2 * row] = ((s & 0xFF) >> 2) & 0x3E
            r[54 + 2 * row] = 0x80 if s < 0 else 0
        if r[1] >= 19:
            seen += other_pixels(data, r)
    open(out, 'wb').write(b''.join(span))
    open(os.path.splitext(out)[0] + '.nimg', 'wb').write(nimg_span(nimg, trace, k0, need, span))  # (its
                                        # images by the stretch's records)
    print(f'{out}: {need} records from {os.path.basename(src)}\'s {k0} (shapes 19-21 from its {k0 + LEAD}, the camera '
          f'to -+{PEAK}); the other rows\' road in the window {seen} pixels (at least {MIN_OTHER})')
    if seen < MIN_OTHER:
        raise SystemExit('six_trace.py: the road past the window never in view')


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
