#!/usr/bin/env python3
"""The test of tools/native/music.py on small songs:
each refused with its reason, or compiled and played on the model of our
driver (ay_model.py) as the file says (ay_score_check): its limits
(repeats and calls 4 deep, 16 instruments, a note's byte, a glide of 2
ticks at least), the loop's instrument and volume set again where needed,
slides of any size and transposed, a race song (its countdown first);
the effects (a .sfx file): each refused with its reason, or played on the
model as the file says (its noise's period too), at its end the music's
channels and noise as its ends declare, the countdown's song at tick 241,
the countdown over by then (ay_check_effects); a channel left out given
back at once, a channel playing another's, the three sets and a whole set
(one whose countdown's B is its own data); three big songs in the slot,
one past it; C6's room as rasm builds our driver (a set with room, one too
big; each set of ours), and rasm's own words when it refuses the sound for
another reason (music.py ay_room). Our table set (music.py OURS,
instruments.inc): the segments drawn as written and the lines refused with
their reasons; its notes the AY's nearest to A440 (up to C6 within 10
cents), every AY period reachable by the driver's conversion; its
vibratos around the note, still at 0; each drum's rate in its entry and no
$F3 in the drums' channels; its songs and the three effect sets played as
written. (What our sound plays, every tick: sound_equiv.py, against the
golden data; the cases of the front end's former limits, slides past 255,
sliding channels transposed, n8 n17 n26, envelopes in a channel, there
and on the Z80 too: sound_cases.py's limits.)

--fast (sound_mutants.py's): all but C6's room (no rasm).

Usage: music_test.py [--fast]
"""
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import music  # noqa: E402

HEAD = 'tempo 6\ninstrument lead env=pluck vol=2\ninstrument other env=stab vol=5\n' \
       'instrument plain vol=4\ndrum K env=burst vol=3 noise=low\ndrum Q env=burst vol=15 noise=low\n'
NEST = 'p0: C4:1 D4:1\np1: [ p0 E4:2 ]2\np2: [ p1 ]2\n'
DEEP = 'p0: C4:1\np1: p0 D4:1\np2: p1 E4:1\np3: p2 F4:1\n'

FX_HEAD = '''title t
envelope blip 0 1 3 6 9 stop
envelope long 0 0 1 1 2 2 3 3 4 4 5 5 6 7 8 9 stop
vibrato wob 0 2 4 2 loop
instrument beep env=blip vol=1
instrument tone env=long vol=2
instrument sq vib=wob vol=4
instrument org vol=3
'''
FX_ALL = '''effect 85 checkpoint
B: @beep C6:6 E6 G6 C7:12 r:90
C: =B^-12 v4
effect 86 countdown
A: @beep [ A5:8 r:52 ]3 A6:60
B: =A^-12
C: =A^7 v6
effect 87 squeal
C: @sq C7>A6:8
effect 88 off the road
C: @beep [ A2:2 r:1 ]3 B2:2
effect 89 collision
B: @tone C4>G3:14
N: @tone n5>n30:14
effect 8A crash
A: @tone C5>C4:32
B: @tone G4>C4:32
N: @tone n2:4 n9>n31:28
effect 8C music select
tempo 2
N: @tone loop n12:20 n20:20 @sq n4>n16:20
effect 8D bonus
B: @beep E6:4
C: @beep B6:4
'''
# (name, the effects (after FX_HEAD), None: plays as written, or a word of its refusal)
FX_CASES = [
    ('a whole set', FX_ALL, None),
    ('the squeal on A', 'effect 87\nA: @beep C6:8', 'takes channels C'),
    ('a countdown not 240 ticks', 'effect 86\nA: @beep A5:200', 'not 240'),
    ('a loop where it ends', 'effect 87\nC: @beep loop C6:8', 'no loop'),
    ('the music select ending', 'effect 8C\nN: @tone n5:20', 'loops till'),
    ('a noise the AY has not', 'effect 89\nN: @tone n32:14', 'no n32'),
    ('the noise at 8, 17, 26', 'effect 89\nN: @tone n8:4 n17:4 n26:6', None),
    ('the noise on a tone channel', 'effect 89\nB: @tone n5:14', 'on a tone channel'),
    ('a note on the noise', 'effect 89\nN: @tone C5:14', 'n1-n31'),
    ('a drum', 'drum K env=burst vol=3\neffect 89\nN: @tone n5:14', 'no drums'),
    ('channels ending apart played alike', 'effect 8A\nA: @tone C5:32\nB: =A^-12', 'end alike'),
    ('a slide played transposed', 'effect 86\nA: @beep [ C5>C6:8 r:52 ]4\nB: =A^-12', None),
    ('no such effect', 'effect 8B\nC: @beep C6:8', 'one of'),
    ('an effect twice', 'effect 87\nC: @beep C6:8\neffect 87\nC: @beep C6:8', 'again'),
    ('a channel before the effects', 'A: @beep C5:4\neffect 87\nC: @beep C6:8', 'before the first'),
    ('envelopes set in a channel', 'effect 87\nC: @beep C6:2 @tone C6:2 @org C6:2 @beep C6:2', None),
    ('a slide of a tick', 'effect 87\nC: @beep C6>C7:1 r:7', 'a slide of 1 ticks'),
    ('a channel left out', 'effect 89\nN: @tone n5>n30:14', None),
    ('a note of a tick among slides', 'effect 87\nC: @sq C7>A6:3 A6>C7:3 C7:1 r:1', None),
    ('a channel playing another\'s, its volume set again', 'effect 85\nB: @beep C6:6 v1 E6:6 @org G6:6 '
     '@beep r:102\nC: =B^-5 @tone v6', None),
    ('a phrase slid and not', 'effect 8A\nfall: C5>C4:8 G4:4\nA: @tone fall fall fall r:8\n'
     'B: @org [ C4:1 D4:1 ]4 fall r:12\nN: @tone n3:32', None),
    ('the loop\'s instrument again', 'effect 8C\nN: @tone loop n12:20 @sq n4>n16:20 @org n20:4', None),
]


def fx_of(tmp, name, body):
    path = os.path.join(tmp, name.replace(' ', '_').replace('\'', '') + '.sfx')
    open(path, 'w').write(FX_HEAD + body + '\n')
    return music.parse_effects(path)


def fx_checks(tmp, bad):
    """The effects' cases (FX_CASES), a channel left out."""
    for name, body, refused in FX_CASES:
        try:
            got = music.ay_check_effects(fx_of(tmp, name, body))[1]
            got = got[0] if got else None
        except music.SongError as e:
            got = str(e)
            if refused and refused in got:
                continue
        if refused or got:
            bad.append(f'effects, {name}: {got or "played"}' + (f' (wanted refused: {refused})' if refused else ''))
    # (a channel left out: the music's given back at once)
    built = music.AyBuilt({0x82: music.test_race()}, fx_of(tmp, 'left out', 'effect 89\nN: @tone n5>n30:14'))
    d = music.reset(built)
    d.tick(0x8F)
    for _ in range(30):
        d.tick()
    d.tick(0x89)
    if not d.s[2].muted or d.s[1].muted:
        bad.append(f'effects, a channel left out: the music\'s B muted {d.s[1].muted}, C '
                   f'{d.s[2].muted} (wanted B back, C taken)')


def song_of(tmp, name, body, head=HEAD):
    path = os.path.join(tmp, name.replace(' ', '_').replace('\'', '') + '.song')
    open(path, 'w').write(f'title {name}\n{head}{body}\n')
    return music.parse(path)


def big(tmp, k, n=93):
    """A race song of ~2.6 KB (each note 2 bytes: its length not the last)."""
    notes = ' '.join(f'{n}{o}:{1 + i % 2}' for i, (n, o) in
                     enumerate((n, o) for o in (4, 5) for n in 'CDEFGAB'))
    return song_of(tmp, f'big {k}', 'A: @lead loop ' + ' '.join([notes] * n) + '\nN: loop r:16')


# (name, the song's channels and phrases, None: plays as written, or a word
# of its refusal)
AY_CASES = [
    ('calls in repeats', NEST + 'A: @lead [ [ [ p2 ]2 ]2 ]2 G4:4', 'keeps 4'),
    ('at the limit', NEST + 'A: @lead [ [ p2 ]2 ]2 G4:4', None),
    ('a call\'s return, then repeats 4 deep', 'p0: C4:1\np1: p0 D4:1\np2: p1 E4:1\n'
     'A: @lead p2 [ [ [ [ F4:1 ]2 ]2 ]2 ]2 G4:4', None),
    ('repeats 5 deep', 'A: @lead [ [ [ [ [ G4:1 ]2 ]2 ]2 ]2 ]2 C4:4', 'keeps 4'),
    ('phrases 4 deep', DEEP + 'A: @lead p3 C4:4', None),
    ('phrases 5 deep', DEEP + 'p4: p3\nA: @lead p4 C4:4', 'keeps 4'),
    ('a phrase\'s repeats from its deepest call', 'p0: [ C4:1 D4:1 ]2\nA: @lead p0 [ p0 E4:2 ]2 p0^2 G4:4', None),
    ('the loop\'s instrument', 'A: @lead loop C4:4 @other D4:4', None),
    ('the loop\'s volume', 'A: @lead loop C4:4 v6 D4:4', None),
    ('the loop\'s flat organ', 'A: @plain loop C4:4 @other D4:4', None),
    ('the loop after notes', 'A: @lead C4:4 loop D4:4 @other E4:4', None),
    ('a loop of nothing', 'A: @lead C4:4 D4:4 loop', 'nothing after loop'),
    ('the noise\'s loop of nothing', 'A: @lead C4:8\nN: K:4 r:4 loop', 'nothing after loop'),
    ('an envelope called as the driver\'s', 'envelope pluck 3 2 1 hold\ninstrument p env=pluck\nA: @p C4:4', 'is taken'),
    ('an envelope of a tick', 'envelope click 0 stop\ninstrument c env=click vol=2\nA: @c C4:4 D4:4', None),
    ('a volume before the first instrument', 'A: v3 @plain C4:4 D4:4', None),
    ('a silent drum after a rest', 'A: @lead C4:16\nN: K:4 r:4 Q:4 K:4', None),
    ('a silent drum before a rest', 'A: @lead C4:16\nN: K:4 Q:4 r:4 K:4', None),
    ('a slide down, up, transposed', 's: C4>G3:4 G3>C4:4\nA: @lead s s^5 s^-3 C4:2', None),
    ('a slide in a transposed song', 'transpose 3\ns: C4>G3:4\nA: @lead C4>D4:4 s s^2 E4>C4:2 C4:2', None),
    ('slides past 255 fine periods', 'A: @lead A2>C4:8 C4>A2:8 A2>A5:4 r:2', None),
    ('a slide of a tick', 'tempo 1\nA: @lead C4>D4:1 r:3', 'at least 2'),
    ('a note past the bytes', 'transpose 0\nA: @lead C9:4', 'out of the driver'),
    ('17 instruments', ''.join(f'instrument x{k} env={("stab", "pluck")[k // 16]} vol={k % 16}\n' for k in range(17))
     + 'A: ' + ' '.join(f'@x{k} C4:1' for k in range(17)), 'more than 16'),
    ('16 instruments', ''.join(f'instrument x{k} env=stab vol={k % 16}\n' for k in range(16))
     + 'A: ' + ' '.join(f'@x{k} C4:1' for k in range(16)), None),
]


def ay_plays(song, cmd=0x84, fx=None):
    built = music.AyBuilt({cmd: song}, fx)
    total, loop = music.length(song)
    ticks = (total + (loop or 0)) * song.tempo + 60
    _, drv, first, _ = music.play(built, cmd, ticks + 300, 60)
    return music.ay_score_check(song, built, cmd, drv, first) if first is not None else ['no note']


def ay_checks(tmp, bad, room=True):
    """The cases (AY_CASES; the race song as $81: its countdown first), the
    effects' (each set file's and one whose countdown's B is its own), our
    table set (tables_checks), the slot's room, C6's as rasm builds it (a
    set with room, one too big; each set of ours), rasm's own words when it
    refuses the sound for another reason."""
    tables_checks(tmp, bad)
    fx_checks(tmp, bad)
    for name, body, refused in AY_CASES:
        try:
            errs = ay_plays(song_of(tmp, 'ay ' + name, body))
            got = errs[0] if errs else None
        except music.SongError as e:
            got = str(e)
            if refused and refused in got:
                continue
        if refused or got:
            bad.append(f'ay: {name}: {got or "played"}' + (f' (wanted refused: {refused})' if refused else ''))
    fx = fx_of(tmp, 'ay all', FX_ALL)
    errs = ay_plays(song_of(tmp, 'ay race', 'A: @lead loop C4:8\nC: @plain loop G3:8'), 0x81, fx)
    if errs:
        bad.append(f'ay: a race song without N, its countdown first: {errs[0]}')
    for name, body in (('a whole set', FX_ALL),
                       ('a countdown whose B is its own', FX_ALL.replace('B: =A^-12', 'B: @beep [ E5:8 r:52 ]3 E6:60')),
                       ('a channel playing another\'s with its own instrument',
                        FX_ALL.replace('C: =B^-12 v4', 'C: =B^-5 @tone v6'))):
        errs = music.ay_check_effects(fx_of(tmp, 'ay ' + name, body))[1]
        if errs:
            bad.append(f'ay: the effects, {name}: {errs[0]}')
    for name in ('arcade.sfx', 'rally.sfx', 'chiptune.sfx'):
        errs = music.ay_check_effects(music.parse_effects(os.path.join(HERE, 'music', name)))[1]
        if errs:
            bad.append(f'ay: {name}: {errs[0]}')
    built = music.AyBuilt({0x81 + k: big(tmp, k) for k in range(3)})
    sizes = [built.size(c) for c in range(0x81, 0x84)]
    if max(sizes) > music.slot_layout()[1] or min(sizes) < 2400:
        bad.append(f'ay: the big songs are {sizes} bytes (the slot {music.slot_layout()[1]})')
    try:
        music.AyBuilt({0x81: big(tmp, 'too big', 120)})
        if music.AyBuilt({0x81: big(tmp, 'too big', 120)}).size(0x81) <= music.slot_layout()[1]:
            bad.append('ay: a song past the slot not past it')
    except music.SongError as e:
        bad.append(f'ay: a big song: {e}')
    # (C6's room with our driver, as rasm builds it: with room, too big)
    if not room:
        return
    for name, body, over in (('room', FX_ALL, False),
                             ('too big', FX_ALL.replace('n12:20 n20:20', ''.join(
                                 f'n{k}:2 ' for k in range(1, 32)) * 30), True)):
        f = fx_of(tmp, 'ay ' + name, body)
        left, words = music.ay_room(fx_path=f.path)
        real = ay_rasm(tmp, f.path)
        if words or (left < 0) != over or real != (left >= 0) or not over and not 40 <= left:
            bad.append(f'ay: C6\'s room ({name}): {left} bytes left, {words}, rasm builds it: {real}')
    for sfx in ('arcade.sfx', 'rally.sfx', 'chiptune.sfx'):     # (each set of ours: room)
        left, words = music.ay_room(fx_path=os.path.join(HERE, 'music', sfx))
        if words or left < 0:
            bad.append(f'ay: C6\'s room with {sfx}: {left} bytes left, {words}')
    # (rasm refusing the sound for another reason: its own words, not a room)
    text = open(os.path.join(HERE, '..', '..', 'src', 'native', 'sound.asm')).read()
    left, words = music.ay_room(driver=text.replace('slot_byte:\n', 'slot_byte:\nslot_frame:\n', 1))
    if not words or 'SLOT_FRAME' not in words.upper():
        bad.append(f'ay: rasm refusing the sound for a duplicate label: {left}, {words}')


# instruments.inc's segments: (the tokens, their values a tick; or a word of
# the refusal)
SEGMENTS = [
    (['0:2', '3'], [0, 0, 3]),
    (['0>6:12'], [0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6]),
    (['2>0:3', '1>4:6'], [2, 1, 0, 1, 2, 2, 3, 3, 4]),
    (['15>3:5'], [15, 12, 9, 6, 3]),
    (['0~4:8/4'], [0, 2, 4, 2, 0, 2, 4, 2]),
    (['~2:8/8'], [0, 1, 2, 1, 0, -1, -2, -1]),
    (['~1.5:4/4'], [0, 2, 0, -2]),                # (a half away from 0, both ways)
    (['0~2>6:9/4'], [0, 1, 3, 2, 0, 2, 5, 3, 0]),     # (its far end 2, 2.5 ... 6)
    (['0~4:6/2>4'], [0, 4, 1, 2, 3, 1]),          # (the period 2, 2.4 ... 4: the phase adds up 1/p a tick)
    (['1.5', '-1.5:2'], [2, -2, -2]),
    (['0>6:1'], 'ticks'),
    (['3~5:4/1'], '2 ticks at least'),
    (['4-2:3'], 'a segment is'),
]
# instruments.inc's lines refused: (a line in its place, a word of the refusal)
INST_BAD = [
    ('envelope tick 0:2 16 stop', '0-15'),
    ('envelope tick 0:2 dead', 'hold, stop or loop'),
    ('envelope pluck 2 1 loop 5', 'past its'),
    ('envelope blip 0 stop', 'not one of the driver'),
    ('envelope none 0 stop', 'not one of the driver'),
    ('vibrato vibrato 70 hold', '-64-64'),
    ('envelope tick 0:2 stop\nenvelope tick 0 stop', 'twice'),
]


def tables_checks(tmp, bad):
    """Our table set (music.py OURS): instruments.inc's segments and lines;
    its periods, envelopes, vibratos, drums against the design."""
    import ay_model
    for toks, want in SEGMENTS:
        try:
            got = music.segments(toks, 'x')
        except music.SongError as e:
            got = str(e)
            if isinstance(want, str) and want in got:
                continue
        if got != want:
            bad.append(f'tables: segments {" ".join(toks)}: {got}, not {want}')
    lines = open(music.INSTRUMENTS).read()
    for line, word in INST_BAD:
        first = line.split('\n')[0].split()[:2]
        text = '\n'.join(ln for ln in lines.split('\n') if ln.split()[:2] != first) + '\n' + line + '\n'
        if 'twice' in word:
            text = lines + line.split('\n')[1] + '\n'
        path = os.path.join(tmp, 'inst.inc')
        open(path, 'w').write(text)
        try:
            music.instruments(path)
            got = 'taken'
        except music.SongError as e:
            got = str(e)
        music._INSTRUMENTS.clear()
        if word not in got:
            bad.append(f'tables: instruments.inc with "{line}": {got} (wanted: {word})')

    def ticks(seq, n=120):
        v = list(seq[0])
        while len(v) < n:
            v += seq[1]
        return v[:n]
    ours = music.our_tables()
    for name in music.PITCH_NAMES:
        v = ticks(ours.vibratos[name], 200)
        swing = [x for x in v if x] or [0]
        if v[-1] != 0 or abs(sum(swing) / len(swing)) > 0.5 or min(swing) >= 0:
            bad.append(f'tables: ours\' {name} not around the note, still at 0: {v[:80]}')
    for i in range(1, 52):                  # (A2-B6: the AY's nearest to A440; up to C6 within 10 cents)
        hz = 440 * 2 ** ((i + music.MIDI_OF_1 - 1 - 69) / 12)
        want = 62500 / hz
        got = ours.ay(ours.periods[i])
        if abs(got - want) > 0.5 + 1e-9 or i < 40 and abs(1200 * __import__('math').log2(want / got)) > 10:
            bad.append(f'tables: ours\' {music.note_name(i)} AY {got}, A440\'s {want:.2f}')
    if any(not any(ay_model.ay_period(f) == k for f in range(1, 1200)) for k in range(1, 600)) or \
            max(abs(ay_model.ay_period(f) - f * 2e6 / 3579545) for f in range(1, 1200)) > 0.6:
        bad.append('tables: ay_period not the AY\'s nearest')
    if [k for k in range(1, 32) if ours.noise_fine(k) is None]:
        bad.append(f'tables: noise periods none reaches: {[k for k in range(1, 32) if ours.noise_fine(k) is None]}')
    songs = {cmd: music.parse(os.path.join(HERE, 'music', f)) for cmd, f in (
        (0x81, 'open_road.song'), (0x82, 'sunday_drive.song'), (0x83, 'dream_miles.song'), (0x84, 'long_shadows.song'))}
    built = music.AyBuilt(songs, None)
    for cmd, song in songs.items():
        total, loop = music.length(song)
        _, drv, first, _ = music.play(built, cmd, (total + (loop or 0)) * song.tempo + 300, 60)
        errs = music.ay_score_check(song, built, cmd, drv, first) if first is not None else ['no note']
        if errs:
            bad.append(f'tables: ours: ${cmd:02X}: {errs[0]}')
    drums = music.AyBuilt({0x82: songs[0x82]}, None).libs[0x82].drums
    if not all(r in music.RATES.values() for _, _, r in drums):
        bad.append(f'tables: the drums\' rates {drums}')
    for sfx in ('arcade.sfx', 'rally.sfx', 'chiptune.sfx'):
        fx = music.parse_effects(os.path.join(HERE, 'music', sfx))
        errs = music.ay_check_effects(fx, music.AyBuilt({0x82: music.test_race()}, fx))[1]
        if errs:
            bad.append(f'tables: ours: {sfx}: {errs[0]}')
    ho = music.AyBuilt({0x82: songs[0x82]}, None).out[0x82]
    f3 = sum(1 for (k, x), (k2, y) in zip(ho.items, ho.items[1:]) if (k, x, k2) == ('db', 0xF3, 'db')
             and y in music.RATES.values())     # ($F3 9|18|31: an F8's $F3 has a word after)
    if f3:
        bad.append(f'tables: $F3 in the drums\' channel {f3} times (the hits set the rate)')


def ay_rasm(tmp, fx_path):
    """Our driver built with make's songs and these effects, as make does:
    does rasm take it (its asserts)?"""
    import sound
    out = os.path.join(tmp, 'ayb')
    os.makedirs(out, exist_ok=True)
    old = sys.stdout
    sys.stdout = open(os.devnull, 'w')
    try:
        sound.main(out, *(f'{c:02x}={p}' for c, p in music.make_songs().items()), f'fx={fx_path}')
    finally:
        sys.stdout.close()
        sys.stdout = old
    src = os.path.join(HERE, '..', '..', 'src', 'native')
    import subprocess
    if os.path.exists(os.path.join(out, 'sound.bin')):
        os.remove(os.path.join(out, 'sound.bin'))
    subprocess.run(['rasm', os.path.join(src, 'sound.asm'), '-I', src, '-I', out, '-ob',
                    os.path.join(out, 'sound.bin')], capture_output=True, cwd=out)
    return os.path.exists(os.path.join(out, 'sound.bin'))


def main():
    bad = []
    fast = sys.argv[1:] == ['--fast']           # (sound_mutants.py's: no rasm)
    env = {k: os.environ.pop(k) for k in list(os.environ) if k.startswith('SONG_8') or k == 'EFFECTS'}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            ay_checks(tmp, bad, room=not fast)
    finally:
        os.environ.update(env)
    if bad:
        raise SystemExit('music_test.py:\n  ' + '\n  '.join(bad))
    print(f'music.py: {len(AY_CASES)} songs, a race song, {len(FX_CASES)} effects\' files, a channel left '
          f'out, 5 sets, our table set ({len(SEGMENTS)} segments, {len(INST_BAD)} lines refused, its periods, '
          'vibratos, drums, songs, effects), 3 big songs, the slot'
          + ('' if fast else ', C6\'s room and rasm\'s words') + ' as they should be')


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['--fast']):
        raise SystemExit(__doc__)
    main()
