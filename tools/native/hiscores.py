#!/usr/bin/env python3
"""A course set's high scores: the table the game starts from at power on,
as text in the set's directory (hiscores.txt; a set without one takes
cross/'s, DEFAULT), put by the set's image (setimage.py) in bank 2's
$BEC0-$BF9F (224 bytes), which flow_start copies to the logic's $DF00
(the native: rehost.py's logic_data.asm b2_hiscores, base 0;
main.asm flow_start).

A line an entry, the highest first:
  NAME SCORE ROUTE [TIME]
NAME   1-3 of A-Z and '.' (the name entry's letters, rk_step: a default is a
       name a player could enter)
SCORE  the points, tens (the game shows 7 digits and a 0), 10-99,999,990
ROUTE  '-' none (no icon), '1' stage 1 alone, else the
       forks taken, L or R, 1-4 of them (the route icon's path: v_route_code, the
       stages reached)
TIME   the goal's record, M'SS"TH (a goal's only: 4 forks)

An entry's 32 bytes, as the game keeps them (the ranking's routines
rk_place, rk_new, rk_entries, rk_time):
  +0-+3    the score's BCD, high first (+0's high digit never shown)
  +4       the route icon's sprite, #9E + v_route_code (v_route_code: the stages' route
           codes summed, stage_route_codes, each its stage's `route`, coursec.py; honours.py
           ROUTES), 0 none
  +5-+12   the score's digits as tiles (rk_digits': written again at each
           showing; here as it writes them)
  +15-+17  the name's tiles (the letter + #0B; the table's letters,
           honours.py TABLE_TILES)
  +25-+31  the time's: the minutes, ' (#28), the seconds' two, " (#29), the
           tenths, the hundredths, each digit + 1 (rk_time's)
  the rest 0 (blank cells)

check() refuses what the game can't take or show: not 7 entries; a score
not under the one above (rk_place takes the first entry a score is not
under: the table sorted, no ties), not tens, past 99,999,990; a name not of
the alphabet's letters; a route not of the set's (its forks: 4 at most, the
set's 15 stages; its icon by the set's route codes); a time not M'SS"TH or without the goal's route.

Usage: hiscores.py check SETDIR         (the table's entries, or its errors)
       hiscores.py bytes SETDIR out.bin (its 224 bytes)
"""
import os
import sys

AT = 0xBEC0                     # bank 2's table (ROM address), flow_start's b2_hiscores
SIZE = 7 * 32
TILES = ' 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.</\'"'    # (honours.py TABLE_TILES: the tiles' order)
NAME_OK = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ.'                  # (the name entry's alphabet but rub-out and END)
FIRST = (0, 1, 3, 6, 10)        # a stage's first index, by its level (coursec.py LEVEL)
ICONS = (0x9E, 0xBC)            # the route icons' sprites (honours.py ROUTES)
FILE = 'hiscores.txt'
# a set without its hiscores.txt: cross/'s, the game's own
DEFAULT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'courses', 'cross', FILE)


def default_path():
    """DEFAULT, cross/'s hiscores.txt, or a refusal where it is missing: the
    table of a set without one (no traceback)."""
    if not os.path.exists(DEFAULT):
        raise SystemExit(f'hiscores.py: cross/\'s {FILE} ({DEFAULT}) is missing: the table of a set without one')
    return DEFAULT


class TableError(Exception):
    pass


def node(route, codes):
    """v_route_code at the route's end: the set's route codes (stage_route_codes: each
    stage's `route`, by its index) summed over the stages it reached."""
    n, rs = 0, 0
    for k, c in enumerate('' if route == '1' else route):
        rs += c == 'R'
        n += codes[FIRST[k + 1] + rs]
    return n


def bcd(score):
    s = f'{score // 10:08d}'
    return bytes(int(s[i]) << 4 | int(s[i + 1]) for i in range(0, 8, 2))


def digits(score):
    """rk_digits: the 7 digits from +0's low one, blank before the first
    other, each the digit + 1; then a 0 (#01)."""
    out, on = [], False
    for ch in f'{score // 10:08d}'[1:]:
        on = on or ch != '0'
        out.append(int(ch) + 1 if on else 0)
    return out + [1]


def time_tiles(t):
    m, rest = t.split("'")
    s, th = rest.split('"')
    if not (len(m) == 1 and len(s) == 2 and len(th) == 2 and (m + s + th).isdigit() and s < '60'):
        raise ValueError(t)
    return [int(m) + 1, 0x28, int(s[0]) + 1, int(s[1]) + 1, 0x29, int(th[0]) + 1, int(th[1]) + 1]


def entry(name, score, route, time, codes):
    e = bytearray(32)
    e[0:4] = bcd(score)
    e[4] = 0 if route == '-' else ICONS[0] + node(route, codes)
    e[5:13] = bytes(digits(score))
    for k, ch in enumerate(name):
        e[15 + k] = TILES.index(ch)
    if time:
        e[25:32] = bytes(time_tiles(time))
    return bytes(e)


def read(path):
    """[(name, score, route, time)] from the set's hiscores.txt."""
    rows = []
    for n, line in enumerate(open(path), 1):
        t = line.split('#', 1)[0].split()
        if not t:
            continue
        if len(t) not in (3, 4):
            raise TableError(f'{path}:{n}: NAME SCORE ROUTE [TIME], not {line.strip()!r}')
        try:
            score = int(t[1].replace(',', ''))
        except ValueError:
            raise TableError(f'{path}:{n}: the score {t[1]!r}')
        rows.append((t[0], score, t[2], t[3] if len(t) == 4 else None))
    return rows


def check(rows, codes):
    """The table's errors: what the game can't take or show (codes: the
    set's route codes, a stage each)."""
    err = []
    if len(rows) != 7:
        err.append(f'{len(rows)} entries, not 7')
    for k, (name, score, route, time) in enumerate(rows):
        w = f'entry {k + 1} ({name})'
        if not 1 <= len(name) <= 3 or any(c not in NAME_OK for c in name):
            err.append(f'{w}: a name is 1-3 of A-Z and \'.\'')
        if score % 10 or not 10 <= score <= 99_999_990:
            err.append(f'{w}: the score {score:,d} not tens, 10 to 99,999,990')
        if k and score >= rows[k - 1][1]:
            err.append(f'{w}: {score:,d} not under the entry above ({rows[k - 1][1]:,d}): '
                       'the table sorted, the highest first, no ties')
        if route not in ('-', '1') and not (1 <= len(route) <= 4 and set(route) <= set('LR')):
            err.append(f'{w}: the route {route!r} (-, 1, or 1-4 forks L/R)')
        elif route not in ('-', '1') and len(codes) != 15:
            err.append(f'{w}: a route, but the set has {len(codes)} stages (the routes\' tree 15)')
        elif route != '-' and not ICONS[0] <= ICONS[0] + node(route, codes) <= ICONS[1]:
            err.append(f'{w}: the route {route!r} past the icons')
        if time:
            try:
                time_tiles(time)
            except ValueError:
                err.append(f'{w}: the time {time!r} (M\'SS"TH)')
            if len(route) != 4:
                err.append(f'{w}: a time without the goal (a route of 4 forks)')
    return err


def table(rows, codes):
    """The 224 bytes (codes: the set's route codes)."""
    out = b''.join(entry(*r, codes) for r in rows)
    assert len(out) == SIZE
    return out


def of_set(setdir, codes):
    """The set's table's bytes: its hiscores.txt's, cross/'s (DEFAULT)
    without one; codes: the set's route codes (coursec.py's stages'
    `route`), the icons'."""
    path = os.path.join(setdir, FILE)
    if not os.path.exists(path):
        path = default_path()
    rows = read(path)
    err = check(rows, codes)
    if err:
        raise TableError(f'{path}: ' + '; '.join(err))
    return table(rows, codes)


def show(data):
    lines = []
    for k in range(7):
        e = data[32 * k:32 * k + 32]
        v = int(e[:4].hex()) * 10
        name = ''.join(TILES[t] for t in e[15:18]).rstrip()
        tm = ''.join(TILES[t] for t in e[25:32]).strip()
        lines.append(f'{k + 1}  {v:>11,d}  {name:3s}  icon {e[4]:02X}  {tm}')
    return '\n'.join(lines)


def main(cmd, setdir, out=None):
    import coursec
    try:
        data = of_set(setdir, [st.route for st in coursec.read_set(setdir).stages])
    except TableError as e:
        raise SystemExit(f'hiscores.py: {e}')
    if not os.path.exists(os.path.join(setdir, FILE)):
        print(f'{setdir}: no {FILE}: cross/\'s ({DEFAULT})')
    if cmd == 'bytes':
        open(out, 'wb').write(data)
    print(show(data))


if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[1] not in ('check', 'bytes') or (sys.argv[1] == 'bytes') != (len(sys.argv) == 4):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
