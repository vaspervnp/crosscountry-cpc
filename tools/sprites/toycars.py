#!/usr/bin/env python3
"""The player car's and the traffic's art as designs (rows of letters), the
toy style's (design C, "Toy box"), to and from their sheets.

The player car: art/car_design.json, the car's design (its chars, and
per v_car_frame frame 01-19 its rows: the rear views' rows, 40 x 32, a row a
line of the logic's; a big frame's ($0A-$19) rows_half, its layout's box, a
row two of the logic's lines: the native's); art/car.aseprite and
art/car_big.aseprite are its (check).

The traffic: art/traffic_design.json, per model (0 the beetle, 1 the
notchback, 2 the hatch, 3 the van) and size (0-8, the game's frames
$1C-$24) its picture as art.py TRAFFIC_FRAMES puts its sprites together
(sizes 0-2 32 x 32, 3-4 24 x 16, 5-6 16 x 16, 7-8 8 x 16; a row a line
of the logic's, a pixel twice as wide as tall on the screen; at 0-2 the top 16 rows
have only the two middle sprites: x 8-23), the car on its box's last row;
`toycars.py traffic art/traffic_design.json` writes art/traffic.aseprite
from it, each sprite's two tiles at their places (the manifest's), every
place its own (by place: convert.traffic).

  export-car set.img out.json      today's sheets as a car design
  export-traffic out.json          today's traffic sheet as a design
  traffic design.json              art/traffic.aseprite from a design
  check set.img car.json traffic.json
                                   the sheets are the designs' (and the
                                   designs fit their cells)
  png set.img out_dir              pictures of the sheets: the rear views,
                                   the big frames, the traffic

A design's chars: '.' clear, W white (7), Y pastel yellow (8), K black (9),
G grey (10), C bright cyan (11), O orange (12), R bright red (13), P pink
(14), N bright green (15; the traffic's only).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
sys.path.insert(0, os.path.join(HERE, '..', 'native'))
import art  # noqa: E402

CHARS = {'.': 0, 'W': 7, 'Y': 8, 'K': 9, 'G': 10, 'C': 11, 'O': 12, 'R': 13, 'P': 14, 'N': 15}
LETTER = {v: k for k, v in CHARS.items()}
TRAFFIC_BOX = {0: (32, 32), 1: (32, 32), 2: (32, 32), 3: (24, 16), 4: (24, 16),
               5: (16, 16), 6: (16, 16), 7: (8, 16), 8: (8, 16)}
MODELS = ('beetle', 'notchback', 'hatch', 'van')


def letters(px):
    return [''.join(LETTER[p] for p in r) for r in px]


def pens(rows):
    return [[CHARS[ch] for ch in r] for r in rows]


def dump(path, design):
    """A design as JSON, a row of letters a line (readable, diffable)."""
    def enc(v, ind):
        if isinstance(v, dict):
            items = [f'{ind}  {json.dumps(k)}: {enc(x, ind + "  ")}' for k, x in v.items()]
            return '{\n' + ',\n'.join(items) + '\n' + ind + '}'
        if isinstance(v, list) and v and all(isinstance(x, str) for x in v):
            return '[\n' + ',\n'.join(f'{ind}  {json.dumps(x)}' for x in v) + '\n' + ind + ']'
        return json.dumps(v)
    with open(path, 'w') as f:
        f.write(enc(design, '') + '\n')


# --- the player car ----------------------------------------------------------
def export_car(rom_path, out, quiet=False):
    import car
    rom = open(rom_path, 'rb').read()   # (the set's image, build/native/set.img: its layouts)
    frames = {}
    w, h, px = art.read_aseprite(car.ART)
    for c in range(1, car.FRAMES + 1):
        x, y = car.place(c)
        rows = [[px[(y + r) * w + x + i] for i in range(car.WIDTH)] for r in range(car.ROWS)]
        frames[f'{c:02X}'] = {'w': car.WIDTH, 'h': car.ROWS, 'dx': 0, 'dy': 0, 'rows': letters(rows)}
    m = art.manifest()[art.CAR_BIG]
    bw, bh, bpx = art.read_aseprite(os.path.join(art.ART, f'{art.CAR_BIG}.aseprite'))
    tiles = iter(m['tiles'])
    for label, n in m['blocks']:
        c = int(label[len(art.CAR_BLOCK):], 16)
        places = [next(tiles)[:2] for _ in range(n)]
        nr, nc, dy, dx, layout = art.car_layout(rom, c)
        img = [[0] * (8 * nc) for _ in range(8 * nr)]
        for r in range(nr):
            for col in range(nc):
                t = layout[r * nc + col]
                if t & 1:
                    continue
                for half in range(2):
                    k = t + half - (0x2D40 - 0x2000) // 32
                    x, y = places[k]
                    for yy in range(art.TILE_H):
                        for i in range(8):
                            img[8 * r + art.TILE_H * half + yy][8 * col + i] = bpx[(y + yy) * bw + x + i]
        frames[f'{c:02X}'] = {'w': 8 * nc, 'h': 16 * nr, 'dx': dx, 'dy': dy, 'rows_half': letters(img)}
    dump(out, {'chars': {k: v for k, v in CHARS.items() if k != 'N'}, 'frames': frames})
    if not quiet:
        print(f'{out}: {len(frames)} frames')


def car_cells(rom, c):
    """A big frame's cells: the (r, col) of its layout's that have tiles."""
    nr, nc, dy, dx, layout = art.car_layout(rom, c)
    return {(r, col) for r in range(nr) for col in range(nc) if not layout[r * nc + col] & 1}


# --- the traffic -------------------------------------------------------------
def traffic_sprites(size):
    """The size's sprites: (x, y) in its picture, full resolution."""
    th = art.tile_h('traffic')
    first, sprites = art.TRAFFIC_FRAMES[size]
    return first, [(x, y * th // art.TILE_H) for x, y in sprites]


def traffic_ok(size, x, y):
    """May the size's picture draw at (x, y)? (a sprite there)"""
    _, sprites = traffic_sprites(size)
    return any(sx <= x < sx + 8 and sy <= y < sy + 16 for sx, sy in sprites)


def export_traffic(out, quiet=False):
    m = art.manifest()['traffic']
    sw, sh, sheet = art.read_aseprite(os.path.join(art.ART, 'traffic.aseprite'))
    d = {}
    for model in range(art.TRAFFIC_CARS):
        for size in range(9):
            first, sprites = traffic_sprites(size)
            w, h = TRAFFIC_BOX[size]
            img = [[0] * w for _ in range(h)]
            for s, (mx, my) in enumerate(sprites):
                x, y = m['tiles'][model * art.TRAFFIC_TILES + first + 2 * s]
                for yy in range(16):
                    for xx in range(8):
                        img[my + yy][mx + xx] = sheet[(y + yy) * sw + x + xx]
            d[f'{model} {size}'] = letters(img)
    dump(out, {'chars': CHARS, 'models': list(MODELS), 'frames': d})
    if not quiet:
        print(f'{out}: {len(d)} frames')


def traffic_design(path):
    d = json.load(open(path))
    out = {}
    for key, rows in d['frames'].items():
        model, size = map(int, key.split())
        w, h = TRAFFIC_BOX[size]
        px = [[d['chars'][ch] for ch in r] for r in rows]
        assert len(px) == h and all(len(r) == w for r in px), f'traffic {key}: not {w} x {h}'
        assert all(p == 0 or 7 <= p <= 15 for r in px for p in r), f'traffic {key}: a pen not 0 or 7-15'
        lost = [(x, y) for y in range(h) for x in range(w) if px[y][x] and not traffic_ok(size, x, y)]
        assert not lost, f'traffic {key}: {len(lost)} pixels outside its sprites, e.g. {lost[:4]}'
        out[(model, size)] = px
    assert set(out) == {(m, s) for m in range(art.TRAFFIC_CARS) for s in range(9)}, 'traffic: frames missing'
    return out


def write_traffic(path):
    frames = traffic_design(path)
    m = art.manifest()['traffic']
    sw, sh, sheet = art.read_aseprite(os.path.join(art.ART, 'traffic.aseprite'))
    sheet = [0] * (sw * sh)
    for (model, size), px in frames.items():
        first, sprites = traffic_sprites(size)
        for s, (mx, my) in enumerate(sprites):
            x, y = m['tiles'][model * art.TRAFFIC_TILES + first + 2 * s]
            x1, y1 = m['tiles'][model * art.TRAFFIC_TILES + first + 2 * s + 1]
            assert (x1, y1) == (x, y + 8), f'traffic {model} {size}: sprite {s}\'s tiles not one over the other'
            for yy in range(16):
                for xx in range(8):
                    sheet[(y + yy) * sw + x + xx] = px[my + yy][mx + xx]
    art.write_aseprite(os.path.join(art.ART, 'traffic.aseprite'), sw, sh, sheet, art.tile_h('traffic'))
    print(f'traffic: {sw} x {sh} from {path}')


def check(rom_path, car_json, traffic_json):
    import car
    rom = open(rom_path, 'rb').read()   # (the set's image, build/native/set.img: its layouts)
    bad = 0
    d = json.load(open(car_json))
    w, h, px = art.read_aseprite(car.ART)
    for c in range(1, car.FRAMES + 1):
        x, y = car.place(c)
        rows = [[px[(y + r) * w + x + i] for i in range(car.WIDTH)] for r in range(car.ROWS)]
        if letters(rows) != d['frames'][f'{c:02X}']['rows']:
            print(f'car frame {c:02X}: art/car.aseprite is not the design\'s')
            bad += 1
    tmp = os.path.join(os.path.dirname(os.path.abspath(car_json)), '.car_check.json')
    try:
        export_car(rom_path, tmp, quiet=True)
        got = json.load(open(tmp))['frames']
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    for c in range(0x0A, 0x1A):
        k = f'{c:02X}'
        f = d['frames'][k]
        nr, nc, dy, dx, layout = art.car_layout(rom, c)
        cells = car_cells(rom, c)
        for y, r in enumerate(f['rows_half']):
            for x, ch in enumerate(r):
                if ch != '.' and (y // 8, x // 8) not in cells:
                    print(f'car frame {k}: drawn outside its cells at ({x}, {y})')
                    bad += 1
                    break
        if got[k]['rows_half'] != f['rows_half']:
            print(f'car frame {k}: art/car_big.aseprite is not the design\'s')
            bad += 1
    frames = traffic_design(traffic_json)
    m = art.manifest()['traffic']
    sw, sh, sheet = art.read_aseprite(os.path.join(art.ART, 'traffic.aseprite'))
    for (model, size), px in frames.items():
        first, sprites = traffic_sprites(size)
        for s, (mx, my) in enumerate(sprites):
            x, y = m['tiles'][model * art.TRAFFIC_TILES + first + 2 * s]
            if any(sheet[(y + yy) * sw + x + xx] != px[my + yy][mx + xx] for yy in range(16) for xx in range(8)):
                print(f'traffic {model} {size}: art/traffic.aseprite is not the design\'s (sprite {s})')
                bad += 1
    print('toycars check:', 'ok' if not bad else f'{bad} wrong')
    return bad


def png(rom_path, out_dir):
    """Pictures of the sheets as the game puts them together."""
    from PIL import Image, ImageDraw
    from convert import INKS, firmware_rgb
    LV = (0, 128, 255)
    rgb = {p: tuple(LV[c] for c in firmware_rgb(INKS[p])) for p in range(7, 16)}
    os.makedirs(out_dir, exist_ok=True)
    tmp = os.path.join(out_dir, '.car.json')
    export_car(rom_path, tmp, quiet=True)
    car_d = json.load(open(tmp))['frames']
    os.remove(tmp)
    tmp = os.path.join(out_dir, '.traffic.json')
    export_traffic(tmp, quiet=True)
    tr = json.load(open(tmp))['frames']
    os.remove(tmp)

    def image(rows, sx, sy, bg=(0, 128, 255)):
        im = Image.new('RGB', (len(rows[0]) * sx, len(rows) * sy), bg)
        dr = ImageDraw.Draw(im)
        for y, r in enumerate(rows):
            for x, ch in enumerate(r):
                if ch != '.':
                    dr.rectangle([x * sx, y * sy, x * sx + sx - 1, y * sy + sy - 1], fill=rgb[CHARS[ch]])
        return im

    def sheet(ims, cols, name, gap=8):
        cw = max(i.width for i in ims) + gap
        ch = max(i.height for i in ims) + gap
        rows = (len(ims) + cols - 1) // cols
        out = Image.new('RGB', (cols * cw + gap, rows * ch + gap), (24, 24, 28))
        for k, im in enumerate(ims):
            out.paste(im, (gap + (k % cols) * cw, gap + (k // cols) * ch + ch - gap - im.height))
        out.save(os.path.join(out_dir, name))
    # the rear views: a column a steer, a row a hill (car.py's grid)
    sheet([image(car_d[f'{3 * s + hl + 1:02X}']['rows'], 4, 4) for hl in range(3) for s in range(3)],
          3, 'car_rear.png')
    sheet([image(car_d[f'{c:02X}']['rows_half'], 4, 4) for c in range(0x0A, 0x1A)], 4, 'car_big.png')
    sheet([image(tr[f'{m} {s}'], 4, 2) for m in range(4) for s in range(9)], 9, 'traffic.png')
    print(f'{out_dir}: car_rear.png, car_big.png, traffic.png')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['export-car'] and len(a) == 3:
        export_car(a[1], a[2])
    elif a[:1] == ['export-traffic'] and len(a) == 2:
        export_traffic(a[1])
    elif a[:1] == ['traffic'] and len(a) == 2:
        write_traffic(a[1])
    elif a[:1] == ['check'] and len(a) == 4:
        sys.exit(1 if check(*a[1:]) else 0)
    elif a[:1] == ['png'] and len(a) == 3:
        png(a[1], a[2])
    else:
        raise SystemExit(__doc__)
