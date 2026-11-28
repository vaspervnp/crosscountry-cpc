#!/usr/bin/env python3
"""The sprite graphics: what the game writes into its sprite tiles' VRAM
($2000-$353F, the sprite image's area), for the native's image of it (bank C6
SPR_IMAGE: every other row, tools/sprites/convert.py), src/native/gfx.asm.

  entries   every graphic the game unpacks (its sets' jobs, the stages'
            scripts, the flow's own unpacks and copies), once per block (its
            name: gfx.txt's): the streamer's calls per plane (4: tools/sprites/sets.py),
            and, if it is sprites, where its CPC bytes are on the disc and in
            the image, and how many (the texts' tiles the rally dash's:
            tools/native/texts.py places)
  sets      per set (tile_script, a = 0-30): its entries, 0 last
  stages    per stage (the scripts at gfx_stage_scripts, stage_gfx): its entries, 0 last
  unpacks   the flow's unpacks and copies into the sprite area: the
            unpack's number (gfx.txt's), VRAM address | $4000, entry; 0
            last
  C4        the graphics the game copies as it goes (from GFX_AT in C4,
            up to HZ_AT): the traffic's models (img_models; drawn by place:
            convert.traffic, at full vertical resolution), a ZX0 stream per
            part and model (its even rows, then its odd rows: unpacked by
            src/native/hr.asm hr_load in place, in its buffer's HR_BUF
            bytes: checked here, unzx0), after their index; the crowd's
            pool of tiles and its table (img_crowd: the flag waver drawn for
            the CPC, crowd()), the signs (img_sign: the bends and GAME OVER
            drawn for the CPC, signs()) and the ending's car's frames
            (img_ending), a ZX0 stream each (packed: per sign SIGN_STEP, per
            frame ENDING_STEP); the sets kept in RAM (RESIDENT: their parts'
            ZX0 streams, as on the disc); the next stage's lists read ahead
            (src/native/road_draw.asm lists_in: the largest's room)
  C5        the player car's big frames (img_player, v_car_frame $0A-$19: the crash's,
            the goal's), each its 20 tiles and what goes past them (from
            $2D40 on; the rear views' 20 the native draws itself; drawn by
            place: car_tiles), a ZX0 stream each, from GFX_C5 to GFX_C5_END
            and after the ranking's
  rank      the ranking's page (src/native/flow.asm, screen.asm; honours.py
            bank13(), bank 13 $0000-$0673): its letters
            ($0600-$0673) as they are, its image ($0000-$05FF) in ZX0, at
            RANK_AT in C5; then the car's frames that did not fit
  horizons  per stage its horizon (tools/native/horizon.py) in 3 disc
            reads; where they are (sector, track, bytes, bytes skipped: the
            last first) in C5 from GFX_HZ_C5
  ahead     per stage a fork leads to (AHEAD), its block on the disc (in
            AHEAD_AREA, each from a sector's start:
            tools/native/screens_disc.py's first area ending there): its
            horizon's parts in the order the interrupt reads
            them (T6-T7, T4-T5, T0-T3), then its set's parts (tile_script's, set =
            the stage + 2) in the order they are asked, each ZX0 stream as
            the disc holds it elsewhere, read ahead at its fork into C4's
            LISTS_C4 (the room the larger of the lists and the blocks:
            src/native/disc_job_x.asm fork_ahead); where they are (sector,
            track, bytes, its set's parts' place in LISTS_C4: after the
            horizon's) in C5 at AHEAD_C5, after the car's frames (6 bytes a
            stage)

The disc bytes are written in AREAS (free runs of tracks), never across
two: the parts packed, each from a 16-byte step (a read takes its sector
from the start: what comes before it and it no more than the buffer).

The numbers it needs (the sets, the stages' scripts, each stream's
planes' bytes, where the texts' images go, the traffic's models' places
and parts, the big frames' bytes) are frozen (frozen.py gfx:
data/gfx.txt), every picture our art's by place (the tiles only counted:
a buffer of zeros as long), the course set's lists and horizons its
image's (setimage.py: the functions' rom).

Usage: gfx.py set.img flow_code.asm [ours.asm ...] outdir
    (set.img: setimage.py's; the flow's code: flow_code.asm, then ours,
    src/native/states.asm ...)
    (writes gfx_data.asm, gfx_c4.bin, gfx_c5.bin, rank_c5.bin,
    gfx_<track>.bin per area)
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sprites'))
import convert  # noqa: E402
import sets  # noqa: E402
import screens  # noqa: E402  (zx0)
import horizon  # noqa: E402
import texts  # noqa: E402
from banks import HZ_AT  # noqa: E402  (in C4: the horizon's code, after the graphics)
import course  # noqa: E402  (the stages' lists: read ahead into C4)

convert.PEN.setdefault(15, 0)   # (the car's frames hold a few pixels in palette
                                # entry 15, which no sprite shows)

AREAS = ((16, 12),)                    # (first track, tracks at most): from the stages' end
                                        # to the blocks' (AHEAD_AREA)
ZMAX = 660                              # a part's ZX0 bytes at most (gfx.asm's buffer)
SECTORS = 9
SECTOR = 512
IMAGE_END = 0x3540
CROWD_TABLE = (9, 0x2208, 0x22E4)       # bank, start, end: 20 tiles a crowd
CROWD_JSON = os.path.join(HERE, '..', '..', 'art', 'crowd.json')   # (ours: crowd())
CROWD_AT = 0x3260                       # (img_crowd's 20 tiles in VRAM)
WAVER = ('start set', 0x2FC0)           # the start's set (its block's name, VRAM address):
                                        # at CROWD_AT the waver at rest
ENDING = (0xC, 0x2ED3, 5)               # the ending's car's frames (bank, start, how many:
ENDING_AT = 0x3340                      # 512 bytes each), where img_ending puts one (gfx.asm)
GFX_AT = 0x1C00                         # in C4 (tools/native/banks.py)
SIGNS = 6                               # (v_sign_frame up to $50: the sixth, ro_game_over)
GFX_C5 = 0x1C00                         # in C5 (tools/native/banks.py), up to
GFX_C5_END = 0x27C4                     # GFX_C5_END (then the wheels', the arches': banks.py)
RANK_AT, RANK = 0x3960, (13, 0x0000, 0x0674)    # in C5 (banks.py): bank 13's
RANK_IMAGE = 0x0600                     # (the image, then its letters)
CAR_FIRST, CAR_LAST = 0x0A, 0x19
GFX_HZ_C5 = 0x3840                      # in C5 (tools/native/banks.py)
HR_BUF = 512                            # hr.asm hr_load's buffer (SECTOR_BUF's: gfx_data.asm)
SCENERY_END = (0x2D40 - 0x2000) // 2    # (in the image: the player car's tiles after, img_player's)
RESIDENT = (17, 20)                     # the sets kept in C4 (the fork's, the goal's): their
                                        # parts unpacked from there (gfx.asm s_ask), not read
AHEAD = range(1, 15)                    # the stages a fork leads to: their blocks read
                                        # ahead at it (disc_job_x.asm fork_ahead)
AHEAD_SET = 2                           # (a stage's set: the stage + 2, course.asm sg_pick)
AHEAD_AREA = (28, 4)                    # (first track, tracks at most: the sound's from 32,
                                        # tools/native/sound_disc.py; screens_disc.py AHEAD_TRACK)
SIGN_STEP, ENDING_STEP = 128, 80        # (gfx.asm gfx_sign, gfx_ending: each ZX0 stream's
                                        # place; the last sign's and frame's longer; the
                                        # signs' 128: our order's EXTEND PLAY! 105 bytes)


def word(rom, a):
    return rom[a] | rom[a + 1] << 8


# the routines whose unpacks and copies gfx_data's entries number, in their
# order (flow_unpacks: each entry under the routine it is in; written down,
# the routines' names not telling their order):
# the music select's, the race's start, the map's, the high scores' and the
# endings' start
FLOW_ORDER = ('mus_start', 'cd_start', 'map_start', 'rk_start', 'goal_ending_start')


def flow_unpacks(*paths):
    """The flow's unpacks and copies into the sprite area: (kind, the
    unpack's number (gfx.txt's unpack table), VRAM address, length, hl,
    de), from its code: flow_code.asm and ours (src/native/states.asm ...),
    in FLOW_ORDER's order (each under the label of the routine it is in:
    the entries numbered so); hl, de, bc as last loaded."""
    found = []
    for path in paths:
        regs, at = {}, -1
        for line in open(path):
            m = re.match(r'([A-Za-z_]\w*):', line)
            if m and m.group(1) in FLOW_ORDER:
                at = FLOW_ORDER.index(m.group(1))
            for kind, dst, n, hl, de in flow_unpacks_line(line, regs):
                found.append((at, len(found), kind, hl, dst, n, hl, de))
    out = []
    for at, _, kind, k, dst, n, hl, de in sorted(found):
        assert at >= 0, f'gfx.py: an unpack under none of FLOW_ORDER\'s routines (hl {hl:#x}): add its routine'
        out.append((kind, k, dst, n, hl, de))
    return out


def flow_unpacks_line(line, regs):
    """A line's unpack or copy into the sprite area, if any: [(kind, VRAM
    address, length, hl, de)]; regs: hl, de, bc as last loaded with a
    number (#hhhh or $hhhh, either case, or decimal), forgotten at a label
    (what reaches it from elsewhere) and at any other instruction that may
    change them.  A vdp_planar or vdp_copy whose de isn't known, or into the
    sprite area with hl not known, fails: a load not resolved is never lost."""
    s = line.split(';')[0].strip()
    m = re.match(r'([A-Za-z_][\w.]*):(.*)$', s)
    if m:
        regs.clear()
        s = m.group(2).strip()
    if not s:
        return []
    m = re.match(r'ld\s+(hl|de|bc)\s*,\s*(?:[#$]([0-9A-Fa-f]{1,4})|([0-9]{1,5}))$', s, re.I)
    if m:
        regs[m.group(1).lower()] = int(m.group(2), 16) if m.group(2) else int(m.group(3))
        return []
    m = re.match(r'(call|jp)\s+(vdp_planar|vdp_copy)\b', s, re.I)
    if m:
        hl, de = regs.get('hl'), regs.get('de')
        if de is None:
            raise SystemExit(f'gfx.py: {line.strip()}: its VRAM address (de) not a number loaded before it')
        if not 0x6000 <= de < 0x4000 + IMAGE_END:
            return []                   # (not the sprite area's: the native's screens are its own)
        if hl is None:
            raise SystemExit(f'gfx.py: {line.strip()}: its unpack\'s number (hl) not a number loaded before it')
        return [(m.group(2).lower(), de & 0x3FFF, regs.get('bc'), hl, de)]
    op = s.split()[0].lower()
    dst = s[len(op):].split(',')[0].strip().lower()
    pair = {'h': 'hl', 'l': 'hl', 'd': 'de', 'e': 'de', 'b': 'bc', 'c': 'bc'}.get(dst, dst)
    if op in ('call', 'rst', 'exx', 'ex', 'ldir', 'lddr', 'ldi', 'ldd', 'jp', 'jr', 'ret', 'reti'):
        regs.clear()                    # (changed, or what follows reached otherwise)
    elif op == 'djnz':
        regs.pop('bc', None)
    elif op in ('ld', 'pop', 'inc', 'dec', 'add', 'adc', 'sbc', 'res', 'set', 'rl', 'rr', 'rlc', 'rrc', 'sla',
                'sra', 'srl', 'sll', 'in') and pair in ('hl', 'de', 'bc'):
        regs.pop(pair, None)
    return []


def unpack_name(fz, k):
    """The block of the flow's unpack k (gfx.txt's unpack table)."""
    if k not in fz['unpacks']:
        raise SystemExit(f'gfx.py: the flow\'s unpack {k}: none of gfx.txt\'s (its unpack table: '
                         f'1-{len(fz["unpacks"])})')
    return fz['unpacks'][k]


class Entries:
    def __init__(self, rom, fz):
        self.rom = rom          # (the set's image: crowd()'s lengths alone)
        self.fz = fz            # (frozen.py gfx)
        self.list = []          # (a block's name, calls, VRAM address, CPC bytes)
        self.index = {}
        self.images = texts.ours()

    def add(self, name, dst, raw=None):
        key = (name, raw)
        if key in self.index:
            i = self.index[key]
            assert self.list[i][2] == dst or dst < sets.SPRITES, name
            return i
        if raw is None:                         # (the frozen planes' tiles: counted alone)
            lens = self.fz['planes'][name]
            calls = [n // 128 + 1 for n in lens]
            vram = bytes(4 * max(lens))
        else:
            calls = [1, 1, 1, 1]
            vram = bytes(raw)
        data = b''
        if dst >= sets.SPRITES:
            vram = vram[:IMAGE_END - dst]
            # a copy (the flow's vdp_copy: the player car's tiles, bank 2
            # $8280 to $2D40) blank: the native draws its car itself
            # (src/native/car.asm; the layouts' tiles left out of the
            # sprites, spr_build), its big frames there by place (car_tiles)
            data = bytes(len(vram) // 2) if raw else convert.scenery(name, dst, vram)
            if (name, dst) == WAVER:       # (the crowd's frame 0 there)
                at = (CROWD_AT - dst) // 2
                data = data[:at] + crowd_frame0(self.rom) + data[at + 320:]
            data = texts.placed_at(dst // 32, data, self.fz['texts'][('entry', name, dst, raw)], self.images)
        self.index[key] = len(self.list)
        self.list.append((name, calls, dst, data))
        return self.index[key]


def parts(off, data):
    """An entry's bytes (image offset off) as parts of ZX0 ZMAX at most, each
    a whole number of tiles (16 bytes): [(offset, its ZX0 bytes)]."""
    z = screens.zx0(data)
    if len(z) <= ZMAX or len(data) <= 16:
        return [(off, z)]
    half = len(data) // 32 * 16
    return parts(off, data[:half]) + parts(off + half, data[half:])


def place(entries, hz, ahead):
    """Each entry's parts -> (track, sector) in AREAS; per area its bytes.
    Then the horizons' reads, packed after them (in the last area): per
    stage [(track, sector, bytes read, bytes skipped)], each read from a
    sector's start with what it skips no more than the gfx buffer holds.
    Then the blocks read ahead (ahead: per stage its set's entries), in
    AHEAD_AREA, each from a sector's start: per stage (track, sector, its
    bytes)."""
    where, files = {}, []
    todo = []
    for i, (_, calls, dst, data) in enumerate(entries.list):
        if data:
            for off, z in parts((dst - sets.SPRITES) // 2, data):
                todo.append((i, off, z))
    zs = {}                                     # (each entry's parts' ZX0 bytes)
    for i, off, z in todo:
        zs.setdefault(i, []).append(z)
    buf = max(len(z) for _, _, z in todo)       # (gfx.asm's buffer: GFX_ZMAX)
    for first, tracks in AREAS:
        blob = bytearray()
        room = tracks * SECTORS * SECTOR
        rest = []
        for i, off, z in todo:                  # packed: each from a 16-byte
            pos = -(-len(blob) // 16) * 16      # step, read from its sector's
            if pos % SECTOR + len(z) > buf:     # start (what it skips and it
                pos = -(-pos // SECTOR) * SECTOR    # in the buffer)
            if pos + len(z) > room:
                rest.append((i, off, z))
                continue
            t, sec = divmod(pos // SECTOR, SECTORS)
            where.setdefault(i, []).append((first + t, 0xC1 + sec, off, len(z), pos % SECTOR))
            blob += bytes(pos - len(blob)) + z
        blob += bytes(-len(blob) % SECTOR)
        files.append((first, bytes(blob)))
        todo = rest
    assert not todo, f'{len(todo)} parts without room on the disc'
    first, blob = files[-1]
    blob = bytearray(blob)
    hz_where, seen = [], {}
    for ps in hz:
        if tuple(ps) in seen:                   # (a stage's as another's)
            hz_where.append(seen[tuple(ps)])
            continue
        reads = []
        for z in ps:
            if len(blob) % SECTOR + len(z) > buf:
                blob += bytes(-len(blob) % SECTOR)
            t, sec = divmod(len(blob) // SECTOR, SECTORS)
            skip = len(blob) % SECTOR
            reads.append((first + t, 0xC1 + sec, skip + len(z), skip))
            blob += z
        seen[tuple(ps)] = reads
        hz_where.append(reads)
    blob += bytes(-len(blob) % SECTOR)
    assert len(blob) // SECTOR <= dict(AREAS)[first] * SECTORS
    files[-1] = (first, bytes(blob))
    first, tracks = AHEAD_AREA
    assert all(first >= f + t for f, t in AREAS)
    blob = bytearray()
    ahead_where = {}
    for st, es in sorted(ahead.items()):        # the blocks: the horizon's parts as
        block = b''.join(reversed(hz[st])) + b''.join(z for i in es for z in zs.get(i, []))
        t, sec = divmod(len(blob) // SECTOR, SECTORS)       # read (the last first),
        ahead_where[st] = (first + t, 0xC1 + sec, block)    # then the set's parts
        blob += block + bytes(-len(block) % SECTOR)
    assert len(blob) // SECTOR <= tracks * SECTORS, f'the blocks: {len(blob) // SECTOR} sectors'
    files.append((first, bytes(blob)))
    return where, files, hz_where, ahead_where


def unzx0(mem, hl, de):
    """gfx.asm gfx_dzx0 (rasm's dzx0_standard) on mem as the Z80 runs it,
    its reads and writes in its order (a byte written over before it is
    read is read so): the ZX0 bytes at hl unpacked to de; -> de past them."""
    r = {'a': 0x80, 'cf': 0, 'b': 0, 'c': 0, 'hl': hl}

    def add_a():
        r['cf'], r['a'] = r['a'] >> 7, (r['a'] << 1) & 0xFF

    def rl_bc():                                # (backtrack: a bit into bc)
        add_a()
        r['cf'], r['c'] = r['c'] >> 7, (r['c'] << 1 | r['cf']) & 0xFF
        r['cf'], r['b'] = r['b'] >> 7, (r['b'] << 1 | r['cf']) & 0xFF

    def elias(backtrack=False):                 # (interlaced Elias gamma)
        if backtrack:
            rl_bc()
        while True:
            add_a()
            if not r['a']:                      # (another group of 8 bits)
                v = mem[r['hl']]
                r['hl'] += 1
                r['cf'], r['a'] = v >> 7, (v << 1 | r['cf']) & 0xFF
            if r['cf']:
                return
            rl_bc()

    def copy(src):
        nonlocal de
        for _ in range(r['b'] << 8 | r['c']):
            mem[de] = mem[src]
            de, src = de + 1, src + 1
        r['b'] = r['c'] = 0
        return src

    last, kind = 0xFFFF, 'literals'
    while True:
        if kind == 'literals':
            r['c'] = (r['c'] + 1) & 0xFF
            elias()
            r['hl'] = copy(r['hl'])
            add_a()
            if r['cf']:
                kind = 'new'
                continue
            r['c'] = (r['c'] + 1) & 0xFF
            elias()
        if kind in ('literals', 'copy'):
            copy(de + last - 0x10000)
            add_a()
            kind = 'new' if r['cf'] else 'literals'
            continue
        r['b'], r['c'] = last >> 8, 0xFE        # (a new offset: its MSB)
        elias()
        r['c'] = (r['c'] + 1) & 0xFF
        if not r['c']:
            return de
        b, c, cf = r['c'], mem[r['hl']], r['cf']
        r['hl'] += 1
        b, cf = cf << 7 | b >> 1, b & 1
        c, cf = cf << 7 | c >> 1, c & 1
        last = b << 8 | c
        r['b'], r['c'], r['cf'] = 0, 1, cf
        if not cf:
            elias(True)
        n = (r['b'] << 8 | r['c']) + 1
        r['b'], r['c'] = n >> 8, n & 0xFF
        kind = 'copy'


def traffic(rom, at, fz, full=None):
    """The traffic's models (convert.traffic: 4 cars, 60 tiles each, 32
    bytes a tile; or full, so: hr_test.py's) as a ZX0 stream per part and
    model, its tiles' even rows then their odd rows (src/native/hr.asm
    hr_load: the first half to the image, the rest to hr_odd), each unpacked
    in place in HR_BUF bytes (at the end, unpacked from the start: checked);
    first their index, at at in C4: per stream (part * 4 + model) where it
    starts, then where the last ends.  -> its bytes, the streams' bytes, the
    streams' with the rows as they are (each tile's 8 in turn: measured, the
    other way)."""
    full = convert.traffic(rom) if full is None else full
    cars = [(w - 0x8000) // 32 for w in fz['cars']]    # (their tiles: frozen.py gfx's places in bank C)
    # (the places in bank C's order, each in its own eighth as tc_model_places's: the streams, part * 4 + model, by
    # the k-th place for number k + 1, hr.asm hr_load's index: the order of the place's (h + 2) >> 3 & 3)
    assert [(0x80 + (t >> 3) + 2 >> 3) & 3 for t in cars] == [0, 1, 2, 3]
    streams, other = [], 0
    for first, n in fz['parts']:
        for t in cars:
            part = full[32 * (t + first):32 * (t + first + n)]
            data = convert.even_rows(part) + convert.odd_rows(part)
            z = screens.zx0(data)
            mem = bytearray(HR_BUF)
            mem[HR_BUF - len(z):] = z
            try:                                # (rasm leaves bytes it cannot
                ok = unzx0(mem, HR_BUF - len(z), 0) == len(data)    # pack as they
            except IndexError:                  # are: no ZX0)
                ok = False
            assert ok and mem[:len(data)] == data, f'the traffic\'s part {first}, car {t}: not unpacked in place'
            streams.append(z)
            other += len(screens.zx0(part))
    index, pos = bytearray(), at + 2 * (len(streams) + 1)
    for z in streams + [b'']:
        index += bytes([pos & 0xFF, pos >> 8])
        pos += len(z)
    return bytes(index) + b''.join(streams), sum(map(len, streams)), other


def signs(rom, fz):
    """The signs (img_sign: bank 8 from $02DD, 640 bytes each: v_sign_frame $28-$50)
    in CPC bytes, each tile as art/signs.aseprite draws it in its place
    (art.py by_place: the bends 0-3 and GAME OVER drawn for the CPC where
    the image's tiles are blank or two signs share them); the fifth's tiles
    EXTEND PLAY!'s (frozen.py gfx's texts: the build's)."""
    import art
    bank, lo, n, _ = convert.SIGNS
    at = bank * 0x4000 + lo
    assert lo + SIGNS * n <= 0x4000
    vram = rom[at:at + SIGNS * n]
    data = art.by_place('signs', vram)
    assert data is not None, 'art/signs.aseprite: not there'
    return b''.join(texts.sign_order(texts.placed_at(texts.SIGN_AT, data[k * n // 2:(k + 1) * n // 2],
                                                     fz['texts'][('sign', k)]))
                    for k in range(SIGNS))


def crowd(rom):
    """The crowd (img_crowd: the flag waver, v_slot0_frame 0-10): its pool of tiles in
    CPC bytes and its table (per frame its 20 tiles' numbers): drawn for
    the CPC, art/crowd.aseprite by place (art.py by_place: pool tile i at
    the manifest's place i, the rest blank) and art/crowd.json's table, the
    pool as far as the table reaches."""
    import art
    bank, lo, hi = convert.CROWD
    pool = rom[bank * 0x4000 + lo:bank * 0x4000 + hi]
    table = rom[CROWD_TABLE[0] * 0x4000 + CROWD_TABLE[1]:CROWD_TABLE[0] * 0x4000 + CROWD_TABLE[2]]
    drawn = art.by_place('crowd', pool)
    assert drawn is not None and os.path.exists(CROWD_JSON), 'art/crowd.aseprite, art/crowd.json: not there'
    rows = json.load(open(CROWD_JSON))['crowd_table']
    assert len(rows) * 20 == len(table) and all(len(r) == 20 for r in rows), 'art/crowd.json: not 11 x 20'
    table = bytes(t for r in rows for t in r)
    assert max(table) < len(pool) // 32
    return drawn[:16 * (max(table) + 1)], table


def crowd_frame0(rom):
    """Our frame 0 of the crowd (crowd_frames()'s last's ours: the start
    set's waver at rest), 320 CPC bytes."""
    ours, table = crowd(rom)
    return b''.join(ours[16 * t:16 * t + 16] for t in table[:20])


def ending(rom):
    """The ending's car (img_ending: v_car_frame $BD-$C1, bank C from $2ED3, 512 bytes
    each) in CPC bytes, each tile as art/other.aseprite draws it in its place
    (art.py by_place: the roadster's cockpit, tools/sprites/people.py)."""
    import art
    assert (art.IMAGE_END, art.ENDING) == (IMAGE_END, ENDING[:2])
    at = ENDING[0] * 0x4000 + ENDING[1]
    drawn = art.by_place('other', rom[at:at + ENDING[2] * 512])
    assert drawn is not None, 'art/other.aseprite: not there'
    return drawn


def car_frames(rom, fz):
    """Per v_car_frame from CAR_FIRST: what gfx_car_img writes from $2D40 (its 20 tiles
    and what goes past them): frozen.py gfx's lengths, as many zeros."""
    return [bytes(0x280 + n) for n in fz['car']]


def car_tiles(rom, fz):
    """car_frames in CPC bytes (16 a tile), each tile as art/car_big.aseprite
    draws it in its place (art.py by_place: the manifest's tiles are these,
    in order), not by the tile number it has (one tile can be drawn apart
    in two frames or places)."""
    import art
    frames = car_frames(rom, fz)
    drawn = art.by_place(art.CAR_BIG, b''.join(frames))
    assert drawn is not None, 'art/car_big.aseprite: not there'
    out, at = [], 0
    for f in frames:
        out.append(drawn[at:at + len(f) // 2])
        at += len(f) // 2
    return out


def car_over(rom, fz):
    """Per v_car_frame from CAR_FIRST: its tiles (car_tiles), ZX0."""
    out = [screens.zx0(t) for t in car_tiles(rom, fz)]
    assert max(map(len, out)) <= SECTOR         # (through the core's SECTOR_BUF)
    return out


def rank(rom):
    """The ranking's letters as they are, then its image in ZX0."""
    import honours
    data = honours.bank13()                     # (bank 13's: honours.py's page and letters)
    assert len(data) == RANK[2] - RANK[1]
    z = screens.zx0(data[:RANK_IMAGE])
    assert len(z) <= SECTOR                     # (through screen.asm's SCRATCH)
    return data[RANK_IMAGE:], z


def main(img_path, *rest):
    *flow_paths, outdir = rest
    rom = open(img_path, 'rb').read()           # (the set's image: setimage.py)
    assert len(rom) == 0x40000, f'gfx.py: {img_path}: not a set\'s image (setimage.py)'
    import frozen
    fz = frozen.gfx()
    e = Entries(rom, fz)
    set_lists = [[e.add(n, d) for n, d in jobs] for jobs in fz['sets']]
    stage_lists = [[e.add(n, d) for n, d in recs] for recs in fz['stages']]
    unpacks = []
    found = flow_unpacks(*flow_paths)
    if sorted({k for _, k, *_ in found}) != sorted(fz['unpacks']):
        raise SystemExit(f'gfx.py: the flow\'s unpacks {sorted({k for _, k, *_ in found})}, gfx.txt\'s '
                         f'{sorted(fz["unpacks"])}')
    for kind, k, dst, n, hl, de in found:
        i = e.add(unpack_name(fz, k), dst, n if kind == 'vdp_copy' else None)
        key = (hl, de)
        assert all(u[:2] != key or u[2] == i for u in unpacks), key
        if all(u[:2] != key for u in unpacks):
            unpacks.append((hl, de, i))
    hz = horizon.parts(rom, screens.zx0)
    hz.append(horizon.gate_parts(screens.zx0))   # (GATE_HZ: src/native/gate.asm)
    ahead = {st: set_lists[st + AHEAD_SET] for st in AHEAD}
    assert not {i for es in ahead.values() for i in es} & {i for r in RESIDENT for i in set_lists[r]}
    where, files, hz_where, ahead_where = place(e, hz, ahead)
    hz_zmax = max(len(z) for st in AHEAD for z in hz[st])
    assert hz_zmax <= SECTOR                    # (each fetched to SECTOR_BUF: disc_job_hz.asm hz_part)

    out = ['; generated by tools/native/gfx.py: the sprite graphics\' entries',
           f'GFX_C4          equ #{0x4000 + GFX_AT:04X}',
           f'HR_BUF          equ {HR_BUF}   ; (hr.asm hr_load\'s, in SECTOR_BUF)']
    c4 = bytearray()
    cars, cars_z, cars_other = traffic(rom, 0x4000 + GFX_AT, fz)     # (its index: at GFX_C4)
    pool, table = crowd(rom)
    zs = []                                     # (every stream gfx_c4_image fetches)

    def streams(raw, n, step):                  # each n bytes a stream, step apart
        out_ = bytearray()
        for k in range(len(raw) // n):
            z = screens.zx0(raw[k * n:(k + 1) * n])
            assert k == len(raw) // n - 1 or len(z) <= step, (k, len(z), step)
            zs.append(z)
            out_ += z.ljust(step, b'\0') if k < len(raw) // n - 1 else z
        return bytes(out_)
    # the sets kept in RAM: their entries' parts (as on the disc, where too)
    res_entries = sorted({i for s in RESIDENT for i in set_lists[s]})
    res = {}                                    # entry -> [its parts' C4 addresses]
    res_c4 = bytearray()
    res_json = []
    for name, data in (('TRAFFIC', cars), ('CROWD', pool), ('CROWD_TAB', table),
                       ('SIGNS', streams(signs(rom, fz), 320, SIGN_STEP)),
                       ('ENDING', streams(ending(rom), 256, ENDING_STEP)), ('RES', None), ('LISTS', None)):
        assert name != 'TRAFFIC' or not c4     # (the first)
        out.append(f'{name}_C4{" " * (12 - len(name))}equ GFX_C4+#{len(c4):04X}')
        if name == 'RES':
            for i in res_entries:
                _, calls, dst, edata = e.list[i]
                ps = parts((dst - sets.SPRITES) // 2, edata)
                assert [(off, len(z)) for off, z in ps] == [(off, n) for _, _, off, n, _ in where[i]]
                res[i] = []
                for (off, z), (t, sec, _, n, skip) in zip(ps, where[i]):
                    at = 0x4000 + GFX_AT + len(c4)
                    res[i].append(at)
                    res_json.append({'entry': i, 'c4': at, 'n': n, 'track': t, 'sector': sec, 'skip': skip, 'off': off})
                    zs.append(z)
                    c4 += z
            continue
        if name == 'LISTS':                     # the next stage's, read ahead (up to HZ_AT),
            lists_at = 0x4000 + GFX_AT + len(c4)
            most = max(len(d) for d in course.stage_lists(rom)[2][1:])     # (stage 0's never ahead)
            lists_most = most                   # or at its fork, its block
            most = max([most] + [len(b) for _, _, b in ahead_where.values()])
            c4 += bytes(most)
            continue
        c4 += data
    assert GFX_AT + len(c4) <= HZ_AT, f'C4: the graphics {GFX_AT + len(c4) - HZ_AT} bytes past HZ_AT'
    assert GFX_AT + len(c4) + max(hz_zmax, SECTOR) <= 0x4000    # (a fetch past a block's end: C4's)
    c4_zmax = max(len(z) for z in zs)
    assert c4_zmax <= SECTOR                    # (fetched to SECTOR_BUF: gfx.asm c4_fetch)
    out += [f'C4_ZMAX         equ {c4_zmax}             ; (a ZX0 stream of C4\'s at most: gfx.asm c4_fetch)',
            f'SIGN_STEP       equ {SIGN_STEP}', f'ENDING_STEP     equ {ENDING_STEP}',
            f'PARK_TRK        equ {AREAS[0][0]}             ; (the sets\' first track: disc_job_x.asm job_park)',
            f'HZ_ZMAX         equ {hz_zmax}             ; (a block\'s horizon part at most: disc_job_hz.asm hz_part)',
            f'AHEAD_SET       equ {AHEAD_SET}             ; (a stage\'s set: the stage + it, disc_job_x.asm fork_ahead)']
    letters, rank_z = rank(rom)
    c5 = bytearray()
    rank_c5 = bytearray(letters + rank_z)
    out += [f'GFX_C5          equ #{0x4000 + GFX_C5:04X}',
            f'RANK_Z          equ #{0x4000 + RANK_AT + len(letters):04X}   ; (the ranking\'s image, ZX0)',
            f'RANK_ZN         equ {len(rank_z)}', '',
            'gfx_car_over:           ; per v_car_frame from $0A: its ZX0 bytes in C5, how many']
    for z in car_over(rom, fz):                 # (where they fit)
        if GFX_C5 + len(c5) + len(z) <= GFX_C5_END:
            out.append(f'        dw #{0x4000 + GFX_C5 + len(c5):04X},{len(z)}')
            c5 += z
        else:
            out.append(f'        dw #{0x4000 + RANK_AT + len(rank_c5):04X},{len(z)}')
            rank_c5 += z
    assert RANK_AT + len(rank_c5) <= 0x4000
    out.append(f'AHEAD_C5        equ #{0x4000 + GFX_C5 + len(c5):04X}   ; (per stage its block: sector, '
               'track, bytes, its set\'s parts\' place in C4)')
    for st in range(horizon.STAGES):            # (the blocks' places, after the car's frames)
        t, sec, block = ahead_where.get(st, (0, 0, b''))
        at = lists_at + sum(len(z) for z in hz[st]) if st in ahead_where else 0
        c5 += bytes([sec, t, len(block) & 0xFF, len(block) >> 8, at & 0xFF, at >> 8])
    assert GFX_C5 + len(c5) <= GFX_C5_END, 'C5: no room for the blocks\' places (AHEAD_C5)'
    zmax = max([n + skip for ps in where.values() for _, _, _, n, skip in ps]      # (gfx_buf: a part's
               + [n for reads in hz_where for _, _, n, _ in reads])               # read or a horizon's)
    assert zmax <= ZMAX, zmax
    hz_c5 = bytearray()
    for reads in hz_where:
        for t, sec, n, skip in reversed(reads):     # (the last first)
            hz_c5 += bytes([sec, t, n & 0xFF, n >> 8, skip & 0xFF, skip >> 8])
    out.append(f'GFX_HZ_C5       equ #{0x4000 + GFX_HZ_C5:04X}')
    out.append(f'GATE_HZ         equ {len(hz) - 1}             ; (the gate\'s, after the stages\')')
    out += [f'GFX_ZMAX        equ {zmax}', '',
            'gate_feet:              ; per size 1-8 the gate\'s feet\' line pair (gate.py',
            '                        ; FEET; 1 and 2 show 3), as rs_scroll\'s byte there',
            '        db ' + ','.join(f'(rs_scroll+{horizon.gate.FEET[max(c, horizon.GATE_NEAR)]})&#FF'
                                    for c in range(1, 9)),
            '        assert gate_feet>>8 == (gate_feet+7)>>8     ; (core.asm gate_at\'s: one page)', '',
            'gfx_entries:            ; calls per plane (4), parts; per part track, sector,',
            '                        ; image offset, ZX0 bytes | the bytes before them',
            '                        ; in the sector / 16 << 10']
    for i, (name, calls, dst, data) in enumerate(e.list):
        ps = where.get(i, [])
        # bit 7: read by the interrupt, in by its job's first plane's end
        # (gfx.asm str_job, gfx_stream), its tiles all the scenery's (before
        # the car's: no other writer's)
        late = 0x80 if ps and (dst - sets.SPRITES) // 2 + len(data) <= SCENERY_END else 0
        out.append(f'gfx_e{i}:  db {",".join(str(c) for c in calls)},{len(ps) | late}'
                   f'     ; {name} -> {dst:04X}')
        for k, (t, sec, off, n, skip) in enumerate(ps):
            if i in res:                        # (kept in C4: track 0, its place there)
                out.append(f'        db 0,0 : dw #{off:04X},#{res[i][k]:04X}     ; (C4: disc {t},#{sec:02X})')
            else:
                out.append(f'        db {t},#{sec:02X} : dw #{off:04X},{n | skip // 16 << 10}')
    for name, lists in (('gfx_sets', set_lists), ('gfx_stages', stage_lists)):
        out += ['', f'{name}:'] + [f'        dw {name}_{k}' for k in range(len(lists))]
        for k, l in enumerate(lists):
            out.append(f'{name}_{k}: dw ' + ','.join([f'gfx_e{i}' for i in l] + ['0']))
    out += ['', 'gfx_unpacks:            ; the unpack\'s number (gfx.txt\'s), VRAM address | $4000, entry']
    out += [f'        dw {hl},#{de:04X},gfx_e{i}' for hl, de, i in unpacks] + ['        dw 0']
    open(os.path.join(outdir, 'gfx_data.asm'), 'w').write('\n'.join(out) + '\n')
    open(os.path.join(outdir, 'gfx_c4.bin'), 'wb').write(c4)
    json.dump(res_json, open(os.path.join(outdir, 'gfx_res.json'), 'w'), indent=1)   # (ev checks)
    json.dump([{'stage': st, 'track': t, 'sector': sec, 'n': len(b), 'hz': [len(z) for z in reversed(hz[st])],
                'block': b.hex()} for st, (t, sec, b) in sorted(ahead_where.items())],
              open(os.path.join(outdir, 'gfx_ahead.json'), 'w'), indent=1)   # (disc_test.py's)
    open(os.path.join(outdir, 'gfx_c5.bin'), 'wb').write(c5)
    open(os.path.join(outdir, 'rank_c5.bin'), 'wb').write(rank_c5)
    open(os.path.join(outdir, 'gfx_hz_c5.bin'), 'wb').write(hz_c5)
    for first, blob in files:
        open(os.path.join(outdir, f'gfx_{first}.bin'), 'wb').write(blob)
    print(f'{len(e.list)} entries ({len(where)} sprites, '
          f'{sum(len(b) for _, b in files[:-1]) // SECTOR} sectors, ZX0 parts {zmax} at most), {len(unpacks)} unpacks; '
          f'C4 {len(c4)} bytes ({HZ_AT - GFX_AT - len(c4)} free before HZ_AT; the traffic {len(cars)}: '
          f'its streams {cars_z}, {cars_other} with their rows as they are; the lists ahead {lists_most}, '
          f'the blocks {max(len(b) for _, _, b in ahead_where.values())} at most), C5 {len(c5)}; '
          f'the blocks {sum(-(-len(b) // SECTOR) for _, _, b in ahead_where.values())} sectors')


if __name__ == '__main__':
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
