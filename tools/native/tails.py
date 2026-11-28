#!/usr/bin/env python3
"""The game's flow's code (tools/native/rehost.py flow_code.asm) placed where
the screens' memory isn't shown: with 64-byte
lines (25 character rows), each 2K block of a screen shows 1600 bytes, and
the last 448 (&640-&7FF) are free; screen A also shows the static screens
(the music select, the map, the ranking: 80-byte lines, 24 rows), which
leave it only the last 128 (&780-&7FF).  These tails are always in the
CPU's view whatever bank is at &4000; what they can't hold goes to base 1
(flow_rest.asm, src/native/flow.asm).  The rest of five of them is the
start's banner's (ROOM: src/native/banner.asm).

The code is cut at its labels into blocks, its relative jumps made absolute
(a block's target may be in another tail), and the blocks placed in order,
a tail filled before the next is taken; where a tail ends inside a run of
blocks that fall through, a jump to the next block ends it.  A loop of
djnz stays in one tail.

Writes tails.asm (an org per tail), assembled with the core
(src/native/core.asm), split out by tools/native/split.py and kept in bank
C6 until the core copies it to its places, and flow_rest.asm.

An include in the sources (a file the build writes beside flow_code.asm:
texts.py's cd_hud.asm and rk_your.asm) is taken in as its lines, so that the
blocks hold its bytes.

Usage: tails.py flow_code.asm [more.asm ...] tails.asm flow_rest.asm
       (the code's sources in order: rehost.py's flow, then ours, src/
       native/states.asm)
"""
import os
import re
import subprocess
import sys
import tempfile

# (address, bytes): screen B's, then screen A's (tools/native/split.py)
TAILS = ([(0xC640 + k * 0x800, 448) for k in range(8)]
         + [(0x8780 + k * 0x800, 128) for k in range(8)])
# the flow's bytes of those whose rest is the start's banner's (src/native/
# banner.asm: its code and first rows; the placement as it was: B2's code
# ended at #D7A0, A4's at #A7C5, A5-A7 had only their stubs)
ROOM = {2: 0x161, 12: 0x49, 13: 3, 14: 3, 15: 3}


def room(k):
    return ROOM.get(k, TAILS[k][1])
LABEL = re.compile(r'^([A-Za-z_][A-Za-z0-9_]*):')
ENDS = re.compile(r'^\s*(ret|reti|retn|jp\s+\(\w+\)|jp\s+[^,]+|jr\s+[^,]+)\s*(;.*)?$')


def blocks(lines):
    """[(label or None, lines)]"""
    out = [(None, [])]
    for line in lines:
        m = LABEL.match(line)
        if m:
            out.append((m.group(1), [line]))
        else:
            out[-1][1].append(line)
    return out


def absolute(line):
    """jr -> jp (djnz kept)"""
    return re.sub(r'^(\s*)jr(\s)', r'\1jp\2', line)


def falls_through(lines):
    for line in reversed(lines):
        code = line.split(';')[0].strip()
        if not code or LABEL.match(code) or re.match(r'assert\b', code):
            continue
        if code.startswith(('db ', 'dw ', 'ds ')):
            return False
        return not ENDS.match(code)
    return True


def sizes(bl):
    """Each block's bytes: the code assembled alone, what it names from
    elsewhere given as 0."""
    names = [n for n, _ in bl if n]
    src = []
    for n, ls in bl:
        src += [l for l in ls if not re.match(r'\s*assert\b', l)]    # (no bytes; the names they
                                                                    # check the core's)
    src.append('flow_tails_end:')
    defined = set()
    tmp = tempfile.mkdtemp()
    path = os.path.join(tmp, 't.asm')
    for _ in range(40):
        head = ''.join(f'{d} equ 0\n' for d in sorted(defined))
        open(path, 'w').write(head + ' org #1000\n' + '\n'.join(src) + '\n')
        r = subprocess.run(['rasm', path, '-o', os.path.join(tmp, 't'), '-s', '-os',
                            os.path.join(tmp, 't.sym')], capture_output=True, text=True)
        missing = set(re.findall(r'keyword \[([A-Za-z_0-9]+)\] not found', r.stdout + r.stderr))
        if not missing:
            break
        defined |= {m for m in missing}
    else:
        raise SystemExit('tails.py: the flow code does not assemble alone')
    sym = {}
    for line in open(os.path.join(tmp, 't.sym')):
        f = line.split()
        if len(f) >= 2 and f[1].startswith('#'):
            sym[f[0].lower()] = int(f[1][1:], 16)
    at = [0x1000] + [sym[n.lower()] for n in names] + [sym['flow_tails_end']]
    return [b - a for a, b in zip(at, at[1:])]


def source(src, build):
    """src's lines, an include's (a file in build) taken in."""
    out = []
    for line in open(src).read().split('\n'):
        m = re.match(r'^\s*include\s+"([^"]+)"', line)
        if m:
            path = os.path.join(build, m.group(1))
            assert os.path.exists(path), f'tails.py: {src}: {m.group(1)} not in {build}'
            out += [ln for ln in open(path).read().split('\n') if ln.strip()]
        else:
            out.append(line)
    return out


def main(*args):
    *srcs, out, rest_out = args
    build = os.path.dirname(os.path.abspath(srcs[0]))      # (flow_code.asm's: the build's)
    lines = [absolute(line) for src in srcs for line in source(src, build)]
    bl = blocks(lines)
    size = sizes(bl)
    # no tail may end inside a djnz's loop: from its target's block to its own
    index = {n: i for i, (n, _) in enumerate(bl) if n}
    keep = set()
    for i, (_, ls) in enumerate(bl):
        for line in ls:
            m = re.match(r'^\s*djnz\s+(\w+)', line)
            if m and m.group(1) in index:
                keep.update(range(index[m.group(1)] + 1, i + 1))
    tails, cur, used = [], [], 0
    for i, (n, ls) in enumerate(bl):
        if len(tails) < len(TAILS) and used + size[i] + 3 > room(len(tails)):
            if i in keep:
                raise SystemExit(f'tails.py: a djnz loop at {n} does not fit a tail')
            while len(tails) < len(TAILS) and (cur or size[i] + 3 > room(len(tails))):
                if falls_through(cur):          # on in the next tail (or base 1)
                    cur.append(f'        jp {n}                  ; (on, in the next tail)')
                tails.append(cur)
                cur, used = [], 0
        cur += ls
        used += size[i]
    if len(tails) < len(TAILS):
        tails.append(cur)
        cur = []
    body = ['; generated by tools/native/tails.py: the flow\'s code in the screens\' tails',
            f'TAILS_N equ {len(tails)}']
    for k, t in enumerate(tails):
        at = TAILS[k][0]
        body += ['', f'        org #{at:04X}', f'tail_{k}:'] + t
        body.append(f'        assert $ <= #{at + room(k):04X}')
    open(out, 'w').write('\n'.join(body) + '\n')
    open(rest_out, 'w').write('; generated by tools/native/tails.py: the flow\'s code the tails '
                              'could not hold\n' + '\n'.join(cur) + '\n')
    print(f'{sum(size)} bytes: {len(tails)} tails, {used if cur else 0} in base 1')


if __name__ == '__main__':
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
