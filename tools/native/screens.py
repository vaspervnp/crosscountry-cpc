#!/usr/bin/env python3
"""The static screens: the music select, the course map, the ranking and
the title's card, in Mode 0 on the whole of screen A (80-byte lines, 24
character rows: 192 lines of 160 pixels, a cell 5 pixels: two cells 5
bytes, the logic's 8-pixel tiles at 5/8).

Their pictures are the CPC's own, drawn by code: the music
select's tools/native/dashboard.py, the course map's atlas.py, the
ranking's honours.py; the title's card is the loading screen's picture
(splash.py card()).

What the game changes on a screen is drawn by the native at run time
(src/native/screen.asm), a cell at a time, from the cells' words and the
images of the keys they name (a word's tile and its left-right flip), and
the sprites, from their top tiles:
  the music select   its parts (the title and the preset by the choice,
                     v_music_choice; the meter by the level, v_bars): made-up words,
                     one per cell image they show (in the picture's pens:
                     its pen map the identity)
  the course map     the marker's sprites (atlas.py's frames)
  the ranking        its image ($D400, as the flow writes it): the cells
                     the game writes (RANK_CELLS) honours.py's letters
                     (the table's, the alphabet's: lit by palette, the pen
                     map's halves), the words that blank them black; the
                     route icons' sprites (honours.py's, every route's)
  the title's card   the sprites that come and go (PUSH, START, BUTTON):
                     the rally dash's letters (rally.py), by their top
                     tiles, in the card's pens
The build reads no flow: checks() checks what is drawn (the map's, the
ranking's and the title's sprites shown, the ranking's cells and words
written: each one an image here) from the reference's recordings (check:
the set's image and ref_record.py's flows, the title's card from theirs,
title_come: native-test's); the ranking's image and letters are ours
(honours.py bank13()), the route icons' layouts the set's image's (the
set's, layouts.py's).

Each screen's pack (loaded at &C800 by src/native/screen.asm, in chunks of
1536 bytes &800 apart: nothing crosses one):
  +0      kind (1 music, 2 map, 3 ranking, 4 the title's card)
  +1      17 inks (hardware colours | &40: pens 0-15, the border)
  +18     12 words: the picture, two character rows a piece (ZX0 each:
          1280 bytes, the rows' 16 scanlines one after the other)
  +42     the base name table (ZX0: 768 words, as $D400 is laid out)
  +44     the keys (per key: the word & &3FF, -> its image), +46 how many
  +48     -> the pen map (32 bytes: the logic's pen -> the Mode 0 byte
          of that pen as a left pixel; a sprite's 16-31, pen 0 none)
  +50     the sprites (per one: its top tile, -> its image), +52 how many
  +53     -> the music select's parts (-> the choice's, -> the level's):
          per part -> its words, a state's bytes, its rectangles (rows,
          columns, the first cell; 0 ends); per state their words
An image: per row 2 bytes of the logic's pens (p0 p1, p2 p3), 8 rows (a sprite's
16), then the rows' fifth pens, two a byte (20 bytes; a sprite's 40).

  check SET_IMG REC_DIR FLOW...
        checks() on the set's image (SET_IMG: setimage.py's) and the
        reference's recordings of the flows (REC_DIR/flow_<FLOW>.flow:
        ref_record.py's), the title's card's sprites from the first's
        (title_come): what is wrong said, exit 1

Usage: screens.py set.img car.bin outdir [preview_dir]   (set.img: setimage.py's)
       screens.py check SET_IMG REC_DIR FLOW...
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
from cpcref import mode0  # noqa: E402
from tables import HARDWARE  # noqa: E402

SCREENS = (('music', 1), ('map', 2), ('rank', 3), ('title', 4))
TITLE_SETTLE = 200          # (the title's card: its logo dissolved in first, ~170)
ROWS, COLS = 24, 32         # the cells shown (the name table's rows 4-27)
NT, VSCROLL_ROWS = 0x3800, 4
PACK_AT, CHUNK, CHUNKS = 0xC800, 1536, 6
SPR_CHUNKS = 4                  # (a pack with sprites: their saves in block 5, src/native/
                                # screen_pack.asm SPR_SAVE_AT, past its 4 chunks)
HEAD = 55
PIECE_ROWS = 2
NO_WORD = 0xFFFF            # (the music select's cells: none shown yet)


# --- the title's card's sprites ---------------------------------------------------

def title_come(flow, settle=TITLE_SETTLE, frames=300):
    """The title's card's sprites that come and go, from a flow's recording (ref_record.py's .flow, the reference driven by
    its script: its sprite table v_sat at $C600), the title's card's
    handshakes (state 3) after settle, at most frames of them, per one the
    sprites (x, y, top tile) on the screen: the top tiles that come and go
    (PUSH, START, BUTTON)."""
    sets, k = [], 0
    for _, ram in records(flow):
        if ram[0x102] != 0x03:
            continue
        k += 1
        if not settle < k <= settle + frames:
            continue
        st = set()
        for n in range(64):
            y = ram[0x600 + n]
            if y == 0xD0:
                break
            if y + 1 < 192:
                st.add((ram[0x680 + 2 * n], y, ram[0x681 + 2 * n] & 0xFE))
        sets.append(st)
    if not sets:
        raise SystemExit(f'screens.py: {flow}: the title\'s card not shown {settle} handshakes')
    stay = set.intersection(*sets)
    return {t for st in sets for (_, _, t) in st - stay}


def packed(img):
    """Per row 2 bytes (p0 p1, p2 p3), then the rows' p4s, two a byte."""
    out = bytearray()
    for row in img:
        out += bytes([row[0] << 4 | row[1], row[2] << 4 | row[3]])
    for j in range(0, len(img), 2):
        out.append(img[j][4] << 4 | img[j + 1][4])
    return bytes(out)


# the ranking's cells the game writes: the table's lines (score, name;
# route), the alphabet (its letter lit)
RANK_CELLS = ([r * COLS + c for r in range(6, 19, 2) for c in list(range(2, 18)) + list(range(22, 31))]
              + [r * COLS + c for r in (21, 22) for c in range(2, 31)])


def records(path):
    """A flow's handshakes' RAM in turn (ref_record.py's .flow: a JSON line,
    then zlib'd records, a 4-byte frame and $C000-$DFFF XOR'ed with the
    record before): (frame, 8 KB) each, one at a time."""
    import json
    import zlib
    data = open(path, 'rb').read()
    nl = data.index(b'\n')
    n = json.loads(data[:nl])['handshakes']
    raw = zlib.decompress(data[nl + 1:])
    prev = 0
    for i in range(n):
        rec = raw[i * 0x2004:(i + 1) * 0x2004]
        prev ^= int.from_bytes(rec[4:], 'little')
        yield int.from_bytes(rec[:4], 'little'), prev.to_bytes(0x2000, 'little')


def rank_words(flows, words):
    """The ranking's changing cells (RANK_CELLS, and any other its image,
    $D400, changed in the flow traces) and the words they held."""
    cells, seen = set(RANK_CELLS), set()
    for path in flows:
        for _, ram in records(path):
            if ram[0x102] in (0x10, 0x11):
                img = ram[0x1400:0x1A00]
                for i in range(ROWS * COLS):
                    w = img[2 * i] | img[2 * i + 1] << 8
                    if w != words[i]:
                        cells.add(i)
                        seen.add(w)
    return cells, seen


def sprite_tiles(flows, states):
    """The sprites' top tiles the SAT ($C600) named in these states."""
    tiles = set()
    for path in flows:
        for _, ram in records(path):
            if ram[0x102] not in states:
                continue
            for n in range(64):
                y = ram[0x600 + n]
                if y == 0xD0:
                    break
                if y + 1 < 192:
                    tiles.add(ram[0x681 + 2 * n] & 0xFE)
    return tiles


def zx0(data):
    with tempfile.TemporaryDirectory() as tmp:     # (removed after)
        open(os.path.join(tmp, 'd.bin'), 'wb').write(data)
        open(os.path.join(tmp, 'p.asm'), 'w').write(
            ' org 0\n LZX0\n incbin "d.bin"\n LZCLOSE\n')
        subprocess.run(['rasm', 'p.asm', '-ob', 'p.bin'], cwd=tmp, check=True,
                       capture_output=True)
        return open(os.path.join(tmp, 'p.bin'), 'rb').read()


class Pack:
    """Items placed in 1536-byte chunks &800 apart from &C800."""
    def __init__(self):
        self.chunks = [bytearray(HEAD)]

    def add(self, data):
        assert len(data) <= CHUNK, len(data)
        for k, c in enumerate(self.chunks):
            if len(c) + len(data) <= CHUNK:
                break
        else:
            self.chunks.append(bytearray())
            k = len(self.chunks) - 1
        c = self.chunks[k]
        at = PACK_AT + k * 0x800 + len(c)
        c += data
        return at

    def image(self):
        if len(self.chunks) > CHUNKS or os.environ.get('SCREENS_SIZES'):
            print('chunks', [len(c) for c in self.chunks])
        if len(self.chunks) > CHUNKS:
            raise SystemExit(f'screens.py: a pack of {len(self.chunks)} chunks')
        return b''.join(bytes(c).ljust(CHUNK, b'\0') for c in self.chunks)


# --- the screens: each its picture (192 rows of 160 pens), inks (16
# firmware colours, the border), base name table, keys' images, pen map (32
# pens), sprites' images, the music select's parts ---------------------------------

def music_screen():
    """The music select (dashboard.py): per part (the choice's, the
    level's) its rectangles, per state the words of their cells, a made-up
    word per cell image (its key, the image in the picture's pens)."""
    import dashboard
    px = dashboard.picture()
    images, parts = [], []
    for rects, states in ((dashboard.CHOICE, [dashboard.picture(choice=k) for k in range(3)]),
                          (dashboard.LEVEL, [dashboard.picture(level=k) for k in range(8)])):
        inside = {(r, c) for r0, c0, n, m in rects for r in range(r0, r0 + n) for c in range(c0, c0 + m)}
        words = []
        for st in states:
            out = [(x, y) for y in range(192) for x in range(160)
                   if st[y][x] != px[y][x] and (y // 8, x // 5) not in inside]
            if out:
                raise SystemExit(f'screens.py: the music select drawn outside its parts at {out[0]}')
            for r0, c0, n, m in rects:
                for r in range(r0, r0 + n):
                    for c in range(c0, c0 + m):
                        img = [st[8 * r + j][5 * c:5 * c + 5] for j in range(8)]
                        if img not in images:
                            images.append(img)
                        words.append(images.index(img))
        parts.append((rects, words, len(words) // len(states)))
    return dict(px=px, inks=dashboard.INKS, border=dashboard.BORDER, words=[NO_WORD] * (ROWS * COLS),
                keys=dict(enumerate(images)), penmap=list(range(16)) * 2, sprites={}, music=parts)


def map_screen():
    """The course map (atlas.py): no words; the marker's frames as the
    sprites' images (their pens 1-15 through the pen map's 16-31; 0 none)."""
    import atlas
    frames = atlas.marker()
    pens = sorted({p for img in frames.values() for row in img for p in row if p >= 0})
    sprites = {t: [[pens.index(p) + 1 if p >= 0 else 0 for p in row] for row in img]
               for t, img in frames.items()}
    return dict(px=atlas.picture(), inks=atlas.INKS, border=atlas.BORDER, words=[0] * (ROWS * COLS),
                keys={}, penmap=list(range(16)) + [0] + pens + [0] * (15 - len(pens)),
                sprites=sprites, music=None)


def rank_screen(rom):
    """The ranking (honours.py): the base name table its empty image (the
    picture's cells as $D400 holds them, sync draws none; the game's
    blank); the words the game writes honours.py's letters (the table's,
    the alphabet's, lit by palette) through its pen map, the words that
    blank them (tiles below $100) one black image; the route icons'
    sprites (honours.py's, every route's); rom: a set's image (its bank 3
    the icons' layouts)."""
    import honours
    words = rank_empty()
    images, penmap, sprites = honours.cells(rom)
    keys = {}
    for w in sorted({words[i] for i in RANK_CELLS} | set(images)):
        k = w & 0x3FF
        if k & 0x1FF < 0x100:
            keys[k] = [[0] * 5] * 8
            continue
        if k & 0x1FF not in images:
            raise SystemExit(f'screens.py: the ranking writes tile {k & 0x1FF:03X} honours.py has no image of')
        keys[k] = [row[::-1] for row in images[k & 0x1FF]] if k & 0x200 else images[k & 0x1FF]
    return dict(px=honours.picture(), inks=honours.INKS, border=honours.BORDER, words=words,
                keys=keys, penmap=penmap, sprites=sprites, music=None)


def title_sprites():
    """The title's card's sprites: {its top tile: the rally dash's
    letter (rally.py title), its pens}."""
    import rally
    letters = rally.title()
    return {t: [[rally.PEN[ch] for ch in row] for row in letters[k]] for k, t in rally.TITLE_TILES.items()}


def rank_empty():
    """The ranking's empty image's 768 words (honours.py's: bank 13's)."""
    import honours
    return honours.image()


def checks(rom, flows, come):
    """What the screens' packs must cover (check's): every sprite the map, the ranking and the title's card show
    (the flows' SATs, come: the title's from a recording, title_come) one with
    an image here, the ranking's cells written
    RANK_CELLS', each word written there one whose key (its tile and its
    flip, w & $3FF) the pack has (rank_screen's keys: the empty image's
    and honours.py's images'). -> [what is wrong]."""
    import atlas
    import honours
    out = []
    frames = atlas.marker()
    shown = sprite_tiles(flows, (0x0E, 0x0F))
    if shown - set(frames):
        out.append(f'the map shows sprites {sorted(shown - set(frames))} it has no image of')
    words = rank_empty()
    cells, seen = rank_words(flows, words)
    if cells - set(RANK_CELLS):
        out.append(f'the ranking writes cells {sorted(cells - set(RANK_CELLS))} honours.py draws')
    _, _, sprites = honours.cells(rom)
    keys = rank_screen(rom)['keys']
    for w in sorted(seen):
        if w & 0x3FF not in keys:
            out.append(f'the ranking writes {w:04X}, whose key {w & 0x3FF:03X} (its tile and flip) the pack has '
                       'none of')
    shown = sprite_tiles(flows, (0x10, 0x11)) - set(frames)     # (not the map's marker: a frame as it starts)
    if shown - set(sprites):
        out.append(f'the ranking shows sprites {sorted(shown - set(sprites))} it has no image of')
    if come - set(title_sprites()):
        out.append(f'the title shows sprites {sorted(come - set(title_sprites()))} it has no image of')
    return out


def title_screen(car_path):
    """The title's card (splash.py card()); its sprites' images the rally
    dash's letters (rally.py title: by their top tiles: checks()), in
    the card's pens (the pen map the identity)."""
    import splash                               # (it imports this module)
    card, inks = splash.card(car_path)
    sprites = title_sprites()
    return dict(px=card, inks=inks[:16], border=inks[16], words=[0] * (ROWS * COLS), keys={},
                penmap=list(range(16)) * 2, sprites=sprites, music=None)


def pack_of(name, kind, s):
    """A screen's pack; its picture, per scanline block the 24 rows' 80
    bytes (for preview())."""
    pack = Pack()
    head = pack.chunks[0]
    head[0] = kind
    head[1:18] = bytes([HARDWARE[f] | 0x40 for f in s['inks']] + [HARDWARE[s['border']] | 0x40])
    blocks = [bytearray(ROWS * 80) for _ in range(8)]
    for y, row in enumerate(s['px']):
        blocks[y & 7][(y >> 3) * 80:(y >> 3) * 80 + 80] = bytes(
            mode0(row[2 * j], row[2 * j + 1]) for j in range(80))
    rows = b''.join(bytes(blocks[k][r * 80:r * 80 + 80]) for r in range(ROWS) for k in range(8))
    piece = PIECE_ROWS * 640
    for n in range(ROWS // PIECE_ROWS):
        at = pack.add(zx0(rows[n * piece:(n + 1) * piece]))
        head[18 + 2 * n:20 + 2 * n] = at.to_bytes(2, 'little')
    nt = b''.join(w.to_bytes(2, 'little') for w in s['words'])
    head[42:44] = pack.add(zx0(nt)).to_bytes(2, 'little')
    head[48:50] = pack.add(bytes(mode0(p, 0) for p in s['penmap'])).to_bytes(2, 'little')
    keys, placed = bytearray(), {}
    for k, img in sorted(s['keys'].items()):
        data = packed(img)
        if data not in placed:
            placed[data] = pack.add(data)
        keys += k.to_bytes(2, 'little') + placed[data].to_bytes(2, 'little')
    print(f'  {name}: {len(s["keys"])} keys, {len(placed)} images')
    head[44:46] = (pack.add(bytes(keys)) if keys else 0).to_bytes(2, 'little')
    head[46:48] = len(s['keys']).to_bytes(2, 'little')
    spr = bytearray()
    for t, img in sorted(s['sprites'].items()):
        spr += t.to_bytes(2, 'little') + pack.add(packed(img)).to_bytes(2, 'little')
    head[50:52] = (pack.add(bytes(spr)) if spr else 0).to_bytes(2, 'little')
    head[52] = len(s['sprites'])
    if s['music']:
        parts = b''
        for rects, words, n in s['music']:
            part = (pack.add(b''.join(w.to_bytes(2, 'little') for w in words)).to_bytes(2, 'little')
                    + (2 * n).to_bytes(2, 'little'))
            for r0, c0, rs, cs in rects:
                part += bytes([rs, cs]) + (r0 * COLS + c0).to_bytes(2, 'little')
            parts += pack.add(part + b'\0').to_bytes(2, 'little')
        head[53:55] = pack.add(parts).to_bytes(2, 'little')
    out = pack.image()
    print(f'{name}: {len(s["keys"])} keys, {len(s["sprites"])} sprites, '
          f'{sum(len(c) for c in pack.chunks)} bytes in {len(pack.chunks)} chunks')
    if s['sprites'] and len(pack.chunks) > SPR_CHUNKS:
        raise SystemExit(f'screens.py: {name}: {len(pack.chunks)} chunks with sprites (their saves in block 5: '
                         f'{SPR_CHUNKS} at most)')
    return out, blocks


def preview(blocks, pens, path):
    from PIL import Image
    from convert import firmware_rgb
    from cpcref import mode0_pens
    img = Image.new('RGB', (160, 192))
    for y in range(192):
        row = blocks[y & 7][(y >> 3) * 80:(y >> 3) * 80 + 80]
        for x in range(80):
            for j, p in enumerate(mode0_pens(row[x])):
                r, g, b = firmware_rgb(pens[p] if p < len(pens) else 0)
                img.putpixel((2 * x + j, y), (r * 127, g * 127, b * 127))
    img.resize((640, 384), Image.NEAREST).save(path)


def main(img_path, car_path, outdir, preview_dir=None):
    rom = open(img_path, 'rb').read()
    assert len(rom) == 0x40000, f'screens.py: {img_path}: not a set\'s image (setimage.py)'
    made = {'music': music_screen(), 'map': map_screen(), 'rank': rank_screen(rom),
            'title': title_screen(car_path)}
    for name, kind in SCREENS:
        data, blocks = pack_of(name, kind, made[name])
        open(os.path.join(outdir, f'screen_{name}.bin'), 'wb').write(data)
        if preview_dir:
            sys.path.insert(0, os.path.join(HERE, '..', 'sprites'))
            preview(blocks, made[name]['inks'], os.path.join(preview_dir, f'screen_{name}.png'))


def check(img_path, rec, flows):
    """check (the module's docstring): checks() on the set's image and the
    recordings."""
    rom = open(img_path, 'rb').read()
    assert len(rom) == 0x40000, f'screens.py: {img_path}: not a set\'s image (setimage.py)'
    paths = [os.path.join(rec, f'flow_{f}.flow') for f in flows]
    come = title_come(paths[0])
    bad = checks(rom, paths, come)
    for b in bad:
        print(f'  {b}')
    print(f'screens.py check: the map\'s, the ranking\'s and the title\'s sprites and the ranking\'s cells and '
          f'words in the reference\'s recordings of {len(paths)} flows ({" ".join(flows)}; the title\'s come '
          f'{" ".join(f"{t:02X}" for t in sorted(come))}) against the packs from {os.path.basename(img_path)}: '
          + (f'{len(bad)} wrong' if bad else '0 wrong'))
    return 1 if bad else 0


if __name__ == '__main__':
    if sys.argv[1:2] == ['check'] and len(sys.argv) >= 5:
        sys.exit(check(sys.argv[2], sys.argv[3], sys.argv[4:]))
    if len(sys.argv) not in (4, 5):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
