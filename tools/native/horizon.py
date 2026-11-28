#!/usr/bin/env python3
"""The horizon (src/native/horizon.asm): per stage what the native keeps in
screen A's tails while the race shows, as 8 ZX0 streams one after the other
(disc_job_x.asm hz_stage reads them, gfx.asm gfx_hz_unpack unpacks them to T0-T7, T k = HZ_T + k * #800):

  T0-T3   64 bytes (the keys: #FF, none drawn; in T0 also the render
          state's place, then the stage's: its first row's nametable row,
          its rows, the rows above the 8 kept, the magic, then per kept
          row its lines all sky the whole way round: SKYL), then rows 2k
          and 2k + 1 of the panorama's bottom 8 (128 cells each: its
          image's address, low byte, | 1 for the page after)
  T4-T7   row r of each image (4 bytes: its line r, the race's pens), the
          first all sky; in stage 0's past its images (57 at most) the
          start's banner's second rows (tools/native/banner.py into_horizon)

The panorama is CROSS COUNTRY's (tools/native/skyline.py: drawn for the
CPC, a pixel its pen, 4 lines a row), its place the logic's: stage_objects's table
at stage_panoramas (v_panorama_top, v_panorama, v_panorama_rows per stage) gives its first row's nametable
row and its rows (the logic's panorama in bank 4, their words, unused);
TALLER's drawn with rows more on top (their bottom row where the logic's:
the first row's nametable row less, the rows more; the native reads them
from T0, the logic's v_panorama_top and v_panorama_rows nothing else reads).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'sprites'))
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
import banner  # noqa: E402
import convert  # noqa: E402
import cpcref  # noqa: E402
import gate  # noqa: E402
import skyline  # noqa: E402
import tables  # noqa: E402

TABLE = 0x52B0                  # stage_objects's: 5 bytes a stage
STAGES = 15
KEPT = 8                        # rows kept (the bottom ones)
IMAGES = 80
KEYS = 50                       # (LINES)
MAGIC = 0xC35A
TALLER = (3, 6, 9)              # 3a, 4a, 4d: the logic's one row, skyline.py's more


def place(rom, st):
    """(nametable row of its first (v_horizon_row 0), its rows): stage_objects's."""
    a = TABLE + 5 * st
    dst = rom[a] | rom[a + 1] << 8
    return (dst - 0xD500) // 64 + 8, rom[a + 4]


def flip(img):
    """An image (16 bytes) mirrored (start.py's: the cells flipped)."""
    out = bytearray()
    for r in range(4):
        row = img[4 * r:4 * r + 4]
        out += bytes(((b & 0xAA) >> 1) | ((b & 0x55) << 1) for b in reversed(row))
    return bytes(out)


def address(i):
    """Image i's address byte: low byte of #40 + 4 i, | 1 past the page."""
    o = 0x40 + 4 * i
    return (o & 0xFF) | (o >> 8)


SKYL = 59                       # T0's: per kept row 2k, 2k + 1 a byte, its lines
                                # (bit r, + 4 for 2k + 1) all sky the whole way
                                # round (horizon.asm hz_own); T0's 60-61 never
                                # the gate's magic; then a byte: bit r, row r may
                                # key lines plain (those, or 8 cells all sky)


def stage(rom, st):
    """The 8 streams' bytes (unpacked) for stage st: its panorama's cells
    (skyline.py), one image per cell's pixels."""
    top0, n = place(rom, st)
    assert top0 + n == 16, st                   # (hz_params: the rows shown, NTOT + 12
    roff = max(0, n - KEPT)                     # - v_horizon_row - v_shape_rows, its bottom row's 15)
    if st in TALLER:                            # (rows more on top: the bottom
        assert roff == 0 and n < skyline.ROWS[st] <= KEPT, (st, n)     # one in place)
        top0, n = top0 + n - skyline.ROWS[st], skyline.ROWS[st]
        assert top0 > 0
    assert n - roff == skyline.ROWS[st], (st, n - roff)
    p = skyline.panorama(st)
    sky = tables.stage_inks(rom)[tables.stage_colours(rom)[st][0]]
    assert all(convert.INKS[q] != sky for r in p.px for q in r if q), \
        f'stage {st}: a pen of the sky\'s ink (lost in it)'
    index = {bytes(16): 0}
    cells = []
    for row in p.cells():
        img = [bytes(cpcref.mode0(px[2 * j], px[2 * j + 1]) for j in range(16)) for px in row]
        cells.append([address(index.setdefault(b, len(index))) for b in img])
    assert len(index) <= IMAGES, (st, len(index))
    skyl = [sum(1 << (4 * (r & 1) + j) for r in range(len(cells)) if r // 2 == k
                for j in range(4) if not any(p.px[4 * r + j])) for k in range(4)]
    sky_cell = address(0)                       # (rows that may key a line plain:
    maybe = sum(1 << r for r, row in enumerate(cells)   # one all sky round, or 8
                if skyl[r // 2] >> 4 * (r & 1) & 15     # cells all sky, the HUD's
                or any(all(row[(c + i) % 128] == sky_cell for i in range(8)) for c in range(128)))
    assert 2 * (KEPT - 1) + 1 + 2 * roff < 0x20, st     # (a row's key's high byte:
                                                        # horizon.asm's plain ones | #A0, #C0)
    while len(cells) < KEPT:
        cells.append([address(0)] * 128)
    streams = []
    for k in range(4):
        head = bytearray([0xFF] * KEYS + [0] * 14)
        if k == 0:
            head[50:59] = bytes([0, 0, 0, 0, top0, n, roff, MAGIC & 0xFF, MAGIC >> 8])
            head[SKYL:SKYL + 4] = bytes(skyl)
            head[SKYL + 4] = maybe
            assert head[60] | head[61] << 8 != GATE_MAGIC, st      # (gate.asm gate_frame)
        streams.append(bytes(head[HEAD[k]:]) + bytes(cells[2 * k]) + bytes(cells[2 * k + 1]))
    for r in range(4):
        streams.append(b''.join(img[4 * r:4 * r + 4] for img in index).ljust(4 * IMAGES, b'\0'))
    if st == banner.STAGE:                      # (the start line's: its banner; the
        assert len(index) <= banner.IMAGES, (st, len(index))      # start's cells the sheet's)
        assert skyline.sheet(False) == 0, 'art/scenery.aseprite: the start\'s cells not its horizon\'s'
        streams = banner.into_horizon(streams)
    return streams, len(index)


# where T0-T3's streams start: T0 at its stage's values (54: what is before
# them, the keys and the render state's, and T1-T3's 64, the game's: the
# interrupt unpacks them, disc_job.asm)
HEAD = (54, 64, 64, 64)
PARTS = (4, 2, 2)                # streams a disc read (gfx.asm's buffer)


def parts(rom, zx0):
    """Per stage: its PARTS, each its streams ZX0, one after the other."""
    out = []
    for st in range(STAGES):
        streams, n = stage(rom, st)
        z = [zx0(s) for s in streams]
        ps, i = [], 0
        for k in PARTS:
            ps.append(b''.join(z[i:i + k]))
            i += k
        out.append(ps)
    return out


# --- the checkpoints' gate (src/native/gate.asm) -------------------------
# ro_gate_or_arches writes the logic's into its name table by v_gate_size (8 far .. 1 near);
# the native draws its own, CROSS COUNTRY's arch (tools/native/gate.py: per
# size its cells, line pair, byte, image), sizes 1 and 2 size 3's.  As a
# stage's horizon (disc_job_x.asm hz_stage, GATE_HZ: the horizon off while it
# shows), its 8 streams: T0-T3 64 bytes (keys #FF; in T0 the magic
# GATE_MAGIC at 60), then 256 (T0: per size 1-8 its cells' address and
# count, then cells: line pair, byte, image's address), T4-T7 320: the
# images (16 bytes each); what is left of T0-T3's for more.
GATE_MAGIC = 0xA55A
GATE_NEAR = 3


def gate_streams():
    """The gate's 8 streams."""
    t = [bytearray([0xFF] * KEYS + [0] * 14) + bytearray(256) for _ in range(4)]
    t += [bytearray(4 * IMAGES) for _ in range(4)]
    t[0][60:62] = bytes([GATE_MAGIC & 0xFF, GATE_MAGIC >> 8])
    free = [[k, 64 if k < 4 else 0] for k in range(8)]   # (chunk, its next byte)
    free[0][1] += 24                                     # (the sizes' table)

    def take(n, chunks):
        for f in free:
            if f[0] in chunks and f[1] + n <= len(t[f[0]]):
                f[1] += n
                return f[0], f[1] - n
        raise SystemExit('horizon.py: the gate has no room')
    sizes = {c: gate.cells(c) for c in range(GATE_NEAR, 9)}
    images = {}
    for c in sorted(sizes):
        for _, _, img in sizes[c]:
            images.setdefault(img, None)
    lists = {}
    for c in range(GATE_NEAR, 9):                        # (the cells first)
        lists[c] = take(4 * len(sizes[c]), (0, 1, 2, 3))
    for img in images:                                   # (then T4-T7's)
        k, o = take(16, (4, 5, 6, 7, 0, 1, 2, 3))
        t[k][o:o + 16] = img
        images[img] = HZ_T + 0x800 * k + o
    for c in range(GATE_NEAR, 9):
        k, o = lists[c]
        for i, (p, x, img) in enumerate(sizes[c]):
            a = images[img]
            assert x % 4 == 0
            if any(b and 0 in cpcref.mode0_pens(b) for b in img):
                x |= 1                      # (a byte part see-through: gate.asm masks it)
            t[k][o + 4 * i:o + 4 * i + 4] = bytes([p, x, a & 0xFF, a >> 8])
        sizes[c] = (HZ_T + 0x800 * k + o, len(sizes[c]))
    for c in range(1, 9):
        at, n = sizes[max(c, GATE_NEAR)]
        t[0][64 + 3 * (c - 1):64 + 3 * c] = bytes([at & 0xFF, at >> 8, n])
    return [bytes(s[HEAD[k]:]) if k < 4 else bytes(s) for k, s in enumerate(t)]


HZ_T = 0x8640                   # (src/native/horizon.asm)


def gate_parts(zx0):
    """The gate's streams as a stage's PARTS (after the stages': GATE_HZ)."""
    z = [zx0(s) for s in gate_streams()]
    ps, i = [], 0
    for k in PARTS:
        ps.append(b''.join(z[i:i + k]))
        i += k
    return ps
