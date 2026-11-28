# Composing for Cross Country

The game's sound is our own driver (`src/native/sound.asm`) writing the
CPC's AY, with our *table set*: the notes at A440, the vibratos centred on
the note, each drum its own rate (below, *Our own driver*). New music is written as a text file here
(`tools/native/music/<name>.song`), compiled by `tools/native/music.py`
into the driver's data, and built into the game as the songs `$81`-`$84`.
The sound effects (`$85`-`$8D`) are written the same way, a set of them a
file (`<name>.sfx`: below, *Effects of our own*): `arcade.sfx` by default,
`make EFFECTS=file` another set.

```
python3 tools/native/music.py check tools/native/music/demo.song --as 84
python3 tools/native/music.py wav   tools/native/music/demo.song demo.wav --as 84 --mp3
make SONG_84=tools/native/music/demo.song             # the game with it
make native-test SONG_84=tools/native/music/demo.song # and its tests

python3 tools/native/music.py check   tools/native/music/arcade.sfx
python3 tools/native/music.py effects tools/native/music/arcade.sfx out/ --mp3
make EFFECTS=tools/native/music/rally.sfx             # the game with another set
```

`check` compiles the song, gives its length, its size and the room left (it
builds the sound as `make` does, with make's other songs and effects,
`SONG_81`-`SONG_84` and `EFFECTS` from the environment as make takes them,
else the Makefile's: `EFFECTS=tools/native/music/rally.sfx music.py check
x.song --as 81` is `make SONG_81=x.song EFFECTS=tools/native/music/rally.sfx`;
too big, it says so), and plays it on the model of the driver to confirm
every note, length, instrument and drum is read as written, and nothing
more (a channel without a loop stops at its end); it fails (exit 1) if the
song doesn't fit or isn't read as written. `wav` renders the song as the
CPC plays it. The model (`tools/native/ay_model.py`, our driver and the AY
in Python) is exact: the game's AY registers are the model's after every
tick (`sound_test.py`), and so the samples.

## Where the music plays

| Command | What | Where | Ticks a second | Bytes (ours) |
|---|---|---|---|---|
| `$81` `$82` `$83` | the race's songs (the slot, from the disc) | the race, by the music select's preset: left `$81`, middle `$82` (the default), right `$83` (`v_music_choice`; on the radio OPEN ROAD, SUNDAY DRIVE, DREAM MILES: tools/native/dashboard.py). The lights play the countdown first (below) | ~48 | 1,120 / 1,101 / 1,189 |
| `$8E` `$8F` `$90` | the same songs without the countdown (the driver skips channel A's first byte, `$FB`) | the title over the attract's demo race, by the attract's count: `$8E`, `$8F`, `$90` in turn | ~48 | (the same data) |
| `$84` | the ranking's song (resident in bank C6) | the name entry after a game (after the course map), the attract's ranking table | 60 | 406 |
| `$86` | effect: the countdown (3 beeps and a high one, 4 s) | started by the race song's first command (`$FB`), the song after it | 55-60 | 48 (`arcade.sfx`'s; below) |
| `$85` | effect: a checkpoint passed | the race | ~48 | 37 |
| `$87` | effect: tyre squeal (8 ticks, again and again) | the race, the demo: 50-90 a race | ~48 | 21 |
| `$88` | effect: off the road (11 ticks) | the race | ~48 | 19 |
| `$89` | effect: a collision (14 ticks) | the race | ~48 | 39 |
| `$8A` | effect: the crash (32 ticks) | the race | ~48 | 49 |
| `$8C` | effect: the waves (looping noise) | the music select | 60 | 28 |
| `$8D` | effect: the bonus count (4 ticks, once a point) | the goal, ~300 times | ~48 | 31 |

Between the race and the ranking (time up, GAME OVER, the course map) the
race's song goes on; the game resets the sound at the title, the music
select, the race's start and the ranking. A song's start resets the driver
(effects too); an effect never stops the music, it mutes channels (below).

## The tick and the tempo

The driver runs once a tick. On the title and in the race it ticks ~48 times
a second: the CPC's 60 Hz with every fifth tick left out (as the race's loop
lags), so the rhythm has a slight unevenness of a sixtieth; the ranking
ticks 60 times a second, the countdown 55-60.

`tempo N` is the ticks a step; every length in the file is in steps
(1-127). With a step a 16th note:

| tempo | at 48 Hz | at 60 Hz |
|---|---|---|
| 5 | 144 BPM | 180 BPM |
| 6 | 120 | 150 |
| 7 | 103 | 129 |
| 8 | 90 | 113 |
| 9 | 80 | 100 |

For triplets or swing, take a finer step (tempo 2 or 3, a 16th 3 steps). A
note is at most 127 steps; a rest may be longer (it is split).

## The format

A `.song` file is lines; `#` after a space (or at the start) begins a comment,
a `#` right after a note is its sharp.

```
title   Open Road
tempo   6               # ticks a step (1-255)
bar     16              # steps a bar: each | is checked against it (0: none)
transpose 0             # semitones for every tone channel (optional)

envelope soft   0 0 1 1 2 2 3 hold        # our own volume envelope (below)
vibrato  wobble 0 1 2 1 loop              # our own vibrato

instrument lead  env=pluck vib=wobble vol=1
instrument bass  env=stab  vol=2
instrument pad   env=soft  vol=5
drum K  env=burst vol=3 noise=low
drum S  env=crack vol=3 noise=mid
drum H  env=tick  vol=4 noise=high

riff:  A2:2 E3 A3 E3                      # a phrase: any name with a colon

A: @lead loop E5:4 G#5:2 F#5 E5:8 | B4>E5:8 r:8 |  # the channels A, B, C (tones), N (noise)
B: @bass loop riff^7 riff^4 |             # lines with the same name go on
B: riff riff^2 |
C: @pad loop [ E4:2 G#4 B4 G#4 ]4 |
N: loop [ K:2 H S H ]4 |
```

(`tools/native/music/demo.song` is a whole one, ten bars.)

Tokens in a channel or phrase:

| token | meaning |
|---|---|
| `C4` `F#3` `Bb5` `E4:2` | a note (C4 is middle C), its length in steps; left out: the last length written in this channel or phrase |
| `E4:4+2` | lengths add up |
| `C4>G4:8` | a slide (portamento) from C4 to G4 over the note (2 ticks at least) |
| `r:4` | a rest |
| `~:2` | a tie: the note, rest or drum just before 2 steps longer (written across a bar line) |
| `@lead` | an instrument from here on |
| `v3` | the volume from here on (0 loudest - 15 silent) |
| `K:2` | a drum (the noise channel, or a phrase played there) |
| `riff` `riff^5` `riff^-3` | a phrase, played here (transposed by semitones) |
| `[ ... ]4` | the part between repeated 4 times (1-255) |
| `loop` | where the channel goes on from at its end, forever, with the instrument and volume it had there (a channel without one ends: its channel silent); something after it must take time |
| `\|` | a bar line (checked) |

State carries on as written, as on the driver: an instrument or volume set in
a repeat or a phrase holds after it. Not past `loop`'s jump back: the driver
would keep the end's, so the tool sets the loop's again before the jump if
they differ and a note after `loop` plays before an instrument (a volume) is
set there (1-3 bytes). Each channel needs an instrument before
its first note. An envelope or vibrato is defined before the instruments
using it; otherwise the lines may go in any order. Octaves as usual: C4 is
middle C, A4 the 440 Hz A.

Write the channels to the same length and put `loop` at the same place in
each (`check` warns if they would drift apart). A song for the race must loop:
the race lasts minutes. `$84` may end or loop.

## Channels and notes

A, B and C are the three tone channels (the AY's A, B, C; on the CPC's mono
speaker mixed). N is the noise. The driver's notes are its period table: **A2
(110 Hz) to G#8**, nothing lower. `music.py notes` gives the table: each
note's fine period (3,579,545 / 32 / f), the AY's (its nearest: the driver's
`ay_period`), and how far the AY's is from equal temperament (A440):

- Up to C6 every note is within 10 cents of A440 (most within 5).
- From C#6 up the AY's periods are coarse: C#6, E6 11-15 cents off, G#6-B6,
  D7, E7, F7 17-29, and higher worse (D8, D#8, F#8, G#8 40-76). Keep the
  tunes under C#6.

The volume is an attenuation, 0 the loudest, 15 silent; an envelope's values
add to the instrument's volume (clipped at 15). On the AY a channel's level is
15 - the attenuation, the AY's own curve (`ay_model.py` AY_VOL): roughly 1, 0.85,
0.69, 0.57, 0.45, 0.35, 0.26, 0.17, 0.14, 0.08 ... for 0, 1, 2, ... Below
about 9 a channel is faint.

## Instruments: the driver's envelopes

`instrument NAME env=E vib=V vol=N`: a volume envelope, a vibrato, a volume.
Each restarts at every note (a note played again restarts them too). By
name: the driver's are our table set's (`tools/native/music/instruments.inc`,
below, *Our table set*), tick by tick (`music.py envelopes` prints them):

| env | the attenuation per tick (0 full, F silent) | sound |
|---|---|---|
| `none` | 0 | flat organ, as long as the note |
| `tick` | 0 0, silent | a 2-tick click |
| `stab` | 0 1 1 2 2 3 3 4 4 5 5 6, silent | a short plucked decay (12 ticks) |
| `crack` | 1 5 0 1 3 4 6 7 9 A, silent | a snap (10 ticks): the snare's |
| `burst` | 0 0 0 0 0 0 1 1, silent | an 8-tick burst: the kick's |
| `pluck` | 2 1 0 1 2 2 3 3 4, then 4 held | a quick attack, a short decay, a sustain: the leads' |
| `sigh` | 0 1 1 2 2 3 3 4 4 5 ... 5 6 6 7 7 7 7 8 8 8 8 7 7 6, then 6 held | a slow decay that swells back a little (30 ticks) |
| `swell` | F F E E D D D C ... 4 4 3 3, held | a fade in over half a second |
| `decay` | 0 0 0 1 2 3 4 5 6 7 8 9 A B E, silent | a 16-tick decay to silence |
| `stutter` | F, then 0 0 6 0 0 A 0 0 F again | a 9-tick stutter |
| `bump` | 1 0 0 1 2 2 3 4, silent | a soft 8-tick bump |
| `warble` | 1 2 3 3 4 5 4 3 3 2, again | a 10-tick tremolo |
| `fade` | 3 3 3 4 4 4 4 4 4 5 5 5 ... E, held | a long fade (~60 ticks) from 3 to 14 |
| `fade5` | 5 5 5 6 6 6 ... E, held | the same from 5 |

| vib | the period's offset per tick (+ is lower) | sound |
|---|---|---|
| `none` | 0 | |
| `vibrato` | ten ticks 0, then swings around the note deepening from ±1 to ±3 and slowing, settling at 0 after ~70 ticks | a delayed singer's vibrato |
| `vibrato2` | the same, starting at once at ±2, settling after ~50 ticks | |
| `vibrato3` | two swings of ±2, then 0 | |
| `scoop` | 8 6 5 3 1, then `vibrato` | the note scooped up into, then the vibrato |

A vibrato adds to the period, so it is deeper at high notes (+1 is 7 cents at
A4, 27 cents at A6) and on the AY's coarser periods a small one may vanish at
low notes. Ours swing around the note and settle on it, and the notes are at
A440 (each the AY's nearest period), so a vibrato'd lead stays in tune with
the bass and the chords.

## Our own envelopes

```
envelope NAME v v v ... hold | stop | loop [N]
vibrato  NAME v v v ... hold | loop
```

Values 0-15 a tick each: an envelope's are attenuations (0 the instrument's
volume, 15 silent), a vibrato's are added to the period. At their end `hold`
keeps the last value, `stop` falls silent (a vibrato: holds), `loop` goes
round from the start (an envelope: `loop N` from its value N, counted from 0).
A vibrato that loops must start at 0. A name the driver has (`pluck`,
`vibrato`, `none`...) is taken.

They go with the song (a race song's in the slot with it; `$84`'s and the
effects' in bank C6 with the driver, the same room as `$84`: below), in our
driver's form (below, *Our own driver*): an envelope a byte a run of up to
15 ticks at one value, a vibrato a byte a tick. Identical ones in a song,
or in `$84` and the effects, are kept once.

## Drums (the noise channel)

`drum NAME env=E vol=N noise=high|mid|low`. The noise's rate is the AY's
noise period 9, 18 or 31 (a hiss, a mid hiss, a low rumble); the AY has
white noise only. A drum's sound lasts its envelope (an envelope that holds
rings until the next hit or rest). A hit is 1-2 bytes whatever its drum (its
length left out when it's the last), each drum carrying its own rate
(below, *Our own driver*); a song has up to 95 drums.

**The AY has no fourth channel**: while the noise is heard, it takes the
quietest tone channel at that tick (the one with the highest attenuation, A
before B before C), turning its tone off. A rest or a decayed note on a tone
channel gives the drums a free place; otherwise the quietest voice drops out
for the drum's length. The demo's quiet chord plucks (C) are what the drums
take.

## Repeats, phrases, loops

- `[ ]N` costs 3 bytes, a phrase 2 to end (its first byte and its return)
  and 3 to play (4 transposed), `loop` 3 (and 1-3 to set its instrument
  and volume again: above), a channel's end 1 (the noise's 2).
  Phrases are shared by all the channels of one kind (tone or noise).
- The driver keeps a channel's repeats and phrases apart: repeats nested 4
  deep (a phrase's counted under those around its deepest call), phrases
  nested 4 deep (played inside phrases). `check` refuses deeper, with the
  reason.

## Sizes

| song | the limit | what `check` prints |
|---|---|---|
| `$81`-`$83` | 2,816 bytes each, with their instruments, drums and envelopes: the slot &7500-&7FFF, read from the disc (tracks 33-35) when the song is asked for | `the slot: N of 2816 bytes` |
| `$84` | the room left in bank C6 under the slot: 65 bytes past today's `$84` (406 bytes) with the effects `arcade.sfx`, 30 with `rally.sfx`, 26 with `chiptune.sfx`, its envelopes in it | `the sound's bank (C6): N bytes left` (the sound built as make builds it with make's other songs, this song's bytes in) |

What things cost: below, *Our own driver*. Our songs are 1.1-1.2 KB for 2-3
minutes with their repeats.

## The effects borrow channels

An effect mutes the music's channels it needs while it plays (a muted channel
goes on in time, unheard, and comes back mid-note):

| effect | channels taken | how long |
|---|---|---|
| `$87` tyre squeal | C | 8 ticks, 50-90 times a race |
| `$88` off the road | C | 11 ticks |
| `$85` a checkpoint | B, C | 120 ticks (2.5 s) |
| `$8D` the bonus count | B, C | 4 ticks, ~300 at the goal |
| `$89` a collision | B, C, N | 14 ticks |
| `$8A` the crash | A, B, C, N | 32 ticks |
| `$86` the countdown | all (the song waits for it) | 240 ticks |

So the lead belongs on A (only the crash takes it), the bass or harmony on B,
the part that matters least on C (the squeals take it most). The effects' own
noise borrows a tone channel the same way.

## Effects of our own

A `.sfx` file is a set of effects: its lines before the first `effect` are
the set's (`title`, envelopes, vibratos, instruments, phrases, a `tempo`
for all), then each effect a section, `effect NN name` (85, 86, 87, 88, 89,
8A, 8C, 8D; the name is a comment), its `tempo` (1 if none: its lengths in
ticks), its phrases and its channels. A set is whole: all eight. Three
sets are here: `arcade.sfx` (the game's: the user's choice), `rally.sfx`,
`chiptune.sfx`.

```
title   Arcade
envelope pip  0 0 0 0 0 1 2 hold
envelope ding 0 0 1 1 1 2 2 2 3 3 3 4 4 4 5 5 5 6 6 6 7 7 7 8 8 9 9 10 10 11 11 12 13 14 15 stop
vibrato  shine 0 1 2 1 loop
instrument beep  env=pip vol=1
instrument chime env=ding vib=shine vol=1
instrument blast env=ding vol=0

effect 86 countdown             # 240 ticks: a pip with each light, the green a chord
A: @beep [ G#5:6 r:54 ]3 G#6:46 v4 G#6:4 v7 G#6:4 v10 G#6:4 r:2
B: =A^-7 v3                     # A's notes a fifth down, louder at first
C: =A^-12 v4

effect 8A crash
A: @blast G#4>D#4:32
B: @blast C#4>G#3:32
N: @blast n3:2 n6>n31:30        # the noise: its rate swept down
```

Each effect plays on its channels (its header mutes the music's there and
gives the effect the driver's slots 4-6), and ends giving the music's
channels back:

| effect | its channels | how the game plays it | ticks a second | a length that suits |
|---|---|---|---|---|
| `85` checkpoint | B, C | once a checkpoint | ~48 | 120 ticks |
| `86` countdown | A, B, C | once at the lights, the race's song after it | 60 | 240 ticks, exactly |
| `87` squeal | C | a skid: again every 5-6 ticks (mostly one, at times 30-50 in a row) | ~48 | 8 ticks |
| `88` off the road | C | again every 5-6 ticks while off the road (10-130 in a row) | ~48 | 11 ticks |
| `89` collision | B, N | once | ~48 | 14 ticks |
| `8A` crash | A, B, N | three: the second 52-56 ticks after the first, the third 11-12 after it | ~48 | 32 ticks |
| `8C` music select | N | once; it loops till the race | 60 | loops |
| `8D` bonus count | B, C | again every 2-3 ticks, ~300 in a row | 60 | 4 ticks |

(the game as traced: the music's tick in the race and at the goal.)
So only the start of an effect played again is heard in a run: a squeal's
first 5 ticks, the off road's, the bonus count's first 2-3 (it must not
grate: soft, short), the crash's first 11-12.

- A channel left out of an effect is there as its end alone: the music's
  channel back at the next tick (a channel fewer taken). Not where the
  effect is played again in a run (the bonus count): each time the music's
  channel would drop out a tick.
- The countdown's channels are each 240 ticks (the lights change at 0,
  60, 120 and 180; the race's song starts at its end, `$FC`); `check`
  plays the race's song after it at tick 241.
- `8C` loops (`loop`, as a song); no other effect may.
- `B: =A^n` plays A's data (n semitones higher) with its own instrument and
  volume as its header sets them (`B: =A^-7 @soft v3`), until A's data sets
  them: a chord, or a unison, for the cost of a header. Only where the
  channels end alike (`85`, `86`, `8D`).
- **N** in an effect takes notes, not drums: `n1`-`n31` are the AY's noise
  periods (high to low: `n9`, `n18`, `n31` are the drums' high, mid, low),
  `n4>n20:12` a sweep, with instruments, vibratos and volumes as a tone
  channel's (the tool starts the channel with `$F3 0`: the noise's period
  follows tone C's, which its notes set; C is the effect's, silent). On the
  AY the noise is heard on the quietest tone channel (above).
- Slides: a slide is 2 bytes more than its note.
- Instruments: 16 a set (those alike in envelope, vibrato and volume count
  once), shared by its effects.
- The room: the effects, their envelopes, `$84` and its envelopes share C6
  (below, *Our own driver*); `check` gives the room as `make` would build it.

`check SET.sfx` prints each effect's bytes and ticks, plays each alone on
the model as the file says (`ay_score_check`; the noise's period on the AY
each tick its note's `nK`, none in a rest), each over a race song (at its
end the music's channels muted and the noise's period as its ends declare,
also with another effect holding the music's four: an end gives back what
it declares, no more; its slots off), the countdown's song at tick 241 with
the countdown over as it starts, and the room; it fails if any of that
doesn't hold (`make native-test` runs it on `EFFECTS`).
`effects SET.sfx OUTDIR --mp3` renders each effect alone and a montage
(~42 s: the countdown into make's `$82`, a skid, a checkpoint, off the road, a
collision, a crash as the game plays them over the song at ~48 ticks a
second, the bonus count's run at 60, then the music select's loop).

## Building and testing

- `make SONG_81=file SONG_82=file SONG_83=file SONG_84=file EFFECTS=file`:
  any of them; those not given stay the Makefile's (ours: `arcade.sfx` the
  effects). Each must be a file: an empty one (`SONG_84=`) is refused, the
  driver plays a song for each command and a whole set. The choice is kept
  in `build/native/music.txt`; changing it (or the file) builds the sound
  again. If bank C6 can't hold it, `make` stops at the driver's asserts and
  `music.py room` says by how much. `make native-test` with the same
  variables tests that game, `music.py check` on its `EFFECTS` first.
- `tools/native/sound_equiv.py` (in `make native-test`): what our sound
  plays, held to its golden data (`data/sound_golden.json`; below).
- `tools/native/sound_test.py` (in `make native-test`): the emulator against
  `ay_model.py` (below, *Our own driver*: its tests).
- `tools/native/music_test.py` (in `make native-test`): the tool on small
  songs, what it must refuse and what it must play as written (on the
  model): its limits, the loop's instrument set again only where needed,
  slides of any size and transposed; the effects: files refused with their
  reasons, others played as written (a whole set, a channel left out, `=X`,
  a note of a tick among slides, a loop's instrument); three big race songs
  in the slot, one past it; C6's room with a set (one too big too) as rasm
  builds it; our table set.
- `music.py wav ... --rate 48|60` (the song's own by default), `--countdown`
  (a race song from the lights, its countdown first: make's `EFFECTS`', as
  the game plays it), `--seconds S`, `--mp3` (ffmpeg). The WAV is the AY's
  three channels and its noise as the CPC's speaker gives them (mono).

## Our own driver

`src/native/sound.asm`: the game's commands (`$81`-`$90`), seven slots (the
music's A, B, C, N; the effects' 4-6) and the slot's handover, the songs and
effects compiled by `music.py` into a bytecode of its own, with our *table
set* for what the files name (below, *Our table set*).
`tools/native/ay_model.py` is the driver in Python, the emulator's AY
registers the same after every tick.

```
make                                                  # the game
make native-test                                      # and its tests
make native-sound-mutants                             # its mutants caught
python3 tools/native/music.py check x.song --as 82
python3 tools/native/music.py room                    # C6's room, as rasm builds it
python3 tools/native/music.py sizes                   # each song and effect's bytes
python3 tools/native/music.py wav x.song a.wav --as 82 --countdown
python3 tools/native/music.py effects arcade.sfx out/
python3 tools/native/sound_equiv.py                   # what plays, against the golden data
python3 tools/native/sound_equiv.py --bless           # the golden data from what plays now
```

What's to know as a composer:

- Limits: repeats 4 deep and phrases 4 deep, counted apart (a phrase's
  repeats counted from its deepest call); 16 instruments a song, 16 for a
  set of effects (those alike in envelope, vibrato and volume count once);
  the notes A2-G#8 as played, a note's byte 1-95 as written (before the
  song's or a phrase's transposition); a slide 2 ticks at least; 95 drums a
  song. `check` refuses the rest, with the reason.
- Sizes: a note 1-2 bytes (its length left out when it's the last), a
  slide 2 more, an instrument change 1 byte (`$E0`-`$EF`), `v` 2, a repeat
  3, a phrase's call 3 (4 transposed) and its end 2, `loop` 3; a drum 1-2.
  `music.py sizes` prints each song's and effect's.
- Room: the slot 2,816 bytes a race song, with its instruments, drums and
  envelopes; C6 under it 65 bytes left with `arcade.sfx`, 30 with
  `rally.sfx`, 26 with `chiptune.sfx` (`music.py room`; only `snd_end`
  under `SND_SLOT`).
- Time: a tick costs the CPU ~1,060 NOPs on average (`sound_test.py`'s
  run; its budget 1,200), at most ~5,600 (a crash's three channels starting
  over the race's song: `sound_test.py` holds each set's montage to its
  budget, 5,637 / 5,376 / 5,645 with `arcade.sfx` / `rally.sfx` /
  `chiptune.sfx`): a slide's sizes are taken at its second tick, not with
  the rest of an effect's start.

The bytecode (ay_model.py's docstring has it whole). A channel: `$01`-`$7F`
a length in steps (after a note, a rest or a hit its length; alone, the
last again, its envelope and vibrato from their start); `$80` a rest;
`$81`-`$DF` a note (the period table's, plus the channel's transposition;
an effect's noise: its fine period; the drums: the song's drum); `$E0`-`$EF`
an instrument; `$F0 v` the volume; `$F1` the end; `$F2 m` an effect's end,
the music's channels in m given back (A 1, B 2, C 4, N 8; `$80` all four);
`$F3 p` the noise's period (0: tone C's; not while muted); `$F4 a` a jump;
`$F5 n` ... `$F6` a repeat; `$F7 a` / `$F8 t a` a call (transposed by t),
`$F9` its return (a phrase's first byte its repeats' depth); `$FA to` the
next note's slide's end; `$FB` the countdown first (a race song's A;
`$8E`-`$90` start past it); `$FC` the countdown's end. A hit sets its
drum's envelope and volume, and its noise's period unless the channel's
muted or an effect's noise is playing (slot 6, where every effect's N is);
a length alone on the drums is the hit again. A song's header: its tempo,
its instruments (5 bytes: envelope, vibrato, volume), its drums (4:
envelope, volume, the noise's period), its four channels and their
transpositions; an effect's: its first slot and channels, the music's
channels it mutes, unmutes and silences, the noise's period 9 or not, its
tempo, the set's instruments, a channel 6 bytes (its output, data,
transposition, instrument, volume). Envelopes: `(n - 1) << 4 | a`
attenuation a for n ticks, `$F0` silent, `$F1` held, `$F2 k` on from byte
k; vibratos a signed byte a tick, `$80` held, `$81 k` on from byte k.

### Our table set

The driver's envelopes and vibratos the files name (`env=pluck`,
`vib=vibrato`), the drums' rates (`noise=mid`) and the notes' periods
(`music.py OURS`): the user's choice, by ear, of three designs (A, B in
tune, C at A440), C:

- The tuning: A4 = 440 Hz, each note the fine period whose AY period is the
  nearest to it (the driver's `ay_period`: the AY's nearest), up to C6
  within 10 cents of A440.
- The vibratos: a singer's gesture (ten ticks still, then swings deepening
  and slowing for 60) centred on the note, then still on it: the leads in
  tune with the bass and the chords.
- The drums: each hit sets its own drum's rate (no `$F3` in the drums'
  channels), not while an effect's noise plays (slot 6, where every
  effect's N is): after a squeal, off the road, a collision or a crash the
  drums at their own rate from their next hit.
- The envelopes: holds and ramps (`sigh`, `swell`, `stutter`, `warble`,
  `fade5`, which no song of ours plays, after their names).

They live in `tools/native/music/instruments.inc`:

```
envelope pluck   2>0:3 1>4:6 hold               # a ramp 2 to 0 over 3 ticks, 1 to 4 over 6, held
vibrato vibrato  0:10 ~1>3.25:60/7>10 0 hold    # 0 for 10 ticks, a swing around 0 deepening and slowing
```

`v`, `v:n` (held n ticks), `a>b:n` (a ramp, both ends in), `a~b:n/p` (a
swing from a to b and back every p ticks: `b1>b2` its far end moving,
`p1>p2` its period), `~d:n/p` (a swing around 0), then `hold`, `stop` or
`loop [k]`. A song's own envelopes and vibratos are as before.

### Its tests

- `tools/native/sound_equiv.py` (in `make native-test`, ~30 s; `--fast`
  1 s): what plays, against `data/sound_golden.json`: our songs and effects
  on the model, the AY's registers R0-R10 after every tick digested a group
  of runs at a time, and what's heard (each command alone, demo.song as
  `$84` and `$81`, the montage with each set, each effect over each race
  song from 10 places, every pair of effects 1-20 ticks apart, quiet ticks
  and resets, the game's own commands as the native gave them over the
  attract, timeup and goal flows, `data/sound_cmds.json`, 60 random songs
  and sets, the hand-made cases of `sound_cases.py` with the noise
  following tone C at AY periods 30-33, its race song and set through the
  front end's former limits: slides past 255 fine periods, sliding
  channels played transposed, `n8 n17 n26`, envelopes in a channel;
  4,074,803 ticks), and the table set itself (the periods, every envelope
  and vibrato a tick at a time). The random songs' and sets' texts are
  digested apart: a change in Python's `random` says "its inputs differ",
  not a sound changed. A difference names its group (or the table set's
  envelope, a group gone or new), the items in it and the tick it
  starts from (a block of 2,048), and whether it's heard or only in
  registers no one hears; `--bless` writes the golden data again from what
  plays now, printing what changed: for a change meant (and heard, or not
  heard at all), never to make a test pass.
- `sound_test.py`: the emulator a tick at a time against `ay_model.py`,
  R0-R10 every tick (every command, the montage over its race song, the
  game's commands, the hand-made songs and effects of `sound_cases.py`
  through what the files never do: garbage, the limits, every end, the
  read's limit, envelopes held past 256 ticks, A3 then A4, the noise over a
  low C and following C at AY periods 30-33, an effect sent again
  mid-repeat and after a reset, a song's and the slots' silent start; its
  race song and set through the former limits, in the slot; 28 random
  sets), within its budgets (1,200 NOPs a tick on average, 6,183 at most
  on the game's data, 20 bytes of stack), every instruction run; the other
  sets' discs (`build/native/sets/`) `--quick`.
- `music_test.py`: the tool's cases.
- `tools/native/sound_mutants.py` (`make native-sound-mutants`, ~2 min):
  changes to the driver, its model and the back end, each caught by a fast
  subset of the above.
