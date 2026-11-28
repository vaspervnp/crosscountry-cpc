#!/usr/bin/env python3
"""The contracts of the logic that is ours as Python models, each run
against the build's own routine (the disc beside NB,
build/crosscountry.dsk: logic_diff.py's harness, a Game, native_side, its
result in the logic's view as logic_diff.py takes it) on logic_diff.py's
quick cases (the edges and the random ones; math_random every 61st state
and its reseed): the arithmetic's, what the model gives back to the
register (A, BC, DE, HL; the LFSR's state and HL too); the score's, the
clock's, the lap's time's, the bonus's and the ranking's (the digits,
tiles and goal's time), what each does to the pages (every byte of them
but the display's: the lap's banner's tiles in the ranking's page) and the
registers its contract gives back; the ranking's and the codes' own (the
score's place, the new entry, the codes' steps: rk_place, rk_new,
mus_code, the SLICES: the stretches of rk_start and mus_step they
describe), on sorted tables (ties among them) and every score's place,
every press on every step of both codes; the lights (cd_lights) and
flagman (cd_flagman: its fields as the game keeps them); the goal
(goal_step, the set it asks too), the endings' mover (en_mover) and
objects (types #1F-#35: their starts and steps, the fields as the game
keeps them and as another slot sets them in the same frame); the traffic
(its cars' starts and steps, the touch: the projection and the depth
lists they call, from a trampoline that sees the projection's return
from its caller off the screen), the collisions and the spawners; the
roadside objects (the signs, the grid's cars, the gates, the arches, the
time up's sign, the logo: the projection, the depth lists and the sprite
writer they call) and the gate's flags (the tiles, the display's, not
compared); the projection, depth lists and sprite output; the engine (the
physics' start, a step: every byte of the pages, on logic_diff.py's
engine cases); the steering and distance (a race step, the demo's drive
in it: every byte of the pages, the score's by score_add's model, on
logic_diff.py's cases); the car's objects (the car's and the smoke's
starts and steps, the bump, the spins, the crashes: the collisions by
col_check's model, the sprite writer and the depth lists they call); the
road's geometry, stages and colours, scroll table and row masks; the
object loop (each slot's step, in turn: the sprite table too) and a slot
cleared.  math.asm, score.asm, lap_shown, states.asm's, countdown.asm's,
goal.asm's, traffic.asm's, roadside.asm's, project.asm's,
sprite_out.asm's, engine.asm's, steer.asm's, carobj.asm's, geometry.asm's,
stage.asm's, scroll.asm's and objloop.asm's routines (ours) are the ones
they model; logic_diff.py and flow_diff.py hold the routines to the
reference.

The cases' images the reference's recordings (--rec, logic_diff.py's),
the tables the set's image (NB/set.img) with frozen.py's points and
object types and the set's physics' and traffic's numbers (--set:
physics.py's and traffic.py's places, of_set, cross/'s without them) at
their places (the models' ROM, ours_rom); the callees of the 17 models
that call another routine (the projections and pl_add: ram_call; the
sprite writer; an object's step by its type: ram_step) the reference's
routines (--ref, tests/reference/cross by default: a Game on its disc,
given the logic's RAM as logic_diff.py gives a case, its pages taken back
in the logic's view; an object's step by the native's own obj_types
table).  Compared: the pages, but the routine's own display
(logic_diff.py's Routine.display and DISPLAY: where the native leaves its
own by design, v_depth_table at a case's own depth table, the tile
stream's queue), the registers its skip names (the native's own, by
design) not compared, a pointer register at its native place, the set
asked the native's (Game.set), and a routine given another image by
design (logic_diff.py's Routine.ram_in: GAME OVER's y 27 lower) modelled
on that image (its poked bytes the native's again), but ob_loop game
over, whose callee, the reference's, is the native's already.  The
harness's own check too: a write outside the places compared, an extra
bank changed or the RAM configuration left other (Game.run's extra,
logic_diff.py's), a difference in every model's case; and the SLICES'
models held to the build's routines that do their stretches (rk_place,
rk_new, mus_code1 and mus_code2 behind their callers' `or a : call nz`;
run_slice), their cases logic_spec.py's own, the codes' table the
build's at its place in the models' ROM.  --callees=own (make
native-test-bare's): the callees the build's own routines (its disc),
the reference's recordings still the cases' images.

--mutants (native-test-bare's: its set cross/'s with `models random`):
after the cases, the random branch's mutant (tc_make's `and 6` after its
call of math_random, the random number's, made `and 4`: a model 1 or 3
alone, a number of 1-4 still) in the build's code, tc3_start's and
tc4_start's cases run again on it, which must tell it (exit 1 if they
don't; a build by speed, no random branch: refused).

Usage: logic_spec.py build/native --rec=DIR --set=DIR [--ref=DIR] [--callees=own] [--mutants]
                                          (native-test's; native-test-bare's with --callees=own --mutants)
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import logic_diff as ld  # noqa: E402
from course import PAGES, FLOW_PAGES, native  # noqa: E402
import reference  # noqa: E402
import traffic  # noqa: E402
import physics  # noqa: E402
import z80  # noqa: E402

M16 = 0xFFFF


def neg16(x):
    return -x & M16


def with_a(r, a):
    return a << 8 | (r['af'] & 0xFF)


def mul8(r):
    """math_mul8: HL = H x E, D 0."""
    out = dict(r)
    out['hl'], out['de'] = (r['hl'] >> 8) * (r['de'] & 0xFF), r['de'] & 0xFF
    return out


def mul16(r):
    """math_mul16: DE:HL = DE x BC."""
    p = r['de'] * r['bc']
    out = dict(r)
    out['de'], out['hl'] = p >> 16, p & M16
    return out


def smul(r, signed_de):
    """math_mul16_signed (signed DE) and math_mul16_by_signed: DE:HL = DE x BC (BC signed), BC its
    magnitude; A the product's top byte if negative, else 0 (math_mul16_signed) or B
    as given (math_mul16_by_signed)."""
    de, bc = r['de'], r['bc']
    s = (de >> 15 if signed_de else 0) ^ bc >> 15
    if signed_de and de >> 15:
        de = neg16(de)
    if bc >> 15:
        bc = neg16(bc)
    p = de * bc
    if s:
        p = -p & 0xFFFFFFFF
    out = dict(r)
    out['de'], out['hl'], out['bc'] = p >> 16, p & M16, bc
    out['af'] = with_a(r, p >> 24 if s else (0 if signed_de else r['bc'] >> 8))
    return out


def div8(r):
    """math_div8: HL = HL / E, A the remainder (E 0: HL #FFFF, A L as given)."""
    hl, e = r['hl'], r['de'] & 0xFF
    out = dict(r)
    out['hl'], a = (hl // e, hl % e) if e else (M16, hl & 0xFF)
    out['af'] = with_a(r, a)
    return out


def div16(r):
    """math_div16: HL:A:C / DE by 16 steps: HL:A:C shifted left (the
    last step's bit in), HL - DE - c kept where not negative (the step's
    bit 1), c the bit the shift took out of HL; DE the quotient (A:C
    shifted once more), HL the remainder, A = D, C = E."""
    rem, q, d = r['hl'], (r['af'] >> 8) << 8 | (r['bc'] & 0xFF), r['de']
    bit = 0
    for _ in range(16):
        v = rem << 17 | q << 1 | bit
        rem, q, c = v >> 16 & M16, v & M16, v >> 32 & 1
        t = rem - d - c
        rem, bit = (t, 1) if t >= 0 else (rem, 0)
    q = (q << 1 | bit) & M16
    out = dict(r)
    out['de'], out['hl'] = q, rem
    out['af'] = with_a(r, q >> 8)
    out['bc'] = (r['bc'] & 0xFF00) | (q & 0xFF)
    return out


def sdiv(r):
    """math_div16_signed: HL:A:C / DE, both signed: math_div16 on the magnitudes, the
    quotient's sign (D's and H's bit 7 apart) after; B the dividend's
    magnitude's third byte, C the quotient's low byte before its sign, A
    its high byte if negative, else 0."""
    b, c, hl, de = r['af'] >> 8, r['bc'] & 0xFF, r['hl'], r['de']
    s = 0
    if de >> 15:
        de, s = neg16(de), 1
    if hl >> 15:
        n = -(hl << 16 | b << 8 | c) & 0xFFFFFFFF
        hl, b, c = n >> 16, n >> 8 & 0xFF, n & 0xFF
        s ^= 1
    q = div16({'hl': hl, 'af': b << 8, 'bc': b << 8 | c, 'de': de})
    out = dict(r)
    out['hl'], out['de'], out['bc'] = q['hl'], q['de'], b << 8 | (q['de'] & 0xFF)
    if s:
        out['de'] = neg16(q['de'])
    out['af'] = with_a(r, out['de'] >> 8 if s else 0)
    return out


def lfsr(state, i):
    """math_random: the next state (the parity of bits 15, 13, 4 and 0 in at bit
    0; 0 never: #733C), A = R xor its low byte."""
    s = (state << 1 | (state >> 15 ^ state >> 13 ^ state >> 4 ^ state) & 1) & M16
    s = s or 0x733C
    return s, i ^ (s & 0xFF)


# --- the score, the clock, the lap's time, the bonus: (ram: the logic's
# $C000-$DFFF, changed in place; the registers given; R) -> the registers
# the contract gives back
def bcd_less(x):
    """One less in BCD, as the contracts say (sub 1 : daa; for any byte):
    -> (it, borrow)."""
    r, h, c = (x - 1) & 0xFF, (x & 0xF) == 0, x == 0
    fix = (0x06 if h or (r & 0xF) > 9 else 0) | (0x60 if c or r > 0x99 else 0)
    return (r - fix) & 0xFF, c


def bcd_add(x, y, c):
    """x + y + c in BCD, as the contracts say (adc : daa; for any bytes):
    -> (it, carry)."""
    r, h = x + y + c, (x & 0xF) + (y & 0xF) + c > 0xF
    fix = (0x06 if h or (r & 0xF) > 9 else 0) | (0x60 if r > 0xFF or (r & 0xFF) > 0x99 else 0)
    return (r + fix) & 0xFF, int(r > 0xFF or (r & 0xFF) > 0x99)


def at(ram, a, n=1):
    return ram[a - 0xC000:a - 0xC000 + n]


def put(ram, a, data):
    ram[a - 0xC000:a - 0xC000 + len(data)] = data


def score(ram, r, i, rom):
    """score_add: A the offset of a points entry's last byte past bank 2's
    $BEC0+#E0 (4 BCD bytes, high first): added to $DE21-$DE24 (BCD, the
    carry past the top lost), v_score_redraw #FF; not while v_hud_off isn't 0 (A it).
    A #FF, DE v_score_redraw, BC kept."""
    a = r['af'] >> 8
    if at(ram, 0xDE2B)[0]:
        return {'a': at(ram, 0xDE2B)[0], 'de': r['de'], 'bc': r['bc']}
    last = 0xBEC0 + 0xE3 + a
    assert last < 0xC000
    entry = rom[2 * 0x4000 + last - 3 - 0x8000:2 * 0x4000 + last + 1 - 0x8000]
    total, c = bytearray(4), 0
    for k in (3, 2, 1, 0):                  # (the lowest first)
        total[k], c = bcd_add(at(ram, 0xDE21 + k)[0], entry[k], c)
    put(ram, 0xDE21, total)
    put(ram, 0xDE20, b'\xFF')
    return {'a': 0xFF, 'de': 0xDE20, 'bc': r['bc']}


def clock(ram, r, i, rom):
    """clock_tick: stopped while v_goal; else v_lap_time (16 bits) one more, v_second_frames
    one less; past 0 (#80-#FF) 59, and v_time (BCD) one less with v_time_redraw
    #FF, or at 0 v_slots #18 if it is 0.  BC, DE kept."""
    keep = {'bc': r['bc'], 'de': r['de']}
    if at(ram, 0xC242)[0]:
        return keep
    put(ram, 0xDE03, ((int.from_bytes(at(ram, 0xDE03, 2), 'little') + 1) & 0xFFFF).to_bytes(2, 'little'))
    f = (at(ram, 0xDE02)[0] - 1) & 0xFF
    put(ram, 0xDE02, bytes([f if f < 0x80 else 59]))
    if f >= 0x80:
        left = at(ram, 0xDE01)[0]
        if left:
            put(ram, 0xDE00, bytes([0xFF, bcd_less(left)[0]]))
        elif not at(ram, 0xC300)[0]:
            put(ram, 0xC300, b'\x18')
    return keep


def lap(ram, r, i, rom):
    """lap_time: v_last_lap_time's frames (60 a second) as the digit tiles (#B2 + n):
    v_lap_minutes_tile the minutes, v_lap_sec_tens_tile and v_lap_sec_units_tile the seconds' tens and units, v_lap_tenths_tile
    the tenths (the frames left / 6), v_lap_hundredths_tile the hundredths (0 2 4 6 8 8 by
    the frames left over, + R's bit 0); v_lap_shown #40, v_sign_frame #48.  IX v_lap_minutes_tile, A
    #48, BC kept."""
    f = int.from_bytes(at(ram, 0xDE05, 2), 'little')
    m, f = divmod(f, 3600)
    sec, f = divmod(f, 60)
    tenth, over = divmod(f, 6)
    for a, v in ((0xDE11, m), (0xDE15, sec // 10), (0xDE17, sec % 10), (0xDE1B, tenth),
                 (0xDE1D, (0, 2, 4, 6, 8, 8)[over] + (i & 1))):
        put(ram, a, bytes([0xB2 + v]))
    put(ram, 0xDE1F, b'\x40')
    put(ram, 0xC204, b'\x48')
    return {'ix': 0xDE11, 'a': 0x48, 'bc': r['bc']}


def bonus(ram, r, i, rom):
    """bonus_step: v_bonus 1: 2 unless the frame's job is the race loop's (v_frame_job
    #12); 2: v_bonus_pause one less, or at 0 a tenth of the time left (v_bonus_tenths, 10
    to a second of v_bonus_seconds, BCD) gone, 1,000 points (score_add's #54), the tick
    (v_sound_cmd #8D) at an even tenth left, or none left 30 (v_bonus_pause) and 3; 3
    and past: v_bonus_pause one less, at 0 v_bonus 0."""
    st = at(ram, 0xC24E)[0]
    if st == 1 and at(ram, 0xC108)[0] != 0x12:
        put(ram, 0xC24E, b'\x02')
    elif st == 2 and at(ram, 0xC245)[0]:
        put(ram, 0xC245, bytes([at(ram, 0xC245)[0] - 1]))
    elif st == 2:
        sec, tenth = at(ram, 0xC243, 2)
        if not tenth and not sec:
            put(ram, 0xC245, bytes([30]))
            put(ram, 0xC24E, b'\x03')
            return {}
        if not tenth:
            sec, tenth = bcd_less(sec)[0], 10
        tenth = (tenth - 1) & 0xFF
        put(ram, 0xC243, bytes([sec, tenth]))
        if not tenth & 1:
            put(ram, 0xC000, b'\x8D')
        score(ram, dict(r, af=0x5400), i, rom)
    elif st > 2:
        w = (at(ram, 0xC245)[0] - 1) & 0xFF
        put(ram, 0xC245, bytes([w]))
        if not w:
            put(ram, 0xC24E, b'\x00')
    return {}


def lap_shown(ram, r, i, rom):
    """lap_shown: A v_lap_shown's: v_lap_shown one less while the sign's
    request is the lap's (v_sign_frame #48) and the car isn't crashing (v_bend),
    else 0."""
    v = ((r['af'] >> 8) - 1) & 0xFF
    put(ram, 0xDE1F, bytes([v if at(ram, 0xC204)[0] == 0x48 and not at(ram, 0xC1E1)[0] else 0]))
    return {}


def digits(ram, r, i, rom):
    """rk_digits: HL's 4 BCD bytes (high first) as the 7 digits
    from the first byte's low one, each its tile (+ 1), the zeros before
    the first other blank (0), then #01, at DE.  HL + 3, DE + 7, A #01."""
    src = at(ram, r['hl'], 4)
    out, seen = [], False
    for x in [src[0] & 0xF] + [n for b in src[1:] for n in (b >> 4, b & 0xF)]:
        seen = seen or x != 0
        out.append(x + 1 if seen else 0)
    put(ram, r['de'], bytes(out + [1]))
    return {'a': 1, 'hl': r['hl'] + 3, 'de': r['de'] + 7}


def tiles(ram, r, i, rom):
    """rk_put: B tiles from HL into the image at DE, each not 0
    with #01 after it, a 0 leaving both.  HL + B, DE + 2 B, A the last's
    #01 or 0."""
    b, a = r['bc'] >> 8, 0
    for k in range(b):
        t = at(ram, r['hl'] + k)[0]
        if t:
            put(ram, r['de'] + 2 * k, bytes([t, 1]))
        a = 1 if t else 0
    return {'a': a, 'hl': r['hl'] + b, 'de': r['de'] + 2 * b}


def goal_time(ram, r, i, rom):
    """rk_time: v_total_time's frames (60 a second) at IX as tiles (a
    digit + 1): the minutes, #28, the seconds' tens and units, #29, the
    tenths (the frames left / 6), the hundredths 1 3 5 7 9 9 by the frames
    left over + R's bit 0.  IX kept, A the last."""
    m, f = divmod(int.from_bytes(at(ram, 0xDE07, 2), 'little'), 3600)
    sec, f = divmod(f, 60)
    tenth, over = divmod(f, 6)
    last = (1, 3, 5, 7, 9, 9)[over] + (i & 1)
    put(ram, r['ix'], bytes([m + 1, 0x28, sec // 10 + 1, sec % 10 + 1, 0x29, tenth + 1, last]))
    return {'ix': r['ix'], 'a': last}


def lights(ram, r, i, rom):
    """cd_lights: v_lights's H (the frames to the next light) one
    less; at 0, 60 again and, under 4 lit (its L), one more lit, the first
    (L 0) with the race's song (v_sound_cmd #81 + v_music_choice & 3)."""
    lit, frames = at(ram, 0xC1F4, 2)
    frames = (frames - 1) & 0xFF
    if not frames:
        frames = 60
        if lit < 4:
            if not lit:
                put(ram, 0xC000, bytes([0x81 + (at(ram, 0xDE2D)[0] & 3)]))
            lit += 1
    put(ram, 0xC1F4, bytes([lit, frames]))
    return {}


FLAG_COUNTS = (2, 3, 2, 2, 3, 0xFF)     # (after the 5 waves: a pause's, the waves', ...)


def flagman(ram, r, i, rom):
    """cd_flagman: the flagman at IY, its fields as the game keeps
    them.  iy+18's bits 0-3 its parts in turn: the flag down (0 clear) up,
    picture 7, at the second light (v_lights's L 2 and past); up (1 clear)
    waving, picture 1, 5 waves (iy+26), at the green (L 4); waving (2
    clear: pictures 1-6, one each 6 frames) or a pause (2 set, 3 clear:
    pictures 8, 9, one each 8 frames): iy+27 one less, past 0 (bit 7) its
    frames less one again and the next picture, past the last its first
    and a count less; at 0 the next count (FLAG_COUNTS by iy+20, it one
    more): #FF done (picture #0A, bit 3), else the other part (bit 2
    turned, its first picture: 8 a pause's, 1 waving's); done (3 set):
    nothing."""
    s = r['iy']

    def get(k):
        return at(ram, s + k)[0]

    def set_(k, v):
        put(ram, s + k, bytes([v & 0xFF]))
    flags, lit = get(18), at(ram, 0xC1F4)[0]
    if not flags & 1:
        if lit >= 2:
            set_(18, flags | 1)
            set_(1, 7)
        return {}
    if not flags & 2:
        if lit == 4:
            set_(18, flags | 2)
            set_(26, 5)
            set_(1, 1)
        return {}
    if flags & 4 and flags & 8:
        return {}
    first, last, then, frames = (8, 9, 1, 8) if flags & 4 else (1, 6, 8, 6)
    set_(27, get(27) - 1)
    if not get(27) & 0x80:
        return {}
    set_(27, frames - 1)
    if get(1) < last:
        set_(1, get(1) + 1)
        return {}
    set_(1, first)
    set_(26, get(26) - 1)
    if get(26):
        return {}
    count = FLAG_COUNTS[get(20)]
    set_(20, get(20) + 1)
    set_(26, count)
    if count == 0xFF:
        set_(1, 0x0A)
        set_(18, flags | 8)
    else:
        set_(1, then)
        set_(18, flags ^ 4)
    return {}


def goal(ram, r, i, rom):
    """goal_step: by v_goal: 0 nothing; 1, the goal's set (#14), 2;
    2, when the sprites' stream is idle (v_stream_queue 0), v_bonus_seconds v_time and v_bonus_tenths
    v_second_frames / 6, v_bonus_pause 30, v_bonus 1, the stage's set (v_stage + #0B), 3; 3,
    when v_bonus is 0 and v_demo_glide 1, v_demo_brake #FF, 4; 4 and 5, the car's speed
    (v_speed) under 150 and then 100, one more; 6 and past (#FF too), under
    1: v_bg_scroll #FF, v_state #12.  'set': the set asked, if any."""
    part = at(ram, 0xC242)[0]
    if part == 1:
        put(ram, 0xC242, b'\x02')
        return {'set': 0x14}
    if part == 2:
        if at(ram, 0xC122)[0]:
            return {}
        put(ram, 0xC243, bytes([at(ram, 0xDE01)[0], at(ram, 0xDE02)[0] // 6]))
        put(ram, 0xC245, bytes([30]))
        put(ram, 0xC242, b'\x03')
        put(ram, 0xC24E, b'\x01')
        return {'set': (at(ram, 0xC1F6)[0] + 0x0B) & 0xFF}
    if part == 3:
        if not at(ram, 0xC24E)[0] and at(ram, 0xC24C)[0] == 1:
            put(ram, 0xC24A, b'\xFF')
            put(ram, 0xC242, b'\x04')
        return {}
    if part:
        speed = int.from_bytes(at(ram, 0xC14A, 2), 'little')
        if speed < {4: 150, 5: 100}.get(part, 1):
            if part < 6:
                put(ram, 0xC242, bytes([part + 1]))
            else:
                put(ram, 0xC1B1, b'\xFF')
                put(ram, 0xC102, b'\x12')
    return {}


class Slot:
    """An object's slot (IY) in the model's RAM: its fields by offset."""

    def __init__(self, ram, iy):
        self.ram, self.iy = ram, iy

    def __getitem__(self, k):
        return at(self.ram, self.iy + k)[0]

    def __setitem__(self, k, v):
        put(self.ram, self.iy + k, bytes([v & 0xFF]))

    def flag(self, b):
        return self[18] >> b & 1

    def on(self, b):
        self[18] |= 1 << b

    def tick(self, again):
        """+27 one less; past 0 (its bit 7) again, True."""
        self[27] -= 1
        if self[27] & 0x80:
            self[27] = again
            return True
        return False


def move(o, d):
    """en_mover, the mover: y (+2, +3: 8.8) + d; each 8 frames (+27 from 7)
    the picture +19's, or +19 + 1 when it is +19's."""
    y = (o[2] << 8 | o[3]) + d
    o[2], o[3] = y >> 8, y
    if o.tick(7):
        o[1] = o[19] + 1 if o[1] == o[19] else o[19]


def flip(o, b, c, n):
    """Each n + 1 frames (+27): the picture C if C is the one after it,
    else B; True then."""
    if o.tick(n):
        o[1] = c if (o[1] + 1) & 0xFF == c else b
        return True
    return False


def walk(o, b, c, n):
    """flip, and x (+4) one more at it; True at x #9F."""
    if flip(o, b, c, n):
        o[4] += 1
        return o[4] == 0x9F
    return False


def mover(ram, r, i, rom):
    move(Slot(ram, r['iy']), r['hl'])
    return {}


ENDING_STARTS = {'en_car_start': ((4, 0x9B), (2, 0x70), (1, 0xBD), (27, 0x7F)), 'en_a_folk_start': ((4, 0xA3), (2, 0x68)),
                 'en_a_blonde_start': ((4, 0x9F), (2, 0xA0), (1, 0xD1)), 'en_a_girl_start': ((4, 0x9F), (2, 0xFF), (1, 0xCD)),
                 'en_a_driver_start': ((4, 0x60), (2, 0x70), (1, 0xD0), (27, 0x0F)), 'en_b_smoke_start': ((4, 0x99), (2, 0x98), (1, 0xD6)),
                 'en_b_panels_start': ((1, 0),), 'en_c_driver_start': ((4, 0x9B), (2, 0x7D), (1, 0xCB)),
                 'en_c_farmer_start': ((4, 0x9B), (2, 0x04), (19, 0xDC)), 'en_de_driver_start': ((4, 0x9B), (2, 0x80), (26, 3)),
                 'en_de_girl_start': ((4, 0x9F), (2, 0xFF), (19, 0xE5))}
ENDING_STEP = {'en_a_folk_start': 'en_a_folk_step', 'en_a_blonde_start': 'en_a_blonde_step', 'en_c_driver_start': 'en_c_driver_step', 'en_c_farmer_start': 'en_c_farmer_step', 'en_de_driver_start': 'en_de_driver_step',
               'en_de_girl_start': 'en_de_girl_step'}       # (the starts whose step runs at once)


def ending_object(label):
    """An ending's object, the type's start or step at IY (its fields as
    the game keeps them): the slot's fields, the others' it sets, the
    timer (v_screen_timer)."""

    def model(ram, r, i, rom):
        o = Slot(ram, r['iy'])

        def var(a, v=None):
            if v is None:
                return at(ram, a)[0]
            put(ram, a, bytes([v & 0xFF]))

        def timer(n):
            put(ram, 0xC10E, n.to_bytes(2, 'little'))
        stage = var(0xC1F6)
        if label in ENDING_STARTS:
            if label == 'en_c_farmer_start' and var(0xC321) != 0xCB or label == 'en_de_girl_start' and var(0xC321) != 0xC9:
                return {}
            if label == 'en_de_girl_start':
                o[26] = 0x98 if stage == 0x0D else 0x70
            o[0] += 1
            for k, v in ENDING_STARTS[label]:
                o[k] = v
            if label in ENDING_STEP:
                steps[ENDING_STEP[label]](o, var, timer, stage)
            return {}
        steps[label](o, var, timer, stage)
        return {}
    return model


def car(o, var, timer, stage):                  # en_car_step, #20
    if o.flag(0):
        var(0xC332, 0)
        var(0xC33B, 0)
        var(0xC250, 0)
        var(0xC320, (0x2B, 0x2D, 0x32, 0x32)[stage - 0x0B])
    elif o.tick(0x1F):
        if o[1] == (0xC0 if stage == 0x0B else 0xC1):
            o.on(0)
        else:
            o[1] += 1
            if o[1] == 0xC1:
                var(0xC340, 0x31)


def a0(o, var, timer, stage):                   # en_a_folk_step, #22
    if o.flag(0):
        return
    if var(0xC341) == 0xCF:
        o[1] = 0xD5
        o.on(0)
    else:
        o[1] = 0xD3 if var(0xC364) >= 0x98 else 0xD4


def a1(o, var, timer, stage):                   # en_a_blonde_step, #24
    if o.flag(0):
        o[27] -= 1                      # (past 0 the picture, +27 as it is)
        if o[27] & 0x80:
            o[1] = 0xD2
    elif var(0xC341) == 0xCF:
        o[27] = 0x1E
        o.on(0)


def a2(o, var, timer, stage):                   # en_a_girl_step, #26
    if not o.flag(0):
        o[27] -= 1
        if not o[27]:
            o[27], o[19] = 7, 0xCD
            o.on(0)
    elif not o.flag(1):
        move(o, 0x0050)
        if o[2] == 0x50:
            o[1] = 0xCF
            o.on(1)


def a3(o, var, timer, stage):                   # en_a_driver_step, #28
    if o.flag(0):
        if o.tick(0x0F):
            o[18] &= ~1
        return
    speed = (o[14] << 8 | o[15]) + 0x10
    o[14], o[15] = speed >> 8, speed
    x = (o[4] << 8 | o[5]) + (speed & 0xFFFF)
    o[4], o[5] = x >> 8, x
    if o[4] >= 0x98:
        o[14], o[15] = 0xFD, 0
        o.on(0)
        if var(0xC301) == 0xD5:
            o[0] = 0
            timer(240)


def b0(o, var, timer, stage):                   # en_b_smoke_step, #2A
    if var(0xC320) != 0x20:
        o[0] = 0
    if o.tick(0x0F):
        o[1] = o[1] + 1 if o[1] < 0xD8 else 0xD6


def b1(o, var, timer, stage):                   # en_b_panels_step, #2C
    if o.tick(0x0F):
        o[1] += 1
        if o[1] == 4:
            o[0] = 0
            timer(240)


def c1(o, var, timer, stage):                   # en_c_driver_step, #2E
    if not o.flag(0):
        if var(0xC301) == 0xDE:
            o[1], o[27] = 0xCC, 0x1F
            o.on(0)
    elif not o.flag(1):
        if o.tick(0x1F) and var(0xC301) == 0xE0:
            o[1] = 0xDF
            o.on(1)
    else:
        if var(0xC301) == 0xDB:
            o[0] = 0
            timer(240)
        flip(o, 0xE1, 0xE2, 0x0F)


def c0(o, var, timer, stage):                   # en_c_farmer_step, #30
    if not o.flag(1):
        move(o, 0x0050)
        if o[2] == 0x6C:
            o[1] = 0xDE
            o.on(1)
    elif not o.flag(2):
        o[27] -= 1
        if o[27] & 0x80:
            if o[1] == 0xE0:
                o.on(2)
            else:
                o[27] = 0x1F
                if var(0xC321) == 0xCC:
                    o[1], o[19] = 0xE0, 0xE3
    elif not o.flag(3):
        move(o, 0xFFB0)
        if not o[2]:
            o[2], o[1], o[27] = 0x80, 0xDA, 0x0F
            o.on(3)
    elif o.tick(0x0F):
        if o[1] == 0xDA:
            o[1] = 0xDB
        else:
            o[1], o[0] = 0xDA, 0


def man(o, var, timer, stage):                  # en_cde_blonde_step, #31
    if not o.flag(0):
        o[4], o[2], o[19] = 0x99, 0x88, 0xC2
        o.on(0)
    if not o.flag(1):
        move(o, 0x0028)
        if o[2] == 0xA0:
            o[2], o[1] = 0xA8, 0xC4
            o.on(1)
        return
    if not o.flag(2):
        if walk(o, 0xC4, 0xC5, 0x0F):
            o[1] = 0xC6
            o.on(2)
        return
    if not o.flag(3):
        if stage != 0x0D or var(0xC301) != 0xE7:
            return
        o[1] = 0xEE
        o.on(3)
    if o.tick(0x1F) and o[1] != 0xF1:
        o[1] += 1


def de1(o, var, timer, stage):                  # en_de_driver_step, #33
    if not o.flag(0):
        if flip(o, 0xC9, 0xCA, 0x3F):
            o[26] -= 1
            if o[26] & 0x80:
                o.on(0)
    elif not o.flag(1):
        if walk(o, 0xC7, 0xC8, 0x0F):
            o[1] = 0xCB
            o.on(1)
    elif not o.flag(2):
        if var(0xC302) >= 0x60:
            o[1] = 0xCC
            o.on(2)
    elif not o.flag(3):
        if stage == 0x0D:
            if var(0xC302) < 0x80:
                return
            o[1] = 0xEB
        elif var(0xC301) == 0xE8:
            o[1] = 0xF2
        if var(0xC301) == 0xE8:
            o[27] = 0x1F
            o.on(3)
    elif stage == 0x0D:
        flip(o, 0xEC, 0xED, 0x0F)
    elif o.tick(0x1F):
        if o[1] == 0xF3:
            o[1] = 0xF4
            var(0xC300, 0)
        elif o[1] != 0xF4:
            o[1] += 1


def de0(o, var, timer, stage):                  # en_de_girl_step, #35
    if not o.flag(0):
        move(o, 0x0050)
        if o[2] == o[26]:
            o[1] = 0xE7
            o.on(0)
    elif not o.flag(1) and o.tick(0x14):
        o[1] += 1
        o.on(1)
        timer(300)


steps = {'en_car_step': car, 'en_a_folk_step': a0, 'en_a_blonde_step': a1, 'en_a_girl_step': a2, 'en_a_driver_step': a3, 'en_b_smoke_step': b0, 'en_b_panels_step': b1,
         'en_c_driver_step': c1, 'en_c_farmer_step': c0, 'en_cde_blonde_step': man, 'en_de_driver_step': de1, 'en_de_girl_step': de0}


# --- the traffic and the spawners (the routines they call, the projection
# pr_car3 and pr_car4 and the depth lists pl_add, run as the reference's:
# ref_call)
CALLEES = {}                            # (the reference's Game ('game'), the objects' handlers by
                                        # type ('types'); a dict, so that a copy of the module's names, a model
                                        # mutant's, still sees it)
TRAFFIC_PICS = (8,) * 19 + (7,) * 7 + (6,) * 6 + (5,) * 4 + (4, 4, 3, 3, 2, 2, 1, 1) + (0,) * 4   # (by depth)


def word_at(ram, a):
    return int.from_bytes(at(ram, a, 2), 'little')


def ram_call(ram, name, iy, i):
    """Another routine (logic_diff.py's, by its name), IY the slot: the
    reference's (ref_call), its pages' bytes into ram; -> whether it
    returned (the projection off the screen returns from its caller, not
    drawn)."""
    return ref_call(ram, name, iy, i)


CARS = {}


def cars(rom):
    """The traffic's and the crashes' numbers as the models' ROM has them
    (ours_rom: the set's at traffic.py's places; traffic.py of_rom reads
    them back), once a ROM."""
    key = bytes(rom[0x2BC0:0x2C70]) + bytes(rom[0x37F0:0x3810]) + bytes(rom[0x3898:0x38B0])
    if key not in CARS:
        CARS[key] = traffic.of_rom(rom)
    return CARS[key]


def traffic_new(flag, models, first, pic19):
    """tc3_start, tc4_start: the slot's bytes 1-31 0 (ob_slot_clear), its type one on, +1
    and +19 its pictures, its model's flag 0; by random numbers n (math_random)
    in turn: x (+6, +7) n + n/4 - 160, its speed (+29) #A8 + n & #3F, its
    model (v_slot3_model, v_slot4_model) of bank C's: by the course set's (traffic.py's
    models speed) the (3 - (the speed - #A8) / 16)-th, the slowest band
    the fourth; else (models random) by a third number, the (n/2 & 3)-th:
    its number 1-4 (k + 1)."""
    def model(ram, r, i, rom):
        o = Slot(ram, r['iy'])
        for k in range(1, 32):
            o[k] = 0
        o[0] += 1
        o[1], o[19] = first, pic19
        put(ram, flag, b'\x00')
        by_speed = cars(rom)['models'] == 'speed'
        state, n = word_at(ram, 0xC10C), []
        for _ in range(2 if by_speed else 3):
            state, a = lfsr(state, i)
            n.append(a)
        put(ram, 0xC10C, state.to_bytes(2, 'little'))
        x = (n[0] + n[0] // 4 - 160) & M16
        o[6], o[7] = x, x >> 8
        o[29] = 0xA8 + (n[1] & 0x3F)
        k = 3 - ((o[29] - 0xA8) >> 4) if by_speed else n[2] >> 1 & 3
        put(ram, models, (k + 1).to_bytes(2, 'little'))
        return {}
    return model


def touch(ram, r, i, rom):
    """tc_touch: the place on the screen, v_scroll_at_car + #80 less the middle bytes of
    x (+6, +7, signed) times (the depth table's byte #5F, signed, less
    #7F); where it is under #100, d = v_car_screen_x less it (16 bits): 0 to #23,
    x 4 less, -160 at least where it is negative with its low byte under
    #60; -#24 to -1 (#FFDC up), x 4 more, 160 at most where not negative
    with its low byte #A0 up."""
    o = Slot(ram, r['iy'])
    b = rom[2 * 0x4000 + word_at(ram, 0xC1B5) + 0x5F - 0x8000]
    x = o[6] | o[7] << 8
    p = ((b - 256 if b & 0x80 else b) - 0x7F) * (x - 0x10000 if x & 0x8000 else x)
    place = (word_at(ram, 0xCB7C) + 0x80 - (p >> 8)) & M16
    if place >= 0x100:
        return {}
    d = (word_at(ram, 0xC322) - place) & M16
    if d < 0x24:
        x = (x - 4) & M16
        if x & 0x8000 and (x & 0xFF) < 0x60:
            x = 0xFF60
    elif d >= 0xFFDC:
        x = (x + 4) & M16
        if not x & 0x8000 and (x & 0xFF) >= 0xA0:
            x = 0x00A0
    o[6], o[7] = x, x >> 8
    return {}


def traffic_step(projection, flag):
    """tc3_step, tc4_step: while v_objects_still is 0 its depth (+10 high, +11 low) + 4 x
    (v_speed less +29), 16 bits: from +10 0 to negative as it was (nothing
    more); a high byte #30 up gone (+0, +10 0) and, not negative, #50's
    points (score_add); else kept, and from #18 the touch.  Then the
    projection (off the screen, nothing more), +1 = +19 + the depth's
    picture, and with
    v_car_frame under #0A the depth lists (pl_add), else its flag 0."""
    def model(ram, r, i, rom):
        o = Slot(ram, r['iy'])
        if not at(ram, 0xC251)[0]:
            new = ((o[10] << 8 | o[11]) + 4 * (word_at(ram, 0xC14A) - o[29])) & M16
            h = new >> 8
            if o[10] == 0 and h & 0x80:
                return {}
            if h >= 0x30:
                o[0] = o[10] = 0
                if not h & 0x80:
                    score(ram, dict(r, af=0x50 << 8), i, rom)
                return {}
            o[10], o[11] = h, new
            if h >= 0x18:
                touch(ram, r, i, rom)
        if not ram_call(ram, projection, r['iy'], i):
            return {}                       # (off the screen: not drawn, the projection's)
        o[1] = o[19] + TRAFFIC_PICS[o[10]]
        if at(ram, 0xC321)[0] < 0x0A:
            ram_call(ram, 'pl_add', r['iy'], i)
        else:
            put(ram, flag, b'\x00')
        return {}
    return model


def collide(ram, r, i, rom):
    """col_check: slots 3-10 in turn, the first: type #1E at a depth #28-#2F
    with v_off_road not 0; another, a picture, a depth #2C-#2F, +3 0, its x the
    car's (IY's +2) less #1B to plus #1C, the car's #1C-#E3: A #FF, IX it;
    none: A 0, IX past slot 10."""
    cx = at(ram, r['iy'] + 2)[0]
    for k in range(8):
        o = Slot(ram, 0xC360 + 32 * k)
        if o[0] == 0x1E:
            if 0x28 <= o[10] <= 0x2F and at(ram, 0xC1EB)[0]:
                return {'a': 0xFF, 'ix': 0xC360 + 32 * k}
        elif o[0] and o[1] and 0x2C <= o[10] <= 0x2F and not o[3] and 0x1C <= cx <= 0xE3 and \
                cx - 0x1B <= o[2] <= cx + 0x1C:
            return {'a': 0xFF, 'ix': 0xC360 + 32 * k}
    return {'a': 0, 'ix': 0xC460}


def roadside(ram, r, i, rom):
    """spawn_roadside: the stage's lists' next entry (v_object_list, bank 3: its distance,
    its type, its +19) once v_distance is at it: the first of slots 5-10 with
    no type, its 32 bytes 0, its type and +19 the entry's, v_object_list 4 on, IY
    it; none free, nothing."""
    p = word_at(ram, 0xC202)
    e = rom[3 * 0x4000 + p - 0x8000:3 * 0x4000 + p - 0x8000 + 4]
    if word_at(ram, 0xC1A9) < (e[0] | e[1] << 8):
        return {}
    for k in range(6):
        o = Slot(ram, 0xC3A0 + 32 * k)
        if not o[0]:
            for j in range(32):
                o[j] = 0
            o[0], o[19] = e[2], e[3]
            put(ram, 0xC202, (p + 4).to_bytes(2, 'little'))
            return {'iy': 0xC3A0 + 32 * k}
    return {}


def spawner(ram, r, i, rom):
    """spawn_traffic: v_car_object 2, v_goal 0, v_speed not 0: v_spawn_wait one less; past 0 v_spawn_period,
    and by R's bit 0 (0: slot 3, 1: slot 4) the first: its type (#0F slot
    3, #11 slot 4) and +1 0 where it has none; else the other's where it
    has none and the first's depth (+10) isn't 0."""
    if at(ram, 0xC320)[0] != 2 or at(ram, 0xC242)[0] or not word_at(ram, 0xC14A):
        return {}
    count = (at(ram, 0xC219)[0] - 1) & 0xFF
    put(ram, 0xC219, bytes([count]))
    if not count & 0x80:
        return {}
    put(ram, 0xC219, at(ram, 0xC21A))
    first, other = (0xC360, 0xC380) if not i & 1 else (0xC380, 0xC360)
    kind = {0xC360: 0x0F, 0xC380: 0x11}
    if not at(ram, first)[0]:
        put(ram, first, bytes([kind[first], 0]))
    elif not at(ram, other)[0] and at(ram, first + 10)[0]:
        put(ram, other, bytes([kind[other], 0]))
    return {}


# --- the roadside objects, the gate's flags (the routines they call, the
# projection pr_roadside_left and pr_roadside_right, the depth lists pl_add
# and the sprite writer sat_out, run as the reference's: ram_call)
RO_PICS = (5,) * 15 + (4,) * 10 + (3,) * 7 + (2,) * 6 + (1,) * 5 + (0,) * 5     # (by depth: a sign's, a car's)
RO_GATE = (8,) * 12 + (7,) * 6 + (6,) * 6 + (5,) * 6 + (4,) * 6 + (3,) * 6 + (2,) * 3 + (1,) * 3
RO_ARCH = (9,) * 6 + (8,) * 6 + RO_GATE[12:]


def ro_move(ram, o):
    """The move: the depth (+10 high, +11 low) 6 x v_speed on, 16 bits; a
    high byte #30 up: gone (-> None), else kept (-> the high byte)."""
    new = ((o[10] << 8 | o[11]) + 6 * word_at(ram, 0xC14A)) & M16
    if new >> 8 >= 0x30:
        return None
    o[10], o[11] = new >> 8, new
    return new >> 8


def ro_clear(o):
    for k in range(1, 32):                  # (ob_slot_clear's)
        o[k] = 0


def ro_placed(ram, r, i, o, projection):
    """While v_objects_still is 0 moved (gone: +0 0, nothing more); its place (the
    projection: off the screen, nothing more), +1 = +19 + its depth's
    picture, the depth lists and its sprite (pl_add)."""
    if not at(ram, 0xC251)[0] and ro_move(ram, o) is None:
        o[0] = 0
        return {}
    if ram_call(ram, projection, r['iy'], i):
        o[1] = o[19] + RO_PICS[o[10]]
        ram_call(ram, 'pl_add', r['iy'], i)
    return {}


def ro_sign(projection, first):
    """ro_sign_left, ro_sign_right: time left (v_time not 0): at the first step (+18's bit
    7 clear) v_sign_frame its +19, +19 its first picture, bit 7 on; then placed
    (ro_placed)."""
    def model(ram, r, i, rom):
        o = Slot(ram, r['iy'])
        if not at(ram, 0xDE01)[0]:
            return {}
        if not o[18] & 0x80:
            put(ram, 0xC204, bytes([o[19]]))
            o[19], o[18] = first, o[18] | 0x80
        return ro_placed(ram, r, i, o, projection)
    return model


def ro_grid(projection):
    """ro_grid_left, ro_grid_right: placed (ro_placed)."""
    return lambda ram, r, i, rom: ro_placed(ram, r, i, Slot(ram, r['iy']), projection)


def fork_gate(ram, r, i, rom):
    """ro_gate_wait: the slot's bytes 1-31 0; v_distance #1A0 up, the type one on."""
    o = Slot(ram, r['iy'])
    ro_clear(o)
    if word_at(ram, 0xC1A9) >= 0x1A0:
        o[0] += 1
    return {}


def checkpoint(ram, r, i, rom):
    """ro_checkpoint: while v_objects_still is 0 moved: gone, +0 and v_gate_size 0; else v_gate_size its
    size by its depth."""
    o = Slot(ram, r['iy'])
    if at(ram, 0xC251)[0]:
        return {}
    h = ro_move(ram, o)
    if h is None:
        o[0] = 0
        put(ram, 0xC223, b'\x00')
    else:
        put(ram, 0xC223, bytes([RO_GATE[h]]))
    return {}


def arch_mark(ram, r, i, rom):
    """ro_arch_mark: +0 0; v_fork_steer 0: v_fork_steer and v_arches_on #FF; else v_arches_on 0, v_fork_steer 1."""
    Slot(ram, r['iy'])[0] = 0
    on = not at(ram, 0xC222)[0]
    put(ram, 0xC222, b'\xFF' if on else b'\x01')
    put(ram, 0xC247, b'\xFF' if on else b'\x00')
    return {}


def arch_new(ram, r, i, rom):
    """ro_arch_start: the slot's bytes 1-31 0, the type one on."""
    o = Slot(ram, r['iy'])
    ro_clear(o)
    o[0] += 1
    return {}


def arch(ram, r, i, rom):
    """ro_arch_step: while v_objects_still is 0 moved: gone, +0 0; else +1 its size by its
    depth."""
    o = Slot(ram, r['iy'])
    if at(ram, 0xC251)[0]:
        return {}
    h = ro_move(ram, o)
    if h is None:
        o[0] = 0
    else:
        o[1] = RO_ARCH[h]
    return {}


def time_up_new(ram, r, i, rom):
    """ro_timeup_start: v_goal or v_time not 0: +0 0; else the slot's bytes 1-31 0, the
    type one on, +1 #9A, +2 #60, +4 #50, v_sign_frame #50."""
    o = Slot(ram, r['iy'])
    if at(ram, 0xC242)[0] or at(ram, 0xDE01)[0]:
        o[0] = 0
        return {}
    ro_clear(o)
    o[0] += 1
    o[1], o[2], o[4] = 0x9A, 0x60, 0x50
    put(ram, 0xC204, b'\x50')
    return {}


def time_up(ram, r, i, rom):
    """ro_timeup_step: v_objects_still not 0: its sprite (sat_out); else v_goal or
    v_time not 0: +0 0; else v_state #0C and its sprite."""
    if not at(ram, 0xC251)[0]:
        if at(ram, 0xC242)[0] or at(ram, 0xDE01)[0]:
            Slot(ram, r['iy'])[0] = 0
            return {}
        put(ram, 0xC102, b'\x0C')
    ram_call(ram, 'sat_out', r['iy'], i)
    return {}


def logo_new(ram, r, i, rom):
    """ro_logo_start: the slot's bytes 1-31 0, the type one on, +1 #F7, +4 #54."""
    o = Slot(ram, r['iy'])
    ro_clear(o)
    o[0] += 1
    o[1], o[4] = 0xF7, 0x54
    return {}


def logo(ram, r, i, rom):
    """ro_logo_step: v_state 2: +1 #F7, +27 0; else +27 one less, past 0 (bit 7) #1F
    in state 3, else 7, and +1 one on (#F8 up: #F5); its sprite
    (sat_out)."""
    o = Slot(ram, r['iy'])
    state = at(ram, 0xC102)[0]
    if state == 2:
        o[1], o[27] = 0xF7, 0
        return {}
    o[27] -= 1
    if o[27] & 0x80:
        o[27] = 0x1F if state == 3 else 7
        p = (o[1] + 1) & 0xFF
        o[1] = 0xF5 if p >= 0xF8 else p
    ram_call(ram, 'sat_out', r['iy'], i)
    return {}


def gate_flags_arches(ram, r, i, rom):
    """ro_gate_or_arches: with no gate (v_gate_size 0) and the arches on (v_arches_on): for each of
    slots 5-10 an arch (#1E) of a size s not 0, v_objects_still + s #FF; then
    $C253-$C25A 0 (v_arch_size1 kept); the tiles the display's."""
    if not at(ram, 0xC223)[0] and at(ram, 0xC247)[0]:
        for k in range(6):
            o = Slot(ram, 0xC3A0 + 32 * k)
            if o[0] == 0x1E and o[1]:
                put(ram, (0xC251 + o[1]) & M16, b'\xFF')
        put(ram, 0xC253, bytes(8))
    return {}


def gate_flags_masks(ram, r, i, rom):
    """ro_masks_again: the gate (v_gate_size not 0), or the arches on (v_arches_on) and one of
    slots 5-10 an arch (#1E) of a size not 0: v_masks_redo #FF (the masks taken
    again); the tiles the display's."""
    if at(ram, 0xC223)[0] or at(ram, 0xC247)[0] and any(
            at(ram, 0xC3A0 + 32 * k)[0] == 0x1E and at(ram, 0xC3A1 + 32 * k)[0] for k in range(6)):
        put(ram, 0xC1B7, b'\xFF')
    return {}


# --- the projection, the depth lists, the sprite output -----------------
def s8(b):
    return b - 0x100 if b & 0x80 else b


def depth_bytes(ram, rom, p):
    """The depth table's bytes at p (v_depth_table's: bank 2's, or a case's own in
    RAM: logic_diff.py's DEPTH_SYNTH)."""
    return at(ram, p, 2) if p >= 0xC000 else rom[2 * 0x4000 + p - 0x8000:2 * 0x4000 + p - 0x8000 + 2]


def project(label):
    """pr_car3, pr_car4, pr_roadside_left, pr_roadside_right: the depth's two bytes (v_depth_table + 2 x +10):
    the cars' y byte 0 with bit 0 clear (0: off), + 1 for pr_car3; the
    roadside's byte 0 (0: off); +4 y; x the scroll table's word for row y - 1
    (v_scroll_table + (2y - 2) & #FF) + #80 less bits 8-23 of x (+6, +7, signed) x
    (byte 1, signed, less #7F) (the cars'), + byte 1 signed (pr_roadside_left), + its
    negative as a byte, #100 more under #80 (pr_roadside_right); +2, +3 x; its high byte
    not 0: off.  Off: back from its caller (the trampoline's IX as it was),
    else to it (IX the trampoline's #5A5A), A 0."""
    car = label in ('pr_car3', 'pr_car4')

    def model(ram, r, i, rom):
        o = Slot(ram, r['iy'])
        b0, b1 = depth_bytes(ram, rom, (word_at(ram, 0xC1B5) + 2 * o[10]) & M16)
        y = b0 & 0xFE if car else b0
        if not y:
            return {'ix': r['ix'], 'a': 0}
        y += label == 'pr_car3'
        o[4] = y
        mid = word_at(ram, 0xCB00 + ((2 * y - 2) & 0xFF))
        if car:
            sx = (o[6] | o[7] << 8) - (0x10000 if o[7] & 0x80 else 0)
            x = mid + 0x80 - ((sx * (s8(b1) - 0x7F)) >> 8)
        elif label == 'pr_roadside_left':
            x = mid + s8(b1)
        else:
            e = -b1 & 0xFF
            x = mid + e + (0x100 if e < 0x80 else 0)
        x &= M16
        o[2], o[3] = x & 0xFF, x >> 8
        return {'ix': r['ix'], 'a': x >> 8} if x >> 8 else {'ix': 0x5A5A, 'a': 0}
    return model


def lists_put(ram, r, i, rom):
    """pl_add: +10 #30 up, nothing; else its list (v_depth_lists + 16 x it): its
    count 7 up, nothing; else the count one more, IY at +2 x (the count
    before + 1)."""
    d = Slot(ram, r['iy'])[10]
    if d >= 0x30:
        return {}
    lst = 0xCE00 + 16 * d
    n = at(ram, lst)[0]
    if n >= 7:
        return {}
    put(ram, lst, bytes([n + 1]))
    put(ram, lst + 2 * (n + 1), r['iy'].to_bytes(2, 'little'))
    return {}


def sprite_out(ram, r, i, rom):
    """sat_out: picture +1 0, nothing; else its layout (bank 3: its place at
    $8000 + 2 x the picture; rows, columns C, a y and an x offset, then
    the tiles row by row): row k's y (+4 + the y offset + 16 k, 8 bits),
    its tiles in v_sprite_order's order (bit 7: left to right), column c's x x0 +
    8c (x0 +2 + the x offset); shown, left to right: x under #80 and x0
    #C0 up, from the first column past #FF, else up to it; right to left
    (xr x0 + 8 (C - 1)): x #80 up and xr under #40, from the first under 0
    (from the right), else down to it; each shown whose bit 0 is clear: y
    at v_sat_y_next (one on), x and the tile at v_sat_x_next (two on).  (The native's
    GAME OVER, picture #9A, 27 lines lower by design.)"""
    o = Slot(ram, r['iy'])
    pic = o[1]
    if not pic:
        return {}
    b3 = 3 * 0x4000 - 0x8000
    lay = rom[b3 + 0x8000 + 2 * pic] | rom[b3 + 0x8001 + 2 * pic] << 8
    rows, c, yo, xo = rom[b3 + lay:b3 + lay + 4]
    tiles = rom[b3 + lay + 4:b3 + lay + 4 + rows * c]
    x, x0 = o[2], (o[2] + rom[b3 + lay + 3]) & 0xFF
    p117, p119 = word_at(ram, 0xC117), word_at(ram, 0xC119)
    if at(ram, 0xC20C)[0] & 0x80:
        if x < 0x80 and x0 >= 0xC0:
            cols = range(-(-(0x100 - x0) // 8), c)
        else:
            cols = range(min(c, ((0xFF - x0) >> 3) + 1))
        xs = [(k, (x0 + 8 * k) & 0xFF) for k in cols]
    else:
        xr = (x0 + 8 * (c - 1)) & 0xFF
        ks = range((xr >> 3) + 1, c) if x >= 0x80 and xr < 0x40 else range(min(c, (xr >> 3) + 1))
        xs = [(c - 1 - k, (xr - 8 * k) & 0xFF) for k in ks]
    for row in range(rows):
        for col, cx in xs:
            t = tiles[row * c + col]
            if not t & 1:
                put(ram, p117, bytes([(o[4] + yo + 16 * row) & 0xFF]))
                put(ram, p119, bytes([cx, t]))
                p117, p119 = p117 + 1, p119 + 2
    put(ram, 0xC117, p117.to_bytes(2, 'little'))
    put(ram, 0xC119, p119.to_bytes(2, 'little'))
    return {}


def lists_draw(ram, r, i, rom):
    """pl_sprites: each list from depth #2F down to 0, its slots from the last
    put in, the count one less each: its sprites (sat_out: the model's, IY
    the slot); then #D0 at v_sat_y_next; IY the last slot drawn."""
    iy = r['iy']
    for d in range(0x2F, -1, -1):
        lst = 0xCE00 + 16 * d
        while at(ram, lst)[0]:
            n = at(ram, lst)[0]
            put(ram, lst, bytes([n - 1]))
            iy = word_at(ram, lst + 2 * n)
            sprite_out(ram, dict(r, iy=iy), i, rom)
    put(ram, word_at(ram, 0xC117), b'\xD0')
    return {'iy': iy}


def b_(ram, a):
    return at(ram, a)[0]


def put_w(ram, a, v):
    put(ram, a, (v & M16).to_bytes(2, 'little'))


PHYS = {}


def phys(rom):
    """The physics' numbers as the models' ROM has them (ours_rom: the set's
    at physics.py's places; physics.py of_rom reads them back: the
    course set's), once a ROM."""
    key = (bytes(rom[physics.RATIOS_AT:physics.TORQUE_AT + 256]), bytes(rom[0x2830:0x2880]),
           bytes(rom[0x2F60:0x2F70]), bytes(rom[0x3100:0x3120]), bytes(rom[0x31D0:0x31E0]),
           bytes(rom[0x33C0:0x3450]))
    if key not in PHYS:
        PHYS[key] = physics.of_rom(rom)
    return PHYS[key]


def ratio(rom, i):
    """Bank 9's ratio at place i (at $BD69 + 2 i in the bank window: a 16-bit index)."""
    a = 9 * 0x4000 + (0xBD69 + 2 * i & M16) - 0x8000
    return rom[a] | rom[a + 1] << 8


def torque(rom, x):
    return rom[9 * 0x4000 + 0xBDA9 + x - 0x8000]


def quotient(hl, ac, de):
    """math_div16's quotient and remainder (div16's)."""
    out = div16({'hl': hl, 'af': (ac >> 8) << 8, 'bc': ac & 0xFF, 'de': de})
    return out['de'], out['hl']


def sar32(x, n):
    return ((x - (1 << 32) if x >> 31 else x) >> n) & 0xFFFFFFFF


def engine_start(ram, r, i, rom):
    """en_init: v_top_speed the low gear's top (the set's), v_revs_frac
    #1F, v_ratio_index #1F, v_gear and v_gear_set 0, v_ratio #1000 (words)."""
    for a, v in ((0xC1CD, phys(rom)['top_lo']), (0xC1B8, 0x1F), (0xC1BE, 0x1F), (0xC1C0, 0), (0xC1BC, 0x1000)):
        put_w(ram, a, v)
    return {}


def engine_step(ram, r, i, rom):
    """en_step (in its order): the controls, a crash,
    the gears, the revs, the start's revs shown, the speed; the numbers
    the set's (physics.py's: the tops, the start's, the brakes')."""
    w = lambda a: word_at(ram, a)
    P = phys(rom)
    # 1. the controls (the paddle out: v_paddle 0 natively)
    if b_(ram, 0xDE2B):
        c = 0x20
    elif b_(ram, 0xC248):
        c = 0x20
    else:
        c = b_(ram, 0xC104)
        if c & 3:
            put(ram, 0xC1C0, bytes([1 if c & 2 else 0]))
    put_w(ram, 0xC1C5, 0xFF if c & 0x10 else 0)
    pedal = 0
    if c & 0x20 and not b_(ram, 0xC1DD) and (b_(ram, 0xDE01) or b_(ram, 0xC242)):
        eb = b_(ram, 0xC1EB)
        pedal = 0xFF if not eb else (0x4C if b_(ram, 0xC1C0) else 0x99) * (2 if eb == 2 else 5) // 2
    put_w(ram, 0xC1C3, pedal)
    if b_(ram, 0xC248):
        put(ram, 0xC1C0, bytes([w(0xC14A) >= 0xA0]))
        put_w(ram, 0xC1C5, 0xFF if b_(ram, 0xC24A) else 0)
    # 2. a crash
    if b_(ram, 0xC1D7):
        put_w(ram, 0xC14A, w(0xC14A) * 248 >> 8)
        for a in (0xC1B8, 0xC1BA, 0xC1C0):
            put_w(ram, a, 0)
        put(ram, 0xC1CB, b'\x00')
        put_w(ram, 0xC1BC, 0x1000)
        return {}
    q, _ = quotient(w(0xC1BA), w(0xC1B8), w(0xC1BC))     # (by the ratio as it was)
    # 3. the gears
    if not b_(ram, 0xC1CF):
        put_w(ram, 0xC1BE, 0)
        if b_(ram, 0xC1D9):
            put(ram, 0xC1DB, bytes([b_(ram, 0xC1DB) - 1 & 0xFF]))
            go = not b_(ram, 0xC1DB)
            if go:
                put(ram, 0xC1D9, b'\x00')
        else:
            go = b_(ram, 0xC102) in (5, 0x0A)
        if go:
            ba = w(0xC1BA)
            put(ram, 0xC1CF, b'\x01')
            put_w(ram, 0xC1D3, ba)
            put_w(ram, 0xC1BE, (P['start'] - torque(rom, ba if ba < 0x100 else 0xFF)) // 4)
            put_w(ram, 0xC1D5, w(0xC1C3))
            put_w(ram, 0xC1D1, 0x0E)
    elif not b_(ram, 0xC1C2):
        high = bool(b_(ram, 0xC1C0))
        if b_(ram, 0xC1C1) != (1 if high else 0):         # (a shift to the gear)
            put(ram, 0xC1C1, bytes([high]))
            put(ram, 0xC1C2, b'\x04')
            put_w(ram, 0xC1CD, P['top_hi'] if high else P['top_lo'])
        else:
            idx = b_(ram, 0xC1BE)
            if high:
                idx = idx if idx == 0x1F else idx + 1 & 0xFF
            else:
                if w(0xC14A) < 0x50 and w(0xC1C3) >= 0xE0:
                    put(ram, 0xC1CC, b'\x01')
                idx = idx + 1 if idx < 0x10 else max(idx - 4, 0x10) if idx > 0x10 else idx
            put(ram, 0xC1BE, bytes([idx]))
    # 4. the revs
    bc = ratio(rom, w(0xC1BE))
    put_w(ram, 0xC1BC, bc)
    p = q * bc
    ph = p >> 16
    last = w(0xC1C9) << 16 | w(0xC1C7)
    shifting = b_(ram, 0xC1C2)
    if shifting:
        put(ram, 0xC1C2, bytes([shifting - 1]))
        if shifting == 1 and ph > 0xE0 and w(0xC1C3) >= 0xE0:
            put(ram, 0xC1CB, bytes([w(0xC1C3) - 0xE0 & 0xFF]))
        last = d = (last - sar32(last, 4)) & 0xFFFFFFFF
    elif w(0xC1C3) == ph:
        d = 0
    elif w(0xC1C3) > ph:
        u = torque(rom, min(ph, 0xFF)) * (2 if w(0xC14A) < 0x14 else 1) * (2 if b_(ram, 0xC1CF) else 1)
        d = u * ((bc * bc >> 12) & M16)
    else:
        d = -(bc * 68 * (4 if b_(ram, 0xC1EB) else 1)) & 0xFFFFFFFF
    if b_(ram, 0xC1CB):
        d = (last - sar32(last, 4)) & 0xFFFFFFFF
        k = b_(ram, 0xC1CB) - 1
        put(ram, 0xC1CB, bytes([k]))
        if k >= 8:
            put(ram, 0xC1CC, bytes([k]))
    if b_(ram, 0xC1C5):
        d = (d - P['brake']) & 0xFFFFFFFF
    put_w(ram, 0xC1C7, d)
    put_w(ram, 0xC1C9, d >> 16)
    n = (p + d) & 0xFFFFFFFF
    n = 0 if n >> 31 else min(n, 0x13C0000)
    put_w(ram, 0xC1B8, n)
    put_w(ram, 0xC1BA, n >> 16)
    ba = n >> 16
    # 5. the start's revs shown
    if b_(ram, 0xC1D1):
        m = max(ba, 0x1F)
        if w(0xC1D3) < m:
            put(ram, 0xC1D1, b'\x00')
        else:
            h, k = w(0xC1D3), w(0xC1D1)
            if b_(ram, 0xC1C3):
                h = h - k & M16
            h >>= 1
            if h >= m:                  # (halved again with v_start_revs_steps's, while at m or more)
                k, h = k >> 1, h >> 1
                if h >= m:
                    k >>= 1
            put_w(ram, 0xC1D3, max(h - k & M16, 0x1F))
            if b_(ram, 0xC1D1) != (2 if b_(ram, 0xC1C0) else 1):
                put(ram, 0xC1D1, bytes([b_(ram, 0xC1D1) - 1]))
    # 6. the speed
    v2, _ = quotient((ba * 425 & ~0xF) >> 8, (ba * 425 & 0xF0) << 8, w(0xC1BC))
    v = min(v2 * 9 >> 9, w(0xC1CD))
    s_ = w(0xC14A)
    if not b_(ram, 0xC1CF):
        s_ = 0
    elif s_ < v:
        s_ = v if v - s_ <= 2 else s_ + 2
    elif s_ > v:
        k = P['bstep'] if b_(ram, 0xC1C5) else 2
        s_ = v if s_ - v < k else s_ - k
    put_w(ram, 0xC14A, s_)
    return {}


st_sand = 0x2A4A


def sar16(v, n):
    v &= M16
    return ((v - 0x10000 if v & 0x8000 else v) >> n) & M16


def lo_clamp(d, up, down):
    """d by its low byte alone: from 0 up at most up (L), from -1 down at
    least down (L): the routine's tests."""
    if d & 0x8000:
        return d if (d & 0xFF) >= (down & 0xFF) else down
    return d if (d & 0xFF) < up else up


def steer_demo(ram, rom):
    """st_demo_drive: the demo's drive; -> v_steer_target (the target)."""
    w = lambda a: word_at(ram, a)
    c = b_(ram, 0xC24C)
    if c not in (0, 1):
        x = w(0xC1E5)
        if x & 0x8000:
            x2 = x + 8
            go_on = x2 <= M16                   # (still under 0)
        else:
            x2 = x + 0xFFF8
            go_on = x2 > M16                    # (still 8 or more)
        put_w(ram, 0xC1E5, x2)
        if go_on:
            put_w(ram, 0xC1EC, 0)
            return 0
        c = 1
    if c == 1:
        put(ram, 0xC24C, b'\x01')
        put_w(ram, 0xC1E5, 0)
        put_w(ram, 0xC1EC, 0)
        return 0
    if b_(ram, 0xC1EB):
        t = 0x007F if b_(ram, 0xC1E6) == 0 else 0xFF81
        put_w(ram, 0xC1EC, t)
        return t
    e1 = b_(ram, 0xC1E1)
    p = w(0xC1E3)
    nxt = rom[3 * 0x4000 + p - 0x8000] | rom[3 * 0x4000 + p + 1 - 0x8000] << 8
    a = e1
    if (nxt + (0xFFFA if e1 else 0xFFD0)) & M16 < w(0xC1A9):
        a = rom[3 * 0x4000 + p + 2 - 0x8000] or e1
    tgt = 0xFFA0 if a == 1 else 0x0060 if a == 2 else 0
    de = 0 if tgt & 0x8000 else 0xFF81
    hl = (tgt - w(0xC1E5)) & M16
    if hl & 0x8000:
        de = 0 if de & 0x8000 else 0x007F
        hl = neg16(hl)
    if not e1:
        de = sar16(de, 1)
    if hl < 15:
        de = 0
    put_w(ram, 0xC1EC, de)
    return de


def steer(ram, r, i, rom):
    """st_steer (in its order): the target, the lean,
    across the road, the distance, the bends' pulls, the horizon's scroll
    back, the pull's ease, a bump's push, the sand, the road's edges, the
    squeal, the points, the fork's steering, a crash's end; the push's
    divisor and ease the set's (physics.py's)."""
    w = lambda a: word_at(ram, a)
    P = phys(rom)
    # 1. the steering's target (the paddle out: v_paddle 0 natively)
    pad = b_(ram, 0xC104)
    t = 0x007F if pad & 8 else 0xFF81 if pad & 4 else 0
    if b_(ram, 0xC1D7):
        t = 0
    if b_(ram, 0xC222) and b_(ram, 0xC1EB) == 2:
        t = 0x007F if b_(ram, 0xC1E6) == 0 else 0xFF81
    put_w(ram, 0xC1EC, t)
    if b_(ram, 0xC249):
        t = steer_demo(ram, rom)
    # 2. the lean
    ee = w(0xC1EE)
    ee = (ee + lo_clamp((t - ee) & M16, 0x40, 0xFFC0)) & M16
    put_w(ram, 0xC1EE, ee)
    pull = 0
    if not b_(ram, 0xC24E):
        sp = w(0xC14A)
        e1, e2 = b_(ram, 0xC1E1), b_(ram, 0xC1E2)
        # 3. the car across the road
        if sp:
            b = ee
            if not b_(ram, 0xC1EB) and sp <= 0x7F:
                o = smul({'de': sp, 'bc': ee, 'af': 0, 'hl': 0}, False)
                b = (o['de'] & 0xFF) << 8 | ((o['hl'] << 1) & M16) >> 8
            if e2 and e2 < 0x40 and sp >= 0x94:
                p1 = mul16({'de': (sp - 0x93) & M16, 'bc': 0x40 - e2, 'af': 0, 'hl': 0})['hl']
                o = smul({'de': (0x24C0 - p1) & M16, 'bc': b, 'af': 0, 'hl': 0}, False)
                b = sdiv({'hl': o['de'], 'af': (o['hl'] >> 8) << 8, 'bc': o['hl'] & 0xFF, 'de': 0x24C0})['de']
            s = sar16(b, 3)
            put_w(ram, 0xC1E5, w(0xC1E5) - (s + sar16(s, 2)))
        # 4. the distance
        fac = 0x280
        if e1:
            x = w(0xC1E5)
            m = (sar16(x if e1 == 2 else neg16(x), 5) + e2) & M16
            p = 0x280 * m
            fac = div16({'hl': p >> 16, 'af': (p >> 8 & 0xFF) << 8, 'bc': p & 0xFF, 'de': e2})['de']
        step = (fac * sp) >> 8 & M16
        d = (b_(ram, 0xC1AA) << 16 | w(0xC1A8)) + step
        put_w(ram, 0xC1A8, d)
        put(ram, 0xC1AA, bytes([d >> 16 & 0xFF]))
        put_w(ram, 0xC1AE, 0)
        if e1:
            # 5. the curve's pulls
            p = step * 0xA2
            q = div16({'hl': p >> 16, 'af': (p >> 8 & 0xFF) << 8, 'bc': p & 0xFF, 'de': e2})['de']
            put_w(ram, 0xC1AE, neg16(q) if e1 == 2 else q)
            k = (div8({'hl': 0x0443, 'de': min(e2, 0x7F), 'af': 0, 'bc': 0})['hl'] - 1) & M16
            p = k * sp
            q = sdiv({'hl': p >> 16, 'af': (p >> 8 & 0xFF) << 8, 'bc': p & 0xFF, 'de': P['push_div']})['de']
            pull = neg16(q) if e1 == 2 else q
        elif b_(ram, 0xC1FA) == 0xFF:
            # 6. the horizon's scroll back
            hl = (w(0xC1B1) - 7) & M16
            h = hl >> 8
            bb = 0 if h & 2 else 0xFF
            l = (hl & 0xFF) + ((1 | bb) * 2 & 0xFF)
            h = (h + bb + (l >> 8)) & 3
            l &= 0xFF
            put_w(ram, 0xC1B1, (h << 8 | l) + 7)
            if (l + 2) & 0xFF < 4:
                put(ram, 0xC1B0, b'\x00')
                put(ram, 0xC1FA, b'\x00')
                put_w(ram, 0xC1B1, 7)
    # 7. the curve's pull, eased
    v = w(0xC217)
    v = (v + lo_clamp((pull - v) & M16, P['ease'], -P['ease'] & M16)) & M16
    put_w(ram, 0xC217, v)
    put_w(ram, 0xC1E5, w(0xC1E5) + v)
    # 8. a bump's push
    if b_(ram, 0xC1DD):
        put(ram, 0xC1DD, bytes([b_(ram, 0xC1DD) - 1]))
        put_w(ram, 0xC1E5, w(0xC1E5) + w(0xC1DF))
    # 9. off the road
    k = max(b_(ram, 0xC1B4) - 0x12, 0) * 2 & 0xFF
    lo_, hi_ = rom[st_sand + k], rom[st_sand + k + 1]
    x = w(0xC1E5)
    a = (-x if x & 0x8000 else x) & 0xFF
    eb = 0 if a < lo_ else 1 if a < hi_ else 2
    put(ram, 0xC1EB, bytes([eb]))
    if eb and not b_(ram, 0xC1D7) and w(0xC14A):
        put(ram, 0xC000, b'\x88')
    # 10. the road's edges
    x = w(0xC1E5)
    if x & 0x8000:
        if x < 0xFF38:
            put_w(ram, 0xC1E5, 0xFF38)
    elif x >= 0xC8:
        put_w(ram, 0xC1E5, 0xC8)
    # 11. the squeal
    e1 = b_(ram, 0xC1E1)
    if e1:
        a = b_(ram, 0xC1EC)
        if (a if a < 0x80 else -a & 0xFF) >= 0x20:
            x, px = w(0xC1E5) ^ 0x8000, w(0xC1E7) ^ 0x8000
            if x != px and ((x < px and a & 0x80 and e1 != 1) or (x > px and not a & 0x80 and e1 != 2)):
                put(ram, 0xC1CC, bytes([e1]))
                if not b_(ram, 0xC1D7):
                    put(ram, 0xC000, b'\x87')
    put_w(ram, 0xC1E7, w(0xC1E5))
    # 12. the points
    if not b_(ram, 0xC1EB):
        a = w(0xC14A) >> 2 & 0xFC
        if a:
            score(ram, {'af': (a - 4) << 8, 'de': 0, 'bc': 0}, i, rom)
    # 13. the fork's steering
    if b_(ram, 0xC222) == 1:
        x, y = w(0xC1E5), w(0xC1E9)
        y = (y - 8 if (x - y) & 0x8000 else y + 8) & M16
        diff = (x - w(0xC1E9)) & 0x8000
        if (diff and not (y - x) & 0x8000) or (not diff and (y - x) & 0x8000):
            put_w(ram, 0xC1E9, y)
        else:
            put_w(ram, 0xC1E9, x)
            put(ram, 0xC222, b'\x00')
    # 14. a crash's end
    if b_(ram, 0xC320) == 2 and b_(ram, 0xC1D7):
        x = w(0xC1E5)
        if x & 0x8000:
            x2, done = x + 8, x + 8 > M16
        else:
            x2, done = x + 0xFFF8, x + 0xFFF8 <= M16
        put_w(ram, 0xC1E5, x2)
        if done:
            put_w(ram, 0xC1E5, 0)
            put(ram, 0xC1D7, b'\x00')
            put(ram, 0xC1CF, b'\x00')
            put(ram, 0xC320, b'\x01')
            put(ram, 0xC1D9, b'\x1E')
            put(ram, 0xC1DB, b'\x1E')
    put_w(ram, 0xC1E9, w(0xC1E5))
    return {}


def bcd4(n):
    """n (< 10^8) as 4 BCD bytes, the highest first."""
    return bytes.fromhex(f'{n:08d}')


def score_of(ram, a):
    return int(at(ram, a, 4).hex(), 16) if all(x >> 4 < 10 and x & 15 < 10 for x in at(ram, a, 4)) else None


def place(ram, r, i, rom):
    """rk_place (rk_place_scan's scan, from the table's bottom): B the
    first entry of the table (v_hiscores + 32 k, sorted, the highest first) the
    score $DE21-$DE24 isn't under (a tie: above it), 7 none."""
    s = at(ram, 0xDE21, 4)
    return {'b': next((k for k in range(7) if s >= at(ram, 0xDF00 + 32 * k, 4)), 7)}


def new_entry(ram, r, i, rom):
    """rk_new (A and B the place): the entries from B
    down one (the last out), at B the score, the route's letter (v_route_code +
    #9E) and 27 zeros; v_name_entry its + #0F, v_name_image v_rank_names + 128 B; at the goal
    (v_goal not 0) its time at its + #19 (goal_time's model)."""
    b = r['af'] >> 8
    t = bytearray(at(ram, 0xDF00, 7 * 32))
    t[(b + 1) * 32:] = t[b * 32:6 * 32]
    t[b * 32:(b + 1) * 32] = at(ram, 0xDE21, 4) + bytes([(at(ram, 0xC225)[0] + 0x9E) & 0xFF]) + bytes(27)
    put(ram, 0xDF00, bytes(t))
    put(ram, 0xC230, (0xDF00 + 32 * b + 0x0F).to_bytes(2, 'little'))
    put(ram, 0xC237, (0xD59A + 0x80 * b).to_bytes(2, 'little'))
    if at(ram, 0xC242)[0]:
        goal_time(ram, {'ix': 0xDF00 + 32 * b + 0x19}, i, rom)
    return {}


def code_step(first, flag):
    def model(ram, r, i, rom):
        """mus_code (mus_code1's and mus_code2's steps): a press (v_pad_new, not
        0) the code's due one (v_code_due's) -> v_code_due the next, else the code's
        first (the press not tried on it); at the code's end (#FF) the
        flag (v_sound_test_code, v_difficulty_code) #FF. No press: nothing."""
        press = at(ram, 0xC105)[0]
        if press:
            p = int.from_bytes(at(ram, 0xC264, 2), 'little')
            p = p + 1 if press == rom[p] else first
            put(ram, 0xC264, p.to_bytes(2, 'little'))
            if rom[p] == 0xFF:
                put(ram, flag, b'\xFF')
        return {}
    return model


def tables(rng, q):
    """Sorted tables of 7 (the highest first; some with ties) and scores
    against them: each entry's (a tie), one above and below each, above
    the first, under the last, 0, random."""
    out = []
    for n in range(3 if q else 40):
        t = sorted((rng.randrange(10 ** (rng.randrange(2, 9))) // 10 * 10 for _ in range(7)), reverse=True)
        if n % 2:
            k = rng.randrange(6)
            t[k + 1] = t[k]
        scores = [0, t[0] + 10, max(0, t[6] - 10)] + [x + d for x in t for d in (-10, 0, 10) if x + d >= 0]
        scores += [rng.randrange(10 ** 8) for _ in range(4 if q else 40)]
        out += [(t, x) for x in scores if x < 10 ** 8]
    return out


def c_place(base, rng, q):
    for t, x in tables(rng, q):
        ram = ld.poke(base, 0xDF00, b''.join(bcd4(v) + bytes(28) for v in t))
        yield f'{x} on {t}', ld.poke(ram, 0xDE21, bcd4(x)), ld.regs(rng), ld.FIXED_R


def c_new(base, rng, q):
    for t, x in tables(rng, q):
        b = next((k for k in range(7) if x >= t[k]), 7)
        if b == 7:
            continue
        ram = bytearray(base)
        for k, v in enumerate(t):
            ram[0x1F00 + 32 * k:0x1F20 + 32 * k] = bcd4(v) + bytes([0x9E + rng.randrange(5)]) \
                + bytes(rng.randrange(1, 256) for _ in range(27))
        ram[0x0225] = rng.randrange(5)
        ram[0x0242] = rng.choice((0, 0, 1, 0xFF))
        ram[0x1E07:0x1E09] = rng.randrange(0x10000).to_bytes(2, 'little')
        ram = ld.poke(bytes(ram), 0xDE21, bcd4(x))
        yield f'{x} at {b}', ram, ld.regs(rng, af=b << 8 | rng.randrange(256), bc=b << 8 | rng.randrange(256)), \
            rng.randrange(256)


def c_code(first, end):
    def cases(base, rng, q):
        for p in range(first, end + 1):
            for press in (0, 1, 2, 4, 8, 0x10, 0x20, 3, 0xFF):
                ram = ld.poke(base, 0xC264, p.to_bytes(2, 'little'))
                ram = ld.poke(ram, 0xC105, bytes([press]))
                yield f'v_code_due {p:04X}, press {press:02X}', ram, ld.regs(rng, af=press << 8 | rng.randrange(256)), \
                    ld.FIXED_R
    return cases


# the ranking's and the codes' own (rk_place, rk_new, mus_code): what their
# contracts describe is a stretch of rk_start's and mus_step's, no routine of
# its own; the models held to the build's routines that do those stretches
# (SLICE_NATIVE, run_slice)
SLICES = {'rk_place ($1BDF-$1C01)': (place, c_place),
          'rk_new ($1C2D-$1C93)': (new_entry, c_new),
          'mus_code ($138E-$13A9: the first code)': (code_step(0x14F6, 0xC266), c_code(0x14F6, 0x14FA)),
          'mus_code ($13E5-$1400: the second code)': (code_step(0x14F2, 0xC267),
                                                      c_code(0x14F2, 0x14FA))}

# --- the car's objects ----------------------------------------------------------------
def car_x(ram, o):
    """cr_x's: x on the screen #80 + v_car_x_drawn less v_car_x, its low byte +2; on
    the screen (under #100) -> True."""
    v = (word_at(ram, 0xC1E9) - word_at(ram, 0xC1E5) + 0x80) & M16
    o[2] = v
    return v < 0x100


def car_slow(ram):
    """cr_slow's: the speed 31/32 of itself, down (x #F8, bits 8-23)."""
    put_w(ram, 0xC14A, 31 * word_at(ram, 0xC14A) // 32)


def car_sprite(ram, r, i, o):
    if car_x(ram, o):
        ram_call(ram, 'sat_out', r['iy'], i)


def car_traffic_off(ram):
    """The traffic's pictures off (slots 3 and 4's +1), its models again
    (v_slot3_shown, v_slot4_shown)."""
    put(ram, 0xC361, b'\x00')
    put(ram, 0xC381, b'\x00')
    put(ram, 0xC206, b'\x00\x00')


def car_push(ram, v, steps):
    put_w(ram, 0xC1DF, v)
    if steps is not None:
        put(ram, 0xC1DD, bytes([steps]))


def car_start(pic, depth):
    """cr_start, sm_start: the slot's bytes 1-31 0 (ob_slot_clear), the type one on, +1
    the picture, +2 #80, +4 #BF, the car's +10 #2F."""
    def model(ram, r, i, rom):
        o = Slot(ram, r['iy'])
        ro_clear(o)
        o[0] += 1
        o[1], o[2], o[4] = pic, 0x80, 0xBF
        if depth is not None:
            o[10] = depth
        return {}
    return model


def car_hit(ram, o, x, i, t):
    """A hit's outcome (cr_hit's: IX the object x; t the traffic's and the
    crashes' numbers, the course set's: a hop to its hop, a spin of 7
    turns to its spin, of 15 to its flight, the flight past it, pushed by
    its push for its steps; a bump its loss off, pushed by its push for
    its steps)."""
    put(ram, 0xC000, b'\x89')
    if x[0] < 0x0F or x[0] == 0x1E:
        c = t['crash']
        put(ram, 0xC1D7, b'\xFF')
        s = word_at(ram, 0xC14A)
        if s <= c['hop']:
            o[28], o[0] = 7, 0x17
            return
        if s > c['flight']:
            put(ram, 0xC360, b'\x00')
            put(ram, 0xC380, b'\x00')
            kind = 0x15
        else:
            kind, o[28] = 0x16, 0x0F if s > c['spin'] else 7
        car_traffic_off(ram)
        left = b_(ram, 0xC1E6) != 0 if x[0] == 0x1E else o[2] < x[2]
        car_push(ram, c['push'] if left else -c['push'], c['steps'])
        o[0] = kind
        return
    b = t['bump']
    car_traffic_off(ram)
    put_w(ram, 0xC14A, (x[29] - b['loss']) & 0xFF)
    car_push(ram, b['push'] if o[2] < x[2] else -b['push'], b['steps'])
    o[0] = 0x14 if i & 3 == 0 else 0x13
    o[28] = 7


def car_drive(ram, r, i, rom):
    """cr_step: none in a crash; going (v_under_way) with the race on (v_objects_still 0): at
    the goal's parts 5, 6 the picture #11, #10; else the pitch + 1, 4 (the
    target's low byte under 0), 7 (above), the collisions, a hit's outcome,
    else off the road the shake by the speed and R, on it y #BF; then x on
    the screen and the sprite."""
    o = Slot(ram, r['iy'])
    if b_(ram, 0xC1D7):
        return {}
    if not b_(ram, 0xC251) and b_(ram, 0xC1CF):
        g = b_(ram, 0xC242)
        if g in (5, 6):
            o[1] = 0x11 if g == 5 else 0x10
        else:
            t = b_(ram, 0xC1EC)
            o[1] = b_(ram, 0xC1A1) + (1 if t == 0 else 4 if t & 0x80 else 7)
            hit = collide(ram, r, i, rom)
            if hit['a']:
                car_hit(ram, o, Slot(ram, hit['ix']), i, cars(rom))
            elif not b_(ram, 0xC1EB):
                o[4] = 0xBF
            else:
                s = word_at(ram, 0xC14A)
                t1, t2 = (0x3C, 0x78) if b_(ram, 0xC1EB) == 1 else (0x1E, 0x3C)
                if s > 0x0A and ((i & 3 == 0) if s <= t1 else (i & 1 == 0) if s <= t2 else (i & 1 == 1)):
                    o[4] ^= 1
    car_sprite(ram, r, i, o)
    return {}


def car_smoke(ram, r, i, rom):
    """sm_step: with a push (v_bump_steps) or the squeal (v_squeal: taken with no push)
    and the car's picture under #0A: at the car's x, the race on its
    picture #1A after #1B, else #1B; its sprite."""
    o = Slot(ram, r['iy'])
    if b_(ram, 0xC321) >= 0x0A:
        return {}
    if not b_(ram, 0xC1DD):
        if not b_(ram, 0xC1CC):
            return {}
        put(ram, 0xC1CC, b'\x00')
    o[2] = b_(ram, 0xC322)
    if not b_(ram, 0xC251):
        o[1] = 0x1A if o[1] == 0x1B else 0x1B
    ram_call(ram, 'sat_out', r['iy'], i)
    return {}


def car_bump(ram, r, i, rom):
    """cr_bump: the race on, at its start the picture by the push's way (the
    pitch + 4 under 0, + 7), back to 2 with the push done, the speed
    slowed; x and the sprite."""
    o = Slot(ram, r['iy'])
    if not b_(ram, 0xC251):
        if not o.flag(7):
            o.on(7)
            o[1] = b_(ram, 0xC1A1) + (4 if b_(ram, 0xC1E0) & 0x80 else 7)
        if not b_(ram, 0xC1DD):
            o[0], o[18] = 2, 0
        car_slow(ram)
    car_sprite(ram, r, i, o)
    return {}


def car_spin_step(ram, o):
    """cr_spin: at its start the way (the push under 0: down from 0, +18's
    bit 0; else up from 7); the turns one less: past 0, unless a crash
    still moving (v_speed's low byte), back to 2; else the frame on its way
    (0-7), the picture #0A + it."""
    if not o.flag(7):
        o.on(7)
        if b_(ram, 0xC1E0) & 0x80:
            o[26], o[18] = 0, o[18] | 1
        else:
            o[26], o[18] = 0xFF, o[18] & 0xFE
    o[28] -= 1
    if o[28] & 0x80:
        if not (b_(ram, 0xC1D7) and b_(ram, 0xC14A)):
            o[0], o[18] = 2, 0
    else:
        o[26] = (o[26] + (-1 if o.flag(0) else 1)) & 7
        o[1] = o[26] + 0x0A


def car_glance(ram, r, i, rom, o):
    """cr_glance_flight's, cr_glance_spin's: on the screen the collisions; a hit, the push 12
    the car's way (v_bump_push; v_bump_steps as it was) -> on the screen."""
    if not car_x(ram, o):
        return False
    if collide(ram, r, i, rom)['a']:
        car_push(ram, 0x0C if b_(ram, 0xC1E6) else -0x0C, None)
    return True


def car_spin(crash):
    """cr_second_spin (the second spin), cr_crash_spin (the crash's): the race on, the spin
    and the speed slowed; x, the crash's the collisions, the sprite."""
    def model(ram, r, i, rom):
        o = Slot(ram, r['iy'])
        if not b_(ram, 0xC251):
            car_spin_step(ram, o)
            car_slow(ram)
        if (car_glance(ram, r, i, rom, o) if crash else car_x(ram, o)):
            ram_call(ram, 'sat_out', r['iy'], i)
        return {}
    return model


def car_flight_step(ram, o):
    """cr_flight: at its start +27 4, the fall's speed -16, the picture #12; the
    rise and fall to #B0 (the bounce: up at 12), to #A4 (the car over),
    each step the fall's speed 2 more and y by it, every 4 steps the
    picture on and the depth nearer; then to picture #19, the wait of 16,
    back to 2 at the depth #2F; the sound #8A at each end."""
    if not o.flag(7):
        o.on(7)
        o[27], o[14], o[1] = 4, 0xF0, 0x12
    for b, end in ((0, 0xB0), (1, 0xA4)):
        if not o.flag(b):
            o[27] -= 1
            if o[27] & 0x80:
                o[27] = 3
                o[1] += 1
                o[10] -= 1
            o[14] += 2
            o[4] += o[14]
            if not o[14] & 0x80 and o[4] >= end:
                o.on(b)
                if b == 0:
                    o[14] = 0xF4
                put(ram, 0xC000, b'\x8A')
            return
    if not o.flag(2):
        o[1] += 1
        o[10] -= 1
        if o[1] == 0x19:
            o.on(2)
            o[27] = 0x0F
            put(ram, 0xC000, b'\x8A')
        return
    o[27] -= 1
    if o[27] & 0x80:
        o[0], o[18], o[10] = 2, 0, 0x2F


def car_flight(ram, r, i, rom):
    """cr_crash_flight: the race on, the flight and the speed slowed; on the screen
    the collisions, the object to its depth's list (pl_add)."""
    o = Slot(ram, r['iy'])
    if not b_(ram, 0xC251):
        car_flight_step(ram, o)
        car_slow(ram)
    if car_glance(ram, r, i, rom, o):
        ram_call(ram, 'pl_add', r['iy'], i)
    return {}


def car_hop(ram, r, i, rom):
    """cr_crash_hop: the race on, at its start up at the speed's low byte's top
    nibble, the speed 0; falling to #BF (the fall as the flight's), then
    the wait of 16, back to 2; x and the sprite."""
    o = Slot(ram, r['iy'])
    if not b_(ram, 0xC251):
        if not o.flag(7):
            o.on(7)
            o[14] = -(b_(ram, 0xC14A) >> 4)
            put_w(ram, 0xC14A, 0)
        if not o.flag(0):
            o[14] += 2
            o[4] += o[14]
            if not o[14] & 0x80 and o[4] >= 0xBF:
                o[4], o[27] = 0xBF, 0x0F
                o.on(0)
        else:
            o[27] -= 1
            if o[27] & 0x80:
                o[0], o[18] = 2, 0
    car_sprite(ram, r, i, o)
    return {}


# --- the road's geometry ----------------------------------------------
def bank_b(rom, bank, p):
    """The byte at the logic's address p with bank in the window
    ($8000-$BFFF); the image's first 32K as they are."""
    return rom[p] if p < 0x8000 else rom[bank * 0x4000 + p - 0x8000]


def reached(ram, d):
    """The distance run (v_distance, 16 bits) at d or past it."""
    return word_at(ram, 0xC1A9) >= d


def geo_pair(ram, rom, p):
    """A pair at p (the shape, the horizon's row): v_horizon_row, v_shape_next the next
    (its shape #FF: v_shape_seq 0), x moved off the middle by the old delta less
    the new, v_shape_delta, the shape's record and depth table, v_masks_redo."""
    shape, row = rom[p], rom[p + 1]
    put(ram, 0xC246, bytes([row]))
    put_w(ram, 0xC214, p + 2)
    if rom[p + 2] == 0xFF:
        put(ram, 0xC20F, b'\x00')
    new = rom[0x48CF + shape]
    shift = (b_(ram, 0xC216) - new) & 0xFF
    shift -= (shift & 0x80) << 1
    x = word_at(ram, 0xC1E5)
    if (x + 0x30) & 0xFF >= 0x60:
        put_w(ram, 0xC1E5, x + shift if x & 0x8000 else x - shift)
    put(ram, 0xC216, bytes([new]))
    geo_shape(ram, rom, shape)


def geo_shape(ram, rom, shape):
    put(ram, 0xC1B4, bytes([shape]))
    rec = 0x4A74 + 16 * shape
    put(ram, 0xC192, bytes(rom[rec:rec + 16]))
    put_w(ram, 0xC1B5, 0xB680 + 96 * shape)
    put(ram, 0xC1B7, b'\xFF')


def shapes(ram, r, i, rom):
    """gs_step: with no sequence running, the shape list's next record once
    there: a graphics set (sequence 0) or a sequence's first pair; with one
    running, its next pair 2 on, each pair v_shape_repeats times over."""
    if not b_(ram, 0xC20F):
        p = word_at(ram, 0xC20D)
        d = bank_b(rom, 3, p) | bank_b(rom, 3, p + 1) << 8
        if not reached(ram, d):
            return {}
        s, v = bank_b(rom, 3, p + 2), bank_b(rom, 3, p + 3)
        put(ram, 0xC20F, bytes([s]))
        put_w(ram, 0xC20D, p + 4)
        if not s:
            return {'set': v}
        put(ram, 0xC210, bytes([v, v]))
        put_w(ram, 0xC212, d + 2)
        t = 0x48E3 + (2 * s & 0xFF)
        geo_pair(ram, rom, rom[t] | rom[t + 1] << 8)
        return {}
    d = word_at(ram, 0xC212)
    if not reached(ram, d):
        return {}
    put_w(ram, 0xC212, d + 2)
    left = b_(ram, 0xC211)
    if left:
        put(ram, 0xC211, bytes([left - 1]))
        return {}
    put(ram, 0xC211, bytes([b_(ram, 0xC210)]))
    geo_pair(ram, rom, word_at(ram, 0xC214))
    return {}


def flat(ram, r, i, rom):
    """gs_flat_road: shape 0, the horizon's row 4, no sequence running."""
    put(ram, 0xC20F, b'\x00')
    put(ram, 0xC246, b'\x04')
    geo_shape(ram, rom, 0)
    return {}


def curves(ram, r, i, rom):
    """cv_step: the physics list's next record once there (the way, turned on
    the fork's other road; the sharpness; the next record's way), then the
    profile: a sequence's next, or the profile list's next record (#FF the
    course's end; else a sequence's first profile)."""
    p = word_at(ram, 0xC1E3)
    if reached(ram, bank_b(rom, 3, p) | bank_b(rom, 3, p + 1) << 8):
        way = bank_b(rom, 3, p + 2)
        if b_(ram, 0xC1F9) and way:
            way = 2 if way == 1 else 1        # (2 and up 1: the routine's dec a on its 2)
        put(ram, 0xC1E1, bytes([way, bank_b(rom, 3, p + 3)]))
        put_w(ram, 0xC1E3, p + 4)
        put(ram, 0xC1FA, bytes([bank_b(rom, 3, p + 6)]))
    if b_(ram, 0xC1A3) & 0x80:
        d = word_at(ram, 0xC1AB)
        if not reached(ram, d):
            return {}
        put_w(ram, 0xC1AB, d + 2)
        curve_profile(ram, rom, word_at(ram, 0xC1A4))
        return {}
    p = word_at(ram, 0xC1A6)
    d = bank_b(rom, 3, p) | bank_b(rom, 3, p + 1) << 8
    if not reached(ram, d):
        return {}
    put_w(ram, 0xC1AB, d + 2)
    put_w(ram, 0xC1A6, p + 3)
    s = bank_b(rom, 3, p + 2)
    if s == 0xFF:
        put(ram, 0xC1A8, b'\x00\x00\x00')
        put_w(ram, 0xC1A6, rom[0x4FAA] | rom[0x4FAB] << 8)  # (stage 0's lists, the set's: the image's
        put_w(ram, 0xC1E3, rom[0x4FB0] | rom[0x4FB1] << 8)  # literals in cv_profile+21, as course_data.asm's)
        return {}
    put(ram, 0xC1A3, bytes([0xFE | s >> 7]))
    t = 0xBEF4 + (s & 0x7F)
    curve_profile(ram, rom, bank_b(rom, 5, t) | bank_b(rom, 5, t + 1) << 8)
    return {}


def curve_profile(ram, rom, p):
    """A profile at bank 5's p: #FF the sequence's end; else its 80 bytes
    into v_profile_end down, negated with v_profile_seq's bit 0."""
    put_w(ram, 0xC1A4, p + 1)
    n = bank_b(rom, 5, p)
    if n == 0xFF:
        put(ram, 0xC1A3, b'\x00')
        return
    neg = b_(ram, 0xC1A3) & 1
    for k in range(80):
        v = bank_b(rom, 5, 0x8000 + 80 * n + k)
        put(ram, 0xCA4F - k, bytes([-v & 0xFF if neg else v]))


def background(ram, r, i, rom):
    """cv_bg_scroll: $C1B0-$C1B2's 18 bits plus the push (v_curve_push, signed)."""
    v = word_at(ram, 0xC1B0) | (b_(ram, 0xC1B2) & 3) << 16
    push = word_at(ram, 0xC1AE)
    push -= (push & 0x8000) << 1
    v = (v + push) & 0x3FFFF
    put_w(ram, 0xC1B0, v)
    put(ram, 0xC1B2, bytes([v >> 16]))
    return {}


# --- the stages and their colours --------------------------------------
STAGE_LISTS = 0x5230        # (stage_table: per stage its four lists' places, 8 bytes)
STAGE_OBJS = 0x52B0         # (stage_panoramas: per stage its objects' 5 bytes)
STAGE_FADES = 0x52FB        # (stage_fades: per old stage and side its fade's palettes, a word)
STAGE_COUNT = 0x5323        # (stage_route_codes: per stage the stages counted)
STAGE_TIMES = 0x5332        # (stage_time_traffic: per difficulty and stage the time's extension, the lanes)


def rom_w(rom, p):
    return rom[p] | rom[p + 1] << 8


def stage_lists(ram, r, i, rom):
    """stage_lists: the stage's (v_stage) four lists' places (the profiles, the
    physics, the objects, the shapes), the distance 0, v_fork and v_fork_way 0,
    the background's scroll #00:0007:00."""
    p = STAGE_LISTS + (8 * b_(ram, 0xC1F6) & 0xFF)
    for k, a in enumerate((0xC1A6, 0xC1E3, 0xC202, 0xC20D)):
        put_w(ram, a, rom_w(rom, p + 2 * k))
    put(ram, 0xC1A8, b'\x00\x00\x00')
    put(ram, 0xC1F8, b'\x00\x00')
    put(ram, 0xC1B0, b'\x00\x07\x00')
    return {}


def stage_objects(ram, r, i, rom):
    """stage_objects: the stage's (v_stage) objects: $C1FC-$C200 its 5 bytes."""
    p = STAGE_OBJS + (5 * b_(ram, 0xC1F6) & 0xFF)
    put(ram, 0xC1FC, bytes(rom[p:p + 5]))
    return {}


def stage_time(ram, r, i, rom):
    """stage_time: the time (v_time, BCD) plus the stage's extension by the
    difficulty (v_difficulty's bits 0-1), #99 at most; v_time_redraw #FF; the lanes
    (v_spawn_wait, v_spawn_period) the byte after it."""
    k = (2 * b_(ram, 0xC1F6) + 32 * (b_(ram, 0xDE27) & 3)) & 0xFF
    t, lanes = rom[STAGE_TIMES + k], rom[STAGE_TIMES + k + 1]
    s = time_add(b_(ram, 0xDE01), t)
    put(ram, 0xDE00, bytes([0xFF, s]))
    put(ram, 0xC219, bytes([lanes, lanes]))
    return {}


def time_add(a, b):
    """a + b in BCD (an add and its daa: the low digit put right past 9 or
    by the half carry, the high past #99 or by the carry, which then
    stays): #99 where it carries."""
    s = a + b
    half = (a & 0xF) + (b & 0xF) > 0xF
    if s > 0xFF or (s & 0xFF) > 0x99:
        return 0x99
    s &= 0xFF
    return (s + 6) & 0xFF if half or (s & 0xF) > 9 else s


def stage_step(ram, r, i, rom):
    """stage_step: by v_fork the stage's part (0 the stage, 1-2 the fork's
    straight, 3 the fork taken, 4 to the checkpoint, 5 and up its gate),
    each once the distance run is at its own (#079C, #3F, #A0, #16A)."""
    st = b_(ram, 0xC1F8)
    lv = b_(ram, 0xC11D)
    if st == 0:
        if not reached(ram, 0x079C) or b_(ram, 0xC1D7):
            return {}
        put(ram, 0xC1F8, b'\x01')
        put(ram, 0xC1A8, b'\x00\x00\x00')
        put_w(ram, 0xC1A6, rom_w(rom, 0x504D))      # (the fork's lists: stage_step's literals)
        put_w(ram, 0xC1E3, rom_w(rom, 0x5053))
        flat(ram, r, i, rom)
        put(ram, 0xC226 + (2 * lv & 0xFF), b'\xFF')      # (2 x the level in 8 bits)
        if lv == 4:
            put(ram, 0xC360, b'\x00')
            put(ram, 0xC380, b'\x00')
            put(ram, 0xC242, b'\x01')
            put_w(ram, 0xC248, 0xFFFF)
            put_w(ram, 0xDE07, word_at(ram, 0xDE03) + word_at(ram, 0xDE07))
        return {}
    if st < 3:
        if not reached(ram, 0x3F):
            return {}
        right = b_(ram, 0xC1E6) >> 7
        put(ram, 0xC1F8, bytes([3, right]))
        put(ram, 0xC380 if right else 0xC360, b'\x00')
        put(ram, 0xC227 + (2 * lv & 0xFF), bytes([0xFE + right]))
        return {}
    if st == 3:
        if not reached(ram, 0xA0):
            return {}
        out = {}
        if b_(ram, 0xC242):
            put(ram, 0xC24C, b'\xFF')
        else:
            old, side = b_(ram, 0xC1F6), b_(ram, 0xC1F9)
            if lv + 1 >= 5:
                new, old, side = 0, 0, 0
            else:
                new = (lv + 1 + side + old) & 0x0F
            put(ram, 0xC1F6, bytes([new]))
            out = {'set': new + 2}
            p = rom_w(rom, STAGE_FADES + (2 * (2 * old + side) & 0xFF))
            put(ram, 0xC21F, bytes([bank_b(rom, 5, p)]))
            put_w(ram, 0xC220, p + 1)
            stage_objects(ram, r, i, rom)
        put(ram, 0xC1F8, b'\x04')
        return out
    if st == 4:
        if not reached(ram, 0x016A):
            return {}
        put(ram, 0xC222, b'\xFF')
        put_w(ram, 0xC3A0, 0x000B)
        put(ram, 0xC1F8, b'\x05')
        return {}
    if b_(ram, 0xC300) or b_(ram, 0xC3A0):
        return {}
    stage_lists(ram, r, i, rom)
    stage_time(ram, r, i, rom)
    st6 = b_(ram, 0xC1F6)
    put(ram, 0xC225, bytes([(b_(ram, 0xC225) + rom[STAGE_COUNT + st6]) & 0xFF]))
    lap_t = word_at(ram, 0xDE03)
    put_w(ram, 0xDE05, lap_t)
    put_w(ram, 0xDE07, lap_t + word_at(ram, 0xDE07))
    put_w(ram, 0xDE03, 0)
    put(ram, 0xC11D, bytes([lv + 1 if lv + 1 < 5 else 0]))
    put(ram, 0xC222, b'\x01')
    put(ram, 0xC000, b'\x85')
    return {'ix': lap(ram, r, i, rom)['ix']}   # (the lap's time shown; A, F, BC, DE, HL the caller's: cv_step
                                                # next loads its own)


def phase(ram, r, i, rom):
    """ph_step: a stage's fading colours (v_fade_count their count): one less, at a
    multiple of 8 the next 6 of bank 5 (v_fade_next: the sky's, the ground's, the
    road's $C21B-$C21E) and the band's phase; else the band's phase
    (ph_add: v_band_phase plus 3 x the speed, its high byte 0-5) unless standing."""
    n = b_(ram, 0xC21F)
    if n:
        n -= 1
        put(ram, 0xC21F, bytes([n]))
        if not n & 7:
            p = word_at(ram, 0xC220)
            put(ram, 0xC21B, bytes(bank_b(rom, 5, p + 2 + k) for k in range(4)))
            put_w(ram, 0xC220, p + 6)
            band(ram)
            return {}                   # (the sky's colour natively stage_sky's, an
                                        # expect of logic_diff.py's)
    if word_at(ram, 0xC14A):
        band(ram)
    return {}


def band(ram):
    v = (3 * word_at(ram, 0xC14A) + word_at(ram, 0xC14C)) & 0xFFFF
    if v >> 8 >= 6:
        v -= 0x600
    put_w(ram, 0xC14C, v)


def road_colours(ram, r, i, rom):
    """stage_road_colours: hl a stage's record (bank 10's, 6 bytes): $C21B-$C21E its
    bytes +2-+5; hl past it."""
    p = r['hl']
    put(ram, 0xC21B, bytes(bank_b(rom, 10, p + 2 + k) for k in range(4)))
    return {'hl': (p + 6) & 0xFFFF}


# --- the scroll table and the row masks --------------------------------
def scroll_product(ram):
    """The shape's slope (v_shape_slope) times x across the road (v_car_x_drawn, signed),
    bits 8-31: a line's step of the sum."""
    x = word_at(ram, 0xC1E9)
    p = word_at(ram, 0xC19D) * (x - 0x10000 if x >> 15 else x)
    return (p & 0xFFFFFFFF) >> 8


def scroll_lines(ram, at, ways, n, step):
    """A table of n lines from at (its page's, by its low byte): the sum
    (24 bits) a step on each line, its bits 8-23 plus the line's profile
    byte (signed; negated where ways(k)), the profile's place a byte on
    each line and one more where the fraction (v_shape_profile_frac on, v_shape_profile_step a line)
    carries."""
    acc, place, frac = 0, 0, b_(ram, 0xC1A0)
    for k in range(n):
        acc = (acc + step) & 0xFFFFFF
        p = b_(ram, (0xCA00 + place) & 0xFFFF)
        if ways(k):
            p = -p & 0xFF
        v = ((acc >> 8) + (p - 0x100 if p >> 7 else p)) & 0xFFFF
        lo = at & 0xFF00 | (at + 2 * k) & 0xFF
        put(ram, lo, bytes([v & 0xFF]))
        put(ram, at & 0xFF00 | (lo + 1) & 0xFF, bytes([v >> 8]))
        frac += b_(ram, 0xC19F)
        place += 1 + (frac >> 8)
        frac &= 0xFF


def scroll(ram, r, i, rom):
    """tb_build: the scroll table: v_shape_lines lines (0: 256) from v_shape_scroll; the
    profile the other way on the other road (v_fork_way not 0); on the fork's
    straight (v_fork 1, 2) both roads, v_shape_scroll's table the lines in turn as
    it is and the other way, the page after's the other way first."""
    step = scroll_product(ram)
    n = b_(ram, 0xC193) or 256
    at = word_at(ram, 0xC197)
    if b_(ram, 0xC1F8) in (1, 2):
        scroll_lines(ram, at, lambda k: k & 1, n, step)
        scroll_lines(ram, (at + 0x100) & 0xFFFF, lambda k: not k & 1, n, step)
    else:
        other = b_(ram, 0xC1F9) != 0
        scroll_lines(ram, at, lambda k: other, n, step)
    return {}


def row_masks(ram, r, i, rom):
    """rm_build: the row masks (natively mask_rows: logic_diff.py's
    masks_expected; its rows' tiles the display's): of the logic's
    variables v_masks_redo alone, 0 where it wasn't (a new shape's rows
    taken)."""
    if b_(ram, 0xC1B7):
        put(ram, 0xC1B7, b'\x00')
    return {}


def ram_step(ram, t, iy, i):
    """An object's step, its type t's (the objects' table's), IY the slot:
    the reference's (ref_step), its pages' and its sprite table's bytes
    into ram."""
    return ref_step(ram, t, iy, i)


def object_loop(ram, r, i, rom):
    """ob_loop: the sprite table's next places v_sat_y_next v_sat (its y's), v_sat_x_next
    v_sat_x (its x's and tiles); then each slot k 0-15 (v_slots + 32 k) in
    turn: its type t, +0's bits 0-6, 0 none, else its step, its type's
    (ram_step), IY the slot (each from the RAM the one before left); then
    #D0 at v_sat_y_next's place as the
    steps left it.  B 0, C as given, DE #20, HL v_sat_y_next's, IY v_after_slots (past the
    slots)."""
    put_w(ram, 0xC117, 0xC600)
    put_w(ram, 0xC119, 0xC680)
    for k in range(16):
        slot = 0xC300 + 32 * k
        t = b_(ram, slot) & 0x7F
        if t:
            ram_step(ram, t, slot, i)
    end = word_at(ram, 0xC117)
    put(ram, end, b'\xD0')
    return {'bc': r['bc'] & 0xFF, 'de': 0x20, 'hl': end, 'iy': 0xC500}


def slot_clear(ram, r, i, rom):
    """ob_slot_clear: an object's slot (IY) cleared, its bytes 1-31 0, +0 (the
    type) kept; HL the slot's +31."""
    put(ram, r['iy'] + 1, bytes(31))
    return {'hl': r['iy'] + 31}


STEP13 = {'score_add': score, 'clock_tick': clock, 'lap_time': lap, 'bonus_step': bonus, 'lap_shown': lap_shown,
          'rk_digits': digits, 'rk_put': tiles, 'rk_time': goal_time,  # (and the ranking's arithmetic;
          'cd_lights': lights, 'cd_flagman': flagman,                    # the lights, the flagman;
          'goal_step': goal, 'en_mover': mover,                        # the goal, the endings' objects;
          **{label: ending_object(label) for label in ld.OBJECTS},
          'tc3_start': traffic_new(0xC206, 0xC208, 0x24, 0x1C),   # the traffic, the collisions, the
          'tc4_start': traffic_new(0xC207, 0xC20A, 0x2D, 0x25),   # spawners)
          'tc3_step': traffic_step('pr_car3', 0xC206), 'tc4_step': traffic_step('pr_car4', 0xC207),
          'tc_touch': touch, 'col_check': collide, 'spawn_roadside': roadside, 'spawn_traffic': spawner,
          'ro_sign_left': ro_sign('pr_roadside_left', 0x2E), 'ro_sign_right': ro_sign('pr_roadside_right', 0x34),   # the roadside objects,
          'ro_grid_left': ro_grid('pr_roadside_left'), 'ro_grid_right': ro_grid('pr_roadside_right'),               # the gate's flags)
          'ro_gate_wait': fork_gate, 'ro_checkpoint': checkpoint, 'ro_arch_mark': arch_mark, 'ro_arch_start': arch_new, 'ro_arch_step': arch,
          'ro_timeup_start': time_up_new, 'ro_timeup_step': time_up, 'ro_logo_start': logo_new, 'ro_logo_step': logo,
          'ro_gate_or_arches': gate_flags_arches, 'ro_masks_again': gate_flags_masks,
          **{label: project(label) for label in ld.PROJ},                  # the projection, the
          'pl_add': lists_put, 'pl_sprites': lists_draw,                         # depth lists, the sprite output)
          'sat_out': sprite_out, 'sat_out game over': sprite_out,
          'en_init': engine_start, 'en_step': engine_step,                     # the engine
          'st_steer': steer,                                                  # the steering
          'cr_start': car_start(2, 0x2F), 'sm_start': car_start(0x1A, None),       # the car's
          'cr_step': car_drive, 'sm_step': car_smoke, 'cr_bump': car_bump,       # objects
          'cr_second_spin': car_spin(False), 'cr_crash_spin': car_spin(True), 'cr_crash_flight': car_flight, 'cr_crash_hop': car_hop,
          'gs_step': shapes, 'gs_flat_road': flat, 'cv_step': curves, 'cv_step end': curves, 'cv_bg_scroll': background,   # the road's
                                                                                   # geometry
          'stage_step': stage_step, 'stage_lists': stage_lists, 'stage_objects': stage_objects,     # the stages
          'stage_time': stage_time, 'ph_step': phase, 'stage_road_colours': road_colours,           # and their colours
          'tb_build': scroll, 'rm_build': row_masks,                                   # the scroll
                                                                                 # table and the row masks
          'ob_loop': object_loop, 'ob_loop game over': object_loop, 'ob_slot_clear': slot_clear}   # the
                                                                                 # object loop, a slot cleared
SAT_TOO = ('sat_out', 'sat_out game over', 'pl_sprites', 'ob_loop', 'ob_loop game over')     # (the sprite table compared
                                                                                 # too: their contract's)
SPRITES = tuple((a, a + 2) for a in ld.PTR_SAT)    # (the sprite writer's, sat_out's: the sprite table's ends,
                                                   # no part of an object's contract)
OBJECT_LABELS = set(ld.OBJECTS)
DISPLAY = {'lap_shown': ((0xD400, 0xDA00),),   # (the banner's tiles: the display's, no part of the contract;
           'goal_step': ((0xC122, 0xC148),     # the goal's: the sprites' stream's queue, the set's script
                     (0xD500, 0xDA00)),    # copied there (compared as the set asked), the ending's road;
           'ro_gate_or_arches': ((0xD400, 0xDA00),),   # the gate's and the arches' tiles: the display's, in the
           'ro_masks_again': ((0xD400, 0xDA00),),   # ranking's page; the shapes' set's queue, as the goal's; the
           'gs_step': ((0xC122, 0xC148),),   # background's tiles, its name table's copy there; the next
           'cv_bg_scroll': ((0xD400, 0xDA00),),   # stage's set's queue, as the shapes')
           'stage_step': ((0xC122, 0xC148),),
           'rm_build': ((0xD400, 0xDA00),)}   # (and the row masks' tiles, the display's, as the gate's)

MODELS = {'math_mul8': mul8, 'math_mul16': mul16, 'math_mul16_signed': lambda r: smul(r, True), 'math_mul16_by_signed': lambda r: smul(r, False),
          'math_div8': div8, 'math_div16': div16, 'math_div16_signed': sdiv}


# --- the build's routines, the reference's callees ---------------------------------
MARK = ld.CPC_AT[0] + 0xA0              # (ref_call's trampoline's mark: in the stubs' area, past the chain's
                                        # place, before the registers')
BY_NAME = {}                            # (a routine's name: logic_diff.py's Routine, its
for _rt in ld.ROUTINES.values():        # first)
    BY_NAME.setdefault(_rt.ref_name, _rt)
SEEDS = dict(ld.SEEDS, **{'rk_place ($1BDF-$1C01)': 104, 'rk_new ($1C2D-$1C93)': 105,
                          'mus_code ($138E-$13A9: the first code)': 106,
                          'mus_code ($13E5-$1400: the second code)': 107})
                                        # (the cases' seeds: logic_diff.py's, the slices' their own;
                                        # the registers of a callee the reference runs:
REG_SEED, TYPE_SEED = 100000, 200000    # REG_SEED + its routine's, TYPE_SEED + an object's type)
NATIVE_DISPLAY_SAT = ('ob_loop game over',)    # (its callee the reference's, the native's GAME OVER already)


def stage_of(g, ram):
    """The stage whose lists ram's race holds (v_object_list's: logic_diff.py's
    'auto'), or None."""
    ram64 = bytearray(0x10000)
    ram64[0xC000:0xE000] = ram
    return g.map.stage_of(ram64)


def take_back(ram, after, g, stage, sat=False):
    """A run's result (Game.run's: in the logic's addresses) into ram (8 KB)
    at the places it gave back (the sprite table only where sat), the depth
    lists' slots as the logic's addresses (the native's pl_add puts its
    own)."""
    for lo, at, n in g.places(stage is not None):
        if lo == ld.SAT[0] and not sat:
            continue
        ram[lo - 0xC000:lo - 0xC000 + n] = after[lo:lo + n]
    for d in range(0x30):
        for k in range(1, 8):
            a = 0xE00 + 16 * d + 2 * k
            w = ram[a] | ram[a + 1] << 8
            if native(0xC300) <= w <= native(0xC4FF):
                w += 0xC300 - native(0xC300)
                ram[a], ram[a + 1] = w & 0xFF, w >> 8


def ref_call(ram, name, iy, i):
    """ram_call's twin: the reference's routine named name, from the same
    trampoline in the native's stubs' area (MARK:
    the projection's return from its caller off the screen); its pages into
    ram; -> whether it returned."""
    g, rt = CALLEES['game'], BY_NAME[name]
    nat = g.sym[rt.native]
    at = ld.CPC_AT[0] + ld.CHAIN_AT
    code = bytes([0xAF, 0x32, MARK & 0xFF, MARK >> 8,                    # xor a : ld (mark),a
                  0xCD, (at + 9) & 0xFF, (at + 9) >> 8, 0xC9, 0x00,      # call p : ret
                  0xCD, nat & 0xFF, nat >> 8,                            # p: call the routine
                  0x3E, 0x01, 0x32, MARK & 0xFF, MARK >> 8, 0xC9])       # ld a,1 : ld (mark),a : ret
    stage = stage_of(g, ram)
    after = g.run(at, bytes(ram), ld.regs(random.Random(REG_SEED + SEEDS[name]), iy=native(iy)), i, stage,
                  rt.allow, code,
                  sets=rt.sets, scrub=rt.scrub)[0]
    take_back(ram, after, g, stage)
    return g.c.read_ram(MARK, 1)[0] == 1


def ref_step(ram, t, iy, i):
    """ram_step's twin: an object's step the reference's, its type t's
    handler in the native's own obj_types table; its pages and its sprite
    table into ram."""
    g = CALLEES['game']
    p = g.sym['obj_types'] + 2 * t - 2
    stage = stage_of(g, ram)
    after = g.run(g.base[p] | g.base[p + 1] << 8, bytes(ram), ld.regs(random.Random(TYPE_SEED + t), iy=native(iy)), i,
                  stage, ld.OBJ_ALLOW)[0]
    take_back(ram, after, g, stage, sat=True)


def ours_rom(nb, setdir):
    """The models' ROM: the set's image (setimage.py's: the courses' data,
    the tables, the depths, the layouts, the times, the high scores),
    frozen.py's points (bank 2's $BFA0), the set's physics' and traffic's
    numbers at their places (physics.py's and traffic.py's places: of_set,
    cross/'s without the set's texts); 0 elsewhere (the SLICES' code, not run, and
    states.asm's codes, which only they read: build_rom puts the build's)."""
    import frozen
    img = bytearray(open(os.path.join(nb, 'set.img'), 'rb').read())
    pts = frozen.points()
    img[0xBFA0:0xBFA0 + len(pts)] = pts                 # (bank 2's $BFA0, headerless)
    for at, data, _ in physics.places(physics.of_set(setdir)) + traffic.places(traffic.of_set(setdir)):
        img[at:at + len(data)] = data
    return bytes(img)


def compare_native(name, rt, want, got, res, places, xl):
    """The build's result (native_side's: in the logic's addresses) against
    the model's (want, got): the differences, the routine's own display
    left out, the registers its skip names not compared, a pointer register
    at its native place."""
    after, out = res[0], res[1]
    disp = tuple(DISPLAY.get(name, SPRITES if name in OBJECT_LABELS else ())) + tuple(rt.display)
    diff = []
    for lo, _, ln in places:
        if lo == ld.SAT[0] and name not in SAT_TOO:
            continue
        for a in range(lo, lo + ln):
            if after[a] != want[a - 0xC000] and not any(d0 <= a < d1 for d0, d1 in disp):
                if ld.DEPTH_LISTS[0] <= a < ld.DEPTH_LISTS[1] and (a & 15) >= 2 and \
                        ld.same_word(ld.word(want, (a & ~1) - 0xC000), after[a & ~1] | after[(a & ~1) + 1] << 8):
                    continue
                diff.append(f'${a:04X} {after[a]:02X}/{want[a - 0xC000]:02X}')
    for k, v in got.items():
        if k in rt.skip:
            continue
        nv = out['af'] >> 8 if k == 'a' else out[k]
        if nv != v and not ((k in rt.ptrs or k in rt.outs) and native(v) == nv) and not (xl and k in xl and
                                                                                         nv == xl[k](v)):
            diff.append(f'{k} {nv:04X}/{v:04X}')
    return diff


# the slices: each of SLICES' models against the build's own routine that
# does its stretch (rk_place and rk_new; mus_code1 and mus_code2 behind
# their callers' `or a : call nz`, from a trampoline that does the same),
# the flow's pointers (v_name_entry, v_name_image: native places in the
# build's pages; v_code_due into the codes' table, states.asm's
# mus_code2_presses) taken to the native's places before and back to the
# logic's after, the codes' 9 bytes the build's at their place in the
# models' ROM for the model (data read by both, as the set's image is)
SLICE_NATIVE = {'rk_place ($1BDF-$1C01)': ('rk_place', False),
                'rk_new ($1C2D-$1C93)': ('rk_new', False),
                'mus_code ($138E-$13A9: the first code)': ('mus_code1', True),
                'mus_code ($13E5-$1400: the second code)': ('mus_code2', True)}
CODES = (0x14F2, 9)                     # (the codes' table: its place in the models' ROM)


def to_ram(p):
    for lo, hi, at in PAGES + FLOW_PAGES:
        if at <= p < at + hi - lo:
            return p + lo - at
    return p


def to_native(p):
    for lo, hi, at in PAGES + FLOW_PAGES:
        if lo <= p < hi:
            return p - lo + at
    return p


def build_rom(game, nb, setdir):
    """The models' ROM (ours_rom) and the codes' table the build's at its
    place there (the slices' models read it)."""
    rom = bytearray(ours_rom(nb, setdir))
    d = game.sym['mus_code2_presses']
    rom[CODES[0]:CODES[0] + CODES[1]] = game.base[d:d + CODES[1]]
    return bytes(rom)


def routine_cases(name, base, snaps):
    """name's cases (logic_diff.py's quick ones, math_random every
    61st state, a slice logic_spec.py's own), each as its runner takes it."""
    rng = random.Random(SEEDS[name])        # (by the name)
    if name in MODELS:
        return list(ld.ROUTINES[name].cases(bytes(0x1FFD) + bytes([0, 1, 2]), rng, True, None))
    if name == 'math_random':
        return [(s, rng.randrange(256), ld.regs(rng)) for s in list(range(0, 0x10000, 61)) + [0x733C, 0xFFFF]]
    if name in SLICES:
        return list(SLICES[name][1](base, rng, True))
    return list(ld.ROUTINES[name].cases(base, rng, True, snaps))


def run_case(game, name, case, rom):
    """One case of name's model against the build's routine (game): the
    differences (the harness's stray writes among them: Game.run's extra,
    every write outside the places compared, the extra banks and the RAM
    configuration as logic_diff.py checks them), [] if none; -> (what,
    differences)."""
    if name in MODELS:
        rt = ld.ROUTINES[name]
        what, r_, regs, i, _ = case
        res = ld.native_side(game, rt, (what, r_, regs, i, None))[0]
        out, want = res[1], MODELS[name](regs)
        diff = [f'{k} {out[k]:04X}/{want[k]:04X}' for k in ('af', 'bc', 'de', 'hl')
                if k[0] not in rt.skip and k not in rt.skip and
                (out[k] >> 8 if k == 'af' else out[k]) != (want[k] >> 8 if k == 'af' else want[k])]
        return what, diff + list(res[3])
    if name == 'math_random':
        s, i, regs = case
        after, out, _, extra = ld.native_side(game, ld.ROUTINES['math_random'], (
            '', ld.poke(bytes(0x1FFD) + bytes([0, 1, 2]), 0xC10C, s.to_bytes(2, 'little')), dict(regs), i,
            None))[0]
        ns, a = lfsr(s, i)
        diff = [] if after[0xC10C] | after[0xC10D] << 8 == ns and out['af'] >> 8 == a and \
            out['hl'] == regs['hl'] else ['the native\'s differs from the model']
        return f'v_random {s:04X}, R {i:02X}', diff + list(extra)
    if name in SLICES:
        return run_slice(game, name, case, rom)
    rt = ld.ROUTINES[name]
    what, ram, regs, i, *more = case
    stage = more[0] if more else None
    if stage == 'auto':
        stage = stage_of(game, ram)
    res, places, _, xl, _ = ld.native_side(game, rt, (what, ram, regs, i, stage))
    n_set = game.set                            # (before a disc routine's home, which clears it)
    if rt.disc:
        game.home()
    ram_in = rt.ram_in and name not in NATIVE_DISPLAY_SAT
    want = bytearray(rt.ram_in(ram) if ram_in else ram)    # (the other image by design: the model's,
    got = STEP13[name](want, regs, i, rom)                  # its poked bytes the native's again)
    if ram_in:
        alt = rt.ram_in(ram)
        for a in range(0x2000):
            if alt[a] != ram[a] and want[a] == alt[a]:
                want[a] = ram[a]
    m_set = got.pop('set', None) if name in ('goal_step', 'gs_step', 'stage_step') else None
    diff = compare_native(name, rt, want, got, res, places, xl) + list(res[3])
    if name in ('goal_step', 'gs_step', 'stage_step') and m_set != n_set:
        diff.append(f'the set asked: the native\'s {n_set}, the model\'s {m_set}')
    return what, diff


def run_slice(game, name, case, rom):
    """A slice's case against the build's routine (SLICE_NATIVE): every byte
    of the pages and the sprite table, B (rk_place's place) and the stray
    writes compared."""
    what, ram, regs, i = case
    label, behind = SLICE_NATIVE[name]
    d = game.sym['mus_code2_presses']
    r = bytearray(ram)
    if behind:                                  # (the code's pointer: into the build's mus_code2_presses table)
        p = r[0x264] | r[0x265] << 8
        r[0x264:0x266] = (d + p - CODES[0]).to_bytes(2, 'little')
    for a in (0xC230, 0xC237):
        q = to_native(r[a - 0xC000] | r[a - 0xBFFF] << 8)
        r[a - 0xC000:a - 0xC000 + 2] = q.to_bytes(2, 'little')
    if behind:                                  # (or a : ret z : jp mus_codeN: its caller's `or a : call nz`)
        at, code = ld.CPC_AT[0] + ld.CHAIN_AT, bytes([0xB7, 0xC8, 0xC3]) + game.sym[label].to_bytes(2, 'little')
    else:
        at, code = game.sym[label], b''
    try:
        after, out, _, extra = game.run(at, bytes(r), dict(regs), i, None, (), code)
    except RuntimeError as e:
        game.reboot()
        return what, [str(e)]
    if behind:
        q = ld.word(after, 0xC264)
        if d <= q <= d + CODES[1]:
            q += CODES[0] - d
        after[0xC264:0xC266] = q.to_bytes(2, 'little')
    for a in (0xC230, 0xC237):
        after[a:a + 2] = to_ram(ld.word(after, a)).to_bytes(2, 'little')
    want = bytearray(ram)
    got = SLICES[name][0](want, regs, i, rom)
    diff = [f'${a:04X} {after[a]:02X}/{want[a - 0xC000]:02X}' for lo, _, ln in game.places(False)
            for a in range(lo, lo + ln) if after[a] != want[a - 0xC000]]
    diff += [f'B {out["bc"] >> 8:02X}/{v:02X}' for v in got.values() if out['bc'] >> 8 != v]
    return what, diff + list(extra)


def setup(nb, *rest):
    """The machines and inputs from the arguments: (the build's Game,
    the models' ROM, the base image, the snapshots, the callees' words)."""
    rec = next((a[6:] for a in rest if a.startswith('--rec=')), None)
    setdir = next((a[6:] for a in rest if a.startswith('--set=')), None)
    refdir = next((a[6:] for a in rest if a.startswith('--ref=')), None) or reference.default()
    if not rec or not setdir:
        raise SystemExit('logic_spec.py: --rec=DIR (the reference\'s recordings: logic_diff.py\'s) and --set=DIR '
                         '(the course set)')
    ld.NB, ld.REC, ld.SET_DIR = nb, rec, setdir     # (the cases: logic_diff.py's)
    game = ld.Game(os.path.join(nb, '..', 'crosscountry.dsk'), os.path.join(nb, 'core.sym'), ref=True)
    own = '--callees=own' in rest                   # (the build's own: a set no reference holds)
    if own:
        CALLEES['game'] = ld.Game(os.path.join(nb, '..', 'crosscountry.dsk'), os.path.join(nb, 'core.sym'),
                                  ref=True)
        whose = 'the build'
    else:
        r = reference.Reference(refdir)
        CALLEES['game'] = ld.Game(r.dsk, r.sym, ref=True)
        whose = repr(r)
    snaps = ld.snapshots(os.path.join(nb, 'flow_attract.flow'), lambda ram: ram[0x102] == 5)
    return game, build_rom(game, nb, setdir), snaps[len(snaps) // 2][1], snaps, whose


NATIVE_ORDER = tuple(MODELS) + ('math_random',) + tuple(STEP13) + tuple(SLICES)


def main(nb, *rest):
    game, rom, base, snaps, whose = setup(nb, *rest)
    bad = n = stray = 0
    for name in NATIVE_ORDER:
        for case in routine_cases(name, base, snaps):
            what, diff = run_case(game, name, case, rom)
            n += 1
            if diff:
                bad += 1
                stray += any('changed' in d or 'RAM configuration' in d for d in diff)
                if bad < 20:
                    print(f'  {name} {what}: {", ".join(diff[:6])}')
    print(f'logic_spec.py: the models of the arithmetic and of the logic\'s routines and the {len(SLICES)} SLICES '
          f'(rk_place, rk_new, mus_code1 and mus_code2) against the build\'s own routines '
          f'(their callees {whose}\'s; the harness\'s stray writes compared too), {n} cases, '
          f'{bad} differ' + (f' ({stray} with a stray write)' if bad else ''))
    if bad:
        raise SystemExit(1)
    if '--mutants' in rest:
        random_mutant(game, rom, base, snaps)


def random_branch(game):
    """tc_make's random branch's `and 6` (after its call of math_random), its
    place, or None: a build by speed (TC_BY_SPEED 1) has no such branch."""
    at, prev = game.sym['tc_make'], None
    for _ in range(48):
        if prev == 0xCD and game.base[at:at + 2] == b'\xE6\x06':
            return at
        prev = game.base[at]
        at += z80.decode(game.base, at).length
    return None


def random_mutant(game, rom, base, snaps):
    """The random branch's mutant (the module's words): caught or exit 1."""
    at = random_branch(game)
    if at is None:
        raise SystemExit('logic_spec.py --mutants: tc_make has no random branch (the set\'s models by speed): '
                         'native-test-bare\'s set takes `models random`')
    old = bytes(game.base[at:at + 2])
    game.base[at:at + 2] = b'\xE6\x04'
    caught = n = 0
    try:
        for name in ('tc3_start', 'tc4_start'):
            for case in routine_cases(name, base, snaps):
                n += 1
                caught += bool(run_case(game, name, case, rom)[1])
    finally:
        game.base[at:at + 2] = old
    print(f'  the random branch\'s mutant, tc_make &{at:04X} and 6 -> and 4 (a model 1 or 3 alone): '
          + (f'caught, {caught} of {n} cases (tc3_start, tc4_start)' if caught else f'passed, 0 of {n} cases  <- WRONG'))
    if not caught:
        raise SystemExit(1)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
