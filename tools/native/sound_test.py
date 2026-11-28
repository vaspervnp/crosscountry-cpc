#!/usr/bin/env python3
"""The test of our own sound driver (the game's,
src/native/sound.asm in bank C6; its sound.bin beside sound.sym: the
driver's state at power-on): the driver's bytes in C6 and the slot first
the back end's (music.py AyBuilt: the period table, the commands', $84's,
the effects', their instruments and envelopes, each big song in the
slot); then the emulator, a tick at a time, against the model of our
driver (tools/native/ay_model.py) playing the same bytes (C6's, the
slot's as it holds them), every call snd_irq makes (a tick: its command,
its reset; or quiet) made on both, the AY's registers R0-R10 compared
after each: every command (the songs their length, the race's from the
countdown, $8E-$90 1,000 ticks, the effects their length or 600), the
montage (music.py), two effects over a song, the game's own commands
(data/sound_cmds.json: sound_equiv.py record), the hand-made songs and
effects through every path of the driver (tools/native/sound_cases.py:
garbage, limits, every end, marker and glide; the noise following tone C
at AY periods 30-33), sound_cases.py's race song and set through the
front end's former limits (slides past 255 fine periods, sliding channels
transposed, n8 n17 n26, envelopes in a channel; the song in the slot, the
set after it), random sets of effects (sound_equiv.py's) in the slot; the
model's notes the files' (music.py ay_score_check; what the model plays
is sound_equiv.py's, against the golden data); the driver's cost a tick
(cpcdbg ticks: the mean, the most on the game's data and on a sweep of the
crash's, the collision's and the squeal's starts at every tick of each race
song and of the crash after another effect; the
montage's worst within its set's MONTAGE_MAX) and its stack
(sp_min) within their budgets (BUDGET_*), and
every instruction of its run (cpcdbg profile_banked; DEAD: those none of
it can reach). --quick: each command 400 ticks, the game's 3,000, the
limits' 400, no random sets, no files' notes (the sweep as without it);
--fast (sound_mutants.py's):
a few commands, short, no game's commands, the limits' effects 200 ticks
alone only, no sweep, the first difference ends it.

Usage: sound_test.py crosscountry.dsk core.sym sound.sym [ticks] [--song=NN=file ...]
                     [--song=fx=set.sfx] [--quick] [--fast] [cmd ...]
"""
import ctypes
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'cpcdbg'))
import music  # noqa: E402
import ay_model  # noqa: E402
from flow_test import Flow  # noqa: E402
from n1_test import symbols  # noqa: E402
from course import native  # noqa: E402
import z80  # noqa: E402  (the Z80 decoder, ours)
import sound_cases  # noqa: E402

SOUND_BANK = 2                  # C6: extra bank 2
SND_SLOT, SND_SLOT_SIZE = music.slot_layout()
_EQU = dict((k, int(v)) for k, v in __import__('re').findall(
    r'^(S_SIZE|S_FLAGS)\s+equ\s+(\d+)', open(os.path.join(HERE, '..', '..', 'src', 'native', 'sound.asm')).read(),
    __import__('re').M))
S_SIZE, S_FLAGS = _EQU['S_SIZE'], _EQU['S_FLAGS']    # (a slot's, sound.asm's)
CMDS = os.path.join(HERE, '..', '..', 'data', 'sound_cmds.json')
# (the driver's instructions none of its runs here reach: none)
DEAD = ()
# the budgets: NOPs a tick on average; at most a tick, held on the sweep
# (sweep(): the crash, the collision and the squeal started at every tick of
# each race song, and the crash after another effect) and on the game's data
# (the commands, the montage, the game's own; not the hand-made garbage, the
# limits or the random sets) and quiet's; the stack's bytes under snd_irq's
# call (the core's stack: its bottom &3F98). All three ours. The most the
# driver's own swept worst, its single and its paired starts, rounded up (the
# driver's, not one recording's): the crash, $8A, started over the race's song
# $83 at its tick 5196 a few ticks after a checkpoint, an off-road or a
# collision, 8,401 NOPs with chiptune.sfx (8,322 with rally.sfx, 8,311 with
# arcade.sfx; the crash alone 8,350, 8,271 and 8,260); the game's data at most
# 7,332 (the goal flow's tick 14926, a crash in the race). What a tick past
# about 6,500 NOPs does (LOSE_ONE): snd_irq runs in the 300 Hz interrupt with
# the interrupts off, and a handler longer than two periods (6,656 us) loses
# one request (the gate array keeps one): the sound's and the logic's clocks
# (steps_due counts the sound's periods) slip 3.3 ms, once, and no frame is
# lost (the disc job's long handlers lose requests so, more often and longer).
# The hard limit: two requests lost need a handler past 9,984 us, so a tick
# stays under about 9,300 NOPs (SND_TICK_LIMIT, with the VSYNC's work in the
# same handler).
BUDGET_MEAN, BUDGET_MAX, BUDGET_STACK = 1200, 8450, 20
# the montage's worst tick, each set's (its NOPs)
MONTAGE_MAX = {'arcade.sfx': 5637, 'rally.sfx': 5376, 'chiptune.sfx': 5645}
# the sweep (sweep()): the effects started at every tick of each race song,
# the crash's, the collision's and the squeal's, those the game starts over a
# running song most, in every run (the other five at most 8,073 NOPs, $86's,
# the countdown, which the game never starts over a race song; their paths the
# montage's, the game's data's and the hand-made cases'); its pairs: at the
# crash's PAIR_TOP costliest starts, the crash d ticks after the checkpoint,
# the off-road or the collision (PAIR_FIRSTS), d in PAIR_DS (1-40); a tick
# past LOSE_ONE NOPs counted (its handler then past 6,656 us: one 300 Hz
# interrupt lost; on the VSYNC's interrupt, whose handler does the flip and
# the inks first, a shorter tick does it); SND_TICK_LIMIT the hard one (two
# interrupts lost: a handler past 9,984 us, the VSYNC's work with it),
# BUDGET_MAX under it
SWEEP_QUICK, LOSE_ONE, SND_TICK_LIMIT = (0x87, 0x89, 0x8A), 6500, 9300
PAIR_FIRSTS, PAIR_DS, PAIR_TOP = (0x85, 0x88, 0x89), (1, 2, 3, 4, 6, 8, 12, 16, 24, 40), 40
assert BUDGET_MAX < SND_TICK_LIMIT
# the random sets (sound_equiv.py fuzz_sets): so many made, the first so many
# of those our back end takes run
FUZZ_SETS, FUZZ_RUN = 60, 28


class Lockstep:
    """The emulator's driver and the model of ours on its bytes (C6's: the
    driver's data, the slot's song), each call snd_irq makes (sprites.asm:
    call SND_TICK, a the command, d the reset; call SND_QUIET) made on the
    model too, R0-R10 compared after it; the driver's ticks (cpcdbg), its
    stack."""

    def __init__(self, f, ssym, power=b''):
        self.f, self.c, self.sym = f, f.c, f.sym
        self.power_image = power        # (the slots at power-on: sound.bin's)
        self.at_tick = self.sym['snd_irq_out'] - 3
        self.at_quiet = self.sym['snd_irq_take'] - 5
        for at in (self.at_tick, self.at_quiet):
            self.c.brk(at)
        p = __import__('cpc')._lib.cpcemu_ram_ptr(self.c._h, 4 + SOUND_BANK)
        self.c6 = ctypes.cast(p, ctypes.c_void_p).value
        self.ssym = ssym
        self.calls = self.bad = 0
        self.cost, self.quiet_cost = [], []
        self.sp_low, self.depth = 0xFFFF, 0
        self.model = None
        self.loaded = None
        self.vars = [native(0xC000)] + [self.sym[v] for v in ('snd_reset', 'snd_loaded', 'snd_want')]
        self.fresh = None               # (the driver's state after main's first reset: sweep()'s start)
        self.what = ''
        self.shown = 0

    def bank(self):
        return ctypes.string_at(self.c6, 0x4000)

    def keep(self):
        """The driver's state: C6's 16 KB, the game's $C000, snd_reset,
        snd_loaded and snd_want (sweep()'s)."""
        return self.bank(), [self.c.read_ram(a, 1) for a in self.vars]

    def back(self, state):
        """The driver's state put back (keep()'s)."""
        bank, vals = state
        ctypes.memmove(self.c6, bank, 0x4000)
        for a, v in zip(self.vars, vals):
            self.c.write_ram(a, v)

    def sync(self):
        """The model from the driver's state now (after a reset: its slots
        off; the AY's image, the noise's period as the driver has them)."""
        b = self.bank()
        mem = bytearray(0x10000)
        mem[0x4000:0x8000] = b
        s = self.ssym
        cmds = {}
        for k in range(16):
            a = s['snd_cmds'] - 0x4000 + 2 * k
            cmds[0x81 + k] = b[a] | b[a + 1] << 8
        d = ay_model.Driver(mem, cmds, s['snd_periods'])
        img = s['ay_new'] - 0x4000
        d.ay = list(b[img:img + 11])
        d.per = [d.ay[2 * k] | d.ay[2 * k + 1] << 8 for k in range(3)]
        d.att = list(b[s['snd_att'] - 0x4000:s['snd_att'] - 0x4000 + 4])
        d.noise = b[s['snd_noise'] - 0x4000]
        self.model = d
        self.loaded = self.c.read_ram(self.sym['snd_loaded'], 1)[0]

    def call(self, cmd=0, reset=None):
        """One call of the driver: cmd in the game's $C000, reset in
        snd_reset (None: as it is); -> 'tick' or 'quiet'."""
        c = self.c
        if cmd is not None:
            c.write_ram(native(0xC000), bytes([cmd]))
        if reset is not None:
            c.write_ram(self.sym['snd_reset'], bytes([reset]))
        while True:
            if not c.run_until(self.at_tick, 2_000_000):
                raise SystemExit('the sound never ticked')
            pc = c.trace()[-1]
            if pc in (self.at_tick, self.at_quiet):
                break
            c.run_until(None, 1)
        r = c.regs()
        a, d = r['af'] >> 8, r['de'] >> 8
        sp = r['sp']
        c.sp_min()
        t0 = c.ticks()
        if not c.run_until(self.sym['snd_irq_out'], 2_000_000):
            raise SystemExit('the sound never ended its tick')
        t = c.ticks() - t0
        low = c.sp_min()
        self.sp_low, self.depth = min(self.sp_low, low), max(self.depth, sp - low)
        m = self.model
        if m is not None:
            ld = c.read_ram(self.sym['snd_loaded'], 1)[0]
            if ld != self.loaded:       # (a song read into the slot: the model's bytes too)
                self.loaded = ld
                m.m[SND_SLOT:0x8000] = self.bank()[SND_SLOT - 0x4000:]
        if pc == self.at_quiet:
            self.quiet_cost.append(t)
            if m is not None:
                m.quiet()
        else:
            self.cost.append((t, self.what))
            if m is not None:
                m.tick(a, d == 1)
        self.calls += 1
        if m is not None:
            got = c.psg_regs()[:11]
            want = list(m.ay)
            want[1], want[3], want[5] = (x & 15 for x in want[1:6:2])
            if got != want:
                self.bad += 1
                if self.shown < 8:
                    self.shown += 1
                    print(f'{self.what}: call {self.calls} ({"quiet" if pc == self.at_quiet else f"${a:02X} d {d}"}): '
                          f'the AY {got}, the model {want}')
        return 'quiet' if pc == self.at_quiet else 'tick'

    def poke(self, at, data):
        """Bytes into C6 (at: its address there) and the model's the same."""
        ctypes.memmove(self.c6 + at - 0x4000, data, len(data))
        self.model.m[at:at + len(data)] = data

    def send(self, cmd):
        """The command given till the driver takes it (a big song read first:
        quiet meanwhile)."""
        for _ in range(600):
            self.call(cmd)
            if self.c.read_ram(native(0xC000), 1)[0] == 0:
                return
            cmd = None
        raise SystemExit(f'${cmd:02X} never taken')

    # (sound_cases.py's player)
    def slot_song(self, data):
        """A song into the slot as $81's, taken at once (no other read over it)."""
        for v in ('snd_want', 'snd_loaded'):
            self.c.write_ram(self.sym[v], b'\x00')
        ctypes.memmove(self.c6 + SND_SLOT - 0x4000, data, len(data))
        self.model.m[SND_SLOT:SND_SLOT + len(data)] = data
        self.loaded = 0

    def head(self, cmd):
        return self.model.cmds[cmd]

    def regs(self):
        return self.c.psg_regs()[:11]

    @property
    def events(self):
        return self.model.events

    def power(self):
        """The slots as at power-on (sound.bin's), the model's new."""
        self.poke(self.ssym['snd_slots'], self.power_image)
        self.sync()

    def period(self, i):
        return self.model.period(i)

    @property
    def conv(self):
        return self.model.conv


def sweep(L, ours, effects, lose=None, start=None):
    """The driver's own worst, not one recording's: each race song
    ($81-$83) from one fixed state of the driver (start, L.fresh: main's, kept
    once after its first reset; the driver's reset leaves ay_old, ay_new and
    the slots' other fields, so that what played before would move the
    figure), a reset and the song sent; then at each of its ticks (its length
    and loop and 120 more) the driver's state kept (L.keep: C6's 16 KB, the
    game's $C000, snd_reset, snd_loaded and snd_want), each effect sent in
    that tick and its cost taken, the state put back after each, then the
    song's own tick (no command). Then the pairs: at the crash's PAIR_TOP
    costliest starts the crash d ticks after another effect (PAIR_FIRSTS, d in
    PAIR_DS), each from the state the sweep kept d ticks before, put back
    after. The model off (the cost alone: R0-R10 are the other runs'), the
    ticks not the mean's. -> ({(effect, song): (NOPs, its tick)}, the ticks
    swept, the starts past lose NOPs, the pairs' worst (NOPs, song, its tick,
    the first effect, d), the pairs tried)."""
    start = start or L.fresh
    assert start is not None, 'sweep(): no fixed state to start from (L.fresh)'
    model, L.model = L.model, None
    n0, worst, swept, past = len(L.cost), {}, 0, 0
    crash, kept = [], {}                    # (the crash's starts; the states the pairs start from)
    for song in music.SLOT_CMDS:
        total, loop = music.length(ours[song])
        n = (total + (loop or 0)) * ours[song].tempo + 120
        L.what = f'the sweep over ${song:02X}'
        L.back(start)
        L.send(0xFF)
        L.send(song)
        states, mine = [], []
        for k in range(n):
            st = L.keep()
            states.append(st)
            for e in effects:
                m = len(L.cost)
                L.call(e)
                if len(L.cost) > m:
                    t = L.cost[m][0] / 4
                    past += lose is not None and t > lose
                    if t > worst.get((e, song), (0, 0))[0]:
                        worst[(e, song)] = (t, k)
                    if e == 0x8A:
                        mine.append((t, song, k))
                L.back(st)
            L.call(0)
        swept += n
        mine = sorted(mine, reverse=True)[:PAIR_TOP]    # (the song's: the sweep's PAIR_TOP among them)
        crash += mine
        for _, _, k in mine:
            for d in PAIR_DS:
                if k - d >= 0:
                    kept[(song, k - d)] = states[k - d]
        del states
    pair, tried = None, 0
    if 0x8A in effects:
        for _, song, k in sorted(crash, reverse=True)[:PAIR_TOP]:
            L.what = f'the sweep\'s pairs over ${song:02X}'
            for e1 in PAIR_FIRSTS:
                for d in PAIR_DS:
                    if k - d < 0:
                        continue
                    L.back(kept[(song, k - d)])
                    L.call(e1)
                    for _ in range(d - 1):
                        L.call(0)
                    m = len(L.cost)
                    L.call(0x8A)
                    if len(L.cost) > m:
                        t = L.cost[m][0] / 4
                        tried += 1
                        past += lose is not None and t > lose
                        if pair is None or t > pair[0]:
                            pair = (t, song, k, e1, d)
    del L.cost[n0:]
    L.model = model
    return worst, swept, past, pair, tried


def bytes_check(built, ssym, c6, songs):
    """The driver's data and the slot's songs the back end's, placed where
    they are: -> what's wrong."""
    bad = []
    res = built.resident()
    lab0 = next(x for k, x in res.items if k == 'label')
    at = ssym[lab0.lower()]
    data, labels = music.to_bytes(res, at)
    if c6[at - 0x4000:at - 0x4000 + len(data)] != data:
        bad.append(f'the resident data at &{at:04X} not the back end\'s')
    per = built.tables.periods
    a = ssym['snd_periods'] - 0x4000
    if [c6[a + 2 * i] | c6[a + 2 * i + 1] << 8 for i in range(len(per))] != per:
        bad.append('the period table not the table set\'s')
    a = ssym['snd_cmds'] - 0x4000
    for k in range(16):
        cmd = 0x81 + k
        want = SND_SLOT if cmd in music.SLOT_CMDS or cmd in music.TITLE_OF.values() else \
            labels.get(f'AY{cmd:02X}_HEAD', 0)
        if c6[a + 2 * k] | c6[a + 2 * k + 1] << 8 != want:
            bad.append(f'${cmd:02X}\'s header not at &{want:04X}')
    for cmd, path in songs.items():
        want = music.to_bytes(built.out[cmd], SND_SLOT)[0]
        if open(path, 'rb').read() != want:
            bad.append(f'{os.path.basename(path)} not the back end\'s ${cmd:02X}')
    return bad


def main(dsk, core_sym, sound_sym, ticks=600, *rest):
    ticks = int(ticks)
    quick = '--quick' in rest or '--fast' in rest
    fast = '--fast' in rest                     # (sound_mutants.py's: a few, short, the first wrong ends it)
    files = dict(a[7:].split('=', 1) for a in rest if a.startswith('--song='))
    fx_path = files.pop('fx', None)
    files = {int(n, 16): p for n, p in files.items()}
    try:
        ours = {n: music.parse(p) for n, p in files.items()}
        fx = music.parse_effects(fx_path) if fx_path else {}
        built = music.AyBuilt(ours, fx)
    except music.SongError as e:
        raise SystemExit(f'sound_test.py: {e}') from None
    if set(ours) != {0x81, 0x82, 0x83, 0x84} or set(fx) != set(music.EFFECTS):
        raise SystemExit('sound_test.py: our own driver plays our own songs and effects: --song=81=... '
                         '84=..., --song=fx=...')
    cmds = [int(x, 16) for x in rest if not x.startswith('--')] or \
        ([0x84, 0x81, 0x8F, 0x8C, 0x85, 0x87, 0x89, 0x8A] if fast else
         sorted(ours) + sorted(music.TITLE_OF.values()) + sorted(fx))
    ssym = symbols(sound_sym)
    nb = os.path.dirname(sound_sym)
    f = Flow(dsk, core_sym)
    image = open(os.path.join(nb, 'sound.bin'), 'rb').read()     # (the driver's state at power-on)
    L = Lockstep(f, ssym, image[ssym['snd_slots'] - ssym['snd_tick']:ssym['snd_end'] - ssym['snd_tick']])
    c6 = L.bank()
    bad = bytes_check(built, ssym, c6, {c: os.path.join(nb, f'song_{c:02x}.bin') for c in music.SLOT_CMDS})
    for b in bad:
        print('the bytes: ' + b)
    print(f'the bytes: C6\'s data (&{ssym["snd_periods"]:04X}-&{ssym["snd_slots"]:04X}) and the slot\'s '
          f'three songs the back end\'s' + (' -- NOT' if bad else ''))
    f.c.profile_banked()
    for _ in range(300):                        # (the title)
        f.next()
    f.c.write_ram(f.sym['logic_on'], b'\x00')   # (then the game stopped: its own sounds none)
    L.what = 'the reset'
    L.send(0xFF)
    L.fresh = L.keep()                          # (the sweep's start, whatever runs before it)
    L.sync()
    built.place(ssym[next(x for k, x in built.resident().items if k == 'label').lower()], SND_SLOT)
    for cmd in cmds:
        L.what = f'${cmd:02X}'
        song = ours.get(cmd) or fx.get(cmd)
        n = ticks
        if song is not None:
            total, loop = music.length(song)
            n = max(n, (total + (loop or 0)) * song.tempo + 120 + (300 if cmd in music.SLOT_CMDS else 0))
        if cmd in music.TITLE_OF.values():
            n = 1000
        if quick:
            n = min(n, 400 if not fast or cmd != 0x81 else 520)
        L.send(cmd)                             # (a big song read)
        L.send(0xFF)
        L.call(0)
        L.call(0)
        b0 = L.bad
        L.model.events.clear()
        start = L.model.now
        got = []
        L.send(cmd)
        got.append(ay_model.heard(L.c.psg_regs()[:11]))
        for _ in range(n - 1):
            L.call(0)
            got.append(ay_model.heard(L.c.psg_regs()[:11]))
        msg = []
        if song is not None and not quick:     # (the model's reads: the file's notes)
            first = next((t for t, k, *_ in L.model.events if k in music.slots_of(song).values()), None)
            errs = music.ay_score_check(song, built, cmd, L.model, first) if first is not None else ['no note']
            if errs:
                msg.append(f'not the file\'s: {errs[0]}')
        print(f'{L.what}: {n} ticks the model\'s, R0-R10 ({L.bad - b0} calls differ)'
              + ('; ' + '; '.join(msg) if msg else (', the notes the file\'s' if song is not None and not quick
                                                     else '')))
        if msg:
            L.bad += 1
        if fast and L.bad:
            raise SystemExit(f'sound_test.py: {L.what} differs')
    # the montage, as the game plays the effects over the race's song
    L.what = 'the montage'
    script = []

    class Rec:
        def __init__(self, d):
            self.d = d

        def tick(self, cmd=0, reset=False):
            script.append(cmd)
            self.d.tick(cmd, reset)

        def __getattr__(self, k):
            return getattr(self.d, k)
    music.montage(type('B', (), {'model': lambda self: Rec(built.model())})())
    b0, n0 = L.bad, len(L.cost)
    L.send(0xFF)                                # (from a reset, its song read first if it isn't
    L.send(script[3])                           # in the slot)
    playing = None
    for k, x in enumerate(script[4:]):
        L.call(x)
        if k == music.COUNTDOWN_TICKS + 30:     # (the countdown over: its song's channels on, as
            flags = [L.bank()[ssym['snd_slots'] - 0x4000 + j * S_SIZE + S_FLAGS] & 0xC0 for j in range(4)]
            playing = any(s.on and not s.paused for s in L.model.s[:4]) and \
                flags == [0x80 if s.on and not s.paused else s.on * 0x80 | s.paused * 0x40 for s in L.model.s[:4]]
        if fast and L.bad:                      # the model has them: not all four, a song may
            raise SystemExit('sound_test.py: the montage differs')     # leave out B or C)
    if not playing:
        L.bad += 1
    montage = max(t for t, _ in L.cost[n0:]) / 4
    most = MONTAGE_MAX.get(os.path.basename(fx_path))
    print(f'the montage: {len(script) - 4} ticks the model\'s, R0-R10 ({L.bad - b0} calls differ)'
          + ('' if playing else ' -- the race\'s song NOT on after its countdown')
          + f'; its worst tick {montage:.0f} NOPs' + (f' (at most {most})' if most else ''))
    # an effect that gives the noise back over one that took it, over a song
    # with drums (the second in the first's last slot: the first's N given
    # back by the second only)
    for one, two, gap in ((0x89, 0x87, 10), (0x8A, 0x87, 2)):
        L.what = f'${one:02X} then ${two:02X} over $8F'
        b0 = L.bad
        L.send(0x8F)
        for t in range(400):
            L.call({150: one, 150 + gap: two}.get(t, 0))
        print(f'{L.what}: 400 ticks the model\'s, R0-R10 ({L.bad - b0} calls differ)')
        if fast and L.bad:
            raise SystemExit(f'sound_test.py: {L.what} differs')
    # the game's own commands
    if fast:
        pass
    elif os.path.exists(CMDS):
        for flow, rec in json.load(open(CMDS)).items():
            L.what = f'the game\'s {flow}'
            ev = {i: (cmd, reset) for i, kind, cmd, reset in rec['events'] if kind == 't'}
            b0 = L.bad
            n = rec['ticks'] if not quick else 3000
            for i in range(n):
                cmd, reset = ev.get(i, (0, 0))
                if cmd and cmd in music.SLOT_CMDS + tuple(music.TITLE_OF.values()):
                    if reset:
                        L.call(None, 1)
                    L.send(cmd)
                else:
                    L.call(cmd, reset)
            print(f'{L.what}: {n} ticks, R0-R10 the model\'s ({L.bad - b0} calls differ)')
    else:
        L.bad += 1
        print(f'no {CMDS} (sound_equiv.py record)')
    # every path: hand-made songs in the slot, effects over $8D's and $87's
    # (tools/native/sound_cases.py)
    for name, data, n, sends in sound_cases.hand_songs([L.period(i) for i in range(73)]):
        L.what = f'by hand: {name}'
        b0 = L.bad
        sound_cases.hand_song(L, data, n, sends)
        print(f'{L.what}: {n} ticks, R0-R10 the model\'s ({L.bad - b0} calls differ)')
        if fast and L.bad:
            raise SystemExit(f'sound_test.py: {L.what} differs')
    L.what = 'by hand: an effect'
    b0 = L.bad
    reads, there = sound_cases.hand_effect(L)
    if not there:
        L.bad += 1
        print(f'{L.what}: its data not in C6')
    if min(reads) < 2:
        L.bad += 1
        print(f'{L.what}: its channels read {reads} notes, not 2 at least each')
    print(f'{L.what}: R0-R10 the model\'s ({L.bad - b0} calls differ; its channels {reads} notes)')
    if fast and L.bad:
        raise SystemExit(f'sound_test.py: {L.what} differs')
    L.what = 'by hand: an effect\'s length alone first'
    b0 = L.bad
    for x in sound_cases.hand_rest(L):
        L.bad += 1
        print(f'{L.what}: {x}')
    print(f'{L.what}: the slot\'s last again (a rest, a note, after a reset and at power-on a rest), R0-R10 the model\'s '
          f'({L.bad - b0} calls differ)')
    if fast and L.bad:
        raise SystemExit(f'sound_test.py: {L.what} differs')
    L.what = 'by hand: the noise following tone C at AY periods 30-33'
    b0 = L.bad
    for x in sound_cases.hand_follow(L):
        L.bad += 1
        print(f'{L.what}: {x}')
    print(f'{L.what}: R6 31 at most, R0-R10 the model\'s ({L.bad - b0} calls differ)')
    if fast and L.bad:
        raise SystemExit(f'sound_test.py: {L.what} differs')
    # the front end's former limits (sound_cases.py's race song and set):
    # the song in the slot as $81, the set's data after it, the commands'
    # table pointing there; the song from its countdown (the set's), each
    # effect alone from a reset and over the song
    song, lfx = sound_cases.limits()
    lb = music.AyBuilt({0x81: song}, lfx)
    at = ssym['snd_cmds']
    was, cmds_was = bytes(L.bank()[at - 0x4000:at - 0x4000 + 32]), dict(L.model.cmds)
    base = SND_SLOT + lb.size(0x81) + 16
    lb.place(base, SND_SLOT)
    data, labels = music.to_bytes(lb.resident(), base)
    assert base + len(data) <= SND_SLOT + SND_SLOT_SIZE, len(data)
    L.call(0, 1)
    L.slot_song(music.to_bytes(lb.out[0x81], SND_SLOT)[0])
    L.poke(base, data)
    table = bytearray(was)
    for c in lfx:
        h = labels[f'AY{c:02X}_HEAD']
        table[2 * (c - 0x81):2 * (c - 0x81) + 2] = bytes((h & 0xFF, h >> 8))
        L.model.cmds[c] = h
    L.poke(at, bytes(table))
    b0 = L.bad
    for cmd in [0x81] + sorted(lfx):
        L.what = f'limits: ${cmd:02X}'
        x = song if cmd == 0x81 else lfx[cmd]
        total, loop = music.length(x)
        n = (total + (loop or 0)) * x.tempo + 120 + (music.COUNTDOWN_TICKS + 1 if cmd == 0x81 else 0)
        n = min(n, 200 if fast and cmd != 0x81 else 400) if quick else max(n, 600)
        b1 = L.bad
        L.call(0, 1)
        L.model.events.clear()
        L.send(cmd)
        for _ in range(n - 1):
            L.call(0)
        msg = ''
        if not quick:                           # (the model's reads: the file's notes)
            first = next((t for t, k, *_ in L.model.events if k in music.slots_of(x).values()), None)
            errs = music.ay_score_check(x, lb, cmd, L.model, first) if first is not None else ['no note']
            if errs:
                L.bad += 1
                msg = f'; not the file\'s: {errs[0]}'
        if cmd != 0x81 and not fast:            # (over the song, past its countdown)
            L.call(0, 1)
            L.send(0x81)
            for t in range(300 + min(n, 400)):
                L.call(cmd if t == 300 else 0)
        print(f'{L.what}: {n} ticks alone' + (f', {300 + min(n, 400)} over $81' if cmd != 0x81 and not fast else '') +
              f', R0-R10 the model\'s ({L.bad - b1} calls differ){msg}' +
              (', the notes the file\'s' if not quick and not msg else ''))
        if fast and L.bad:
            raise SystemExit(f'sound_test.py: {L.what} differs')
    L.poke(at, was)
    L.model.cmds = cmds_was
    print(f'the front end\'s former limits: R0-R10 the model\'s ({L.bad - b0} calls differ)')
    # random sets (sound_equiv.py's), each after song 1 in the slot, the
    # commands' table pointing there: each effect alone from a reset, then
    # all over $8F 40 ticks apart
    if not quick:
        import sound_equiv
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            sets, _ = sound_equiv.fuzz_sets(FUZZ_SETS, tmp)
        sets = sets[:FUZZ_RUN]
        at = ssym['snd_cmds']
        was, cmds_was = bytes(L.bank()[at - 0x4000:at - 0x4000 + 32]), dict(L.model.cmds)
        base = SND_SLOT + built.size(0x82) + 16
        b0, n0 = L.bad, len(L.cost)
        L.send(0x8F)
        for seed, sfx in sets:
            L.what = f'fuzz set {seed}'
            data, labels = music.to_bytes(music.AyBuilt({}, sfx).resident(), base)
            assert base + len(data) <= SND_SLOT + SND_SLOT_SIZE, (seed, len(data))
            L.poke(base, data)
            table = bytearray(was)
            for c in sfx:
                h = labels[f'AY{c:02X}_HEAD']
                table[2 * (c - 0x81):2 * (c - 0x81) + 2] = bytes((h & 0xFF, h >> 8))
                L.model.cmds[c] = h
            L.poke(at, bytes(table))
            for c in sorted(sfx):
                total, loop = music.length(sfx[c])
                L.call(0, 1)
                L.call(c)
                for _ in range(min(250, (total + (loop or 0)) * sfx[c].tempo + 30)):
                    L.call(0)
            L.call(0, 1)
            L.send(0x8F)
            for t in range(40 * len(sfx) + 60):
                L.call(sorted(sfx)[t // 40] if t % 40 == 0 and t // 40 < len(sfx) else 0)
        L.poke(at, was)
        L.model.cmds = cmds_was
        print(f'random sets: {len(sets)}, {len(L.cost) - n0} ticks, R0-R10 the model\'s ({L.bad - b0} calls differ)')
    # the driver's worst start of an effect over a race song (the sweep, its
    # pairs), held to BUDGET_MAX with the game's data
    sweep_max = 0
    if not fast:
        effects = SWEEP_QUICK
        sw, swept, past, pair, tried = sweep(L, ours, effects, LOSE_ONE)
        one, (e, song) = max((v[0], k) for k, v in sw.items())
        sweep_max = max(one, pair[0] if pair else 0)
        by = {x: max((v + (s,) for (y, s), v in sw.items() if y == x)) for x in effects}
        print(f'the sweep: {len(effects)} effects each started at every tick of the race\'s songs '
              f'($81-$83, {swept} ticks), at most {one:.0f} NOPs (${e:02X} over ${song:02X}, its tick '
              f'{sw[(e, song)][1]}); each effect\'s worst: '
              + ', '.join(f'${x:02X} {t:.0f} (${s:02X} at {k})' for x, (t, k, s) in sorted(by.items()))
              + f'; the crash after another effect ({", ".join(f"${x:02X}" for x in PAIR_FIRSTS)}, '
              f'{PAIR_DS[0]}-{PAIR_DS[-1]} ticks before, at its {PAIR_TOP} costliest starts: {tried} pairs) at most '
              + (f'{pair[0]:.0f} NOPs (${pair[3]:02X} {pair[4]} ticks before, over ${pair[1]:02X} at its tick '
                 f'{pair[2]})' if pair else 'none')
              + f'; past {LOSE_ONE} NOPs (one 300 Hz interrupt lost) {past} of {len(effects) * swept + tried} starts')
    # the cost, the stack, the coverage
    tk, _ = f.c.profile_take()
    costs = [t for t, _ in L.cost]
    worst = max(L.cost)
    game = max((x for x in L.cost if not x[1].startswith(('by hand', 'limits', 'fuzz set'))), default=(0, '-'))
    mean = sum(costs) / len(costs) / 4
    print(f'the driver: {len(costs)} ticks, {mean:.0f} NOPs a tick on average, '
          f'{worst[0] / 4:.0f} at most ({worst[1]}), on the game\'s data {game[0] / 4:.0f} ({game[1]}); '
          f'quiet {max(L.quiet_cost, default=0) / 4:.0f} at most; '
          f'the stack {L.depth} bytes under snd_irq\'s call at most (sp &{L.sp_low:04X})')
    over = [f'{what} {x:.0f} (at most {most})' for what, x, most in (
        ('NOPs a tick on average', mean, BUDGET_MEAN), ('NOPs a tick on the game\'s data', game[0] / 4, BUDGET_MAX),
        ('NOPs of an effect\'s start over a race song (the sweep)', sweep_max, BUDGET_MAX),
        ('quiet\'s NOPs', max(L.quiet_cost, default=0) / 4, BUDGET_MAX), ('the stack\'s bytes', L.depth, BUDGET_STACK),
        ('the montage\'s worst tick\'s NOPs', montage, most or montage))
        if x > most]
    print(f'the budgets: {"over: " + ", ".join(over) if over else "kept"} (a tick {BUDGET_MEAN} NOPs on average, '
          f'{BUDGET_MAX} at most, the sweep\'s worst {sweep_max:.0f}; the montage\'s worst tick {montage:.0f}, '
          + (f'at most {most}' if most else 'no budget for this set') +
          f'; the stack {BUDGET_STACK} bytes)')
    code_end = ssym['snd_periods']
    data = ((ssym['read_cmds'], ssym['read_vol']), (ssym['env_held'], ssym['env_held'] + 1))
    mem = bytearray(0x10000)
    mem[0x4000:0x8000] = L.bank()
    pc, missed = ssym['snd_tick'], []
    while pc < code_end:
        x = next((b for a, b in data if a <= pc < b), None)
        if x:                                   # (its tables)
            pc = x
            continue
        ins = z80.decode(mem, pc)
        if not tk[3 * 0x10000 + pc] and pc not in DEAD:
            missed.append(pc)
        pc += ins.length
    names = sorted((v, k) for k, v in ssym.items() if ssym['snd_tick'] <= v < code_end)
    where = []
    for a in missed:
        lab = max((x for x in names if x[0] <= a), default=(a, '?'))
        where.append(f'&{a:04X} ({lab[1]}+{a - lab[0]})')
    if fast:
        missed = []
    print(f'coverage: {"every instruction of the driver run" if not missed else f"{len(missed)} instructions never run: " + ", ".join(where[:20])}')
    if L.bad or bad or missed or over:
        raise SystemExit(f'sound_test.py: {L.bad} differ' + (', the bytes' if bad else '')
                         + (f', {len(missed)} instructions never run' if missed else '')
                         + (', over its budgets' if over else ''))


if __name__ == '__main__':
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
