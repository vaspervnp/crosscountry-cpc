# CROSS COUNTRY

A road racing game for the Amstrad CPC 6128 (128K, disc).

You drive a convertible across the country against the clock. The road
branches after every stage, so a game is a route of five stages out of
fifteen, and each of the five last stages ends in an ending of its own.
The car radio plays one of three songs of your choice. Each checkpoint
reached in time adds time to the clock.

An homage to the 1980s arcade road racers; it contains no code, graphics
or sound from any of them.

## Playing

The game is a single disc image, `build/crosscountry.dsk` (see Building).
It needs a CPC 6128, or an emulator set up as one. Insert the disc and type:

    RUN"CROSS

Controls (joystick 0, or the keyboard):

| | joystick | keyboard |
|---|---|---|
| steer | left / right | cursor left / right |
| change gear | up / down | cursor up / down |
| accelerate | fire | SPACE |
| brake | second fire | Z |
| pause | | P |

On the title screen, press a fire button (or SPACE or Z) to go to the
music select. There, left and right tune the radio to one of the three
songs, OPEN ROAD, SUNDAY DRIVE (the default) and DREAM MILES. A fire
button starts the race.

At each fork, keep left or right to choose the next stage. A good score
earns a place on the high score table at the end of the game.

## Building

Tools (the versions the game was built and tested with):

| tool | version | what for |
|---|---|---|
| GNU make | 4.x | the build |
| rasm | 3.2.5 | the Z80 assembler (`RASM`, default `rasm` on the PATH) |
| rasm's `decrunch/` directory | with rasm 3.2.5 | the ZX0 decoder the game links in (`DECRUNCH`, default `~/rasm/decrunch`) |
| iDSK | any recent | writes the disc image (`IDSK`, default `iDSK`) |
| Python 3 with Pillow | 3.14, Pillow 12.3 | the data tools (`PYTHON`, default `python3`) |
| gcc | 15.2 | the tests' emulator (`tools/cpcemu`, `tools/cpcdbg`) |
| floooh/chips | commit ca7d7dd | the tests' emulator's chips (`CHIPS_DIR`, below) |
| patch | any | applies `tools/cpcemu/chips_fdc_timing.patch` to chips |

Then:

    make

builds `build/crosscountry.dsk` in about 20 seconds (`make -j8`: about
10). Its md5 is that of `tests/reference/cross/crosscountry.dsk`, the
blessed build.

Some build options (see the top of the Makefile for all of them):

- `COURSES=dir` builds another course set (its format:
  `tools/native/courses/COURSES.md`).
- `SONG_81=file` ... `SONG_84=file` replace the songs, and `EFFECTS=file`
  the sound effects (`tools/native/music/COMPOSING.md`).
- `TIME_PLUS=n` gives each stage n seconds more (10 by default).

## Testing

    make -j8 native-test

runs every test against the reference in `tests/reference/cross`. It takes
between 70 and 110 minutes on 8 cores.

The tests run the game on a headless CPC emulator, `tools/cpcemu`: its
Python front end `cpc.py` and its C library `cpcheadless.c`, built on
chips (github.com/floooh/chips). make builds it into `build/cpcemu`
from two things outside the tree:

- a chips checkout at commit ca7d7dd, `CHIPS_DIR` (default
  `~/cpcemu/chips`). Its headers are copied into `build/cpcemu` and
  patched there with `tools/cpcemu/chips_fdc_timing.patch` (the floppy
  controller's timing); the checkout itself is not changed, and one
  already patched is taken as it is.
- the CPC 6128's firmware ROMs, `cpc6128_os.bin`, `cpc6128_basic.bin` and
  `cpc6128_amsdos.bin`, in `CPC_ROMS` (default `~/cpcemu/roms`). They are
  Amstrad's and are not included.

The tests' Python takes the emulator from `CPCEMU_DIR`, by default
`build/cpcemu`; `CPCEMU_DIR=dir` takes another directory holding a
`cpc.py`, its `libcpcheadless.so` and `roms/`. Building the game needs
none of this.

The tests replay recorded games (the attract mode, a time-up game, a game
to each of the five endings and more) on the emulator and compare them
with the reference, step by step, as well as the renderer, the game
logic and its interface, the courses, the sound and the disc's loading.
Each test prints what it checked; a failure says what differs from the
reference and exits non-zero, and make stops there.

A failure after a change you did not intend to make visible is a bug. If
the change is deliberate (new art, a retuned course, new music), check
the new build by eye and ear, then make it the reference:

    make native-bless REASON='what changed, and why'

and commit the new `tests/reference/cross` with the change.

## Making courses and music

- Courses: `tools/native/courses/COURSES.md` describes a course set, its
  stages, road and tuning, and how `coursegen.py` writes one.
- Music and sound effects: `tools/native/music/COMPOSING.md` describes the
  song format, the instruments and the sound driver.

## The tree

| path | what |
|---|---|
| `src/native` | the game: Z80 assembly |
| `tools/native` | the build's data tools and the tests |
| `tools/native/courses/cross` | the game's course set |
| `tools/native/music` | the songs and the sound effects |
| `tools/native/data` | the game logic's numbers and its interface (`iface.md`) |
| `art`, `tools/sprites` | the art (Aseprite files) and its converter |
| `tools/road` | the road's pictures and the player's car |
| `tools/cpcemu` | the tests' headless CPC emulator |
| `tools/cpcdbg` | the emulator's debugging hooks for the tests |
| `tools/release.py` | the release's file list and its export |
| `tests/reference/cross` | the blessed reference build and its recordings |

## Licence and credits

CROSS COUNTRY is by Vassilis Perantzakis.

- The code is under the MIT licence (`LICENSE`).
- The art (`art/`), the music and the sound effects (the `.song` and
  `.sfx` files and `instruments.inc` in `tools/native/music/`) and the
  course set (`tools/native/courses/cross/`) are under Creative Commons
  Attribution 4.0 International (`LICENSE-ASSETS`).
- The disc includes the ZX0 decoder by Einar Saukas and Urusergi
  (BSD-3-Clause). The tests' emulator is built on chips by Andre
  Weissflog, and its patch changes chips (zlib licence). Both licences
  are in `NOTICE`.
- The CPC firmware ROMs the tests' emulator needs are Amstrad's; they are
  not part of this project.

## History

CROSS COUNTRY was developed in a private repository; this is its release.
