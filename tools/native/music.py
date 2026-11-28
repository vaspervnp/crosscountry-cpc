#!/usr/bin/env python3
"""Our own music for the sound (tools/native/music/COMPOSING.md): a song
written as text (a .song file: per channel its notes, rests, instruments,
repeats, phrases; the noise channel's drums) compiled into our driver's bytecode (src/native/sound.asm;
tools/native/sound.py takes it: make SONG_81 ... SONG_84=file); a set of
sound effects the same way (a .sfx file: $85-$8D, each its channels: make
EFFECTS=file); the model of the driver (tools/native/ay_model.py) plays
them to a WAV as the CPC sounds, and checks that what it plays is what the
file says. The driver's envelopes and vibratos the files name (env=pluck,
vib=vibrato) and its period table are our table set's (OURS:
tools/native/music/instruments.inc, the notes at A4 = 440 Hz).

Usage:
  music.py check SONG [--as NN]        compile: sizes, lengths, the room (the
                                       slot's; C6's with make's other songs:
                                       SONG_81..84 from the environment, else
                                       the Makefile's; make's EFFECTS too); the
                                       driver's notes against the song's
  music.py check SET.sfx               the effects: each its bytes, its length,
                                       played as written, the music's channels
                                       given back at its end (the countdown's
                                       song at tick 241); the room with make's
                                       songs
  music.py wav SONG OUT.wav [--as NN] [--rate 48|60] [--countdown]
                                       [--seconds S] [--mp3]
  music.py room                        C6's room as make builds the sound (its
                                       songs and effects, as check takes them)
  music.py effects SET.sfx OUTDIR [--mp3]
                                       each effect alone, and a montage of
                                       them as the game plays them (make's
                                       $82 under them)
  music.py notes                       the notes: their fine and AY periods, tuning
  music.py envelopes                   the driver's envelopes and vibratos, tick by tick
  music.py sizes                       make's songs and effects: their bytes

--as: the command the song is for (81-84; 84 by default); the race's songs
(81-83) play at ~48 ticks a second, 84 (the ranking) at 60.
"""
import os
import re
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE)
import ay_model  # noqa: E402
from ay_model import synth, save_wav  # noqa: E402

LOWEST, HIGHEST = 1, 72     # the period table's notes (A2-G#8)
MIDI_OF_1 = 45              # (index 1: A2)
SLOT_CMDS = (0x81, 0x82, 0x83)  # the big songs, one at a time in the slot (and $8E-$90)
TITLE_OF = {0x81: 0x8E, 0x82: 0x8F, 0x83: 0x90}
CHANNELS = 'ABCN'
RATES = {'high': 9, 'mid': 18, 'low': 31}   # a drum's noise: the AY's noise period

# the driver's envelopes and vibratos by name (our table set's: instruments.inc;
# COMPOSING.md tells their sounds)
VOL_NAMES = ('tick', 'stab', 'crack', 'burst', 'pluck', 'sigh', 'swell', 'decay', 'stutter', 'bump',
             'warble', 'fade', 'fade5')
PITCH_NAMES = ('vibrato', 'vibrato2', 'vibrato3', 'scoop')

MAX_STEPS = 127             # a note's length byte

# the effects ($85-$8D): per command its name, the slot its first channel
# plays in (each next channel the next slot), and its channels: the music's
# channel it plays on (A-C a tone, N the noise: its notes the noise's
# period) and how it ends: the music's channels it gives back (A 1, B 2, C
# 4, N 8: N's with C, the noise's tone channel), $80 all four, 'go' (the
# countdown's end: the race's song on), 'loop' (the music select's, till a
# reset). An effect's header mutes the music's channels it takes
# (AY_HANDLERS), so a channel left out of a set's effect is there as its
# end alone, the music's channel given back at once (the countdown's and
# the music select's: its own)
EFFECTS = {
    0x85: ('checkpoint', 5, (('B', 0x80), ('C', 0x80))),
    0x86: ('countdown', 4, (('A', 'go'), ('B', 'go'), ('C', 'go'))),
    0x87: ('squeal', 6, (('C', 4),)),
    0x88: ('off the road', 6, (('C', 4),)),
    0x89: ('collision', 5, (('B', 2), ('N', 0x0C))),
    0x8A: ('crash', 4, (('A', 1), ('B', 2), ('N', 0x0C))),
    0x8C: ('music select', 6, (('N', 'loop'),)),
    0x8D: ('bonus', 5, (('B', 0x80), ('C', 0x80))),
}
OUT = {'A': 0, 'B': 1, 'C': 2, 'N': 3}          # (an effect's channel's output)
GIVE_OWN = {'A': 1, 'B': 2, 'C': 4, 'N': 0x0C}  # (a channel left out: its own given back)
COUNTDOWN = 0x86
COUNTDOWN_TICKS = 240       # (the lights: the race's song waits for its end)
EFFECT_RATE = {0x86: 60, 0x8C: 60, 0x8D: 60}    # (ticks a second: the race's ~48)
SONG_SLOTS = {'A': 0, 'B': 1, 'C': 2, 'N': 3}
# the noise's notes in an effect (nK: the AY's noise period K, 1-31: the
# table set's noise_fine, the fine period of tone C it follows)
NOISE_BASE = 1000           # (a noise note's index: NOISE_BASE + K)


class SongError(Exception):
    pass


def slot_layout():
    """SND_SLOT, SND_SLOT_SIZE from src/native/sound_slot.asm."""
    text = open(os.path.join(REPO, 'src', 'native', 'sound_slot.asm')).read()
    vals = dict(re.findall(r'^(SND_\w+)\s+equ\s+#([0-9A-Fa-f]+)', text, re.M))
    return int(vals['SND_SLOT'], 16), 0x8000 - int(vals['SND_SLOT'], 16)


# --- the song's text -----------------------------------------------------------
NOTE_RE = re.compile(r'^([A-G])(#|b)?(\d)$')
LEN_RE = r'(?::(\d+(?:\+\d+)*))?'
TOKEN_NOTE = re.compile(r'^([A-G](?:#|b)?\d)(?:>([A-G](?:#|b)?\d))?' + LEN_RE + '$')
TOKEN_REST = re.compile(r'^r' + LEN_RE + '$')
TOKEN_TIE = re.compile(r'^~' + LEN_RE + '$')
TOKEN_NOISE = re.compile(r'^n(\d+)(?:>n(\d+))?' + LEN_RE + '$')     # (an effect's N)
TOKEN_NAME = re.compile(r'^([A-Za-z_][A-Za-z0-9_]*)(?:\^([+-]?\d+))?' + LEN_RE + '$')
PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
NAMES = 'C C# D D# E F F# G G# A A# B'.split()


def note_index(name):
    """C4 -> the period table's index (A2 is 1, middle C 16)."""
    m = NOTE_RE.match(name)
    pc = PC[m.group(1)] + {'#': 1, 'b': -1, None: 0}[m.group(2)]
    return 12 * (int(m.group(3)) + 1) + pc - (MIDI_OF_1 - 1)


def note_name(i):
    if i >= NOISE_BASE:
        return f'n{i - NOISE_BASE}'
    midi = i + MIDI_OF_1 - 1
    return f'{NAMES[midi % 12]}{midi // 12 - 1}'


class Envelope:
    """A song's own envelope (a vibrato): its values a tick and its end
    (hold, stop, loop from `to`)."""
    def __init__(self, name, values, end, to, pitch, where):
        self.name, self.values, self.end, self.to, self.pitch = name, values, end, to, pitch
        self.where = where


class Instrument:
    def __init__(self, name, env, vib, vol):
        self.name, self.env, self.vib, self.vol = name, env, vib, vol


class Drum:
    def __init__(self, name, env, vol, rate):
        self.name, self.env, self.vol, self.rate = name, env, vol, rate


class Song:
    def __init__(self):
        self.title = ''
        self.tempo = None
        self.bar = 0
        self.transpose = 0
        self.envelopes = {}         # name -> Envelope (ours)
        self.instruments = {}
        self.drums = {}
        self.streams = {}           # 'A'-'N' and phrases -> [nodes]
        self.lines = {}             # stream -> the line it starts at
        self.lens = {}              # stream -> its last length written (tokenize)
        self.path = ''
        self.effect = None          # an effect's command (a .sfx file's), else a song
        self.name = ''              # (an effect's: its section's words)
        self.shares = {}            # an effect's channel -> (the channel whose data it
                                    # plays, transposed by, its instrument, volume, where)


def parse_len(text, where):
    if text is None:
        return None
    n = sum(int(x) for x in text.split('+'))
    if n < 1:
        raise SongError(f'{where}: a length of 0')
    return n


def env_ref(song, name, pitch, where):
    """An envelope by name: none (None), the driver's (its name: the table
    set's) or the song's own (Envelope)."""
    if name == 'none':
        return None
    if name in (PITCH_NAMES if pitch else VOL_NAMES):
        return name
    e = song.envelopes.get(name)
    if e is None or e.pitch != pitch:
        raise SongError(f'{where}: no {"vibrato" if pitch else "envelope"} {name}')
    return e


def parse(path):
    """A .song file -> its Song."""
    return parse_lines(path, enumerate(open(path), 1))


class EffectSet(dict):
    """A .sfx file: {command: Song}, its title."""
    title = ''
    path = ''


def parse_effects(path):
    """A .sfx file -> its EffectSet: the lines before its first `effect NN`
    (the set's title, envelopes, vibratos, instruments, phrases, a tempo)
    read with each effect's own (`effect NN name`, then its tempo, its
    channels, its phrases)."""
    common, sections, title = [], [], ''
    for ln, raw in enumerate(open(path), 1):
        line = re.sub(r'(^|\s)#.*$', '', raw).strip()
        word = line.split()[0] if line else ''
        where = f'{os.path.basename(path)}:{ln}'
        if word == 'effect':
            m = re.match(r'^effect\s+([0-9A-Fa-f]{2})\b', line)
            cmd = int(m.group(1), 16) if m else None
            if cmd not in EFFECTS:
                raise SongError(f'{where}: effect NN: one of ' + ', '.join(f'{c:02X} ({EFFECTS[c][0]})'
                                                                          for c in EFFECTS))
            if any(c == cmd for c, _, _ in sections):
                raise SongError(f'{where}: effect {cmd:02X} again')
            sections.append((cmd, where, []))
        elif sections:
            sections[-1][2].append((ln, raw))
            continue
        else:
            if re.match(r'^[A-Za-z_][A-Za-z0-9_]*\s*:', line) and line.split(':')[0].strip() in CHANNELS:
                raise SongError(f'{where}: a channel before the first effect (effect NN, then its channels)')
            if word == 'title':
                title = line[5:].strip()
            common.append((ln, raw))
            continue
        sections[-1][2].append((ln, raw))
    if not sections:
        raise SongError(f'{path}: no effect (effect NN, then its channels)')
    fx = EffectSet()
    fx.title, fx.path = title, path
    for cmd, where, lines in sections:
        try:
            fx[cmd] = parse_lines(path, common + lines, cmd)
        except SongError as e:
            raise SongError(f'{e} (effect {cmd:02X})') from None
    return fx


def parse_lines(path, lines, effect=None):
    """The lines (number, text) of a song, or of an effect (effect: its
    command; the set's lines before its first effect, then its own)."""
    song = Song()
    song.path = path
    song.effect = effect
    pending = []                    # (stream, tokens, where): read after the definitions
    for ln, raw in lines:
        where = f'{os.path.basename(path)}:{ln}'
        line = re.sub(r'(^|\s)#.*$', '', raw).strip()     # (a # after a note is its sharp)
        if not line:
            continue
        m = re.match(r'^([A-Za-z_][A-Za-z0-9_]*)\s*:(.*)$', line)
        if m:
            pending.append((m.group(1), m.group(2).split(), where))
            song.lines.setdefault(m.group(1), where)
            continue
        word, *args = line.split()
        if word == 'title':
            song.title = line[5:].strip()
        elif word == 'effect' and effect is not None:
            song.name = ' '.join(args[1:])      # (its section: parse_effects)
        elif word in ('tempo', 'bar', 'transpose'):
            if len(args) != 1 or not re.match(r'^[+-]?\d+$', args[0]):
                raise SongError(f'{where}: {word} N')
            setattr(song, word, int(args[0]))
        elif word in ('envelope', 'vibrato'):
            pitch = word == 'vibrato'
            if len(args) < 3:
                raise SongError(f'{where}: {word} NAME values... hold|stop|loop [N]')
            name, rest = args[0], args[1:]
            to = 0
            if rest[-2:-1] == ['loop'] and rest[-1].isdigit():
                end, to, vals = 'loop', int(rest[-1]), rest[:-2]
            else:
                end, vals = rest[-1], rest[:-1]
            if end not in ('hold', 'stop', 'loop'):
                raise SongError(f'{where}: an envelope ends with hold, stop or loop')
            try:
                values = [int(x) for x in vals]
            except ValueError:
                raise SongError(f'{where}: an envelope\'s values are numbers 0-15') from None
            if not values or any(not 0 <= x <= 15 for x in values) or to >= len(values):
                raise SongError(f'{where}: an envelope\'s values are 0-15 (loop N: one of them)')
            if name in VOL_NAMES or name in PITCH_NAMES or name == 'none' or name in song.envelopes:
                raise SongError(f'{where}: {name} is taken')
            song.envelopes[name] = Envelope(name, values, end, to, pitch, where)
        elif word in ('instrument', 'drum'):
            if not args:
                raise SongError(f'{where}: {word} NAME key=value...')
            name, kv = args[0], dict(a.split('=', 1) for a in args[1:] if '=' in a)
            if len(kv) != len(args) - 1 or name in song.instruments or name in song.drums:
                raise SongError(f'{where}: {word} NAME key=value... (a new name)')
            vol = int(kv.get('vol', '0'))
            if not 0 <= vol <= 15:
                raise SongError(f'{where}: vol is 0 (the loudest) - 15 (silent)')
            env = env_ref(song, kv.get('env', 'none'), False, where)
            if TOKEN_NOTE.match(name) or re.match(r'^(r|v\d+|loop)$', name) or name in CHANNELS:
                raise SongError(f'{where}: {name} reads as a note, a rest, a volume, loop or a channel')
            if word == 'instrument':
                bad = set(kv) - {'env', 'vib', 'vol'}
                vib = env_ref(song, kv.get('vib', 'none'), True, where)
                song.instruments[name] = Instrument(name, env, vib, vol)
            else:
                if effect is not None:
                    raise SongError(f'{where}: an effect has no drums (its N channel takes notes: '
                                    'n1-n31, the noise\'s rate)')
                bad = set(kv) - {'env', 'vol', 'noise'}
                rate = kv.get('noise', 'high')
                if rate not in RATES:
                    raise SongError(f'{where}: noise=high, mid or low')
                if env is None:
                    raise SongError(f'{where}: a drum needs an envelope (none rings on)')
                song.drums[name] = Drum(name, env, vol, RATES[rate])
            if bad:
                raise SongError(f'{where}: {word} takes no {", ".join(sorted(bad))}')
        else:
            raise SongError(f'{where}: what is {word}?')
    if effect is not None and song.tempo is None:
        song.tempo = 1                  # (an effect's lengths: ticks, unless it says)
    if not song.tempo or not 1 <= song.tempo <= 255:
        raise SongError(f'{path}: tempo N (ticks a step, 1-255) is needed')
    for name, tokens, where in pending:
        if name not in CHANNELS and (name in song.drums or name in song.instruments or TOKEN_NOTE.match(name)
                                     or re.match(r'^(r|v\d+|loop|title|tempo|bar|transpose|effect)$', name)
                                     or effect is not None and re.match(r'^n\d+$', name)):
            raise SongError(f'{where}: a phrase can\'t be called {name} (a note, a drum, an instrument or a word)')
        if effect is not None and name in CHANNELS and tokens and tokens[0].startswith('='):
            share(song, name, tokens, where)
            continue
        if name in song.shares:
            raise SongError(f'{where}: channel {name} plays another\'s (=), nothing more')
        song.streams.setdefault(name, []).extend(tokenize(song, name, tokens, where))
    for name, nodes in list(song.streams.items()):
        song.streams[name] = nest(song, name, nodes)
    if not any(c in song.streams for c in CHANNELS):
        raise SongError(f'{path}: no channel (A:, B:, C:, N:)')
    if effect is not None:
        effect_rules(song)
    return song


def share(song, name, tokens, where):
    """An effect's channel that plays another's data (=X, =X^n, then its
    own instrument and volume for its header): the checkpoint, countdown
    and bonus count may (their channels end alike)."""
    m = re.match(r'^=([ABC])(?:\^([+-]?\d+))?$', tokens[0])
    if not m or name == 'N':
        raise SongError(f'{where}: =A, =B or =C (^n: transposed): a tone channel playing another\'s')
    inst = vol = None
    for t in tokens[1:]:
        if t.startswith('@') and t[1:] in song.instruments and inst is None:
            inst = t[1:]
        elif re.match(r'^v(\d+)$', t) and vol is None and int(t[1:]) <= 15:
            vol = int(t[1:])
        else:
            raise SongError(f'{where}: {t}: after =X only its instrument (@name) and volume (vN)')
    if name in song.shares or name in song.streams:
        raise SongError(f'{where}: channel {name} is written already')
    song.shares[name] = (m.group(1), int(m.group(2) or 0), inst, vol, where)


def effect_rules(song):
    """What an effect may be (EFFECTS): its channels those or fewer, a loop
    only where it loops, a channel played by another written."""
    cmd = song.effect
    name, _, chans = EFFECTS[cmd]
    mine = {c for c, _ in chans}
    for c in list(song.streams) + list(song.shares):
        if c in CHANNELS and c not in mine:
            raise SongError(f'{song.lines.get(c) or song.shares[c][4]}: ${cmd:02X} ({name}) takes channels '
                            f'{", ".join(sorted(mine))} (its header mutes the music\'s), '
                            f'not {c}')
    ends = {c: e for c, e in chans}
    for c, (x, tr, inst, vol, where) in song.shares.items():
        if x not in song.streams or x in song.shares:
            raise SongError(f'{where}: ={x}: channel {x} isn\'t written here')
        if ends[c] != ends[x] or ends[c] not in (0x80, 'go'):
            raise SongError(f'{where}: ={x}: channels play each other\'s only where they end alike '
                            '(the checkpoint, the countdown, the bonus count)')
    for c in mine:
        loop = any(n[0] == 'loop' for n in song.streams.get(c, []))
        if loop and ends[c] != 'loop':
            raise SongError(f'{song.lines[c]}: ${cmd:02X} ({name}) ends: no loop (its channels muted '
                            'for good)')
        if ends[c] == 'loop' and c in song.streams and not loop:
            raise SongError(f'{song.lines[c]}: ${cmd:02X} ({name}) loops till the game resets the sound: '
                            'loop')


def tokenize(song, stream, tokens, where):
    """Tokens -> flat nodes: ('note', idx, steps, slide_to), ('rest', steps),
    ('tie', steps), ('drum', name, steps), ('inst', name), ('vol', v),
    ('call', name, transpose), ('open',), ('close', n), ('bar', over), ('loop',)
    (over: the steps of a note tied across the bar line that come after it).
    A length left out: the stream's last (as written)."""
    out = []
    last = song.lens.get(stream)
    noise = stream == 'N'
    for t in tokens:
        w = (where, t)
        if t == '|':
            out.append(('bar', 0, w))
            continue
        if t == '[':
            out.append(('open', w))
            continue
        m = re.match(r'^\](\d+)$', t)
        if m:
            n = int(m.group(1))
            if not 1 <= n <= 255:
                raise SongError(f'{where}: ]N repeats 1-255 times')
            out.append(('close', n, w))
            continue
        if t == 'loop':
            out.append(('loop', w))
            continue
        if t.startswith('@'):
            if t[1:] not in song.instruments:
                raise SongError(f'{where}: no instrument {t[1:]}')
            out.append(('inst', t[1:], w))
            continue
        m = re.match(r'^v(\d+)$', t)
        if m:
            if not 0 <= int(m.group(1)) <= 15:
                raise SongError(f'{where}: v0 (the loudest) - v15 (silent)')
            out.append(('vol', int(m.group(1)), w))
            continue
        m = TOKEN_REST.match(t) or TOKEN_TIE.match(t)
        if m:
            n = parse_len(m.group(1), where)
            if n is None:
                if last is None:
                    raise SongError(f'{where}: {t}: a length first (:N steps)')
                n = last
            last = n
            out.append(('rest' if t[0] == 'r' else 'tie', n, w))
            continue
        m = TOKEN_NOISE.match(t) if song.effect is not None else None
        if m:                           # (an effect's noise: its rate as a note)
            if stream in ('A', 'B', 'C'):
                raise SongError(f'{where}: {t}: the noise\'s rate on a tone channel (n1-n31 go on N)')
            k = [int(x) for x in m.group(1, 2) if x is not None]
            for x in k:
                if not 1 <= x <= 31 or our_tables().noise_fine(x) is None:
                    raise SongError(f'{where}: {t}: no n{x} (the AY\'s noise periods: 1-31)')
            n = parse_len(m.group(3), where)
            if n is None:
                if last is None:
                    raise SongError(f'{where}: {t}: a length first (:N steps)')
                n = last
            last = n
            out.append(('note', NOISE_BASE + k[0], n, NOISE_BASE + k[1] if len(k) > 1 else None, w))
            continue
        m = TOKEN_NOTE.match(t)
        if m and noise:
            raise SongError(f'{where}: {t}: no notes on the noise channel ' + (
                '(an effect\'s: n1-n31, the noise\'s rate)' if song.effect is not None
                else '(drums: drum NAME ...)'))
        if m:
            n = parse_len(m.group(3), where)
            if n is None:
                if last is None:
                    raise SongError(f'{where}: {t}: a length first (:N steps)')
                n = last
            last = n
            to = note_index(m.group(2)) if m.group(2) else None
            out.append(('note', note_index(m.group(1)), n, to, w))
            continue
        m = TOKEN_NAME.match(t)
        if m:
            name, tr, ln = m.group(1), m.group(2), m.group(3)
            if name in song.drums and tr is None and stream not in 'ABC':
                n = parse_len(ln, where)
                if n is None:
                    if last is None:
                        raise SongError(f'{where}: {t}: a length first (:N steps)')
                    n = last
                last = n
                out.append(('drum', name, n, w))
                continue
            if name in song.drums:
                raise SongError(f'{where}: {t}: a drum on a tone channel (drums go on N, or in a phrase played there)')
            if ln is None and name not in CHANNELS:
                if tr is not None and noise:
                    raise SongError(f'{where}: {t}: the noise channel has no transposition')
                out.append(('call', name, int(tr or 0), w))
                continue
        raise SongError(f'{where}: what is {t}?')
    song.lens[stream] = last
    return out


def nest(song, stream, nodes):
    """Repeats nested: ('repeat', [nodes], n); ties merged into what they tie."""
    stack = [[]]
    for node in nodes:
        k = node[0]
        if k == 'open':
            stack.append([])
        elif k == 'close':
            if len(stack) == 1:
                raise SongError(f'{node[-1][0]}: ] with no [')
            body = stack.pop()
            stack[-1].append(('repeat', body, node[1], node[-1]))
        elif k == 'tie':
            cur = stack[-1]
            j = len(cur) - 1
            while j >= 0 and cur[j][0] == 'bar':        # (across a bar line)
                j -= 1
            prev = cur[j] if j >= 0 else None
            if prev is None or prev[0] not in ('note', 'rest', 'drum'):
                raise SongError(f'{node[-1][0]}: ~ ties a note, a rest or a drum just before it')
            i = {'note': 2, 'rest': 1, 'drum': 2}[prev[0]]
            cur[j] = prev[:i] + (prev[i] + node[1],) + prev[i + 1:]
            for b in range(j + 1, len(cur)):            # (the bar lines it crosses: its
                cur[b] = ('bar', cur[b][1] + node[1], cur[b][-1])   # steps after them)
        elif k == 'loop':
            if len(stack) > 1 or stream not in CHANNELS:
                raise SongError(f'{node[-1][0]}: loop goes in a channel, not in [ ] or a phrase')
            if any(n[0] == 'loop' for n in stack[0]):
                raise SongError(f'{node[-1][0]}: a channel has one loop')
            stack[-1].append(node)
        else:
            stack[-1].append(node)
    if len(stack) > 1:
        raise SongError(f'{song.lines[stream]}: [ with no ]')
    return stack[0]


# --- the timeline (what the song says, step by step) --------------------------------
def walk(song, nodes, ev, st, depth=0, calls=()):
    """The nodes played in order into ev: per event (kind, value, steps,
    state): a note (index played, its slide's), a rest, a drum."""
    for node in nodes:
        k = node[0]
        if k == 'note':
            tr = st['transpose'] if node[1] < NOISE_BASE else 0    # (the noise's: raw)
            where = node[-1][0]
            idx, to = node[1] + tr, (node[3] + tr if node[3] else None)
            for x in (idx, to):
                if x is not None and x < NOISE_BASE and not LOWEST <= x <= HIGHEST:
                    raise SongError(f'{where}: {note_name(x)} (as played) is out of the driver\'s '
                                    f'notes, {note_name(LOWEST)}-{note_name(HIGHEST)}')
            if st['inst'] is None:
                raise SongError(f'{where}: a note before an instrument (@name)')
            ev.append(('note', (idx, to), node[2], (st['inst'], st['vol']), node[-1]))
        elif k == 'rest':
            ev.append(('rest', None, node[1], None, node[-1]))
        elif k == 'drum':
            ev.append(('drum', node[1], node[2], None, node[-1]))
        elif k == 'inst':
            st['inst'] = node[1]
            st['vol'] = song.instruments[node[1]].vol
        elif k == 'vol':
            st['vol'] = node[1]
        elif k == 'call':
            name = node[1]
            if name not in song.streams or name in CHANNELS:
                raise SongError(f'{node[-1][0]}: no phrase {name}')
            if name in calls:
                raise SongError(f'{node[-1][0]}: {name} calls itself')
            st['transpose'] += node[2]
            walk(song, song.streams[name], ev, st, depth, calls + (name,))
            st['transpose'] -= node[2]
        elif k == 'repeat':
            for _ in range(node[2]):
                walk(song, node[1], ev, st, depth + 1, calls)
        elif k == 'loop':
            ev.append(('loop', None, 0, (st['inst'], st['vol']), node[-1]))


def timeline(song, ch, end=None):
    """(events before the loop, events looped or None); end: given a dict,
    the instrument and volume at the end into it (inst, vol; loop: at the
    loop's label, (inst, vol))."""
    st = {'transpose': song.transpose if ch != 'N' else 0, 'inst': None, 'vol': None}
    nodes = song.streams.get(ch, [])
    if ch in song.shares:               # (another's data from its header's on, with its own)
        x, tr, inst, vol, _ = song.shares[ch]
        nodes, lead = shared_nodes(song, x)
        inst = inst or lead
        st.update(transpose=song.transpose + tr, inst=inst,
                  vol=vol if vol is not None else song.instruments[inst].vol if inst else None)
    ev = []
    walk(song, nodes, ev, st)
    if end is not None:
        end.update(inst=st['inst'], vol=st['vol'])
    for i, e in enumerate(ev):
        if e[0] == 'loop':
            if end is not None:
                end['loop'] = e[3]
            return ev[:i], ev[i + 1:]
    return ev, None


def shared_nodes(song, x):
    """Channel x's nodes as its data has them (after the instrument its
    header takes), and that instrument's name (None: none)."""
    nodes = song.streams[x]
    lead = leading_inst(nodes)
    if lead is None:
        return nodes, None
    return nodes[next(i for i, n in enumerate(nodes) if n is lead) + 1:], lead[1]


def steps_of(ev):
    return sum(e[2] for e in ev)


def check_bars(song, name, nodes, at=0, where=None):
    """The | between bars where a bar ends (a phrase's from its start)."""
    for node in nodes:
        k = node[0]
        if k == 'bar':
            if song.bar and (at - node[1]) % song.bar:
                raise SongError(f'{node[-1][0]}: {name}: a bar line {(at - node[1]) % song.bar} steps '
                                f'into a bar ({song.bar} steps a bar)')
        elif k in ('note', 'drum'):
            at += node[2]
        elif k == 'rest':
            at += node[1]
        elif k == 'call':
            if node[1] not in song.streams or node[1] in CHANNELS:
                raise SongError(f'{node[-1][0]}: no phrase {node[1]}')
            at += steps_in(song, song.streams[node[1]])
        elif k == 'repeat':
            for _ in range(node[2]):
                at = check_bars(song, name, node[1], at)
    return at


def steps_in(song, nodes, chain=()):
    n = 0
    for node in nodes:
        k = node[0]
        if k in ('note', 'drum'):
            n += node[2]
        elif k == 'rest':
            n += node[1]
        elif k == 'repeat':
            n += node[2] * steps_in(song, node[1], chain)
        elif k == 'call':
            if node[1] in chain or node[1] not in song.streams:
                raise SongError(f'{node[-1][0]}: {node[1]}: no phrase, or it calls itself')
            n += steps_in(song, song.streams[node[1]], chain + (node[1],))
    return n


def in_order(song, nodes):
    """The nodes as the driver first meets them (a repeat's body once)."""
    for n in nodes:
        if n[0] == 'repeat':
            yield from in_order(song, n[1])
        elif n[0] == 'call':
            yield from in_order(song, song.streams[n[1]])
        else:
            yield n


class Out:
    """A stream's bytes: ('label', name), ('db', byte), ('dw', name)."""
    def __init__(self):
        self.items = []
        self.open = None            # (the length of a note or hit just written without it)

    def label(self, name):
        self.items.append(('label', name))
        self.open = None            # (what follows a label is never a bare length)

    def db(self, *bs):
        for b in bs:
            self.items.append(('db', b & 0xFF))
        self.open = None

    def head(self, b, steps):
        """A note or a hit, its length the one before (the next byte not one)."""
        self.db(b)
        self.open = steps

    def again(self, steps):
        """A bare length: the note (or hit) before again, its envelopes from
        the start; right after a head the driver would take it for the
        head's length, so that is written first."""
        if self.open is not None:
            self.items.append(('db', self.open))
        self.db(steps)

    def dw(self, name):
        self.items.append(('dw', name))
        self.open = None


def contexts(song):
    """Per phrase: (its kind, the repeats' depth it starts from: its deepest
    call's, the calls it runs under at most, the transpositions it's
    played at): a phrase's first byte (the driver numbers a slot's repeat
    counts by their depth: an effect played again meets the counts it
    left)."""
    ctx = {}
    trs = {}

    def visit(nodes, kind, depth, calls, chain, tr):
        for n in nodes:
            if n[0] == 'repeat':
                visit(n[1], kind, depth + 1, calls, chain, tr)
            elif n[0] == 'call':
                name = n[1]
                if name not in song.streams or name in CHANNELS:
                    raise SongError(f'{n[-1][0]}: no phrase {name}')
                if name in chain:
                    raise SongError(f'{n[-1][0]}: {name} calls itself')
                k, d, c = ctx.get(name, (kind, 0, 0))
                if k != kind:
                    raise SongError(f'{n[-1][0]}: phrase {name} on both a tone channel and the noise channel')
                ctx[name] = (kind, max(d, depth), max(c, calls + 1))
                trs.setdefault(name, set()).add(tr + n[2])
                visit(song.streams[name], kind, depth, calls + 1, chain + (name,), tr + n[2])
    for c in CHANNELS:
        if c in song.streams:
            visit(song.streams[c], 'noise' if c == 'N' else 'tone', 0, 0, (),
                  song.transpose if c != 'N' else 0)
    return {name: v + (trs[name],) for name, v in ctx.items()}


def leading_inst(nodes):
    """A channel's instrument node the header takes (before any note), or None."""
    for n in nodes:
        if n[0] == 'inst':
            return n
        if n[0] not in ('bar', 'vol'):
            return None
    return None


def to_asm(out, head_label=None):
    """The stream as rasm source (head_label: the header's, the song table's)."""
    lines = []
    row = []

    def flush():
        if row:
            lines.append('        db ' + ','.join(f'#{b:02X}' for b in row))
            row.clear()
    for kind, x in out.items:
        if kind == 'db':
            row.append(x)
            if len(row) == 16:
                flush()
            continue
        flush()
        if kind == 'label':
            if head_label and x.endswith('_HEAD'):
                lines.append(f'{head_label}:')
            lines.append(f'{x}:')
        else:
            lines.append(f'        dw {x}')       # (a label, or a number)
    flush()
    return lines


def to_bytes(out, org):
    at, labels = org, {}
    for kind, x in out.items:
        if kind == 'label':
            labels[x] = at
        else:
            at += 1 if kind == 'db' else 2
    b = bytearray()
    for kind, x in out.items:
        if kind == 'db':
            b.append(x)
        elif kind == 'dw':
            b += struct.pack('<H', x if isinstance(x, int) else labels[x])
    return bytes(b), labels


# --- the check: what the driver reads against what the song says -----------------------------
def slots_of(song):
    """{channel: the driver's slot it plays in}: a song's 0-3, an effect's
    from its first slot on (EFFECTS)."""
    if song.effect is None:
        return dict(SONG_SLOTS)
    _, first, chans = EFFECTS[song.effect]
    return {c: first + i for i, (c, _) in enumerate(chans)}


def expected(song, horizon):
    """Per channel the song's events, (step, kind, what) from its start,
    to horizon ticks: {slot: events}."""
    out = {}
    tempo = song.tempo
    for c, k in slots_of(song).items():
        if c not in song.streams and c not in song.shares:
            continue
        pre, loop = timeline(song, c)
        ev, t = [], 0
        seq = pre
        while t < horizon:
            for e in seq:
                if t >= horizon:
                    break
                ev.append((t, e))
                t += e[2] * tempo
            if loop is None or not steps_of(loop):
                break
            seq = loop
        out[k] = ev
    return out


def describe(e):
    if e[0] == 'note':
        return note_name(e[1][0]) + (f'>{note_name(e[1][1])}' if e[1][1] else '') + f':{e[2]}'
    if e[0] == 'drum':
        return f'{e[1]}:{e[2]}'
    return f'r:{e[2]}'


def merge_rests_want(ev, noise, song):
    """As merge_rests: a silent drum (vol=15) a rest, as the driver's state
    reads it."""
    out = []
    for t, e in ev:
        if noise and e[0] == 'drum' and song.drums[e[1]].vol == 15:
            e = ('rest', None, e[2], None, e[-1])
        if e[0] == 'rest' and out and out[-1][1][0] == 'rest':
            continue
        out.append((t, e))
    return out


def play(built, cmd, ticks, rate=60, countdown=False):
    """The command on the model from a reset: the AY's registers per 60 Hz
    period (rate 48: one tick in five left out, as snd_irq in a race), the
    tick its song's first notes were read."""
    d = built.model()
    d.tick(0xFF)
    d.tick()
    d.tick()
    c = cmd if countdown or cmd not in SLOT_CMDS else TITLE_OF[cmd]
    frames, n = [], 0
    d.events.clear()
    start = d.now
    lights = countdown and cmd in SLOT_CMDS     # (the countdown at 60: the race loop after)
    while len(frames) < ticks:
        n += 1
        if lights and any(k < 4 for _, k, *_ in d.events):
            lights, n = False, 1
        if rate == 48 and n % 5 == 0 and not lights:
            frames.append(list(d.ay))
            continue
        d.tick(c)
        c = 0
        frames.append(list(d.ay))
    return frames, d, first_read(d, cmd), start


def first_read(d, cmd):
    """The tick the command's channels were first read (a song's slots 0-3,
    an effect's its own), or None."""
    slots = range(4) if cmd not in EFFECTS else [EFFECTS[cmd][1] + i for i in range(len(EFFECTS[cmd][2]))]
    return next((t for t, k, *_ in d.events if k in slots), None)


def ffmpeg():
    for p in (os.path.expanduser('~/bin/ffmpeg'), '/usr/bin/ffmpeg', '/usr/local/bin/ffmpeg'):
        if os.path.exists(p):
            return p
    return None


def to_mp3(wav_path):
    f = ffmpeg()
    if not f:
        print('music.py: no ffmpeg, no MP3')
        return None
    out = os.path.splitext(wav_path)[0] + '.mp3'
    subprocess.run([f, '-y', '-loglevel', 'error', '-i', wav_path, '-codec:a', 'libmp3lame',
                    '-q:a', '2', out], check=True)
    return out


# --- make's songs and effects ------------------------------------------------------------------------
def make_songs():
    """The songs make builds: SONG_81..SONG_84 as make takes them (from
    the environment, else the Makefile's ?=; empty: none, which make
    refuses) -> {cmd: path from the repo}."""
    text = open(os.path.join(REPO, 'Makefile')).read()
    out = {}
    for n in ('81', '82', '83', '84'):
        m = re.search(rf'^SONG_{n}\s*\?=[ \t]*(.*?)\s*$', text, re.M)
        p = os.environ.get(f'SONG_{n}', m.group(1) if m else '').strip()
        if p:
            out[int(n, 16)] = os.path.normpath(os.path.join(REPO, p))
    return out


def make_effects():
    """The effects make builds: EFFECTS as make takes it (from the
    environment, else the Makefile's ?=; empty: none, which make refuses)
    -> its path from the repo, or None."""
    m = re.search(r'^EFFECTS\s*\?=[ \t]*(.*?)\s*$', open(os.path.join(REPO, 'Makefile')).read(), re.M)
    p = os.environ.get('EFFECTS', m.group(1) if m else '').strip()
    return os.path.normpath(os.path.join(REPO, p)) if p else None


# --- the back end: our own driver's bytecode (tools/native/ay_model.py) ---------------------
# (make builds the game with it). The songs and effects compiled for
# src/native/sound.asm: notes a byte and their length, an instrument a
# byte, repeats $F5 n ... $F6, phrases $F7 / $F8 t, glides $FA to, the
# countdown $FB, its end $FC; a song's header its tempo, its instruments,
# its drums, its channels; an effect's its slots, what it mutes, gives back
# and silences (AY_HANDLERS), its channels. The tables (the periods, the
# driver's envelopes and vibratos by name) our table set's: the period
# table by formula and the instruments of instruments.inc.
#
# our table set (the user's choice of three designs, by ear: C): the notes
# at A4 = 440 Hz, each the fine period whose AY period (the driver's
# ay_period, rounded) is the nearest; the vibratos centred on the note;
# each drum its own noise's period, set at its hits
OURS = 'ours'
OURS_A4 = 440.0
INSTRUMENTS = os.path.join(HERE, 'music', 'instruments.inc')
# per effect: its first slot, the music's channels muted, unmuted, silenced
# (A 1, B 2, C 4, N 8), the noise's period 9 (as the game's sound was
# approved: the race's effects' handovers)
AY_HANDLERS = {0x85: (5, 6, 0, 12, 0), 0x86: (4, 15, 0, 12, 0), 0x87: (6, 4, 8, 12, 1),
               0x88: (6, 4, 8, 12, 1), 0x89: (5, 14, 0, 12, 0), 0x8A: (4, 15, 0, 12, 0),
               0x8C: (6, 12, 8, 12, 1), 0x8D: (5, 6, 0, 12, 0)}
AY_MAX_NOTE = 95
AY_INSTS = 16
_OUR_TABLES = []


def fine_of(hz):
    """A note's fine period: the one whose AY period (ay_period) is the
    nearest to the note's (of those, the nearest fine period to 3,579,545 /
    32 / f)."""
    import math
    exact = 3579545 / 32 / hz
    want = 1e6 / 16 / hz                # (the AY's 1 MHz / 16)
    return min(range(int(exact) - 4, int(exact) + 6),
               key=lambda p: (abs(math.log(ay_model.ay_period(p) / want)), abs(p - exact)))


def our_tables():
    """Our table set (OURS): its period table by formula (index 1 A2, A4 at
    OURS_A4; A2-G#8 as the front end takes them), the envelopes and
    vibratos of instruments.inc by the driver's names (VOL_NAMES,
    PITCH_NAMES)."""
    if not _OUR_TABLES:
        lib = instruments()
        periods = [0] + [fine_of(OURS_A4 * 2 ** ((i - 25) / 12)) for i in range(LOWEST, HIGHEST + 1)]
        envs = {n: lib[n, False] for n in VOL_NAMES}
        vibs = {n: lib[n, True] for n in PITCH_NAMES}
        _OUR_TABLES.append(ay_model.Tables(OURS, periods, MIDI_OF_1, envs, vibs))
    return _OUR_TABLES[0]


# instruments.inc's segments (its head tells them)
_N = r'-?\d+(?:\.\d+)?'
SEG_RE = re.compile(rf'^(?:(?P<v>{_N})(?::(?P<hn>\d+))?|(?P<a>{_N})>(?P<b>{_N}):(?P<rn>\d+)'
                    rf'|(?P<lo>{_N})?~(?P<f1>{_N})(?:>(?P<f2>{_N}))?:(?P<sn>\d+)/(?P<p1>{_N})(?:>(?P<p2>{_N}))?)$')


def seg_round(x):
    """The nearest whole number, a half away from 0."""
    from fractions import Fraction
    x = Fraction(x)
    return int(abs(x) + Fraction(1, 2)) * (-1 if x < 0 else 1)


def segments(tokens, where):
    """instruments.inc's segments -> the values a tick (rounded)."""
    from fractions import Fraction as Q
    out = []
    for tok in tokens:
        m = SEG_RE.match(tok)
        if not m:
            raise SongError(f'{where}: {tok}: a segment is v, v:n, a>b:n, a~b:n/p or ~d:n/p '
                            '(b, d and p may move: b1>b2, p1>p2)')
        g = m.groupdict()
        n = int(g['hn'] or g['rn'] or g['sn'] or 1)
        if n < 1 or g['rn'] and n < 2:
            raise SongError(f'{where}: {tok}: {n} ticks')
        if g['v'] is not None:
            out += [seg_round(Q(g['v']))] * n
        elif g['a'] is not None:
            a, b = Q(g['a']), Q(g['b'])
            out += [seg_round(a + (b - a) * i / (n - 1)) for i in range(n)]
        else:
            f1 = Q(g['f1'])
            f2 = Q(g['f2']) if g['f2'] is not None else f1
            p1 = Q(g['p1'])
            p2 = Q(g['p2']) if g['p2'] is not None else p1
            if min(p1, p2) < 2:
                raise SongError(f'{where}: {tok}: a swing\'s period is 2 ticks at least')
            ph = Q(0)
            for i in range(n):
                t = Q(i, n - 1) if n > 1 else Q(0)
                far = f1 + (f2 - f1) * t
                f = ph - int(ph)
                if g['lo'] is None:     # (around 0: up first)
                    tri = 4 * f if f <= Q(1, 4) else 2 - 4 * f if f <= Q(3, 4) else 4 * f - 4
                    out.append(seg_round(far * tri))
                else:                   # (from lo to far and back)
                    lo = Q(g['lo'])
                    tri = 2 * f if f <= Q(1, 2) else 2 - 2 * f
                    out.append(seg_round(lo + (far - lo) * tri))
                ph += 1 / (p1 + (p2 - p1) * t)
    return out


_INSTRUMENTS = {}


def instruments(path=None):
    """instruments.inc's envelopes and vibratos -> {(name, pitch): (prefix,
    cycle)}, each of the driver's names (VOL_NAMES, PITCH_NAMES) there, no
    other."""
    import ay_model                     # noqa: E402
    path = path or INSTRUMENTS
    if path in _INSTRUMENTS:
        return _INSTRUMENTS[path]
    lib = {}
    for ln, raw in enumerate(open(path), 1):
        where = f'{os.path.basename(path)}:{ln}'
        line = re.sub(r'(^|\s)#.*$', '', raw).strip()
        if not line:
            continue
        word, *args = line.split()
        if word not in ('envelope', 'vibrato') or len(args) < 3:
            raise SongError(f'{where}: envelope|vibrato NAME segments... hold|stop|loop [k]')
        pitch = word == 'vibrato'
        name, rest = args[0], args[1:]
        to = None
        if rest[-2:-1] == ['loop'] and rest[-1].isdigit():
            end, to, toks = 'loop', int(rest[-1]), rest[:-2]
        else:
            end, toks = rest[-1], rest[:-1]
        if end not in ('hold', 'stop', 'loop'):
            raise SongError(f'{where}: it ends with hold, stop or loop [k]')
        vals = segments(toks, where)
        lo, hi = (-64, 64) if pitch else (0, 15)
        if not vals or any(not lo <= v <= hi for v in vals):
            raise SongError(f'{where}: {"a vibrato" if pitch else "an envelope"}\'s values are {lo}-{hi}')
        if end == 'loop':
            to = to or 0
            if to >= len(vals):
                raise SongError(f'{where}: loop {to}: past its {len(vals)} ticks')
            seq = vals[:to], vals[to:]
        elif end == 'stop' and not pitch:
            seq = vals, [15]
        else:
            seq = vals, [vals[-1]]
        if len(ay_model.env_bytes(*seq, pitch=pitch)) > 255:
            raise SongError(f'{where}: too long (the driver counts its place in a byte)')
        names = PITCH_NAMES if pitch else VOL_NAMES
        if name not in names:
            raise SongError(f'{where}: {name}: not one of the driver\'s names ({", ".join(names)})')
        if (name, pitch) in lib:
            raise SongError(f'{where}: {name} twice')
        lib[name, pitch] = seq
    for names, pitch in ((VOL_NAMES, False), (PITCH_NAMES, True)):
        missing = [n for n in names if (n, pitch) not in lib]
        if missing:
            raise SongError(f'{os.path.basename(path)}: no {"vibrato" if pitch else "envelope"} '
                            + ', '.join(missing))
    _INSTRUMENTS[path] = lib
    return lib


def ay_seq(e, pitch, tables):
    """An envelope (a vibrato) as its values a tick: (prefix, cycle for
    good), None for none: the driver's by name from the table set, the
    song's own from its values and its end."""
    if e is None:
        return None
    if isinstance(e, str):
        return (tables.vibratos if pitch else tables.envelopes)[e]
    v = list(e.values)
    if e.end == 'loop':
        return v[:e.to], v[e.to:]
    if e.end == 'stop' and not pitch:
        return v, [15]
    return v, [v[-1]]                   # (hold; a vibrato's stop holds too)


class AyLib:
    """Envelopes and vibratos as the driver's bytes, each once (labels
    prefix E1..., V1...)."""
    def __init__(self, prefix):
        self.prefix, self.data = prefix, {}

    def label(self, seq, pitch):
        if seq is None:
            return 0
        import ay_model                 # noqa: E402
        key = (ay_model.env_bytes(*seq, pitch=pitch), pitch)
        if key not in self.data:
            self.data[key] = f'{self.prefix}{"V" if pitch else "E"}{len(self.data) + 1}'
        return self.data[key]

    def emit(self, o):
        for (data, _), lab in self.data.items():
            o.label(lab)
            o.db(*data)

    def size(self):
        return sum(len(d) for d, _ in self.data)


class AyCompiler:
    """A song's (an effect's) streams in the driver's bytecode; its
    instruments (16 at most) and drums numbered as they're first met (an
    effect's instruments: the set's, insts shared), envelopes in lib."""
    def __init__(self, song, cmd, lib, tables, insts=None):
        self.song, self.cmd, self.lib, self.tables = song, cmd, lib, tables
        self.prefix = f'AY{cmd:02X}_'
        self.out = Out()
        self.ctx = contexts(song)
        self.phrases = {name: f'{self.prefix}P{i + 1}' for i, name in enumerate(self.ctx)}
        self.insts = insts if insts is not None else []    # [(env, vib, vol)]
        self.drums = []                 # [(env, vol, the noise's period)]
        self._n = 0

    def iv(self, inst):
        """An instrument's envelope and vibrato as the driver has them (labels or 0)."""
        return (self.lib.label(ay_seq(inst.env, False, self.tables), False),
                self.lib.label(ay_seq(inst.vib, True, self.tables), True))

    def inst_index(self, iv, vol, where='here'):
        key = iv + (vol,)
        if key not in self.insts:
            if len(self.insts) == AY_INSTS:
                raise SongError(f'{where}: more than {AY_INSTS} instruments ({"the set" if self.song.effect else "the song"}'
                                ': $E0-$EF; those alike in envelope, vibrato and volume count once)')
            self.insts.append(key)
        return self.insts.index(key)

    def drum_index(self, d):
        key = (self.lib.label(ay_seq(d.env, False, self.tables), False), d.vol, d.rate)
        if key not in self.drums:
            if len(self.drums) == AY_MAX_NOTE:
                raise SongError(f'more than {AY_MAX_NOTE} drums')
            self.drums.append(key)
        return self.drums.index(key) + 1

    def unknown(self, st):
        st.update(note=None, dur=None, iv=None, vol=None)

    def label(self, what):
        self._n += 1
        return f'{self.prefix}{what}{self._n}'

    def compile(self):
        """A song: its header (tempo, instruments, drums, its four channels'
        data and transpositions), its channels, phrases, tables."""
        song, o, p = self.song, self.out, self.prefix
        chans = [c for c in CHANNELS if c in song.streams or (c == 'A' and self.cmd in SLOT_CMDS)]
        o.label(p + 'HEAD')
        o.db(song.tempo)
        o.dw(p + 'INST')
        o.dw(p + 'DRUMS')
        for c in CHANNELS:
            o.dw(p + c if c in chans else 0)
        o.db(*((song.transpose if c != 'N' else 0) for c in CHANNELS))
        for c in chans:
            nodes = song.streams.get(c, [])
            st = {'kind': 'drums' if c == 'N' else 'tone', 'stream': c}
            self.unknown(st)
            st.update(iv=(0, 0), vol=15)        # (a song's slot at its start)
            o.label(p + c)
            if c == 'A' and self.cmd in SLOT_CMDS:
                o.db(0xFB)              # (the race: the countdown first; the title's $8E-$90 skip it)
            self.stream(nodes, st, lead=leading_inst(nodes) is not None)
            if any(n[0] == 'loop' for n in nodes):
                self.restore(c)
                o.db(0xF4)
                o.dw(p + c + '_LOOP')
            else:
                o.db(*((0xF2, GIVE_OWN['N']) if c == 'N' else (0xF1,)))
        self.phrase_bodies()
        o.label(p + 'INST')
        for env, vib, vol in self.insts:
            o.dw(env)
            o.dw(vib)
            o.db(vol)
        o.label(p + 'DRUMS')
        for env, vol, rate in self.drums:
            assert 1 <= rate <= 31, rate        # (0 is no drum's: the driver's tone C's, $F3 0's)
            o.dw(env)
            o.db(vol, rate)
        return o

    def phrase_bodies(self):
        o = self.out
        for name, (kind, _, _, _) in self.ctx.items():
            st = {'kind': 'drums' if kind == 'noise' and self.song.effect is None else
                  'noise' if kind == 'noise' else 'tone', 'stream': name}
            self.unknown(st)
            o.label(self.phrases[name])
            o.db(self.ctx[name][1])     # (its repeats' depth: its deepest call's)
            self.stream(self.song.streams[name], st)
            o.db(0xF9)

    def restore(self, c):
        """What a channel sets again before it jumps back to its loop: the
        loop's instrument (its envelope, vibrato) and volume, where they
        differ at the end and a note plays before the loop's part sets
        them (loop_restore's)."""
        song, o = self.song, self.out
        nodes = song.streams.get(c, [])
        at = next((i for i, n in enumerate(nodes) if n[0] == 'loop'), None)
        if c == 'N' and song.effect is None or at is None:
            return
        seen = set()
        for n in in_order(song, nodes[at + 1:]):
            if n[0] == 'note':
                break
            seen.add(n[0])
        else:
            return
        if 'inst' in seen:
            return
        st = {}
        timeline(song, c, st)
        (name, vol), now = st['loop'], song.instruments[st['inst']]
        inst = song.instruments[name]
        if self.iv(inst) != self.iv(now):
            o.db(0xE0 + self.inst_index(self.iv(inst), inst.vol))
            if 'vol' not in seen and vol != inst.vol:
                o.db(0xF0, vol)
        elif 'vol' not in seen and vol != st['vol']:
            o.db(0xF0, vol)

    def stream(self, nodes, st, skip=False, lead=False):
        """skip: the leading instrument the header's (an effect's); lead: a
        song's channel's, the volumes before it left out (it sets its own)."""
        o, song = self.out, self.song
        for node in nodes:
            k = node[0]
            where = node[-1][0]
            if k == 'bar':
                continue
            if k == 'inst':
                if st['kind'] == 'drums':
                    raise SongError(f'{where}: an instrument on the noise channel (drums carry theirs)')
                if skip:
                    skip = lead = False
                    continue
                skip = lead = False
                inst = song.instruments[node[1]]
                iv = self.iv(inst)
                if (iv, inst.vol) != (st['iv'], st['vol']):
                    o.db(0xE0 + self.inst_index(iv, inst.vol, where))
                    st['iv'], st['vol'] = iv, inst.vol
                continue
            if k == 'vol' and (skip or lead):
                continue
            skip = lead = False
            if k == 'vol':
                if st['kind'] == 'drums':
                    raise SongError(f'{where}: v on the noise channel (drums carry their volume)')
                if node[1] != st['vol']:
                    o.db(0xF0, node[1])
                    st['vol'] = node[1]
            elif k == 'note':
                if (node[1] >= NOISE_BASE) != (st['kind'] == 'noise') or st['kind'] == 'drums':
                    raise SongError(f'{where}: ' + ('the noise\'s rate (n1-n31) off the noise channel'
                                                     if node[1] >= NOISE_BASE else 'a note on the noise channel'))
                self.note(node, st)
            elif k == 'rest':
                self.rest(node[1], st)
            elif k == 'drum':
                if st['kind'] != 'drums':
                    raise SongError(f'{where}: a drum ({node[1]}) off the noise channel')
                self.drum(song.drums[node[1]], node[2], st, where)
            elif k == 'call':
                if self.ctx[node[1]][0] != ('noise' if st['kind'] != 'tone' else 'tone'):
                    raise SongError(f'{where}: phrase {node[1]} on both a tone channel and the noise channel')
                if node[2]:
                    o.db(0xF8, node[2])
                else:
                    o.db(0xF7)
                o.dw(self.phrases[node[1]])
                self.unknown(st)
            elif k == 'repeat':
                o.db(0xF5, node[2])
                self.unknown(st)
                self.stream(node[1], st)
                o.db(0xF6)
            elif k == 'loop':
                o.label(self.prefix + st['stream'] + '_LOOP')
                self.unknown(st)

    def note(self, node, st):
        o = self.out
        idx, steps, to = node[1], node[2], node[3]
        where = node[-1][0]
        noise = st['kind'] == 'noise'
        if steps > MAX_STEPS:
            raise SongError(f'{where}: a note of {steps} steps: at most {MAX_STEPS} '
                            '(play it again, or a longer tempo)')
        ticks = steps * self.song.tempo
        b, t = ((self.tables.noise_fine(x - NOISE_BASE) if noise else x) if x is not None else None
                for x in (idx, to))
        for x, y in ((b, idx), (t, to)):
            if x is not None and not 1 <= x <= AY_MAX_NOTE:
                raise SongError(f'{where}: {note_name(y)} as written is out of the driver\'s bytes '
                                f'({note_name(1)}-{note_name(AY_MAX_NOTE)}: transpose the song instead)')
        if t is not None:
            if ticks < 2:
                raise SongError(f'{where}: a slide of {ticks} ticks: at least 2')
            o.db(0xFA, t)
            if st['dur'] != ticks:
                o.db(0x80 + b, steps)
            else:
                o.head(0x80 + b, steps)
        elif st['note'] == ('n', b):
            o.again(steps)
        elif st['dur'] != ticks:
            o.db(0x80 + b, steps)
        else:
            o.head(0x80 + b, steps)
        st['note'], st['dur'] = ('n', b), ticks

    def rest(self, steps, st):
        while steps:
            n = min(steps, MAX_STEPS)
            steps -= n
            ticks = n * self.song.tempo
            if st['note'] == ('r',):
                self.out.again(n)
            elif st['dur'] != ticks:
                self.out.db(0x80, n)
            else:
                self.out.head(0x80, n)
            st['note'], st['dur'] = ('r',), ticks

    def drum(self, d, steps, st, where):
        o = self.out
        if steps > MAX_STEPS:
            raise SongError(f'{where}: a drum of {steps} steps: at most {MAX_STEPS} (then rests)')
        ticks = steps * self.song.tempo
        k = self.drum_index(d)
        if st['note'] == ('d', k):
            o.again(steps)
        elif st['dur'] != ticks:
            o.db(0x80 + k, steps)
        else:
            o.head(0x80 + k, steps)
        st['note'], st['dur'] = ('d', k), ticks


class AyEffectCompiler(AyCompiler):
    """An effect: its header (its slots, what it mutes, gives back and
    silences: AY_HANDLERS; its tempo; the set's instruments; per channel
    its output, data, transposition, instrument, volume), a channel left
    out its end alone, one playing another's (=X) X's data."""
    def compile(self):
        song, o, p = self.song, self.out, self.prefix
        first, mute, unmute, silence, nine = AY_HANDLERS[self.cmd]
        _, slot, chans = EFFECTS[self.cmd]
        assert slot == first
        # (the masks the driver takes a bit at a time while any are left:
        # past the music's four they'd write the effects' slots, the AY's)
        assert all(0 <= m <= 15 for m in (mute, unmute, silence)), (self.cmd, mute, unmute, silence)
        assert all(e == 0x80 or 0 < e <= 15 for _, e in chans if isinstance(e, int))
        # (an effect's noise in slot 6: the drums' hits leave its rate alone,
        # sound.asm hit_set, ay_model.event)
        assert all(first + j == 6 for j, (c, _) in enumerate(chans) if c == 'N'), self.cmd
        o.label(p + 'HEAD')
        o.db(first, len(chans), mute, unmute, silence, nine, song.tempo)
        o.dw('AYFX_INST')
        heads = {}
        for c, end in chans:
            if c in song.shares:
                x, tr, name, vol, _ = song.shares[c]
                lead = shared_nodes(song, x)[1]
                inst = song.instruments[name or lead] if name or lead else None
                data, trans = x, song.transpose + tr
                vol = (inst.vol if inst else 15) if vol is None else vol
            elif c in song.streams:
                lead = leading_inst(song.streams[c])
                inst = song.instruments[lead[1]] if lead else None
                data, trans = c, song.transpose if c != 'N' else 0
                vol = inst.vol if inst else 15
            else:
                inst, data, trans, vol, lead = None, c, 0, 15, None
            iv = self.iv(inst) if inst else (0, 0)
            o.db(OUT[c])
            o.dw(p + data)
            o.db(trans & 0xFF, self.inst_index(iv, inst.vol) if inst else 0xFF, vol)
            heads[c] = (iv, vol, lead if c in song.streams else None)
        for c, end in chans:
            if c in song.shares:
                continue                # (its header has another's data)
            o.label(p + c)
            if c not in song.streams:
                o.db(0xF2, GIVE_OWN[c] if end in ('go', 'loop') else end)
                continue
            st = {'kind': 'noise' if c == 'N' else 'tone', 'stream': c}
            self.unknown(st)
            iv, vol, lead = heads[c]
            st.update(iv=iv, vol=vol)
            for s, (x, _, _, _, _) in song.shares.items():
                if x == c:              # (what another's header sets otherwise: set again)
                    if heads[s][0] != iv:
                        st['iv'] = None
                    if heads[s][1] != vol:
                        st['vol'] = None
            if c == 'N':
                o.db(0xF3, 0)           # (the noise's period: its notes')
            self.stream(song.streams[c], st, skip=lead is not None)
            if end == 'loop':
                self.restore(c)
                o.db(0xF4)
                o.dw(p + c + '_LOOP')
            elif end == 'go':
                o.db(0xFC)              # (the countdown's end: the race's song on)
            else:
                o.db(0xF2, end)
        self.phrase_bodies()
        return o


def ay_depths(song, name):
    """The repeats' depth and the calls a channel nests at most, as the
    driver plays it (a phrase's repeats from its depth: contexts', the
    deepest of its calls)."""
    ctx = contexts(song)

    def visit(nodes, r, c, chain):
        top = (r, c)
        for n in nodes:
            if n[0] == 'repeat':
                x = visit(n[1], r + 1, c, chain)
                top = max(top[0], x[0]), max(top[1], x[1])
            elif n[0] == 'call' and n[1] not in chain:
                x = visit(song.streams[n[1]], ctx[n[1]][1], c + 1, chain + (n[1],))
                top = max(top[0], x[0]), max(top[1], x[1])
        return top
    return visit(song.streams.get(name, []), 0, 0, ())


def ay_checks(song, cmd):
    """The back end's own limits: the repeats and calls a slot keeps, a
    loop that takes time; the countdown's 240 ticks (the front end's
    checks: walk, check_bars)."""
    import ay_model                     # noqa: E402
    for c in CHANNELS:
        if c in song.streams or c in song.shares:
            pre, loop = timeline(song, c)
            if loop is not None and not steps_of(loop):
                where = next(n for n in song.streams[c] if n[0] == 'loop')[-1][0]
                raise SongError(f'{where}: channel {c}: nothing after loop takes time (a note, a rest, '
                                'a drum): the driver would go round it forever')
            if song.effect == COUNTDOWN and steps_of(pre) * song.tempo != COUNTDOWN_TICKS:
                raise SongError(f'{song.lines.get(c) or song.shares[c][4]}: ${cmd:02X} (countdown): channel {c} '
                                f'{steps_of(pre) * song.tempo} ticks, not {COUNTDOWN_TICKS} (the lights: '
                                'the race\'s song starts at its end)')
            if c in song.streams:
                check_bars(song, c, song.streams[c])
                r, k = ay_depths(song, c)
                if r > ay_model.RSTK or k > ay_model.CSTK:
                    raise SongError(f'{song.lines[c]}: channel {c}: repeats {r} deep, phrases {k} deep: '
                                    f'the driver keeps {ay_model.RSTK} and {ay_model.CSTK}')
    for n in song.streams:
        if n not in CHANNELS:
            check_bars(song, n, song.streams[n])


class AyBuilt:
    """Songs and effects compiled for our own driver, with
    a table set: per command its bytes (a race song's whole, with its
    instruments, drums, envelopes: the slot's), the resident ones' ($84,
    the effects: one table of instruments for the set) envelopes together."""
    def __init__(self, songs, effects=None, tables=None):
        self.songs, self.effects = songs, effects or {}
        self.tables = tables or our_tables()
        self.res = AyLib('AYR_')
        self.fx_insts = []
        self.out, self.libs = {}, {}
        for c, s in sorted(songs.items()):
            ay_checks(s, c)
            lib = AyLib(f'AY{c:02X}_') if c in SLOT_CMDS else self.res
            comp = AyCompiler(s, c, lib, self.tables)
            self.out[c] = comp.compile()
            if c in SLOT_CMDS:
                lib.emit(self.out[c])   # (its envelopes with it, in the slot)
            self.libs[c] = comp
        for c, s in sorted(self.effects.items()):
            ay_checks(s, c)
            comp = AyEffectCompiler(s, c, self.res, self.tables, self.fx_insts)
            self.out[c] = comp.compile()
            self.libs[c] = comp
        self.place()

    def size(self, cmd):
        return sum({'db': 1, 'dw': 2}.get(k, 0) for k, _ in self.out[cmd].items)

    def env_size(self):
        """The resident envelopes' and the effects' instruments' bytes."""
        return self.res.size() + (5 * len(self.fx_insts) if self.effects else 0)

    def resident(self):
        """$84, the effects, their instruments, the resident envelopes as one
        stream (sound_data.asm's)."""
        o = Out()
        for c in sorted(self.out):
            if c not in SLOT_CMDS:
                o.items += self.out[c].items
        if self.effects:
            o.label('AYFX_INST')
            for env, vib, vol in self.fx_insts:
                o.dw(env)
                o.dw(vib)
                o.db(vol)
        self.res.emit(o)
        return o

    PERIODS_AT = 0x3000

    def place(self, base=0x4000, slot=None):
        """The image the model plays: the resident from base, each race
        song at its own place (the game's one slot: tools/native/sound.py;
        slot: each there, the labels as the game has them, the image the
        last's), the period table at PERIODS_AT."""
        self.mem = bytearray(0x10000)
        per = self.tables.periods
        self.mem[self.PERIODS_AT:self.PERIODS_AT + 2 * len(per)] = b''.join(struct.pack('<H', p) for p in per)
        data, self.labels = to_bytes(self.resident(), base)
        self.mem[base:base + len(data)] = data
        self.cmds = {}
        for c in self.out:
            if c in SLOT_CMDS:
                at = slot or 0x8000 + 0x2000 * (c - 0x81)
                data, labels = to_bytes(self.out[c], at)
                self.mem[at:at + len(data)] = data
                self.labels.update(labels)
            self.cmds[c] = self.labels[f'AY{c:02X}_HEAD']
        for c, t in TITLE_OF.items():
            if c in self.cmds:
                self.cmds[t] = self.cmds[c]

    def model(self):
        return ay_model.Driver(bytearray(self.mem), dict(self.cmds), self.PERIODS_AT)

    def env_at(self, cmd, e, pitch):
        """Where the model has an envelope (a vibrato) cmd's channels take (0: none)."""
        lab = self.libs[cmd].lib.label(ay_seq(e, pitch, self.tables), pitch)
        return self.labels[lab] if lab else 0


def ay_period_of(built, i):
    """A note's fine period in the table set (a noise note's: its own, the
    first whose AY period is it)."""
    if i >= NOISE_BASE:
        return built.tables.noise_fine(i - NOISE_BASE)
    return built.tables.periods[i]


def ay_score_check(song, built, cmd, drv, start):
    """The song on our driver's model: its reads (drv.events, from tick
    start) against the song's events: each note's time, period, its
    glide's end, length, instrument (envelope, vibrato, volume); each
    drum's, the noise's period at it; none more (a channel without a loop
    stopped after its end)."""
    horizon = drv.now - start
    want = expected(song, horizon - 1)
    got = {}
    for t, k, ev, ln, env, vib, vol, to, noise in drv.events:
        if t >= start:
            got.setdefault(k, []).append((t - start, ev, ln, env, vib, vol, to, noise))
    names = {k: c for c, k in slots_of(song).items()}
    comp = built.libs[cmd]
    bad = []
    for k, ev in want.items():
        c = names[k]
        drums = k == 3 and song.effect is None
        g = []
        for x in got.get(k, []):        # (rests in a row as one; a silent drum a rest)
            rest = x[1][0] == 'r' or drums and x[5] == 15
            if rest and g and g[-1][1]:
                continue
            g.append((x, rest))
        g = [x for x, _ in g]
        w = merge_rests_want(ev, drums, song)
        for i, (t, e) in enumerate(w):
            if i >= len(g):
                bad.append(f'channel {c}: the driver stops before {describe(e)} at tick {t}')
                break
            gt, gev, ln, env, vib, vol, to, noise = g[i]
            msg = None
            if gt != t:
                msg = f'at tick {gt}, not {t}'
            elif e[0] == 'rest':
                if gev[0] != 'r' and not (drums and vol == 15):
                    msg = 'not silent'
            elif e[0] == 'note':
                idx, slide = e[1]
                inst = song.instruments[e[3][0]]
                want_i = (built.env_at(cmd, inst.env, False), built.env_at(cmd, inst.vib, True), e[3][1])
                if gev[0] != 'n' or gev[1] != ay_period_of(built, idx):
                    msg = f'its period {gev}, not {ay_period_of(built, idx)} ({note_name(idx)})'
                elif (to if slide is not None else None) != (ay_period_of(built, slide) if slide is not None
                                                             else None):
                    msg = f'its glide\'s end {to}'
                elif (env, vib, vol) != want_i:
                    msg = f'its instrument {(env, vib, vol)}, not {want_i}'
            elif e[0] == 'drum':
                d = song.drums[e[1]]
                want_d = (comp.drum_index(d), built.env_at(cmd, d.env, False), d.vol)
                if (gev[0], gev[1:]) != ('d', (want_d[0],)) or (env, vol) != want_d[1:]:
                    msg = f'its drum {gev}, envelope, volume {(env, vol)}, not {want_d}'
                elif noise != d.rate:
                    msg = f'the noise\'s period {noise}, not {d.rate}'
            if msg is None and e[0] != 'rest' and ln != e[2] * song.tempo:
                msg = f'{ln} ticks long, not {e[2] * song.tempo}'
            if msg:
                bad.append(f'channel {c}: {describe(e)} (tick {t}, {e[-1][0]}): {msg}')
                break
        else:
            pre, loop = timeline(song, c)
            end = steps_of(pre) * song.tempo
            if len(g) > len(w) and (g[len(w)][0] < horizon - 1 or loop is None and g[len(w)][0] >= end):
                gt, gev = g[len(w)][:2]
                bad.append(f'channel {c}: the driver plays more than the song: {gev} at tick {gt}'
                           + (f' (the song ends at {end})' if loop is None else ''))
            elif loop is None and end < horizon - 1 and drv.s[k].on:
                bad.append(f'channel {c}: the driver plays on past the song\'s end at tick {end} '
                           f'(still on at {horizon - 1})')
    return bad


def ay_effect_ticks(built, cmd, limit=3000):
    """The ticks an effect plays alone on the model, from its command till
    its slots are all off (None: on at limit, a loop)."""
    d = reset(built)
    slots = [EFFECTS[cmd][1] + i for i in range(len(EFFECTS[cmd][2]))]
    for t in range(limit):
        d.tick(cmd if t == 0 else 0)
        if not any(d.s[k].on for k in slots):
            return t
    return None


def ay_effect_ends(built, cmd, ticks):
    """The effect over a race song (the title's $8F), with none of the
    music's held and with all four held by another effect: at its end
    the music's channels muted as its header and its channels' ends say
    (AY_HANDLERS, EFFECTS: its ends give back what they declare, no
    more), the noise's period set back where the noise was given back,
    its slots off -> what's wrong."""
    first, mute, unmute, silence, nine = AY_HANDLERS[cmd]
    bad = []
    for held in (False, True):
        d = reset(built)
        d.tick(0x8F)
        for _ in range(30):
            d.tick()
        if held:
            for k in range(4):
                d.s[k].muted = True
        noise0 = d.noise
        d.tick(cmd)
        for _ in range(ticks + 1):
            d.tick()
        want = {k for k in range(4) if held} | {k for k in range(4) if mute >> k & 1}
        want -= {k for k in range(4) if unmute >> k & 1}
        noise = 9 if nine else noise0
        song = built.effects[cmd]
        for c, end in EFFECTS[cmd][2]:
            if c not in song.streams and c not in song.shares:
                m = GIVE_OWN[c] if end in ('go', 'loop') else end
            else:
                m = 0x80 if end == 'go' else end if isinstance(end, int) else 0
            want -= set(range(4)) if m == 0x80 else {k for k in range(4) if m >> k & 1}
            if m != 0x80 and m & 8:
                noise = 9
        got = {k for k in range(4) if d.s[k].muted}
        what = ' (another effect holding the music\'s four)' if held else ''
        on = [k for k in range(4, 7) if d.s[k].on]
        if on:
            bad.append(f'its slots {on} still on{what}')
        if got != want:
            bad.append(f'the music\'s channels muted after it: {"".join(CHANNELS[k] for k in sorted(got)) or "none"}, '
                       f'its ends say {"".join(CHANNELS[k] for k in sorted(want)) or "none"}{what}')
        if d.noise != noise:
            bad.append(f'the noise\'s period {d.noise} after it, not {noise}{what}')
    return bad


def ay_countdown_start(built):
    """The tick the race's song ($82, its countdown first) reads its first
    note, from its command, and the countdown's slots still on then."""
    d = reset(built)
    d.events.clear()
    for t in range(COUNTDOWN_TICKS + 60):
        d.tick(0x82 if t == 0 else 0)
        if any(k < 4 for _, k, *_ in d.events):
            return t, [k for k in range(4, 7) if d.s[k].on]
    return None, []


def ay_heard_noise(built, cmd, song, ticks):
    """heard_noise on our driver's model: each tick the noise as the AY has
    it against the file's nK (a note's, a sweep's between its two, none in
    a rest)."""
    if 'N' not in song.streams:
        return []
    want = expected(song, ticks)[slots_of(song)['N']]
    d = reset(built)
    for t in range(ticks):
        d.tick(cmd if t == 0 else 0)
        e = next((e for at, e in reversed(want) if at <= t), None)
        if (d.ay[7] & 0x38) == 0x38:
            continue
        if e is None or e[0] != 'note':
            return [f'channel N at tick {t}: the noise heard (period {d.ay[6]}) in a rest']
        a, b = (x - NOISE_BASE for x in (e[1][0], e[1][1] or e[1][0]))
        hi = 31 if song.instruments[e[3][0]].vib else max(a, b)
        if not min(a, b) <= d.ay[6] <= hi:
            return [f'channel N at tick {t}: the AY\'s noise period {d.ay[6]}, not the file\'s '
                    f'{describe(e)} ({e[-1][0]})']
    return []


def ay_check_effects(fx, built=None):
    """The effects on our driver's model: each effect alone as the file says
    (ay_score_check, ay_heard_noise), at its end the music's channels and
    the noise's period as its ends declare (ay_effect_ends), the
    countdown's song at tick 241 with the countdown over ->
    (lines, what's wrong)."""
    built = built or AyBuilt({0x82: test_race()}, fx)
    lines, bad = [], []
    for cmd in sorted(fx):
        song = fx[cmd]
        name, _, chans = EFFECTS[cmd]
        n = ay_effect_ticks(built, cmd)
        has = ' '.join(c if c in song.streams or c in song.shares else f'({c})' for c, _ in chans)
        lines.append(f'${cmd:02X} {name:13} {has:7} {built.size(cmd):4} bytes, '
                     + (f'{n} ticks' if n is not None else 'loops'))
        total, loop = length(song)
        ticks = (total + (loop or 0)) * song.tempo + 60
        _, drv, first, _ = play(built, cmd, ticks, 60)
        errs = ay_score_check(song, built, cmd, drv, first) if first is not None else ['the driver read no note']
        errs += ay_heard_noise(built, cmd, song, ticks)
        if n is not None:
            errs += ay_effect_ends(built, cmd, n)
        bad += [f'${cmd:02X}: {e}' for e in errs]
    if COUNTDOWN in fx:
        a, on = ay_countdown_start(built)
        lines.append(f'the race\'s song after the countdown at tick {a} (its end\'s: {COUNTDOWN_TICKS + 1})')
        if a != COUNTDOWN_TICKS + 1:
            bad.append(f'the countdown: the race\'s song at tick {a}, not {COUNTDOWN_TICKS + 1}')
        if on:
            bad.append(f'the countdown: its slots {on} still on as it turns the race\'s song on')
    return lines, bad


def ay_sizes(songs, effects):
    """Per command its bytes (the race songs' with their instruments, drums
    and envelopes; $84's and the effects' resident envelopes and the set's
    instruments apart) -> lines."""
    built = AyBuilt(songs, effects)
    out = []
    for c in sorted(built.out):
        what = EFFECTS[c][0] if c in EFFECTS else (songs[c].title or os.path.basename(songs[c].path))
        out.append(f'${c:02X} {what:16} {built.size(c):5} bytes')
    out.append(f'resident envelopes, instruments: {built.env_size():5} bytes')
    return out


def ay_room(songs=None, fx_path=None, driver=None):
    """C6's bytes left with our own driver (src/native/sound.asm; driver: its
    text another, in the temporary copy only) and make's songs and effects
    (songs: {cmd: path} in their place), the sound built as make builds it
    (sound.py, rasm) -> (bytes left: < 0 over, rasm's own words if it
    refuses it for another reason, else None)."""
    src = os.path.join(REPO, 'src', 'native')
    files = dict(make_songs())
    files.update(songs or {})
    fx_path = fx_path or make_effects()
    import sound                # noqa: E402
    with tempfile.TemporaryDirectory() as tmp:
        old = sys.stdout
        sys.stdout = open(os.devnull, 'w')
        try:
            sound.main(tmp, *(f'{c:02x}={p}' for c, p in files.items()),
                       *([f'fx={fx_path}'] if fx_path else []))
        finally:
            sys.stdout.close()
            sys.stdout = old
        text = driver if driver is not None else open(os.path.join(src, 'sound.asm')).read()
        open(os.path.join(tmp, 'sound.asm'), 'w').write(text.replace('        assert snd_end <= SND_SLOT\n', ''))
        r = subprocess.run(['rasm', os.path.join(tmp, 'sound.asm'), '-I', src, '-I', tmp, '-ob',
                            os.path.join(tmp, 'sound.bin'), '-s', '-os', os.path.join(tmp, 'sound.sym')],
                           capture_output=True, text=True, cwd=tmp)
        if not os.path.exists(os.path.join(tmp, 'sound.bin')):
            words = [ln for ln in re.sub(r'\x1b\[[0-9;]*m', '', r.stdout + r.stderr).splitlines()
                     if 'error' in ln.lower() or ln.startswith('[')]
            return None, '\n'.join(words) or 'rasm refuses it'
        sym = {}
        for ln in open(os.path.join(tmp, 'sound.sym')):
            f = ln.split()
            if len(f) >= 2 and f[1].startswith('#'):
                sym[f[0].upper()] = int(f[1][1:], 16)
    return slot_layout()[0] - sym['SND_END'], None


def room_says(left):
    """ay_room's bytes left in words."""
    return (f'the sound\'s bank (C6): {left} bytes left' if left >= 0 else
            f'TOO BIG: {-left} bytes over the sound\'s room in C6')


def cmd_room():
    """music.py room: C6's room as make builds the sound."""
    try:
        left, words = ay_room()
    except (SongError, SystemExit) as e:
        raise SystemExit(f'music.py room: {e}') from None
    if words:
        raise SystemExit(f'music.py room: rasm refuses the sound for another reason than its room:\n{words}')
    print('music.py room: ' + room_says(left) + '; the songs '
          + ', '.join(f'${c:02X} {os.path.basename(p)}' for c, p in sorted(make_songs().items()))
          + ', the effects ' + os.path.basename(make_effects() or '-'))
    if left < 0:
        raise SystemExit(1)


def cmd_check(path, cmd):
    """music.py check SONG: our driver's model plays it as written
    (ay_score_check), its bytes, the slot's and C6's room."""
    song = parse(path)
    built = AyBuilt({cmd: song}, None)
    lens, warn = check_channels(song)
    total, loop = length(song)
    rate = 48 if cmd in SLOT_CMDS else 60
    print(f'{os.path.basename(path)}: "{song.title}" as ${cmd:02X}, tempo {song.tempo} ticks a step')
    for c, (p, lp) in lens.items():
        print(f'  {c}: {p} steps' + (f', then {lp} looped' if lp is not None else ', then ends'))
    print(f'  {total} steps, {total * song.tempo} ticks: {total * song.tempo / rate:.1f} s at {rate} ticks a second'
          + (f' (the loop {loop * song.tempo / rate:.1f} s)' if loop else ''))
    size = built.size(cmd)
    big = False
    if cmd in SLOT_CMDS:
        slot = slot_layout()[1]
        big = size > slot
        print(f'  {size} bytes with its instruments and envelopes; the slot: {size} of {slot} bytes'
              + (' -- TOO BIG' if big else ''))
        if not any(lp is not None for p, lp in lens.values()):
            warn.append('a race song without a loop: the race lasts minutes')
    else:
        print(f'  {size} bytes + envelopes {built.env_size()}')
        left, words = ay_room({cmd: path})
        if words:
            print('  rasm refuses the sound: ' + words)
            big = True
        else:
            big = left < 0
            print('  ' + room_says(left) + ' (make\'s other songs, effects)')
    for w in warn:
        print('  warning: ' + w)
    ticks = total * song.tempo + 30
    _, drv, first, start = play(built, cmd, int(ticks * 1.25) + 300, 60)
    if first is None:
        raise SongError('the driver read no note')
    bad = ay_score_check(song, built, cmd, drv, first)
    for b in bad:
        print('  DRIVER DIFFERS: ' + b)
    if bad or big:
        raise SystemExit(1)
    print('  our driver plays it as written')


def cmd_check_effects(path):
    """music.py check SET.sfx."""
    fx = parse_effects(path)
    print(f'{os.path.basename(path)}: "{fx.title}", effects ' + ' '.join(f'${c:02X}' for c in sorted(fx)))
    if set(fx) != set(EFFECTS):
        raise SongError('our own driver plays a whole set: ' + ', '.join(f'${c:02X}' for c in sorted(set(EFFECTS) - set(fx)))
                        + ' left out')
    built = AyBuilt({0x82: test_race()}, fx)
    lines, bad = ay_check_effects(fx, built)
    for ln in lines:
        print('  ' + ln)
    print(f'  {sum(built.size(c) for c in fx)} bytes + the set\'s instruments, envelopes {built.env_size()} (resident)')
    left, words = ay_room(fx_path=path)
    big = words is not None or left < 0
    print('  ' + (f'rasm refuses the sound: {words}' if words else room_says(left)) + ' (make\'s songs)')
    for b in bad:
        print('  DRIVER DIFFERS: ' + b)
    if bad or big:
        raise SystemExit(1)
    print('  our driver plays them as written; each gives the music\'s channels back at its end')


# --- the commands -------------------------------------------------------------------------------
def length(song):
    """(steps to the end or the loop's end, the loop's steps or None) of its longest channel."""
    best = (0, None)
    for c in CHANNELS:
        if c in song.streams:
            pre, loop = timeline(song, c)
            total = steps_of(pre) + (steps_of(loop) if loop else 0)
            if total > best[0]:
                best = (total, steps_of(loop) if loop else None)
    return best


def check_channels(song):
    """The channels' lengths agree (or a warning)."""
    warn = []
    lens = {}
    for c in CHANNELS:
        if c in song.streams:
            pre, loop = timeline(song, c)
            lens[c] = (steps_of(pre), steps_of(loop) if loop is not None else None)
    loops = {c: v for c, v in lens.items() if v[1] is not None}
    if loops:
        if len({v for v in loops.values()}) > 1:
            warn.append('the channels loop at different places or lengths, so they drift apart: '
                        + ', '.join(f'{c} {p}+{lp} steps' for c, (p, lp) in loops.items()))
        for c, (p, lp) in lens.items():
            if lp is None:
                warn.append(f'channel {c} has no loop: it ends while the others go on')
    return lens, warn


# --- the effects: on the model, checked, heard -----------------------------------------------------
TEST_RACE = '''tempo 6
instrument i vol=4
A: @i loop C4:8
B: @i loop E4:8
C: @i loop G4:8
N: loop r:8
'''


def test_race():
    """A small race song (each channel a note again and again): the effects
    over it."""
    return parse_lines('(a race song)', enumerate(TEST_RACE.splitlines(), 1))


def reset(built):
    """The model of the driver, reset (as the game does: $FF, then ticks)."""
    d = built.model()
    d.tick(0xFF)
    d.tick()
    d.tick()
    return d


def ticks_at(gaps, start=0):
    """Ticks from start, each the gaps after the one before (cycled)."""
    t, out = start, []
    for g in gaps:
        out.append(t)
        t += g
    return out


def montage(built):
    """The effects as the game plays them, over make's $82 (the race's
    song by default, its countdown first): the race's at ~48 ticks a
    second, as the game's logic sends them (its runs: a skid's squeals and
    the rough off the road again every 5-6 ticks, a crash a collision then
    three, 56 and 12 apart), the goal's bonus count at 60 (2-3 ticks
    apart), then the music select's (a reset, $8C) -> the AY's registers
    per 60 Hz frame."""
    d = reset(built)
    frames = []

    def race(ticks, at=(), cmd=0, rate=48):
        at = {t: cmd for t in at} if not isinstance(at, dict) else at
        n = t = 0
        while t < ticks:
            n += 1
            if rate == 48 and n % 5 == 0:
                frames.append(list(d.ay))
                continue
            d.tick(at.get(t, 0))
            t += 1
            frames.append(list(d.ay))
    d.events.clear()
    d.tick(0x82)                                # (the lights: at 60 till the song's first note)
    frames.append(list(d.ay))
    while not any(k < 4 for _, k, *_ in d.events):
        d.tick()
        frames.append(list(d.ay))
    race(144)                                   # (3 s of the race)
    race(130, ticks_at([5, 6] * 7), 0x87)       # a skid: 14 squeals
    race(48)
    race(40, [0], 0x87)                         # one squeal, then two
    race(60, ticks_at([6, 6]), 0x87)
    race(72)
    race(170, [0], 0x85)                        # a checkpoint
    race(48)
    race(110, ticks_at([5, 6, 6] * 6), 0x88)    # off the road
    race(60)
    race(100, [0], 0x89)                        # a collision
    race(48)
    race(220, {0: 0x88, 6: 0x88, 12: 0x87, 18: 0x87, 24: 0x88, 30: 0x88, 36: 0x88, 38: 0x89,
               112: 0x8A, 168: 0x8A, 180: 0x8A})    # a crash (the game's own, as traced)
    race(144)
    race(100 + 60, ticks_at([3, 2] * 20), 0x8D, 60)    # the goal: the bonus count, 40
    race(60, rate=60)
    d.tick(0xFF)                                # the music select: the sound reset, its loop
    race(360, [0], 0x8C, 60)
    return frames


def cmd_effects(what, outdir, mp3=False):
    """Each effect alone (EFFECT_RATE's ticks a second), and the montage."""
    fx = parse_effects(what)
    songs = make_songs()
    race = parse(songs[0x82]) if 0x82 in songs else None
    if race is None:
        raise SongError('the montage over make\'s $82 (SONG_82)')
    built = AyBuilt({0x82: race}, fx)
    os.makedirs(outdir, exist_ok=True)
    out = []
    for cmd in sorted(EFFECTS):
        n = ay_effect_ticks(built, cmd)
        rate = EFFECT_RATE.get(cmd, 48)
        frames, *_ = play(built, cmd, int(n * 60 / rate) + 1 if n is not None else 360, rate)
        if n is not None:               # (its end, then quiet: the countdown's end turns
            frames += [[1, 0] * 3 + [31, 0x38, 0, 0, 0]] * 30     # on a song there isn't)
        path = os.path.join(outdir, f'{cmd:02x}_{EFFECTS[cmd][0].replace(" ", "_")}.wav')
        save_wav(path, synth(frames))
        out.append(path)
    path = os.path.join(outdir, 'montage.wav')
    frames = montage(built)
    save_wav(path, synth(frames))
    out.append(path)
    print(f'{outdir}: {len(out) - 1} effects alone, the montage {len(frames) / 60:.1f} s ('
          + os.path.basename(what) + ', over ' + os.path.basename(songs[0x82]) + ')')
    if mp3:
        for p in out:
            to_mp3(p)


def cmd_wav(path, out, cmd, rate=None, countdown=False, seconds=None, mp3=False):
    song = parse(path)
    lights = countdown and cmd in SLOT_CMDS     # (the countdown the game plays: make's effects')
    fx = make_effects() if lights else None
    if lights and not fx:
        raise SongError('the countdown is make\'s effects\' (EFFECTS=set.sfx)')
    built = AyBuilt({cmd: song}, parse_effects(fx) if fx else None)
    rate = rate or (48 if cmd in SLOT_CMDS else 60)
    total, loop = length(song)
    secs = seconds or (total * song.tempo / rate + 1 + (5 if countdown else 0))
    frames, *_ = play(built, cmd, int(secs * 60), rate, countdown)
    save_wav(out, synth(frames))
    print(f'{out}: {secs:.1f} s ({rate} ticks a second)')
    if mp3:
        m = to_mp3(out)
        if m:
            print(m)


def cmd_notes():
    """Our table set's notes: the fine period, the AY's (ay_period), their
    pitch, the AY's off A440 in cents."""
    import math
    t = our_tables()
    print('index note   fine period      Hz   AY period      Hz   cents off A440')
    for i in range(LOWEST, HIGHEST + 1):
        n = t.periods[i]
        p = t.ay(n)
        want = 440 * 2 ** ((i + MIDI_OF_1 - 1 - 69) / 12)
        fine = 3579545 / 32 / n
        ay = 62500 / p
        print(f'{i:5} {note_name(i):5} {n:6} {fine:13.1f} {p:6} {ay:9.1f} {1200 * math.log2(ay / want):+10.1f}')


def cmd_envelopes():
    """Our table set's envelopes and vibratos, a tick at a time (their cycle
    after |, for good)."""
    t = our_tables()
    print('volume envelopes (the attenuation added to the volume, a tick each; 15 silent):')
    for name in VOL_NAMES:
        pre, cyc = t.envelopes[name]
        print(f'  {name:8} ' + ' '.join('%X' % x for x in pre) + ' | ' + ' '.join('%X' % x for x in cyc))
    print('vibratos (fine periods added to the note\'s, a tick each):')
    for name in PITCH_NAMES:
        pre, cyc = t.vibratos[name]
        print(f'  {name:8} ' + ' '.join(map(str, pre)) + ' | ' + ' '.join(map(str, cyc)))


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    opts = {}
    args = []
    it = iter(argv[1:])
    for a in it:
        if a in ('--as', '--rate', '--seconds'):
            opts[a] = next(it)
        elif a in ('--countdown', '--mp3'):
            opts[a] = True
        else:
            args.append(a)
    cmd = int(opts.get('--as', '84'), 16)
    if cmd not in (0x81, 0x82, 0x83, 0x84):
        raise SystemExit('music.py: --as 81, 82, 83 or 84')
    try:
        if argv[0] == 'check' and len(args) == 1 and args[0].endswith('.sfx'):
            cmd_check_effects(args[0])
        elif argv[0] == 'check' and len(args) == 1:
            cmd_check(args[0], cmd)
        elif argv[0] == 'room' and not args:
            cmd_room()
        elif argv[0] == 'sizes' and not args:
            fx = make_effects()
            for line in ay_sizes({c: parse(p) for c, p in make_songs().items()},
                                 parse_effects(fx) if fx else None):
                print(line)
        elif argv[0] == 'effects' and len(args) == 2:
            cmd_effects(args[0], args[1], '--mp3' in opts)
        elif argv[0] == 'wav' and len(args) == 2:
            cmd_wav(args[0], args[1], cmd, int(opts['--rate']) if '--rate' in opts else None,
                    '--countdown' in opts, float(opts['--seconds']) if '--seconds' in opts else None,
                    '--mp3' in opts)
        elif argv[0] == 'notes' and not args:
            cmd_notes()
        elif argv[0] == 'envelopes' and not args:
            cmd_envelopes()
        else:
            raise SystemExit(__doc__)
    except SongError as e:
        raise SystemExit(f'music.py: {e}') from None


if __name__ == '__main__':
    main(sys.argv[1:])
