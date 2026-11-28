#!/usr/bin/env python3
"""The renderer's test: the native renderer plays a trace of render records
(the reference's, tools/native/ref_record.py's rec_F.bin, or six_trace.py's
made from one) in tools/cpcdbg.  At each step the harness writes the next
record into the render state; before it, the screen shown is checked whole
against the record it says it shows (line_pens' model of a line; the
car's rear wheels' tread at the record's band phase, tools/road/wheels.py):
with two screens, every frame shown must be exactly one record's picture.
Also: frames shown per step.

N1_PER_LINE=k: for a build whose lines hold k sprites at most (sprites.asm
SPR_PER_LINE): at each step the per-line lists made (spr_cnt, spr_idx) must
be each line's first k sprites, spr_build_idx's code must write nothing from
spr_idx's end to spr_need (in each step's last 64 writes there), and a line
with more may show those past the first k left out (a line drawn again
alone, the car's window), byte by byte. `make native-perline-test` runs it
on a build with 4 (the core assembled with -DSPR_LINE_SH=2).

The traffic's tiles ($7E-$95) are drawn at full resolution (src/native/
hr.asm): the harness gives hr_odd their odd rows as the native had them
(the records' .nimg) and turns the objects on
(hr_ok) at each step: both, but in 6 steps of 16 one or none (hr_steps: a
sprite takes its own object's, spr_build, and a change of it alone draws
it again, spr_frame; in the game the car's big frames over their tiles
turn them off: gfx.asm gfx_wrote); the expected screen has an object's odd
rows on scanlines 2 and 3 on the road's lines while it is on (the sky's:
the even rows, as the native draws them there), and a sprite drawn over
one with its pixels left from scanline 0 on all four (ROAD_PUT2).
N1_HALF=1: hr_odd the even rows (as the game's while its art's odd rows
are its even rows): the pictures of the half resolution.

The records a native's (tools/native/ref_record.py's
rec_F.bin, the reference driven by its script of a flow, or six_trace.py's
made from one): its .nimg beside them, the sprite image and hr_odd per
record as the native had them (C6's CPC bytes, no conversion; hr_odd the
art's own odd rows, the N1_HALF=1 even rows); refused if it is
not the records' (their count, its index and sizes, the md5 of the .bin
it names).
The model is given the same image as the native, so the test is of the
renderer, not of the image (flow_test.py --gfx's, and the
reference's view in flow_script.py ref).

N1_FIRST=1: stop at the first step whose screen is wrong (its words and
exit 1, as the end's), for a mutant's run.

Usage: n1_test.py crosscountry.dsk core.sym road.bin trace.bin [records]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
sys.path.insert(0, os.path.join(HERE, '..', 'cpcdbg'))
from cpcdbg import CPC  # noqa: E402
import cpcref  # noqa: E402
sys.path.insert(0, os.path.join(HERE, '..', 'sprites'))
import convert  # noqa: E402
import ctypes  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import zlib  # noqa: E402
import functools  # noqa: E402
import wheels  # noqa: E402

convert.PEN.setdefault(15, 0)   # (the sprite area holds a few tiles in
                                # palette entry 15, which no sprite shows)

RECORD = 283
HZ_MAGIC = 0x8640 + 57      # (src/native/horizon.asm: the tails hold a stage's)
SPR_IMAGE = 0x1000           # in C6 (src/native/sprites.asm)
MASK = [(0 if b & 0xAA else 0xAA) | (0 if b & 0x55 else 0x55) for b in range(256)]
                            # (a sprite byte's mask: the pixels it leaves; arch_test.py's
                            # too)


def line_pens(data, shape, y, hs, mb, neg, lit_bits, left=cpcref.LEFT, width=160):
    d = data[4 * shape:4 * shape + 4]
    table, first, n = d[0] | d[1] << 8, d[2], d[3]
    i = (y - first) // 2                 # pairs
    t = table - cpcref.BASE + 2 * i
    runs = cpcref.runs_at(data, data[t] | data[t + 1] << 8)
    alt = None
    if shape >= 0x13:
        t += n
        alt = cpcref.runs_at(data, data[t] | data[t + 1] << 8)
    mask = None
    if mb:
        m = 256 - 4 * mb
        mask = (0, m) if neg else (m, 256)

    def pen(rs, x):
        for e, p in rs:
            if x < e:
                if p >= 0x10:
                    k = p & 0x07
                    if lit_bits >> (k - 1) & 1:
                        return cpcref.RED if p & 0x08 else cpcref.WHITE
                    return k
                return p
    pens = []
    for x in range(left, left + width):
        vx = (x - hs) & 0xFF
        if mask and mask[0] <= vx < mask[1]:
            pens.append(pen(alt, vx) if alt else cpcref.SAND)
        else:
            pens.append(pen(runs, vx))
    return bytes(cpcref.mode0(pens[2 * j], pens[2 * j + 1]) for j in range(width // 2))


def car_window(road, car_row):
    """The window's 20 bytes: car_row (or None) over the road's bytes."""
    if car_row is None:
        return road
    out = []
    for r, c in zip(road, car_row):
        keep = (0 if c & 0xAA else 0xAA) | (0 if c & 0x55 else 0x55)
        out.append((r & keep) | c)
    return bytes(out)


NIMG = 0xAA0                # (a .nimg's sprite image: C6 from SPR_IMAGE, ref_record.py's)


def native_images(path, trace):
    """A .nimg (ref_record.py's): -> per record (its sprite image, its odd
    rows); refused unless it is trace's (the records it was made with)."""
    try:
        line, rest = zlib.decompress(open(path, 'rb').read()).split(b'\n', 1)
        head = json.loads(line)
        n, ni, no, index = head['n'], head['images'], head['odds'], head['index']
    except (zlib.error, ValueError, KeyError) as e:
        raise SystemExit(f'{path}: not a .nimg ({e})')
    odd = HR_HI - HR_LO                     # (hr_odd: the two objects' odd rows)
    why = (f'{n} records where the trace has {len(trace) // RECORD}' if n * RECORD != len(trace) else
           f'its index {len(index)} long' if len(index) != n else
           f'{len(rest)} bytes of images where {ni} and {no} odd rows take {ni * NIMG + no * odd}'
           if len(rest) != ni * NIMG + no * odd else
           'an index past its images' if any(not (0 <= i < ni and 0 <= o < no) for i, o in index) else
           f'the records\' md5 {hashlib.md5(trace).hexdigest()} where it names {head.get("records")}'
           if head.get('records') != hashlib.md5(trace).hexdigest() else None)
    if why:
        raise SystemExit(f'{path}: not the records\' images: {why}')
    imgs = [rest[k * NIMG:(k + 1) * NIMG] for k in range(ni)]
    odds = [rest[ni * NIMG + k * odd:ni * NIMG + (k + 1) * odd] for k in range(no)]
    return [(imgs[i], odds[o]) for i, o in index]


def symbols(path):
    out = {}
    for line in open(path):
        f = line.split()
        if len(f) >= 2 and f[1].startswith('#'):
            out[f[0].lower()] = int(f[1][1:], 16)
    return out

LIT = (0x07, 0x23, 0x31, 0x38, 0x1C, 0x0E)
CRTC_A = 0x20


# the native screen: 64 bytes a line (the logic's columns 64-191), of each line's
# four scanlines 0 and 2 drawn, 1 and 3 black (pen 9)
LEFT, WIDTH = 64, 64
GAP = bytes([cpcref.mode0(9, 9)]) * WIDTH
CAR_P0, CAR_BYTE, CAR_W, CAR_ROWS = 34, 22, 20, 32
HUD_PAIRS, HUD_NONE, HUD_BLANK, HUD_AT = 8, 0xFF, 25, 0x1800
HUD_COLS = 16
HUD_TEMPLATE = [10, 11, 19, 12, 13, 255, 255, 255, 14, 15, 16, 13, 21, 10, 17, 18,
                25, 25, 25, 25, 25, 25, 25, 0, 255, 25, 25, 255, 24, 25, 25, 25]


def hud_cells(rec):
    """The HUD's 32 cells for a record (src/native/hud.asm hud_values)."""
    cells = list(HUD_TEMPLATE)
    high = rec[88] != 0
    cells[12], cells[28] = (21, 23) if high else (22, 24)
    shown = [False]

    def digit(i, d, always=False):
        if d or always or shown[0]:
            shown[0] = True
            cells[i] = d
        else:
            cells[i] = HUD_BLANK
    speed = rec[86] | rec[87] << 8
    shown[0] = False
    digit(29, speed // 100 % 10 if speed < 1000 else speed // 100)
    digit(30, speed // 10 % 10)
    digit(31, speed % 10, True)
    shown[0] = False
    digit(25, rec[85] >> 4)
    digit(26, rec[85] & 15, True)
    score = rec[81:85]
    shown[0] = bool(score[0] & 0xF0)
    ds = [score[0] & 15] + [n for b in score[1:] for n in (b >> 4, b & 15)]
    for i, d in enumerate(ds):
        digit(16 + i, d)
    return cells

SPR_MAX, CAR_TILE, SPR_TRAFFIC, SPR_TILES_END = 48, 0x6A, 0x7E, 0xAA


def car_dy(rec):
    """The logic's lines the car's big frame ($0A-$19) is drawn lower by
    (src/native/core.asm spr_lim): its tiles from CAR_TILE to SPR_TRAFFIC +
    23 (past SPR_TRAFFIC into the traffic's) one group, whose top pair (its
    least y's, as sprites() takes it) is put at the top line where it is
    above it (the crash's flip), or with the HUD shown (the record's 89) at
    the HUD's next (HUD_PAIRS: the user's "below the HUD") where it is in
    its pairs, by whole pairs; else 0."""
    if not 0x0A <= rec[79] <= 0x19:
        return 0
    ys = [rec[91 + 3 * k] for k in range(rec[90]) if CAR_TILE <= rec[93 + 3 * k] & 0xFE < SPR_TRAFFIC + 24]
    top = cpcref.FIRST_LINE - 1 + (2 * HUD_PAIRS if rec[89] else 0)
    return max(top - min(ys), 0) & 0xFE if ys else 0


def sprites(rec):
    """The record's sprite table as the renderer keeps it (spr_build):
    [(top pair, first byte, image offset)]; the car's big frame lower by
    car_dy where its top is above the screen's."""
    out = []
    lim = SPR_TRAFFIC if 1 <= rec[79] <= 9 else CAR_TILE    # (the car's own: a
    dy = car_dy(rec)                                        # rear view; else its
    for k in range(rec[90]):                                # tiles: spr_lim)
        y, x, t = rec[91 + 3 * k:94 + 3 * k]
        t &= 0xFE
        if not (t < CAR_TILE or lim <= t < SPR_TILES_END):
            continue
        if dy and CAR_TILE <= t < SPR_TRAFFIC + 24:
            y = (y + dy) & 0xFF
        if not (cpcref.FIRST_LINE - 16 <= y < cpcref.FIRST_LINE + 99):
            continue
        if not (LEFT - 7 <= x < LEFT + 2 * WIDTH):
            continue
        out.append(((y - cpcref.FIRST_LINE + 2) >> 1, (x - LEFT) >> 1, t * 16))
        if len(out) == SPR_MAX:
            break
    return out


def car_x(rec):
    """The car's first byte on the screen as the logic places it (the left
    of its tiles in the record's table), signed.  The native draws its rear
    views at CAR_BYTE always (src/native/car.asm: the logic's camera follows
    the player); the model where the record's are: one off the centre
    shows as wrong lines."""
    xs = [rec[92 + 3 * k] for k in range(rec[90]) if CAR_TILE <= rec[93 + 3 * k] < SPR_TRAFFIC]
    return (min(xs) - LEFT) >> 1 if xs else CAR_BYTE


HR_LO, HR_HI = 0x7E0, 0x960           # the traffic's tiles in the image (hr.asm)
HR_2ND = 0x8A0                          # (its second object's)


def hr_steps(k):
    """hr_ok at step k: both objects on, but for two steps each in 16 the
    first only, the second only, neither."""
    return (((1, 1),) * 10 + ((1, 0),) * 2 + ((0, 1),) * 2 + ((0, 0),) * 2)[k % 16]


def sprites_over(line, j, sprites, image, odd, sky, hr_on):
    """(scanlines 0-1, scanlines 2-3) of line j with the sprites over it,
    last first: the traffic's tiles at full resolution on the road's lines
    (j >= sky) while their object is on (hr_on: hr_ok's): their even rows
    on 0-1, their odd rows, odd's, on 2-3; any other's byte with what it
    leaves from scanline 0, on all four (ROAD_PUT2)."""
    top, bot = bytearray(line), bytearray(line)
    M = MASK
    for t0, first, offset in reversed(sprites):
        r = j - t0
        if not 0 <= r < 8:
            continue
        hr = HR_LO <= offset < HR_HI and j >= sky and hr_on[offset >= HR_2ND]
        ev = image[offset + 4 * r:offset + 4 * r + 4]
        od = odd[offset - HR_LO + 4 * r:offset - HR_LO + 4 * r + 4] if hr else None
        for k in range(4):
            x = first + k
            if not 0 <= x < WIDTH:
                continue
            b = ev[k]
            if hr:
                if b:
                    top[x] = (top[x] & M[b]) | b
                if od[k]:
                    bot[x] = (bot[x] & M[od[k]]) | od[k]
            elif b:
                top[x] = bot[x] = (top[x] & M[b]) | b
    return bytes(top), bytes(bot)


@functools.lru_cache(maxsize=4)
def wheel_model(car):
    return wheels.Model(car)


def car_wheels(lines, car, f, top, phase, x0, lo, hi):
    """lines (per line its four scanlines) with the car's (frame f, 0-8, at
    top, its window's first byte x0, shown lo-hi) rear wheels' tread over it
    as src/native/wheels.asm draws it at the band phase shown
    (tools/road/wheels.py Model: a row's bytes on its two scanlines)."""
    for y, bs in wheel_model(car).rows(f, top, phase):
        j, half = y >> 1, y & 1
        w = bytearray(lines[j][2 * half])
        for b, v in bs:
            if lo <= x0 + b < hi:
                w[x0 + b] = v
        lines[j][2 * half] = lines[j][2 * half + 1] = bytes(w)
    return lines


def expected(data, rec, car, glyphs, image, odd, hr_on, per_line=None):
    """The screen's 50 lines for a record: per line its four scanlines
    (WIDTH bytes each; 1 and 3 as 0 and 2): the road, the sprites over it
    (the traffic's odd rows: odd, its objects on: hr_on), the car over
    them. per_line: on each line only the first that many sprites there."""
    shape, phase = rec[1], rec[2]
    first = data[4 * shape + 2]
    sky = (first - cpcref.FIRST_LINE) // 2
    out = []
    for j in range(50):
        if j < sky:
            out.append(bytes(WIDTH))
            continue
        y = cpcref.FIRST_LINE + 2 * j
        row = (j - sky) >> 2
        mb, neg = rec[53 + 2 * row], rec[54 + 2 * row]
        out.append(line_pens(data, shape, y, rec[3 + j], mb, neg,
                                         LIT[phase if phase < 6 else 0], LEFT, 2 * WIDTH))
    spr = sprites(rec)
    on = (lambda j: spr) if per_line is None else \
        (lambda j: [s for s in spr if 0 <= j - s[0] < 8][:per_line])
    out = [sprites_over(w, j, on(j), image, odd, sky, hr_on) for j, w in enumerate(out)]
    f = rec[79] - 1
    top = rec[80] if 0 <= f < 9 else 0      # (a big frame: the sprites')
    x0 = car_x(rec)                         # (cut at the screen's edges)
    lo, hi = max(x0, 0), min(x0 + CAR_W, WIDTH)
    if lo >= hi:
        top = 0
    lines = [[t, t, b, b] for t, b in out]
    for j in range(CAR_P0, 50):
        y = cpcref.FIRST_LINE + 2 * j
        for half in (0, 1):
            r = y + half - top
            if top and 0 <= r < CAR_ROWS:
                o = (f * CAR_ROWS + r) * CAR_W - x0
                w = out[j][half]
                w = w[:lo] + car_window(w[lo:hi], car[o + lo:o + hi]) + w[hi:]
                lines[j][2 * half] = lines[j][2 * half + 1] = w
    if top:                             # its rear wheels' tread at the band
        lines = car_wheels(lines, car, f, top, phase, x0, lo, hi)   # phase's
    if rec[89]:
        cells = hud_cells(rec)
        for j in range(HUD_PAIRS):
            row = cells[HUD_COLS * (j // 4):HUD_COLS * (j // 4) + HUD_COLS]
            for line in range(4):
                w = bytearray(lines[j][line])
                r = 2 * (j % 4) + line // 2
                for col, g in enumerate(row):
                    if g != HUD_NONE:
                        w[4 * col:4 * col + 4] = glyphs[32 * g + 4 * r:32 * g + 4 * r + 4]
                lines[j][line] = bytes(w)
    for w in lines:                     # (1 and 3: 0 and 2 again)
        w[1], w[3] = w[0], w[2]
    return lines


def main(dsk, sym_path, road_path, trace_path, count=None):
    sym = symbols(sym_path)
    data = open(road_path, 'rb').read()
    trace = open(trace_path, 'rb').read()
    car = open(os.path.join(os.path.dirname(road_path), 'car.bin'), 'rb').read()
    glyphs = open(os.path.join(os.path.dirname(sym_path), 'bank5.bin'), 'rb').read()[HUD_AT:]
    nimg = os.path.splitext(trace_path)[0] + '.nimg'   # (a native's records: their images as they were)
    if not os.path.exists(nimg):
        raise SystemExit(f'{trace_path}: no .nimg beside it (ref_record.py\'s, six_trace.py\'s)')
    native_img = native_images(nimg, trace)
    c6 = None
    n = len(trace) // RECORD if count is None else min(int(count), len(trace) // RECORD)
    c = CPC()
    c.run_frames(150)
    c.insert_disc(dsk)
    c.type_text('RUN"CROSS\n')
    for _ in range(1500):                   # (until the core counts frames:
        c.run_until(None, 20_000)           # main's address is in the ROM too;
                                            # a frame at a time: off at its 2nd,
                                            # before the flow begins a horizon's
                                            # read, which then shows in the
                                            # first pictures)
        f = c.read_ram(sym['frames'], 2)
        if c.read_ram(0, 2) == b'\xF3\xC3' and 2 <= (f[0] | f[1] << 8) < 100:
            break
    else:
        raise SystemExit('the core never started')
    for v in ('logic_on', 'keys_on', 'road_half'):  # (the game off: the trace is
        c.write_ram(sym[v], b'\x00')                # the state; every line, every
                                                    # cell as soon as it changes)
    c6 = ctypes.cast(__import__('cpc')._lib.cpcemu_ram_ptr(c._h, 4 + 2), ctypes.c_void_p).value
    per_line = int(os.environ['N1_PER_LINE']) if os.environ.get('N1_PER_LINE') else None
    capped = lists = lines_over = 0
    half = bool(os.environ.get('N1_HALF'))
    image_of = lambda k: native_img[k][0]  # (the native's image and odd rows, as they were)
    odd_of = lambda k: image_of(k)[HR_LO:HR_HI] if half else native_img[k][1]
    # (the traffic's tiles by their colours, not by place as the art draws
    # them, convert.traffic: the expected screen is drawn from the same
    # image as the native's)
    last_image = None
    shots = dict(s.split(':', 1) for s in os.environ.get('N1_SHOTS', '').split(',') if s)
    shots = {int(k): v for k, v in shots.items()}   # (N1_SHOTS=step:file.png,...)
    checked = bad = 0
    shown_records = []
    f0 = c.read_ram(sym['frames'], 2)
    for k in range(n):
        if per_line:                        # (past spr_idx's k a line)
            c.write_watch(sym['spr_idx'] + per_line * 50, sym['spr_need'] - 1)
        if not c.run_until(sym['step'], 2_000_000):
            raise SystemExit(f'step {k}: the core stopped stepping')
        if per_line:
            for pc, a, _ in c.writes():         # (others: texts.asm's txt_buf)
                if sym['spr_build_idx'] <= pc < sym['spr_frame']:
                    bad += 1
                    print(f'step {k}: spr_build_idx wrote #{a:04X} (pc #{pc:04X})')
            if c.read_ram(sym['spr_idx_ok'], 1)[0]:     # (the lists spr_new's)
                lists += 1
                new = c.read_ram(sym['spr_new'], 4 * c.read_ram(sym['spr_n'], 1)[0])
                cnt = c.read_ram(sym['spr_cnt'], 50)
                idx = c.read_ram(sym['spr_idx'], per_line * 50)
                for j in range(50):
                    on = [i for i in range(0, len(new), 4) if 0 <= j - (new[i] ^ 0x80) + 0x80 < 8]
                    lines_over += len(on) > per_line
                    if list(idx[per_line * j:per_line * j + cnt[j]]) != on[:per_line]:
                        bad += 1
                        print(f'step {k}: line {j}\'s list {list(idx[per_line * j:per_line * j + cnt[j]])}, '
                              f'not {on[:per_line]}')
        shown = c.read_ram(sym['shown'], 1)[0]
        scr = sym['scr_a'] if shown == CRTC_A else sym['scr_b']
        r = c.read_ram(scr + 7, 2)
        r = r[0] | r[1] << 8
        if k > 2 and r > 0:
            if not shown_records or shown_records[-1] != r:
                shown_records.append(r)
                rec = trace[(r - 1) * RECORD:r * RECORD]
                if rec[1] < 22 and not 0x0A <= rec[79] <= 0x19:  # (a big car frame: its
                                                    # tiles the native's own, from C5)
                    base = 0x8000 if shown == CRTC_A else 0xC000
                    want = expected(data, rec, car, glyphs, image_of(r - 1), odd_of(r - 1),
                                    hr_steps(r - 1))
                    cap = per_line and expected(data, rec, car, glyphs, image_of(r - 1),
                                                odd_of(r - 1), hr_steps(r - 1), per_line)
                    for j in range(50):
                        a = base + (j & 1) * 0x2000 + (j >> 1) * WIDTH
                        got = [c.read_ram(a + o, WIDTH) for o in (0, 0x800, 0x1000, 0x1800)]
                        checked += 1
                        if got != want[j] and cap and cap[j] != want[j] and all(
                                p in (q, x) for g, w, y in zip(got, want[j], cap[j]) for p, q, x in zip(g, w, y)):
                            capped += 1             # (the last ones left out)
                        elif got != want[j]:
                            bad += 1
                            if bad <= 5:
                                diff = sum(1 for g, w in zip(got, want[j]) for p, q in zip(g, w) if p != q)
                                print(f'step {k}: record {r} (shape {rec[1]}) line {j}: '
                                      f'{diff} bytes differ' + (' at ' + str(sorted({i for g, w in zip(got, want[j]) for i, (p, q) in enumerate(zip(g, w)) if p != q})) if os.environ.get('N1_WHERE') else ''))
        if bad and os.environ.get('N1_FIRST'):     # (a mutant's run: stopped at the first wrong screen)
            raise SystemExit(f'the screen is wrong (N1_FIRST: at step {k} of {n}, {checked} lines checked)')
        if k in shots:
            c.screenshot(shots[k], scale=2, aspect=True)
        img = (image_of(k), odd_of(k))
        if img != last_image:                   # the sprites' graphics into C6,
            ctypes.memmove(c6 + SPR_IMAGE, img[0], len(img[0]))     # the traffic's
            c.write_ram(sym['hr_odd'], img[1])                      # odd rows
            v = sym['spr_img_v']
            c.write_ram(v, bytes([(c.read_ram(v, 1)[0] + 1) & 0xFF]))
            last_image = img
        c.write_ram(sym['hr_ok'], bytes(hr_steps(k)))  # (the objects at full resolution)
        c.write_ram(sym['rs'], trace[k * RECORD:(k + 1) * RECORD] + bytes([(k + 1) & 0xFF, (k + 1) >> 8]))
        while c.read_ram(sym['job_on'], 1)[0]:      # (the flow's horizon read, by
            c.run_until(None, 1000)                 # the interrupt: to its end)
        c.write_ram(HZ_MAGIC, b'\x00\x00')  # (no horizon: the traces have none; the
                                            # flow may have read one before)
    f1 = c.read_ram(sym['frames'], 2)
    frames = (f1[0] | f1[1] << 8) - (f0[0] | f0[1] << 8)
    print(('half resolution (N1_HALF): ' if half else '')
          + f'{n} steps in {frames} frames; {len(shown_records)} pictures shown '
          f'({len(shown_records) / n:.2f} a step, {len(shown_records) * 50 / max(frames, 1):.1f} a second); '
          f'{checked} lines checked, {bad} wrong' + (
              f'; {lists} per-line lists checked ({lines_over} lines with more than {per_line}), '
              f'{capped} lines shown with those left out' if per_line else ''))
    if bad:
        raise SystemExit('the screen is wrong')


if __name__ == '__main__':
    if len(sys.argv) < 5:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
