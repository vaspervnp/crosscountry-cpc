#!/usr/bin/env python3
"""The test of the arches (src/native/arch.asm) on the finished pictures.
A flow (its input script, flow_script.py's .script, the reference's: its
writes and its pad; road_half 0, as n1's harness: the road's marks every picture) run
up to its handshake n, each picture checked once it is whole (frame_draw
just after car_frame, its hidden screen) against what the game's state
says it should show, not against arch.asm's own records:
  - the arches: the objects $1E of size 2-9 in the slots while v_arches_on is on
    and the gate (v_gate_size) isn't (arch_tiles's); each one's shift rs_scroll at its
    feet's line pair (arches.py FEET) in the render state taken at
    frame_draw, halved; the design the stage's (arches.py STAGES, v_stage).
    The screen's record (arch_rec_a, arch_rec_b: sizes, shifts) and
    arch_pp compared with them;
  - every byte of that design on the window (arches.py draw()), all 4
    scanlines, and every byte an arch covered in an earlier picture on this
    screen, left since (not yet seen as it should be: it stays to be seen),
    with what should be there: on the road's lines n1's model of a line
    (n1_test.py: the road from the render state), on the horizon's the
    stage's panorama (skyline.py's pixels) at the render's scroll and rows
    (horizon.asm hz_params' immediates; the tails the stage's: horizon.py
    stage()), sky outside its rows; the arches over them, the sprites over
    those (n1_test.sprites_over), the car over all (its frame's pixels,
    pen 0 see-through; its rear wheels' tread at the render state's band
    phase, n1_test.car_wheels').  Not checked (the bytes left stay to be
    seen): a shown text's lines; pictures with the start's picture, the
    gate, a big car frame, not a race's or the demo's, or the horizon not
    an arches' stage's.
  --steer=x    the player's x held at x from 150 handshakes before each of
               the flow's arch zones to its end (off the road beside the
               pillars: the car's window over them); with --from=h, from
               handshake h on
  --timeup=h   at handshake h the time poked 2, the script's time writes left
               out from there: the race over (the script's pad while it
               goes on, its arches on), in its state $0D right and button 1
               pressed by turns, then nothing pressed: the name entry left
               to time out, the ranking, the demo (its first pictures: the
               last race's arches gone); in the time up's frames ($0D: the
               objects still, no sprite table made) the sizes drawn the
               last table's
  --min=k      at least k pictures checked (else it fails: the arches or
               what they stand on not shown as they should be, e.g. the
               horizon not in)
  --min-window=k  at least k of the arches' bytes checked in the car's
               window (else it fails: with --steer, the car held where its
               window is over the pillars in too few pictures, e.g. after
               a flow's race moved, for the car over the arches)
  --zones=F    the arch zones --steer holds the car in from F, a recording
               of the flow's RAM (ref_record.py's, the reference's; read by
               flow_test.py load_flow); without it none.  The horizons'
               stream tails from the set's image, NB's set.img
Prints the pictures, the arches' bytes and those left behind checked, per
size the pictures, the shifts seen, cut at the window's edges; exits
non-zero if any is wrong, or fewer than --min checked, or fewer than
--min-window bytes in the car's window.

Usage: arch_test.py crosscountry.dsk core.sym flow.script [n] [--steer=x
       [--from=h]] [--timeup=h] [--min=k] [--min-window=k] [--zones=F]
"""
import collections
import ctypes
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'road'), os.path.join(HERE, '..', 'sprites')]
from flow_test import Flow, load_flow  # noqa: E402
import flow_script  # noqa: E402
from course import native  # noqa: E402
import arches  # noqa: E402
import n1_test  # noqa: E402
from n1_test import car_window, line_pens  # noqa: E402
import horizon  # noqa: E402
import skyline  # noqa: E402
from banner import TXT_SHOWN  # noqa: E402  (texts.asm txt_shown: 3 bytes a screen, its kind first)
from cpcref import mode0, FIRST_LINE  # noqa: E402

SRC = os.path.join(HERE, '..', '..', 'src', 'native', 'arch.asm')
LINES, SCR_W = 50, 64
CAR_P0, CAR_W, CAR_ROWS = n1_test.CAR_P0, n1_test.CAR_W, n1_test.CAR_ROWS
CAR_BYTE = n1_test.CAR_BYTE
TXT_PAIRS = range(8, 26)                # (the texts' lines: texts.asm)
GATE_SHOWN = horizon.HZ_T + 0x800 + 60  # (gate.asm: per screen, it showed the gate)
SPR_IMAGE, HR_LO, HR_HI = 0x1000, n1_test.HR_LO, n1_test.HR_HI
RACE_STATES = (0x05, 0x0A, 0x0B)        # (the demo's, the race's: n1's model)
BIG_FRAMES = range(0x0A, 0x1A)          # (the car's big frames: sprites)
LEAD = 150


def slots_on(ram):
    """The sizes on from the logic's RAM (C000-...): 2-9, a bit each (size -
    2), while v_arches_on is on and v_gate_size (the gate) isn't."""
    on = 0
    if ram[0x247] and not ram[0x223]:
        for k in range(6):
            if ram[0x3A0 + 32 * k] == 0x1E and 2 <= ram[0x3A1 + 32 * k] <= 9:
                on |= 1 << (ram[0x3A1 + 32 * k] - 2)
    return on


def sbyte(v):
    return v - 256 if v & 0x80 else v


def main(dsk, sym_path, trace_path, *rest):
    opts = dict(a[2:].split('=', 1) for a in rest if a.startswith('--'))
    rest = [a for a in rest if not a.startswith('--')]
    if not trace_path.endswith('.script'):
        raise SystemExit(f'arch_test.py: {trace_path}: not a flow\'s input script (.script)')
    head, srecs = flow_script.load(trace_path)  # (the arches' zones from --zones=, a recording of
    recs = load_flow(opts['zones'])[1] if 'zones' in opts else [(h, bytes(0x2000)) for h in  # the flow's RAM)
                                                                      range(len(srecs))]
    if len(recs) != len(srecs):
        raise SystemExit(f'arch_test.py: {opts["zones"]}: {len(recs)} handshakes, the script\'s {len(srecs)}')
    steer = int(opts['steer']) if 'steer' in opts else None
    timeup = int(opts['timeup']) if 'timeup' in opts else None
    steer_from = int(opts['from']) if 'from' in opts else None
    n = int(rest[0]) if rest else len(recs)
    if n > len(recs):
        raise SystemExit(f'{trace_path}: {len(recs)} handshakes, not {n}')
    zones = []
    for h, (_, ram) in enumerate(recs):
        if slots_on(ram):
            if zones and h <= zones[-1][1] + 30:
                zones[-1][1] = h
            else:
                zones.append([h, h])
    rec_at = int(re.search(r'^ARCH_V5\s+equ\s+#([0-9A-F]+)', open(SRC).read(), re.M).group(1), 16)
    build = os.path.join(os.path.dirname(sym_path), '..')
    road = open(os.path.join(build, 'road', 'road.bin'), 'rb').read()
    car = open(os.path.join(build, 'road', 'car.bin'), 'rb').read()
    rom = open(os.path.join(os.path.dirname(sym_path), 'set.img'), 'rb').read()
    tails, panorama = {}, {}            # (the arches' stages' horizons: their tails, rows)
    for st in sorted(set(arches.STAGES)):
        streams, _ = horizon.stage(rom, st)
        tails[b''.join(streams[k][64 - horizon.HEAD[k]:] for k in range(4))] = st
        p = skyline.panorama(st)
        panorama[st] = [bytes(mode0(r[2 * j], r[2 * j + 1]) for j in range(len(r) // 2)) for r in p.px]
    f = Flow(dsk, sym_path)
    c, S = f.c, f.sym
    c.write_ram(S['road_half'], b'\x00')
    lib = __import__('cpc')._lib
    c4, c5, c6 = (ctypes.cast(lib.cpcemu_ram_ptr(c._h, 4 + k), ctypes.c_void_p).value for k in range(3))
    code = c.read_ram(S['frame_draw'], 0x100)
    k = code.find(bytes((0xCD, S['car_frame'] & 255, S['car_frame'] >> 8)))
    assert k > 0, 'frame_draw calls no car_frame'
    fd, end = S['frame_draw'], S['frame_draw'] + k + 3     # (just after: the picture whole)
    lines = {s: [int.from_bytes(c.read_ram(S['lines_a' if s == 0 else 'lines_b'] + 2 * j, 2), 'little')
                 for j in range(LINES)] for s in (0, 1)}
    designs = {S['arch_town']: 'town', S['arch_tulips']: 'tulips'}
    models = {}
    st = collections.Counter()
    sizes = collections.defaultdict(collections.Counter)
    shifts = collections.defaultdict(set)
    bad = []
    taken = {}
    left = {0: set(), 1: set()}         # per screen: bytes arches covered, not yet seen right

    def c4b(a):
        return ctypes.string_at(c4 + a - 0x4000, 1)[0]

    def take():                         # (frame_draw: ix -> the screen drawn)
        taken[0 if c.regs()['ix'] == S['scr_a'] else 1] = dict(
            rec=c.read_ram(S['rs'], 283), image=ctypes.string_at(c6 + SPR_IMAGE, 0xAA0),
            odd=c.read_ram(S['hr_odd'], HR_HI - HR_LO), hr=tuple(c.read_ram(S['hr_ok'], 2)))

    def horizon_line(j, stage):
        """Line j of the horizon as hz_frame left it for this picture."""
        p = (j + 62) // 4 - c4b(S['hz_su_k'] + 1)
        if stage is None or not 0 <= p < c4b(S['hz_su_n'] + 1):
            return bytes(SCR_W)
        row = panorama[stage][4 * p + (j + 2) % 4]
        s2 = c4b(S['hz_fr_klo'] + 1) | (c4b(S['hz_fr_khi'] + 1) & 1) << 8
        return (row + row)[s2:s2 + SCR_W]

    made_on = [0]                           # (the slots' sizes at the last picture checked outside $0D:
                                            # that table's arches, arch_on, since each such picture's drawn
                                            # sizes are checked against those slots)

    def check(h, scr):
        t = taken[scr]
        st['pictures'] += 1
        rs = t['rec']
        ram = c.read_ram(native(0xC000), 0x460)
        on = slots_on(ram)
        if ram[0x102] == 0x0D:                  # (the time up's frames, timeup_step's: the objects still, no
            on = made_on[0]                     # sprite table made again: its arches the last table's, as the
        else:                                   # logic's name table keeps them, made_on's; one is drawn on
            made_on[0] = on                     # the goal flow's time up at 8209)
        rec = ctypes.string_at(c5 + rec_at + 9 * scr - 0x4000, 9)
        if rec[0] != on:
            st['pictures with other sizes than the slots\''] += 1
            bad.append(f'handshake {h} screen {"AB"[scr]}: the sizes drawn {rec[0]:08b}, the slots\' {on:08b}')
        want = bytearray(9)
        want[0] = on
        for i, s in enumerate(arches.SIZES):
            if on >> (s - 2) & 1:
                want[1 + i] = (sbyte(rs[3 + arches.FEET[s]]) >> 1) & 255
                if rec[0] >> (s - 2) & 1 and rec[1 + i] != want[1 + i]:
                    st['shifts not rs_scroll at the feet, halved'] += 1
                    bad.append(f'handshake {h} screen {"AB"[scr]}: size {s} shifted {sbyte(rec[1 + i])}, '
                               f'rs_scroll at its feet {sbyte(rs[3 + arches.FEET[s]])}')
        want = bytes(want)
        design = None
        if on:
            st['pictures with arches'] += 1
            design = arches.STAGES.get(ram[0x1F6])
            pp = designs.get(int.from_bytes(c.read_ram(S['arch_pp'], 2), 'little'))
            if design is None or pp != design:
                st['pictures with another design than the stage\'s'] += 1
                bad.append(f'handshake {h}: stage {ram[0x1F6]}\'s arches drawn as {pp}, not {design}')
                if design is None:
                    design = pp or 'town'
            for i, s in enumerate(arches.SIZES):
                if on >> (s - 2) & 1:
                    dx = sbyte(want[1 + i])
                    sizes[s]['pictures'] += 1
                    shifts[s].add(dx)
                    if dx + 32 - arches.HALF[s] - 1 < 0:
                        sizes[s]['cut at the left'] += 1
                    if dx + 32 + arches.HALF[s] + 1 > SCR_W:
                        sizes[s]['cut at the right'] += 1
        key = (want, design)
        if key not in models:
            m = [[None] * SCR_W for _ in range(LINES)]
            for i, s in enumerate(arches.SIZES):
                if on >> (s - 2) & 1:
                    arches.draw(m, s, sbyte(want[1 + i]), design)
            models[key] = m, {(j, b) for j in range(LINES) for b in range(SCR_W) if m[j][b] is not None}
        m, mine = models[key]
        left[scr] |= mine
        if not left[scr]:
            return
        why = None
        if ram[0x102] not in RACE_STATES or rs[1] >= 22:
            why = 'not a race\'s'
        elif rs[79] in BIG_FRAMES:
            why = 'a big car frame'
        elif ctypes.string_at(c6 + S['start_on'] - 0x4000, 2)[scr]:
            why = 'the start\'s picture'
        elif c.read_ram(GATE_SHOWN + scr, 1)[0]:
            why = 'the gate'
        stage = tails.get(b''.join(c.read_ram(horizon.HZ_T + 0x800 * k + 64, 256) for k in range(4)))
        sky = (road[4 * rs[1] + 2] - FIRST_LINE) // 2 if why is None else 0
        if why is None and stage is None and any(j < sky for j, _ in left[scr]):
            why = 'the horizon not an arches\' stage\'s'
        if why is None and c.read_ram(S['road_sky_i'], 1)[0] != sky:
            why = 'the road\'s sky line not the render state\'s'
        if why:
            st[f'pictures not checked ({why})'] += 1
            return
        st['pictures checked'] += 1
        txt = c.read_ram(TXT_SHOWN + 3 * scr, 1)[0]
        spr = n1_test.sprites(rs)
        frame, top = rs[79] - 1, rs[80]
        if not 0 <= frame < 9:
            top = 0
        wheel_rows = n1_test.wheel_model(car).rows(frame, top, rs[2]) if top else []
        screen = c.read_ram(0x8000 if scr == 0 else 0xC000, 0x4000)
        base = 0x8000 if scr == 0 else 0xC000
        by_line = collections.defaultdict(list)
        for j, b in left[scr]:
            by_line[j].append(b)
        off = set()                     # (bytes not as they should be)
        wrong = wrong_left = 0
        first = None
        for j, bs in sorted(by_line.items()):
            if txt and j in TXT_PAIRS:
                continue
            if j >= sky:
                row = (j - sky) >> 2
                w = bytearray(line_pens(road, rs[1], FIRST_LINE + 2 * j, rs[3 + j], rs[53 + 2 * row],
                                        rs[54 + 2 * row], n1_test.LIT[rs[2] if rs[2] < 6 else 0],
                                        n1_test.LEFT, 2 * SCR_W))
            else:
                w = bytearray(horizon_line(j, stage))
            for b in range(SCR_W):
                if m[j][b] is not None:
                    w[b] = m[j][b]
            halves = list(n1_test.sprites_over(bytes(w), j, spr, t['image'], t['odd'], sky, t['hr']))
            for half in (0, 1):
                r = FIRST_LINE + 2 * j + half - top
                if top and j >= CAR_P0 and 0 <= r < CAR_ROWS:
                    o = (frame * CAR_ROWS + r) * CAR_W
                    x = halves[half]
                    halves[half] = x[:CAR_BYTE] + car_window(x[CAR_BYTE:CAR_BYTE + CAR_W], car[o:o + CAR_W]) + \
                        x[CAR_BYTE + CAR_W:]
                    for wy, wbs in wheel_rows:      # (its rear wheels' tread)
                        if wy == 2 * j + half:
                            x = bytearray(halves[half])
                            for wb, wv in wbs:
                                x[CAR_BYTE + wb] = wv
                            halves[half] = bytes(x)
            for sl in range(4):
                a = lines[scr][j] - base + 0x800 * sl
                got, exp = screen[a:a + SCR_W], halves[sl >> 1]
                for b in bs:
                    ours = m[j][b] is not None
                    st['arch bytes checked' if ours else 'bytes left behind checked'] += 1
                    if j >= CAR_P0 and CAR_BYTE <= b < CAR_BYTE + CAR_W:
                        st['of them in the car\'s window'] += 1
                    if got[b] != exp[b]:
                        wrong += 1
                        wrong_left += not ours
                        off.add((j, b))
                        if first is None:
                            first = (j, sl, b, got[b], exp[b], 'an arch\'s' if ours else 'left behind')
        left[scr] = {(j, b) for j, b in left[scr] if (j, b) in off or txt and j in TXT_PAIRS} | mine
        if wrong:
            st['pictures wrong'] += 1
            st['bytes wrong'] += wrong
            st['of them left behind'] += wrong_left
            j, sl, b, g, w, what = first
            bad.append(f'handshake {h} screen {"AB"[scr]} sizes {on:08b} record {rec.hex()}: {wrong} bytes wrong '
                       f'({wrong_left} left behind), first pair {j} scanline {sl} byte {b} ({what}): {g:02X}, '
                       f'not {w:02X}')

    def run_to(h, pcs):
        """On to one of pcs in base 1, each picture on the way checked
        (frame_draw: its state, then it whole); the pc reached."""
        while True:
            if not c.run_until(pcs + (fd,), 5_000_000):
                raise SystemExit(f'the flow stopped (pc {c.regs()["pc"]:04X})')
            if c.trace()[-1] == fd:
                take()
                scr = 0 if c.regs()['ix'] == S['scr_a'] else 1
                if not c.run_until(end, 5_000_000):
                    raise SystemExit('frame_draw never ended')
                check(h, scr)
                c.run_until(None, 1)
                continue
            if c.ram_config() & 7 == 0:
                return c.trace()[-1]
            c.run_until(None, 1)

    last_held = 0
    for h in range(n):
        if h:
            run_to(h, (S['flow_frame'],))
        pad, pre, _ = srecs[h]                  # (the script's writes and pad; none after the look:
                                                # flow_script.py load's)
        for a, b in pre:
            if timeup is None or h < timeup or a != 0xDE01:
                c.write_ram(native(a), b)
        if h == timeup:
            c.write_ram(native(0xDE01), b'\x02')
        if pad is not None:
            last_held = ~pad & 0xBF
        held = last_held
        if timeup is not None and h >= timeup:
            state = c.read_ram(native(0xC102), 1)[0]
            if state == 0x0D:
                held = 0x08 if h % 16 < 4 else 0x10 if 8 <= h % 16 < 12 else 0
            elif state != 0x0B:
                held = 0
        if steer is not None and (h >= steer_from if steer_from is not None else
                                  any(a - LEAD <= h <= b for a, b in zones)):
            xb = c.read_ram(native(0xC1E5), 2)
            x = xb[0] | xb[1] << 8
            x -= 0x10000 if x & 0x8000 else 0
            held = held & ~0x0C | (4 if x < steer - 4 else 8 if x > steer + 4 else 0)
        c.write_ram(S['pad'], bytes([~held & 0xBF | 0x40]))

    what = (f'held at x {steer} ' + (f'from handshake {steer_from}' if steer_from is not None else
                                      'by the arches') if steer is not None else '') + \
        (f'the time up at handshake {timeup}' if timeup is not None else '')
    win = st["of them in the car's window"]
    sizes_off = st["pictures with other sizes than the slots'"]
    design_off = st["pictures with another design than the stage's"]
    print(f'{n} handshakes{" (" + what + ")" if what else ""}: {st["pictures"]} pictures, '
          f'{st["pictures with arches"]} with arches, {st["pictures checked"]} checked; '
          f'{st["arch bytes checked"]} arch bytes and {st["bytes left behind checked"]} left behind checked '
          f'({win} in the car\'s window), {st["bytes wrong"]} wrong ({st["of them left behind"]} left '
          f'behind) in {st["pictures wrong"]} pictures; the sizes not the slots\' in {sizes_off}, shifts '
          f'wrong {st["shifts not rs_scroll at the feet, halved"]}, the design not the stage\'s in {design_off}')
    for k, v in sorted(st.items()):
        if k.startswith('pictures not checked'):
            print(f'  {k[9:]}: {v}')
    for s in arches.SIZES:
        if sizes[s]:
            d = shifts[s]
            print(f'  size {s}: {sizes[s]["pictures"]} pictures, shifts {min(d)} to {max(d)}, cut at the left '
                  f'{sizes[s]["cut at the left"]}, at the right {sizes[s]["cut at the right"]}')
    for b in bad[:20]:
        print('  ' + b)
    if bad:
        raise SystemExit('the arches differ')
    if st['pictures checked'] < int(opts.get('min', 1)):
        raise SystemExit(f'{st["pictures checked"]} pictures checked, fewer than {opts.get("min", 1)}')
    if win < int(opts.get('min-window', 0)):
        raise SystemExit(f'{win} of the arches\' bytes checked in the car\'s window, fewer than '
                         f'{opts["min-window"]}')


if __name__ == '__main__':
    main(*sys.argv[1:])
