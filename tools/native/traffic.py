#!/usr/bin/env python3
"""A course set's traffic and crashes: what a hit does and how the
traffic's cars are made, as text in the set's directory (traffic.txt; a
set without one takes cross/'s, DEFAULT, the game's own); the native's
code takes them as rehost.py writes them (traffic_data.asm's equs), and
logic_spec.py's models and logic_diff.py's mutants so.

  bump    loss L  push P  steps S
          a bump (cr_hit: the car hits a traffic car): its speed the other
          car's (+29, 168-231) less L, pushed P a step away from it for S
          steps (cross/'s 64, 16, 8)
  crash   hop H  spin N  flight F  push P  steps S
          a crash (a roadside object or the gate, by the car's speed,
          v_speed): to H the hop; to N the spin, 7 turns; to F the spin, 15
          turns; past F the flight, the traffic's two cars gone; the spin
          and the flight pushed P a step away for S steps (cross/'s 96,
          144, 192, 24, 16)
  models  random | speed
          a traffic car's model (bank C's, tc_model_places's four): random, a
          random number of its own; speed (cross/'s), by the band of 16
          its speed falls in, the slowest the van: 168-183 the van (tc_model_places's
          fourth), 184-199 the hatch (third), 200-215 the notchback
          (second), 216-231 the beetle (first), a random number fewer a
          car

A line a kind, its words in any order; a kind or a word left out
cross/'s (DEFAULT). check refuses what the game can't take: a bump's loss past 168
(the slowest car's speed: the bumped speed below 0) or 0, a push 0 or past
127 (cr_away's byte, signed), steps 0 or past 255, the crash's speeds not
0 <= hop <= spin <= flight <= 254 (the native's cp flight+1), a kind or a
word unknown or twice, a value not a number, models not random or speed.

The code's bytes (places(): headerless addresses in the image of the
code logic_spec.py writes them into): a bump's push (ld hl,P and ld
hl,-P), its steps (ld a,S), its loss (sub L); a crash's flight, spin and
hop (ld hl,#00nn), its push (ld hl,P, twice, and -P, twice), its steps;
the models, slot 3's and slot 4's (MODEL_AT), 13 bytes each (by
speed: sub #A8 : rrca x 3 : cpl : and 6 : add a,#0F : ld l,a : ld h,#38,
tc_model_places within its page, for call math_random : and 6 : ld hl,tc_model_places : add a,l :
ld l,a : adc a,h : sub l : ld h,a).

Usage: traffic.py check SETDIR   (the numbers and the bytes other than
                                cross/'s, or the file's errors)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = 'traffic.txt'
# a set without its traffic.txt, or a kind or word its text leaves out: cross/traffic.txt's (bump 64 16
# 8, crash 96 144 192 24 16, models speed)
DEFAULT = os.path.join(HERE, 'courses', 'cross', FILE)


def default_path():
    """DEFAULT, cross/'s traffic.txt, or a refusal where it is missing: every
    set's base, read() taking it first (a set's default, and its kinds and words'
    where its text leaves one out; no traceback)."""
    if not os.path.exists(DEFAULT):
        raise SystemExit(f'traffic.py: cross/\'s {FILE} ({DEFAULT}) is missing: every set\'s base (its '
                         f'default, and its kinds and words\' where its text leaves one out)')
    return DEFAULT
WORDS = {'bump': ('loss', 'push', 'steps'), 'crash': ('hop', 'spin', 'flight', 'push', 'steps')}
MODELS = ('random', 'speed')
H = bytes.fromhex
MODEL_AT = (0x37F6, 0x389D)                                 # (slot 3's, slot 4's)
MODEL_CODE = {'random': H('cd420e e606 210f38 85 6f 8c 95 67'),
              'speed': H('d6a8 0f0f0f 2f e606 c60f 6f 2638')}


class TrafficError(Exception):
    pass


def places(t):
    """[(ROM address, bytes, what)] of the numbers t in the code."""
    b, c = t['bump'], t['crash']
    w = lambda v: (v & 0xFFFF).to_bytes(2, 'little')
    out = [(0x2BC7, b'\x21' + w(b['push']), 'a bump\'s push (ld hl,P: away to the right)'),
           (0x2BCC, b'\x21' + w(-b['push']), 'a bump\'s push (ld hl,-P: to the left)'),
           (0x2BD2, bytes([0x3E, b['steps']]), 'a bump\'s steps (ld a,S)'),
           (0x2BDA, bytes([0xD6, b['loss']]), 'a bump\'s loss (sub L)'),
           (0x2BFE, b'\x21' + w(c['flight']), 'a crash: the flight past F (ld hl,F)'),
           (0x2C0B, b'\x21' + w(c['spin']), 'a crash: the spin of 15 turns past N'),
           (0x2C17, b'\x21' + w(c['hop']), 'a crash: the hop to H, the spin of 7 turns past it'),
           (0x2C44, b'\x21' + w(c['push']), 'a crash\'s push, the gate\'s way (ld hl,P)'),
           (0x2C49, b'\x21' + w(-c['push']), 'a crash\'s push, the gate\'s other way (-P)'),
           (0x2C55, b'\x21' + w(c['push']), 'a crash\'s push, away to the right'),
           (0x2C5A, b'\x21' + w(-c['push']), 'a crash\'s push, to the left'),
           (0x2C60, bytes([0x3E, c['steps']]), 'a crash\'s steps (ld a,S)')]
    for k, at in enumerate(MODEL_AT):
        out.append((at, MODEL_CODE[t['models']], f'slot {3 + k}\'s model ({t["models"]})'))
    return out


def defaults():
    """cross/'s numbers (DEFAULT), each kind and word given."""
    t = read(default_path(), {'bump': {}, 'crash': {}, 'models': None})
    missing = [f'{k} {w}' for k in WORDS for w in WORDS[k] if w not in t[k]] + (['models'] if not t['models'] else [])
    if missing:
        raise TrafficError(f'{DEFAULT}: {", ".join(missing)} not given (the default gives each)')
    return t


def read(path, base=None):
    """The file's numbers, cross/'s (DEFAULT, or base) where it has none;
    a line's errors raised with its place."""
    b = base if base is not None else defaults()
    t = {'bump': dict(b['bump']), 'crash': dict(b['crash']), 'models': b['models']}
    seen = set()
    for n, line in enumerate(open(path), 1):
        w = line.split('#', 1)[0].split()
        if not w:
            continue
        where = f'{path}:{n}'
        kind = w[0]
        if kind not in ('bump', 'crash', 'models'):
            raise TrafficError(f'{where}: {kind!r}: a kind is bump, crash or models')
        if kind in seen:
            raise TrafficError(f'{where}: {kind} twice')
        seen.add(kind)
        if kind == 'models':
            if len(w) != 2 or w[1] not in MODELS:
                raise TrafficError(f'{where}: "models random" or "models speed"')
            t['models'] = w[1]
            continue
        if len(w) % 2 != 1:
            raise TrafficError(f'{where}: {kind}: WORD VALUE pairs')
        words = set()
        for key, v in zip(w[1::2], w[2::2]):
            if key not in WORDS[kind]:
                raise TrafficError(f'{where}: {kind}: {key!r}: one of {", ".join(WORDS[kind])}')
            if key in words:
                raise TrafficError(f'{where}: {kind}: {key} twice')
            words.add(key)
            try:
                t[kind][key] = int(v)
            except ValueError:
                raise TrafficError(f'{where}: {kind} {key}: {v!r} not a number')
    return t


def check(t):
    """The numbers as the game can take them; raises TrafficError."""
    b, c = t['bump'], t['crash']
    if not 1 <= b['loss'] <= 168:
        raise TrafficError(f'bump loss {b["loss"]}: 1-168 (the slowest car\'s 168 less it: a speed)')
    for kind, x in (('bump', b), ('crash', c)):
        if not 1 <= x['push'] <= 127:
            raise TrafficError(f'{kind} push {x["push"]}: 1-127 (a byte, signed: cr_away\'s)')
        if not 1 <= x['steps'] <= 255:
            raise TrafficError(f'{kind} steps {x["steps"]}: 1-255')
    if not 0 <= c['hop'] <= c['spin'] <= c['flight'] <= 254:
        raise TrafficError(f'crash hop {c["hop"]}, spin {c["spin"]}, flight {c["flight"]}: '
                           '0 <= hop <= spin <= flight <= 254')
    if t['models'] not in MODELS:
        raise TrafficError(f'models {t["models"]!r}: random or speed')


def of_set(setdir):
    """The set's numbers: its traffic.txt's, cross/'s (DEFAULT) without one."""
    path = os.path.join(setdir, FILE)
    t = read(path) if os.path.exists(path) else defaults()
    check(t)
    return t


def of_rom(rom):
    """The numbers as a ROM's code has them (headerless), each place's
    instruction asserted: the native's (rehost.py) and the models'
    (logic_spec.py, logic_diff.py)."""
    w = lambda a: rom[a] | rom[a + 1] << 8
    t = {'bump': {'push': w(0x2BC8), 'steps': rom[0x2BD3], 'loss': rom[0x2BDB]},
         'crash': {'flight': w(0x2BFF), 'spin': w(0x2C0C), 'hop': w(0x2C18), 'push': w(0x2C56),
                   'steps': rom[0x2C61]}}
    models = [m for m, code in MODEL_CODE.items() if rom[MODEL_AT[0]:MODEL_AT[0] + 13] == code]
    if not models:
        raise TrafficError(f'${MODEL_AT[0]:04X}: {rom[MODEL_AT[0]:MODEL_AT[0] + 13].hex()}: no models\' code known')
    t['models'] = models[0]
    for at, data, what in places(t):
        if rom[at:at + len(data)] != data:
            raise TrafficError(f'${at:04X}: {rom[at:at + len(data)].hex()}, not {data.hex()} ({what})')
    check(t)
    return t


def equs(t):
    """traffic_data.asm's lines (rehost.py's): the numbers for carobj.asm
    and traffic.asm."""
    b, c = t['bump'], t['crash']

    def equ(name, v, what=''):                  # (the comments in one column)
        return (f'{name:15s} equ {v:<3d}' + (f'            ; ({what})' if what else '')).rstrip()
    return ['; generated by tools/native/rehost.py: the traffic\'s and the crashes\' numbers as the ROM has '
            'them (the course set\'s traffic.txt, cross/\'s without one: tools/native/traffic.py)',
            equ('HIT_BUMP_LOSS', b['loss'], 'a bump: the other car\'s speed less it'),
            equ('HIT_BUMP_PUSH', b['push'], 'its push a step, away from the car hit'),
            equ('HIT_BUMP_STEPS', b['steps']),
            equ('HIT_HOP', c['hop'], 'a crash: to it the hop'),
            equ('HIT_SPIN', c['spin'], 'to it the spin, 7 turns; past it 15'),
            equ('HIT_FLIGHT', c['flight'], 'past it the flight'),
            equ('HIT_CRASH_PUSH', c['push']),
            equ('HIT_CRASH_STEPS', c['steps']),
            equ('TC_BY_SPEED', int(t['models'] == 'speed'), 'a car\'s model by its speed\'s band, else a random '
                'number')]


def report(t):
    d = defaults()
    lines = [f'bump    ' + '  '.join(f'{k} {t["bump"][k]}' for k in WORDS['bump']),
             f'crash   ' + '  '.join(f'{k} {t["crash"][k]}' for k in WORDS['crash']),
             f'models  {t["models"]}']
    n = sum(1 for (_, a, _), (_, b, _) in zip(places(t), places(d)) for x, y in zip(a, b) if x != y)
    lines.append('cross/\'s' if t == d else f'{n} bytes of cross/\'s code other')
    return lines


def main(cmd, setdir):
    if cmd != 'check':
        raise SystemExit(__doc__)
    try:
        t = of_set(setdir)
        if not os.path.exists(os.path.join(setdir, FILE)):
            print(f'{setdir}: no {FILE}: cross/\'s ({DEFAULT})')
        print('\n'.join(report(t)))
    except TrafficError as e:
        raise SystemExit(f'traffic.py: {e}')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
