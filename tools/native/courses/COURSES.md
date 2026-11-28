# Designing courses for Cross Country

The game's courses are text: a *set* of courses is a directory here
(`tools/native/courses/<set>/`), one file a stage and a file for the set,
compiled by `tools/native/coursec.py` into the set's image
(`tools/native/setimage.py`: the course data at its places, every other
byte 0; make's `COURSES=`, `build/native/set.img`), which the build reads
(`course.py`, `banks.py`, `rehost.py`, `horizon.py`, `gfx.py`). The tests
play a set against its reference, `tests/reference/<set>/` (below).

`cross/` is the game's: Cross Country's own courses, "High Passes", in our
own vocabulary (the bends' pictures, the hills, the colours and fades),
written by its generator (`coursegen.py` with `design_b.py` and
`vocab.py`: below) and make's default (an empty `COURSES=` too).

```
python3 tools/native/coursec.py check tools/native/courses/cross      # compile, the engine's limits, the room
python3 tools/native/coursec.py plan  tools/native/courses/cross plans.png
make COURSES=tools/native/courses/myset            # the game with another set
make native-bless COURSES=tools/native/courses/myset REASON='...'  # a set's reference first (below)
make native-test COURSES=tools/native/courses/myset DISC_MIN_attract=... # then its tests, its numbers given

python3 tools/native/courses/coursegen.py          # cross/ written again (design_b.py, vocab.py)
python3 tools/native/courses/vocab.py old/ mine/   # a set in the decompiled vocabulary (see/drive pairs; old/:
                                                   # coursec.py decompile's, say) with our vocabulary
python3 tools/native/coursevocab.py tools/native/courses/cross   # its generated pictures, at the horizon
python3 tools/native/course_bot.py build/crosscountry.dsk tools/native/courses/cross LRRL --native=build/native/core.sym
                                                   # the racing bot's times a stage (--timed: its margins)

python3 tools/native/coursec.py decompile build/native/set.img out/   # a set's image's courses as text

python3 tools/native/roadc.py check tools/native/courses/cross      # the set's road: the engine's limits, its consistency (cross/'s: none)
python3 tools/native/roadc.py sheet tools/native/courses/cross road.png   # its 22 shapes as the native draws them
python3 tools/native/roadc.py bin tools/native/courses/cross road.bin     # road.bin (make's build/road/road.bin)
```

`check` compiles the set, refuses what the engine can't take (*errors*,
exit 1: below), plays each stage at top speed and slowly on a model of the
course part of the race loop (and at its worst for what must be done by the
fork: every speed, a record read a loop late, the bends' x-200 edge)
and warns of what will look or play wrong
(*warnings*), and prints the bytes each list takes and the room left.
`make` refuses a set with errors (setimage.py runs check, with make's
`TIME_PLUS`: `check --plus N` for another). `plan` draws
each stage from above, its bends at their radii, with its hills under it.
`decompile` writes an image's courses as text in a plain decompiled
vocabulary: the data form (profiles, numbered sequences and hills, fades
as colour bytes, hills' shared tails as `= other from K`) under fixed
names (the sequences `gentle` ... `s-out`, the hills `widen`, `narrow`,
`rise1`-`3`, `dip1`-`3`, `crest1`-`3` and their halves); its times carry
the image's `TIME_PLUS`. It compiles back to the same image.

`make native-test` runs `tools/native/course_test.py` (`--ours`: cross/'s
image and layouts by setimage.py's check): the cases' base, cross/
decompiled (its set image, at `TIME_PLUS` 0, with cross/'s road and its own
texts), compiled onto a blank image is cross/'s image region by region,
course.py reads its lists as compiled (bank 3's free bytes no stage's),
stage 1's pictures 3 bytes longer move the fork's lists and the code's
literals follow them, check finds no errors and no warnings on it nor
errors on `COURSES`, and 56 edits to it are each refused (49) or warned of
(6) for their reason, or taken (1), the same in both ways (the edits by
its literal lines, so a change to cross/ re-bases them by hand; the six
room cases' sizes from the base's own room, each just past its limit: 1
byte, bank 5's 2, its records all even, the disc a sector); and our own
vocabulary: coursegen.py writes cross/ byte for byte, cross/'s image is
the one pinned (`CROSS_IMG`, make's `set.img`: a change to cross/, the
compiler or the vocabulary's generators moves it, and is pinned again once
looked at), check finds no errors and no warnings on cross/, its image
decompiles and compiles back to it, its compiled bytes read back as the
text says, the text parsed by the test on its own and the pictures drawn
afresh (each stage's drives in order; its pictures in order, each `lead`
before its drive or at its `see` line, each the change the text makes
there as the player sees it, mirrored by its view, ending at the horizon
its way's whole bend; the sequences laid out entries, exits, S's,
same-way, each once; the hills' pairs; each fade's steps a level a
channel toward the next stage's inks, its marks, its sky off the sprites'
inks where it can be), each of its picture sequences goes from the bend
before to its own, and 21 edits to cross/ are each refused (14), warned of
(4) or taken (3) for their reason. And `tools/native/road_test.py`, the
road's (below).

## A set's texts

Beside its courses a set may hold numbers of its own, each a text that a
set without it takes cross/'s for: `hiscores.txt` (the high scores,
`hiscores.py`; its route icons by the set's own route codes, each stage's
`route`), `sizes.txt` (the objects' sizes by depth, `sizes.py`: without
one `tools/native/data/sizes.txt`, the steps the game draws at, cross/'s
the same), `traffic.txt` (`traffic.py`), `physics.txt` (`physics.py`) and
`layouts.txt` (the pictures' layouts, `tools/native/layouts.py`: each
layout the box of the sprites our art draws, taken by the build only as
the art's, `layouts.py check SETDIR`: every sprite on our art, nothing the
art draws left out; a `layouts` line in sizes.txt is refused). A kind or a
word a text leaves out takes the same (the modules' DEFAULT). A change to
the art that leaves a sprite blank or draws one no layout has stops the
build until the text is written again and the tests' numbers looked at.
So a set without any of the five builds as cross/ does: cross/'s courses
and road without them make cross/'s disc byte for byte.

cross/'s texts are the defaults, so tools/native/courses/cross must be
there for any set's build: without it the Makefile refuses, naming the
texts it needs and saying to put cross/ back, the game's own set, and so
do hiscores.py, traffic.py and physics.py when a set's text takes their
DEFAULT. Two rules stay rules, whatever a set's texts: a set's traffic
sizes must be ours (roadc.py check: its perspective is fitted to them,
`sizes.py DEFAULT`'s traffic line), and the brakes' two numbers move
together (physics.py check: step x #44000 = fall x 8, `BRAKES_RULE`,
cross/'s 12 and 417792).

A set built with `models random` (traffic.asm's random models,
`TC_BY_SPEED 0`, which cross/'s `models speed` never assembles) has a test
of its own, `make native-test-bare` (native-test's: `build/bare`, cross/'s
set with `models random`, its disc `334072e0`): its routines checked
against logic_spec.py's models and the random branch's mutant caught
(`--mutants`: tc_make's `and 6` an `and 4`).

## Cross Country's courses (cross/)

`cross/` is "High Passes": the road is the opponent. 14-19 bends a stage
at radius 40-90 (45 at least on stage 1), 771-1,586 degrees of turning:
chains of S-bends, bends tightening into hairpins, double apexes,
switchbacks on 3b, A and E, goal B's spiral passing over itself (a
bridge), goal C's zig-zag along the canals; 0-12 hills a stage (crests,
dips, held climbs); sparser scenery close on the bends' outside; a pair of
chevrons before every bend (up to six before a chain), four before a
hairpin; arches on 2a and C; no six lanes. The stages use `crest1-3`,
`dip1-3` and the held `rise2`/`rise3` halves (no `widen`, `narrow`, nor
graphic set 1).

Its vocabulary is ours ("Our own vocabulary", below): the bends *smooth*
(every change of curvature eased over 8 units, a clothoid; the picture
(60 / R)^0.8, 56 pixels at the horizon at radius 60, its offset as d^1.25
over the road; two classes, `tight` to radius 52 drawn at 47 (68 pixels)
and `open` drawn at 60; 12 profiles a change: 10 sequences, 110 profiles);
the hills *swells with a view* (a slow climb, a quick drop over the crest,
the road seen again far below; the dips a drop and a long, gentle climb
out, seen whole) on our own road (*true land*: "Our own road" below, the
panorama on the road's top); the colours *a day's journey* (dawn on the
coast, the morning on level 2, 2b at dusk, the day on level 3, the
afternoon golden on level 4, 4b at night and 4c at sunset, the evening at
the goals; the roads pale in the morning, darker as the day goes; fades of
8 steps).

It is written by `coursegen.py` from `design_b.py` (each stage's spec: its
kind of bends from a menu, their radii, its hills, scenery style and
families, a seed; and the hand-made ones: stage 1's chains, 3b's pass, B's
spiral, C's dikes, E's descent): the layout from the seeds, checked
against the engine as it goes (and by `check`), bank 3 filled, the stages'
files written in the decompiled vocabulary (see/drive pairs) into a
scratch directory (the set's frame, its stages' files, their headers'
fixed lines and the fork section's drives, and the planner's numbers, the
sequences' and hills' lengths, fixed in coursegen.py), then `vocab.py`
puts our vocabulary on them (each `see` 18 units before its drive the
drive's `bend` line, the colours the place's inks, set.course the
pictures, hills and fades, the fork section's drives `bend` lines too, but
the split's picture, a `see` at 16: below, The lead) into cross/; the same
design writes the same files (course_test.py checks it). Change the design
or the vocabulary and run it again, or edit the files by hand (the
generator then no longer writes them).

**The times.** A checkpoint's time covers its stage and the fork section
after it (the first stage's from the green light; a goal's to 1948, where
the timer stops). The timer counts the main loop's handshakes (its jobs,
flow_frame), 60 a second, not its frames: where the game lags, its time
runs slow too. The racing bot (`tools/native/course_bot.py`: high gear,
the course's bends known and braked for to the speed at which full
steering holds the line at the radius, the traffic steered round) drives
the five routes on the native (`course_bot.py crosscountry.dsk COURSES
ROUTE --native=core.sym`), the traffic of difficulty 1. cross/'s times
come from its mean over ten traffic seeds (the clock held: `BOT` in
design_b.py), with 16 seconds to spare at the first checkpoint and 2 fewer
at each after (`margin_first`, `margin`), less make's TIME_PLUS (10, which
they assume): difficulty 1's; difficulty 0 has 2 seconds more a stage, 2
has 2 fewer (and its traffic is denser; 0's lighter). A stage's most is
87 s (difficulty 0's 89 with TIME_PLUS is 99, the clock's cap): stage 1's
83 (85 at difficulty 0) leaves room for a TIME_PLUS up to 14 (`make
TIME_PLUS=15`: check refuses 85 + 15); coursegen.py says so of a stage the
rule takes to that most or past it (the seconds lost) or under 40 s (those
added).

The bot's luck with the traffic changes with any byte of the game, the
times' and the depths' too (tc_touch touches a car by its x at the car's
line through the scroll there, v_scroll_at_car, which the pictures and the
game's timing move), so the rule is judged on 100 games (the ten seeds and
ten more, 2222 3333 4444 5555 6666 8888 9999 11111 13579 24680): on the
final road 13 gave 76 goals, 16 86 (the medians tightening at every
checkpoint), 18 86. With these times (`--timed`, `BOT_FINAL`: the runs that
finished the stage) the bot reaches the goal in 42 of the 50 games (time
ups on 4a, 4b, 4c three times, A, D and E; no crash) and 45 of 50 on the
other seeds, the median time left 15.5 / 14.3 / 12.4 / 9.2 / 7.5 s at
checkpoints 1-4 and the goal (a stage's time at its start less its
section's, a time up 0; ranges 13-19, 6-21, 2-20, 0-22, 0-22; 15.4 / 15.0
/ 12.3 / 10.6 / 8.4 on the other seeds), tightening along the route; its
means there within 2.0 s of `BOT` (4d), each stage's header has both.

The clock holds at 99: a checkpoint adds the next stage's time to what is
left, and what goes over 99 is lost, so the margins add up only to 99 less
the next stage's time (the bot without traffic starts most stages at 99),
a limit for a design that wants a stage to be won back on the next. After
a change to the bends or the road, measure again (`course_bot.py ...
--seed=N`, the mean of the runs into `BOT`) and see what the bot has left
at each checkpoint (`--timed`: the game's own clock).

A set's physics move the bot too (`physics.txt`; the bot takes its grip
and brakes from the build): cross/'s grip is `$D7` (215), a notch weaker
than the design's `$D6` (214), which gave 196 goals of 288 and a lap index
of 100.48, out of the noise; on `$D7` the bot's 288 games (six seed sets
of 16 routes x 3 seeds) give 237 goals and a lap index of 99.56, every set
within 98.0-102.2. A set's physics are what `tools/native/physics.py
check` takes: among the game's limits the torque at most 63 (the native
doubles it twice in its byte), besides the design's rules and margins (its
docstring). The balance's bar is the native bot's own games
(`tools/native/bot_games.py`, `make native-bot`): 288 games on the
reference's build (221 goals, 754 bumps, 0 crashes), kept beside it
(`tests/reference/cross/bot_base.json`, the manifest's extra; `make
native-bot-compare`'s base by default).

**The frame rate.** Hills and bends cost the native pictures: every stage
should average 8 pictures a second at least, a floor measured, not
enforced (neither `check` nor `make native-test` knows it), on a flow's
input script (the autopilot's or the reference's) played on the native
with the disc timed. cross/'s, every stage measured (the bot's LLLL, LRLL,
RLRL, RRLR and RRRR, seed 0), the lowest 4a's, 8.99 (3c 9.40).

**A set's reference.** A set blessed as the tests' reference
(`tests/reference/<set>/`, `make native-bless`) has its files pinned by
it: every file of the set's directory (cross/'s 16 courses, road.txt and
its texts) and the frozen texts the build reads (tools/native/data/), each
by its md5 in the reference's manifest. An edit to a course or a text of a
blessed set fails native-test's first line (`reference.py check`) until
the set is blessed again with the build it makes, or, where the build is
the reference's byte for byte (a comment, a field nothing reads), pinned
again (`reference.py pin REFDIR NB DSK --set=DIR --reason=...`). Its
flows' input scripts are the native autopilot's on the blessed build (a
script with a job run again refused), so a build of the set that plays as
the reference does makes them again byte for byte (`make
native-autopilot-test`); the racing bot's base beside it, `bot_base.json`,
made again after each bless.

**The tests' numbers.** A few tests hold numbers of the courses' own: the
Makefile's `DISC_MIN_*` (the disc's reads each flow makes, at least),
`PUTBACK` (where in the timeup flow, or in the flow an entry names last,
`x/600/PB:1,Xs:1/goal`, the reader's put backs can be made: `disc_test.py
--putback` takes each case the first time the main loop finds the reader
at it, and a set's disc layout moves those times) and `ARCH_*` (the
arches' runs: handshakes of the goal flow by the arch zones, the pictures
each must check; for C's, `ARCH_C`'s fourth and fifth words, the x the car
is held at beside the pillars and the arches' bytes it must see in the
car's window, as for 2a's `ARCH_2A`'s third). The Makefile picks them by
the set's directory's name: `cross` (cross/'s, and an empty `COURSES=`'s);
another set has none: it is blessed first (`make native-bless
COURSES=... REASON=...`; native-test on a set without a reference stops
with "bless it first: make native-bless"), and then its tests stop at once
naming the ones to give (`make native-test COURSES=... DISC_MIN_attract=...
PUTBACK=... ARCH_MIN=...`), from its flows (`disc_test.py` prints the
counts and the put backs' handshakes, `--putback=` with no `--hmax`; the
zones are where the goal flow's slots hold arches); building it needs
none. The put backs' handshakes move with the game's timing too, and with
the scripts' pace: "never at it" is the sign. cross/'s are found on the
autopilot's scripts (the race from handshake 357): PUTBACK's entries (hid
5 and park 156 in one run on the timeup flow, hticks 5369 and xl 10137 on
goal RRRR's, hseek 5365, x and xs 153, xg 4609), the arches' zones
(`ARCH_2A`, `ARCH_C` and `ARCH_TIMEUP`'s handshakes), `DISC_MIN_*`'s
counts (the Makefile's comments). `make native-test` also wants the goal
flows (the reference's scripts, one a route of GOAL_ROUTES) to reach their
goals.

## The frame (code, not courses)

Every stage is **1,948 units** long to its fork (`stage_step`'s `#079C`):
about 44 s at the game's top speed, cross/'s 300 (its `physics.txt`: 2.93
units a race loop, 15 loops a second). The compiler's checks play at a
top speed of their own, 293 (2.86 units a loop, about 45 s: coursec.py
TOP); at 300 they find the same on cross/, 0 errors and 0 warnings. Then the fork
section: at 63 the branch is the player's side, at 160 the next stage is
picked (`stage + level + 1 + branch`: the pyramid, 15 stages, five levels),
at 362 the gate, then the next stage from 0. The last level's stages (A-E)
are the goals. The logic finds the lists through the stage table
(stage_table), but for two places that name them by address: stage 1's
pictures and drives in `cv_step` (the course's end) and the fork
section's in `stage_step` (at 1948): the compiler writes those four
literals with the lists; and stage 1's road and marks in the race are
`cd_race_on`'s two literals (`ld hl,#292A`, `ld hl,#293F` at the race's
start: bank 10's road colours of stage 1 are the demo's only), which it
writes from stage 1's colours (15 regions in all, 31,195 bytes:
`coursec.py REGIONS`). A stage can't be longer or shorter, the pyramid
can't change, the traffic is 2 cars spawned by code (a stage gives only
how often it tries), and the roadside has 6 slots, one object out a loop.

**Left and right.** `L` is the screen's left. On stage 1 at 812, in `795
drive L 63` after `777 see L standard`, the road bends left to the
horizon, `v_bend` is 2, the profile at the horizon (`v_profile`) -69
pixels, the clouds move right on the screen (the view turning left) and
the autopilot holds left; at 1015, in `998 drive R 60` after `980 see R
standard`, all of it the other way (`v_bend` 1, +69, the clouds left, the
autopilot right). `plan` draws `drive L` turning counter-clockwise.

**Distances.** An event at distance d shows at the horizon at d and reaches
the car about 20 units later (an object lives 20 units, whatever the speed).
A picture sequence plays a profile every 2 units, a hill a pair every
2 x (rate + 1) units, but at most one step a race loop: at top speed (2.86
units a loop) both run slower than written, and a list's next record waits
until the sequence before it has ended.

## A stage's file

```
# s00_1.course: stage 1 ...
stage    1                  # its name (set.course lists the files in their order)
time     75 80 70           # seconds given at difficulty 0, 1, 2 (make adds TIME_PLUS: 10)
traffic  3F 4F 1F           # loops between the traffic's tries, difficulty 0, 1, 2 (hex)
colours  38 2F 2A 29 3F 29  # colour bytes (00-3F): sky, ground, road lit, dark, marks lit, dark
horizon  D480 8000 0A       # the panorama's place (horizon.py's: the art's)
route    00                 # the ranking's route code (the icons sum them)

bends
  # a gentle left bend, radius 121
   143 see L gentle         # a picture sequence starts at the horizon
   161 drive L 121          # the car is in a left bend of radius 121
   259 see L gentle-out
   277 drive straight
  ...
  2029 see end              # the lists' ends (never reached: the fork at 1948)
  2048 drive end

shapes
    10 set 0                # a graphic set's tiles
   100 hill dip2 rate 3     # a hill sequence, a pair every 2 x (3 + 1) units
  1880 set 17               # the fork's sign's tiles

objects
     5-105 every 4: L palm, R palm      # a run: 5, 9, ... 105, the items in turn
   704 R palm
  1115 1125 1135: L palm                # a list: each of these distances
   735-770 every 5: R sign 0, L palm
  1920 R fork
```

A `#` after a space (or at a line's start) begins a comment. Each section
is its list, in the file's order (a record whose distance is before the
one above it is taken at once after it). Numbers are decimal but where
hex is said.

**bends**: two lists in one section, each in its own order:

| line | the engine |
|---|---|
| `D see L\|R name` | the picture: at D (and when the sequence before has ended) the sequence `name` (set.course) starts, mirrored when its way is not the one written |
| `D drive L\|R radius` | the physics: from D the car is in a bend of that radius (in units: a bend of length l turns l / radius radians). The push out is `($443 / min(radius, 127) - 1) x speed / divisor` (the set's `physics.txt` grip divisor: cross/'s 215, `$D7`, The times); under 64 the car understeers above speed 147 |
| `D drive straight` | the road straight. The last drive before the end must be straight (the panorama comes home before the fork) |
| `D see end`, `D drive end` | the lists' ends, at 1948 or later (a picture end before 1948 starts stage 1's lists again: `cv_step`) |
| `D see raw XX`, `D drive raw WW R` | a record's bytes as they are |

Write the picture about 20 units before its drive: the bend appears at the
horizon when the push is still 20 units away. A bend is an entry (it ends
bent), parts (an S, a double, a triple S) and an `-out` (it ends
straight), each started where the one before ends; check warns of a
picture jumping more than 12 pixels from one sequence to the next. A
sequence of n profiles takes n + 1 steps (its `#FF` is read at a step
too), a step every 2 units but at most one a race loop: at top speed n + 1
loops, 2.86 units each. **The last sequence must have ended by 1948 at
every speed**: the fork's reset leaves it running (`v_profile_seq`,
`stage_step`), and the picture stays frozen through the fork and the next
stage. A sequence written in the last few units is skipped at top speed
but taken at any lower speed; a loop covers 2.86 units on the straight but
2.86 x (R + 7) / R on the x-200 edge of a bend of radius R
(`st_bend_distance`: R + x/32, x up to 200), ~3.4 at R 40. Check takes the
worst: a record read a loop late, then each step a loop at that pace (or 2
units a step below 2 a loop), each record waiting for the one before; on
stage 1, `standard`'s 11 steps from 1913 on the straight end by 1947.3,
from 1914 not (1948.3). It refuses it on stages 1-4d, and in the fork
section by its gate at 416 (the same model); it warns on a goal.

**shapes**: `D set N` loads graphic set N (0-30; the fork's sign 17, 2b's
farm boards 18, the arches' tiles 19: natively only the sprites' matter,
`gfx.py`); `D hill name rate R` plays a hill sequence. A hill runs until
its last pair, which stays (a `rise2-up` holds the road rising until a
`rise2-down`). A record waits while a hill runs: a hill before 1880 can
hold `1880 set 17` back (check plays it, and takes the worst as for the
pictures: each hill step a loop on the bends' x-200 edge, the set read a
loop late). At 1948 the fork forces the flat road: a hill still running is
cut (check warns); **six lanes must be closed** (`hill narrow`) before it:
the flat road is four lanes at once under the car, and the width's offset
(`v_shape_delta`) stays for the next stage's first shape (`gs_flat_road`):
check refuses it.

**objects**:

| item | the record (type, layout) |
|---|---|
| `L family`, `R family` | scenery on the road's left or right edge (types 9, 10; the family's first layout, its six sizes after it) |
| `L sign K`, `R sign K` | a sign of kind K, 0-3 (types 7, 8, layouts `$2E` + 6K) |
| `R fork` | the fork's sign (`$94`, set 17's): about 1920, stages 1-4d |
| `arches` | an arch zone opens, the next closes (type 28) |
| `arch` | an arch (type 29), inside a zone, on the flat |
| `L $XX`, `raw TT PP` | a layout or a record as they are |

`A-B every S: item, item ...` is a run (the items in turn); `D D D: item`
a list. Objects stand on the road's edge (no other offset). A stage can
show only the families its sets load (scenery.py's `OBJECTS` tells which
stages; a set's load can swap them, 2b's set 18); one sign kind's tiles at
a time (a group of another kind mustn't come out while one is out); signs
go in groups of 4, 10 units apart, about 40 units before a bend, on its
outside: kind 0 (on the right) before a left bend, kind 1 (on the left)
before a right one, kinds 2 and 3 before S-bends. The lap's time banner
shows until the first curve or sign: leave the first ~90 units for it.
One object comes out a loop, into 6 slots, each living 20 units: rows
denser than every ~3.5 units fall behind (check warns past 9 units late).
**Set 17 (the fork's sign) writes over every family's tiles** (the sprite
image's VRAM `$2740`-`$2D40`; the families lie in `$2400`-`$2D40`): no
scenery out within 20 units before set 17, nor after it, and the fork's
sign only after it. Any set's load draws the objects still out with its
tiles where it overlaps theirs (an object at 983 is out until about 1003).
Check plays the sets' loads against the objects out and coming out, VRAM
range by range, at top speed, as written and at the worst (an object out
20 units from its distance, (20 + 2.86) x the bend's factor at top speed;
a set read as late as the hills before it allow), and refuses an object
out while its tiles aren't in. A layout's six sizes must lie in bank 3's
248 frames (`L $F2` at most).

**Scenery families** (scenery.py): palm (1), wall (2a, B, C), poster and
farm (2b), monolith (3b), oak (3c), clumps and tuft (4a; tuft on D too),
cypress (4b), autumn (4c), tower (4d), lodge (A), spire (C), bush (D),
blossom (E); 3a has none.

## The set's file

```
set decompiled
stages  s00_1 s01_2a ... s14_E      # the stages' files in their order (1, 2a, 2b, 3a-3c, 4a-4d, A-E)
profiles profiles.txt               # the curve profiles
road road.txt                       # the road: its 22 shapes (below, "The road")

sequences                           # number, name, its way as stored, its profiles
   0 gentle       L  1-10
   1 gentle-out   L  11-19 0
  ...
hills                               # number, name, shape/horizon pairs
   1 widen        19/4 20/4 21/4
  14 rise2-down   = rise1-down      # the other's bytes (shared)
  ...
fork                                # the fork section's bends (as a stage's)
    16 see L standard
    64 drive L 62
  ...
fades
  fade 1 L                          # at stage 1's fork, the left: into 2a's colours
    34 2F 2A 29 3F 29               # a step every 8 band phases
    ...
    3D 1E 2A 29 3F 29               # the last: 2a's own colours
```

This is the data form (`coursec.py decompile` writes it; cross/'s own
set.course is in our vocabulary instead: below). Sequences, hills and
fades are laid out in the file's order. The sequences are numbered from 0
without a gap (at most 64), the hills 1-29 (all 29: `course.py` reads 29),
a fade for each stage 1-4d and branch, 1-31 steps, its last the next
stage's colours. The stages' order is the places' (their scenery,
horizons, the atlas, the endings: drawn for index 0-14): reordering
`stages` moves a course onto another place's art.

A hill's pair `shape/horizon` must keep the horizon's rows in the engine's
range: horizon + the shape's top row (`v_shape_rows`, its record's byte 0)
- 12 is the rows `cv_bg_scroll` hides, 0-2 (below 0 the native shows all
of the horizon; past 2 untested): so each shape has three horizons,
`12 - top`, `13 - top`, `14 - top` (shape 0: 4-6, 15: 8-10).

**The profiles** (`profiles.txt`) are data: they are not text that reads
as a bend (our own vocabulary's are: `pictures`, below, generated from the
drives' radii, the picture tied to the physics). A line a profile,
numbered from 0, its 80 values the road centre's displacement in pixels on
each line from the nearest (the first) to the horizon (the last), negative
left; `v*n` is v n times. At most 204 profiles (bank 5: 80 x p).

### Our own vocabulary (cross/)

A set may say what its pictures and colours are instead of holding the
tables (`coursevocab.py`, read by `coursec.py`; a set may keep the data
form, as `coursec.py decompile` writes it, and compiles byte for byte):

```
pictures                            # the bends' pictures, generated (instead of profiles and sequences)
  classes    hairpin 43 46  tight 51 56  sweep 64 255   # radius classes: drawn at 43 for radii up to 46, ...
  gain       69                     # a whole bend of radius 60: 69 pixels off at the horizon
  radius     1                      # the picture as (60 / R)^1
  projection 1                      # the offset at distance d ahead as (d - d0)^2 / d^(2 - 1)
  steps      9                      # profiles a change, one each 2 units (or a race loop)
  from       18 to 0                # the change's distance ahead at the first profile, at the last
  ramp       0                      # the curvature changes over this many units (a clothoid; 0 at once)
  lead       18                     # a bend's picture starts 18 units before its drive
```

`projection P camera C` puts the eye C units behind the car: the offset
over (d + C)^(2 - P) (the depth table's near lines are a perspective from
about 2.8 units behind the car: `projection 1 camera 2.8` moves the road
under the car 2-3 pixels in a bend, 5-8 without its camera; cross/ has
none).

and in a stage's bends, a drive with its picture:

```
   304 bend L 57                    # drive L 57 from 304; its picture from 286 (the lead)
   534 bend straight
```

The picture of a `bend` line is the change from the drive before it: an
entry (straight into a bend: the class's name, `tight`), an exit
(`tight-out`), an S (`tight~hairpin`: from a tight bend into a hairpin the
other way) or a same-way change (`tight>hairpin`); none when the way and
the class stay (no `see` record). The compiler makes the sequences the
stages use (and those `see` lines name: `see L hairpin~tight` by hand), each
`steps` profiles: the road's curvature ahead, the old bend's to the change
and the new one's beyond (over the ramp), integrated twice into the
road's offset X(d) at each distance d ahead, projected as gain' X(d)
d^(projection - 2) (projection 1: the offset of a perspective whose
depth is d) on shape 0's lines, a line's d by its depth table (an object
drawn on that line is d ahead: 20 (48 - n) / 48 units at depth n), a
byte a line and a half from the horizon (the scroll table's step $80);
the change from `from` ahead at the first profile to `to` at the last.
Profiles the same are shared; the sequences are laid out entries, exits,
S's, same-way, by class. A class is drawn at its radius, whatever the
radius in its range: the vocabulary's room (bank 5's sequences' table,
268 bytes: each sequence 2 + steps + 1 bytes) binds before the
profiles' (16,116 bytes, 80 a profile, with the fades), and the S's go
as the classes squared: 3 classes and 9 steps take 240 bytes, 4 classes
and 5 steps 224, 2 classes and 12 steps 150.

**Verified against the engine**: a bend's picture enters at the horizon
when its drive is `lead` ahead and is whole when the car reaches it at 2
units a step (at top speed a step a race loop, 2.86 units: the picture lags
the drive); the objects (a sign at the bend's start) stand on the line
where the picture's bend begins (both by the depth table).

**The lead.** A picture is in step with its drive when `lead` is `from`'s
first distance (the picture starts `lead` before the drive, its first
profile shows the change `from` ahead: the change reaches the car as the
drive does; check warns when they differ) and only if nothing holds it: a
list's next record waits for the sequence before to end (`steps` + 1
steps, at 2 units a step as written: C's 26 units). So check warns of a
bend whose picture starts before the drive of the bend before it (drawn as
if the car were in that bend already: `304 bend L 57`, `308 bend R 51`) or
is held back by the sequence before it, as written (`304 bend L 57`, `325
bend R 51`: from 307 to 312). A warning, not an error: the engine takes
it, the picture only runs behind its drive. At top speed every sequence
takes `steps` + 1 race loops (2.86 units each) and a close chain's
pictures queue (C's zig-zags, 31 units apart): not warned of. The fork
section's drives are `bend` lines too, their pictures 18 before (142, 247,
344), but for the split's: in the split, to 63 where the branch is the
player's side, the native shows both roads, the picture one way and the
other, so that picture is the fork's own, shown early for the choice, not
a bend's: a `see` at 16 (`16 see L open`, `64 drive L 62`: the roads apart
from ~30, ~1.1 s before the choice at top speed; at 45, a lead before its
drive, ~0.4 s). The lead's rules are the `bend` lines', so the split, a
`see`, is outside them, and trips neither warning as written: the exit
after it has no bend line before it, and its sequence has ended by 42,
long before the exit's 142.

A stage's colours as the CPC's inks:

```
inks     sky-blue pastel-yellow white blue bright-white blue   # sky, ground, road lit, dark, marks lit, dark
```

by name (black, blue, bright-blue, red, magenta, mauve, bright-red,
purple, bright-magenta, green, cyan, sky-blue, yellow, white (the grey),
pastel-blue, orange, pink, pastel-magenta, bright-green, sea-green,
bright-cyan, lime, pastel-green, pastel-cyan, bright-yellow, pastel-yellow,
bright-white) or firmware number (0-26). The compiler writes the colour
byte nearest each (tools/road/tables.py stage_inks's six kept where it
keeps one: sky-blue $38, white $2A, cyan $29, bright-white $3F,
pastel-yellow $2F, mauve $31), and `check` proves that the native's
conversion (stage_inks on the compiled image, core.asm's stage_ink_table)
turns each stage's and each generated fade step's sky and road back into
those inks: all 27 do, as skies too. Stage 1's road and marks in the race
are `cd_race_on`'s literals, written from its colours; its sky bank 10's;
each later stage's are its fade's last step (check makes it the stage's
colours). What the native shows of the six: the sky (pen 0), the road lit
and dark (pens 1-6), the lit marks white or not at all (white unless they
are the lit road's colour: write bright-white or the lit road's ink; check
refuses another). The ground and the dark marks are not shown: the
native's ground is pen 8, pastel yellow, the sprites' sand, on every
stage. A sky an ink its horizon is drawn with (skyline.py's pens 7-15:
bright-white, pastel-yellow, black, white, bright-cyan, orange,
bright-red, pink, bright-green, each place its own few) is warned of: that
part of the horizon goes into the sky (2b's and 4c's orange skies have no
orange in their horizons), and the haze's checkers (a pen and the sky in
turn) are drawn with whatever the sky is.

The fades generated:

```
fades
  fade 1 L 6                        # 6 steps from 1's inks to 2a's (its destination by the pyramid)
```

each colour from its ink to the next stage's, a channel a level at a time
toward it (the CPC's three levels a channel: 2 steps at most a channel, 6
at most a colour; a fade of more steps holds some), the path the nearest
to the straight blend (CIELAB) and a sky's off the sprites' inks where it
can; the lit marks the first stage's until half way; the last step the
next stage's own. A step every 8 band phases (~0.27 s at 15 race loops a
second), 1-31 steps (1: the next stage's colours at once).

The hills keep their form (shape/horizon pairs); `N name = other from K`
shares the other's pairs from its K-th on (a half that ends as its whole
does: `crest1-out = crest1 from 4`), as `= other` shares them all.

`vocab.py` writes a set with our vocabulary on another set's layouts
(coursegen.py on design_b.py's, for cross/: every drive, hill, object, sign
and time as they are; each `see` 18 before its drive becomes the drive's
`bend` line). It holds the game's (smooth, swells with a view, a day's
journey).

## The road

A set names its road (`road road.txt` in set.course): the 22 shapes the
hill pairs choose among, as text, compiled by `tools/native/roadc.py`
(cross/'s `road.txt` is ours: vocab.py writes it, made by `roadvocab.py`,
"Our own road" below). One `road` line (twice is refused; a set without
one is refused by roadc.py, setimage.py and coursec.py). It compiles into
the set's image (`roadc.py REGIONS`: the shape records shape_recs, the
widenings shape_delta, the depth tables in bank 2 at `$B680`, the off-road
classes st_sand, 2,494 bytes; coursec.py puts them with the courses into
the set's image) and into road.bin, the native's pictures of the shapes
(make's `build/road/road.bin`: `roadc.py bin`, through
`tools/road/build.py`'s encoder, the layout road.asm reads; the text is
road.bin's only source). The bends' pictures (our own vocabulary's) are
drawn on the road's shape 0: its depths' lines, and the profile's lines as
the scroll table lays it, from `192 - L` at `96 / L` bytes a line
(`roadc.shape0`; `coursevocab.shape0` the same from an image). The logic
takes it from the image (where an object is drawn and how wide, the
scroll, the masks, the horizon's rows, the car's pitch, the traffic's
collision, the off-road classes), the native's road picture and the tests'
(n1_test, arch_test: cpcref.py) from road.bin.

```
road true-land

offroad  108 148              # st_sand, shapes 0-18: the player's |x| (pixels at line 191) under
                              # 108 on the road, under 148 the shoulder, else off it

shape 0 flat                  # its number (0-21, in order) and a name
  rows     8                  # n: the road on lines 192 - 8n to 191 (4-12)
  scroll   64                 # L: the camera's offset spread over the L lines up from 191,
                              # and the curve's profile at 96 / L bytes a line (even, 48-96,
                              # at least 8n)
  pitch    1                  # the car's nose: 0 up, 1 level, 2 down (its frame)
  delta    0                  # the widening (v_shape_delta: cross/'s six lanes' 19, 38, 57)
  depth  0: 128/1 128/2 128/3*2 128/4 128/5 128/6*2 130/7 130/8
  ...                         # per depth 0 (20 units ahead) to 47 (the car's): LINE/SCALE, - hidden
  lines                       # the pairs of lines from the top
    128      sand*126 edge4*2                 # runs over the left half (mirrored), or all 256
    130      sand*122 edge4*1 road4*3 mark4*1 road4*1
    ...
shape 1 rise-a
  ...
    104      = 0:128                          # shape 0's from its line 128 on
  ...
shape 5 rise-e
  ...
    176-190  = 0                              # shape 0's lines at the same places
shape 19 wide-a
  ...
  offroad  123 163            # the six lanes' (19-21) own classes
  lines ...
  other                       # and their other rows: the road beyond the 256 pixels
    128-184  sand*128         # the pairs 128 to 184 each this line
    ...
```

**A shape's record** (`$C192-$C1A1`, the logic's RAM) is its rows, scroll
and pitch with what follows from them: the line interrupt `191 - 8n`
(v_shape_line_irq), the scroll table's first entry `$CB00 + 2 (191 - L) &
$FF` (v_shape_scroll: a page by `2 (y - 1)`), the masks' first row the
same at `192 - 8n` (v_shape_masks), 0 0 (v_shape_nametable), the scroll's
step `65536 / L` (v_shape_slope), the profile's `256 (96 / L - 1)`
(v_shape_profile_step, at most `$FF`); 0 0 at $C195. roadc.py decompile
refuses a record that isn't so.

**A depth** is where an object `20 (48 - n) / 48` units ahead is drawn:
its line, and its scale (screen x `128 + the scroll + x scale / 256`;
the byte `127 - scale`); `-` behind a crest (the byte's line 0: pr_car4
skips lines 0 and 1), `*K` K times. Depth 47 is the car's: line 191,
scale 151 on shapes 0-18 (the traffic's collision, tc_touch).

**A line** is the first of a pair (the native draws each pair from its
first line): runs `PEN*WIDTH` over its left half, mirrored (the widths sum
to 128), or over the whole line (256). The pens: `sand`, `roadK` (the road
of band class K, 1-6: lit or dark as the bands turn), `markK` (a lane's
mark: white while K is lit, else the road), `edgeK` (an edge's mark: red
while lit). `Y-Y2 runs` the pairs Y to Y2 each that line; `Y-Y2 = S` shape
S's lines at the same places (S a number or a name, written before it, or
the shape itself before Y); `= S:Y0` S's from its line Y0 on. decompile
writes each pair's runs or the longest such stretch of a shape before it
(the same places first); the compiler takes a line by its pens however it
is written (road.bin's descriptors are shared by content).

**The engine's frame.** 22 shapes, 19-21 the six lanes (the engine's `cp
#13`: their other rows, the masks show them; their own off-road classes);
the hills' horizons against the rows (coursec.py check: horizon + rows -
12 in 0-2). The renderer's lines (build.py's encoder): on shapes 0-18
each line symmetric, sand at both ends, one band class, its marks lit or
not the same three runs; at most 7 marks a line, each at most 15 pixels
with road on both sides, the first run no mark; the edges the outer
marks; a six-lane shape's line keyed apart from another's at its place.
road.bin at most 5,376 bytes, each shape expanded (runs and marks lists)
at most 1,632.

**check** (`roadc.py check`): errors, the engine's limits (a range above,
a field missing or twice, a line not 4n pairs, a reference to a line not
written, other rows or classes on a shape not six-lane's; depth 47 not the
car's, line and scale; a scroll of fewer lines than the rows' 8n: the
scroll table writes its L lines from `192 - L`, the road's lines above
keep a stale scroll that course_out and the masks read; the encoder's rules and room, refused at the shape's `lines` or `other`);
warnings, the road's own consistency (road.bin is the road picture's only
reference: the road checks itself), each a warning a shape with its worst
depth:

- a depth on a line outside its shape; a nearer depth's line or scale
  less than the one before's;
- *the lanes*: a depth's scale off its line's half width / 0.85 by more
  than 6 or 10% (objects off their lanes);
- *the sprites*: a depth's scale off the perspective's at its distance by
  more than 6 or 10%, on every shape (the lateral scale is the distance's,
  not the line's: a hill moves the line, not the scale). The logic sizes
  the objects by depth (tc_pics: one of 9 frames), drawn for a flat road
  whose scale by distance d = 20 (48 - n) / 48 units is
  `926.8 / (d + 4.5) - 37.2` (`PERSPECTIVE`); the six lanes' times their
  car's scale / 151 (their widening). The formula, not tc_pics itself:
  tc_pics is a frame number a depth, its sizes the sprites' art, both
  drawn for that scale, and the formula needs neither the image nor the
  art;
- *the bands*: a depth on a line of its own whose band class isn't the
  car's one more a depth (2.4 phases a unit, 20 / 48 units a depth: one
  class) or the one after;
- *the scroll*: the depths' worst stray, the scroll's spread over its L
  lines up from 191 against the depth's scale, with the camera 111 pixels
  off, more than 8 pixels worse than with the best even L of at least 8n
  (a shape's bend no L straightens is its own; a poor L is a choice).

`coursec.py check` takes the road's errors (setimage.py refuses the set,
make with it), not its warnings (cross/'s 0: its summary counts them,
`roadc.py check` lists them).

### Our own road (cross/)

cross/'s road is generated (`tools/native/roadvocab.py` on vocab.py's
`ROAD`: *true land*; coursegen.py writes it with the set, `roadvocab.py
text OUT` alone). The flat road's widths are fixed pair for pair (half
width `2 (y - 127)`: the gate, the arches and the start's art stand on
it; the edges at the border and the bands by distance), its far end on
line 128, the car's depth 47 on 191 at scale 151, the eye one eye height
over the road under the car, its level (the horizon) on line `127 - 0.425
B`, about 111.6 (the car's pitch frame shows the slope). The lateral scale
is the distance's, `s(d) = 921.1 / (d + 4.5) - 36.34` (through 151 at the
car; fitted to the flat road the sprites' sizes by depth were drawn for,
within 3.2 of `PERSPECTIVE`), on every shape (a hill moves an object's
line, not its size); heights by the true perspective (`0.425 A z / (d +
4.5)` lines for z eye heights). The road is hidden where a nearer part of
it is higher on the screen and seen again where it rises above it (a
sample about a 26th of a line). The cross-section: three lanes,
separators 3.5% of the half width, red edges 7% at the road's border; the
bands a class every 1/2.4 units from the car's (a line spanning more than
half a band the class of the depth on it).

The six lanes (19-21, the hills `widen` and `narrow`; no stage of ours
drives them, the engine has them: `ROAD['six']`) are the flat road with
its lateral scale widened, the depths' with it, as the engine widens it
(the objects and the traffic, whose x is random in -160..158, tc3_start,
are drawn at their x times each depth's scale: spread over the wider
road; depth 47's scale is the traffic's collision's): in three even steps
to 4/3 the flat road's (`wide-a` 10/9, `wide-b` 11/9: our three lanes,
wider; `six-lanes` 4/3: each lane split in two, six lanes 2/3 as wide as
the flat road's, 57 pixels at the car), the cross-section's edges and
separators as fractions of the wider half width (a separator where its
lane is at least 4 pixels wide, the middle one of an even count on the
centre); the depths the law's at the widened scale on lines as wide (the
car's scale 168, 185, 201); the road past the window's 256 pixels (from
line 186, 180, 176) in their other rows, where the masks show the road
beyond: a column c under 128 the line's x `256 + c`, from 128 its x `c -
256`. `delta` carries the car in an outer lane (the engine moves |x| of
48 or more by the change) to the six lanes' outer lane's centre at the
car's line, from the flat road's outer lane's, in three even steps: 19,
38, 57. The engine's limits all hold (the encoder's: the lines keyed
apart, at most 7 marks, `six-lanes` expanded 1,480 of 1,632 bytes; the
lines that start with an edge in the window painted in full). No flow of
cross/'s drives them, so `make native-test` plays them on a trace of its
own (`tools/native/six_trace.py`, `six_lanes_ref.bin`, from the
reference's recording of the goal flow, 126 records): a race's first flat
stretch through shapes 19-21 as `widen` and `narrow` play them, the camera
swung to -190 and +190 (the masks taken again as rm_build takes them), so
the other rows come into the window on both sides (13,596 of their pixels
road on cross/'s set, at least 2,000 asked; with the other rows blanked
n1_test finds 333 lines wrong), n1_test 0 wrong, whatever the set.

The off-road classes (`offroad`, st_sand: st_sand_class's class 0 on the
road, 1 the shoulder (the rumble, the car shaken, the drag four times the
road's), 2 off it (the throttle cut too)) by a rule: the car (40 pixels,
`ROAD['car']` its half, 20) wholly on the road while |x| < b, touching it
while |x| < c, b and c the law's half width at the car's line, 191 (depth
47's scale x 0.85: 128.35 on shapes 0-18; the pair drawn there from line
190 is 2-3 pixels narrower, 126, so the car wholly on the road may
overhang its drawn edge by that), less and more the car's half width: 108
and 148 on shapes 0-18, 123 163, 137 177, 151 191 on the six lanes (c
within the x's 200, st_edges). The racing bot keeps |x| under 96 but where
it steers round the traffic ("The times").

The terrains (`ROAD['terrains']`) are grades at knots (eye heights a
unit), eased between them by a half cosine (vertical curves): three
crests, a climb steepening (0.035 to 0.065-0.09) and a quick drop over the
top (-0.12), the road seen again far below; three dips, a drop into a
hollow and a long, gentle climb out (dip1 -0.06 then 0.03, dip2 -0.08 then
0.035, dip3 -0.09 then 0.035 over 28 units: the far side a broad climb,
not a narrow spire, the valley still seen); two held climbs (rise2 0.075,
rise3 0.09) and the held descent (-0.075, eased in over 9 units: E's
first pair the road dropping away). The layouts' rise1 (no stage of ours
climbs it) is E's held descent, the switchbacks down to the lake:
`descent`, `descent-in` (held) and `descent-out` (vocab.py renames the
layouts' `rise1-up`, `rise1-down`).

The shapes 1-18 are snapshots: the view from a place on a terrain
(`ROAD['snapshots']`: name, terrain, place, what it shows; `roadvocab.py
choose` prints the 18 places, of a half-unit grid and where a top crosses
a row's line, whose pictures are nearest the drives' steps, greedy then
swaps), each its rows (the road's top on its first line, cut by at most a
line at an edge, 4 at a narrow tip), its scroll lines (the even `L >= 8n`
whose spread fits the depths' scales within 4 pixels of the best, then the
near road's), its pitch (the slope at the car, past 0.03 eye heights a
unit), its depths (below). The hills are drives through their terrains
(`ROAD['drives']`: each slot's terrain and kind, a held hill's `hold`
where its first half ends): a pair every 9 units (`step`), its view at the
middle, each step the snapshot nearest its picture or the one before held
where the change isn't worth its redraws (5 pixels of picture a line pair:
a Viterbi over the drive, a whole hill ending on the flat road); a stage
plays a hill at its rate, 2 (rate + 1) units a pair (8, 10, 12 at rates
3-5), so its terrain's lengths are stretched by that over 9, its pictures
the same (terrains per rate would need sequences per rate: the 29 slots
are full). The hills use 16 of the 18 (rise-e and fall-f none: `choose`
weighs the picture alone, the Viterbi the redraws and the end on the flat
road too). Their horizons are the panorama on the road's top (no rows of
it hidden; at the horizon's place, ~111.6, a climb whose top is above it
would hide the panorama, sky over the crest, for the climb's seconds).
Shape 0's depth table is the law's too, the scales within 3.

To change the road: edit `ROAD` (a terrain's knots, `step`, `hold`, the
law), run `roadvocab.py choose` (put its 18 places in `snapshots`, a place
whose top is a row's line kept on its row's side, named by kind and
described), then `coursegen.py` (cross/'s road.txt and set.course's hills
with the set) and `roadc.py check`, `coursec.py check`; `course_test.py`
and `road_test.py` check it and pin it (`CROSS_IMG`, `CROSS_ROAD`).

The depths: each at the law's scale for its distance, on a line near where
the geometry draws it whose pair's road is drawn that wide (its scale the
line's half width / 0.85 within check's 6 or 10%: traffic in its lane, a
sign beside the road) and whose band is the distance's or the next. A
depth is hidden where its road is: behind a crest (the geometry's
occlusion), above the top's cut (more than 4 lines above the shape's first
line), or drawn on no line at its width (seen edge-on: at a brow the drop
beyond it falls in a pair or two the native draws at another distance's
width, from the pair's first line; on a climb's plateau at eye height the
far road lies along the horizon's line). So rise-c hides depths 0-7 (its
plateau), beyond-a 36-37 (besides its crest's 6-35), fall-d 20-28 (a
hollow's brow): an object there unseen for those depths. Each brow is one
hidden run (road_test.py: no run seen between two hidden ones all on one
line; beyond-a's 2-5, the road seen again far below, stands on two
lines). `roadc.py check` on it: 0 errors, 0 warnings.

`tools/native/road_test.py` (in `make native-test`): cross/'s road
compiled onto a blank buffer writes its regions (pinned,
`CROSS_REGIONS`) and nothing else, its road.bin `CROSS_ROAD`; decompile
and the compiler each other's inverse (cross/'s, and a road with a
whole-width line); road_load's room cross/'s per shape (`CROSS_ROOM`);
shape 0 for the pictures, from the text and from the buffer, the scroll
table's as the logic reads it (v_shape_scroll's line,
v_shape_profile_step's step), with its scroll moved too; check's errors
and warnings none; COURSES's road no errors; our road against its design
(cross/: the generator's views): no depth hidden where its geometry shows
its road on a line drawn as wide (`SEEN_HIDDEN`, none) and none shown
behind a crest, every line of shapes 0-18 drawn from road the geometry
shows at the law's width there, the car's line band class 1, shape 0's
road the fixed widths pair for pair, each pitch the slope's sign; the six
lanes as written the flat road widened (each line with its other row one
road of the widened law's width, symmetric, its edges at its border; every
depth at the widened scale on a line as wide, the car's too; the deltas
the even steps; rows 8, scroll 64, pitch 1, and shape 0's widths fixed in
the test); the cross-section on every line of every shape (the edges
`edge` x the half width wide at the road's border, all of it to 2; the
separators where a lane is at least 4 pixels wide, `sep` x the half width
wide, the centre's twice its half's, each centred within a pixel of its
lanes' border, none where they are narrower: 3 lanes, 6 on `six-lanes`);
the off-road classes the rule's (the generator's mutants of the six lanes,
their markings, fields and the classes caught, 28 of 28; its two
parameters, the scale and the car, changes of the design that
`CROSS_ROAD` and course_test.py's `CROSS_IMG` pin); the hills' horizons
their shapes' tops (no panorama row hidden), the wholes ending on the flat
road, the halves the whole's (the generator's mutants caught but a uniform
change to the occlusion's bookkeeping, which `CROSS_ROAD` pins); 46 edits
to cross/'s road each refused (31), warned of (14, each the edit's; each
part of each consistency threshold pinned by one: a road's width off by
6.29 where the floor 6 binds and by 10.4% where the 10% does, an object's
scale off by 6.03 and by 10.56%, a scroll 8.18 worse than its best, a band
two classes on: so each part loosened by a pixel or a point, or a band, is
caught; and each two-sided check on each side a road can pass it: a road
wider than its depth's scale as well as narrower, by 6.53 and by 10.06%,
an object drawn wide as well as narrow, a band a class back as well as two
on, a nearer depth smaller as well as higher, the car's depth's scale more
as well as less, a number under its range as well as past it: so the check
made one-sided is caught) or taken (1) for their reason, the encoder's
refusals at their shape's `lines` or `other`; the courses take the set's
road (setimage.py writes it and refuses it when its check does, as
coursec.py check, its rows too, the pictures its shape 0's depths and
scroll, a set naming its road twice refused by both, one naming none
refused, coursec.py's fallback to the image's shape 0 stubbed and counted); 42 mutants of
the compiler and check (roadc.py, build.py's encoder; the thresholds'
parts each a pixel or a point loose, and each two-sided check made
one-sided a side at a time, among them) each caught, by the pins, the
round trips or the cases.

## The room

| what | room | cross/'s |
|---|---|---|
| bank 3: every stage's lists, the fork's | 13,958 bytes | 10,752 |
| a stage's lists (base 1's stage area; each list to its terminator) | 1,536 | 831 (C) |
| the disc: the stages' blocks, whole sectors, none across a track | tracks 12-15, 36 sectors | 29 |
| base 1: stage 1's and the fork's pictures and drives (resident; from the build's core.sym: `FORK_PROFILES` to `SHAPE_RECS`, and `LOGIC_END` to &8000) | 1,697 (the build's; course_test.py's case 175) | 168 |
| bank 5: profiles and fades, below the sequences' table at `$BEF4` | 16,116 | 9,460 |
| bank 5: the sequences' table and sequences | 268 | 150 |
| the hill sequences (shape_seqs) | 399 | 290 |
| the road: road.bin (C4) | 5,376 bytes | 4,904 |
| the road: a shape expanded (road_buf) | 1,632 | 1,480 (six-lanes) |

C4 keeps the next stage's lists too (`LISTS_C4`, as big as the largest of
stages 2a-E: `gfx.py`, which asserts its room at build: 323 bytes free
today, so a stage's 1,536 binds first; check doesn't look at C4). Bank 3's
bytes the lists leave are no stage's (course.py reads each list to its
terminator).

## What check refuses, what it warns of

Errors: a list without its end, or a picture end before 1948; the last
drive not straight; a sequence, hill or graphic set that isn't; a radius
under 8; a way not 0-2; any event at 1948 or past; a time past 99 with
make's `TIME_PLUS` (stage 1's 0 with it), a colour past `$3F`; an object
type not a course's (7-10, 28, 29), a sign kind past 3; an arch outside a
zone, a zone not closed; the fork's sign on a goal; a layout past bank 3's
248 frames; a family not the stage's, or out while its tiles aren't in
(set 17 over them, or not loaded); the fork's sign out before set 17; a
picture sequence still running at 1948 on stages 1-4d at any speed, or in
the fork section at its gate (416); an object out when a set loads over its
tiles; six lanes at the fork; a hill's
horizon outside 0-2 hidden rows; a bend or hill at 0 on stage 1 (the start
line's picture is the countdown's, on the flat straight road); a fade
missing, twice, or not ending on its next stage's colours; a profile that
isn't, or past 204; the sequences or hills misnumbered; any room above.

Of our own vocabulary (errors): a `bend` whose picture would start before
0; pictures and profiles both, a pictures' line not understood, its
classes' limits not rising or a radius past 8-255; a `see` naming no
change of the classes; an ink not one of the 27; a stage's or a fade
step's sky or road the native would show in another ink; lit marks
neither bright-white nor the lit road's ink; a generated fade from a stage
without inks; a hill `from` past the other's pairs; a `bend` line in a
set without `pictures`; a stage's colours twice (`colours` and `inks`).
Warned of: a sky an ink its horizon is drawn with; `lead` not `from`'s
first distance; a bend's picture before the drive of the bend before it,
or held back by the sequence before it as written (the lead, above).

Warnings: a hill the fork cuts; a goal's last picture sequence still
running at 1948 at the worst (its `#FF` step: frozen on the goal's
approach); a sign kind out while another's are; an object written before
the one ahead of it; an object out more than 9 units late at top speed; a
scenery layout that is no family's first (a sign's layout as scenery:
shown with the sign's tiles); a picture jumping more than 12 pixels, a
picture bending against its drive over a quarter of it, an arch on a hill
over its 20 units, a radius under 39, a stage 1-4d without its fork's
sign, a curve or sign in the lap time's first 90 units, a record of the
fork section past its gate (never reached).
