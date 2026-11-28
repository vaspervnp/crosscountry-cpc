#!/usr/bin/env python3
"""The native flow machine and its checks: the native game booted to its
first frame handshake (flow_frame, and the race loop's four) and run a
handshake at a time (Flow), its pages (places: course.py PAGES and
FLOW_PAGES, the logic's RAM at its native places; flow_script.py pages
reads them back at the logic's addresses), and what the native is checked
by alone; what the tests import (flow_script.py, flow_diff.py,
logic_diff.py, disc_test.py, arch_test.py, hr_test.py, ref_record.py,
sound_test.py, sound_equiv.py, autopilot.py, course_bot.py and the
others).  The reference's scripts are the autopilot's: no pacing in them
(no idle frames' writes, no job run again: a script that would run a job
again is refused).

At each handshake, an object drawn at full resolution
(src/native/hr.asm, core.asm hr_ok) must have both its rows those of the
part its model loaded (mdl_1, mdl_2: the model's number 1-4), as hr_load
unpacks them from the native's own C4 stream (flow_script.py Checks;
against the art, flow_script.py ArtCheck), its even rows in the image
(nothing else written over them since: gfx.asm gfx_wrote), its odd rows in
hr_odd; a model not a number 1-4, or a part's rows not its tiles, stops
the run, so that the check never compares nothing (a number taken for a
place gives no rows, and a check of none passes whatever the rows; its
bytes compared said).  Which object is
on: one whose model's part was the image's last write must be (core.asm
img_model: its mdl_1/mdl_2 new since a handshake before, its version still
spr_img_v's), and each traffic sprite in the list (spr_new) has its own
object's flag (bit 7 of its image offset: sprites.asm spr_build), but
while the image is newer than the list (spr_img_v neither screen's: the
list is the one drawn, not yet made again).  (The art's odd rows are its
even rows yet, and no flow writes over an object on but by gfx_load:
hr_test.py checks the loads from other odd rows, and every writer's
flags, alone.)

And at each handshake after the race loop's job #12 the traffic's models
the native has loaded (mdl_1, mdl_2: model, part) must be those of the
objects its sprite table was just made from ($C360/$C361/$C208,
$C380/$C381/$C20A, not changed between): the logic sends both in one
interrupt (job_race_car: the sprite table's upload, img_models), so no picture draws a car's layout with
another size's images (models_off).

And at each handshake the start's banner (src/native/banner.asm) on each
picture drawn since the handshake before (frame_draw's count, the screens
by turns): one that shows the lights (texts.asm txt_shown: TK_LIGHT) has
its rows (tools/native/banner.py, the art's) at pairs 9-15, the first on
scanlines 0-1, the second on 2-3, the second rows in the horizon's T4-T7
then, and its poles; but none of it while stage 0's horizon is not in
(its magic not there at the handshake before and this one; either when it
came between).  Each picture of it checked has its bytes overwritten then
(poison): the next picture on that screen must write them all again, the
banner's or, the first without it, its lines' (a scanline with more than
BAN_LEFT of the poison's bytes, a pole's two on a scanline: left; or of
its own: drawn); and no other picture without the lights has it.
"""
import json
import os
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'cpcdbg'))
sys.path.insert(0, HERE)
from cpcdbg import CPC  # noqa: E402
from n1_test import symbols  # noqa: E402
from course import PAGES, FLOW_PAGES, native  # noqa: E402
import banner  # noqa: E402
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
import cpcref  # noqa: E402

SPR_IMAGE = 0x1000                      # in C6 (src/native/sprites.asm)
SPR_SIZE = 0xAA0
CAR_TILES = ((0x2D40 - 0x2000) // 2, (0x2FC0 - 0x2000) // 2)   # (img_player's: the native's
                                        # car is its own, src/native/car.asm)
CAR_OVER = 0x300                        # (its big frames' past them, at most: as the
                                        # native's picture shows the frame, gfx.asm)

RANKING = (0x10, 0x11)
FLOW_PTRS = (0xC230, 0xC233, 0xC237)        # into the high scores, the screen image
SCREEN = (0xD400, 0xDA00)
# the traffic's models (img_models, in the interrupt of jobs 4, #C, #14: job_title,
# job_race_car, job_timeup): per object its kind as a car ($C360 $10, $C380 $12), its
# frame's first (its frame +1: $1C-$24, $25-$2D, a part of its model each,
# hr_model_parts), the frame last loaded ($C206, $C207), its model ($C208, $C20A:
# its number 1-4, Traffic rows), where in the sprite image's VRAM area
TRAFFIC_OBJS = ((0xC360, 0x10, 0x1C, 0xC206, 0xC208, 0x2FC0),
                (0xC380, 0x12, 0x25, 0xC207, 0xC20A, 0x3140))
TRAFFIC_AHEAD = 0x12                    # (the job after which the native's are in)
TRAFFIC_MDL = 'mdl_1'                   # (the native's, per object a pair each: model lo,
                                        # hi (its number 1-4, hi 0), part,
                                        # version; hr_ok after them)
HR_OBJ = 12 * 16                        # (per object its tiles' rows)
HR_IMAGE = (0x2FC0 - 0x2000) // 2       # (the first's in the image)


def hr_at(n):
    """A traffic part of n tiles: its first byte past its object's first,
    in the image and in hr_odd (hr.asm hr_load: a part of 6 tiles or
    fewer ends at the object's sixth)."""
    return max(0, 16 * (6 - n))
def models(f):
    """The native's models loaded (core.asm mdl_1, mdl_2): per object (its
    model, its number 1-4; its part; the image's
    version after it)."""
    m = f.c.read_ram(f.sym[TRAFFIC_MDL], 8)
    return [(m[k] | m[2 + k] << 8, m[4 + k], m[6 + k]) for k in range(2)]


def models_off(f):
    """After the race loop's job #12: the traffic's objects whose model in
    the native's image (mdl_1, mdl_2) is not the one their sprite table
    shows, as (object, its (car, part), the loaded's); and how many were
    checked (a car's kind and frame; not while img_models is held: $C242, the
    goal; $C321 $0A on, a big car frame)."""
    ram = f.c.read_ram(native(0xC000), 0x400)
    r = lambda a: ram[a - 0xC000]
    if r(0xC242) or r(0xC321) >= 0x0A:
        return [], 0
    off, n = [], 0
    mdl = models(f)
    for k, (obj, kind, first, _, model, _) in enumerate(TRAFFIC_OBJS):
        if r(obj) != kind or not 0 <= r(obj + 1) - first < 9:
            continue
        n += 1
        want = (r(model) | r(model + 1) << 8, r(obj + 1) - first)
        got = mdl[k][:2]
        if got != want:
            off.append((k + 1, want, got))
    return off, n


# the start's banner (src/native/banner.asm; the core's values it reads:
# tools/native/banner.py CORE, banner_data.asm asserts them)
BAN_LEFT = 2                            # (of a scanline's bytes of it: the poison's by
                                        # chance at most; past these, left)


def poison(p, k, x, n):
    """What Banner writes over a screen's banner after it is checked: n
    bytes from byte x of pair p's scanline k, two pens apart in each (the
    sky's and other plain bytes never these)."""
    out = []
    for j in range(x, x + n):
        a = (7 * j + 3 * p + 5 * k) % 16
        out.append(cpcref.mode0(a, (a + 1 + (j + 2 * k + p) % 15) % 16))
    return bytes(out)


class Banner:
    """The start's banner on the pictures drawn between two handshakes.
    With poisoned (the flows' test), over each picture of it checked, its
    bytes poison(): the next picture there must write them all again (its
    banner, or its lines when it is gone); else (pictures being taken) only
    the banner's own bytes are looked for after it (but the sky's, pen 0),
    as they are with the poison."""
    def __init__(self, f, poisoned=True):
        self.f = f
        self.poisoned = poisoned
        f.c.watch(0, f.sym['frame_draw'])
        self.first, self.second = banner.rows()
        self.pole = banner.pole()
        self.pairs = range(banner.P0, banner.P0 + len(self.first))
        self.poles = [(p, k, x) for p in range(self.pairs.stop, banner.PR1) for k in range(4)
                      for x in ((banner.PL, banner.PR) if p < banner.PL1 else (banner.PR,))]
        self.own = ([(r1, r1, r2, r2) for r1, r2 in zip(self.first, self.second)],
                    [self.pole] * len(self.poles))  # (its bytes, per pair its scanlines')
        self.lines = None               # (the screens' lines: once the core runs)
        self.n, self.magic, self.had = 0, False, [None, None]   # (per screen: what its last
                                        # banner left there, rows and poles' bytes)
        self.pictures = self.before = self.after = self.bad = self.shown = 0
        self.most = 0                   # (bytes of a scanline left: the most seen)

    def at(self, s, p, k, x):
        if not self.lines:
            lines = [self.f.c.read_ram(self.f.sym[k], 100) for k in ('lines_a', 'lines_b')]
            self.lines = [[a[2 * p] | a[2 * p + 1] << 8 for p in range(50)] for a in lines]
        return self.lines[s][p] + 0x800 * k + x

    def line(self, s, p, k, x, n):
        return self.f.c.read_ram(self.at(s, p, k, x), n)

    def report(self, h, frame, s, what):
        self.bad += 1
        if self.shown < 12:
            self.shown += 1
            print(f'handshake {h} (frame {frame}): the start\'s banner on screen {"AB"[s]}: {what}')

    def handshake(self, h, frame):
        c, sym = self.f.c, self.f.sym
        n = c.hits(0)
        magic = c.read_ram(banner.HZ_MAGIC, 2) == bytes((banner.HZ_MAGIC_V & 255, banner.HZ_MAGIC_V >> 8))
        if c.read_ram(sym['view'], 1)[0]:       # (a static screen: both cleared after)
            self.had = [None, None]
        if n != self.n:
            last = c.read_ram(sym['flip'], 1)[0] or c.read_ram(sym['shown'], 1)[0]
            s = int(last != banner.CRTC_A)      # (the screen drawn last)
            if n - self.n > 2 and (any(self.had) or self.kind(s) == banner.TK_LIGHT):
                self.report(h, frame, s, f'{n - self.n} pictures since the handshake before: '
                            'not all checked')
            for k in range(min(2, n - self.n)):
                self.picture(h, frame, s ^ k, (self.magic, magic))
        self.n, self.magic = n, magic

    def kind(self, s):
        return self.f.c.read_ram(banner.TXT_SHOWN + 3 * s, 1)[0]

    def picture(self, h, frame, s, magic):
        """Screen s's last picture (magic: stage 0's horizon in at the
        handshake before it was drawn, at this one)."""
        w = len(self.first[0])
        if self.kind(s) != banner.TK_LIGHT:
            if self.had[s]:
                self.left(h, frame, s, [[self.line(s, p, k, banner.X, w) for k in range(4)] for p in self.pairs])
            elif any(self.line(s, p, 0, banner.X, w) == r for p, r in zip(self.pairs, self.first)):
                self.report(h, frame, s, 'drawn without the lights')
            return
        got = [[self.line(s, p, k, banner.X, w) for k in range(4)] for p in self.pairs]
        if all(sum(a == b != 0 for a, b in zip(g[0], r)) <= BAN_LEFT for g, r in zip(got, self.first)):
            self.pictures += 1                  # (none of it)
            self.before += 1
            if all(magic):
                self.report(h, frame, s, 'none of it, stage 0\'s horizon in')
            if self.had[s]:
                self.left(h, frame, s, got)
            return
        self.pictures += 1
        if not any(magic):
            self.report(h, frame, s, 'drawn before stage 0\'s horizon is in')
        if any(g[0] != r or g[1] != r for g, r in zip(got, self.first)):
            self.report(h, frame, s, 'its first rows not on scanlines 0-1')
        if any(g[2] != r or g[3] != r for g, r in zip(got, self.second)):
            self.report(h, frame, s, 'its second rows not on scanlines 2-3')
        held = [self.f.c.read_ram(banner.odd_at(k), len(r)) for k, r in enumerate(self.second)]
        if held != self.second and magic[1]:
            self.report(h, frame, s, 'stage 0\'s horizon in, its second rows not in T4-T7')
        off = [(p, k, x) for p, k, x in self.poles if self.line(s, p, k, x, 2) != self.pole]
        if off:
            self.report(h, frame, s, f'its poles: {len(off)} scanlines\' bytes not theirs '
                        f'(pair {off[0][0]}, scanline {off[0][1]}, byte {off[0][2]})')
        if not self.poisoned:
            self.had[s] = self.own
            return
        rows = [[poison(p, k, banner.X, len(self.first[0])) for k in range(4)] for p in self.pairs]
        poles = [poison(p, k, x, 2) for p, k, x in self.poles]
        for p, r in zip(self.pairs, rows):
            for k in range(4):
                self.f.c.write_ram(self.at(s, p, k, banner.X), r[k])
        for (p, k, x), b in zip(self.poles, poles):
            self.f.c.write_ram(self.at(s, p, k, x), b)
        self.had[s] = (rows, poles)

    def left(self, h, frame, s, got):
        """Screen s's first picture without it after one with it: none of
        what that one left there (had), nor of its own bytes (drawn again)."""
        marks = [(self.had[s], 'left after it')] if self.poisoned else []
        marks.append((self.own, 'drawn after it' if self.poisoned else 'left or drawn after it'))
        self.after += 1
        self.had[s] = None
        for (rows, poles), what in marks:
            most = max((sum(a == b != 0 for a, b in zip(g[k], r[k])), p, k)
                       for p, g, r in zip(self.pairs, got, rows) for k in range(4))
            self.most = max(self.most, most[0])
            if most[0] > BAN_LEFT:
                self.report(h, frame, s, f'{what}: {most[0]} of its bytes on pair {most[1]}, '
                            f'scanline {most[2]}')
            on = [(p, k, x) for (p, k, x), b in zip(self.poles, poles) if self.line(s, p, k, x, 2) == b]
            if on:
                self.report(h, frame, s, f'its poles {what}: {len(on)} scanlines (pair '
                            f'{on[0][0]}, byte {on[0][2]})')


def places():
    """(logic address, native address, length) of the compared runs."""
    out = []
    for lo, hi, at in PAGES + FLOW_PAGES:
        out.append((lo, at, hi - lo))
    return out


def load_flow(path):
    """(header, [(frame, ram)]) of a flow's .flow (a recording of a
    native's, ref_record.py's: per handshake its frame and the logic's RAM,
    $C000-$DFFF, each the xor of the one before)."""
    data = open(path, 'rb').read()
    nl = data.index(b'\n')
    head = json.loads(data[:nl])
    raw = zlib.decompress(data[nl + 1:])
    out, prev = [], bytes(0x2000)
    for i in range(head['handshakes']):
        rec = raw[i * 0x2004:(i + 1) * 0x2004]
        prev = bytes(a ^ b for a, b in zip(rec[4:], prev))
        out.append((int.from_bytes(rec[:4], 'little'), prev))
    return head, out


def codes_of(sym):
    """The music select's codes' native places ($14F1-$14FA, in the tails)
    -> the logic's."""
    return {sym['mus_code2_presses'] - 1 + k: 0x14F1 + k for k in range(10)}


def refuse_pacing(head):
    """A script's header (flow_script.py load's) whose jobs ran again
    ("reentered"): refused (the reference's scripts are the autopilot's:
    bless the build again)."""
    if (head or {}).get('reentered'):
        raise SystemExit('a script whose jobs ran again ("reentered": a pacing the autopilot\'s scripts never '
                         'have, refused): bless the build again, its scripts the autopilot\'s')


class Flow:
    def __init__(self, dsk, sym_path, head=None):
        """The native at its first handshake; head, a script's header: one
        whose jobs ran again ("reentered") refused."""

        refuse_pacing(head)
        self.h = 0                              # (the handshake it is at)
        self.sym = symbols(sym_path)
        c = self.c = CPC()
        c.fixed_r()
        c.run_frames(150)
        c.insert_disc(dsk)
        c.type_text('RUN"CROSS\n')
        while True:
            if not c.run_until(self.sym['flow_frame'], 60_000_000):
                raise SystemExit('the flow never reached a frame')
            if c.ram_config() & 7 == 0:
                break
            c.run_until(None, 1)
        c.write_ram(self.sym['keys_on'], b'\x00')

    def ram(self):
        return {lo: self.c.read_ram(at, n) for lo, at, n in places()}

    def next(self):
        """On to the next handshake (flow_frame with base 1 paged: C6's
        code, src/native/gfx.asm, runs at the same addresses): flow_frame
        reached within 5 seconds of the CPC's, the handshake within a
        minute (else stopped: code looping through flow_frame with C6 paged,
        a mutant's of flow_diff.py's, would else hold it for ever)."""
        end = self.c.ticks() + 240_000_000      # (4 MHz: a minute)
        self.h += 1
        while True:
            us = min(5_000_000, (end - self.c.ticks()) // 4)
            if us <= 0 or not self.c.run_until(self.sym['flow_frame'], us):
                raise SystemExit(f'the flow stopped (pc {self.c.regs()["pc"]:04X})')
            if self.c.ram_config() & 7 == 0:
                return
            self.c.run_until(None, 1)
