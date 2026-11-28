#!/usr/bin/env python3
"""The fixed numbers the build takes, frozen into texts
(tools/native/data/, each file's head says what it is), and their
readers.

  ram.txt        the logic's RAM variables the native keeps, each its
                 name (course.py's ram_vars.asm, rehost.py's written(),
                 logic_iface.py)
  obj_types.txt  the object types' handlers (rehost.py's obj_types)
  points.txt     the points table (rehost.py's b2_hiscores+224)
  lights.txt     the start's lights and the lap time's template
                 (texts.py's txt_lights, its check)
  endings.txt    the endings' steps, gears and inks (endings.py's)
  gfx.txt        the graphic sets, the stages' scripts, the streams'
                 planes, the texts' places, the traffic's and the car's
                 numbers (gfx.py's, coursec.py's, layouts.py's)

Each reader gives the bytes or numbers the build takes from its text.
(The pictures' layouts are a set's layouts.txt's, layouts.py.)
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
LAYOUTS = (0x8000, 0x894C)      # bank 3: per picture its layout's place, then the layouts
PICTURES = 0xF8


class FrozenError(Exception):
    pass


def lines(name):
    """A text's lines but its comments and blanks: [(line number, its words)]."""
    path = os.path.join(DATA, name)
    out = []
    for n, line in enumerate(open(path), 1):
        line = line.split('#')[0].split()
        if line:
            out.append((n, line))
    return out


def ram():
    """The addresses (the logic's RAM) of the variables the native keeps, in order."""
    return [int(words[0], 16) for _, words in lines('ram.txt')]


def ram_names():
    """{the address: its name} of the variables the native keeps that
    something of ours names (ram.txt's: each line its address and its
    name, or its address alone)."""
    out = {}
    for n, words in lines('ram.txt'):
        if len(words) > 2:
            raise FrozenError(f'ram.txt:{n}: not an address and a name')
        if len(words) == 2:
            out[int(words[0], 16)] = words[1]
    return out


def obj_types():
    """Per object type 1 on its handler's name."""
    out = []
    for n, (t, name) in lines('obj_types.txt'):
        if int(t, 16) != len(out) + 1:
            raise FrozenError(f'obj_types.txt:{n}: type {t}, not {len(out) + 1:02X}')
        out.append(name)
    return out


def points():
    """The points table's 96 bytes."""
    out = b''.join(bytes.fromhex(w) for _, words in lines('points.txt') for w in words)
    if len(out) != 96:
        raise FrozenError(f'points.txt: {len(out)} bytes, not 96')
    return out


def words(name, key):
    """A text's words after its line KEY, to the next key (a line of one
    word not hex), as numbers."""
    out, on = [], False
    for n, ws in lines(name):
        if len(ws) == 1 and not all(c in '0123456789ABCDEF' for c in ws[0]):
            on = ws[0] == key
            continue
        if on:
            out += [int(w, 16) for w in ws]
    return out


def lights0():
    """The start picture's own lights, 8 name-table words (before txt_lights_words's)."""
    out = words('lights.txt', 'lights0')
    if len(out) != 8:
        raise FrozenError(f'lights.txt: {len(out)} lights0 words, not 8')
    return out


def lights():
    """The start's lights' 24 name-table words (txt_lights_words's)."""
    out = words('lights.txt', 'lights')
    if len(out) != 24:
        raise FrozenError(f'lights.txt: {len(out)} lights\' words, not 24')
    return out


def template():
    """The lap's time's template, 11 name-table words (cd_lap_template's)."""
    out = words('lights.txt', 'template')
    if len(out) != 11:
        raise FrozenError(f'lights.txt: {len(out)} template words, not 11')
    return out


def endings():
    """Per ending 0-4: {'route', 'steps' [timers], 'gear' (2 bytes), 'inks'
    [16 firmware colours]}."""
    out, cur = [], None
    for n, ws in lines('endings.txt'):
        if ws[0] == 'ending':
            if int(ws[1]) != len(out):
                raise FrozenError(f'endings.txt:{n}: ending {ws[1]}, not {len(out)}')
            cur = {'route': ws[2]}
            out.append(cur)
        elif cur is not None and ws[0] == 'steps':
            cur['steps'] = [] if ws[1:] == ['-'] else [int(w) for w in ws[1:]]
        elif cur is not None and ws[0] == 'gear' and len(ws) == 3:
            cur['gear'] = bytes(int(w, 16) for w in ws[1:])
        elif cur is not None and ws[0] == 'inks' and len(ws) == 17:
            cur['inks'] = [int(w) for w in ws[1:]]
            if not all(0 <= f <= 26 for f in cur['inks']):
                raise FrozenError(f'endings.txt:{n}: an ink not a firmware colour (0-26)')
        else:
            raise FrozenError(f'endings.txt:{n}: not "ending K ROUTE", "steps ...", "gear HI HI" or "inks" and 16')
    if len(out) != 5 or any(len(e) != 4 for e in out):
        raise FrozenError('endings.txt: not five endings, each its steps, gear and inks')
    return out


def gfx():
    """gfx.txt: {'sets': per set [(a block's name, VRAM address)], 'stages':
    per stage the same, 'planes': {a block's name: its 4 planes' bytes},
    'texts': {('entry', name, VRAM address, copy bytes or None) or ('sign',
    K): [(E or B, tile)]}, 'unpacks': {K: name} (the flow's unpacks, its
    code's `ld hl,K`), 'cars': the 4 models' places, 'parts': per part
    (first tile, tiles), 'car': per v_car_frame from $0A its frame's bytes
    past its 20 tiles}. A block by its name."""
    out = {'sets': [], 'stages': [], 'planes': {}, 'texts': {}, 'unpacks': {}}

    def name_of(s):                     # (a block's name: its words, one space between)
        name = ' '.join(s.split())
        if not name:
            raise ValueError('no name')
        return name

    def job(s):
        name, arrow, d = s.strip().rpartition(' -> ')
        if not arrow or not name.strip():
            raise ValueError(f'{s.strip()!r}, not "NAME -> VRAM"')
        return name_of(name), int(d, 16)

    def jobs(s):
        if s.strip() == '-':
            return []
        return [job(j) for j in s.split(',')]
    for n, line in enumerate(open(os.path.join(DATA, 'gfx.txt')), 1):
        line = line.split('#')[0].strip()
        if not line:
            continue
        head, _, rest = line.partition(':')
        ws = head.split()
        try:
            if ws[0] in ('set', 'stage'):
                lst = out['sets' if ws[0] == 'set' else 'stages']
                if int(ws[1]) != len(lst):
                    raise ValueError(f'{ws[0]} {ws[1]}, not {len(lst)}')
                lst.append(jobs(rest))
            elif ws[0] == 'block':
                out['planes'][name_of(' '.join(ws[1:]))] = [int(x) for x in rest.split()]
            elif ws[0] == 'texts':
                if ws[1] == 'sign':
                    key = ('sign', int(ws[2]))
                else:
                    what, _, copy = head.partition(' copy ')
                    key = ('entry',) + job(what.split(None, 2)[2]) + (int(copy) if copy else None,)
                out['texts'][key] = [] if rest.strip() == '-' else [(h[0], int(h[1:], 16)) for h in rest.split()]
            elif ws[0] == 'unpack':
                k = int(ws[1])
                if len(ws) != 2 or k != len(out['unpacks']) + 1:
                    raise ValueError(f'unpack {" ".join(ws[1:])}, not {len(out["unpacks"]) + 1}')
                out['unpacks'][k] = name_of(rest)
            elif ws[:2] == ['traffic', 'cars']:
                out['cars'] = [int(x, 16) for x in ws[2:]]
            elif ws[:2] == ['traffic', 'parts']:
                out['parts'] = [tuple(int(v) for v in x.split('/')) for x in ws[2:]]
            elif ws[0] == 'car':
                out['car'] = [int(x) for x in ws[1:]]
            else:
                raise ValueError('not a line gfx.txt has')
        except (ValueError, IndexError) as e:
            raise FrozenError(f'gfx.txt:{n}: {e}')
    if len(out['sets']) != 31 or len(out['stages']) != 16 or len(out.get('cars', ())) != 4 or \
            len(out.get('parts', ())) != 9 or len(out.get('car', ())) != 16 or \
            any(len(p) != 4 for p in out['planes'].values()):
        raise FrozenError('gfx.txt: not 31 sets, 16 stages, 4 planes a block, 4 cars, 9 parts and 16 frames')
    named = {n for jobs in out['sets'] + out['stages'] for n, _ in jobs} | set(out['unpacks'].values())
    missing = sorted(n for n in named if n not in out['planes'] and
                     not any(k[0] == 'entry' and k[1] == n and k[3] is not None for k in out['texts']))
    if missing:
        raise FrozenError(f'gfx.txt: no block {", ".join(missing)}')
    return out
