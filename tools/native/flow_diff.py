#!/usr/bin/env python3
"""A state of the game's flow, the build's against the reference's: the
native (tools/cpcdbg, make's disc) and the reference
(tools/native/reference.py: a blessed build of the native, its own
machine) each started at a state from the same RAM (the reference's
recording of a flow at a handshake, ref_record.py's, the state and the
case's variables poked), both run a handshake at a time on the case's
inputs, their views compared at every handshake.  What logic_diff.py is
for a routine, this is for the flow's states, the coroutine's: each waits
a frame at its handshakes (flow_frame), so none can run alone; this
reaches what no flow does (the name entry's edges, the map's marker on
another route, the music select's codes, an R the flows never read) and
catches a change to the states' code in seconds where the flows take
minutes.

How each starts: the native, booted once (flow_test.py's Flow), is at one
of its handshakes (flow_frame, base 1 paged; where the case before left
it), held there in an idle loop till the disc's reads the case before
asked are done (its lanes idle: none then ends in a state that never
reads, a race's horizon written under a static screen, the state's own
reads put off; booted again if they never are): its pages are the
image's (the sprite table's ends and the scroll table's page translated,
the name entry's pointers and the codes' to their native places; in a
race, the stage's lists and the shape's depth table in the native's
places and the course's pointers translated, logic_map.py's Map, the
ranking's page not written: the stage area), and a stub in screen A
(&8100: I the case's R xor #A5, as logic_diff.py's, the coroutine's stack
FLOW_STACK, the main loop flow_main) is run.  cpcdbg sets R at each ld a,r
(fixed_r): the case's R.  A case's start is a state's start (its even
state: the native's own part of it, the screens' code and pack from the
disc, screen_open, runs too), which sets up what its steps read.

Its inputs (CASE_INPUTS, tools/native/data/flow_diff_cases.txt): its
image's handshake in the reference's recording of its flow (CASES' state and
pokes on it), and per handshake the pad the native's job reads, the
pause's key with it (the pad's bit 6, held over two handshakes), and the
pokes later (a timer short, the score; a shape's with its depth table),
each written after the handshake's compare.

Checked at every handshake: the interrupts off at each entry to clear_race
and to fill16 (clear_sprites's, slots_clear's: each clears the RAM by its own
stack, and an interrupt there would write into it; a cpcdbg watch on each
entry counts those with IFF1 set, so a missing di is caught whatever the
interrupt's timing).  Compared at every handshake: the view between two
natives (flow_script.py pages' lift 'case': the pages at the logic's
addresses, v_depth_table by depth_buf, every byte but v_sound_cmd, the sound's command, which
each machine's interrupt takes in its own phase, the case before's, and
the ranking's image out of the ranking's states, the stage area there
what the case before read ahead; at clear_sprites's, its job #1E, the sprite
table too: hidden there, nothing drawn since; in the ranking's states,
from the handshake after its route letters' sprites are made on, the
table's live part: the y's to the first #D0, their x's and tiles); and
over the case, the sound's commands its code gave (the songs, the
effects: v_sound_cmd's writes with bit 7 set, logged on both), the same in the
same order, each before the same handshake (sound_diff), to one handshake
past the case's last (the next state's first: the commands before it
compared, its pages not); and the comparison's own mutants on each case's
commands (sound_mutants: each a handshake later, earlier, left out, given
twice) each caught.  The reference's replay of a case (Ref, a Game of its
own on its disc: Game.replay, its views' digests and the sound's commands)
cached in NB/ref_cache by the case (its name, image and inputs).

  CASES     the states' starts (Case)
  MUTANTS   changes to the native's code of the states (the flow's, in
            the tails and flow_rest), each one some case must
            catch (--mutants): a difference, or the native never at its
            next handshake (flow_test.py's Flow.next: flow_frame within
            5 seconds of the CPC's, the handshake within a minute); its
            bytes written again if settle boots the game again; before
            each, its first case run unchanged at its place: the mutant
            starts where a case's run to
            its end leaves the game (its RAM a case's, which a clear's
            mutant needs: a machine booted anew has it clear already),
            and where the mutant before left a machine on which even
            that differs or stops, the game booted anew and the case run
            unchanged again (said so; so too where the disc's reads it
            left never end: settle's boot); to the first case that
            catches it

  --quick    the cases marked quick (make native-test's, with --mutants)
  --cover=F  the native's instructions the cases ran, as logic_cover.py's
             runs' (report --with=F): every CPC's of the game (one booted
             again, settle's: its counts added to the one before's), not
             the reference's (cpcdbg's profile, the process's, off while
             a case's replay on the reference runs)
  --ref=DIR  the reference (tests/reference/cross by default)
  --rec=DIR  the reference's recordings (DIR/flow_<F>.flow: ref_record.py's;
             DIR ref_record.py --where's)

Usage: flow_diff.py crosscountry.dsk core.sym [case ...] --rec=DIR [--ref=DIR] [--quick] [--mutants] [--show=N]
       [--cover=F]
"""
import array
import collections
import os
import re
import sys
import time
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'cpcdbg'))
sys.path.insert(0, HERE)
from flow_test import Flow, codes_of, FLOW_PTRS  # noqa: E402
from course import PAGES, FLOW_PAGES  # noqa: E402
from logic_map import Map, translate, word, page_ptr, PTR_PAGE, PTR_SAT, PTR_DEPTH  # noqa: E402
from logic_diff import I_APART  # noqa: E402
import logic_cover  # noqa: E402
import z80  # noqa: E402  (the Z80 decoder, ours)
import flow_script  # noqa: E402
import cpcdbg  # noqa: E402  (its profile paused while the reference runs: --cover)
import reference  # noqa: E402

CPC_STUB = 0x8100                       # (screen A's pixels: screen B holds the static screens'
                                        # code and pack, the coroutine's stack is in use)
IDLE = CPC_STUB + 0x10                  # (an idle loop's: ei, jr $: the disc's lanes to their end)
LANES = ('job_on', 'h_on', 's_on', 's_ready', 'rec_b')    # (the disc's reader, src/native/disc_job.asm:
                                        # a read going, H asked, S asked or read and not taken, X asked)
SETTLE = 600                            # (frames at most for them to end: the cases' at most 21)
RANK = (0xD400, 0xDA00)                 # (in a race the native's stage area)
SAT, SAT_JOB = (0xC600, 0xC700), 0x1E      # (the sprite table: compared at clear_sprites's handshake,
                                        # its job #1E: hidden there, nothing drawn since; else
                                        # the native's own, flow_test.py's not compared)
RANKING = (0x10, 0x11)                  # (the ranking's states: from the handshake after its
RANK_SPRITES = 'rk_entries'             # route letters' sprites (rk_entries: the native's)
                                        # on, the sprite table's live part compared: the y's
                                        # to the first #D0, their x's and tiles)
WATCH_RANK = 3                          # (cpcdbg's watch slot: the letters' sprites made)
WATCH_CLEAR = 2                         # (and clear_race's entries: none with the interrupts on,
                                        # its stack's own requirement, whatever the interrupt's
                                        # timing: demo_start's and cd_start's di)
WATCH_FILL = 1                          # (fill16's the same: clear_sprites's and slots_clear's di)
SHAPE = 0xC1B4                          # (a poke of the road's shape: its depth table's pointer
                                        # too, the logic's, and the native's table in depth_buf)
SOUND = 0xC000                          # (the sound's command: the songs and effects asked, bit 7
                                        # set; each driver takes it in its own time, so the pages
                                        # leave it out: the writes compared)
SHOW = 6
P_KEY = 0x40                            # (the native's pad's bit 6: the pause's key, low pressed)
# the cases' inputs: per case its image's handshake in
# the reference's recording of its flow and per handshake its pad and pokes
# (the file's header says how)
CASE_INPUTS = os.path.join(HERE, 'data', 'flow_diff_cases.txt')
PAD_BITS = {'U': 1, 'D': 2, 'L': 4, 'R': 8, '1': 16, '2': 32, 'P': P_KEY, '-': 0}


def flow_stack():
    """flow.asm's FLOW_STACK (an equ: not in core.sym)."""
    src = open(os.path.join(HERE, '..', '..', 'src', 'native', 'flow.asm')).read()
    return int(re.search(r'^FLOW_STACK\s+equ\s+#([0-9A-Fa-f]+)', src, re.M).group(1), 16)


def case_inputs(path=CASE_INPUTS):
    """The cases' inputs (CASE_INPUTS): {name: (flow, handshake,
    [pad a handshake], {handshake: [(logic address, bytes)]})}."""
    out, name = {}, None
    for n, line in enumerate(open(path), 1):
        w = line.split('#', 1)[0].split()
        if not w:
            continue
        try:
            if w[0] == 'case':
                name = ' '.join(w[1:])
                assert name not in out, 'a case twice'
                out[name] = [None, None, [], {}]
            elif w[0] == 'image':
                out[name][:2] = w[1], int(w[2])
            elif w[0] == 'pads':
                for k, b in zip(w[1::2], w[2::2]):
                    out[name][2] += [0xFF ^ sum(PAD_BITS[x] for x in b)] * int(k)
                assert len(w) % 2, 'pads N B pairs'
            elif w[0] == 'poke':
                out[name][3].setdefault(int(w[1]), []).append((int(w[2], 16), bytes.fromhex(w[3])))
            else:
                raise ValueError(w[0])
        except (AssertionError, ValueError, KeyError, IndexError, TypeError) as e:
            raise SystemExit(f'flow_diff.py: {path}:{n}: {line.strip()!r}: {e!r}')
    for name, (fl, h, pads, pokes) in out.items():
        if fl is None or not pads or any(k >= len(pads) for k in pokes):
            raise SystemExit(f'flow_diff.py: {path}: the case {name!r}: no image, no pads or a poke past them')
    return {k: tuple(v) for k, v in out.items()}


def recorded(path, hs):
    """A recording (ref_record.py's) at each

    handshake in hs: {h: (its RAM, the state at the handshake after)}."""
    data = open(path, 'rb').read()
    nl = data.index(b'\n')
    z, src = zlib.decompressobj(), data[nl + 1:]
    prev, buf, at, ram_at = 0, b'', 0, {}
    for h in range(max(hs) + 2):
        while len(buf) - at < 0x2004:
            more = z.decompress(src, 0x40000)
            src = z.unconsumed_tail
            if not more and not src:
                raise SystemExit(f'flow_diff.py: {path}: no handshake {h} (its last {h - 1})')
            buf, at = buf[at:] + more, 0
        prev ^= int.from_bytes(buf[at + 4:at + 0x2004], 'little')
        at += 0x2004
        if h in hs or h - 1 in hs:
            ram_at[h] = prev.to_bytes(0x2000, 'little')
    return {k: (ram_at[k], ram_at[k + 1][0x102]) for k in hs}


Case = collections.namedtuple('Case', 'name what flow at state pokes until most r quick')
# at: (a state, n): the image is the flow's RAM at the handshake before its n-th run of that state (its
# handshake in the flow's recording CASE_INPUTS's: checked);
# pokes: {address: value} into the image, or a function of the image giving them (ranked);
# until: its last states (the case's end: one of them before most handshakes); r: the case's R (I);
# its inputs, the pad and the pokes later at each handshake, CASE_INPUTS's


def case(name, what, flow, at, state, until=(), most=600, r=2, pokes=None, quick=True):
    return Case(name, what, flow, at, state, pokes if callable(pokes) else dict(pokes or {}), set(until), most, r,
                quick)


class Game:
    """The native: the game booted once (flow_test.py's Flow), a case
    started from wherever the one before left it, the disc's reads it
    asked to their end first (settle)."""

    def __init__(self, dsk, sym_path, cover=False, lift='case'):
        self.dsk, self.sym_path, self.cover = dsk, sym_path, cover
        self.lift = lift                        # (replay's view the one between two natives,
                                                # flow_script.py pages' lift 'case')
        self.counts = None                      # (--cover: the counts of the CPCs booted before)
        self.patch = None                       # (--mutants: the one in, (address, bytes))
        self.booted = 0                         # (settle's boots: --mutants says so)
        self.log = None                         # (run's writes after each handshake, logged: the case's script)
        self.boot()

    def boot(self):
        if self.cover and getattr(self, 'c', None) is not None:
            self.counts = self.starts()         # (the CPC before: its counts kept)
        self.f = Flow(self.dsk, self.sym_path)
        self.c, self.sym = self.f.c, self.f.sym
        if self.cover:
            self.c.profile_banked()
        self.map = Map(os.path.join(os.path.dirname(self.sym_path), 'course_map.json'), self.sym)
        if self.patch:                          # (a mutant's, booted again by settle: kept)
            self.c.write_ram(*self.patch)
        self.codes = codes_of(self.sym)
        self.stack = flow_stack()

    def to_native(self, ram, staged):
        """An image's pointers at their native places."""
        out = bytearray(ram)
        if staged is None:
            for a in PTR_PAGE:
                p = page_ptr(word(ram, a), True)
                out[a], out[a + 1] = p & 0xFF, p >> 8
            for a in PTR_SAT:
                p = word(ram, a) - 0xC600 + self.sym['v_sat']
                out[a], out[a + 1] = p & 0xFF, p >> 8
        else:
            out = translate(out, self.map, True, staged)
        back = {v: k for k, v in self.codes.items()}
        p = word(ram, 0xC264)
        if p in back:
            out[0xC264], out[0xC265] = back[p] & 0xFF, back[p] >> 8
        for a in FLOW_PTRS:
            p = word(ram, a)
            for lo, hi, at in PAGES + FLOW_PAGES:
                if lo <= p < hi:
                    p += at - lo
                    out[a], out[a + 1] = p & 0xFF, p >> 8
                    break
        return out

    def starts(self):
        """--cover: the instructions' starts counted, every CPC's since the
        first booted (a boot again: settle's, a mutant's)."""
        now = array.array('I', bytes(self.c._ps))
        if self.counts is None:
            return now
        return array.array('I', (a + b for a, b in zip(self.counts, now)))

    def lanes(self):
        """The disc reader's lanes not idle: {LANES' name: value} of those not 0."""
        return {k: v for k in LANES if (v := self.c.read_ram(self.sym[k], 1)[0])}

    def settle(self):
        """The disc's reads the case before asked (a race's horizon, its
        sprites, the race's song, the next stage's lists; the boot's
        horizon) to their end, none left to end in the case's states: the
        coroutine at its handshake held in an idle loop (screen A, IDLE),
        the interrupt reading, a frame at a time, the logic's clock held
        meanwhile as the game's own wait for the reader holds it (job_hold's
        bit 7: disc_job_x.asm job_wait; else the steps due pile up and the
        core runs them at once after); if they never end (an S part read
        that only the game takes, H waiting for it: a case stopped at its
        first difference can leave them so, or the game in its own wait
        for the reader, job_hold's bit 7 set already: a case stopped in
        it), the game booted again (a mutant's bytes written again:
        Game.patch) and the same."""
        hold = self.sym['job_hold']
        for again in (False, True):
            if again:
                self.boot()
                self.booted += 1
            if not self.lanes():
                return
            was = self.c.read_ram(hold, 1)[0]
            if was & 0x80:                      # (the game's own wait: booted again)
                assert not again
                continue
            self.c.write_ram(hold, bytes([was | 0x80]))
            # ei; jr $ (no halt: the emulator's HALT state would outlive set_pc,
            # the next interrupt's return a byte on)
            self.c.write_ram(IDLE, bytes([0xFB, 0x18, 0xFE]))
            self.c.set_pc(IDLE)
            for _ in range(SETTLE):
                self.c.run_until(None, 20_000)
                if not self.lanes():        # (out of the interrupt: back at the loop)
                    assert self.c.run_until(IDLE + 1, 100_000) and self.c.iff1()
                    break
            self.c.write_ram(hold, bytes([was]))
            if not self.lanes():
                return
        raise SystemExit(f'flow_diff.py: the disc\'s lanes never idle ({self.lanes()})')

    def start(self, c, image):
        """The disc's lanes idle (settle), the case's image in the native's
        pages, its R, the coroutine at the main loop; on to its first
        handshake."""
        self.settle()
        assert not self.lanes()
        cc = self.c
        ram64 = bytearray(0x10000)
        ram64[0xC000:0xE000] = image
        staged = self.map.stage_of(ram64)
        if staged is not None:
            m = self.map
            cc.write_ram(m.area, m.blocks[staged])
            at = word(ram64, 0xC1B5) - m.depth_at
            cc.write_ram(self.sym['depth_buf'], m.depth[at:at + 96])
        ram64 = self.to_native(ram64, staged)
        for lo, hi, at in PAGES + FLOW_PAGES:
            if not (staged is not None and lo == RANK[0]):
                cc.write_ram(at, bytes(ram64[lo:hi]))
        main = self.sym.get('flow_main', self.sym.get('flow_main'))     # (the main loop)
        cc.write_ram(CPC_STUB, bytes([0x3E, c.r ^ I_APART, 0xED, 0x47, 0x31, self.stack & 0xFF, self.stack >> 8,
                                      0xC3, main & 0xFF, main >> 8]))  # ld a,i; ld i,a; ld sp,stack; jp
        cc.fixed_r(True, r=c.r)
        cc.set_pc(CPC_STUB)

    def sat(self, state):
        """The sprite table where run compares it: clear_sprites's handshake (job
        #1E) whole; in the ranking's states from its route letters' sprites
        made on, its live part (the y's to the first #D0, their x's and
        tiles: here this native's own); else None."""
        if self.c.regs()['af'] >> 8 == SAT_JOB:
            return self.c.read_ram(self.sym['v_sat'], SAT[1] - SAT[0])
        if state in RANKING and self.c.hits(WATCH_RANK):
            sat = self.c.read_ram(self.sym['v_sat'], SAT[1] - SAT[0])
            ys = sat[:0x40]
            n = ys.index(0xD0) if 0xD0 in ys else 0x40
            return sat[:min(n + 1, 0x40)] + sat[0x80:0x80 + 2 * n]
        return None

    def apply(self, op):
        kind, *rest = op
        if kind == 'w':
            self.c.write_ram(native_addr(rest[0]), rest[1])
        elif kind == 'pad':
            self.c.write_ram(self.sym['pad'], rest[0])
        else:
            self.c.write_ram(self.sym['depth_buf'], rest[0])
            self.c.write_ram(native_addr(PTR_DEPTH), self.sym['depth_buf'].to_bytes(2, 'little'))

    def replay(self, c, image, script, theirs=None, show=0, cmds_out=None):
        """The case on this native driven by its script (its inputs: the
        writes after each of its handshakes, apply's) alone: at each
        handshake its view (flow_script.py pages: the pages at the logic's
        addresses, v_depth_table by depth_buf; flags, clear_race or fill16 entered
        with the interrupts on since the case's start; the sprite table
        where it is compared, clear_sprites's handshake and the ranking's from its
        route letters' sprites made), the sound's commands each before its
        handshake, to one handshake past the last.  -> (the views'
        digests, the commands); with theirs (another's, the reference's:
        that pair) -> [] or [the first handshake that differs] or a string
        (this native never at its next handshake).  cmds_out: a list its
        commands go into; self.states the states at its handshakes."""
        self.start(c, image)
        sound = native_addr(SOUND)
        self.c.write_watch(sound)
        self.c.watch(WATCH_RANK, self.sym[RANK_SPRITES])
        self.c.watch(WATCH_CLEAR, self.sym['clear_race'])
        self.c.watch(WATCH_FILL, self.sym['fill16'])
        hint = type('Hint', (), {'stage': None})()
        out, cmds = [], []
        self.states = []
        for h, ops in enumerate(script + [None]):
            try:
                self.f.next()
            except SystemExit as e:
                self.c.write_watch(None)
                return f'handshake {h}: {e}'
            w = self.c.writes()
            if len(w) >= 64:
                self.c.write_watch(None)
                return f'handshake {h}: the sound\'s command written 64 times since the one before'
            cmds += [(h, v) for _, _, v in w if v & 0x80]
            self.c.write_watch(sound)
            if ops is None:                     # (one handshake more: the commands before it)
                break
            v = flow_script.pages(self.f, self.map, self.codes, self.sym, hint, self.lift)
            self.states.append(v[0xC000][0x102])
            v['flags'] = bytes([bool(self.c.ei_hits(WATCH_CLEAR)), bool(self.c.ei_hits(WATCH_FILL))])
            sat = self.sat(v[0xC000][0x102])
            if sat is not None:
                v['sat'] = sat
            d = flow_script.digest(v)
            if theirs is not None and d != theirs[0][h]:
                self.c.write_watch(None)
                self.last = h, v
                return [h]
            out.append(d)
            for op in ops:
                self.apply(op)
        self.c.write_watch(None)
        if cmds_out is not None:
            cmds_out += cmds
        if theirs is None:
            return out, cmds
        h = sound_diff(theirs[1], cmds)
        if h is not None and show:
            print(f'    the sound\'s commands (from handshake {h}): the native\'s '
                  + ' '.join(f'{v:02X}@{n}' for n, v in cmds) + ', the reference\'s '
                  + ' '.join(f'{v:02X}@{n}' for n, v in theirs[1]))
        return [] if h is None else [h]


def pack(digests, cmds):
    """A replay's (digests, commands) as bytes: the cache's."""
    return len(digests).to_bytes(4, 'little') + b''.join(digests) + b''.join(
        n.to_bytes(4, 'little') + bytes([v]) for n, v in cmds)


def unpack(blob):
    n = int.from_bytes(blob[:4], 'little')
    ds = [blob[4 + 16 * k:20 + 16 * k] for k in range(n)]
    rest = blob[4 + 16 * n:]
    return ds, [(int.from_bytes(rest[k:k + 4], 'little'), rest[k + 4]) for k in range(0, len(rest), 5)]


class Ref:
    """The reference (tools/native/reference.py) as flow_diff.py's second
    machine: a Game of its own on its disc, each case replayed there from
    its script (Game.replay: its inputs' writes after each handshake), its views' digests and the
    sound's commands cached by the case (its name, image and script:
    reference.py Cache, NB's ref_cache) against which the game's replay of
    the same script is compared (a mutant's to its first difference)."""

    def __init__(self, refdir, nb, lift=False):
        self.ref = reference.Reference(refdir)
        self.game = Game(self.ref.dsk, self.ref.sym, lift=lift)
        self.cache = reference.Cache(nb, self.ref, flow_script.TOOLS + [os.path.join(HERE, 'flow_diff.py')])
        self.table = 'flow_diff'                # (the view between two natives)
        self.runs = 0
        self.covering = None                    # (--cover: the game whose profile the replays here pause)

    def result(self, c, image, script):
        k = reference.key(c.name, bytes(image), repr(script))
        blob = self.cache.get(self.table, k)
        if blob is None:
            self.runs += 1
            g = self.covering                   # (cpcdbg's profile is the process's: off while the
            if g is not None:                   # reference runs, so that only the game's are counted)
                cpcdbg.LIB.cpcdbg_profile(None, None)
            got = self.game.replay(c, image, script)
            if g is not None:
                cpcdbg.LIB.cpcdbg_profile_banked(g.c._pt, g.c._ps)
                cpcdbg.LIB.cpcdbg_profile_from(-1)
            if isinstance(got, str):
                raise SystemExit(f'flow_diff.py: {c.name} on the reference: {got}')
            blob = pack(*got)
            self.cache.put(self.table, k, blob)
        return unpack(blob)

    def where(self, c, image, script, h, mine):
        """Both views at handshake h, where they differ."""
        self.game.start(c, image)
        hint = type('Hint', (), {'stage': None})()
        for k in range(h + 1):
            self.game.f.next()
            if k < h:
                for op in script[k]:
                    self.game.apply(op)
        theirs = flow_script.pages(self.game.f, self.game.map, self.game.codes, self.game.sym, hint, self.game.lift)
        theirs['flags'] = mine['flags']
        if 'sat' in mine:               # (its watch not set here: the live part by mine's length)
            sat = self.game.c.read_ram(self.game.sym['v_sat'], SAT[1] - SAT[0])
            theirs['sat'] = sat if len(mine['sat']) == len(sat) else sat[:len(mine['sat'])]
        return flow_script.where(mine, theirs)


def sound_diff(theirs, mine):
    """The sound's commands the case's code gave (v_sound_cmd's writes, bit 7
    set; (n, value): before handshake n), the reference's against the native's,
    the same in the same order, each before the same handshake: -> the
    first handshake where they part, or None."""
    for k in range(max(len(theirs), len(mine))):
        a, b = (theirs[k] if k < len(theirs) else None), (mine[k] if k < len(mine) else None)
        if a != b:
            return min(x[0] for x in (a, b) if x is not None)
    return None


def sound_mutants(cmds, theirs):
    """The comparison's own mutants on a case's commands (the native's,
    the reference's same): each one handshake later, earlier, left out, given
    twice: -> how many, how many sound_diff missed."""
    tried = missed = 0
    for k in range(len(cmds)):
        n, v = cmds[k]
        for alt in (cmds[:k] + [(n + 1, v)] + cmds[k + 1:], cmds[:k] + [(n - 1, v)] + cmds[k + 1:],
                    cmds[:k] + cmds[k + 1:], cmds[:k + 1] + cmds[k:]):
            if alt[k:k + 1] == [(-1, v)]:
                continue
            tried += 1
            missed += sound_diff(theirs, alt) is None
    return tried, missed


def native_addr(a):
    for lo, hi, at in PAGES + FLOW_PAGES:
        if lo <= a < hi:
            return at + a - lo
    raise ValueError(f'${a:04X}: no native place')


# --- the cases -----------------------------------------------------------------------------
# the images (a state's run in a flow: the handshake before it): the attract
# flow's (its demo 05, the title's card 02-03, the high scores 11, the demo
# again), the timeup flow's second game's (the music select 07, the race
# to its time up 0C-0D, the map 0F, the ranking 11: on cross/'s table YOUR
# SCORE, the game's score under its 7th once the first game's went in
# 6th); the name entry's score poked (SCORE: by the image's table, ranked:
# the set's own, hiscores.txt's, with the flow's first game's in it), so
# each name case enters a name from either image
T, A = 'timeup', 'attract'
SCORE = 0xDE21
TABLE = 0xDF00                  # the high scores (flow_start's copy of bank 2's: 7 entries of 32, +0-+3 the score's BCD)


def ranked(k, tie=False, more=None):
    """A case's pokes (a function of its image): SCORE the table's k-th
    (1-7) of the image's, halfway between the (k-1)-th's and the k-th's
    (the 1st: 99 and 0s, as many digits as the 1st's), or the k-th's own
    (tie: rk_place puts it above); more: other pokes."""
    def pokes(image):
        sc = [int(image[TABLE - 0xC000 + 32 * j:TABLE - 0xC000 + 32 * j + 4].hex()) for j in range(7)]
        if tie:
            v = sc[k - 1]
        elif k == 1:
            v = int('99'.ljust(len(str(sc[0])), '0'))
        else:
            v = (sc[k - 2] + sc[k - 1]) // 2
        assert v <= 9999999 and (sc[k - 1] <= v < sc[k - 2] if k > 1 else v > sc[0]), (k, v, sc)
        return {**dict(zip(range(SCORE, SCORE + 4), bytes.fromhex(f'{v:08d}'))), **(more or {})}
    return pokes


MID = ranked(4)                 # (the table's 4th of 7: three moved down)
LAST = ranked(7)                # (the 7th: nothing moved down)
TOP = ranked(1)                 # (the 1st: all moved down)
START = {**dict.fromkeys(range(0xDE03, 0xDE09), 0x55), **dict.fromkeys(range(0xDE09, 0xDE1F), 0x77),
         0xDE1F: 3, **dict.fromkeys(range(0xDE20, 0xDE25), 0x12), 0xDE2B: 0xFF}


CASES = (
    # the demo (states 4, 5: demo_start, demo_step)
    case('demo', 'the demo: its start and race', A, (0x05, 2), 0x04, most=160),
    case('demo button', 'the demo, a button: the music select', A, (0x05, 2), 0x04, until=(0x07,)),
    case('demo end', 'the demo\'s time out, the road\'s shape none: the title\'s card', A, (0x05, 2), 0x04,
         until=(0x03,), most=200),
    case('demo end shape', 'the demo\'s time out on a shape (v_shape not 0 or #15): on to one that is',
         A, (0x05, 2), 0x04, until=(0x03,), most=400,
         quick=False),
    case('demo end 15', 'the demo\'s time out on shape #15', A, (0x05, 2), 0x04, until=(0x03,), most=200),
    case('demo end crash', 'the demo\'s time out in a crash (v_fork_steer): on', A, (0x05, 2), 0x04, until=(0x03,), most=200),
    case('demo 15th', 'the demo\'s stage after the 15th (v_demo_stage #0E: the first again)', A, (0x05, 2), 0x04, most=40,
         pokes={0xDE3D: 0x0E}),
    # the title's card (states 2, 3: title_start, title_step)
    case('title', 'the title\'s card: its timer out, the high scores', A, (0x02, 1), 0x02, until=(0x11,), most=700,
         pokes={0xDE3C: 5}),
    case('title timer 0', 'the title\'s card\'s timer 0 at its job (job_title: not past 0)', A, (0x02, 1), 0x02,
         until=(0x11,), most=200, pokes={0xDE3C: 5}),
    # (its wait CASE_INPUTS': in the window where a press is taken at once)
    case('title button', 'the title\'s card, a button (a press taken at once: its first frame the title\'s '
         'job\'s, no idle frame before the state reads it), the music select', A, (0x02, 1),
         0x02, until=(0x07,)),
    # the music select (states 6, 7: mus_start, mus_step; the bars by R)
    case('music', 'the music select: a song held, the race', T, (0x07, 2), 0x06, until=(0x09,)),
    case('music left', 'the music select: the first song', T, (0x07, 2), 0x06, until=(0x09,),
         r=5, quick=False),
    case('music bars 1', 'the music select\'s bars, R 1', T, (0x07, 2), 0x06, until=(0x09,), r=1,
         quick=False),
    case('music bars still', 'the bars at rest (v_bars v_bars_level 5)', T, (0x07, 2), 0x06, until=(0x09,), r=3,
         pokes={0xC1F0: 5, 0xC1F1: 5}),
    case('music bars fall', 'the bars at their target under the fall (v_bars v_bars_level 1, R 3: a fall of 2): '
         'past 0', T, (0x07, 2), 0x06, until=(0x09,), r=3, pokes={0xC1F0: 1, 0xC1F1: 1}),
    case('music bars 3', 'R 3', T, (0x07, 2), 0x06, until=(0x09,), r=3),
    case('music bars 6', 'R 6', T, (0x07, 2), 0x06, until=(0x09,), r=6, quick=False),
    case('music bars 7', 'R #87', T, (0x07, 2), 0x06, until=(0x09,), r=0x87, quick=False),
    case('music timer', 'the music select\'s timer out', T, (0x07, 2), 0x06, until=(0x09,), most=200),
    case('sound test', 'the first code (U L D R), the sound test (DOWN held), the second code (D R U L U L D R), '
         'the difficulty (UP held)', T, (0x07, 2), 0x06, until=(0x09,)),
    case('sound test song', 'the first code wrong once, then right, the song sounded; the race', T, (0x07, 2), 0x06,
         until=(0x09,)),
    # the race's start (states 8, 9, #0A: cd_start, cd_step, cd_race_on; the lights,
    # cd_lights, the frames' job's; the flagman, object #0E, cd_flagman); the race's
    # bytes the start clears or sets (the score, the time's, the HUD's tiles)
    # poked first, the lap's banner's (v_lap_shown) kept
    case('race', 'the race\'s start: the countdown, the flagman\'s flag up, the car moving at the green: the race',
         T, (0x09, 1), 0x08, until=(0x0B,), most=400, pokes=START),
    case('race wave', 'the race\'s start, the car still: the flagman\'s waves and pauses, each poked to its last '
         'picture and count (their ends: the pauses\' 2, 3, the waves\' 2, the end #FF), then the time out (v_time 1)',
         T, (0x09, 1), 0x08, until=(0x0B,), most=500, pokes=START),
    case('race still', 'the race\'s start, the car still: the flagman\'s every wave and pause, then the time out '
         '(v_time 1)', T, (0x09, 1), 0x08, until=(0x0B,), most=1400, pokes=START,
         quick=False),
    # the race loop and its frames' jobs (state #0B: race_step, the race loop race_loop, race.asm, its jobs #C,
    # #E, #10, #12 job_race_car, job_race_pad, job_race_sign, job_race_scroll, jobs.asm), each from the race's
    # start (state #0A, cd_race_on, the timeup flow's second game's: its handshake 0, job #0A's; then each loop's
    # 1 + 4k job #C's, 2 + 4k #E's, 3 + 4k #10's, 4 + 4k #12's), the car driven; the loop's and the jobs'
    # variables poked at a handshake before the part or the job that reads them
    case('loop', 'the race loop: 30 loops, the car driven; the sprites\' order (v_sprite_order) #7F and #01 before the '
         'objects\' (job #E\'s handshakes); the curve\'s push (v_curve_push) #0123, then -#20, before the background\'s '
         'scroll', T, (0x0B, 1), 0x0A, most=120),
    case('loop stage end', 'the race loop, the distance run (v_distance) poked to #0790 at job #C\'s handshake (the '
         'shapes\', the curves\' and the roadside objects\' records passed), then to the stage\'s end (#079C): the '
         'fork\'s straight, its lists, its first loop\'s end', T, (0x0B, 1), 0x0A, most=130),
    case('loop gate', 'the race loop, the gate (v_gate_size 5 before the gate\'s flags: the masks again, its horizon read; '
         'then 0: the stage\'s back), then the arches on with an arch of size 1 in slot 5 (v_arch_size1)', T, (0x0B, 1),
         0x0A, most=60),
    case('loop lap', 'the race loop, the lap\'s time shown (v_lap_shown not 0): 3 with the lap\'s sign asked (v_sign_frame #48: '
         'counting down), then 2 with a bend\'s sign asked (v_sign_frame #28: put away; a sign\'s request is $28-$50, '
         'never 0 again: gfx_sign\'s block, (v_sign_frame >> 3 & 15) - 5)', T, (0x0B, 1), 0x0A, most=60),
    case('loop fork', 'the race loop, the fork\'s straight\'s first loop (v_fork 1 at job #12\'s handshake: 2 after '
         'the loop), then 2 (kept), then 0 (kept)', T, (0x0B, 1), 0x0A, most=60),
    case('loop registers', 'the race loop, job #12\'s registers: the line count (v_line_irq from v_shape_line_irq #5A, #31), the '
         'fine scroll (v_fine_scroll) with the arches on (v_arches_on #FF), 5 (outside the game: its own bits) and off, '
         'the background\'s scroll (v_bg_scroll) #A3, #38, #A3', T, (0x0B, 1), 0x0A, most=60),
    case('loop bonus', 'the race loop, the goal\'s bonus counted (v_bonus 1 at job #12\'s handshake: shown, then '
         'counted from the next job, $C243-$C245: a second and 3 tenths after 2 frames, then its 30 frames, '
         'then off)', T, (0x0B, 1), 0x0A, most=80),
    case('loop goal', 'the race loop, the goal (v_goal 1 at job #10\'s handshake: goal_step after the gate)', T, (0x0B, 1),
         0x0A, most=60),
    # the pause (the P key, nmi_pause in flow_frame, which holds the frame's job while v_paused isn't 0):
    # pressed at a handshake in each state it pauses (9, #0A, #0B, #13: the race's at
    # each of its four jobs) and in two it doesn't (the title's card, the demo), again 4 handshakes on
    # (CASE_INPUTS' pads: each compared with the one it paused at)
    case('pause race', 'the race paused at each of its loop\'s jobs\' handshakes (#C, #E, #10, #12) and on',
         T, (0x0B, 1), 0x0A, most=120),
    case('pause countdown', 'the countdown (state 9: the lights) paused twice; the race', T, (0x09, 1), 0x08,
         until=(0x0B,), most=400, pokes=START),
    case('pause still', 'the race\'s start, the car still (state #0A) paused', T, (0x09, 1), 0x08, until=(0x0B,),
         most=300, pokes=START, quick=False),
    case('pause ending', 'the ending C (state #13) paused twice', 'goal', (0x12, 1), 0x12, until=(0x0F,),
         most=160),
    case('pause title', 'the title\'s card (states 2, 3): the pause\'s key does nothing', A, (0x02, 1), 0x02,
         most=100),
    case('pause demo', 'the demo (state 5): the pause\'s key does nothing', A, (0x05, 2), 0x04, most=80),
    # the ending (states #12, #13: goal_ending_start, goal_ending_step; its objects, types #1F-#35:
    # goal.asm), each goal flow's (its route's: A-E by the rights taken)
    case('ending A', 'the ending A (LLLL): its four, the ball\'s bounces, the timer 240', 'goal_LLLL', (0x12, 1),
         0x12, until=(0x0F,), most=900, quick=False),
    case('ending B', 'the ending B (LRLL): the car, its panels', 'goal_LRLL', (0x12, 1), 0x12, until=(0x0F,),
         most=600),
    case('ending C', 'the ending C: the car, the man, the two', 'goal', (0x12, 1), 0x12, until=(0x0F,), most=1300,
         quick=False),
    case('ending D', 'the ending D (RRLR)', 'goal_RRLR', (0x12, 1), 0x12, until=(0x0F,), most=1100, quick=False),
    case('ending E', 'the ending E (RRRR)', 'goal_RRRR', (0x12, 1), 0x12, until=(0x0F,), most=1000, quick=False),
    case('ending A start', 'the ending A\'s start (--quick\'s: its objects\' first steps)', 'goal_LLLL', (0x12, 1),
         0x12, until=(0x0F,), most=40),
    case('ending C start', 'the ending C\'s start', 'goal', (0x12, 1), 0x12, until=(0x0F,), most=40),
    case('ending D start', 'the ending D\'s start', 'goal_RRLR', (0x12, 1), 0x12, until=(0x0F,), most=40),
    case('ending E start', 'the ending E\'s start', 'goal_RRRR', (0x12, 1), 0x12, until=(0x0F,), most=40),
    # the time up (states #C, #D: timeup_start, timeup_step)
    case('time up', 'the time up, a button: the map', T, (0x0C, 2), 0x0C, until=(0x0F,), most=200),
    case('time up timer', 'the time up\'s timer out', T, (0x0C, 2), 0x0C, until=(0x0F,), most=200),
    # the map (states #E, #F: map_start, map_step; its marker, object #1A: mk_start, mk_step)
    case('map', 'the map, a route by the forks, a button: the high scores', T, (0x0F, 2), 0x0E,
         until=(0x11,), most=400),
    case('map timer', 'the map\'s timer out', T, (0x0F, 2), 0x0E, until=(0x11,), most=200),
    case('map timer 0', 'the map\'s timer 0 at its job (job_timer: not past 0)', T, (0x0F, 2), 0x0E, until=(0x11,),
         most=200),
    case('map stage 1', 'the map in the first stage: the marker by the distance', T, (0x0F, 2), 0x0E,
         until=(0x11,), pokes={0xC226: 0, 0xC1A9: 0x46, 0xC1AA: 0x05}),
    case('map start', 'the map at the start: no marker', T, (0x0F, 2), 0x0E, until=(0x11,),
         pokes={0xC226: 0, 0xC1A9: 0x10, 0xC1AA: 0}),
    case('map fork', 'the map past the first fork in its stage: the marker by the distance', T, (0x0F, 2), 0x0E,
         until=(0x11,), pokes={0xC226: 1, 0xC227: 0, 0xC1A9: 0x00, 0xC1AA: 0x03}),
    case('map fork start', 'the map just past the first fork', T, (0x0F, 2), 0x0E, until=(0x11,),
         pokes={0xC226: 1, 0xC227: 0, 0xC1A9: 0x10, 0xC1AA: 0}, quick=False),
    case('map route', 'the map, a route of four forks, up and down', T, (0x0F, 2), 0x0E, until=(0x11,),
         most=600, pokes=dict(zip((*range(0xC226, 0xC230), 0xC11D, 0xC1A9, 0xC1AA),
                                  (1, 0xFF, 1, 2, 1, 0xFF, 1, 2, 0, 0, 4, 0x00, 0x02)))),
    # the high scores and the name entry (states #10, #11: rk_start, rk_step)
    case('scores', 'the high scores shown (v_hud_off set), a button', A, (0x11, 1), 0x10, until=(0x05,),
         most=400),
    case('name', 'the name entry: three letters', T, (0x11, 2), 0x10, until=(0x05,), pokes=MID),
    case('name letters', 'the name entry: every letter, past the last and the first; a letter, rub-out twice, '
         'three letters, a button', T, (0x11, 2), 0x10, until=(0x05,), most=800,
         pokes=MID),
    case('name rub-out', 'the name entry: a letter, rub-out, rub-out with none, three letters, a button', T,
         (0x11, 2), 0x10,
         until=(0x05,), most=800, pokes=MID),
    case('name end', 'the name entry: END at once, a button', T, (0x11, 2), 0x10,
         until=(0x05,), pokes=MID),
    case('name timer', 'the name entry\'s timer out, a letter in', T, (0x11, 2), 0x10, until=(0x05,), pokes=MID),
    case('name timer end', 'the name entry\'s timer out on rub-out', T, (0x11, 2), 0x10,
         until=(0x05,), pokes=MID),
    case('name last', 'the name entry, the score the table\'s last', T, (0x11, 2), 0x10, until=(0x05,), pokes=LAST),
    case('name top', 'the name entry, the score the table\'s first', T, (0x11, 2), 0x10, until=(0x05,), pokes=TOP),
    case('name tie', 'the name entry, the score the table\'s 3rd\'s (a tie: above it)', T, (0x11, 2), 0x10,
         until=(0x05,), pokes=ranked(3, tie=True)),
    case('no name', 'a score not in the table: shown, a button', T, (0x11, 2), 0x10, until=(0x05,),
         pokes=dict(zip(range(SCORE, SCORE + 4), (0, 0, 0, 0x10)))),
    case('name goal', 'the name entry at the goal: the time shown (its hundredths by R 0)', T, (0x11, 2), 0x10,
         until=(0x05,), most=200, r=0,
         pokes=ranked(4, more={0xC242: 1, 0xDE07: 0x71, 0xDE08: 0x14})),
    case('name goal R3', 'R 3', T, (0x11, 2), 0x10, until=(0x05,), most=200, r=3,
         pokes=ranked(4, more={0xC242: 1, 0xDE07: 0x3B, 0xDE08: 0x2A})),
)

# mutants of the native's code of the states (ours, src/native/states.asm,
# countdown.asm, goal.asm): (the cases that must catch it, a label, the bytes of an
# instruction from there on (the first so, the code walked from the label,
# tails.py's jumps between tails followed; its jr's are jp's there), the
# bytes put over it, what); a control: the same bytes, its case passing
def _w(a):
    return a.to_bytes(2, 'little')


def _n(lram_at):
    return _w(native_addr(lram_at))


MUTANTS = (
    # clear_sprites, fill16; clear_race
    (('demo',), 'clear_sprites', b'\x21\xE0\xE0', b'\x21\xE1\xE0', 'the sprites hidden at y #E1, not #E0'),
    (('demo',), 'clear_sprites', b'\x06\x0C', b'\x06\x06', 'the sprite table\'s x\'s and tiles: its last 96 bytes'),
    (('demo',), 'clear_sprites', b'\x06\x04', b'\x06\x03', 'the sprites\' y\'s 48, not 64'),
    (('demo',), 'fill16_k', b'\xE5', b'\x00', 'fill16: 14 bytes a block'),
    (('demo',), 'clear_race', b'\x06\x9E', b'\x06\x64', 'the race\'s RAM\'s first run 928 bytes short'),
    (('demo',), 'clear_c120', b'\xE5', b'\x00', 'the race\'s RAM\'s first run 14 bytes a block'),
    # the title's card
    (('title',), 'title_start', b'\xE6\x07', b'\xE6\x03', 'the title\'s pictures: 4, not 8'),
    (('title',), 'title_start', b'\x29\x29\x29\x29\x29', b'\x29\x29\x29\x29\x00', 'the pace 16 x the table\'s'),
    (('title',), 'title_start', b'\x21\x90\x3A', b'\x21\x91\x3A', 'the logo\'s steps from v_capture_nametable #3A91'),
    (('title',), 'title_start', b'\x3E\x88', b'\x3E\x89', 'slot 0\'s object #89'),
    (('title',), 'title_start', b'\x21\x58\x02', b'\x21\x59\x02', 'the title\'s card\'s time 600 -> 601'),
    (('title',), 'tit_card', b'\xFE\x36', b'\xFE\x37', 'the card\'s frames 34 -> 33'),
    (('title',), 'tit_card', b'\x3E\x03', b'\x3E\x04', 'after the card: state 4'),
    (('title',), 'tit_pace', b'\x0D\x10', b'\x0E\x10', 'the pace\'s table: its 7th 14 (the case\'s picture)'),
    (('title',), 'title_step', b'\x2F', b'\x00', 'the blink (v_sprite_order) not turned'),
    (('title',), 'title_step', b'\x36\x03', b'\x36\x02', 'the dissolve every 3rd frame, not 4th'),
    (('title',), 'title_step', b'\x01\x20\x00', b'\x01\x21\x00', 'the dissolve\'s step #21'),
    (('title',), 'tit_over', b'\x3E\x03', b'\x3E\x04', 'the dissolve done from 5 over, not 4'),
    (('title',), 'tit_over', b'\x23', b'\x00', 'the dissolve past the pace: what is over, not + 1'),
    (('title',), 'tit_out', b'\x3E\x10', b'\x3E\x11', 'the title\'s timer out: state #11'),
    (('title button',), 'tit_music', b'\x3E\x06', b'\x3E\x07', 'a button on the title: state 7'),
    # the demo
    (('demo',), 'demo_start', b'\x21\xC7\x01', b'\x21\xC8\x01', 'the demo\'s time 455 -> 456'),
    (('demo 15th',), 'demo_start', b'\xFE\x0F', b'\xFE\x10', 'the demos\' stages: 16, not 15'),
    (('demo', 'demo 15th'), 'demo_start', b'\x09\x7E', b'\x00\x7E', 'the demo\'s song: the first stage\'s always'),
    (('demo',), 'demo_record', b'\x19', b'\x00', 'the stage\'s road colours: the record before the first\'s'),
    (('demo',), 'demo_start', b'\x36\x36', b'\x36\x37', 'slot 0 the object #37, not the car'),
    (('demo',), 'demo_start', b'\x3E\x63', b'\x3E\x62', 'the demo\'s time shown #62'),
    (('demo',), 'demo_start', b'\x21\x3F\x3F', b'\x21\x3F\x3E', 'the lanes (v_spawn_wait) #3E3F'),
    (('demo',), 'demo_step', b'\x2B', b'\x00', 'the demo\'s time not counted down'),
    (('demo button',), 'demo_music', b'\x3E\x06', b'\x3E\x07', 'a button in the demo: state 7'),
    (('demo end crash',), 'demo_crash', b'\xB7', b'\xAF', 'the demo\'s end in a crash (or a -> xor a)'),
    (('demo end 15',), 'demo_out', b'\xEE\x15', b'\xEE\x16', 'the demo\'s end on shape #16, not #15'),
    (('demo end',), 'demo_crash', b'\x3E\x02', b'\x3E\x03', 'the demo\'s end: state 3'),
    # the music select
    (('music',), 'mus_start', b'\x21\x08\x07', b'\x21\x09\x07', 'the music select\'s time 1800 -> 1801'),
    (('music',), 'mus_start', b'\x3E\x8C', b'\x3E\x8D', 'the music select\'s song #8D'),
    (('demo button',), 'mus_start', lambda s: b'\x32' + _n(SOUND), b'\x00\x00\x00',
     'the music select\'s song not asked (after the demo\'s last handshake: the one more\'s)'),
    (('music',), 'mus_start', b'\x21\x01\x01', b'\x21\x01\x02', 'the choice\'s drawn copy 2'),
    (('sound test',), 'mus_start', lambda s: b'\x21' + _w(s['mus_code1_presses']), lambda s: b'\x21' + _w(s['mus_code1_presses'] + 1),
     'the first code from its second press'),
    (('music',), 'mus_step', b'\x36\x03', b'\x36\x02', 'the bars every 3 frames, not 4'),
    (('music',), 'mus_step', b'\xED\x5F', b'\xED\x57', 'ld a,r -> ld a,i'),
    (('music bars 6', 'music bars 7'), 'mus_step', b'\xE6\x07', b'\xE6\x03', 'the bars\' target R and 3'),
    (('music bars fall',), 'mus_fall', b'\xE6\x01', b'\xE6\x03', 'the bars\' fall R and 3'),
    (('music bars fall',), 'mus_fall', b'\x2F', b'\x00', 'the bars\' fall: its negative not taken'),
    (('music',), 'mus_codes', b'\x78', b'\x79', 'the choice: ld a,b -> ld a,c'),
    (('music',), 'mus_codes', lambda s: b'\x32' + _n(0xDE2D), b'\x00\x00\x00', 'the choice not stored (v_music_choice)'),
    (('music timer',), 'mus_codes', b'\xB5', b'\x00', 'the music select\'s timer: its high byte alone'),
    (('sound test',), 'mus_end', b'\xEE\x02', b'\xEE\x01', 'the sound test\'s sound: UP, not DOWN'),
    (('sound test',), 'mus_end', b'\x3E\x84', b'\x3E\x85', 'the sound test\'s sound #85'),
    (('sound test song',), 'mus_end', b'\xC6\x8E', b'\xC6\x8F', 'the sound test\'s song #8F + the choice'),
    (('sound test',), 'mus_end', b'\x36\x01', b'\x36\x02', 'the sound test: v_sound_test_code 2'),
    (('music',), 'mus_race', b'\x3E\x08', b'\x3E\x09', 'the music select\'s end: state 9'),
    (('sound test',), 'mus_test', b'\xE6\x03', b'\xE6\x02', 'the difficulty: and 2'),
    (('sound test song',), 'mus_test_off', b'\xE6\x30', b'\xE6\x10', 'the sound test\'s end: the first button alone'),
    (('sound test song',), 'mus_code', b'\xEB', b'\x00', 'a wrong press: the code not from its start'),
    (('sound test',), 'mus_code1', lambda s: b'\x21' + _n(0xC266), lambda s: b'\x21' + _n(0xC267),
     'the first code\'s end: v_difficulty_code'),
    (('sound test',), 'mus_code2', lambda s: b'\x21' + _n(0xC267), lambda s: b'\x21' + _n(0xC266),
     'the second code\'s end: v_sound_test_code'),
    (('sound test',), 'mus_code', b'\x3D', b'\x00', 'a code\'s end: its flag 0'),
    # the time up
    (('time up',), 'timeup_start', b'\x21\x2C\x01', b'\x21\x2D\x01', 'the time up\'s time 300 -> 301'),
    (('time up',), 'timeup_start', b'\x3E\xFF', b'\x3E\xFE', 'the start\'s flags (v_objects_still) #FE'),
    (('time up',), 'tu_out', b'\x3E\x0E', b'\x3E\x0F', 'the time up\'s end: state #F'),
    (('time up timer',), 'timeup_step', b'\xB5', b'\x00', 'the time up\'s timer: its high byte alone'),
    # the map and its marker
    (('map',), 'map_start', b'\x3E\x1A', b'\x3E\x1B', 'the map\'s marker: object #1B'),
    (('map', 'ending B'), 'slots_clear', b'\x06\x20', b'\x06\x1F', 'the objects\' slots 16 short'),
    (('map', 'ending B'), 'slots_clear', b'\x21\x00\x00', b'\x21\x00\x01', 'the objects\' slots filled with #0100'),
    (('map', 'ending B'), 'slots_clear', b'\xF3', b'\x00', 'slots_clear\'s di left out: fill16 with the interrupts on'),
    (('demo',), 'clear_sprites', b'\xF3', b'\x00', 'clear_sprites\'s di left out: fill16 with the interrupts on'),
    (('map',), 'map_out', b'\x3E\x10', b'\x3E\x11', 'the map\'s end: state #11'),
    (('map timer',), 'map_step', b'\xB5', b'\x00', 'the map\'s timer: its high byte alone'),
    (('map',), 'mk_start', b'\xFD\x36\x04\x56', b'\xFD\x36\x04\x57', 'the marker\'s start x #56 -> #57'),
    (('map',), 'mk_start', b'\xFD\x36\x00\x1B', b'\xFD\x36\x00\x1C', 'the marker\'s step: object #1C'),
    (('map route',), 'mk_straight', b'\x01\x23\x37', b'\x01\x22\x37', 'the marker\'s steps past a fork #23 -> #22'),
    (('map stage 1',), 'mk_straight', b'\x01\x23\x37', b'\x01\x23\x36', 'the marker\'s distance a step #37 -> #36'),
    (('map start',), 'mk_count', b'\xFD\xCB\x12\xFE', b'\xFD\xCB\x12\xF6', 'the marker stopped by bit 6'),
    (('map route',), 'mk_fork', b'\x01\x13\x17', b'\x01\x12\x17', 'the marker\'s steps at a fork #13 -> #12'),
    (('map fork',), 'mk_fork', b'\x01\x13\x17', b'\x01\x13\x16', 'the marker\'s distance a diagonal\'s step 22'),
    (('map route',), 'mk_step', b'\x3E\x9B', b'\x3E\x9A', 'the diagonal up: frame #9A'),
    (('map route',), 'mk_diag', b'\x01\x39\x00', b'\x01\x3A\x00', 'the marker\'s step at a fork #39 -> #3A'),
    (('map route',), 'mk_diag', b'\xFE\xFF', b'\xFE\xFE', 'the diagonal up by v_route_way #FE'),
    (('map route',), 'mk_line', b'\x35', b'\x00', 'the stages left not counted'),
    (('map route',), 'mk_line', lambda s: b'\x2A' + _n(0xC22A), lambda s: b'\x2A' + _n(0xC22B),
     'the route a stage on: v_route_third_way, not v_route_third'),
    # the high scores and the name entry
    (('name',), 'rk_start', b'\x21\x08\x07', b'\x21\x09\x07', 'the high scores\' time 1800 -> 1801'),
    (('name',), 'rk_start', b'\x3E\x84', b'\x3E\x85', 'the high scores\' song #85'),
    (('no name',), 'rk_place_cmp', b'\xFE\x07', b'\xFE\x06', 'the table\'s 7 places: 6'),
    (('name tie',), 'rk_place_byte', lambda s: b'\x0D\xC2' + _w(s['rk_place_byte']), b'\x0D\x20\xF6\x37',
     'a tie placed below (the loop\'s end: carry)'),
    (('name',), 'rk_new', b'\xC6\x9E', b'\xC6\x9F', 'the new entry\'s course letter #9E -> #9F'),
    (('name top',), 'rk_new', b'\xED\xB8', b'\xED\xB0', 'the entries moved down by ldir'),
    (('scores',), 'rk_digits', b'\x01\x00\x07', b'\x01\x01\x07', 'the digits\' zeros shown from the first'),
    (('scores',), 'rk_digit_end', b'\x3E\x01', b'\x3E\x02', 'the digits\' last #01 -> #02'),
    (('scores',), 'rk_entries', b'\xFD\x36\x02\x90', b'\xFD\x36\x02\x91', 'the letters\' sprites\' x #91'),
    (('scores', 'name'), 'rk_entries', b'\x36\xD0', b'\x36\xD1', 'the sprite table\'s end #D1'),
    (('scores', 'name'), 'rk_entry', lambda s: b'\xC4' + _w(s['sat_out']), lambda s: b'\xCC' + _w(s['sat_out']),
     'the route letters\' sprites not made (call z,sat_out)'),
    (('scores',), 'rk_entries', b'\xFD\x36\x04\x17', b'\xFD\x36\x04\x18', 'the letters\' sprites one line down'),
    (('scores',), 'rk_entry', b'\x06\x1B', b'\x06\x1A', 'an entry\'s 26 tiles'),
    (('scores',), 'rk_entry', b'\x11\x4A\x00', b'\x11\x4B\x00', 'the image\'s rows #81 apart'),
    (('no name',), 'rk_none', b'\x06\x0A', b'\x06\x09', 'YOUR SCORE\'s 9 tiles'),
    (('no name',), 'rk_none', b'\x06\x08', b'\x06\x07', 'the score\'s 7 tiles'),
    (('name',), 'ne_step', b'\x11\xC0\xFF', b'\x11\xC1\xFF', 'a letter left #FFC0 -> #FFC1'),
    (('name letters',), 'ne_right', b'\xFE\x1D', b'\xFE\x1E', 'past the last letter at #1E'),
    (('name letters',), 'ne_step', b'\x26\x1C', b'\x26\x1B', 'past the first letter to #1B'),
    (('name',), 'ne_cursor', b'\x36\x09', b'\x36\x08', 'the cursor\'s last place #08'),
    (('name',), 'ne_cursor', b'\xC6\x0B', b'\xC6\x0C', 'the letters\' tiles from #0C'),
    (('name',), 'ne_cursor', b'\x3E\x02', b'\x3E\x03', 'the name four letters'),
    (('name end',), 'ne_cursor', b'\xD6\x1B', b'\xD6\x1C', 'END taken as rub-out'),
    (('name rub-out',), 'ne_rub', b'\x35', b'\x00', 'rub-out: the letters not one less'),
    (('name rub-out',), 'ne_rub', b'\x21\x02\x00', b'\x21\x03\x00', 'rub-out: its place the one after next\'s'),
    (('name',), 'ne_wait', b'\xE6\x30', b'\xE6\x10', 'the wait\'s buttons: the first alone'),
    (('name timer end',), 'ne_out', b'\xFE\x1B', b'\xFE\x1C', 'the end on rub-out: its letter kept'),
    (('name goal',), 'rk_time', b'\x11\xF0\xF1', b'\x11\xF1\xF1', 'the goal\'s minutes by 3599'),
    (('name goal',), 'rk_time', b'\xDD\x36\x01\x28', b'\xDD\x36\x01\x29', 'the goal\'s time\'s colon #28 -> #29'),
    (('name goal',), 'rk_time', b'\xDD\x36\x04\x29', b'\xDD\x36\x04\x2A', 'the goal\'s time\'s second mark #2A'),
    (('name goal',), 'rk_time', b'\xD6\x0A', b'\xD6\x09', 'the goal\'s seconds\' tens by 9'),
    (('name goal R3',), 'rk_time', b'\x3E\x09', b'\x3E\x0A', 'the goal\'s hundredths capped at 10'),
    (('name goal',), 'rk_time', b'\xED\x5F', b'\xED\x57', 'ld a,r -> ld a,i (the goal\'s hundredths)'),
    (('name goal R3',), 'rk_time', b'\xE6\x01', b'\xE6\x03', 'the goal\'s hundredths: R and 3'),
    (('title',), 'title_start', b'\x21\x58\x02', b'\x21\x58\x02', 'the same bytes (a control: none differ)'),
    # the race's start (ours, src/native/countdown.asm): cd_start
    (('race',), 'cd_start', b'\x21\x2C\x01', b'\x21\x2D\x01', 'the race\'s start\'s timer 300 -> 301'),
    (('race',), 'cd_start', b'\x3E\x09', b'\x3E\x0A', 'after the race\'s start state #0A, not 9'),
    (('race',), 'cd_start', lambda s: b'\xCD' + _w(s['en_init']), b'\x00\x00\x00', 'the physics\' start (en_init) left out'),
    (('race',), 'cd_start', b'\xDD\x36\xA0\x0E', b'\xDD\x36\xA0\x0D', 'slot 0 the flagman #0D, not #0E'),
    (('race',), 'cd_start', b'\xDD\x36\xC0\x01', b'\xDD\x36\xC0\x00', 'slot 1 not the car'),
    (('race',), 'cd_rows', b'\x08\x14', b'\x08\x15', 'the grid\'s second row at depth #15'),
    (('race',), 'cd_row', b'\x3E\x3A', b'\x3E\x3B', 'the grid\'s +19 #3B'),
    (('race',), 'cd_row', b'\xDD\x36\x00\x09', b'\xDD\x36\x00\x08', 'the grid\'s left cars type 8'),
    (('race',), 'cd_row', b'\xDD\x36\x20\x0A', b'\xDD\x36\x20\x0B', 'the grid\'s right cars type #0B'),
    (('race',), 'cd_row', b'\xDD\x77\x2A', b'\x00\x00\x00', 'the grid\'s right cars\' depth left out'),
    (('race',), 'cd_start', b'\x06\x08', b'\x06\x07', 'the time\'s bytes $DE01-$DE07 0, v_total_time_hi left'),
    (('race',), 'cd_tile', b'\x36\x19', b'\x36\x18', 'the HUD\'s tiles\' attribute #18'),
    (('race',), 'cd_hud', b'\xA5', b'\xA4', 'the HUD\'s first tile #A4'),
    (('race',), 'cd_start', b'\x06\x05', b'\x06\x04', 'the score\'s bytes $DE20-$DE23 0, v_score_units left'),
    (('race',), 'cd_start', lambda s: b'\x32' + _n(0xDE2B), lambda s: b'\x32' + _n(0xDE1F),
     'the score counted (v_hud_off 0) a stray write: to v_lap_shown, the lap\'s banner'),
    (('race',), 'cd_start', b'\x3E\x3C', b'\x3E\x3B', 'a second\'s frames (v_second_frames) 59'),
    (('race',), 'cd_start', lambda s: b'\xCD' + _w(s['stage_time']), b'\x00\x00\x00', 'the time (stage_time) left out'),
    (('race',), 'cd_start', b'\x21\x00\x3C', b'\x21\x00\x3B', 'the first light after 59 frames'),
    (('race',), 'cd_start', b'\x21\x00\x3C', b'\x21\x01\x3C', 'the lights at 1 at the start'),
    (('race', 'music'), 'cd_start', b'\xF3', b'\x00', 'di left out: clear_race with the interrupts on'),
    # the ending: goal_ending_start, goal_ending_step (goal.asm; the goal, goal_step, and the objects logic_diff.py's)
    (('ending B',), 'goal_ending_start', b'\x21\x10\x0E', b'\x21\x11\x0E', 'the ending\'s time 3600 -> 3601'),
    (('ending B',), 'goal_ending_start', b'\x3E\x13', b'\x3E\x14', 'after the ending\'s start state #14'),
    (('ending B',), 'goal_ending_start', lambda s: b'\xCD' + _w(s['slots_clear']), b'\x00\x00\x00',
     'the objects\' slots not emptied'),
    (('ending A start',), 'goal_ending_start', b'\xFE\x0A', b'\xFE\x09', 'A\'s objects not made'),
    (('ending A start',), 'goal_ending_start', b'\x36\x21', b'\x36\x22', 'A\'s slot 0 #22, not #21'),
    (('ending A start',), 'goal_ending_start', b'\x36\x23', b'\x36\x24', 'A\'s slot 1 #24, not #23'),
    (('ending A start',), 'goal_ending_start', b'\x36\x25', b'\x36\x26', 'A\'s slot 2 #26, not #25'),
    (('ending A start',), 'goal_ending_start', b'\x36\x27', b'\x36\x28', 'A\'s slot 3 #28, not #27'),
    (('ending A start',), 'goal_ending_start', b'\x2E\x60', b'\x2E\x80', 'A\'s fourth in slot 4'),
    (('ending B',), 'end_cde', b'\x0E\x29', b'\x0E\x2A', 'B\'s slot 0 #2A, not #29'),
    (('ending C start',), 'end_cde', b'\x0E\x2F', b'\x0E\x30', 'C\'s slot 0 #30, not #2F'),
    (('ending D start', 'ending E start'), 'end_cde', b'\x0E\x34', b'\x0E\x35', 'D\'s and E\'s slot 0 #35, not #34'),
    (('ending C start',), 'end_cde', b'\xFE\x0C', b'\xFE\x0D', 'C\'s slot 0 B\'s'),
    (('ending B',), 'end_first', b'\x36\x1F', b'\x36\x20', 'slot 1 the car #20, not #1F'),
    (('ending B',), 'end_first', b'\x3E\xFF', b'\x3E\xFE', 'v_ending_car_on #FE, not #FF'),
    (('ending B',), 'end_first', b'\x71', b'\x71', 'ld (hl),c -> ld (hl),c (a control: none differ)'),
    (('ending B',), 'goal_ending_step', b'\x3E\x1C', b'\x3E\x1B', 'the ending\'s frames\' job #1B, not #1C'),
    (('ending B',), 'goal_ending_step', lambda s: b'\xCD' + _w(s['ob_loop']), b'\x00\x00\x00', 'the objects (ob_loop) left out'),
    (('ending B',), 'goal_ending_step', b'\xB6', b'\x00', 'the timer\'s low byte alone'),
    (('ending B',), 'goal_ending_step', b'\x3E\x0E', b'\x3E\x0F', 'the ending\'s end: state #F, not the map'),
    (('demo',), 'demo_start', b'\xF3', b'\x00', 'the demo\'s di left out: clear_race with the interrupts on'),
    # cd_step, cd_race_on
    (('race wave',), 'cd_step', b'\xEE\x04', b'\xEE\x03', 'the green at the third light'),
    (('race',), 'cd_step', b'\xB4\xB5', b'\xB7\xB7', 'the car\'s speed not tested: on while it moves'),
    (('race wave',), 'cd_step', b'\xC8', b'\x00', 'the time out not tested: on'),
    (('race wave',), 'cd_step', b'\x3E\x0A\x32', b'\x3E\x0B\x32', 'at the green with the car still state #0B'),
    (('race wave',), 'cd_step', lambda s: b'\xC3' + _w(s['cd_step']), b'\xC9\x00\x00',
     'at the green with the car still back, not on at once'),
    (('race',), 'cd_step', lambda s: b'\xCD' + _w(s['en_step']), b'\x00\x00\x00', 'the car\'s physics (en_step) left out'),
    (('race',), 'cd_step', lambda s: b'\xCD' + _w(s['ob_loop']), b'\x00\x00\x00', 'the objects (ob_loop) left out'),
    (('race',), 'cd_frame', b'\x3E\x0A', b'\x3E\x08', 'the countdown\'s frames\' job #08, not the lights\''),
    (('race',), 'cd_race_on', b'\x3E\x0B', b'\x3E\x0C', 'the race on: state #0C'),
    (('race',), 'cd_race_on', b'\x3E\x03', b'\x3E\x04', 'slot 2 #04, not the traffic\'s spawner'),
    (('race',), 'cd_race_on', lambda s: b'\x2A' + _w(s['b10_stage_colours'] + 2), lambda s: b'\x2A' + _w(s['b10_stage_colours'] + 20),
     'the road\'s colours the fourth stage\'s'),
    (('race',), 'cd_race_on', lambda s: b'\x2A' + _w(s['b10_stage_colours'] + 4), lambda s: b'\x2A' + _w(s['b10_stage_colours'] + 22),
     'the marks\' colours the fourth stage\'s'),
    (('race',), 'cd_race_on', lambda s: b'\x32' + _n(0xC300), b'\x00\x00\x00', 'the flagman\'s slot not emptied'),
    (('race',), 'cd_race_on', lambda s: b'\x32' + _n(0xC11B), b'\x00\x00\x00', 'the crowd\'s picture shown kept'),
    (('race',), 'cd_race_on', b'\x3E\x03', b'\x3E\x03', 'the same bytes (a control: none differ)'),
    # the race loop (ours: race.asm race_loop, rl_done; jobs.asm job_race_car, job_race_pad, job_race_sign, job_race_scroll):
    # its frames' jobs, its parts' steps (each left out), its own code
    (('loop',), 'race_loop', b'\x3E\x0C', b'\x3E\x10', 'job #C\'s frame job #10\'s'),
    (('loop',), 'race_loop', b'\x3E\x0E', b'\x3E\x0C', 'job #E\'s frame job #C\'s'),
    (('loop',), 'race_loop', b'\x3E\x10', b'\x3E\x0E', 'job #10\'s frame job #E\'s'),
    (('loop',), 'race_loop', b'\x3E\x12', b'\x3E\x10', 'job #12\'s frame job #10\'s (no step\'s end)'),
    (('loop',), 'race_loop', lambda s: b'\xCD' + _w(s['en_step']), b'\x00\x00\x00', 'the engine (en_step) left out'),
    (('loop',), 'race_loop', lambda s: b'\xCD' + _w(s['gs_step']), b'\x00\x00\x00', 'the road\'s shapes (gs_step) left out'),
    (('loop stage end',), 'race_loop', lambda s: b'\xCD' + _w(s['stage_step']), b'\x00\x00\x00',
     'the stage\'s part (stage_step) left out'),
    (('loop stage end',), 'race_loop', lambda s: b'\xCD' + _w(s['cv_step']), b'\x00\x00\x00', 'the curves (cv_step) left out'),
    (('loop',), 'race_loop', lambda s: b'\xCD' + _w(s['st_steer']), b'\x00\x00\x00',
     'the steering and the distance (st_steer) left out'),
    (('loop',), 'race_loop', lambda s: b'\xCD' + _w(s['tb_build']), b'\x00\x00\x00', 'the scroll table (tb_build) left out'),
    (('loop gate',), 'race_loop', lambda s: b'\xCD' + _w(s['ro_masks_again']), b'\x00\x00\x00',
     'the gate\'s flags (ro_masks_again) left out'),
    (('loop',), 'race_loop', lambda s: b'\xCD' + _w(s['ob_loop']), b'\x00\x00\x00', 'the objects (ob_loop) left out'),
    (('loop',), 'race_loop', lambda s: b'\xCD' + _w(s['pl_sprites']), b'\x00\x00\x00', 'their sprites (pl_sprites) left out'),
    (('loop',), 'race_loop', lambda s: b'\xCD' + _w(s['cv_bg_scroll']), b'\x00\x00\x00',
     'the background\'s scroll (cv_bg_scroll) left out'),
    (('loop',), 'race_loop', lambda s: b'\xCD' + _w(s['en_step']) + b'\xCD' + _w(s['rm_build']),
     lambda s: b'\x00\x00\x00\xCD' + _w(s['rm_build']), 'the engine\'s second step (job #10\'s) left out'),
    (('loop',), 'race_loop', lambda s: b'\xCD' + _w(s['rm_build']), b'\x00\x00\x00', 'the row masks (rm_build) left out'),
    (('loop gate',), 'race_loop', lambda s: b'\xCD' + _w(s['gate_step']), b'\x00\x00\x00',
     'the gate (gate_step: ro_gate_or_arches) left out'),
    (('loop lap',), 'race_loop', lambda s: b'\xA7\xC4' + _w(s['lap_shown']), lambda s: b'\xAF\xC4' + _w(s['lap_shown']),
     'the lap\'s time never shown'),
    (('loop lap',), 'race_loop', lambda s: b'\xC4' + _w(s['lap_shown']), lambda s: b'\xCC' + _w(s['lap_shown']),
     'the lap\'s time shown while v_lap_shown is 0'),
    (('loop',), 'race_loop', b'\x2F', b'\x00', 'the sprites\' order (v_sprite_order) not turned'),
    (('loop',), 'race_loop', lambda s: b'\x21' + _n(0xC20C), lambda s: b'\x21' + _n(0xC20D), 'v_shape_list turned, not v_sprite_order'),
    (('loop',), 'race_loop', b'\x2F\x77', b'\x2F\x00', 'v_sprite_order turned, not stored'),
    (('loop goal',), 'race_loop', lambda s: b'\xA7\xC4' + _w(s['goal_step']), lambda s: b'\xAF\xC4' + _w(s['goal_step']),
     'the goal never'),
    (('loop goal',), 'race_loop', lambda s: b'\xC4' + _w(s['goal_step']), lambda s: b'\xCC' + _w(s['goal_step']),
     'the goal while v_goal is 0'),
    (('loop stage end',), 'rl_done', lambda s: b'\xCD' + _w(s['spawn_roadside']), b'\x00\x00\x00',
     'the roadside objects\' spawner (spawn_roadside) left out'),
    (('loop',), 'rl_done', lambda s: b'\xCD' + _w(s['spawn_traffic']), b'\x00\x00\x00',
     'the traffic\'s spawner (spawn_traffic) left out'),
    (('loop fork',), 'rl_done', b'\x3D', b'\x00', 'the fork\'s end on v_fork 0, not 1'),
    (('loop fork',), 'rl_done', b'\xC0', b'\xC8', 'the fork\'s end on any v_fork but 1'),
    (('loop fork',), 'rl_done', b'\x34', b'\x35', 'the fork\'s end v_fork 1 -> 0'),
    (('loop fork',), 'rl_done', lambda s: b'\x21' + _n(0xC1F8), lambda s: b'\x21' + _n(0xC1F9),
     'the fork\'s end on v_fork_way'),
    (('loop',), 'job_race_car', lambda s: b'\xCD' + _w(s['ph_step']), b'\x00\x00\x00', 'job #C\'s band phase (ph_step) left out'),
    (('loop',), 'job_race_car', lambda s: b'\xCD' + _w(s['img_player']), b'\x00\x00\x00',
     'job #C\'s car frame\'s tiles (img_player: v_frame_shown) left out'),
    (('loop bonus',), 'job_race_car', lambda s: b'\xCD' + _w(s['bonus_step']), b'\x00\x00\x00',
     'job #C\'s goal\'s bonus (bonus_step) left out'),
    (('loop',), 'job_race_car', lambda s: b'\xC3' + _w(s['clock_tick']), b'\xC9\x00\x00', 'job #C\'s clock (clock_tick) left out'),
    (('loop bonus',), 'job_race_pad', lambda s: b'\xCD' + _w(s['bonus_step']), b'\x00\x00\x00', 'job #E\'s goal\'s bonus left out'),
    (('loop',), 'job_race_pad', lambda s: b'\xCD' + _w(s['job_pad']), b'\x00\x00\x00', 'job #E\'s joypad (job_pad) left out'),
    (('loop',), 'job_race_pad', lambda s: b'\xC3' + _w(s['clock_tick']), b'\xC9\x00\x00', 'job #E\'s clock left out'),
    (('loop',), 'job_race_sign', lambda s: b'\xCD' + _w(s['ph_step']), b'\x00\x00\x00', 'job #10\'s band phase left out'),
    (('loop bonus',), 'job_race_sign', lambda s: b'\xCD' + _w(s['bonus_step']), b'\x00\x00\x00',
     'job #10\'s goal\'s bonus left out'),
    (('loop',), 'job_race_sign', lambda s: b'\xC3' + _w(s['clock_tick']), b'\xC9\x00\x00', 'job #10\'s clock left out'),
    (('loop bonus',), 'job_race_scroll', b'\xA7', b'\xAF', 'job #12\'s goal\'s bonus never'),
    (('loop bonus',), 'job_race_scroll', lambda s: b'\xC4' + _w(s['bonus_step']), lambda s: b'\xCC' + _w(s['bonus_step']),
     'job #12\'s goal\'s bonus while v_bonus is 0'),
    (('loop registers',), 'job_race_scroll', lambda s: b'\x3A' + _n(0xC194), lambda s: b'\x3A' + _n(0xC193),
     'v_line_irq from v_shape_lines, not v_shape_line_irq'),
    (('loop registers',), 'job_race_scroll', lambda s: b'\x32' + _n(0xC191), b'\x00\x00\x00', 'v_line_irq not stored'),
    (('loop registers',), 'job_race_scroll', lambda s: b'\x3A' + _n(0xC247) + b'\xA7', lambda s: b'\x3A' + _n(0xC247) + b'\xAF',
     'v_fine_scroll from v_bg_scroll with the arches on'),
    (('loop registers',), 'job_race_scroll', b'\x20', b'\x28', 'v_fine_scroll from v_arches_on with the arches off, v_bg_scroll with them on'),
    (('loop registers',), 'j12_fine', b'\x2F', b'\x00', 'v_fine_scroll not complemented'),
    (('loop registers',), 'j12_fine', b'\xE6\x07', b'\xE6\x03', 'v_fine_scroll\'s bits 0-1 alone'),
    (('loop registers',), 'j12_fine', lambda s: b'\x32' + _n(0xC1B3), b'\x00\x00\x00', 'v_fine_scroll not stored'),
    (('loop',), 'j12_fine', lambda s: b'\xC3' + _w(s['clock_tick']), b'\xC9\x00\x00', 'job #12\'s clock left out'),
    (('loop registers',), 'j12_fine', b'\xE6\x07', b'\xE6\x07', 'the same bytes (a control: none differ)'),
    # the pause's key (nmi_pause), flow_frame's hold of the frame's job
    (('pause countdown',), 'nmi_pause', b'\xD6\x09', b'\xD6\x0A', 'the pause in states #0A-#0C, not 9-#0B'),
    (('pause race',), 'nmi_pause', b'\xFE\x03', b'\xFE\x02', 'the pause in states 9 and #0A, not #0B'),
    (('pause still', 'pause race'), 'nmi_pause', b'\xFE\x03', b'\xFE\x01', 'the pause in state 9 alone'),
    (('pause ending',), 'nmi_pause', b'\xFE\x0A', b'\xFE\x09', 'the pause in state #12, not #13'),
    (('pause title',), 'nmi_pause', b'\xD6\x09', b'\xD6\x03', 'the pause in states 3-5, not 9-#0B'),
    (('pause demo',), 'nmi_pause', b'\xD6\x09', b'\xD6\x05', 'the pause in states 5-7, not 9-#0B'),
    (('pause race',), 'nmi_pause', b'\x2F\x77', b'\xAF\x77', 'the pause never on (v_paused 0)'),
    (('pause race',), 'nmi_pause', b'\x2F\x77', b'\x3D\x77', 'the pause never off (v_paused one less)'),
    (('pause race',), 'nmi_pause', b'\xA6', b'\x00', 'the key\'s level, not its edge: held, the pause turned again'),
    (('pause race',), 'nmi_pause', b'\x70', b'\x00', 'the key before not kept (flow_pad_old)'),
    (('pause race',), 'flow_frame', b'\x28', b'\x18', 'the race steps while paused: flow_frame\'s job not held'),
    (('pause countdown',), 'flow_frame', b'\x28', b'\x18', 'the lights while paused: flow_frame\'s job not held'),
    (('pause race',), 'nmi_pause', b'\xFE\x03', b'\xFE\x03', 'the same bytes (a control: none differ)'),
    # the other states' frames' jobs (frames.asm: job_title, job_timeup, job_pad_timer, job_music, job_lights, job_ending, job_timer, job_pad) and the
    # main loop (main.asm's flow_main); the tiles' calls whose work the sprite image alone shows (job_title's and job_timeup's
    # img_traffic, job_ending's img_stream: flow_script.py ArtCheck's) not here
    (('title',), 'job_title', b'\xFE\x21', b'\xFE\x20', 'the capture\'s end a step early'),
    (('title',), 'job_title', b'\x34', b'\x00', 'the capture\'s step (v_capture_step) not counted'),
    (('title',), 'job_title', b'\xE6\x03', b'\xE6\x07', 'v_capture_nametable\'s row every 8th step, not 4th'),
    (('title',), 'job_title', b'\x11\x28\x00', b'\x11\x29\x00', 'v_capture_nametable\'s row #29 on'),
    (('title',), 'job_title', b'\x1E\x08', b'\x1E\x09', 'v_capture_nametable 9 on'),
    (('title',), 'job_title', b'\x1E\x80', b'\x1E\x81', 'v_capture_tiles #81 on'),
    (('title',), 'cap_end', b'\x36\x00', b'\x36\x01', 'the capture\'s end v_capture_step 1, not 0'),
    (('title',), 'cap_done', b'\x2B', b'\x00', 'job 4\'s timer not down'),
    (('time up',), 'job_pad_timer', b'\xE6\x3F', b'\xE6\x1F', 'the joypad (job_pad_timer\'s) without button 2'),
    (('map',), 'job_pad_timer', b'\x2C', b'\x00', 'the joypad\'s new presses (v_pad_new) not stored: v_pad over them'),
    (('time up timer', 'map timer'), 'job_timer', b'\x2B', b'\x00', 'the timer (job_timer) not down'),
    (('map timer 0',), 'job_timer', b'\xC8', b'\x00', 'the timer past 0'),
    (('title timer 0',), 'cap_done', b'\x28\x04', b'\x00\x00', 'job 4\'s timer past 0'),
    (('race wave',), 'job_lights', b'\xC8', b'\x00', 'job A\'s timer past 0 (the car still: 300 frames out in state #0A)'),
    (('music',), 'job_music', lambda s: b'\x32' + _n(0xDE2E), b'\x00\x00\x00', 'the choice as drawn (v_music_drawn) not stored'),
    (('music',), 'job_music', b'\xBC', b'\xBD', 'the choice as drawn by v_music_choice against itself'),
    (('race',), 'job_lights', lambda s: b'\xCD' + _w(s['cd_lights']), b'\x00\x00\x00', 'job A\'s lights (cd_lights) left out'),
    (('race',), 'job_lights', lambda s: b'\xCD' + _w(s['job_pad']), b'\x00\x00\x00', 'job A\'s joypad left out'),
    (('race',), 'job_lights', b'\xFE\x04', b'\xFE\x03', 'job A\'s clock (clock_tick) at v_lights 3'),
    (('race',), 'job_lights', lambda s: b'\xCC' + _w(s['clock_tick']), lambda s: b'\xC4' + _w(s['clock_tick']),
     'job A\'s clock but at v_lights 4'),
    (('race',), 'job_lights', lambda s: b'\xCD' + _w(s['img_crowd']), b'\x00\x00\x00',
     'job A\'s crowd\'s tiles (img_crowd) left out'),
    (('ending B',), 'job_ending', lambda s: b'\xCD' + _w(s['img_ending']), b'\x00\x00\x00',
     'job #1C\'s ending car\'s tiles (img_ending) left out'),
    (('title button',), 'job_pad', b'\xE6\x3F', b'\xE6\x1F', 'the joypad (job_pad) without button 2'),
    (('title button',), 'job_pad', b'\x2C', b'\x00', 'job_pad\'s new presses not stored'),
    (('scores', 'ending B'), 'flow_main', b'\xE6\x1F', b'\xE6\x0F', 'the state\'s step by v_state\'s bits 0-3'),
    (('title',), 'cap_done', b'\x2B', b'\x2B', 'the same bytes (a control: none differ)'),
    # the lights (cd_lights), the flagman (cd_flagman: logic_diff.py's, its parts in a race)
    (('race',), 'cd_lights', b'\xC6\x81', b'\xC6\x82', 'the race\'s song #82 + the choice (its sound command)'),
    (('race',), 'cd_lights', b'\xC0\x3A', b'\xC8\x3A', 'the race\'s song at every light but the first'),
    (('race',), 'cd_lights', b'\x36\x3C', b'\x36\x3B', 'a light\'s frames 59'),
    (('race',), 'fl_up', b'\xFD\x36\x01\x01', b'\xFD\x36\x01\x02', 'waving\'s first picture 2'),
    (('race wave',), 'fl_counts', b'\x02\x03', b'\x02\x04', 'the waves\' count after the first pause 4'),
)
STEPS = 300                             # (how far a mutant's bytes are looked for from its label)


def run_case(c, inputs, imgs, game, ref, show):
    """A case's run: its image the recording's at its

    handshake (the one before a run of its state begins: checked), CASES'
    state and pokes on it; its script its inputs (per handshake the pad,
    the pokes after it, a shape's with its depth table, as run's); the
    reference's replay of it (Ref: cached) and the game's against it; the
    sound's comparison's own mutants on its commands; its last state one
    of the case's last (CASES' until, unless it ran its most handshakes):
    -> {image, script, theirs, failed, sound: (commands, variants, missed)}."""
    t = time.time()
    fl, hh, pads, pokes = inputs
    ram, nxt = imgs[fl, hh]
    if ram[0x102] == c.at[0] or nxt != c.at[0]:
        raise SystemExit(f'flow_diff.py: {c.name}: its image, handshake {hh} of the {fl} flow\'s recording, not the '
                         f'one before a run of state {c.at[0]:02X} (its state {ram[0x102]:02X}, the next\'s {nxt:02X})')
    image = bytearray(ram)
    image[0x102] = c.state
    for a, v in (c.pokes(image) if callable(c.pokes) else c.pokes).items():
        image[a - 0xC000] = v
    image = bytes(image)
    script = []
    for h, p in enumerate(pads):
        ops = [('pad', bytes([p]))]
        for a, b in pokes.get(h, ()):
            ops.append(('w', a, b))
            if a == SHAPE:                      # (its depth table at the native's place: run's)
                ops.append(('depth', game.map.depth[96 * b[0]:96 * b[0] + 96]))
        script.append(ops)
    theirs = ref.result(c, image, script)
    cmds = []
    rb = game.replay(c, image, script, theirs, show, cmds)
    if rb and not isinstance(rb, str) and show and hasattr(game, 'last'):
        h, mine = game.last
        print(f'    handshake {h}, the native/the reference: ' + ' '.join(ref.where(c, image, script, h, mine)))
    sound = (0, 0, 0)
    end = ''
    if not rb:
        sound = (len(cmds),) + sound_mutants(cmds, theirs[1])
        last = game.states[-1]
        if c.until and len(script) < c.most and last not in c.until:
            end = f', its last state {last:02X} none of the case\'s last (' + ' '.join(
                f'{x:02X}' for x in sorted(c.until)) + ')  <- WRONG'
    states = []
    for x in game.states:
        if not states or states[-1] != x:
            states.append(x)
    print(f'  {c.name} ({c.what}): {len(script)} handshakes ({" ".join(f"{x:02X}" for x in states)}), the reference: '
          + (rb if isinstance(rb, str) else 'the same at each' if not rb else f'first different at {rb[0]}')
          + (f', {len(theirs[1])} sound commands' if theirs[1] else '') + end + f' ({time.time() - t:.1f} s)')
    return {'image': image, 'script': script, 'theirs': theirs, 'failed': int(bool(rb) or bool(end)),
            'sound': sound}


def find(base, at, old):
    """The first instruction from at that starts with old (unconditional
    jp's followed: tails.py's between tails)."""
    for _ in range(STEPS):
        if base[at:at + len(old)] == old:
            return at
        ins = z80.decode(base, at)
        at = word(base, at + 1) if base[at] == 0xC3 else at + ins.length
    raise SystemExit(f'flow_diff.py: {old.hex()} not within {STEPS} instructions')


def main(dsk, sym_path, *rest):
    quick = '--quick' in rest
    show = next((int(a[7:]) for a in rest if a.startswith('--show=')), SHOW)
    names = [a for a in rest if not a.startswith('--')]
    cases = [c for c in CASES if (c.name in names if names else not quick or c.quick)]
    rec_dir = next((a[6:] for a in rest if a.startswith('--rec=')), None)
    if not rec_dir:
        raise SystemExit('flow_diff.py: --rec=DIR (the reference\'s recordings: tools/native/ref_record.py --where)')
    t0 = time.time()
    nb = os.path.dirname(os.path.abspath(sym_path))
    cover = next((a[8:] for a in rest if a.startswith('--cover=')), None)
    game = Game(dsk, sym_path, cover=bool(cover), lift='case')
    ref = Ref(next((a[6:] for a in rest if a.startswith('--ref=')), reference.default()), nb, lift='case')
    ref.covering = game if cover else None
    print(f'flow_diff.py: against {ref.ref} (each case\'s image the reference\'s recording of its flow, {rec_dir}, '
          f'its inputs {os.path.relpath(CASE_INPUTS, os.path.join(HERE, "..", ".."))}; the view between two natives, '
          f'but v_sound_cmd and the ranking\'s image out of the ranking)')
    scripts, theirs = {}, {}
    want = collections.defaultdict(set)
    inputs = case_inputs()
    missing = [c.name for c in cases if c.name not in inputs]
    unknown = sorted(set(inputs) - {c.name for c in CASES})
    if missing or unknown:
        raise SystemExit(f'flow_diff.py: {CASE_INPUTS}: the cases ' + ', '.join(missing) + ' not in it'
                         if missing else f'flow_diff.py: {CASE_INPUTS}: not cases of CASES: ' + ', '.join(unknown))
    for c in cases:
        want[inputs[c.name][0]].add(inputs[c.name][1])
    imgs = {(fl, h): got for fl, hs in want.items()
            for h, got in recorded(os.path.join(rec_dir, f'flow_{fl}.flow'), hs).items()}
    print(f'flow_diff.py: {len(cases)} cases ({time.time() - t0:.1f} s)')
    plan, failed, sound_n, sound_tried, sound_missed = {}, 0, 0, 0, 0
    for c in cases:
        got = run_case(c, inputs[c.name], imgs, game, ref, show)
        plan[c.name], scripts[c.name], theirs[c.name] = (got['image'], got['script']), got['script'], got['theirs']
        failed += got['failed']
        sound_n, sound_tried, sound_missed = (sound_n + got['sound'][0], sound_tried + got['sound'][1],
                                              sound_missed + got['sound'][2])
    ref.cache.save()
    print(f'  the sound\'s comparison: the native\'s {sound_n} commands, each a handshake later, earlier, left '
          f'out or twice: {sound_tried} variants, {sound_missed} not caught')
    failed += sound_missed
    if cover:
        logic_cover.save(cover, game.starts(), nb)
        game.cover = False
        game.c.profile(False)
    if '--mutants' in rest and not failed:
        missed = []
        tally = collections.Counter()
        base = bytearray(game.c.read_ram(0, 0x10000))
        for names_m, label, old, new, what in MUTANTS:
            todo = [c for c in cases if c.name in names_m]
            if not todo:
                continue
            old, new = (x(game.sym) if callable(x) else x for x in (old, new))
            at = find(base, game.sym[label], old)
            control = 'a control' in what
            t = time.time()
            run = lambda c, show=0: game.replay(c, plan[c.name][0], scripts[c.name], theirs[c.name], show)  # noqa: E731
            first, booted = todo[0], game.booted    # (its first case unchanged first, at its place:
            if run(first):                      # the machine a case's run to its end leaves, its
                print(f'  (the case {first.name} unchanged differs on the machine the mutant before left: '
                      f'booted anew)')          # RAM a case's (a clear's mutant needs that), and where
                game.boot()                     # even that differs or stops, booted anew)
                if run(first):

                    raise SystemExit(f'flow_diff.py: the case {first.name} unchanged differs on a machine '
                                     f'booted anew')
            elif game.booted != booted:         # (settle's boot: the disc's lanes or the game's wait
                print(f'  (the disc\'s reads the mutant before left never end: booted anew)')  # for them)
            game.patch = (at, new)              # (written again at a boot of settle's)
            game.c.write_ram(at, new)
            bad = []
            for c in todo:                      # (to the first that catches it)
                b = run(c)
                if b:
                    bad.append(c.name)
                    if isinstance(b, str):      # (a catch by its stop alone, no state compared,
                        bad[-1] += ', stopped'  # said so)
                    break
            game.patch = None
            game.c.write_ram(at, old)
            ok = bool(bad) != control
            missed += [] if ok else [what]
            tally['control' if control else 'mutant', bool(bad)] += 1
            tally['stopped'] += any(b.endswith(', stopped') for b in bad)
            print(f'  {label} &{at:04X} {old.hex()} -> {new.hex()} ({what}): the reference: '
                  + (f'caught by {", ".join(bad)}' if bad else 'passed')
                  + ('' if ok else '  <- WRONG') + f' ({time.time() - t:.1f} s)')
        print(f'  against the reference: '
              f'{tally["mutant", True]} mutants caught, {tally["mutant", False]} not; '
              f'{tally["control", False]} controls passed, {tally["control", True]} not; '
              f'{tally["stopped"]} caught by a stop (the native never at its next handshake: '
              f'replay says only that, whatever differed before it)')
        print(f'  the mutants: {len(missed)} wrong (each caught, the control passed)')
        failed = len(missed)
    ref.cache.save()
    print(f'  the reference: {ref.runs} cases replayed on it, {ref.cache.hits} from its cache '
          f'({os.path.relpath(ref.cache.dir, nb)})')
    print(f'flow_diff.py: {len(cases)} cases, {sum(len(p[1]) for p in plan.values())} handshakes'
          + (', mutants' if '--mutants' in rest else '')
          + f', against the reference, {failed} wrong ({time.time() - t0:.0f} s)')
    if failed:
        raise SystemExit(1)


if __name__ == '__main__':
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
