#!/usr/bin/env python3
"""A course set's physics: the numbers that make the car drive, as text
in the set's directory (physics.txt; a set without one takes cross/'s,
DEFAULT, the game's own); the native's code takes them as rehost.py
writes them (physics_data.asm's equs and physics_tables.asm's tables),
and logic_spec.py's models, logic_diff.py's cases and mutants and the
racing bot (course_bot.py) so.

  torque  idle I  peak P  rise R  hold H  end E
          the torque by the revs' high word (bank 9's $BDA9, 256 bytes;
          en_step's pedal: the revs up by torque x ratio^2 / 4096): from I at
          revs 0 up as the revs' square to P at R, P to H, then straight
          down to 0 at E, 1 at least
  gears   low L  high T  revs V  first F
          the gears' top speeds (v_top_speed: en_init's and a shift's), L in the
          low gear, T in the high, and the ratios (bank 9's $BD69, 32
          words) that make them: each gear's top where revs V give it at
          its last place (16, 31: a speed is revs x 425 x 9 / 2 / the
          ratio), places 0-16 in even steps from F to the low gear's, 16-31
          on to the high gear's
  start   S
          the start's place at the green light, (S - the torque at the
          revs) / 4
  brakes  step B  fall F
          braking: the speed down by B a step toward the revs' (2 without),
          the revs by F more
  grip    divisor D  ease N
          a bend's push on the car, ($443 / min(radius, 127) - 1) x speed /
          D a step, the push the car feels (v_bend_pull)
          easing toward it by N a step at most (5)

A line a kind, its words in any order, a kind left out cross/'s (each
kind's words all given). check refuses what the game can't take: a
torque under 1 or past 63 (the native's pull doubles the torque twice in
its byte, engine.asm's sla e under speed 20 and again under way: past
63 the native's x 4 wraps, 64's change 0); the torque's peak past the
start's number (a launch at the peak's revs would take place #FF, a
ratio past the table); a start's place past 31 (S less the
least torque over 127: natively (S - t) >> 2 and #3F); a ratio past
#3FFF (the squares' 16 bits); a top under 1 or past #FFFF (ld hl), the
brake's step under 1 or past 255 (the native's ld c,B), its fall not a
multiple of 256 or past #FFFFFF (the native's three bytes); the divisor
under 1 or past #7FFF (math_div16_signed's, signed); the ease under 1 or past 127
(cp N and cp -N); a kind or a word unknown or twice, a value not a
number. And it refuses what the design's rules and margins don't take,
none of them a limit of the game's: the two braking numbers not moved
together (B x #44000 = F x 8: the design's rule; the native takes any
fall a multiple of 256); a gear's top past what its revs reach (its top
x 2 x its last ratio / 3825 past the revs' limit, 316: a top never
reached, the speed held by the revs, nothing broken); a ratio under
#0400 (a margin: the speed's quotient, math_div16's 16 bits, needs a ratio
past #020C, (316 x 425) >> 8, and ours takes 16 steps for any).

The code's bytes (places(): headerless addresses): the tables bank 9's
$BDA9 (256) and $BD69 (64); the low gear's top (ld hl,L, twice), the
high's (ld hl,T); the start (ld hl,S); the brake's step (ld bc,B), its
fall (ld bc,-F's low word and ld bc,-F's high word); the push's divisor
(ld de,D); its ease (cp N, ld hl,N, cp -N, ld hl,-N).

Usage: physics.py check SETDIR   (the numbers and the bytes other than cross/'s,
                                or the file's errors)
"""
import os
import sys

FILE = 'physics.txt'
H = bytes.fromhex
HERE = os.path.dirname(os.path.abspath(__file__))
# a set without its physics.txt, or a kind its text leaves out: cross/'s, the game's own
DEFAULT = os.path.join(HERE, 'courses', 'cross', FILE)


def default_path():
    """DEFAULT, cross/'s physics.txt, or a refusal where it is missing: every
    set's base, read() taking it first (a set's default, and its kinds' where
    its text leaves one out; no traceback)."""
    if not os.path.exists(DEFAULT):
        raise SystemExit(f'physics.py: cross/\'s {FILE} ({DEFAULT}) is missing: every set\'s base (its '
                         f'default, and its kinds\' where its text leaves one out)')
    return DEFAULT
# the brakes' two numbers moved together (check: the design's rule, step 8 to a fall of #44000; cross/'s
# 12 and 417792 by it)
BRAKES_RULE = (8, 0x44000)
WORDS = {'torque': ('idle', 'peak', 'rise', 'hold', 'end'), 'gears': ('low', 'high', 'revs', 'first'),
         'start': (), 'brakes': ('step', 'fall'), 'grip': ('divisor', 'ease')}
REVMAX = 0x13C                          # (the revs' limit, #13C0000: the native's en_change)
K425, K9 = 425, 9                       # (a speed: revs x 425 x 9 / 512 / the ratio x 256)
TORQUE_AT, RATIOS_AT = 9 * 0x4000 + 0xBDA9 - 0x8000, 9 * 0x4000 + 0xBD69 - 0x8000   # (headerless)


class PhysicsError(Exception):
    pass


def torque_rule(idle, peak, rise, hold, end):
    """The torque's 256 bytes by its rule: up as
    the revs' square from idle to the peak at rise, flat to hold, straight
    down to 0 at end, 1 at least."""
    out = []
    for r in range(256):
        if r <= rise:
            v = idle + (peak - idle) * (r / rise) ** 2
        elif r <= hold:
            v = peak
        else:
            v = peak * (end - r) / (end - hold) if end > hold else 0
        out.append(max(1, min(255, round(v))))
    return out


def ratios_rule(low, high, revs, first):
    """The 32 ratios: places 0-16 in even steps from first to the one at
    which revs give the low gear's top, 16-31 on to the high gear's."""
    r16 = round(revs * K425 * K9 / 2 / low)
    r31 = round(revs * K425 * K9 / 2 / high)
    lo = [round(first + (r16 - first) * i / 16) for i in range(17)]
    hi = [round(r16 + (r31 - r16) * i / 15) for i in range(1, 16)]
    return lo + hi


def read(path):
    """The file's numbers, cross/'s (DEFAULT) where it has no line; a
    line's errors raised with its place.  Also the rules' words (P['rules']:
    a kind left out cross/'s)."""
    if os.path.abspath(path) == os.path.abspath(DEFAULT):
        P, rules = {}, {}
    else:
        d = defaults()
        P = {k: (list(v) if isinstance(v, list) else v) for k, v in d.items() if k != 'rules'}
        rules = dict(d['rules'])
    seen = set()
    for n, line in enumerate(open(path), 1):
        w = line.split('#', 1)[0].split()
        if not w:
            continue
        where = f'{path}:{n}'
        kind = w[0]
        if kind not in WORDS:
            raise PhysicsError(f'{where}: {kind!r}: a kind is {", ".join(WORDS)}')
        if kind in seen:
            raise PhysicsError(f'{where}: {kind} twice')
        seen.add(kind)
        if kind == 'start':
            if len(w) != 2:
                raise PhysicsError(f'{where}: "start S"')
            try:
                P['start'] = int(w[1])
            except ValueError:
                raise PhysicsError(f'{where}: start {w[1]!r} not a number')
            rules['start'] = P['start']
            continue
        if len(w) % 2 != 1:
            raise PhysicsError(f'{where}: {kind}: WORD VALUE pairs')
        vals = {}
        for key, v in zip(w[1::2], w[2::2]):
            if key not in WORDS[kind]:
                raise PhysicsError(f'{where}: {kind}: {key!r}: one of {", ".join(WORDS[kind])}')
            if key in vals:
                raise PhysicsError(f'{where}: {kind}: {key} twice')
            try:
                vals[key] = int(v)
            except ValueError:
                raise PhysicsError(f'{where}: {kind} {key}: {v!r} not a number')
        missing = [k for k in WORDS[kind] if k not in vals]
        if missing:
            raise PhysicsError(f'{where}: {kind}: {", ".join(missing)} not given (each of '
                               f'{", ".join(WORDS[kind])})')
        rules[kind] = vals
        if kind == 'torque':
            t = vals
            if not 0 < t['rise'] <= t['hold'] < t['end'] <= 256:
                raise PhysicsError(f'{where}: torque rise {t["rise"]}, hold {t["hold"]}, end {t["end"]}: '
                                   '0 < rise <= hold < end <= 256')
            P['torque'] = torque_rule(t['idle'], t['peak'], t['rise'], t['hold'], t['end'])
        elif kind == 'gears':
            g = vals
            if min(g.values()) < 1:
                raise PhysicsError(f'{where}: gears: each 1 at least')
            P['top_lo'], P['top_hi'] = g['low'], g['high']
            P['ratios'] = ratios_rule(g['low'], g['high'], g['revs'], g['first'])
        elif kind == 'brakes':
            P['bstep'], P['brake'] = vals['step'], vals['fall']
        elif kind == 'grip':
            P['push_div'], P['ease'] = vals['divisor'], vals['ease']
    missing = [k for k in WORDS if k not in rules]
    if missing:
        raise PhysicsError(f'{path}: {", ".join(missing)} not given (the default, cross/\'s, gives each kind)')
    P['rules'] = rules
    return P


def defaults():
    """cross/'s numbers (DEFAULT), each kind given."""
    return read(default_path())


def check(P):
    """The numbers as the game can take them and the design's rules and
    margins allow (the module's words); raises PhysicsError."""
    t, r = P['torque'], P['ratios']
    if len(t) != 256 or not all(1 <= x <= 255 for x in t):
        raise PhysicsError('the torque: 256 bytes, each 1-255')
    if max(t) > 63:
        raise PhysicsError(f'the torque {max(t)} (at revs {t.index(max(t))}) past 63: the native\'s pull doubles '
                           'the torque twice in its byte (engine.asm\'s sla e under speed 20 and again under way): '
                           'x 4 past a byte')
    if not 0 <= P['start'] <= 255:
        raise PhysicsError(f'start {P["start"]}: a byte (the native\'s ld a,S)')
    if max(t) > P['start']:
        raise PhysicsError(f'the torque\'s peak {max(t)} past the start\'s number {P["start"]}: a launch at the '
                           'peak\'s revs would take place #FF, a ratio past the table')
    if (P['start'] - min(t)) // 4 > 31:
        raise PhysicsError(f'start {P["start"]}: its place at the least torque, {min(t)}, past 31 (the table\'s)')
    if len(r) != 32 or not all(0x400 <= x <= 0x3FFF for x in r):
        raise PhysicsError('the ratios: 32, each #0400-#3FFF (#3FFF the squares\' 16 bits; #0400 a margin, the '
                           'speed\'s quotient needing one past #020C)')
    for name, top, last in (('low', P['top_lo'], r[16]), ('high', P['top_hi'], r[31])):
        if not 1 <= top <= 0xFFFF:
            raise PhysicsError(f'the {name} gear\'s top {top}: 1-#FFFF')
        if top * 2 * last / (K425 * K9) > REVMAX:
            raise PhysicsError(f'the {name} gear\'s top {top}: at its last ratio #{last:04X} revs '
                               f'{top * 2 * last / (K425 * K9):.1f}, past the revs\' limit {REVMAX} (a top never '
                               'reached: the design\'s rule)')
    if not 1 <= P['bstep'] <= 255:
        raise PhysicsError(f'brakes step {P["bstep"]}: 1-255 (the native\'s ld c,B)')
    if P['brake'] % 256 or not 0 < P['brake'] <= 0xFFFFFF:
        raise PhysicsError(f'brakes fall {P["brake"]}: a multiple of 256, 256-#FFFF00 (the native\'s three bytes)')
    if P['bstep'] * BRAKES_RULE[1] != P['brake'] * BRAKES_RULE[0]:
        raise PhysicsError(f'brakes step {P["bstep"]}, fall {P["brake"]}: not moved together (step x #44000 = '
                           'fall x 8: the design\'s rule)')
    if not 1 <= P['push_div'] <= 0x7FFF:
        raise PhysicsError(f'grip divisor {P["push_div"]}: 1-#7FFF (math_div16_signed\'s, signed)')
    if not 1 <= P['ease'] <= 127:
        raise PhysicsError(f'grip ease {P["ease"]}: 1-127 (a byte\'s test, either way)')


def numbers(P):
    """P without its rules' words (the numbers the ROM holds)."""
    return {k: v for k, v in P.items() if k != 'rules'}


def of_set(setdir):
    """The set's numbers: its physics.txt's, cross/'s (DEFAULT) without one."""
    path = os.path.join(setdir, FILE)
    P = read(path) if os.path.exists(path) else defaults()
    check(P)
    return P


def places(P):
    """[(ROM address, bytes, what)] of the numbers P in the code's image
    (headerless): bank 9's two tables, then the operands."""
    w = lambda op, v: bytes([op]) + (v & 0xFFFF).to_bytes(2, 'little')
    b, e = P['brake'], P['ease']
    return [(TORQUE_AT, bytes(P['torque']), 'the torque by the revs (bank 9\'s $BDA9)'),
            (RATIOS_AT, b''.join(x.to_bytes(2, 'little') for x in P['ratios']), 'the ratios (bank 9\'s $BD69)'),
            (0x2F64, w(0x21, P['top_lo']), 'the low gear\'s top (en_init: ld hl,L)'),
            (0x33D0, w(0x21, P['top_lo']), 'the low gear\'s top (a shift down: ld hl,L)'),
            (0x3423, w(0x21, P['top_hi']), 'the high gear\'s top (a shift up: ld hl,T)'),
            (0x31DA, w(0x21, P['start']), 'the start\'s number (ld hl,S)'),
            (0x3111, w(0x01, P['bstep']), 'the speed\'s step braking (ld bc,B)'),
            (0x343F, w(0x01, -b & 0xFFFF), 'the brake\'s fall, its low word (ld bc,-F)'),
            (0x3444, w(0x01, (-b >> 16) & 0xFFFF), 'the brake\'s fall, its high word'),
            (0x283A, w(0x11, P['push_div']), 'the push\'s divisor (ld de,D)'),
            (0x2862, bytes([0xFE, e]), 'the push\'s ease up (cp N)'),
            (0x2866, w(0x21, e), 'the push\'s ease up (ld hl,N)'),
            (0x286C, bytes([0xFE, -e & 0xFF]), 'the push\'s ease down (cp -N)'),
            (0x2870, w(0x21, -e), 'the push\'s ease down (ld hl,-N)')]


def of_rom(rom):
    """The numbers as a ROM has them (headerless), each operand's
    instruction asserted: the native's (rehost.py), the models'
    (logic_spec.py, logic_diff.py) and the bot's (course_bot.py)."""
    w = lambda a: rom[a] | rom[a + 1] << 8
    P = {'torque': list(rom[TORQUE_AT:TORQUE_AT + 256]),
         'ratios': [w(RATIOS_AT + 2 * i) for i in range(32)],
         'top_lo': w(0x2F65), 'top_hi': w(0x3424), 'start': w(0x31DB), 'bstep': w(0x3112),
         'brake': (-(w(0x3445) << 16 | w(0x3440))) & 0xFFFFFFFF, 'push_div': w(0x283B), 'ease': rom[0x2863]}
    for at, data, what in places(P):
        if rom[at:at + len(data)] != data:
            raise PhysicsError(f'${at:04X}: {rom[at:at + len(data)][:8].hex()}, not {data[:8].hex()} ({what})')
    check(P)
    return P


def brake_bytes(P):
    """The native's brake (en_brakes: DE:HL + -F, its low byte 0): -F's
    bytes 1 and 2 (its third #FF)."""
    n = -P['brake'] & 0xFFFFFFFF
    assert n & 0xFF == 0 and n >> 24 == 0xFF, hex(n)
    return n >> 8 & 0xFF, n >> 16 & 0xFF


def equs(P):
    """physics_data.asm's lines (rehost.py's): the numbers for engine.asm
    and steer.asm."""
    def equ(name, v, what=''):                  # (the comments in one column)
        return (f'{name:15s} equ {v:<6d}' + (f'         ; ({what})' if what else '')).rstrip()
    bh, be = brake_bytes(P)
    return ['; generated by tools/native/rehost.py: the physics\' numbers as the ROM has them (the course set\'s '
            'physics.txt, cross/\'s without one: tools/native/physics.py)',
            equ('EN_TOP_LO', P['top_lo'], 'the low gear\'s top speed (v_top_speed)'),
            equ('EN_TOP_HI', P['top_hi'], 'the high gear\'s'),
            equ('EN_START', P['start'], 'the start\'s place: (it - the torque) / 4'),
            equ('EN_BRAKE_STEP', P['bstep'], 'the speed\'s step braking'),
            equ('EN_BRAKE_H', bh, 'the brake\'s fall, -F: its byte 1'),
            equ('EN_BRAKE_E', be, 'its byte 2 (its byte 3 #FF, byte 0 0)'),
            equ('ST_PUSH_DIV', P['push_div'], 'a bend\'s push: / it'),
            equ('ST_EASE_BY', P['ease'], 'the push felt toward it by this a step at most'),
            equ('ST_EASE_DOWN', -P['ease'] & 0xFFFF, '-ST_EASE_BY, a word')]


def tables(P):
    """physics_tables.asm's lines (rehost.py's): engine.asm's en_torque,
    en_ratios and en_squares (the ratios' squares' bits 12-27, rasm's)."""
    out = ['; generated by tools/native/rehost.py: bank 9\'s torque and ratios as the ROM has them (the course '
           'set\'s physics.txt, cross/\'s without one: tools/native/physics.py)',
           '; the torque by the revs\' high word (#FF and up its last)', 'en_torque:']
    t = P['torque']
    out += ['        db ' + ','.join(f'#{x:02X}' for x in t[i:i + 16]) for i in range(0, 256, 16)]
    out += ['; the ratios, v_ratio_index\'s 0-#1F, then their squares\' bits 12-27 (the pedal\'s', '; pull: en_squares = '
            'en_ratios + #40, both in this page)', 'en_ratios:']
    r = P['ratios']
    out += ['        dw ' + ','.join(f'#{x:04X}' for x in r[i:i + 16]) for i in (0, 16)]
    out += ['en_squares:']
    out += ['        dw ' + ','.join(f'(#{x:04X}*#{x:04X})>>12' for x in r[i:i + 8]) for i in range(0, 32, 8)]
    return out


# --- the engine's model (en_step with its numbers as parameters, 0 different from logic_spec.py's
# engine_step on 20,000 random states), for the bot's braking (course_bot.py's BRAKE_A) -------------------

def _div16(hl, ac, de):
    """math_div16: HL:A:C / DE, the quotient."""
    rem, q, bit = hl, ac, 0
    for _ in range(16):
        v = rem << 17 | q << 1 | bit
        rem, q, c = v >> 16 & 0xFFFF, v & 0xFFFF, v >> 32 & 1
        t = rem - de - c
        rem, bit = (t, 1) if t >= 0 else (rem, 0)
    return (q << 1 | bit) & 0xFFFF


def braking(P, v0=260, v1=170):
    """The steps a car braking in the high gear (no pedal, at its last
    place, its revs as v0 gives them there) takes from speed v0 to v1."""
    ratio = P['ratios'][31]
    rev = min(-(-2 * v0 * ratio // (K425 * K9)), REVMAX) << 16
    speed = v0
    for n in range(1, 1000):
        q = _div16(rev >> 16, rev & 0xFFFF, ratio)
        pr = q * ratio
        d = -(ratio * 68) & 0xFFFFFFFF if pr >> 16 else 0    # (the pedal up, under the revs: 68 x the ratio)
        d = (d - P['brake']) & 0xFFFFFFFF
        rev = (pr + d) & 0xFFFFFFFF
        rev = 0 if rev >> 31 else min(rev, REVMAX << 16)
        t = (rev >> 16) * K425
        v = min(_div16((t & ~0xF) >> 8 & 0xFFFF, (t & 0xF0) << 8, ratio) * K9 >> 9, P['top_hi'])
        if speed > v:
            speed = v if speed - v < P['bstep'] else speed - P['bstep']
        elif speed < v:
            speed = v if v - speed <= 2 else speed + 2
        if speed <= v1:
            return n
    raise PhysicsError(f'braking from {v0} never under {v1}')


def report(P):
    rules = P.get('rules', {})
    lines = []
    for kind in WORDS:
        if kind in rules:
            v = rules[kind]
            lines.append(f'{kind:7s} ' + (str(v) if kind == 'start' else '  '.join(f'{k} {v[k]}' for k in WORDS[kind])))
    D = defaults()
    n = sum(1 for (_, a, _), (_, b, _) in zip(places(P), places(D)) for x, y in zip(a, b) if x != y)
    lines.append(f'the torque {P["torque"][0]} at idle, {max(P["torque"])} at its peak; the tops {P["top_lo"]} and '
                 f'{P["top_hi"]}; the ratios #{P["ratios"][0]:04X}, #{P["ratios"][16]:04X}, #{P["ratios"][31]:04X}; '
                 f'braking from 260 to 170 in {braking(P)} steps (cross/\'s {braking(D)})')
    lines.append('cross/\'s' if numbers(P) == numbers(D) else f'{n} bytes of cross/\'s other')
    return lines


def main(cmd, setdir):
    if cmd != 'check':
        raise SystemExit(__doc__)
    try:
        P = of_set(setdir)
        if not os.path.exists(os.path.join(setdir, FILE)):
            print(f'{setdir}: no {FILE}: cross/\'s ({DEFAULT})')
        print('\n'.join(report(P)))
    except PhysicsError as e:
        raise SystemExit(f'physics.py: {e}')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
