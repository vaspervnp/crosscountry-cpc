#!/usr/bin/env python3
"""The test of the traffic at full resolution's loads and flags
(src/native/hr.asm hr_load, core.asm hr_ok, gfx.asm gfx_wrote), each
routine called alone in tools/cpcdbg as the game calls it: the game booted
to its flow's first frame (flow_test.py Flow), then a stub in screen B
(&C100: di; a, hl, de set; the routine by gfx_call; jr $).  The flows
(flow_test.py --gfx) check them as the game goes, but there the odd rows
are the even ones (the art's rows twice) and no write but gfx_load's
reaches an object's tiles while its flag is on.

  loads     every part (hr_model_parts), model and object (hr_load: a the part, hl
            its model's number 1-4, its car the
            art's place by gfx.txt's, de its object's tiles): its even rows in the image,
            its odd rows in hr_odd (convert.traffic by place), its flag on,
            the other's as it was, spr_img_v one on, nothing else written
            but SECTOR_BUF and the stack; the NOPs each (interrupts off,
            gfx_call's paging in).  Again from a C4 whose models' odd rows
            differ from their even rows (their pens moved on: gfx.py
            traffic packs them so)
  gfx_wrote the image written from hl to de (past it): an object's flag
            off when the write reaches one of its tiles ($7E-$89, $8A-$95)
            by a byte, kept when it ends or starts a byte short of them
            (from and to each of their edges, a byte either side)
  writers   both flags on, the objects' tiles in the image marked, then one
            writer: the player car's big frames $0A-$19 (gfx_car_img), the
            crowd (gfx_crowd), the sign (gfx_sign), the ending's car
            (gfx_ending), the ranking's image (gfx_rank); each twice, the
            second time its marks inverted (no byte written is both): an
            object's flag off exactly when a byte of its tiles changed
            either time; a big frame's tiles in the image from $2D40 those
            of art/car_big.aseprite, by place (gfx.py car_tiles), each time
  by place  the crowd's frames (gfx_crowd, v_slot0_frame 0-10), the signs
            (gfx_sign, v_sign_frame $28-$50) and the ending's car's frames
            (gfx_ending, v_car_frame $BD-$C1) each written once: its tiles in the
            image (from $3260, $32C0, $3340) those of art/crowd.aseprite
            with art/crowd.json's table, of art/signs.aseprite, of
            art/other.aseprite, by place (gfx.py crowd_frames, signs,
            ending_frames)

Usage: hr_test.py crosscountry.dsk core.sym [--ours]

  --ours    (the only way, its name kept) the expectations from the
            set's image
            (set.img, core.sym's directory's: setimage.py's, what gfx.py
            reads) and tools/native/data/gfx.txt (frozen.py gfx: the parts,
            the models' places, the big frames' lengths, the texts'
            places), the art's tiles by place as gfx.py makes them; the
            crowd's frames img_crowd's (the waver at rest not among them:
            by_place never wrote it)
"""
import ctypes
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from flow_test import Flow, SPR_IMAGE, HR_IMAGE, HR_OBJ, hr_at  # noqa: E402  (C6's, its objects')
from course import native  # noqa: E402
import convert  # noqa: E402
import gfx  # noqa: E402
import cpcref  # noqa: E402
import cpc  # noqa: E402
import frozen  # noqa: E402

STUB = 0xC100                           # (screen B: nothing shown)
OBJ_TILES = ((0x7E, 0x89), (0x8A, 0x95))    # per object its first, last tile
OBJ_DEST = tuple(0x4000 + SPR_IMAGE + HR_IMAGE + HR_OBJ * k for k in range(2))  # (de: #57E0, #58A0)
SECTOR_BUF = (0x3C00, 0x3E00)           # (core.asm)
STACK = (0x3E78, 0x4000)                # (STACK_LOW: disc_job_low.asm)
STUB_AT = (STUB, STUB + 21)
SIGN = 0x28                             # (v_sign_frame: a sign, $28-$50 by 8)
CAR_IMAGE = SPR_IMAGE + (0x2D40 - 0x2000) // 2  # (in C6: the big frames' tiles, gfx_car_img)
CROWD_IMAGE = SPR_IMAGE + (gfx.CROWD_AT - 0x2000) // 2  # (gfx_crowd's)
SIGN_IMAGE = SPR_IMAGE + (0x32C0 - 0x2000) // 2         # (gfx_sign's)
ENDING_IMAGE = SPR_IMAGE + (gfx.ENDING_AT - 0x2000) // 2  # (gfx_ending's)


class Game:
    def __init__(self, dsk, sym_path):
        f = Flow(dsk, sym_path)
        self.c, self.sym = f.c, f.sym
        lib = cpc._lib
        self.bank = [ctypes.cast(lib.cpcemu_ram_ptr(self.c._h, k), ctypes.c_void_p).value for k in range(8)]
        self.c.write_ram(STUB, bytes([0xF3, 0x3E, 0, 0x21, 0, 0, 0x11, 0, 0,     # di, ld a, hl, de
                                      0xCD, (STUB + 16) & 0xFF, (STUB + 16) >> 8,    # call STUB+16
                                      0x18, 0xFE, 0, 0,                         # jr $
                                      0xCD, self.sym['gfx_call'] & 0xFF, self.sym['gfx_call'] >> 8,
                                      0, 0]))                                   # call gfx_call, dw

    def call(self, rout, a=0, hl=0, de=0):
        """The routine run (by gfx_call); -> its NOPs."""
        at = self.sym[rout]
        self.c.write_ram(STUB + 2, bytes([a]))
        self.c.write_ram(STUB + 4, bytes([hl & 0xFF, hl >> 8]))
        self.c.write_ram(STUB + 7, bytes([de & 0xFF, de >> 8]))
        self.c.write_ram(STUB + 19, bytes([at & 0xFF, at >> 8]))
        self.c.set_pc(STUB)
        t = self.c.ticks()
        if not self.c.run_until(STUB + 12, 3_000_000):
            raise SystemExit(f'{rout} never returned (pc {self.c.regs()["pc"]:04X})')
        return (self.c.ticks() - t) / 4 - 14       # (the stub's own: di, the loads, its call)

    def ram(self, k, at, n):                    # (bank k: 0-3 base, 4-7 C4-C7)
        return ctypes.string_at(self.bank[k] + at, n)

    def poke(self, k, at, data):
        ctypes.memmove(self.bank[k] + at, bytes(data), len(data))

    def base(self):
        return b''.join(self.ram(k, 0, 0x4000) for k in range(4))

    def flags(self):
        return tuple(self.c.read_ram(self.sym['hr_ok'], 2))

    def set_flags(self, a, b):
        self.c.write_ram(self.sym['hr_ok'], bytes([a, b]))

    def tiles(self, k):                         # (an object's in the image: C6)
        return self.ram(6, OBJ_DEST[k] - 0x4000, HR_OBJ)


def pens_on(data):
    """Tiles at full resolution with their odd rows' pens moved on (every
    pixel: no odd row its even row)."""
    out = bytearray(data)
    for i in range(0, len(data), 32):
        for r in range(4):
            for j in range(i + 8 * r + 4, i + 8 * r + 8):
                left, right = cpcref.mode0_pens(data[j])
                out[j] = cpcref.mode0(left + 1 & 15, right + 1 & 15)
    return bytes(out)


def parts_of(rom, fz):
    """Per part its first tile, its tiles (hr_model_parts): gfx.txt's (fz: frozen.py
    gfx)."""
    return fz['parts']


def loads(g, rom, full, fz=None):
    """Every part, model and object loaded (C4's from full): -> the wrong
    ones, the NOPs per part."""
    parts = parts_of(rom, fz)
    cars = fz['cars']                           # (bank C's: $8000 on)
    bad, nops = [], {}
    other = 0x5A                                # (the other object's flag: kept)
    for k in range(2):
        for p, (first, n) in enumerate(parts):
            for m, car in enumerate(cars):
                g.set_flags(other, other)
                v = g.c.read_ram(g.sym['spr_img_v'], 1)[0]
                before = g.base()
                image = g.ram(6, 0, 0x4000)
                t = g.call('hr_load', p, m + 1, OBJ_DEST[k])     # (the model's number, 1-4)
                nops.setdefault(p, []).append(t)
                t0 = (car - 0x8000) // 32 + first
                part = full[32 * t0:32 * (t0 + n)]
                even, odd = convert.even_rows(part), convert.odd_rows(part)
                want = bytearray(before)
                hr = g.sym['hr_odd'] + HR_OBJ * k + hr_at(n)     # (its run's first tile: hr_load's)
                want[hr:hr + len(odd)] = odd
                want[g.sym['hr_ok']:g.sym['hr_ok'] + 2] = bytes([1, other] if k == 0 else [other, 1])
                want[g.sym['spr_img_v']] = v + 1 & 0xFF
                after = g.base()
                for lo, hi in (SECTOR_BUF, STACK, STUB_AT):
                    want[lo:hi] = after[lo:hi]
                want_image = bytearray(image)
                d = OBJ_DEST[k] - 0x4000 + hr_at(n)
                want_image[d:d + len(even)] = even
                what = []
                if after != bytes(want):
                    diff = [a for a in range(len(after)) if after[a] != want[a]]
                    what.append(f'{len(diff)} bytes of base RAM ({diff[0]:04X}-{diff[-1]:04X})')
                if g.ram(6, 0, 0x4000) != bytes(want_image):
                    what.append('C6')
                if what:
                    bad.append(f'object {k + 1} part {p + 1} model {m}: {", ".join(what)} not as they should be')
    return bad, nops


def wrote(g):
    """gfx_wrote's edges: -> the wrong ones, how many."""
    bad, n = [], 0
    edges = sorted({0x4000 + SPR_IMAGE + 16 * t + d for first, last in OBJ_TILES
                    for t in (first, last + 1) for d in (-1, 0, 1)})
    for lo in edges:
        for hi in edges:
            if hi <= lo:
                continue
            g.set_flags(1, 1)
            g.call('gfx_wrote', 0, lo, hi)
            n += 1
            reached = [(lo - 0x4000 - SPR_IMAGE) // 16 <= last and (hi - 1 - 0x4000 - SPR_IMAGE) // 16 >= first
                       for first, last in OBJ_TILES]
            want = tuple(int(not r) for r in reached)
            if g.flags() != want:
                bad.append(f'gfx_wrote #{lo:04X}-#{hi - 1:04X}: hr_ok {g.flags()}, not {want}')
    return bad, n


def writers(g, rom, fz=None):
    """Each writer over the image, both flags on: -> the wrong ones, what
    each reached; the big frames' writes whose tiles were not their own."""
    def state(name):
        def poke1(lram_at, v):
            g.c.write_ram(native(lram_at), bytes([v]))
        if name == 'gfx_crowd':                 # (v_slot0_frame not the one shown, v_frame_shown)
            poke1(0xC301, g.c.read_ram(native(0xC11B), 1)[0] + 1 & 0x0F)
        elif name == 'gfx_sign':                # (v_sign_frame not v_sign_shown)
            poke1(0xC204, SIGN)
            poke1(0xC205, SIGN + 8)
        elif name == 'gfx_ending':              # (v_ending_car_on on, v_car_frame a frame not v_ending_car_shown)
            poke1(0xC250, 1)
            poke1(0xC321, 0xBE)
            poke1(0xC24F, 0xBD)
    bad, seen, car_bad = [], [], []
    car = gfx.car_tiles(rom, fz)
    runs = [('gfx_car_img', fr) for fr in range(gfx.CAR_FIRST, gfx.CAR_LAST + 1)]
    runs += [(name, 0) for name in ('gfx_crowd', 'gfx_sign', 'gfx_ending', 'gfx_rank')]
    for name, a in runs:
        changed, got = [False, False], set()
        for inv in (0, 0xFF):
            mark = bytes((37 * i + 11 & 0xFF) ^ inv for i in range(HR_OBJ))
            for k in range(2):
                g.poke(6, OBJ_DEST[k] - 0x4000, mark)
            g.set_flags(1, 1)
            state(name)
            g.call(name, a)
            got.add(g.flags())
            for k in range(2):
                changed[k] |= g.tiles(k) != mark
            if name == 'gfx_car_img':
                want = car[a - gfx.CAR_FIRST]
                img = g.ram(6, CAR_IMAGE, len(want))
                if img != want:
                    car_bad.append(f'gfx_car_img {a:02X}: {sum(p != q for p, q in zip(img, want))} of its '
                                   f'{len(want)} bytes in the image not its tiles\' (the art\'s, by place)')
        if name == 'gfx_ending':
            g.c.write_ram(native(0xC321), b'\x00')
        want = tuple(int(not ch) for ch in changed)
        what = f'{name}{f" {a:02X}" if name == "gfx_car_img" else ""}'
        seen.append((what, want))
        if got != {want}:
            bad.append(f'{what}: hr_ok {sorted(got)}, not {want} (its tiles written: '
                       f'{["no", "yes"][changed[0]]}, {["no", "yes"][changed[1]]})')
    return bad, seen, car_bad


def crowd_frames(rom, fz):
    """The crowd's frames as img_crowd writes them, v_slot0_frame 0-10, ours: 320 CPC
    bytes each (from art/crowd.aseprite and art/crowd.json's table alone)."""
    pool, table = gfx.crowd(rom)
    return [b''.join(pool[16 * t:16 * t + 16] for t in table[20 * f:20 * f + 20]) for f in range(len(table) // 20)]


def ending_frames(rom, fz):
    """The ending's car's frames, v_car_frame $BD-$C1, ours: 256 CPC bytes each
    (gfx.py ending's alone)."""
    ours = gfx.ending(rom)
    return [ours[256 * k:256 * (k + 1)] for k in range(gfx.ENDING[2])]


def by_place(g, rom, fz=None):
    """Each frame of the crowd, each sign and each frame of the ending's car
    written: -> the wrong ones."""
    bad = []
    for f, want in enumerate(crowd_frames(rom, fz)):
        g.c.write_ram(native(0xC11B), bytes([0xFF]))
        g.c.write_ram(native(0xC301), bytes([f]))
        g.call('gfx_crowd')
        if g.ram(6, CROWD_IMAGE, len(want)) != want:
            bad.append(f'gfx_crowd {f}: its tiles in the image not the art\'s (by place)')
    signs = gfx.signs(rom, fz)
    for k in range(gfx.SIGNS):
        g.c.write_ram(native(0xC204), bytes([SIGN + 8 * k, 0]))
        g.call('gfx_sign')
        if g.ram(6, SIGN_IMAGE, 320) != signs[320 * k:320 * (k + 1)]:
            bad.append(f'gfx_sign {SIGN + 8 * k:02X}: its tiles in the image not the art\'s (by place)')
    for f, want in enumerate(ending_frames(rom, fz)):
        for a, v in ((0xC250, 1), (0xC24F, 0), (0xC321, 0xBD + f)):   # (v_ending_car_on on, v_car_frame not v_ending_car_shown)
            g.c.write_ram(native(a), bytes([v]))
        g.call('gfx_ending')
        if g.ram(6, ENDING_IMAGE, len(want)) != want:
            bad.append(f'gfx_ending {0xBD + f:02X}: its tiles in the image not the art\'s (by place)')
    g.c.write_ram(native(0xC321), b'\x00')
    return bad


def main(dsk, sym_path, *rest):
    g = Game(dsk, sym_path)
    with open(os.path.join(os.path.dirname(sym_path), 'set.img'), 'rb') as f:     # (the set's image and
        rom = f.read()                          # gfx.txt)
    assert len(rom) == 0x40000, 'set.img: not a set\'s image'
    fz = frozen.gfx()
    full = convert.traffic(rom)
    bad, nops = loads(g, rom, full, fz)
    c4 = g.ram(4, 0, 0x4000)                    # (the models with other odd rows)
    on = pens_on(full)
    block = gfx.traffic(rom, 0x4000 + gfx.GFX_AT, fz, on)[0]
    assert gfx.GFX_AT + len(block) <= gfx.HZ_AT
    g.poke(4, gfx.GFX_AT, block)
    bad_on, _ = loads(g, rom, on, fz)
    g.poke(4, 0, c4)
    bad += bad_on
    bad_w, edges = wrote(g)
    bad_x, seen, bad_car = writers(g, rom, fz)
    bad_drawn = by_place(g, rom, fz)
    for line in (bad + bad_w + bad_x + bad_car + bad_drawn)[:20]:
        print(line)
    parts = parts_of(rom, fz)
    print('the loads (hr_load), NOPs per part (its tiles): ' + ', '.join(
        f'{p + 1} ({n}) {min(nops[p]):.0f}-{max(nops[p]):.0f}' for p, (_, n) in enumerate(parts)))
    print(f'loads: {2 * 2 * 36 - len(bad)} of 144 right (72 of the art, 72 with its odd rows\' pens '
          f'moved on: {sum(a != b for a, b in zip(convert.odd_rows(on), convert.odd_rows(full)))} '
          f'of their {len(full) // 2} bytes other)')
    print(f'gfx_wrote: {len(bad_w)} of {edges} writes wrong; the writers: {len(bad_x)} of {len(seen)} wrong '
          f'(object 1\'s tiles written by {sum(not w[0] for _, w in seen)}, object 2\'s by '
          f'{sum(not w[1] for _, w in seen)}); the car\'s big frames: {len(bad_car)} of '
          f'{2 * len(gfx.car_frames(rom, fz))} writes not their tiles by place; the crowd\'s frames, '
          f'the signs and the ending\'s car\'s frames: {len(bad_drawn)} of '
          f'{len(crowd_frames(rom, fz)) + gfx.SIGNS + gfx.ENDING[2]} not by place')
    if bad or bad_w or bad_x or bad_car or bad_drawn:
        raise SystemExit('the traffic\'s loads or flags, or the big frames\', the crowd\'s, the signs\' '
                         'or the ending\'s car\'s tiles, differ')


if __name__ == '__main__':
    if len(sys.argv) not in (3, 4) or sys.argv[3:] not in ([], ['--ours']):
        sys.exit(__doc__)
    main(*sys.argv[1:])
