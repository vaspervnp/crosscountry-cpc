#!/usr/bin/env python3
"""A flow's input script and the native driven by it alone: what the
native is given at each handshake, on any build.  The scripts are the
native's own autopilot's (tools/native/autopilot.py).

The script: a JSON line (the handshakes; "reentered", the jobs to run
again, empty), then zlib'd, a record a handshake: the joypad byte the
native's pad takes, the writes before the handshake's compare (the flow's
pokes) and after it (none), each write its logic address (a page's:
course.py native gives its place on any build), its length and bytes.  A
script with jobs to run again or writes after the compare is refused
(load).

The native's view at a handshake (view), what two builds are compared by:
the pages (course.py PAGES and FLOW_PAGES) at the logic's addresses, the
pointers into a build's own places taken back by its own symbols and map
(logic_map.py translate: the course's lists by the stage the stage area
holds, matched against the map's blocks; the sprite table's ends by its
v_sat; the music select's codes by mus_code2_presses; the name entry's by the pages),
then v_depth_table against the build's
depth_buf (its own place: the pointer rule; the course's pointers, $C1A6,
$C1E3, $C214, by the map's own symbols), the sprite image (C6,
flow_test.py SPR_IMAGE: raw, but its slots 106-149, PICTURE_SLOTS), the
traffic's models loaded (mdl_1's cars and parts), their odd rows (hr_odd)
and their streams in C4 (TRAFFIC_C4's region: the index and the 36
streams hr_load unpacks).  A handshake's digest is 16 bytes of it.  Not
in it: what goes with the pictures or the image's writes, not the
handshakes: the
screens (the start's banner on them), the sprite list (spr_new: its
traffic sprites' full resolution flags), the models' versions (the image's
writes' count at a load), hr_ok, and the image's slots 106-149 (the player
car's big frames, unpacked as a picture draws one, and the traffic's models'
parts they go past), which two builds of the same game hold otherwise at
many handshakes (two builds measured on the attract, goal
and timeup flows: the banner's rows of screen A at 1,760, 20,980 and 21,103
of their 5,758, 34,058 and 36,368 handshakes, B's at 1,744, 24,387 and
20,763, the list at 472, 4,364 and 5,312, its flags at 112, 619 and 710, the
versions at 0, 31,792 and 35,810, hr_ok at 0, 28 and 24, the car's slots at
12, 224 and 144, the models' at 12, 5,312 and 132; the view's other parts
at none); but the view
between two natives (lift; ref --all's too) has what the screens show
where only they show a frozen text: the endings' screen once open (the
pack's inks and screen A at each handshake: endings.txt's steps and gear,
its inks) and the start's lights (lights.txt's) as the screen shown
showed them through the countdown and on in $0A-$0B, the green among them,
each picture in turn, at the first
handshake past $0B (END_STATES, LIT_STATES: the comment there); and in
v_sound_cmd's place the sound's commands written
before each handshake (its writes there but the interrupt's 0), v_sound_cmd's
value the interrupt's, so that a change of timing alone is the same at
every handshake;
ref checks those of the native alone by their rules (Checks, flow_test.py's
checks: the banner by the art; hr_ok and the flags by their rules; an
object at full resolution its rows its model's part's, both ways, as
hr_load unpacks them from the native's own C4 stream, which ref's view
compares with the reference's, so that a wrong stream is told there; the
art check, ArtCheck, every write into the image, the car's big frames'
slots and the crowd's three tiles at 147-149, which the view leaves out,
among them).

  ref DSK SYM FLOW REFDIR [NB]
        the native driven by the reference's script of FLOW (its name:
        attract, goal_LLLL, ...) against the reference (REFDIR:
        reference.py) driven by it too, each handshake's view, the one
        between two natives (pages(lift): no masks, LAG_VARS's bytes in
        them as the native holds them, the ranking's image in every state
        compared as each native holds it, v_sound_cmd's value but the
        commands written in its place), every
        handshake compared (the first that differs said, both views at it,
        the reference replayed again to it; and the run on to the end); the
        native alone as Checks checks it (the traffic's models against the
        sprite table, the start's banner, the traffic at full resolution:
        its flags and its rows by the native's own C4 stream); and the art
        check from the boot on (ArtCheck: each write of the native's into
        its sprite image, the slots 106-149 too, held to the art as the
        build's own tools make it from the set's image; the whole
        image the model's at each handshake); its counts printed, a wrong
        one a failure (exit 1); the reference's digests cached in NB
        (reference.py Cache; NB: SYM's directory); the screens in the
        view (the endings' and the start's lights)
  ref DSK SYM FLOW REFDIR --all
        a re-bless's report: the native and the reference each driven by
        the reference's script of FLOW side by side, every handshake's
        views (the one between two natives) compared (not to the first
        that differs; the screens in them): how many differ, in which
        states, and per place (a page's bytes, by
        runs of addresses 16 apart at most; v_depth_table's offset; the image; the
        models; their odd rows; the C4 streams) at how many handshakes; no
        cache, no checks of the native alone, exit 0 (what differs judged by
        the one who reads it)
  record DSK SYM SCRIPT OUT
        each handshake's digest of the native driven by the script (16
        bytes a handshake), for a look at another build

Usage: flow_script.py ref DSK SYM FLOW REFDIR [NB] | ref DSK SYM FLOW REFDIR --all | record DSK SYM SCRIPT OUT
"""
import ctypes
import hashlib
import json
import os
import sys
import time
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from flow_test import (refuse_pacing, Flow, codes_of, places, RANKING, SCREEN, FLOW_PTRS, SPR_IMAGE, SPR_SIZE,  # noqa: E402
                       Banner, models_off, TRAFFIC_AHEAD, HR_IMAGE, HR_OBJ, CAR_TILES, models, hr_at)
from course import PAGES, FLOW_PAGES, native  # noqa: E402
from logic_map import Map, translate, word  # noqa: E402
import reference  # noqa: E402
import gfx  # noqa: E402  (unzx0: flow_test.py's import already)
from banner import CRTC_A, TXT_SHOWN, TK_LIGHT  # noqa: E402

SOUND_CMD = 0xC000                      # (the sound's command, v_sound_cmd: pages' lift 'case')
TOOLS = [os.path.join(HERE, f) for f in ('flow_script.py', 'flow_test.py', 'logic_map.py', 'course.py',
                                         'reference.py')]     # (what makes a result: the cache's name)
assert reference.SPR_IMAGE == (SPR_IMAGE, SPR_SIZE)
# the sprite image's tile slots that go with the pictures, not the handshakes:
# the player car's big frames
# (CAR_TILES: img_car's, unpacked as a picture draws one) and the traffic's
# models' parts past them (what those frames go past, hr_load's over them),
# 106-149; left out of the view; checked on the native alone (Checks) only
# while an object is at full resolution, its rows its part's as the C4
# stream unpacks (the streams themselves in the view: HR_LOAD_CODE); an
# object not at full resolution, the car's frames and the crowd's three
# tiles at 147-149 by the art check alone (ArtCheck)
PICTURE_SLOTS = (CAR_TILES[0] // 16, (HR_IMAGE + 2 * HR_OBJ) // 16)
# hr_load's first instructions, to its ld de,TRAFFIC_C4 (hr.asm): where a
# build's traffic streams are in C4 (gfx.py's equ, in no sym), read from its
# own code (the streams, index and all, in the view); its model's number,
# 1-4, decoded (a build whose hr_load differs refused: bless again)
HR_LOAD_CODE = bytes.fromhex('D58787853D876F2600') + b'\x11'
# the screens in the view between two natives (what only the screens show
# of the frozen texts, endings.txt and lights.txt): in the endings' states,
# once the ending's
# screen is open (core.asm view set, its pack's kind 5 at PACK: flow.asm
# screen_open; at the state's first handshake the race's last frame is
# there yet), what it shows ('screen': the pack's 17 inks, then screen A's
# shown bytes, its 24 rows of 80 bytes on each of the 8 scanlines' blocks,
# flow.asm crtc_static, not the blocks' gaps, the horizon's tables'),
# drawn by the logic's step itself (ending.asm, core.asm screen_step: at a
# handshake the steps' before it drawn whole); the start's lights (texts.asm
# txt_draw_lights: drawn while gfx.asm's snap_state is the countdown's,
# from line pair TXT_P0, 4 rows of 2 cells, each 4 pairs of 4 scanlines
# and 4 bytes, from the window's first byte: in the countdown, start.asm
# COUNTDOWN, state 9, and on into $0A and the race's first picture in $0B,
# where gfx.asm start_keep puts snap_state back to the countdown's, so that
# the green, txt_v 3, cd_step's in the step that stores $0A, is drawn and
# shown in $0A-$0B alone: LIT_STATES) as the
# screen shown (core.asm shown: not the one being drawn) shows them while
# the logic is in 9, $0A or $0B, each picture of them kept once in turn
# (txt_shown's 3 bytes for that screen, the texts' kind TK_LIGHT and
# txt_v, then the cells' bytes: 5 a start, txt_v 0 twice, 1, 2 and the
# green), and all of them the view's at the first handshake past $0B
# ('lights': the time up's $0C, a goal's $12, the moment the logic sets;
# not when the screen stops showing them, which the frames move by a
# handshake or two): what the start showed and in what order, not at
# which handshake (a picture comes to the screen as the frames go, the
# steps the handshakes': the disc's timing moves it, CPC_FDC_TIMED, and the
# race's frames to a step). And the sound's commands in the view between
# two natives: v_sound_cmd's value at a handshake
# is the interrupt's to take in its own time (a change of timing alone
# moved it at 1,600-2,009 handshakes), so the view holds instead what the
# logic wrote there before each handshake ('cmds': v_sound_cmd's writes but the
# interrupt's 0, sprites.asm snd_irq_take's, the one write it makes there:
# the commands, bit 7 set, as flow_diff.py's sound log has them, and
# anything else the logic might write, a value the driver leaves, which
# v_sound_cmd's value held and bit 7 alone would not; cpcdbg's write log armed
# around the machine's own handshake, the log one per library, so each
# machine's handshake its own, the next machine's armed afresh), and
# v_sound_cmd's value is left out
END_STATES = (0x12, 0x13)
END_KIND = 5                            # (an ending's pack: tools/native/endings.py KIND)
PACK = 0xC800                           # (src/native/screen_pack.asm: its kind, then its 17 inks)
COUNTDOWN = 0x09
LIT_STATES = (COUNTDOWN, 0x0A, 0x0B)    # (the lights drawn: the countdown's, start_keep's on)
SCREEN_A = (0x8000, 0x4000)
LIGHT_PAIRS = range(8, 24)              # (texts.asm TXT_P0, 4 rows of cells 4 pairs high)
LIGHT_BYTES = 8                         # (2 cells, 4 bytes each, from the window's first)
LIGHT_PIC = 3 + 4 * len(LIGHT_PAIRS) * LIGHT_BYTES      # (a picture of them kept: txt_shown's, the cells)


def load(path):
    """(header, [(pad or None, [(logic address, bytes)] before, after)])."""
    blob = open(path, 'rb').read()
    line, rest = blob.split(b'\n', 1)
    head = json.loads(line)
    data, at, recs = zlib.decompress(rest), 0, []
    for _ in range(head['handshakes']):
        has, pad = data[at], data[at + 1]
        at += 2
        both = []
        for _ in range(2):
            ws, k = [], data[at]
            at += 1
            for _ in range(k):
                a, n = int.from_bytes(data[at:at + 2], 'little'), data[at + 2]
                ws.append((a, data[at + 3:at + 3 + n]))
                at += 3 + n
            both.append(ws)
        recs.append((pad if has else None, both[0], both[1]))
    assert at == len(data), path
    refuse_pacing(head)
    if any(post for _, _, post in recs):
        raise SystemExit(f'{path}: writes after the handshake\'s compare (a pacing the autopilot\'s scripts '
                         'never have, refused): bless the build again, its scripts the '
                         'autopilot\'s')
    return head, recs


class Machine:
    """A build (its disc and core.sym: its directory holds course_map.json)
    booted to its first handshake (flow_test.py's Flow), driven by a script;
    lift: its view pages' lift (True, the one between two natives; 'case',
    flow_diff.py's); art: booted with the art check's hooks on and checked
    by it at each handshake (ArtCheck)."""

    def __init__(self, dsk, sym_path, head, lift=True, art=False, screens=None):
        self.lift = lift
        self.screens = lift is True if screens is None else screens     # (the view's screens: between two natives)
        self.lights, self.lit = [], None        # (the start's lights kept so far; past $0B, all)
        self.cmds = b''                         # (the sound's commands written before this handshake: lift's)
        self.art = ArtCheck(dsk, sym_path, head) if art else None
        self.f = self.art.f if art else Flow(dsk, sym_path, head)
        self.sym = self.f.sym
        self.map = Map(os.path.join(os.path.dirname(sym_path), 'course_map.json'), self.sym)
        self.codes = codes_of(self.sym)
        self.c6 = ctypes.cast(__import__('cpc')._lib.cpcemu_ram_ptr(self.f.c._h, 4 + 2), ctypes.c_void_p).value
        self.c4 = ctypes.cast(__import__('cpc')._lib.cpcemu_ram_ptr(self.f.c._h, 4), ctypes.c_void_p).value
        self.stage = None
        self.tc4 = None                         # (C4's traffic streams: their index and bytes, by hr_load)

    def traffic_c4(self):
        """C4's TRAFFIC_C4 region, its index (the 36 streams' starts and the
        last's end) and the streams, as they are now (where by hr_load's
        own ld de,TRAFFIC_C4)."""
        if self.tc4 is None:
            code = self.f.c.read_ram(self.sym['hr_load'], len(HR_LOAD_CODE) + 2)
            assert code[:len(HR_LOAD_CODE)] == HR_LOAD_CODE, \
                'hr_load: not hr.asm\'s (its ld de,TRAFFIC_C4; another build\'s, its model not its number 1-4: ' \
                'bless again)'
            at = int.from_bytes(code[-2:], 'little')
            end = int.from_bytes(ctypes.string_at(self.c4 + at - 0x4000 + 2 * 36, 2), 'little')
            assert 0x4000 <= at < end <= 0x8000, ('TRAFFIC_C4', at, end)
            self.tc4 = at, end
        at, end = self.tc4
        return ctypes.string_at(self.c4 + at - 0x4000, end - at)

    def handshakes(self, recs, upto=None, at=None):
        """Each handshake in turn (its number), the script's writes before
        it made (at: a function of the handshake called before them, as
        flow_test.py looks at the banner and the models there); after the
        caller's look, those after it and the pad (with the art check, its
        look at the image before the caller's)."""
        for h, (pad, pre, post) in enumerate(recs[:upto]):
            if h:
                if self.lift is True:           # (the log armed around this machine's handshake alone)
                    self.f.c.write_watch(native(SOUND_CMD))
                (self.art.next if self.art else self.f.next)()
                if self.lift is True:
                    w = self.f.c.writes()
                    self.f.c.write_watch(None)
                    if len(w) >= 64:            # (the log's room: not the game's)
                        raise SystemExit(f'flow_script.py: handshake {h}: the sound\'s command written '
                                         f'{len(w)} times since the one before (the write log\'s room 64)')
                    self.cmds = bytes(v for _, _, v in w if v)     # (but the interrupt's 0)
            if at:
                at(h)
            for a, b in pre:
                self.f.c.write_ram(native(a), b)
            if self.art:
                self.art.look()
            if self.screens:
                self.note_lights()
            yield h
            if pad is not None:
                self.f.c.write_ram(self.sym['pad'], bytes([pad]))

    def view(self):
        """pages() of this machine, 'image' (C6's sprite image), 'models'
        (the traffic's models loaded, mdl_1's first 6 bytes: per object its
        car and part; not their versions, the image's writes' count at the
        load) and 'hr_odd' (their odd rows: hr.asm hr_load); lift's, v_sound_cmd
        0 and 'cmds' (the sound's commands written before the handshake:
        the module's comment on the screens)."""
        out = pages(self.f, self.map, self.codes, self.sym, self, self.lift)
        if self.lift is True:                   # (v_sound_cmd's value the interrupt's; the commands written)
            out[SOUND_CMD] = b'\0' + out[SOUND_CMD][1:]
            out['cmds'] = self.cmds
        img = ctypes.string_at(self.c6 + SPR_IMAGE, SPR_SIZE)
        lo, hi = (16 * k for k in PICTURE_SLOTS)
        out['image'] = img[:lo] + bytes(hi - lo) + img[hi:]
        out['models'] = self.f.c.read_ram(self.sym['mdl_1'], 6)
        out['hr_odd'] = self.f.c.read_ram(self.sym['hr_odd'], 2 * HR_OBJ)
        out['traffic_c4'] = self.traffic_c4()
        if self.screens:
            out.update(self.shown(out[0xC000][0x102]))
        return out

    def shown(self, state):
        """What the screen shows that the view holds (the module's comment):
        in the endings' states {'screen': bytes}; at the countdown's end
        {'lights': each picture of them in turn}; else none."""
        out = {}
        c = self.f.c
        if state in END_STATES and c.read_ram(self.sym['view'], 1)[0] and c.read_ram(PACK, 1)[0] == END_KIND:
            out['screen'] = c.read_ram(PACK + 1, 17) + b''.join(
                c.read_ram(SCREEN_A[0] + 0x800 * k + 80 * r, 80) for k in range(8) for r in range(24))
        if self.lit is not None:
            out['lights'] = self.lit
        return out

    def note_lights(self):
        """At a handshake (handshakes()): in LIT_STATES the lights on the
        screen shown kept if they are a picture other than the last kept; at
        the first handshake past them all kept, the view's (self.lit)."""
        c = self.f.c
        self.lit = None
        if c.read_ram(native(0xC102), 1)[0] not in LIT_STATES:
            if self.lights:
                self.lit, self.lights = b''.join(self.lights), []
            return
        s = int(c.read_ram(self.sym['shown'], 1)[0] != CRTC_A)
        texts = c.read_ram(TXT_SHOWN + 3 * s, 3)
        if texts[0] != TK_LIGHT:
            return
        lines = c.read_ram(self.sym['lines_b' if s else 'lines_a'], 100)
        pic = texts + b''.join(c.read_ram((lines[2 * p] | lines[2 * p + 1] << 8) + 0x800 * k, LIGHT_BYTES)
                               for p in LIGHT_PAIRS for k in range(4))
        if not self.lights or self.lights[-1] != pic:
            self.lights.append(pic)


class Checks:
    """What flow_test.py checks of a native alone at each handshake: the traffic's
    models after the race loop's job #12 against the sprite table just made
    (models_off), the start's banner on each picture drawn since the
    handshake before (Banner: its rows, its poles, the poison over them);
    with hr, also the flags of the traffic at full resolution: an
    object whose model's load was the image's last write on (hr_ok: its
    mdl_1 version spr_img_v's), each traffic sprite of the list drawn its
    object's (spr_new's bit 7 hr_ok's, where the list is a screen's), and
    an object at full resolution
    its rows its model's part's, both ways (its even rows in the image, its
    odd rows in hr_odd), as hr_load unpacks them from the native's own C4
    stream (gfx_data.asm's TRAFFIC_C4, nb's: the native's C4 its art
    packed): the native against itself, so a wrong stream is told by ref's
    view, the streams in it, and by the art check.
    before(h) at the handshake before the script's writes (Machine's at),
    after(h) at the look; lines() the counts, bad their sum."""

    def __init__(self, f, hr=False, nb=None):
        self.f, self.hr = f, hr
        self.ban = Banner(f)
        self.c4 = self.traffic_c4 = None
        if hr:                                  # (the models' streams: gfx.py's TRAFFIC_C4, C4's)
            for line in open(os.path.join(nb, 'gfx_data.asm')):
                w = line.split()
                if w[:2] == ['GFX_C4', 'equ']:
                    gfx_c4 = int(w[2][1:], 16)
                elif w[:2] == ['TRAFFIC_C4', 'equ']:
                    self.traffic_c4 = gfx_c4 + int(w[2].split('+')[1][1:], 16)
            ptr = lambda k: ctypes.cast(__import__('cpc')._lib.cpcemu_ram_ptr(f.c._h, k), ctypes.c_void_p).value
            self.c4, self.c6 = ptr(4), ptr(6)   # (C4 and C6, read as they are at each look)
        self.hr_rows = self.hr_rows_bad = 0
        self.job = None
        self.mdl_checked = self.mdl_cars = self.mdl_bad = 0
        self.hr_lists = self.hr_sprites = self.hr_loads = self.hr_bad = 0
        self.hr_mdl, self.hr_last = [None, None], [False, False]
        self.shown = 0

    def say(self, text):
        if self.shown < 12:
            self.shown += 1
            print('  ' + text)

    def before(self, h):
        self.ban.handshake(h, h)
        self.job, last = self.f.c.regs()['af'] >> 8, self.job     # (flow_frame's a: the job's number)
        if last == TRAFFIC_AHEAD:
            off, cars = models_off(self.f)
            self.mdl_checked += 1
            self.mdl_cars += cars
            if off:
                self.mdl_bad += 1
                self.say(f'handshake {h}: the traffic\'s models not the sprite table\'s: ' + ', '.join(
                    f'object {k} car {w[0]:04X} part {w[1] + 1}, loaded '
                    + ('none' if g[0] == 0xFFFF else f'{g[0]:04X} part {g[1] + 1}') for k, w, g in off))

    def after(self, h):
        if not self.hr:
            return
        c, sym = self.f.c, self.f.sym
        v = c.read_ram(sym['spr_img_v'], 1)[0]
        on = c.read_ram(sym['hr_ok'], 2)
        mdls = models(self.f)
        for k in range(2):                      # its model the image's last write: on
            mdl = mdls[k]
            self.hr_last[k] = mdl[2] == v and (self.hr_last[k] or self.hr_mdl[k] not in (None, mdl))
            self.hr_mdl[k] = mdl
            if self.hr_last[k]:
                self.hr_loads += 1
                if not on[k]:
                    self.hr_bad += 1
                    self.say(f'handshake {h}: object {k + 1}\'s model loaded (car {mdl[0]:04X} part '
                             f'{mdl[1] + 1}), the image\'s last write, but it is not at full resolution')
        img = odd = None
        for k in range(2):                      # its rows its model's part's, both ways (hr.asm hr_load)
            if not on[k]:
                continue
            car, part, _ = mdls[k]
            at = self.traffic_c4 - 0x4000 + 2 * (part * 4 + car - 1)   # (its model's number, 1-4: hr_load's)
            ix = ctypes.string_at(self.c4 + at, 4)
            start, end = (int.from_bytes(ix[i:i + 2], 'little') - 0x4000 for i in (0, 2))
            mem = bytearray(0x10000)
            mem[0x8000:0x8000 + end - start] = ctypes.string_at(self.c4 + start, end - start)
            n = (gfx.unzx0(mem, 0x8000, 0x1000) - 0x1000) // 2
            if img is None:
                img = ctypes.string_at(self.c6 + SPR_IMAGE, SPR_SIZE)
                odd = c.read_ram(sym['hr_odd'], 2 * HR_OBJ)
            self.hr_rows += 1
            o = HR_OBJ * k + hr_at(n // 16)       # (its run's first tile)
            if (img[HR_IMAGE + o:HR_IMAGE + o + n] != mem[0x1000:0x1000 + n]
                    or odd[o:o + n] != mem[0x1000 + n:0x1000 + 2 * n]):
                self.hr_rows_bad += 1
                self.hr_bad += 1
                self.say(f'handshake {h}: object {k + 1} at full resolution (car {car:04X} part {part + 1}), '
                         'its rows not its model\'s part\'s (the C4 stream hr_load unpacks)')
        if v not in (c.read_ram(sym['scr_a'] + 16, 1)[0], c.read_ram(sym['scr_b'] + 16, 1)[0]):
            return                              # (the image newer than the list: not yet made again)
        self.hr_lists += 1
        new = c.read_ram(sym['spr_new'], 4 * c.read_ram(sym['spr_n'], 1)[0])
        for i in range(0, len(new), 4):         # each traffic sprite its object's
            o = (new[i + 3] & 0x7F) << 8 | new[i + 2]
            if not HR_IMAGE <= o < HR_IMAGE + 2 * HR_OBJ:
                continue
            k = (o - HR_IMAGE) // HR_OBJ
            self.hr_sprites += 1
            if new[i + 3] >> 7 != on[k]:
                self.hr_bad += 1
                self.say(f'handshake {h}: a sprite of object {k + 1} (tile {0x100 + o // 16:03X}) '
                         + ('at full resolution, its object not' if new[i + 3] >> 7 else
                            'as ever, its object at full resolution'))

    def lines(self):
        b = self.ban
        out = [f'the traffic\'s models: {self.mdl_checked} race loops checked ({self.mdl_cars} cars), '
               f'{self.mdl_bad} not the sprite table\'s',
               f'the start\'s banner: {b.pictures} pictures with the lights ({b.before} without it, stage 0\'s '
               f'horizon not in yet), {b.after} after them (at most {b.most} of a scanline\'s bytes as it '
               f'left them), {b.bad} wrong']
        if self.hr:
            out.append(f'the traffic at full resolution: {self.hr_loads} objects their model the image\'s last '
                       f'write, {self.hr_rows} objects\' rows checked, {self.hr_lists} sprite lists checked '
                       f'({self.hr_sprites} traffic sprites), {self.hr_bad} not on or not their part as they should')
        return out

    @property
    def bad(self):
        return self.mdl_bad + self.ban.bad + self.hr_bad


class Art:
    """What the art says each writer of the sprite image writes, by the
    build's own tools on its set's image (nb's set.img: setimage.py) and
    texts (frozen.py gfx): the entries' parts as
    gfx.py main makes them (its sets', its stages', the flow's unpacks, in
    its order; per entry its parts' places in the image and raw bytes:
    gfx.py parts), the player car's big frames (gfx.py car_tiles), the
    crowd's frames (crowd), the signs (signs), the ending car's frames
    (ending), the traffic's models' parts, even rows and odd (convert.py
    traffic, frozen.py's parts) and the ranking's image (honours.py)."""

    def __init__(self, nb):
        import convert                          # (tools/sprites: flow_test.py's path)
        import frozen
        import honours
        import sets
        rom = open(os.path.join(nb, 'set.img'), 'rb').read()
        fz = frozen.gfx()
        e = gfx.Entries(rom, fz)
        for jobs in list(fz['sets']) + list(fz['stages']):
            for name, d in jobs:
                e.add(name, d)
        src = os.path.join(HERE, '..', '..', 'src', 'native')
        paths = [os.path.join(nb, 'flow_code.asm')] + [os.path.join(src, f) for f in ART_FLOW]
        for kind, k, dst, n, hl, de in gfx.flow_unpacks(*paths):
            e.add(gfx.unpack_name(fz, k), dst, n if kind == 'vdp_copy' else None)
        self.entries = []                       # (per entry: [(its part's place in the image, raw bytes)])
        for _, calls, dst, data in e.list:
            ps = []
            if data:
                off0 = (dst - sets.SPRITES) // 2
                offs = [off for off, _ in gfx.parts(off0, data)]
                for k, off in enumerate(offs):
                    end = offs[k + 1] if k + 1 < len(offs) else off0 + len(data)
                    ps.append((off, data[off - off0:end - off0]))
            self.entries.append(ps)
        self.car = gfx.car_tiles(rom, fz)
        pool, table = gfx.crowd(rom)
        self.crowd = [b''.join(pool[16 * t:16 * t + 16] for t in table[20 * f:20 * f + 20])
                      for f in range(len(table) // 20)]
        self.signs = gfx.signs(rom, fz)
        self.ending = gfx.ending(rom)
        self.full, self.parts, self.convert = convert.traffic(rom), fz['parts'], convert
        self.cars = fz['cars']                  # (the models' tiles' places in bank C, by number 1-4)
        self.rank = honours.bank13()[:gfx.RANK_IMAGE]

    def traffic(self, part, car, odd=False):
        """A model's part (hr_model_parts's) of a car (its number 1-4:
        tc_model_places's place the art's, gfx.txt's): its rows, even (the

        image's) or odd (hr_odd's), as hr_load unpacks them."""
        assert 1 <= car <= len(self.cars), f'a model {car:04X}: not a number 1-{len(self.cars)} (mdl_1\'s)'
        first, n = self.parts[part]
        t = (self.cars[car - 1] - 0x8000) // 32 + first
        rows = self.convert.odd_rows if odd else self.convert.even_rows
        return rows(self.full[32 * t:32 * (t + n)])


ART_FLOW = ('states.asm', 'countdown.asm', 'goal.asm')     # (the flow's own: the Makefile's FLOW_OURS)
ART_KINDS = ('entry', 'car', 'crowd', 'sign', 'ending', 'hr', 'rank')
ART_AT = {'car': CAR_TILES[0], 'crowd': (gfx.CROWD_AT - 0x2000) // 2, 'sign': (0x32C0 - 0x2000) // 2,
          'ending': (gfx.ENDING_AT - 0x2000) // 2, 'rank': 0}  # (in the image: gfx.asm's places)


class ArtCheck:
    """ref's art check: the native booted with a break
    at each writer of its sprite image (C6's SPR_IMAGE, all 170 tiles) and
    each write held to the art (Art):
      s_take_go    an entry's part (s_ptr's record of gfx_eN, its part k):
                   its place gfx.py's, its bytes gfx.py's
      gfx_car_img  a big frame ($0A-$19, a): car_tiles'
      gfx_crowd    v_slot0_frame's frame: crowd's
      gfx_sign     v_sign_frame's sign ((v_sign_frame >> 3 & 15) - 5): signs'
      gfx_ending   v_car_frame's frame (- $BD): ending's
      hr_load      a model's part (a) of a model (hl: its number 1-4) into
                   an object (de):
                   its even rows in the image, its odd rows in hr_odd
      gfx_rank     the ranking's image through the image's first $600
                   bytes: honours.py's
    each at its gfx_new (C6's, where a write ends; hr_load and gfx_rank,
    which call none, at the next break or look; a writer that returns
    before it, nothing written, none); and at each handshake (look) the
    whole image the model's: the image as the boot left it before its
    first write, each write put in as the art says, in turn (a tile apart:
    a stray write, or one not seen).  The boot's own writes held too (the
    hooks on from it: a part read from the disc while it loads).  next()
    is Flow.next's with the
    breaks taken on the way; close() takes them off (cpcdbg's breaks are
    the process's: before another machine runs)."""

    def __init__(self, dsk, sym_path, head):
        from cpcdbg import CPC                  # (flow_test.py's path)
        from n1_test import symbols
        nb = os.path.dirname(os.path.abspath(sym_path))
        self.art = Art(nb)
        f = self.f = Flow.__new__(Flow)         # (Flow's boot, the breaks on)
        refuse_pacing(head)
        f.h = 0
        S = self.sym = f.sym = symbols(sym_path)
        c = self.c = f.c = CPC()
        lib = __import__('cpc')._lib
        self.bank = [ctypes.cast(lib.cpcemu_ram_ptr(c._h, 4 + k), ctypes.c_void_p).value for k in range(4)]
        self.e_at = sorted((v, int(k[5:])) for k, v in S.items() if k.startswith('gfx_e') and k[5:].isdigit())
        assert len(self.e_at) == len(self.art.entries), ('the entries: gfx_eN', len(self.e_at),
                                                         'gfx.py\'s', len(self.art.entries))
        self.hooks = {S['s_take_go']: 'entry', S['gfx_car_img']: 'car', S['gfx_crowd']: 'crowd',
                      S['gfx_sign']: 'sign', S['gfx_ending']: 'ending', S['hr_load']: 'hr',
                      S['gfx_rank']: 'rank', S['gfx_new']: 'new'}
        assert len(self.hooks) == 8 and not {S['flow_frame'], S['flow_frame_ran']} & set(self.hooks)
        self.marks = list(self.hooks)
        for pc in self.marks:
            c.brk(pc)
        self.pending = self.model = None
        self.n = dict.fromkeys(ART_KINDS, 0)
        self.wrong = dict.fromkeys(ART_KINDS, 0)
        self.looks = self.looks_bad = 0
        self.first = None                       # (the first wrong: handshake, what)
        self.shown = 0
        c.fixed_r()
        c.run_frames(150)
        c.insert_disc(dsk)
        c.type_text('RUN"CROSS\n')
        while True:
            if not c.run_until(S['flow_frame'], 60_000_000):
                raise SystemExit('the flow never reached a frame')
            pc, cfg = c.trace()[-1], c.ram_config() & 7
            if pc == S['flow_frame'] and cfg == 0:
                break
            self.event(pc, cfg)
            c.run_until(None, 1)
        c.write_ram(S['keys_on'], b'\x00')
        if self.model is None:                  # (no write in the boot)
            self.model = bytearray(self.image())

    def close(self):
        for pc in self.marks:
            self.c.brk(pc, False)

    def image(self):
        return ctypes.string_at(self.bank[2] + SPR_IMAGE, SPR_SIZE)

    def say(self, text):
        if self.shown < 12:
            self.shown += 1
            print('  ' + text, flush=True)

    def wrong_at(self, kind, text):
        self.wrong[kind] += 1
        self.first = self.first or (self.f.h, kind)
        self.say(f'handshake {self.f.h}: {text}')

    def event(self, pc, cfg):
        """A break: a writer's start (its write pending), or gfx_new (the
        write pending ended)."""
        kind = self.hooks.get(pc)
        if kind is None or cfg != 6:            # (C6's code: a break in base 1's at its address passed)
            return
        if self.model is None:                  # (the image before its first write)
            self.model = bytearray(self.image())
        if kind == 'new':
            self.settle(True)
            return
        self.settle(False)
        r = self.c.regs()
        if kind == 'entry':
            p = int.from_bytes(ctypes.string_at(self.bank[2] + self.sym['s_ptr'] - 0x4000, 2), 'little')
            at, i = max((a, i) for a, i in self.e_at if a <= p)
            k, rem = divmod(p - (at + 5), 6)
            rec = ctypes.string_at(self.bank[2] + p - 0x4000, 6)
            self.pending = ('entry', i, k, rec[2] | rec[3] << 8)
            if rem or k < 0:
                self.pending = ('entry', i, None, p)
        elif kind == 'car':
            a = r['af'] >> 8
            if gfx.CAR_FIRST <= a <= gfx.CAR_LAST:
                self.pending = ('car', a)
        elif kind in ('crowd', 'sign', 'ending'):
            self.pending = (kind, self.c.read_ram(native({'crowd': 0xC301, 'sign': 0xC204,
                                                          'ending': 0xC321}[kind]), 1)[0])
        elif kind == 'hr':
            self.pending = ('hr', r['af'] >> 8, r['hl'], r['de'])
        else:
            self.pending = ('rank',)

    def expect(self, p):
        """A write -> (its place in the image, the art's bytes), or a text
        (what is wrong with it)."""
        kind = p[0]
        if kind == 'entry':
            _, i, k, off = p
            if k is None:
                return f's_ptr {off:04X} not a part\'s record of gfx_e{i}'
            parts = self.art.entries[i]
            if k >= len(parts):
                return f'entry {i} part {k}: gfx.py\'s has {len(parts)} parts'
            if parts[k][0] != off:
                return f'entry {i} part {k}: its place {off:04X}, gfx.py\'s {parts[k][0]:04X}'
            return parts[k]
        if kind == 'car':
            return ART_AT['car'], self.art.car[p[1] - gfx.CAR_FIRST]
        if kind == 'crowd':
            return ART_AT['crowd'], self.art.crowd[p[1]]
        if kind == 'sign':
            k = (p[1] >> 3 & 15) - 5
            return ART_AT['sign'], self.art.signs[320 * k:320 * (k + 1)]
        if kind == 'ending':
            k = p[1] - 0xBD
            return ART_AT['ending'], self.art.ending[256 * k:256 * (k + 1)]
        if kind == 'hr':
            _, part, car, de = p                # (de its object's first tile: its run's on)
            want = self.art.traffic(part, car)
            return de - 0x4000 - SPR_IMAGE + hr_at(len(want) // 16), want
        return ART_AT['rank'], self.art.rank

    def settle(self, done):
        """The pending write checked and put in the model (done: its gfx_new
        reached; hr_load's and gfx_rank's, which call none, at the next
        break or look)."""
        p, self.pending = self.pending, None
        if p is None or not done and p[0] not in ('hr', 'rank'):
            return                              # (none, or its writer returned early: nothing written)
        kind = p[0]
        self.n[kind] += 1
        ex = self.expect(p)
        if isinstance(ex, str):
            self.wrong_at(kind, ex)
            return
        off, want = ex
        what = f'{kind} ' + ' '.join(f'{x:X}' for x in p[1:])
        if kind == 'hr':                        # (its odd rows: hr_odd's, the object's)
            _, part, car, de = p
            k = (de - 0x4000 - SPR_IMAGE - HR_IMAGE) // HR_OBJ
            odd = self.art.traffic(part, car, odd=True)
            if self.c.read_ram(self.sym['hr_odd'] + HR_OBJ * k + hr_at(len(odd) // 16), len(odd)) != odd:
                self.wrong_at(kind, f'{what}: its odd rows (hr_odd) not the art\'s')
        got = self.image()[off:off + len(want)]
        if got != want:
            d = sorted({(off + i) // 16 for i in range(len(want)) if got[i] != want[i]})
            self.wrong_at(kind, f'{what}: {sum(x != y for x, y in zip(got, want))} of its {len(want)} bytes not '
                                f'the art\'s (tiles ' + ' '.join(map(str, d[:6])) + ')')
        self.model[off:off + len(want)] = want

    def next(self):
        """On to the next handshake as Flow.next (flow_frame within 5 seconds
        of the CPC's, the handshake within a minute), each break on the way
        taken."""
        c, S, f = self.c, self.sym, self.f
        f.h += 1
        end = c.ticks() + 240_000_000           # (4 MHz: a minute)
        while True:
            us = min(5_000_000, (end - c.ticks()) // 4)
            if us <= 0 or not c.run_until(S['flow_frame'], us):
                raise SystemExit(f'the flow stopped (pc {c.regs()["pc"]:04X})')
            pc, cfg = c.trace()[-1], c.ram_config() & 7
            if cfg == 0 and pc == S['flow_frame']:
                return
            self.event(pc, cfg)
            c.run_until(None, 1)

    def look(self):
        """At a handshake: the pending write settled (hr_load's, gfx_rank's),
        the whole image the model's."""
        self.settle(False)
        img = self.image()
        self.looks += 1
        if img != bytes(self.model):
            self.looks_bad += 1
            tiles = sorted({i // 16 for i in range(SPR_SIZE) if img[i] != self.model[i]})
            self.first = self.first or (self.f.h, 'image')
            self.say(f'handshake {self.f.h}: the image not the model\'s (its writes as the art says) at tiles '
                     + ' '.join(map(str, tiles[:12])) + (' ...' if len(tiles) > 12 else ''))
            self.model[:] = img                 # (the next difference anew)

    def lines(self):
        return [f'the art check: the sprite image\'s writes held to the art: ' + ', '.join(
            f'{k} {self.n[k]}' + (f' ({self.wrong[k]} wrong)' if self.wrong[k] else '') for k in ART_KINDS)
            + f'; the whole image (170 tiles) the model\'s at {self.looks - self.looks_bad} of {self.looks} '
            f'handshakes' + (f'; the first wrong at handshake {self.first[0]} ({self.first[1]})' if self.first else '')]

    @property
    def bad(self):
        return sum(self.wrong.values()) + self.looks_bad


def staged(m, got, hint):
    """The stage whose lists the stage area holds (the map's block it
    starts with: got the pages, at the logic's addresses), or None; hint an object
    whose .stage is the last found (checked first)."""
    last = getattr(hint, 'stage', None)
    if last is not None and got[0xD400:0xD400 + len(m.blocks[last])] == m.blocks[last]:
        return last
    found = next((k for k, b in enumerate(m.blocks) if got[0xD400:0xD400 + len(b)] == b), None)
    if hint is not None:
        hint.stage = found
    return found


def pages(f, m, codes, sym, hint=None, lift=True):
    """A native's pages at the logic's addresses (the module's docstring):
    {logic address: bytes}, and 'depth' (v_depth_table less depth_buf); lift
    (the view between two natives, no masks) True every byte and the
    ranking's image out of the ranking's states
    as the native holds them (two natives booted alike and driven alike:
    ref); 'case' (flow_diff.py's: each native comes to a case from wherever
    its case before left it) all but v_sound_cmd, the sound's command, which the interrupt takes in
    its own time (its phase the case before's: flow_diff.py compares its
    writes, its log), and the ranking's image out of the ranking's states,
    the stage area there what the case before read ahead (measured: the
    quick cases run in two orders on one build, these bytes apart at 2,256
    of their 7,495 handshakes, no other)."""

    got = bytearray(0x10000)
    for lo, data in f.ram().items():
        got[lo:lo + len(data)] = data
    assert native(0xD400) == m.area, 'the stage area not the ranking\'s page'
    depth = (word(got, 0xC1B5) - sym['depth_buf']) & 0xFFFF
    zero = [a for a in (0xC117, 0xC119) if got[a] == got[a + 1] == 0]
    got = translate(got, m, False, staged(m, got, hint))
    for a in zero:
        got[a] = got[a + 1] = 0
    p = word(got, 0xC264)
    if p in codes:
        got[0xC264], got[0xC265] = codes[p] & 0xFF, codes[p] >> 8
    for a in FLOW_PTRS:
        p = word(got, a)
        for lo, hi, at in PAGES + FLOW_PAGES:
            if at <= p < at + hi - lo:
                p += lo - at
                got[a], got[a + 1] = p & 0xFF, p >> 8
                break
    if lift == 'case':
        got[SOUND_CMD] = 0
        if got[0xC102] not in RANKING:
            got[SCREEN[0]:SCREEN[1]] = bytes(SCREEN[1] - SCREEN[0])
    out = {lo: bytes(got[lo:lo + n]) for lo, _, n in places()}
    out['depth'] = depth.to_bytes(2, 'little')
    return out


def digest(v):
    h = hashlib.blake2b(digest_size=16)
    for k in sorted(v, key=str):
        h.update(v[k])
    return h.digest()


def where(a, b, most=12):
    """The places two views differ: [text]."""
    out = []
    for k in sorted(set(a) | set(b), key=str):
        if k not in a or k not in b:
            out.append(f'{k}: only the {"native" if k in a else "reference"}\'s')
            continue
        if a[k] == b[k]:
            continue
        if k == 'depth':
            out.append(f'v_depth_table-depth_buf {word(a[k], 0):04X}/{word(b[k], 0):04X}')
        elif k == 'screen':
            d = [i for i in range(len(a[k])) if a[k][i] != b[k][i]]
            inks = [i for i in d if i < 17]
            d = [i - 17 for i in d if i >= 17]
            out.append(f'the ending\'s screen: {len(inks)} inks, {len(d)} bytes of screen A'
                       + (f' (the first in row {d[0] % 1920 // 80}, scanline {d[0] // 1920}, byte {d[0] % 80}: '
                          f'{a[k][17 + d[0]]:02X}/{b[k][17 + d[0]]:02X})' if d else ''))
        elif k == 'lights':
            n = LIGHT_PIC
            pa, pb = [a[k][i:i + n] for i in range(0, len(a[k]), n)], [b[k][i:i + n] for i in range(0, len(b[k]), n)]
            j = next((i for i, (x, y) in enumerate(zip(pa, pb)) if x != y), min(len(pa), len(pb)))
            out.append(f'the start\'s lights, {len(pa)}/{len(pb)} pictures shown, the first other picture {j + 1}'
                       + (f' (the set {pa[j][1:3].hex()}/{pb[j][1:3].hex()}, '
                          f'{sum(x != y for x, y in zip(pa[j], pb[j]))} bytes)' if j < min(len(pa), len(pb)) else ''))
        elif k == 'cmds':
            out.append(f'the sound\'s commands written {a[k].hex() or "none"}/{b[k].hex() or "none"}')
        elif k == 'image':
            d = [i for i in range(len(a[k])) if a[k][i] != b[k][i]]
            out.append(f'the sprite image, {len(d)} bytes (tiles ' + ' '.join(
                f'{0x100 + t:03X}' for t in sorted({i // 16 for i in d})[:8]) + ')')
        elif isinstance(k, str):            # (flow_diff.py's: flags, sat)
            out += [f'{k}+{i:02X}:{p:02X}/{q:02X}' for i, (p, q) in enumerate(zip(a[k], b[k])) if p != q][:most]
            if len(a[k]) != len(b[k]):
                out.append(f'{k}: {len(a[k])}/{len(b[k])} bytes')
        else:
            out += [f'{k + i:04X}:{p:02X}/{q:02X}' for i, (p, q) in enumerate(zip(a[k], b[k])) if p != q][:most]
    return out[:most]


def replay_digests(dsk, sym, script, lift=True):
    head, recs = load(script)
    mach = Machine(dsk, sym, head, lift)
    out = []
    for _ in mach.handshakes(recs):
        out.append(digest(mach.view()))
    return out


def ref(dsk, sym, flow, refdir, nb=None):
    """The native against the reference, each driven by the reference's
    script of the flow (by its name: attract, goal_LLLL, ...; the script
    the manifest's, its md5 checked: Reference), the view between two
    natives (lift), every handshake compared; what flow_test.py checks of
    the native alone (Checks, with the full resolution's flags) and the art
    check (ArtCheck)."""
    t0 = time.time()
    r = reference.Reference(refdir)
    if flow not in r.scripts:
        raise SystemExit(f'flow_script.py: {r} has no script of the flow {flow!r} (its: '
                         f'{" ".join(sorted(r.scripts))})')
    script = r.scripts[flow]
    cache = reference.Cache(nb or os.path.dirname(os.path.abspath(sym)), r, TOOLS)
    blob = open(script, 'rb').read()
    head, recs = load(script)
    name = os.path.basename(script)
    k, table = reference.key('flow', blob), name + '.native'    # (a table a script: runs side by side each its own)
    got = cache.get(table, k)
    if got is None:
        t = time.time()
        theirs = replay_digests(r.dsk, r.sym, script)
        cache.put(table, k, b''.join(theirs))
        cache.save()
        print(f'  {r}: {name} replayed, its digests cached (the view between two natives) ({time.time() - t:.0f} s)')
    else:
        theirs = [got[i:i + 16] for i in range(0, len(got), 16)]
    assert len(theirs) == len(recs)
    mach = Machine(dsk, sym, head, art=True)
    checks = Checks(mach.f, hr=True, nb=os.path.dirname(os.path.abspath(sym)))
    first, apart, stopped = None, 0, None
    ends = starts = pictures = cmds = 0         # (the screens and the sound's commands in the view)
    try:
        for h in mach.handshakes(recs, at=checks.before):
            checks.after(h)
            v = mach.view()
            ends += 'screen' in v
            cmds += len(v.get('cmds', b''))
            if 'lights' in v:
                starts += 1
                pictures += len(v['lights']) // LIGHT_PIC
            if digest(v) != theirs[h]:
                apart += 1
                first = first or (h, v)
    except SystemExit as e:                     # (what the run found before it, said too)
        stopped = f'stopped at handshake {mach.f.h}: {e}'
    mach.art.close()                            # (its breaks off: the reference's machine below)
    if first is not None:
        h, mine = first
        other = Machine(r.dsk, r.sym, head)
        for hh in other.handshakes(recs, h + 1):
            pass
        theirs_v = other.view()
        print(f'  handshake {h} (state {mine[0xC000][0x102]:02X}): the native/the reference ' + ' '.join(where(mine, theirs_v)))
    print(f'flow_script.py: {name}: the native against {r}, each driven by the script'
          + f' (the view between two natives): {len(recs)} handshakes, '
          + ('the same at each' if first is None else f'first different at {first[0]} ({apart} different)')
          + (f'; {stopped}' if stopped else '')
          + f'; the screens: {ends} handshakes of the endings\', {starts} starts\' lights ({pictures} pictures)'
          + f'; the sound\'s commands: {cmds} written'
          + '; the native alone: ' + '; '.join(checks.lines() + mach.art.lines())
          + f' ({time.time() - t0:.0f} s)')
    if first is not None or checks.bad or stopped or mach.art.bad:
        raise SystemExit(1)


def ref_all(dsk, sym, flow, refdir):
    """ref --all (the module's docstring): {place: (handshakes, their
    states)} printed, a place a page's run of addresses or a view's part."""
    t0 = time.time()
    r = reference.Reference(refdir)
    if flow not in r.scripts:
        raise SystemExit(f'flow_script.py: {r} has no script of the flow {flow!r} (its: '
                         f'{" ".join(sorted(r.scripts))})')
    script = r.scripts[flow]
    head, recs = load(script)
    mine, theirs = Machine(dsk, sym, head), Machine(r.dsk, r.sym, head)
    other = theirs.handshakes(recs)
    byte, part, states, n = {}, {}, {}, 0
    for h in mine.handshakes(recs):
        next(other)
        a, b = mine.view(), theirs.view()
        if digest(a) == digest(b):
            continue
        n += 1
        st = a[0xC000][0x102]
        states[st] = states.get(st, 0) + 1
        for k in sorted(set(a) | set(b), key=str):
            if a.get(k) == b.get(k):
                continue
            if isinstance(k, int) and k in a and k in b:
                for i, (p, q) in enumerate(zip(a[k], b[k])):
                    if p != q:
                        c = byte.setdefault(k + i, [0, set()])
                        c[0] += 1
                        c[1].add(st)
            else:
                c = part.setdefault(k if isinstance(k, str) else f'{k:04X}', [0, set()])
                c[0] += 1
                c[1].add(st)
    runs = []                                   # ([lo, hi, at most, states, bytes]: 16 bytes apart at most)
    for addr in sorted(byte):
        if runs and addr <= runs[-1][1] + 16:
            runs[-1][1] = addr
            runs[-1][2] = max(runs[-1][2], byte[addr][0])
            runs[-1][3] |= byte[addr][1]
            runs[-1][4] += 1
        else:
            runs.append([addr, addr, byte[addr][0], set(byte[addr][1]), 1])
    sts = lambda ss: ' '.join(f'{x:02X}' for x in sorted(ss))  # noqa: E731
    print(f'flow_script.py: {os.path.basename(script)}: --all: the native against {r}, each driven by the script: '
          f'{n} of {len(recs)} handshakes differ' + (f' (in the states {sts(states)}: '
                                                     + ', '.join(f'{x:02X} {states[x]}' for x in sorted(states)) + ')'
                                                     if n else '') + f' ({time.time() - t0:.0f} s)')
    for lo, hi, most, ss, nb in runs:
        print(f'  ${lo:04X}' + (f'-${hi:04X}' if hi > lo else '') + f': {nb} bytes, each at {most} handshakes at '
              f'most (states {sts(ss)})')
    for k, (c, ss) in sorted(part.items()):
        print(f'  {k}: {c} handshakes (states {sts(ss)})')


if __name__ == '__main__':
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == 'ref' and args[-1:] == ['--all']:
        ref_all(*args[:-1])
    elif cmd == 'ref':
        ref(*args)
    elif cmd == 'record':
        dsk, sym, script, out = args
        open(out, 'wb').write(b''.join(replay_digests(dsk, sym, script)))
    else:
        raise SystemExit(__doc__)
