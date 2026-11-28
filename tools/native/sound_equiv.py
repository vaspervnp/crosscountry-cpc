#!/usr/bin/env python3
"""What our own sound plays, held to its golden data
(tools/native/ay_model.py, music.py; the data
data/sound_golden.json): our songs and effects compiled with our table
set, played on the model of our driver, the AY's registers R0-R10 after
every tick, from a reset, digested a group of runs at a time (what's
heard too: per channel its level, its tone's period, its noise's) and
against the digests the golden data keeps:

  tables       the table set itself: the period table, the noise notes'
               periods, every envelope and vibrato of instruments.inc a
               tick at a time (those no song plays too)
  alone        the four songs for their length, a loop and 120 ticks more
               (the race's from the countdown), $8E-$90 1,000 ticks,
               demo.song as $84 and as $81; every effect of the three sets
               for its length, 600 ticks at least ($8C's loop twice)
  together     the montage (music.py montage) with each set; each effect
               over each race song from 10 places in it; every ordered pair
               of effects 1-20 ticks apart over a race song; quiet ticks and
               resets in the middle of a song
  the game     what the native's interrupt gave its driver over the attract,
               timeup and goal flows (data/sound_cmds.json: each tick's
               command, reset, or quiet; `record` makes it, from their
               input scripts, flow_script.py's .script, the reference's:
               the autopilot's)
  fuzzing      60 random songs (fz_song's generator) and 60
               random sets (within the front end's former limits: the
               golden data's inputs), those our back end takes: each alone, the
               sets' effects over a race song and in pairs; the generator's
               texts and choices digested apart (inputs: a change in
               Python's random module told from one in the sound)
  by hand      tools/native/sound_cases.py's songs written as bytes and its
               effects written over the game's (every path of the driver,
               what the compiler never writes too; the noise following
               tone C at AY periods 30-33)
  limits       sound_cases.py's race song and set through the front end's
               former limits (slides past 255 fine periods, sliding
               channels transposed, n8 n17 n26, envelopes in a channel):
               the song from its countdown, each effect alone and over it

The golden data is the model's, with our table set; the emulator against
the model is sound_test.py's. Besides the
digests: the files' notes on the model (music.py ay_score_check), the
fuzzed sets' and the limits' ends (music.py ay_check_effects), the
hand-made effects' reads and R6.

A group differing: its items (a command, a pair, a seed...) that differ,
from which tick (a block of 2,048 ticks), and whether what's heard is the
same (only registers no one hears: a period under silence, the noise's
with no noise on); a random group whose inputs differ says so (its runs
not compared); the tables, a group gone or new, each named. --bless
writes the golden data again from what plays now, printing what changed:
only for a change meant to be heard (and heard), or to registers not
heard.

--fast (sound_mutants.py's): the tables, the songs alone, arcade.sfx's
effects alone, each set's montage, a few pairs, the quiet ticks and
resets, 10 random songs, the hand-made cases, the limits; the first
difference ends it.

Usage: sound_equiv.py [--fast]
       sound_equiv.py --bless
       sound_equiv.py record crosscountry.dsk core.sym flow_attract.script ... OUT.json
"""
import hashlib
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import music  # noqa: E402
import ay_model  # noqa: E402
import sound_cases  # noqa: E402

MUSIC = os.path.join(HERE, 'music')
SONGS = {0x81: 'open_road.song', 0x82: 'sunday_drive.song', 0x83: 'dream_miles.song',
         0x84: 'long_shadows.song'}
SETS = ('arcade.sfx', 'rally.sfx', 'chiptune.sfx')
CMDS = os.path.join(REPO, 'data', 'sound_cmds.json')
GOLDEN = os.path.join(REPO, 'data', 'sound_golden.json')
FX = sorted(music.EFFECTS)
FUZZ = 60                   # random songs and sets (seeds 0-59, 10,000-10,059)
BLOCK = 2048                # ticks an item's digest a block
FAST_PAIRS = ((0x87, 0x87, 5), (0x85, 0x89, 16), (0x89, 0x85, 3), (0x86, 0x8D, 30), (0x8A, 0x8A, 12),
              (0x89, 0x87, 10), (0x8A, 0x87, 2), (0x8A, 0x8C, 8))


# --- the model ------------------------------------------------------------------------------
_BUILT = {}


def built_of(songs, fx):
    """The songs and effects compiled (our back end, our table set), once."""
    key = (tuple(sorted((c, id(s)) for c, s in songs.items())), id(fx))
    if key not in _BUILT:
        _BUILT[key] = music.AyBuilt(songs, fx)
    return _BUILT[key]


def play(built, cmd, n):
    """music.py play's (the command from a reset, 60 ticks a second)."""
    return music.play(built, cmd, n, 60)


class Player:
    """The model of our driver from a reset (sound_cases.py's player): the
    AY's registers after each call kept (out)."""
    def __init__(self, built):
        self.built = built
        self.d = built.model()
        for x in (0xFF, 0, 0):
            self.d.tick(x)
        self.out = []
        self.events = self.d.events
        self.conv = self.d.conv

    def call(self, cmd=0, reset=None):
        self.d.tick(cmd or 0, bool(reset))
        self.out.append(bytes(self.d.ay))

    send = call

    def quiet(self):
        self.d.quiet()
        self.out.append(bytes(self.d.ay))

    def poke(self, at, data):
        self.d.m[at:at + len(data)] = data

    def slot_song(self, data):
        self.poke(sound_cases.SND_SLOT, data)
        self.d.cmds[0x81] = sound_cases.SND_SLOT

    def bank(self):
        return bytes(self.d.m[0x4000:0x8000])

    def head(self, cmd):
        return self.d.cmds[cmd]

    def regs(self):
        return list(self.d.ay)

    def power(self):
        self.d.s = [ay_model.Slot() for _ in range(ay_model.SLOTS)]

    def period(self, i):
        return self.d.period(i)


def run(built, script):
    """A script (per tick: (command, reset), or 'q' quiet; or a function of a
    Player) on the model from a reset -> (the AY's registers after each
    tick, the Player)."""
    p = Player(built)
    if callable(script):
        script(p)
        return p.out, p
    for step in script:
        if step == 'q':
            p.quiet()
        else:
            p.call(*step)
    return p.out, p


def ticks(*parts):
    """A script: (command at its first tick, then plain ticks: n), ..."""
    out = []
    for cmd, n in parts:
        out += [(cmd, False)] + [(0, False)] * (n - 1)
    return out


def song_len(song, extra=120):
    total, loop = music.length(song)
    return (total + (loop or 0)) * song.tempo + extra


# --- what plays: the groups of runs -----------------------------------------------------------------
class Checks:
    """The checks besides the digests (the files' notes on the model...)."""
    fast = False

    def __init__(self):
        self.bad = []

    def say(self, what, msg):
        self.bad.append(f'{what}: {msg}')
        print(f'  WRONG: {what}: {msg}', flush=True)
        if self.fast:
            raise SystemExit(f'sound_equiv.py: {what}: {msg}')


def montage_script(built):
    """music.py montage's ticks (its frames: the 48 Hz schedule's repeats the
    same) as a script."""
    script = []

    class Rec:
        def __init__(self, d):
            self.d = d

        def tick(self, cmd=0, reset=False):
            script.append((cmd, reset))
            self.d.tick(cmd, reset)

        def __getattr__(self, k):
            return getattr(self.d, k)
    music.montage(type('B', (), {'model': lambda self: Rec(built.model())})())
    return script[3:]


def game_scripts():
    """The native's own commands (data/sound_cmds.json) -> [(flow, script)]."""
    if not os.path.exists(CMDS):
        raise SystemExit(f'sound_equiv.py: no {CMDS} (sound_equiv.py record)')
    out = []
    for flow, rec in json.load(open(CMDS)).items():
        script = [(0, False)] * rec['ticks']
        for i, kind, cmd, reset in rec['events']:
            script[i] = 'q' if kind == 'q' else (cmd, bool(reset))
        out.append((f'the game\'s {flow} ({rec["ticks"]} ticks, {len(rec["events"])} commands, resets, quiet)',
                    script))
    return out


def song_checks(built, songs, checks):
    """Each song on the model as its file says (from its command)."""
    for cmd, song in sorted(songs.items()):
        n = song_len(song) + (music.COUNTDOWN_TICKS + 1 if cmd in music.SLOT_CMDS else 0)
        _, drv, first, _ = play(built, cmd, n)
        errs = music.ay_score_check(song, built, cmd, drv, first) if first is not None else ['no note']
        if errs:
            checks.say(f'${cmd:02X} {song.title or os.path.basename(song.path)}', errs[0])


def effect_checks(built, fx, checks):
    """Each effect of a set on the model as its file says (from its command)."""
    for cmd in sorted(fx):
        song = fx[cmd]
        total, loop = music.length(song)
        n = max(600, (total + 2 * (loop or 0)) * song.tempo + 120)
        _, drv, first, _ = play(built, cmd, n)
        errs = music.ay_score_check(song, built, cmd, drv, first) if first is not None else ['no note']
        if errs:
            checks.say(f'${cmd:02X} ({os.path.basename(song.path)})', errs[0])


def groups(fast, checks):
    """What plays, group by group: [(group, built, [(item, [script...])])]
    (--fast: its groups only); the checks besides the digests made on the
    way."""
    songs = {c: music.parse(os.path.join(MUSIC, p)) for c, p in SONGS.items()}
    sets = {name: music.parse_effects(os.path.join(MUSIC, name)) for name in SETS}
    demo = music.parse(os.path.join(MUSIC, 'demo.song'))
    arcade = built_of(songs, sets[SETS[0]])
    out = []
    items = []
    for cmd, song in sorted(songs.items()):
        n = song_len(song) + (music.COUNTDOWN_TICKS + 1 if cmd in music.SLOT_CMDS else 0)
        items.append((f'${cmd:02X} {song.title}', [ticks((cmd, n))]))
        if cmd in music.TITLE_OF:
            items.append((f'${music.TITLE_OF[cmd]:02X}', [ticks((music.TITLE_OF[cmd], 1000))]))
    out.append(('the songs alone', arcade, items))
    song_checks(arcade, songs, checks)
    for cmd in (0x84, 0x81):                    # (a race song: its countdown arcade's)
        b = built_of({cmd: demo}, sets[SETS[0]] if cmd == 0x81 else None)
        n = song_len(demo) + (music.COUNTDOWN_TICKS + 1 if cmd in music.SLOT_CMDS else 0)
        out.append((f'demo.song as ${cmd:02X}', b, [(f'${cmd:02X} {demo.title}', [ticks((cmd, n))])]))
        song_checks(b, {cmd: demo}, checks)
    for name, fx in sets.items():
        if fast and name != SETS[0]:
            continue
        b = built_of(songs, fx)
        items = []
        for cmd in sorted(fx):
            total, loop = music.length(fx[cmd])
            n = max(600, (total + 2 * (loop or 0)) * fx[cmd].tempo + 120)
            items.append((f'${cmd:02X} {fx[cmd].name or music.EFFECTS[cmd][0]}', [ticks((cmd, n))]))
        out.append((f'{name}: its effects alone', b, items))
        effect_checks(b, fx, checks)
    for name, fx in sets.items():
        b = built_of(songs, fx)
        out.append((f'{name}: the montage', b, [('the montage', [montage_script(b)])]))
        if fast:
            continue
        items = []
        for song in sorted(music.TITLE_OF.values()):
            for cmd in FX:
                n = 400 if cmd != 0x8C else 300
                items.append((f'${cmd:02X} over ${song:02X}', [ticks((song, at), (cmd, n))
                                                                for at in range(30, 3000, 300)]))
        out.append((f'{name}: each effect over each race song from 10 places', b, items))
        items = []
        for a in FX:
            for c in FX:
                items.append((f'${a:02X} then ${c:02X}', [ticks((0x8F, 200), (a, gap), (c, 300))
                                                         for gap in range(1, 21)]))
        out.append((f'{name}: every pair of effects 1-20 ticks apart over $8F', b, items))
    out.append(('a few pairs of effects over $8F (arcade.sfx)', arcade,
                [(f'${a:02X} then ${c:02X} {gap} ticks after', [ticks((0x8F, 200), (a, gap), (c, 300))])
                 for a, c, gap in FAST_PAIRS]))
    items = []
    for song in (0x8E, 0x82, 0x84):
        script = ticks((song, 400)) + ['q'] * 37 + ticks((0, 300), (0x87, 7))
        script += [(0, True)] + ['q'] * 5 + ticks((song, 200)) + [(0x85, True)] + ticks((0, 150))
        script += [(0x89, False)] + ['q'] * 11 + ticks((0, 100), (0xFF, 20), (song, 300))
        items.append((f'in ${song:02X}', [script]))
    out.append(('quiet ticks and resets in a song', arcade, items))
    if not fast:
        out.append(('the game (arcade.sfx)', arcade, [(what, [s]) for what, s in game_scripts()]))
    out += fuzz_groups(fast, checks)
    out.append(('by hand', arcade, hand_items(arcade, checks)))

    def follow(q):
        for x in sound_cases.hand_follow(q):
            checks.say('by hand: the noise following tone C', x)
    out.append(('by hand: the noise following tone C at AY periods 30-33', arcade,
                [('its noise notes and glides at fine periods 52-61 over $8F', [follow])]))
    out.append(limits_group(checks))
    return out


def hand_items(built, checks):
    """sound_cases.py's (the build's period table: the model's)."""
    p = Player(built)
    items = [(name, [lambda q, d=data, n=n, s=sends: sound_cases.hand_song(q, d, n, s)])
             for name, data, n, sends in sound_cases.hand_songs([p.period(i) for i in range(73)])]

    def effect(q):
        reads, there = sound_cases.hand_effect(q)
        if min(reads) < 2 or not there:
            checks.say('by hand: an effect', f'its channels read {reads} notes (2 at least each), '
                                             f'its data {"" if there else "not "}in place')

    def rest(q):
        for x in sound_cases.hand_rest(q):
            checks.say('by hand: an effect\'s length alone first', x)
    return items + [('an effect: the noise following C, a repeat sent again', [effect]),
                    ('an effect\'s length alone first', [rest])]


def limits_group(checks):
    """sound_cases.py's race song and set through the front end's former
    limits: the song as $81 from its countdown (the set's), each effect
    alone and over the song after it; their notes the files', the
    effects' ends as declared."""
    song, fx = sound_cases.limits()
    b = built_of({0x81: song}, fx)
    n = song_len(song) + music.COUNTDOWN_TICKS + 1
    items = [(f'$81 {song.title}', [ticks((0x81, n))])]
    for cmd in sorted(fx):
        total, loop = music.length(fx[cmd])
        k = max(600, (total + 2 * (loop or 0)) * fx[cmd].tempo + 120)
        items.append((f'${cmd:02X} {fx[cmd].name or music.EFFECTS[cmd][0]}', [ticks((cmd, k))]))
        items.append((f'${cmd:02X} over $81', [ticks((0x81, 400), (cmd, 400))]))
    song_checks(b, {0x81: song}, checks)
    effect_checks(b, fx, checks)
    for x in music.ay_check_effects(fx)[1]:
        checks.say('the limits\' set', x)
    return ('the front end\'s former limits (sound_cases.py: a race song, a set)', b, items)


# --- fuzzing ---------------------------------------------------------------------------------
FZ_HEAD = '''tempo {tempo}
envelope e1 0 2 4 6 8 hold
vibrato w1 0 1 2 1 loop
instrument a env=pluck vol=2
instrument b env=stab vib=vibrato vol=5
instrument c vol=4
instrument d env=e1 vib=w1 vol=1
instrument e env=crack vol=3
instrument f vib=w1 vol=6
instrument g env=pluck vib=vibrato2 vol=2
instrument h env=pluck vol=7
drum K env=burst vol=3 noise=low
drum S env=crack vol=5 noise=high
drum H env=e1 vol=2 noise=mid
drum Q env=burst vol=15 noise=low
'''
FZ_INSTS = 'abcdefgh'
FZ_NOTES = ['C4', 'D4', 'E4', 'G4', 'A4', 'C5', 'F#4', 'B3']


def fz_seq(r, kind, depth, phrases, maxlen):
    """(the random songs' generator)"""
    toks = []
    for _ in range(r.randint(1, maxlen)):
        x = r.random()
        if kind == 'tone':
            if x < 0.35:
                toks.append(f'{r.choice(FZ_NOTES)}:{r.randint(1, 4)}')
            elif x < 0.45:
                toks.append(f'r:{r.randint(1, 3)}')
            elif x < 0.60:
                toks.append('@' + r.choice(FZ_INSTS))
            elif x < 0.70:
                toks.append(f'v{r.randint(0, 15)}')
            elif x < 0.82 and depth < 4:
                toks += ['['] + fz_seq(r, kind, depth + 1, phrases, 4) + [f']{r.randint(1, 3)}']
            elif x < 0.92 and phrases:
                toks.append(r.choice(phrases) + (f'^{r.randint(-3, 3)}' if r.random() < 0.2 else ''))
            elif x < 0.95:
                toks.append(f'{r.choice(FZ_NOTES)}>{r.choice(FZ_NOTES)}:{r.randint(1, 4)}' if r.random() < 0.3
                            else f'{r.choice(FZ_NOTES)}:{r.randint(1, 4)}')
            else:
                toks.append(f'{r.choice(FZ_NOTES)}:{r.randint(1, 4)}')
        else:
            if x < 0.6:
                toks.append(f'{r.choice("KSHQ")}:{r.randint(1, 4)}')
            elif x < 0.75:
                toks.append(f'r:{r.randint(1, 3)}')
            elif x < 0.88 and depth < 4:
                toks += ['['] + fz_seq(r, kind, depth + 1, phrases, 4) + [f']{r.randint(1, 3)}']
            elif phrases:
                toks.append(r.choice(phrases))
            else:
                toks.append(f'K:{r.randint(1, 4)}')
    return toks


def fz_loop(r, seq, tail):
    lvl, spots = 0, [0]
    for i, t in enumerate(seq):
        if t == '[':
            lvl += 1
        elif t.startswith(']'):
            lvl -= 1
        if lvl == 0:
            spots.append(i + 1)
    k = r.choice(spots)
    return seq[:k] + ['loop'] + seq[k:] + [tail]


def fz_song(r):
    tempo = r.choice([3, 4, 6])
    lines = [FZ_HEAD.format(tempo=tempo)]
    tp, npn = [], []
    for i in range(r.randint(0, 4)):
        lines.append(f't{i}: ' + ' '.join(fz_seq(r, 'tone', r.randint(0, 2), list(tp), 5)))
        tp.append(f't{i}')
    for i in range(r.randint(0, 2)):
        lines.append(f'n{i}: ' + ' '.join(fz_seq(r, 'noise', 0, list(npn), 4)))
        npn.append(f'n{i}')
    for c in 'ABC':
        if c != 'A' and r.random() < 0.5:
            continue
        body = ['@' + r.choice(FZ_INSTS)] if r.random() < 0.9 else ['v3', '@' + r.choice(FZ_INSTS)]
        seq = fz_seq(r, 'tone', 0, tp, 10)
        if r.random() < 0.85:
            seq = fz_loop(r, seq, f'{r.choice(FZ_NOTES)}:2')
        if r.random() < 0.2 and 'loop' not in seq:
            body = ['loop'] + body
        lines.append(f'{c}: ' + ' '.join(body + seq))
    if r.random() < 0.6:
        seq = fz_seq(r, 'noise', 0, npn, 8)
        if r.random() < 0.8:
            seq = fz_loop(r, seq, 'K:2')
        lines.append('N: ' + ' '.join(seq))
    return 'title fuzz\n' + '\n'.join(lines) + '\n'


FX_FZ_HEAD = '''title fuzz
envelope pip 0 0 1 2 hold
envelope ding 0 1 2 3 4 5 6 7 8 9 10 stop
envelope wob 0 4 9 4 loop
envelope hum 3 2 1 0 1 2 loop 1
vibrato sh 0 1 2 1 loop
vibrato dd 0 3 6 3 loop
vibrato up 2 4 6 hold
instrument p env=pip vol=1
instrument q env=ding vib=sh vol=2
instrument w env=wob vol=3
instrument s env=stab vib=dd vol=0
instrument t vol=4
instrument u env=hum vib=up vol=5
instrument k env=crack vol=2
'''
FX_FZ_INSTS = 'pqwstuk'
FX_FZ_NOTES = ['C4', 'E4', 'G4', 'C5', 'A5', 'D6', 'F#3', 'B2']
# (slides between the first five, both ways, but C4-A5: those the front end
# once took, 255 at most in the period; kept so, the golden data's inputs)
FX_FZ_SLIDES = [(a, b) for a in FX_FZ_NOTES[:5] for b in FX_FZ_NOTES[:5]
                if a != b and {a, b} != {'C4', 'A5'}]


def fx_seq(r, noise, depth, phrases, n, insts=FX_FZ_INSTS):
    """A channel's (a phrase's) tokens and whether it slides (its phrases'
    too): within the front end's former limits (none transposed if it slides,
    no slide past 255 fine periods: those it takes now play in
    sound_cases.py's limits; kept here so the inputs stay the golden
    data's), the notes A2 up, as played (phrases transposed 0-2)."""
    toks, slides = [], False
    for _ in range(r.randint(1, n)):
        x = r.random()
        note = (f'n{r.choice([2, 3, 5, 9, 12, 18, 25, 31])}' if noise else r.choice(FX_FZ_NOTES))
        if x < 0.4:
            toks.append(f'{note}:{r.randint(1, 6)}')
        elif x < 0.5:
            a, b = ((f'n{r.choice([1, 4, 6, 10])}', f'n{r.choice([14, 20, 31])}') if noise else
                    r.choice(FX_FZ_SLIDES))
            toks.append(f'{a}>{b}:{r.randint(2, 9)}')
            slides = True
        elif x < 0.6:
            toks.append(f'r:{r.randint(1, 4)}')
        elif x < 0.72:
            toks.append('@' + r.choice(insts))
        elif x < 0.8:
            toks.append(f'v{r.randint(0, 12)}')
        elif x < 0.9 and depth < 2:
            inner, sl = fx_seq(r, noise, depth + 1, phrases, 3, insts)
            toks += ['['] + inner + [f']{r.randint(1, 4)}']
            slides |= sl
        elif phrases and not noise:
            name, sl = r.choice(phrases)
            toks.append(name + (f'^{r.randint(0, 2)}' if not sl and r.random() < 0.3 else ''))
            slides |= sl
        else:
            toks.append(f'{note}:{r.randint(1, 3)}')
    if not any(t[0] in 'ABCDEFGn' for t in toks) and not any(t[0] == 'f' for t in toks):
        toks.append(f'{"n12" if noise else "C4"}:{r.randint(1, 4)}')     # (a note at least)
    return toks, slides


def fx_set(r):
    """A random set of effects: each on its channels (EFFECTS), one at least
    written, others left out or played by another (=X; transposed only if
    X doesn't slide: the former limit, kept for the inputs), $86's 240 ticks,
    $8C's loop with a note after it; 3 in 4 with 4 instruments of the
    set's 7, the others any."""
    lines = [FX_FZ_HEAD]
    tp = []
    insts = FX_FZ_INSTS if r.random() < 0.25 else 'tk' + ''.join(r.sample('pws', 2))
    for i in range(r.randint(0, 2)):
        toks, sl = fx_seq(r, False, 1, list(tp), 3, insts)
        lines.append(f'f{i}: ' + ' '.join(toks))
        tp.append((f'f{i}', sl))
    for cmd in sorted(music.EFFECTS):
        _, _, chans = music.EFFECTS[cmd]
        lines.append(f'effect {cmd:02X}')
        if r.random() < 0.3:
            lines.append(f'tempo {r.randint(1, 3)}')
        written = {}
        for i, (c, end) in enumerate(chans):
            if written and c != 'N' and end in (0x80, 'go') and r.random() < 0.3:
                x = r.choice(sorted(written))
                lines.append(f'{c}: ={x}' + (f'^{r.randint(0, 7)}' if not written[x] and r.random() < 0.5 else '')
                             + (f' @{r.choice(insts)}' if r.random() < 0.5 else '')
                             + (f' v{r.randint(0, 9)}' if r.random() < 0.5 else ''))
                continue
            if r.random() < 0.15 and len(chans) > 1 and (written or i < len(chans) - 1):
                continue                # (left out)
            toks, sl = fx_seq(r, c == 'N', 0, tp if c != 'N' else [], 6, insts)
            seq = ['@' + r.choice(insts)] + toks
            if end == 'loop':
                seq = ['@' + r.choice(insts), 'loop'] + seq[1:]
            lines.append(f'{c}: ' + ' '.join(seq))
            if c != 'N':
                written[c] = sl
    return '\n'.join(lines) + '\n'


def fit_countdown(path):
    """A random countdown's channels padded (or cut) to 240 ticks: its rests."""
    fx = music.parse_effects(path)
    s = fx.get(0x86)
    if not s:
        return fx
    text = open(path).read().split('\n')
    out, sect = [], None
    for line in text:
        if line.startswith('effect '):
            sect = int(line.split()[1], 16)
        if sect == 0x86 and line[:2] in ('A:', 'B:', 'C:') and '=' not in line:
            pre, _ = music.timeline(s, line[0])
            t = music.steps_of(pre) * s.tempo
            if t > music.COUNTDOWN_TICKS:
                return None
            if t < music.COUNTDOWN_TICKS:
                if (music.COUNTDOWN_TICKS - t) % s.tempo:
                    return None
                line += f' r:{(music.COUNTDOWN_TICKS - t) // s.tempo}'
        out.append(line)
    open(path, 'w').write('\n'.join(out))
    return music.parse_effects(path)


def fuzz_sets(n, tmp, inputs=None):
    """The random sets (seeds 10,000 on) our back end takes -> ([(seed, the
    set)], {why it refuses the others: how many}); inputs (a hash): each
    set's text."""
    found, refused = [], {}
    for seed in range(n):
        r = random.Random(10_000 + seed)
        path = os.path.join(tmp, f'x{seed}.sfx')
        text = fx_set(r)
        if inputs is not None:
            inputs.update(text.encode() + b'\0')
        open(path, 'w').write(text)
        try:
            fx = fit_countdown(path)
            if fx is None:
                raise music.SongError('its countdown not 240 ticks')
            built_of({0x82: music.test_race()}, fx)
        except music.SongError as e:
            why = str(e).split(': ', 1)[-1][:60]
            refused[why] = refused.get(why, 0) + 1
            continue
        found.append((seed, fx))
    return found, refused


def fuzz_groups(fast, checks):
    """The random songs (each alone, its notes the file's) and sets (each
    effect alone and over $8F, 12 random pairs; their notes and ends as the
    file says)."""
    import tempfile
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        songs, refused, inputs = {}, 0, {}
        for seed in range(10 if fast else FUZZ):
            path = os.path.join(tmp, f's{seed}.song')
            text = fz_song(random.Random(seed))
            inputs.setdefault(seed // 10, hashlib.blake2b(digest_size=8)).update(text.encode() + b'\0')
            open(path, 'w').write(text)
            try:
                song = music.parse(path)
                b = built_of({0x84: song}, None)
            except music.SongError:
                refused += 1
                continue
            total, loop = music.length(song)
            n = (total + 2 * (loop or 0)) * song.tempo + 360
            songs.setdefault(seed // 10, []).append((f'seed {seed}', b, [ticks((0x84, n))]))
            _, drv, first, _ = play(b, 0x84, n)
            errs = music.ay_score_check(song, b, 0x84, drv, first) if first is not None else ['no note']
            if errs:
                checks.say(f'fuzz song {seed}', errs[0])
        for k, part in sorted(songs.items()):  # (10 seeds a group: --fast the first)
            out.append((f'random songs, seeds {10 * k}-{10 * k + 9}', None, part, inputs[k].hexdigest()))
        if fast:
            return out
        race = music.parse(os.path.join(MUSIC, SONGS[0x82]))
        sets_in = hashlib.blake2b(digest_size=8)
        found, why = fuzz_sets(FUZZ, tmp, sets_in)
        items = []
        for seed, fx in found:
            for x in music.ay_check_effects(fx, built_of({0x82: music.test_race()}, fx))[1]:
                checks.say(f'fuzz set {seed}', x)
            r = random.Random(20_000 + seed)
            scripts = []
            for cmd in FX:
                s = fx[cmd]
                total, loop = music.length(s)
                k = max(300, (total + 2 * (loop or 0)) * s.tempo + 60)
                scripts += [ticks((cmd, k)), ticks((0x8F, 150 + 37 * seed % 200), (cmd, k))]
            pairs = [(r.choice(FX), r.choice(FX), r.randint(1, 20)) for _ in range(12)]
            sets_in.update(repr((seed, pairs)).encode())
            for a, c, gap in pairs:
                scripts.append(ticks((0x8F, 100), (a, gap), (c, 250)))
            items.append((f'set {seed}', built_of({0x82: race}, fx), scripts))
        out.append((f'random sets ({len(found)} of {FUZZ} our back end takes)', None, items, sets_in.hexdigest()))
        print(f'  fuzzing: {sum(map(len, songs.values()))} songs ({refused} refused), {len(found)} sets'
              + ''.join(f'; refused, {k}: {v}' for k, v in sorted(why.items())), flush=True)
    return out


# --- the digests --------------------------------------------------------------------------------
def tables():
    """The table set as the golden data keeps it: its periods, its noise
    notes' fine periods (nK: K 1-31, None if none), its envelopes and
    vibratos by name, a tick at a time ('prefix | cycle')."""
    t = music.our_tables()

    def seq(x):
        return ' '.join(map(str, x[0])) + ' | ' + ' '.join(map(str, x[1]))
    return {'periods': list(t.periods), 'noise': [t.noise_fine(k) for k in range(1, 32)],
            'envelopes': {n: seq(v) for n, v in t.envelopes.items()},
            'vibratos': {n: seq(v) for n, v in t.vibratos.items()}}


def digest(group):
    """A group's runs played -> {'ticks', 'regs', 'heard', ('inputs': a
    random group's generated texts and choices,) 'items': {item: its
    blocks' digests}}."""
    name, built, items = group[:3]
    regs, heard = hashlib.blake2b(digest_size=8), hashlib.blake2b(digest_size=8)
    total, out = 0, {}
    for item in items:
        what, b, scripts = item if len(item) == 3 else (item[0], built, item[1])
        blocks, blk, n = [], hashlib.blake2b(digest_size=2), 0
        regs.update(what.encode() + b'\0')
        heard.update(what.encode() + b'\0')
        for script in scripts:
            stream, _ = run(b, script)
            for h in (regs, heard, blk):
                h.update(b'|%d|' % len(stream))
            for r in stream:
                regs.update(r)
                heard.update(repr(ay_model.heard(r)).encode())
                blk.update(r)
                n += 1
                if n % BLOCK == 0:
                    blocks.append(blk.hexdigest())
                    blk = hashlib.blake2b(digest_size=2)
        if n % BLOCK or not blocks:
            blocks.append(blk.hexdigest())
        total += n
        out[what] = ' '.join(blocks)
    d = {'ticks': total, 'regs': regs.hexdigest(), 'heard': heard.hexdigest()}
    if len(group) > 3:
        d['inputs'] = group[3]
    d['items'] = out
    return d


def compare(golden, now, fast):
    """What differs between the golden data and what plays now -> lines
    (none: the same)."""
    out = []
    if golden.get('tables') != now['tables']:
        g, n = golden.get('tables', {}), now['tables']
        for k in ('periods', 'noise'):
            if g.get(k) != n[k]:
                at = [i for i, (x, y) in enumerate(zip(g.get(k, []), n[k])) if x != y]
                out.append(f'the tables: {k} at {at[:12]}' + (f' ({len(g.get(k, []))} -> {len(n[k])})'
                                                                 if len(g.get(k, [])) != len(n[k]) else ''))
        for k in ('envelopes', 'vibratos'):
            for name in sorted(set(g.get(k, {})) | set(n[k])):
                if g.get(k, {}).get(name) != n[k].get(name):
                    out.append(f'the tables: {k[:-1]} {name}: {g.get(k, {}).get(name)} -> {n[k].get(name)}')
    for name, grp in golden['groups'].items():
        if name not in now['groups']:
            if not fast:
                out.append(f'{name}: gone')
            continue
        new = now['groups'][name]
        a, b = grp.get('inputs'), new.get('inputs')
        if a != b and None in (a, b):
            out.append(f'{name}: its inputs\' digest {"new" if a is None else "gone"}')
        elif a != b:
            out.append(f'{name}: its inputs differ from the golden data\'s ({a} -> {b}: the random '
                       f'generator\'s texts and choices; Python\'s random module or the generator changed, '
                       f'not the sound): its runs not compared')
            continue
        if new['regs'] == grp['regs'] and new['ticks'] == grp['ticks']:
            continue
        heard = 'heard the same, only registers not heard' if new['heard'] == grp['heard'] else 'HEARD OTHERWISE'
        items = []
        for what in list(grp['items']) + [w for w in new['items'] if w not in grp['items']]:
            a, b = grp['items'].get(what), new['items'].get(what)
            if a == b:
                continue
            if a is None or b is None:
                items.append(f'{what} {"new" if a is None else "gone"}')
                continue
            a, b = a.split(), b.split()
            k = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            items.append(f'{what} from tick {k * BLOCK}' + (f' ({len(a)} -> {len(b)} blocks)' if len(a) != len(b)
                                                             else ''))
        out.append(f'{name}: {grp["ticks"]} -> {new["ticks"]} ticks, {heard}: {len(items)} of {len(grp["items"])} '
                   f'differ: ' + '; '.join(items[:8]) + (' ...' if len(items) > 8 else ''))
    for name in now['groups']:
        if name not in golden['groups']:
            out.append(f'{name}: new')
    return out


ABOUT = ('what our sound driver plays (tools/native/sound_equiv.py; ay_model.py with our table set): '
         'per group of runs the AY\'s R0-R10 after every tick digested (regs), and what\'s heard '
         '(heard); a random group\'s generated inputs (inputs); per item its blocks of 2,048 ticks '
         '(4 hex digits each); the tables as they are')


def main(argv):
    if argv and argv[0] == 'record':
        if len(argv) < 5:
            raise SystemExit(__doc__)
        return record(*argv[1:])
    if any(a not in ('--fast', '--bless') for a in argv):
        raise SystemExit(__doc__)
    fast, bless = '--fast' in argv, '--bless' in argv
    if fast and bless:
        raise SystemExit('sound_equiv.py: --bless plays everything (not --fast)')
    checks = Checks()
    checks.fast = Checks.fast = fast
    golden = json.load(open(GOLDEN)) if os.path.exists(GOLDEN) else None
    if golden is None and not bless:
        raise SystemExit(f'sound_equiv.py: no {GOLDEN} (sound_equiv.py --bless makes it)')
    now = {'about': ABOUT, 'tables': tables(), 'groups': {}}
    bad = []
    if golden is not None:              # (the tables first: --fast ends at them)
        bad = compare({'tables': golden.get('tables', {}), 'groups': {}}, {'tables': now['tables'], 'groups': {}},
                      fast)
        for x in bad:
            print(f'  DIFFERS: {x}', flush=True)
        if fast and bad:
            raise SystemExit(f'sound_equiv.py: {bad[0]}')
    for grp in groups(fast, checks):
        now['groups'][grp[0]] = d = digest(grp)
        if golden is not None:
            diff = compare({'tables': now['tables'], 'groups': {k: v for k, v in golden['groups'].items()
                                                                if k == grp[0]}},
                           {'tables': now['tables'], 'groups': {grp[0]: d}}, fast)
            for x in diff:
                print(f'  DIFFERS: {x}', flush=True)
            bad += diff
            if fast and diff:
                raise SystemExit(f'sound_equiv.py: {diff[0]}')
        print(f'  {grp[0]}: {d["ticks"]} ticks, {len(d["items"])} items'
              + ('' if golden is None else ': NEW' if grp[0] not in golden['groups'] else
                 ': the golden data\'s' if not diff else ''), flush=True)
    total = sum(g['ticks'] for g in now['groups'].values())
    if golden is not None:
        rest = compare(golden, now, fast)   # (all of it again: groups gone or new too)
        for x in rest:
            if x not in bad:
                print(f'  DIFFERS: {x}', flush=True)
        bad = rest
    if bless:
        now['ticks'] = total
        for x in bad:
            print(f'  CHANGED: {x}')
        if checks.bad:
            raise SystemExit(f'sound_equiv.py: {len(checks.bad)} wrong (not the files\' notes): not blessed')
        with open(GOLDEN, 'w') as f:
            f.write(dump(now))
        print(f'sound_equiv.py: {GOLDEN} written: {len(now["groups"])} groups, {total} ticks'
              + (f', {len(bad)} changes' if golden is not None else '') + f', {os.path.getsize(GOLDEN)} bytes')
        return
    print(f'{len(now["groups"])} groups, {total} ticks: ' + (f'{len(bad)} differ from the golden data'
                                                             if bad else 'the golden data\'s')
          + (f'; {len(checks.bad)} wrong (not the files\' notes)' if checks.bad else ''))
    if bad or checks.bad:
        raise SystemExit(f'sound_equiv.py: {len(bad)} differ, {len(checks.bad)} wrong'
                         + (f' (the first: {bad[0]})' if bad else ''))


def dump(data):
    """The golden data as JSON: an item a line."""
    lines = ['{', f'  "about": {json.dumps(data["about"])},', f'  "ticks": {data["ticks"]},',
             '  "tables": {']
    t = data['tables']
    lines.append(f'    "periods": {json.dumps(t["periods"])},')
    lines.append(f'    "noise": {json.dumps(t["noise"])},')
    for k in ('envelopes', 'vibratos'):
        lines.append(f'    "{k}": {{')
        lines += [f'      {json.dumps(n)}: {json.dumps(v)}' + (',' if i + 1 < len(t[k]) else '')
                  for i, (n, v) in enumerate(t[k].items())]
        lines.append('    }' + (',' if k == 'envelopes' else ''))
    lines += ['  },', '  "groups": {']
    for gi, (name, g) in enumerate(data['groups'].items()):
        lines.append(f'    {json.dumps(name)}: {{"ticks": {g["ticks"]}, "regs": "{g["regs"]}", '
                     f'"heard": "{g["heard"]}", ' + (f'"inputs": "{g["inputs"]}", ' if 'inputs' in g else '')
                     + '"items": {')
        lines += [f'      {json.dumps(w)}: {json.dumps(v)}' + (',' if i + 1 < len(g['items']) else '')
                  for i, (w, v) in enumerate(g['items'].items())]
        lines.append('    }}' + (',' if gi + 1 < len(data['groups']) else ''))
    lines += ['  }', '}']
    return '\n'.join(lines) + '\n'


# --- the game's commands, from the native ----------------------------------------------------
def record(dsk, core_sym, *rest):
    """The commands snd_irq gives the driver (core.asm, sprites.asm: its
    call SND_TICK, a the command, d the reset; its call SND_QUIET) per
    tick, over each flow as its input script says (a .script: its writes
    and pad) -> OUT.json."""
    sys.path.insert(0, os.path.join(HERE, '..', 'cpcdbg'))
    from flow_test import Flow, native  # noqa: E402
    import flow_script                  # noqa: E402
    *flows, out = rest
    data = {}
    for path in flows:
        if not path.endswith('.script'):
            raise SystemExit(f'sound_equiv.py: {path}: not a flow\'s input script (.script)')
        head, recs = flow_script.load(path)
        f = Flow(dsk, core_sym)
        c, sym = f.c, f.sym
        at_tick, at_quiet = sym['snd_irq_out'] - 3, sym['snd_irq_take'] - 5
        for at in (at_tick, at_quiet):
            c.brk(at)
        ev, n = [], 0
        for h in range(len(recs)):
            if h:
                while True:
                    if not c.run_until(sym['flow_frame'], 5_000_000):
                        raise SystemExit(f'the flow stopped (pc {c.regs()["pc"]:04X})')
                    pc = c.trace()[-1]
                    if pc == sym['flow_frame'] and c.ram_config() & 7 == 0:
                        break
                    if pc in (at_tick, at_quiet):
                        r = c.regs()
                        a, d = r['af'] >> 8, r['de'] >> 8
                        if pc == at_quiet:
                            ev.append((n, 'q', 0, 0))
                        elif a or d:
                            ev.append((n, 't', a, d))
                        n += 1
                    c.run_until(None, 1)
            pad, pre, _ = recs[h]
            for a, b in pre:
                c.write_ram(native(a), b)
            if pad is not None:
                c.write_ram(sym['pad'], bytes([pad]))
        # (cpcdbg's breaks are the process's: each off for the next flow, whose Flow boots to its
        # first stop in RAM config 0, a break left in the interrupt among them)
        for at in (at_tick, at_quiet):
            c.brk(at, False)
        name = os.path.basename(path).split('.')[0].replace('flow_', '')
        data[name] = {'ticks': n, 'events': ev}
        print(f'{name}: {n} ticks, {len(ev)} commands, resets, quiet ticks: '
              + ' '.join(sorted({f'${x[2]:02X}' for x in ev if x[2]})), flush=True)
    json.dump(data, open(out, 'w'), separators=(',', ':'))


if __name__ == '__main__':
    main(sys.argv[1:])
