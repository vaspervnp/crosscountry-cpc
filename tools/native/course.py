#!/usr/bin/env python3
"""The native logic's course data and RAM map.

The logic keeps its variables, at the same offsets within their pages,
in base RAM 1 (src/native/logic.asm):

  logic $C000-$C4FF  ->  &4000-&44FF   (game variables, the 16 objects)
  logic $CA00-$CCFF  ->  &4500-&47FF   (curve profile, scroll tables)
  logic $CE00-$D0FF  ->  &4800-&4AFF   (the objects' depth lists)
  logic $DE00-$DEFF  ->  &4B00-&4BFF   (persistent: time, score, ...)

and the current stage's four lists (profiles, physics, objects, shapes) in
its stage area, loaded from a bank at a stage's start (src/native/core.asm
stage_load); the fork section's and stage 0's profiles and physics stay.
Bank 5 (the curve profiles, their sequences, the stage palettes) is bank
C7 as it is.

Writes, into outdir:
  ram_vars.asm    Vxxxx equ: the logic's variables at their native places
  course_data.asm the stage table, the lists, the shape records and their
                  sequences (pointers relocated)
  stages.bin      the stages' lists, for the disc: each in sectors of its
                  own (as many as it takes, none across a track: the
                  largest first, each into the first track with room), from
                  track STAGES_TRACK (src/native/stage.asm stage_lists reads
                  a stage's into the stage area of base 1 when it starts)
  stages.trk      that track, for the disc (the Makefile's disc_put.py)
  depth_c5.bin    the shapes' depth tables (bank 2), kept in C5 (DEPTH_AT)
                  until a shape loads its own into base 1
  course_map.json the logic's addresses of the course's data and their native
                  places (for the harness's pointer translation)

Read from the course set's image (setimage.py: the set's data at the
logic's bank addresses) and the RAM map (data/ram.txt: the logic's
variables the native keeps, frozen).

Usage: course.py set.img outdir
"""
import os
import json
import sys

import frozen

PAGES = ((0xC000, 0xC500, 0x4000), (0xCA00, 0xCD00, 0x4500), (0xCE00, 0xD100, 0x4800),
         (0xDE00, 0xDF00, 0x4B00))
# the flow's too (not in the race traces' snapshots): the ranking's
# screen image (and the ending's buffers) where a stage's lists are kept
# in a race (the stage area), and the high-score table
FLOW_PAGES = ((0xD400, 0xDA00, 0x4C00), (0xDF00, 0xDFE0, 0x5200))
STAGES = 0x5230             # 16 x (profiles, physics, objects, shapes) in bank 3
STAGE_N = 15                # (the 16th: the fork section's profiles and physics)
LIST_END = 0xBFD2           # (bank 3's lists end before it: tools/native/coursec.py LISTS_END)
STAGE_AREA = 0x600          # base 1's room for a stage's lists (the largest: 1445;
                            # the ranking's screen image: FLOW_PAGES)
# where the stages' lists are kept, until a stage needs them (the disc):
# tracks STAGES_TRACK to STAGES_END - 1 (34 sectors of 36; the AMSDOS files'
# before them, tools/native/gfx.py AREAS' sprite graphics after); the only
# place the first is written (stages.trk: the disc's)
STAGES_TRACK, STAGES_END, SECTORS = 12, 16, 9
DEPTH = (2, 0xB680, 22 * 96)       # bank 2: per shape, 48 depths -> line (pr_car4)
DEPTH_AT = (0xC5, 0x3000)           # kept in C5; the shape's into base 1 (shape_set)
SHAPE_SEQS = 0x48E3         # per sequence 1-29: -> its (shape, horizon) pairs, #FF
SHAPE_DELTA = 0x48CF        # per shape: its widening (22: the last two are shape_seqs's)
SHAPES = 0x4A74             # 22 records of 16 bytes
SHAPE_N = 22
TABLES = ((0x52B0, 0x52FB, 'stage_panoramas'), (0x52FB, 0x5323, 'stage_fades'),
          (0x5323, 0x5332, 'stage_route_codes'), (0x5332, 0x5390, 'stage_time_traffic'))


def native(addr):
    """The native address of a logic RAM address (None: not kept)."""
    for lo, hi, at in PAGES + FLOW_PAGES:
        if lo <= addr < hi:
            return addr - lo + at
    return None


def word(rom, a):
    return rom[a] | rom[a + 1] << 8


def b3(p):
    return 3 * 0x4000 + p - 0x8000


def db(data, per=16):
    return ['        db ' + ','.join('#%02X' % b for b in data[i:i + per])
            for i in range(0, len(data), per)]


def list_size(rom, p, kind):
    """A list's bytes to its terminator, its end record's included:
    profiles 3 a record to s #FF, physics 4 to way #FF, objects and shapes
    4 to the distance #FFFF (2)."""
    a = b3(p)
    if kind < 2:
        n, at = 3 + kind, 2
        while rom[a + at] != 0xFF:
            at += n
        return at + n - 2
    at = 0
    while word(rom, a + at) != 0xFFFF:
        at += 4
    return at + 2


def stage_lists(rom):
    """Per stage (16) its lists' addresses; their sizes (each to its
    terminator: what follows the last, bank 3's free bytes, no stage's);
    per stage 0-14 its lists' bytes (profiles, physics, objects, shapes:
    the stage area's)."""
    stages = [[word(rom, STAGES + 8 * st + 2 * k) for k in range(4)] for st in range(16)]
    starts = sorted(set(p for st in stages for p in st) | {LIST_END})
    size = {}
    for st in stages:
        for kind, p in enumerate(st):
            size[p] = list_size(rom, p, kind)
            assert p + size[p] <= next(q for q in starts if q > p), \
                f'course.py: the list at ${p:04X} runs into the next'
    datas = [b''.join(rom[b3(p):b3(p) + size[p]] for p in st) for st in stages[:STAGE_N]]
    return stages, size, datas


def main(img_path, outdir):
    rom = open(img_path, 'rb').read()
    assert len(rom) == 0x40000, f'course.py: {img_path}: not a set\'s image (setimage.py)'
    # the variables
    out = ['; generated by tools/native/course.py: the logic\'s variables']
    names = frozen.ram_names()              # (ram.txt's: each its name)
    for v in frozen.ram():
        at = native(v)
        assert at is not None, f'course.py: data/ram.txt: ${v:04X} not in the pages'
        if v in names:                      # (a variable nothing names: no equ)
            out.append(f'{names[v]} equ #{at:04X}')
    out.append(f'STAGE_ROOM equ #{STAGE_AREA:X}           ; (the stage area\'s length)')
    open(os.path.join(outdir, 'ram_vars.asm'), 'w').write('\n'.join(out) + '\n')

    # bank 3: the lists, each to the next one's start
    stages, size, datas = stage_lists(rom)
    free = [SECTORS] * (STAGES_END - STAGES_TRACK)      # (per track: its sectors left)
    at, blob, end = [None] * STAGE_N, bytearray(len(free) * SECTORS * 512), 0
    for k in sorted(range(STAGE_N), key=lambda k: -len(datas[k])):     # (the largest first)
        assert len(datas[k]) <= STAGE_AREA
        n = -(-len(datas[k]) // 512)
        t = next((t for t, left in enumerate(free) if left >= n), None)
        assert t is not None, 'course.py: no room for the stages\' lists'
        at[k] = (STAGES_TRACK + t, SECTORS - free[t])
        free[t] -= n
        o = (t * SECTORS + at[k][1]) * 512
        blob[o:o + len(datas[k])] = datas[k]
        end = max(end, o + n * 512)
    blocks = []
    for k, st in enumerate(stages[:STAGE_N]):
        offs = [sum(size[q] for q in st[:j]) for j in range(4)]
        blocks.append((at[k][0], 0xC1 + at[k][1], datas[k], offs, st))
    open(os.path.join(outdir, 'stages.bin'), 'wb').write(bytes(blob[:end]))   # (a gap: zeros)
    open(os.path.join(outdir, 'stages.trk'), 'w').write(f'{STAGES_TRACK}\n')

    out = ['; generated by tools/native/course.py: the course data', '']
    out.append('; per stage 0-14: where its lists are on the disc (track, sector,')
    out.append('; length), then in the stage area: its profiles, physics, objects,')
    out.append('; shapes')
    out.append('stage_blocks:')
    for track, sector, data, offs, _ in blocks:
        out.append(f'        db {track},#{sector:02X}')
        out.append(f'        dw {len(data)},' + ','.join(str(o) for o in offs))
    resident = (('FORK_PROFILES', stages[15][0]), ('FORK_PHYSICS', stages[15][1]),
                ('START_PROFILES', stages[0][0]), ('START_PHYSICS', stages[0][1]))
    out.append('; the fork section\'s profiles and physics (stage_step), stage 0\'s (cv_step:')
    out.append('; the course\'s end)')
    for name, p in resident:
        out.append(f'{name}:')
        out += db(rom[b3(p):b3(p) + size[p]])
    bank, lo, n = DEPTH
    depth = rom[bank * 0x4000 + lo - 0x8000:bank * 0x4000 + lo - 0x8000 + n]
    open(os.path.join(outdir, 'depth_c5.bin'), 'wb').write(depth)
    out.append(f'DEPTH_CFG equ #{DEPTH_AT[0]:02X}')
    out.append(f'DEPTH_TABLES equ #{0x4000 + DEPTH_AT[1]:04X}  ; (there: per shape, 96 bytes)')

    # the shapes' records: +5 and +7 point into the scroll table's page
    # ($CBxx); +3 and +9 unused, 0 (roadc.py record)
    out.append('')
    out.append('; per shape: its record (to v_shape_rows)')
    out.append('shape_recs:')
    for i in range(SHAPE_N):
        r = list(rom[SHAPES + 16 * i:SHAPES + 16 * i + 16])
        # (v_shape_lines even: the fork's lines go in pairs,
        # src/native/scroll.asm tb_build's; at most 128)
        assert r[1] and r[1] % 2 == 0 and r[1] <= 0x80, (i, hex(r[1]))
        for k in (5, 7):
            p = r[k] | r[k + 1] << 8
            q = native(p)
            assert q is not None, (i, k, hex(p))
            r[k], r[k + 1] = q & 0xFF, q >> 8
        out += db(r)
    out.append('shape_delta:')
    out += db(rom[SHAPE_DELTA:SHAPE_DELTA + SHAPE_N])
    seqs = [word(rom, SHAPE_SEQS + 2 * i) for i in range(1, 30)]
    lo, hi = min(seqs), SHAPES
    out.append('; per shape sequence 1-29 (v_shape_seq): -> its (shape, horizon) pairs, #FF')
    out.append('shape_seqs:')
    out.append('        dw 0')
    for p in seqs:
        out.append(f'        dw shape_seq+#{p - lo:X}')
    out.append('shape_seq:')
    out += db(rom[lo:hi])
    for a, b, name in TABLES:
        out.append(f'{name}:')
        out += db(rom[a:b])
    open(os.path.join(outdir, 'course_data.asm'), 'w').write('\n'.join(out) + '\n')

    # for the harness: the logic's addresses of the course's data and their
    # native places (a stage's: in the stage area when it is loaded)
    m = {'stages': [[[p, size[p], o] for p, o in zip(st, offs)] for _, _, _, offs, st in blocks],
         'blocks': [data.hex() for _, _, data, _, _ in blocks],
         'resident': [[p, size[p], name.lower()] for name, p in resident],
         'seq': [lo, hi - lo], 'depth': [DEPTH[1], depth.hex()]}
    open(os.path.join(outdir, 'course_map.json'), 'w').write(json.dumps(m))

if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
