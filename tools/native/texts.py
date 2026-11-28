#!/usr/bin/env python3
"""The texts over the race (src/native/texts.asm): what the logic writes in
its name table above the native's window (rows 10-18, its lines 48-119),
moved under the HUD:
  the start's lights (cd_lights: rows 15-18, columns 6-7; v_lights's low byte
      picks them, txt_lights_words; before that the start's picture's own),
  EXTEND PLAY! (lap_shown: rows 10-11) and the lap's time (v_lap_tiles, the game's
      words, row 13), while v_lap_shown counts,
  BONUS POINTS. and the time's bonus (bonus_step: rows 10-11 and 13-14; the
      digits by $C243-$C244, txt_vdp_bonus).
The lights' words are frozen (txt_lights_words); the rest is CROSS COUNTRY's
rally dash (tools/native/rally.py), its cells laid out here.
A cell is a byte: its tile's low byte (the sprite area's, tiles $17E-$1BB),
0: none, flipped: less $80 (1-$3F).  Most are drawn from SPR_IMAGE (rows 0,
2, 4, 6), where the sprite image holds the texts' tiles when they show, the
design's images in their places (frozen.py's gfx texts, placed_at():
tools/native/gfx.py puts them into those bytes):
  EXTEND PLAY!   the fifth sign's tiles (img_sign, v_sign_frame $48: bank 8 $0CDD,
                 $196-$1A9: EXTEND PLAY!, LAP and its marks),
                 its cells past their 20 (never flipped) from TXT_C5 at
                 full resolution, their rows twice, numbered from
                 IMAGE_END (texts.asm draws a cell past the sprite image
                 so)
  BONUS POINTS.  set 20's (tile_script: bank A $3BFD at $17E-$1A9), $199-$1A9
                 (PTS's S and BONUS POINTS.), but its black
                 cells (the plate's between the words and over the point)
                 TXT_C5's, numbered after EXTEND's: the image of the
                 line's point's top (no image more)
The thin ones (the lap's time, the bonus's line: rows of single cells) at
full vertical resolution as the HUD's, from C5 (TXT_C5): per tile
$7E-$BD its image's number ($FF: none), then those images, 32 bytes each,
opaque (texts.asm writes them as they are): the lap's (the game's words fix
them: L A P ' " $A5-$A9, the digits $B2-$BB, the HUD's), the line's (its
own: per digit its top's and bottom's from $7E, TXT_FONT; the point's,
SEC, x), EXTEND's (from IMAGE_END), BONUS POINTS.'s black (after them).

Writes texts_data.asm and texts_c5.bin, and beside texts_data.asm two
words the logic writes, each from its one place:
cd_hud.asm (countdown.asm's cd_hud: the HUD's tiles, the lap's time's
template's low bytes) and rk_your.asm (states.asm's rk_your: YOUR SCORE
in the high scores' coding, hiscores.py TILES).

The lights' words and the lap's time's template are frozen (frozen.py:
data/lights.txt); the texts' images are ours() and placed_at() by
frozen.py's gfx texts.

Usage: texts.py texts_data.asm texts_c5.bin
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sprites'))
import rally  # noqa: E402

LAP = 0xA5                      # LAP ' " (v_lap_tiles's words), then
DIGITS = 0xB2                   # the digits 0-9
FULL0, FULL1 = 0x7E, 0xBE       # (the tiles TXT_C5 knows)
IMAGES = 35                     # (TXT_C5's room: &6A80-&6F1F; then the arches': arch.asm)
IMAGE_END = 0xAA                # the sprite image's end (SPR_IMAGE: tile $1AA)
SIGN, SIGN_AT = 4, 0x196        # EXTEND PLAY!'s: the fifth sign, its first tile
BONUS_SET = (0xA, 0x2FC0, 0x3BFD)   # BONUS POINTS.'s: set 20's job (bank, VRAM,
BONUS_AT = 0x199                    # source), its tiles from here
SIGN_ORDER = (9, 8, 7, 6, 5, 4, 3, 2, 1, 0)  # (the signs' sprites in our order:
                                        # the art's sprite s of a sign, its tiles 2 s and 2 s + 1 from
                                        # $196, in the image's sprite SIGN_ORDER[s]: gfx.py signs, the
                                        # layouts, EXTEND PLAY!'s cells, boards())


def words(rom, at, n):
    return [rom[at + 2 * i] | rom[at + 2 * i + 1] << 8 for i in range(n)]


def cell(w):
    t = w & 0x1FF
    assert not w & 0x400, hex(w)
    if t <= 0x100:
        return 0
    lo = t & 0xFF
    if w & 0x200:
        assert 0x81 <= lo < 0xC0, hex(w)
        return lo - 0x80
    assert lo >= 0x40, hex(w)
    return lo


def lay(canvas, first, room, c5=()):
    """A board's cells (rally.cells) as bytes, each image a tile from first
    (its mirror the same tile, flipped), past room from IMAGE_END (none
    flipped), but the images c5 names ((image, tile) pairs: TXT_C5's) its
    tiles; -> the rows' bytes, {tile: its image}."""
    tiles, out, n = {}, [], 0
    for row in rally.cells(canvas):
        for img in row:
            flip = [r[::-1] for r in img]
            if all(ch == '.' for r in img for ch in r):
                out.append(0)
                continue
            for t, have in list(tiles.items()) + [(t, have) for have, t in c5]:
                if have in (img, flip):
                    tiles[t] = have
                    break
            else:
                t = first + n if n < room else IMAGE_END + n - room
                n += 1
                tiles[t] = img
            if tiles[t] != img:
                assert t < IMAGE_END, f'texts.py: a flipped cell past the sprite image ({t:02X})'
                out.append(t - 0x80)
            else:
                out.append(t)
    return out, tiles


def sign_order(data):
    """A sign's bytes (16 a tile, its 10 sprites' 32 each, the art's order:
    placed_at's) in SIGN_ORDER, as the image holds them."""
    out = bytearray(len(data))
    for s in range(len(data) // 32):
        out[32 * SIGN_ORDER[s]:32 * SIGN_ORDER[s] + 32] = data[32 * s:32 * s + 32]
    return bytes(out)


def sign_tile(t):
    """A sign's tile t (its low byte, $96-$A9) in the art's order: the
    image's tile holding it (SIGN_ORDER)."""
    s, h = divmod(t - (SIGN_AT & 0xFF), 2)
    return (SIGN_AT & 0xFF) + 2 * SIGN_ORDER[s] + h


def boards():
    """EXTEND PLAY!'s and BONUS POINTS.'s cells and tiles (lay; BONUS
    POINTS.'s black from TXT_C5, after EXTEND's; EXTEND's cells in the
    sign's tiles where the image holds them, SIGN_ORDER, its tiles' keys
    the art's order: placed_at's, before sign_order)."""
    ext = lay(rally.extend(), SIGN_AT & 0xFF, IMAGE_END - (SIGN_AT & 0xFF))
    lo = SIGN_AT & 0xFF
    ext = ([sign_tile(c) if lo <= c < IMAGE_END else sign_tile(c + 0x80) - 0x80 if 0 < c < IMAGE_END - 0x80
            and c + 0x80 >= lo else c for c in ext[0]], ext[1])
    black = max((t + 1 for t in ext[1] if t >= IMAGE_END), default=IMAGE_END)
    bonus = lay(rally.bonus(), BONUS_AT & 0xFF, IMAGE_END - (BONUS_AT & 0xFF), [(['K' * 8] * 4, black)])
    assert all(t < IMAGE_END or t == black for t in bonus[1]), 'texts.py: BONUS POINTS. past set 20\'s tiles'
    return ext, bonus


def ours():
    """The texts' images in the sprite image, by their text and tile: {('E'
    (EXTEND PLAY!'s) or 'B' (BONUS POINTS.'s), tile): the design's image,
    16 bytes} (where each goes is frozen.py's gfx texts, keyed by the
    tiles they stand for)."""
    (_, ext), (_, bonus) = boards()
    out = {}
    for which, tiles in (('E', ext), ('B', bonus)):
        for t, img in tiles.items():
            if t < IMAGE_END:
                out[(which, 0x100 + t)] = rally.half_bytes(img)
    return out


def placed_at(first, data, hits, images=None):
    """CPC bytes data (16 a tile) from tile first with the texts' images in
    the tiles hits names ([(E or B, tile)]: frozen.py's gfx texts), where
    the tile is the one they stand for."""
    images = images or ours()
    out = bytearray(data)
    for which, t in hits:
        k = t - first
        assert 0 <= k < len(data) // 16, (which, hex(t), hex(first))
        out[16 * k:16 * k + 16] = images[(which, t)]
    return bytes(out)


def main(out, c5_out):
    import frozen
    import hiscores
    lights = frozen.lights0() + frozen.lights()
    (extend, ext_tiles), (title, title_tiles) = boards()
    lap = rally.lap()
    full = {LAP + i: lap[ch] for i, ch in enumerate('LAP\'"')}    # tile: its image (8 x 8)
    full.update((DIGITS + d, lap[str(d)]) for d in range(10))
    big, parts = rally.line()
    t = FULL0                                   # the line's own
    font = []
    for d in '0123456789':
        font += [t, t + 1]
        full[t], full[t + 1] = big[d]
        t += 2
    point = (t, t + 1)
    full[t], full[t + 1] = parts['.']
    sec = list(range(t + 2, t + 6))
    for k, ch in zip(sec, 'SECx'):
        full[k] = parts[ch]
    assert sec[-1] < LAP
    top = [0, font[0], point[0], font[0], 0, 0, 0, 0, 0, font[2]] + [font[0]] * 6
    bottom = [0, font[1], point[1], font[1]] + sec + [0, font[3]] + [font[1]] * 6
    for t, img in list(ext_tiles.items()) + list(title_tiles.items()):
        if t >= IMAGE_END:                      # (EXTEND's past the sign's,
            assert t not in full and t < FULL1, hex(t)  # BONUS's black)
            full[t] = [r for r in img for _ in (0, 1)]
    template = frozen.template()                # (lap_time's: v_lap_tiles, cd_lap_template)
    assert all(not cell(w) or cell(w) in full for w in template)
    here = os.path.dirname(out)
    open(os.path.join(here, 'cd_hud.asm'), 'w').write(
        '; generated by tools/native/texts.py: the lap\'s time\'s template\'s low bytes (lights.txt)\n'
        '        db ' + ','.join(f'#{w & 0xFF:02X}' for w in template) + '\n')
    open(os.path.join(here, 'rk_your.asm'), 'w').write(
        '; generated by tools/native/texts.py: YOUR SCORE in the high scores\' coding (hiscores.py TILES)\n'
        '        db ' + ','.join(f'#{hiscores.TILES.index(ch):02X}' for ch in 'YOUR SCORE') + '\n')
    index, images = bytearray([0xFF]) * (FULL1 - FULL0), []
    for t in sorted(full):
        assert all(ch != '.' for r in full[t] for ch in r), f'texts.py: tile {t:02X} not opaque'
        img = rally.full_bytes(full[t])
        if img not in images:
            images.append(img)
        index[t - FULL0] = images.index(img)
    assert len(images) <= IMAGES, f'texts.py: {len(images)} images in TXT_C5'
    open(c5_out, 'wb').write(bytes(index) + b''.join(images))

    def db(name, cells):
        return f'{name}: db ' + ','.join(f'#{c:02X}' for c in cells)
    lines = ['; generated by tools/native/texts.py: the texts over the race',
             f'TXT_FULL0       equ #{FULL0:02X}',
             f'TXT_IMAGE_END   equ #{IMAGE_END:02X}',
             f'TXT_FONT        equ #{font[0]:02X}         ; (digit d: its top + 2 d, its bottom after)',
             db('txt_lights', [cell(w) for w in lights]) + '        ; 4 sets of 4 rows of 2',
             db('txt_extend', extend) + '        ; 2 rows of 15',
             db('txt_title', title) + '        ; 2 rows of 15',
             db('txt_line', top + bottom) + '        ; 2 rows of 16']
    open(out, 'w').write('\n'.join(lines) + '\n')
    print(f'texts: {len(images)} images in C5 ({len(index) + 32 * len(images)} bytes); '
          f'EXTEND PLAY! {len(ext_tiles)} tiles ({sum(t >= IMAGE_END for t in ext_tiles)} of '
          f'them in C5), BONUS POINTS. {len(title_tiles)} ({sum(t >= IMAGE_END for t in title_tiles)} of '
          f'them in C5)')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
