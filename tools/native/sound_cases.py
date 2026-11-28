#!/usr/bin/env python3
"""The hand-made cases of our own sound driver (src/native/sound.asm,
tools/native/ay_model.py): songs written as bytes and three effects
written over the game's, through what the compiler never writes too (every
path of the driver: its limits, garbage, markers, glides of every kind;
the noise following tone C at the edge of its periods), played by a
player: sound_test.py's (the emulator and the model in lockstep, C6's
bytes) or sound_equiv.py's (the model alone, its registers against
data/sound_golden.json); and a race song and a set of effects written as
files past the front end's former limits (limits()), compiled, for both to
play.

A player: call(cmd=0, reset=None) a tick (send(cmd): till it's taken),
poke(at, data) bytes into C6 (the model's too), slot_song(data) a song
into the slot as $81's (taken at once), bank() C6's bytes (&4000-&7FFF),
head(cmd) a command's header, regs() the AY's R0-R10 now, events (the
model's reads), power() the slots as at power-on, period(i) and conv (the
period table, the AY's period of a fine period).

Usage: (a module: sound_test.py and sound_equiv.py take it)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import music  # noqa: E402
import ay_model  # noqa: E402

SND_SLOT, SND_SLOT_SIZE = music.slot_layout()


def hand_songs(periods):
    """Songs written as bytes (SND_SLOT on, self-contained): each channel
    through what the compiler never writes too (its limits, garbage,
    markers, glides of every kind; periods: the build's table) -> [(name,
    bytes, ticks, the commands sent at their ticks)]."""
    a3, a4 = 13, 25                             # (A3 then A4, its period 256 apart: the cache by
    lift = 256 - (periods[a3] - periods[a4])    # its high byte; the table's octave a held vibrato
    assert -127 <= lift <= 127                  # from it)
    out = []

    def song(name, chans, phrases=(), ticks=200, tempo=1, tr=(3, 0, 0, 0), fx=None):
        o = music.Out()
        o.label('H')
        o.db(tempo)
        o.dw('I')
        o.dw('D')
        for c in 'ABCN':
            o.dw(c if c in chans else 0)
        o.db(*tr)
        o.label('I')
        for env, vib, vol in (('E1', 'V1', 2), ('E2', 'V2', 0), ('E3', 0, 5), (0, 0, 4), ('E4', 'V1', 1),
                              ('E3', 'V3', 5)):
            o.dw(env)
            o.dw(vib)
            o.db(vol)
        o.label('D')
        for env, vol, rate in (('E3', 3, 18), ('E2', 15, 18), ('E1', 0, 31)):   # (each its noise's period)
            o.dw(env)
            o.db(vol, rate)
        o.label('E1')
        o.db(0x12, 0x03, 0xF2, 0)        # (2 ticks 2, 1 tick 3, again)
        o.label('E2')
        o.db(0x21, 0xF1)                # (3 ticks 1, held)
        o.label('E3')
        o.db(0x00, 0x14, 0xF0)          # (0, 2 ticks 4, silent)
        o.label('E4')
        o.db(0x00, 0xF2, 0)             # (0, again: a run each tick)
        o.label('V1')
        o.db(0, 2, 0xFE, 0x81, 1)       # (0 2 -2, again from byte 1)
        o.label('V2')
        o.db(1, 3, 0x80)                # (1 3, held)
        o.label('V3')
        o.db(lift & 0xFF, 0x80)         # (the lift, held)
        for c, body in list(chans.items()) + list(phrases):
            o.label(c)
            for x in body:
                if isinstance(x, str):
                    o.dw(x)
                else:
                    o.db(x)
        o.label('X')
        return name, music.to_bytes(o, SND_SLOT)[0], ticks, fx

    out.append(song('notes, glides, repeats, calls, the drums', {
        'A': [0xE0, 0x81, 3, 5, 0x85, 0xFA, 0x8A, 0x88, 6, 0xFA, 0x81, 0x90, 6, 0xF0, 7, 0xE1, 0x83, 4,
              0xE2, 0x84, 4, 0xE3, 0x85, 3, 0x80, 2, 2, 0xE4, 0x86, 9, 0xF5, 3, 0x81, 1, 0x82, 1, 0xF6,
              0xF4, 'A2'],
        'B': [0xE0, 0x86, 5, 0xF5, 1, 0xF5, 1, 0xF5, 1, 0xF5, 1, 0xF5, 1, 0x81, 1],
        'C': [0xE1, 0x87, 3, 0xF6],
        'N': [0xF3, 18, 0x81, 2, 0x82, 2, 0x83, 3, 0x80, 2, 1, 0xFA, 0x85, 0x81, 2, 0x81, 3, 0xF3, 31, 4,
              0xF2, 0x0C]},
        [('A2', [0xF7, 'P1', 0xF8, 0xFE, 'P1', 0xFA, 0x85, 0x80, 3, 0xE3, 0x81, 1, 0xFA, 0x85, 0x81, 1,
                 0xFA, 0x85, 0x90, 4, 0xF1]),
         ('P1', [1, 0xF5, 2, 0x81, 1, 0xF6, 0xF9])]))
    out.append(song('the drums\' own rates, a hit again (a length alone), muted by an effect', {
        'A': [0xE0, 0x81, 120, 0xF1],
        'N': [0xF3, 9, 0x81, 3, 2, 0x83, 2, 3, 0x82, 2, 0x80, 1, 2, 0x81, 1, 0xF3, 9, 2, 0x83, 4, 0xF4, 'N']},
        ticks=180, tempo=2, fx={20: 0x89, 24: 0x85, 70: 0x87, 110: 0x8A, 150: 0x8C}))
    # ($85 over $89: N still muted, slot 6 a tone's: the hits' rates muted;
    # $8C: its noise in slot 6 over the hits)
    out.append(song('repeats in repeats, a phrase\'s in a repeat, an end', {
        'A': [0xE0, 0xF5, 2, 0x81, 1, 0xF5, 3, 0x82, 1, 0x83, 1, 0xF6, 0x84, 2, 0xF7, 'R1', 0xF6, 0x85, 4,
              0xF5, 2, 0xF5, 2, 0xF5, 2, 0xF5, 2, 0x86, 1, 0xF6, 0x87, 1, 0xF6, 0xF6, 0xF6, 0x88, 3, 0xF1],
        'B': [0xE3, 0xF5, 3, 0xF8, 2, 'R1', 0x89, 2, 0xF6, 0x8A, 2, 0xF1]},
        [('R1', [1, 0xF5, 2, 0x8B, 1, 0xF5, 2, 0x8C, 1, 0xF6, 0xF6, 0xF9])], ticks=160))
    out.append(song('calls too deep, a return of none, a depth past the repeats\'', {
        'A': [0xE0, 0x81, 2, 0xF9],
        'B': [0xE0, 0xF7, 'Q1'],
        'C': [0xE0, 0xF7, 'Q6'],
        'N': [0x81, 2, 0]},
        [('Q1', [0, 0xF7, 'Q2']), ('Q2', [0, 0xF7, 'Q3']), ('Q3', [0, 0xF7, 'Q4']),
         ('Q4', [0, 0xF7, 'Q5']), ('Q5', [0, 0x81, 1, 0xF9]), ('Q6', [ay_model.RSTK + 1, 0x81, 1, 0xF9])],
        ticks=40))
    out.append(song('the read\'s limit, envelopes held and silent past 256 ticks, A3 then A4', {
        'A': [0xE0] * (ay_model.READ_MAX - 1) + [0x81, 2, 0xE1, 0x82, 100, 0xF1],
        'B': [0xE0] * ay_model.READ_MAX + [0x81, 2],
        'C': [0xE5, 0x80 + a3, 2, 0xE3, 0x80 + a4, 2, 0xE2, 0x83, 100, 0xF1],
        'N': [0x81, 100, 0xF1]}, ticks=330, tempo=3, tr=(0, 0, 0, 0)))
    out.append(song('a note after a slide of a tick (none) and a rest after one', {
        'A': [0xE0, 0xFA, 0x88, 0x81, 1, 0x82, 3, 0xFA, 0x8C, 0x83, 1, 0x80, 2, 0x84, 2, 0xF1],
        'B': [0xE3, 0xFA, 0x81, 0x85, 1, 0x85, 4, 0xF1]}, ticks=30, tempo=1, tr=(0, 0, 0, 0)))
    out.append(song('a note after a slide of 513 ticks (27 steps at 19)', {
        'A': [0xE0, 0xFA, 0x8C, 0x81, 27, 0x82, 2, 0xF1],
        'C': [0xE3, 0xFA, 0x81, 0x8D, 27, 0x8D, 1, 0xF1]}, ticks=600, tempo=19, tr=(0, 0, 0, 0)))
    out.append(song('a note left on B, a hit on N (for the next song)', {
        'B': [0xE0, 0x85, 4, 0xF1],
        'N': [0x81, 4, 0xF1]}, ticks=20))
    out.append(song('a song\'s channels starting with a length alone (a rest: the last song\'s note and hit not again)', {
        'A': [0xE0, 0x81, 8, 0xF1],
        'B': [0xE0, 3, 0x81, 2, 0xF1],
        'N': [3, 0x81, 2, 0xF1]}, ticks=20))
    out.append(song('a read too long, a command of none, garbage, a note past 255 ticks', {
        'A': [0xE0] * (ay_model.READ_MAX + 1) + [0x81, 2],
        'B': [0xE0, 0x81, 100, 0xFD],
        'C': [0xE0, 0x81, 2, 0xFF],
        'N': [0x81, 1, 0x00]}, ticks=320, tempo=3))
    return out


def hand_song(p, data, ticks, sends):
    """A hand-made song (hand_songs') in the slot, sent as $81, its ticks
    (the commands sends has at theirs)."""
    p.slot_song(data)
    p.send(0x81)
    for t in range(ticks):
        p.call((sends or {}).get(t, 0))


def hand_effect_data(at, c6, periods, conv):
    """An effect written over $8D's header (at; c6: C6's bytes), its data at
    the slot's end (song 1 there: its filler), its channels without an
    instrument: the noise following tone C (its notes', a glide) in slot 4,
    B repeating in 5 (the effect sent again mid-repeat: the counts kept), a
    low C in 6 (its AY period over 255, its low byte under 32: the noise's
    31) -> (the header's bytes, ours, the data's place, the data)."""
    low = next(i for i in range(1, 73) if conv(periods[i]) > 255 and conv(periods[i]) & 0xFF < 32)
    dn, db, dc = (SND_SLOT + SND_SLOT_SIZE - 64 + k for k in (0, 16, 32))
    o = bytearray((4, 3, 0x0E, 0, 0x0C, 0, 1)) + c6[at - 0x4000 + 7:at - 0x4000 + 9]
    for out, d, vol in ((3, dn, 2), (1, db, 3), (2, dc, 4)):
        o += bytes((out, d & 0xFF, d >> 8, 0, 0xFF, vol))
    body = (bytes((0xF3, 0, 0xFA, 30, 0x82, 6, 0x81, 48, 0xF2, 0x0C)).ljust(16, b'\0')
            + bytes((0xF5, 3, 0x85, 2, 0x86, 2, 0xF6, 0x87, 8, 0xF2, 0x02)).ljust(16, b'\0')
            + bytes((0x80 + low, 48, 0xF2, 0x04)))
    old = bytes(c6[at - 0x4000:at - 0x4000 + len(o)])
    return old, bytes(o), dn, body


def hand_effect(p):
    """hand_effect_data's effect over song 1 ($8F): sent, sent again
    mid-repeat, again after a reset; $8D's header put back -> its channels'
    notes read (slots 4-6), and whether its data was in C6."""
    p.send(0x8F)                                # (song 1 read: its filler at the slot's end)
    for _ in range(50):
        p.call(0)
    at = p.head(0x8D)
    was, mine, dat, body = hand_effect_data(at, p.bank(), [p.period(i) for i in range(73)], p.conv)
    p.poke(at, mine)
    p.poke(dat, body)
    there = p.bank()[dat - 0x4000:dat - 0x4000 + len(body)] == body
    p.events.clear()
    p.call(0x8D)
    for _ in range(5):                          # (B in its repeat's second time: the effect again,
        p.call(0)                               # its counts as they were)
    p.call(0x8D)
    for _ in range(60):
        p.call(0)
    reads = [sum(1 for _, k, *_ in p.events if k == j) for j in (4, 5, 6)]
    p.call(0x8D)
    for _ in range(5):
        p.call(0)
    p.call(0x8D, 1)                             # (again after a reset: the counts none)
    for _ in range(60):
        p.call(0)
    p.poke(at, was)
    return reads, there


def hand_rest(p):
    """An effect whose channel starts with a length alone (the slot's last
    event again: a rest, a note, none after a reset, none at power-on:
    p.power()), its header over $87's (one channel, C in slot 6, no
    instrument), its data at the slot's end (the bytes hand_effect leaves),
    over song 1: -> what's wrong (C heard where it shouldn't be, or not)."""
    p.send(0x8F)
    for _ in range(20):
        p.call(0)
    at = p.head(0x87)
    d1, d2, d3 = (SND_SLOT + SND_SLOT_SIZE - 16 + k for k in (0, 6, 11))
    body = bytes((0x81, 4, 0x80, 4, 0xF2, 0x04,      # a note, a rest
                  6, 0x81, 3, 0xF2, 0x04,             # a length alone (the rest again), a note
                  5, 0x80, 2, 0xF2, 0x04))            # a length alone (the note again), a rest
    was = bytes(p.bank()[at - 0x4000:at - 0x4000 + 15])
    head = bytes((6, 1, 4, 0, 4, 0, 1)) + was[7:9]
    p.poke(d1, body)
    rests = []
    for d, n, reset in ((d1, 12, 0), (d2, 12, 0), (d3, 10, 0), (d2, 10, 1), (d3, 10, 0), (d2, 10, 'power')):
        if reset == 'power':            # (the state as at power-on, no reset)
            p.power()
            reset = 0
        p.poke(at, head + bytes((2, d & 0xFF, d >> 8, 0, 0xFF, 3)))
        p.call(0x87, reset)
        heard = [p.regs()[10] & 15]
        for _ in range(n - 1):
            p.call(0)
            heard.append(p.regs()[10] & 15)
        rests.append(heard[:5])
    p.poke(at, was)
    # (C's volume its first ticks: the rest again silent, the note again
    # heard, after a reset and at power-on a rest)
    want = [x != 0 for x in (1, 0, 1, 0, 1, 0)]
    got = [any(h) for h in rests]
    return [] if got == want else [f'C heard {got} at the starts, not {want} ({rests})']


def hand_follow(p):
    """The noise following tone C at the edge of the noise's periods: an
    effect whose header is over $87's (one channel, the noise in slot 6, no
    instrument; the music's C and N muted), its data at the slot's end,
    over song 1: $F3 0, then the noise's notes at fine periods 53, 55, 57,
    59 (tone C's AY periods 30, 31, 32, 33), glides over them up and down,
    its end giving C and N back; R6 each of its ticks tone C's AY period,
    31 at most (32 is the AY's 0, its highest hiss) -> what's wrong."""
    p.send(0x8F)
    for _ in range(20):
        p.call(0)
    at = p.head(0x87)
    d = SND_SLOT + SND_SLOT_SIZE - 64
    body = bytes((0xF3, 0, 0x80 + 53, 2, 0x80 + 55, 2, 0x80 + 57, 2, 0x80 + 59, 2,
                  0xFA, 61, 0x80 + 52, 9, 0xFA, 52, 0x80 + 61, 9, 0xF2, 0x0C))
    was = bytes(p.bank()[at - 0x4000:at - 0x4000 + 15])
    p.poke(d, body)
    p.poke(at, bytes((6, 1, 0x0C, 0, 0x0C, 0, 1)) + was[7:9] + bytes((3, d & 0xFF, d >> 8, 0, 0xFF, 3)))
    got = []
    for t in range(36):
        p.call(0x87 if t == 0 else 0)
        r = p.regs()
        got.append((r[4] | (r[5] & 15) << 8, r[6]))
    p.poke(at, was)
    bad = [f'tick {t}: tone C\'s AY period {per}, R6 {r6} (not {min(per, 31)})'
           for t, (per, r6) in enumerate(got[:26]) if r6 != min(per, 31)]
    seen = {per for per, _ in got[:26]}
    if not {30, 31, 32, 33} <= seen:
        bad.append(f'tone C\'s AY periods {sorted(seen)}: not 30-33 each')
    if got[-1][1] != 9:
        bad.append(f'R6 {got[-1][1]} after its end (not 9: N given back)')
    return bad[:3]


# the front end's former limits (music_test.py's cases that play), as a race
# song and a whole set of effects
LIMITS_SONG = '''title the former limits
tempo 4
instrument lead env=pluck vol=1
instrument bass env=stab vol=2
drum K env=burst vol=3 noise=low
drum H env=tick vol=5 noise=high
s: A2>A5:8 A5>A2:8                  # slides of 890 fine periods, up and down
A: @lead loop s s^3 C3>C6:16 r:4    # the phrase transposed: its slides too
B: @bass loop A2:8 E3 A3>A2:16 r:4
N: loop K:4 H:2 H:2 r:8
'''
LIMITS_SFX = '''title the former limits
envelope blip 0 1 3 6 9 stop
envelope long 0 0 1 1 2 2 3 3 4 4 5 5 6 7 8 9 stop
envelope tap 0 2 5 9 stop
vibrato wob 0 2 4 2 loop
instrument beep env=blip vol=1
instrument tone env=long vol=2
instrument knock env=tap vol=1
instrument snap env=crack vol=2
instrument sq vib=wob vol=4
instrument org vol=3

effect 85 checkpoint            # a sliding channel played transposed
B: @beep C5>G5:6 G5:6 E5>C6:8 C6:20 r:20
C: =B^5 v3
effect 86 countdown             # the same, twice
A: @beep [ C5>C6:8 r:52 ]4
B: =A^-12
C: =A^7 v6
effect 87 squeal                # envelopes set in a channel: four, then none
C: @beep C6:2 @tone D6:2 @knock E6:2 @snap F6:2 @org G6:2 @sq A6:4
effect 88 off the road          # slides of 890 fine periods in a repeat
C: @org [ A2>A5:3 r:1 ]3 B2:2
effect 89 collision             # a slide of 890; the noise at 8, 17, 26
B: @tone A2>A5:8 r:6
N: @tone n8:4 n17:4 n26:6
effect 8A crash                 # slides past 255 both ways
A: @tone A5>A2:32
B: @tone C3>C6:32
N: @tone n2:4 n9>n31:28
effect 8C music select
tempo 2
N: @tone loop n8:20 n17:20 @sq n26>n4:20
effect 8D bonus                 # a slide of 444 played transposed
B: @knock A3>A6:6
C: =B^-12
'''


def limits():
    """The front end's former limits (LIMITS_SONG, LIMITS_SFX): slides past
    255 fine periods both ways, in a phrase called transposed, in a repeat;
    sliding channels played transposed (=B^5); the noise's n8, n17, n26;
    five instruments' envelopes in a channel, then none -> (the race song,
    the set), parsed."""
    import tempfile
    song = music.parse_lines('limits.song', enumerate(LIMITS_SONG.splitlines(), 1))
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, 'limits.sfx')
        open(path, 'w').write(LIMITS_SFX)
        return song, music.parse_effects(path)
