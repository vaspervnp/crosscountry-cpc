#!/usr/bin/env python3
"""The endings' people (CROSS COUNTRY: the endings' pictures the user's
B, "Golden Hour", tools/native/sunset.py): who moves over the five goals'
pictures, drawn for the CPC in design C, "Toy box" (the race's sprites'
look: chibi figures, a big round head and a small body, clean black
outlines where they read, flat fills, no checker, one glint top left; the
race's sprite pens 7-15).  The ending's logic places and animates them
(its sets 26-30, img_ending's car frames): here each pose it shows is
drawn whole at the size the ending shows it (src/native/ending.asm: a
sprite's 8 pixels at 5/8, its columns 0, 2, 3, 5, 6; its 8 rows each on two
lines: a pose's pixel as tall as wide), then cut into its sprites' tiles by
place (tools/sprites/art.py BY_PLACE: a tile t the top 4 rows of a sprite,
t + 1 the 4 under them; a column the ending leaves out repeats a
neighbour), a tile two poses share drawn alike (asserted), the tiles no
pose shows blank.

The cast, as the toy roadster's (the race's rear views, design C): the
driver (black hair, a cyan shirt, black trousers, white shoes) and the
blonde (a big yellow mop of hair, a white summer dress); at A four
mountain folk who toss the driver (a woodcutter in an orange shirt and a
red cap, a hiker in a green hat and jacket, an old man in a black hat and
waistcoat with a white beard, a red-haired woman in a cyan dirndl) and a
girl in a red dirndl who walks in; at C a Dutch farmer (a black cap, white
hair, a red neckerchief, a white smock, yellow clogs) who brings the
driver tulips, a puff and a cloud of dust and petals, then the village
round the car (the script's cells: c_crowd()); at D and E (one set) a
fisher girl in a sailor cap and a striped top who brings a puppy (to the
blonde at D, to the driver at E); at B the engine's smoke over the hood,
then the two beside the roadster as the script takes it apart (cells:
b_two(), sunset.py apart; set 27's first block, a car's cells at half
height, blank); the car frames (img_ending, v_car_frame $BD-$C1:
art/other.aseprite) the roadster's cockpit over the picture's (its pen 0
the picture's car), the two seated, the driver looking round, hopping out
over the door, beside it; frame 4's first column the driver beside the
car.

  write   art/scenery.aseprite's and art/other.aseprite's blocks below
          (BLOCKS) drawn again (their other blocks as they are)
  check   the sheets' blocks against the drawing (pixels apart)
  png     every pose on the road's grey, labelled (a pixel 8 x 8)

Usage: people.py write|check
       people.py png out.png
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'road'))
import art  # noqa: E402
from scenery import TONE, rows_of  # noqa: E402

COLS = (0, 2, 3, 5, 6)                  # (the columns the ending shows: end_cols)
EXPAND = (0, 0, 1, 2, 2, 3, 4, 4)       # per sheet column its pose column
FIRST_OTHER = 0x9A                      # (img_ending's frames' first tile)
# the blocks drawn here: per key its sheet and block (art/manifest.json)
BLOCKS = {
    'A': ('scenery', 'people A -> 2000'),    # set 26 (goal A): the crowd, the blonde
    'A2': ('scenery', 'people A2 -> 3140'),   # set 26: the girl who walks in, the toss
    'B0': ('scenery', 'people B0 -> 2000'),   # set 27 (B): a car's cells: blank
    'B': ('scenery', 'people B -> 3140'),    # set 27: the smoke
    'CDE': ('scenery', 'people CDE -> 2000'),  # sets 28-30: the two
    'C': ('scenery', 'people C -> 2600'),    # set 28 (C): the farmer, the dust
    'DE': ('scenery', 'people DE -> 2600'),   # sets 29, 30 (D, E): the fisher girl
    **{f'car{k}': ('other', f'ending car {k}') for k in range(5)},
}
CARS = tuple(f'car{k}' for k in range(5))
ENDINGS = {0: ('A', 'A2'), 1: ('B0', 'B') + CARS, 2: ('CDE', 'C') + CARS,     # (per ending, its
           3: ('CDE', 'DE') + CARS, 4: ('CDE', 'DE') + CARS}                   # set's and the car's)


# a pose's tiles are its set's blocks' (owner: each tile the block its
# number is in: C's, D's and E's below $30 the two's)
GROUP = {'A': ('A', 'A2'), 'A2': ('A', 'A2'), 'B': ('B0', 'B'), 'CDE': ('CDE',),
         'C': ('CDE', 'C'), 'DE': ('CDE', 'DE'), **{f'car{k}': (f'car{k}',) for k in range(5)}}


def first_tile(key):
    sheet, label = BLOCKS[key]
    return FIRST_OTHER if sheet == 'other' else (int(label.split()[-1], 16) - 0x2000) // 32


POSES = []                              # (block, name, layout, rows)
FLAT = 'WYKGCORPN'                      # (TONE's flat pens: no checker)


def pose(block, name, layout, text):
    """A pose: its sprites (rows of top tiles, '/' between rows, '--' none)
    and its picture (TONE's letters, '.' clear: 5 pixels a sprite's column,
    8 rows a sprite's row)."""
    lay = [(r, c, int(t, 16)) for r, row in enumerate(layout.split('/'))
           for c, t in enumerate(row.split()) if t != '--']
    rows = rows_of(text.replace('|', ''))
    flat = {ch for r in rows for ch in r} - set(FLAT) - {'.'}
    assert not flat, f'{name}: {sorted(flat)} not flat fills (design C: FLAT)'
    h, w = 8 * (max(r for r, _, _ in lay) + 1), 5 * (max(c for _, c, _ in lay) + 1)
    bad = [y for y, r in enumerate(rows) if len(r) != w]
    assert not bad and len(rows) <= h, f'{name}: not {w} x {h} (rows {bad})'
    rows += ['.' * w] * (h - len(rows))
    POSES.append((block, name, lay, rows))


def pens(rows, x0=0, y0=0):
    """A picture's pens (the checker by the place: x0, y0 its top left)."""
    out = []
    for y, r in enumerate(rows):
        row = []
        for x, ch in enumerate(r):
            t = 0 if ch == '.' else TONE[ch]
            row.append(t(x0 + x, y0 + y) if callable(t) else t)
        out.append(row)
    return out


# --- the art: per block its poses -------------------------------------------------
# Design C, "Toy box": chibi figures (a big round head, a small body),
# clean black outlines where they read, flat fills, no checker; one glint
# top left (the driver's hair grey, the blonde's white).  A head 6 rows
# (the blonde's hair 7), the body 4, the legs 5, the feet 1.
# the driver standing, facing left (C's and D's, the car frame 4's, B's cells')
DRIVER = '''
.....
.KKK.
KGKKK
PPPKK
PKPPK
.PPK.
KCCCK
KCCCK
PCCCP
.CCC.
.KKK.
.KKK.
.K.K.
.K.K.
.K.K.
WW.WW
'''
# the blonde standing, facing left
BLONDE = '''
.....
.KKK.
KWYYK
PPPYY
PKPYO
.PPYY
..YYO
KWWWY
PWWWP
KWWWK
WWWWW
.P.P.
.P.P.
.P.P.
.P.P.
.R.R.
'''

# C, D and E's two (set 28-30's first block)
pose('CDE', 'blonde behind', '2E', '''
.KKK.
KWYYK
YYPPP
OYPKP
YYPP.
''')
pose('CDE', 'blonde behind, on', '2C', '''
.KKK.
YWYYK
.YPPP
YYPKP
OYPP.
''')
pose('CDE', 'blonde steps', '2A / 28', '''
.....
.KKK.
KWYYK
PPPYY
PKPYO
.PPYY
..YYO
KWWWY
PWWWP
KWWWK
WWWWW
.P.P.
.P..P
P...P
P...P
R...R
''')
pose('CDE', 'blonde steps, on', '26 / 24', '''
.....
.....
.KKK.
KWYYK
PPPYY
PKPYO
.PPYY
..YYO
KWWWY
PWWWP
KWWWK
WWWWW
.PP..
.PP..
.PP..
.RR..
''')
pose('CDE', 'blonde stands', '22 / 20', BLONDE)
pose('CDE', 'driver akimbo', '1E 1C / 1A --', '''
.....|.....
.KKK.|.....
KGKKK|.....
PPPKK|.....
PKPPK|.....
.PPK.|.....
KCCCK|.....
KCCC.|C....
PCCCP|.....
.CCC.|.....
.KKK.|.....
.KKK.|.....
.K.K.|.....
.K.K.|.....
.K.K.|.....
WW.WW|.....
''')
pose('CDE', 'driver akimbo, foot', '18 1C / 16 --', '''
.....|.....
.KKK.|.....
KGKKK|.....
KKPPP|.....
KPPKP|.....
.KPP.|.....
KCCCK|.....
KCCC.|C....
PCCCP|.....
.CCC.|.....
.KKK.|.....
.KKK.|.....
.K.K.|.....
.K.K.|.....
.K..W|.....
WW..W|.....
''')
pose('CDE', 'driver waves', '14 12 / -- 10', '''
.P...|.....
.P...|.KKK.
..P..|KGKKK
...C.|PPPKK
....C|PKPPK
....C|.PPK.
.....|CCCCK
.....|KCCCP
.....|.CCC.
.....|.CCC.
.....|.KKK.
.....|.KKK.
.....|.K.K.
.....|.K.K.
.....|.K.K.
.....|WW.WW
''')
pose('CDE', 'driver waves, right', '0E 0C / 10 --', '''
.....|...P.
.KKK.|...P.
KGKKK|..P..
KKPPP|.C...
KPPKP|C....
.KPP.|C....
KCCCC|.....
PCCCK|.....
.CCC.|.....
.CCC.|.....
.KKK.|.....
.KKK.|.....
.K.K.|.....
.K.K.|.....
.K.K.|.....
WW.WW|.....
''')
pose('CDE', 'driver stands', '0A / 08', DRIVER)
pose('CDE', 'driver reaches', '06 04 / -- 02', '''
.....|.....
.....|.KKK.
.....|KGKKK
.....|PPPKK
.....|PKPPK
.....|.PPK.
..PCC|CCCCK
.....|KCCCK
.....|.CCCP
.....|.CCC.
.....|.KKK.
.....|.KKK.
.....|.K.K.
.....|.K.K.
.....|.K.K.
.....|WW.WW
''')

# C's: the farmer, the tulips, the dust (set 28's second block)
pose('C', 'puff', '76 74', '''
...KK.....
..KWWK.R..
.KWWWWK...
KWWWGWK.P.
.KGGKK....
..KK......
''')
pose('C', 'dust', '72 70 6E 6C / 6A 68 66 64', '''
.......KK.....P.....
....KK.KWK.KK.......
...KWWKWWWKWWK..R...
..KWWWWWWWWWWWK.....
.KWWWWWWWWWWWWWK....
.KWWWWWWWWWWWWWK..Y.
KWWWWWWWWWWWWWGK....
KWWWWWWWWWWWWGGK....
.KWWWWWWWWWWGGK..P..
KWWWWWWWWWWWGGGK....
.KWWWWGWWWWGGGK.....
..KGGWGGKGGGGK..R...
.R.KKGKKKKGKK.......
....KK..KK.KK.......
..P.............Y...
....................
''')
pose('C', 'farmer walks', '62 60 / 5E 5C', '''
.KKK.|.....
KGKKK|.....
WPPPP|.....
WPPKP|N.N..
.PPPP|RNRN.
.RRRP|RRR..
KWWWK|.N...
KWWWK|.....
.WWW.|.....
.WWW.|.....
.KKK.|.....
.KK.K|.....
.K...|K....
K....|K....
K....|.K...
YY...|.YY..
''')
pose('C', 'farmer walks, on', '62 60 / 5A 32', '''
.KKK.|.....
KGKKK|.....
WPPPP|.....
WPPKP|N.N..
.PPPP|RNRN.
.RRRP|RRR..
KWWWK|.N...
KWWWK|.....
.WWW.|.....
.WWW.|.....
.KKK.|.....
.KKK.|.....
..KK.|.....
..KK.|.....
..KK.|.....
.YYY.|.....
''')
pose('C', 'farmer offers', '58 56 / 54 52', '''
.KKK.|.....
KGKKK|.....
WPPPP|.....
WPPKP|.N.N.
.PPPP|NRNRN
.RRR.|.RRR.
KWWWW|P.N..
KWWWK|.....
.WWW.|.....
.WWW.|.....
.KKK.|.....
.KK.K|.....
.K...|K....
.K...|K....
.K...|K....
YY...|YY...
''')
pose('C', 'farmer gave', '4A / 48 52', '''
.KKK.|.....
KGKKK|.....
WPPPP|.....
WPPKP|.....
.PPPP|.....
.RRR.|.....
KWWWK|.....
KWWWP|.....
.WWW.|.....
.WWW.|.....
.KKK.|.....
.KK.K|.....
.K...|K....
.K...|K....
.K...|K....
YY...|YY...
''')
pose('C', 'driver takes the tulips', '50 4E / -- 4C', '''
.....|.....
.....|.KKK.
.....|KGKKK
N.N..|PPPKK
RNRN.|PKPPK
RRR..|.PPK.
.NPCC|CCCCK
.....|KCCCK
.....|.CCCP
.....|.CCC.
.....|.KKK.
.....|.KKK.
.....|.K.K.
.....|.K.K.
.....|.K.K.
.....|WW.WW
''')
pose('C', 'driver holds the tulips', '46 44 / 30 42', '''
.....|.....
.....|.KKK.
.....|KGKKK
...N.|PPPKK
..NRN|PKPPK
...RR|.PPK.
....N|PCCCK
.....|KCCCK
.....|.CCCP
.....|.CCC.
.....|.KKK.
.....|.KKK.
.....|.K.K.
.....|.K.K.
.....|.K.K.
.....|WW.WW
''')
pose('C', 'driver smells the tulips', '40 3E / 30 42', '''
.....|.....
.....|.....
.....|.KKK.
...N.|KGKKK
..NRN|PPPKK
...RR|PKPPK
....N|.PPK.
.....|PCCCK
.....|.CCCP
.....|.CCC.
.....|.KKK.
.....|.KKK.
.....|.K.K.
.....|.K.K.
.....|.K.K.
.....|WW.WW
''')
pose('C', 'farmer leaves', '3C / 3A', '''
.KKK.
KGKKK
PPPPW
PKPPW
PPPP.
.RRR.
KWWWK
KWWWK
PWWWP
.WWW.
.KKK.
.KKK.
.K.K.
.K.K.
.K.K.
YY.YY
''')
pose('C', 'farmer leaves, on', '-- 38 / 36 34', '''
.....|.KKK.
.....|KGKKK
.....|PPPPW
.....|PKPPW
.....|PPPP.
.....|.RRR.
.....|KWWWK
.....|KWWWK
.....|PWWWP
.....|.WWW.
.....|.KKK.
....K|K.KK.
...K.|...K.
..K..|...K.
..K..|...K.
.YY..|..YY.
''')


# D's and E's: the fisher girl and her puppy, the two (sets 29-30's second block)
pose('DE', 'girl walks', '80 7E / 7C --', '''
.....|.....
.WWW.|.....
OKKKK|.....
OPPPP|.OWO.
OPPKP|.WWWK
.PPP.|WWWW.
KWWWP|.O.O.
KCCCK|.....
.WWW.|.....
.CCC.|.....
RRRRR|.....
RRRRR|.....
.P.P.|.....
.P.P.|.....
.P.P.|.....
.K.K.|.....
''')
pose('DE', 'girl walks, on', '7A 7E / 78 76', '''
.....|.....
.WWW.|.....
OKKKK|.....
.PPPP|.OWO.
OPPKP|.WWWK
OPPP.|WWWW.
KWWWP|.O.O.
KCCCK|.....
.WWW.|.....
.CCC.|.....
RRRRR|.....
RRRRR|.....
.P..P|.....
P...P|.....
P....|P....
K....|K....
''')
pose('DE', 'girl stops', '74 72 / 70 38', '''
.....|.....
.WWW.|.....
OKKKK|.OWO.
OPPPP|.WWWK
OPPKP|WWWW.
.PPP.|.O.O.
KWWWP|.....
KCCCK|.....
.WWW.|.....
.CCC.|.....
RRRRR|.....
RRRRR|.....
.P.P.|.....
.P.P.|.....
.P.P.|.....
.K.K.|.....
''')
pose('DE', 'girl offers the puppy', '6E 6C / 6A --', '''
.....|.....
.WWW.|.....
OKKKK|..OWO
OPPPP|..WWW
OPPKP|.WWWW
.PPP.|PPO.O
KWWWW|.....
KCCCK|.....
.WWW.|.....
.CCC.|.....
RRRRR|.....
RRRRR|.....
.P.P.|.....
.P.P.|.....
.P.P.|.....
.K.K.|.....
''')
pose('DE', 'driver reaches, turned', '06 68 / -- 02', '''
.....|.....
.....|.KKK.
.....|KGKKK
.....|KKPPP
.....|KPPKP
.....|.KPP.
..PCC|CCCCK
.....|KCCCK
.....|.CCCP
.....|.CCC.
.....|.KKK.
.....|.KKK.
.....|.K.K.
.....|.K.K.
.....|.K.K.
.....|WW.WW
''')
pose('DE', 'driver throws up his arms', '66 64 / -- 62', '''
...P.|....P
...P.|....P
....C|....C
....C|.KKKC
....C|KGKKK
....C|PPPKK
....C|PKPPK
.....|CPPK.
.....|KCCCK
.....|.CCC.
.....|.KKK.
.....|.KKK.
.....|.K.K.
.....|.K.K.
.....|.K.K.
.....|WW.WW
''')
pose('DE', 'driver scratches his head', '60 5E / -- 62', '''
.....|.....
.....|.....
....P|PKKK.
...C.|KGKKK
...C.|PPPKK
....C|PKPPK
....C|.PPK.
.....|CCCCK
.....|KCCCK
.....|.CCC.
.....|.KKK.
.....|.KKK.
.....|.K.K.
.....|.K.K.
.....|.K.K.
.....|WW.WW
''')
pose('DE', 'blonde turns', '5C / 5A', '''
.....
.KKK.
KWYYK
YYPPP
OYPKP
YYPP.
OYY..
YWWWK
PWWWP
KWWWK
WWWWW
.P.P.
.P.P.
.P.P.
.P.P.
.R.R.
''')
pose('DE', 'blonde reaches', '58 56 / -- 54', '''
.....|.....
.....|.KKK.
.....|KWYYK
.....|PPPYY
.....|PKPYO
.....|.PPYY
.....|..YYO
..PPP|WWWWY
.....|.WWWP
.....|KWWWK
.....|WWWWW
.....|.P.P.
.....|.P.P.
.....|.P.P.
.....|.P.P.
.....|.R.R.
''')
pose('DE', 'blonde takes the puppy', '52 50 / -- 54', '''
.....|.....
.....|.KKK.
.....|KWYYK
.....|PPPYY
.OWO.|PKPYO
KWWW.|.PPYY
.WWWW|..YYO
.O.OP|PWWWY
.....|.WWWP
.....|KWWWK
.....|WWWWW
.....|.P.P.
.....|.P.P.
.....|.P.P.
.....|.P.P.
.....|.R.R.
''')
pose('DE', 'blonde hugs the puppy', '4E 4C / 4A 48', '''
.....|.....
.....|.KKK.
.....|KWYYK
.....|PPPYY
.....|PKPYO
....O|WOPYY
...KW|WWPYO
....W|WWPWY
....O|.OWWP
.....|KWWWK
.....|WWWWW
.....|.P.P.
.....|.P.P.
.....|.P..P
.....|.P..P
.....|.R..R
''')
pose('DE', 'driver reaches, open hand', '46 04 / -- 02', '''
.....|.....
.....|.KKK.
.....|KGKKK
.....|PPPKK
.....|PKPPK
.P...|.PPK.
..PCC|CCCCK
.....|KCCCK
.....|.CCCP
.....|.CCC.
.....|.KKK.
.....|.KKK.
.....|.K.K.
.....|.K.K.
.....|.K.K.
.....|WW.WW
''')
pose('DE', 'driver takes the puppy', '44 42 / -- 02', '''
.....|.....
.....|.KKK.
.....|KGKKK
.....|PPPKK
...OW|OKPPK
..KWW|WPPK.
...WW|WWCCK
...O.|OCCCK
.....|.CCCP
.....|.CCC.
.....|.KKK.
.....|.KKK.
.....|.K.K.
.....|.K.K.
.....|.K.K.
.....|WW.WW
''')
pose('DE', 'girl and driver', '40 3E / 3C 3A', '''
.....|.....
.WWW.|.KKK.
OKKKK|KGKKK
OPPPP|PPPKK
OPPKP|PKPPK
.PPP.|.PPK.
KWWWP|OWOCK
KCCCK|KWWCK
.WWW.|WWWCP
.CCC.|O.OC.
RRRRR|.KKK.
RRRRR|.KKK.
.P.P.|.K.K.
.P.P.|.K.K.
.P.P.|.K.K.
.K.K.|WW.WW
''')

# A's: the blonde, the mountain folk who toss the driver (set 26's first block)
pose('A', 'blonde stands', '62 / 60', BLONDE)
pose('A', 'blonde cheers', '5E / 5C', '''
.....
P...P
PKKKP
KWYYK
PPPYY
PKPYO
.PPYY
..YYO
KWWWY
KWWWK
WWWWW
.P.P.
.P.P.
.P.P.
.P.P.
.R.R.
''')
# the four folk, side by side (x 0, 8, 16, 24): a figure's letters (h
# hands, S sleeves, H hair or hat, F the face, E its eye, D the chin (a
# beard), T the body, M its front, U the trousers or the skirt, L the
# legs, B the boots) in each one's colours: the woodcutter (a red cap, an
# orange shirt), the hiker (a green hat and jacket, leather shorts), the
# old man (a black hat, a white beard, a black waistcoat), the woman (red
# hair, a cyan dirndl, a white apron)
FOLK = (dict(h='P', S='O', H='R', F='P', E='K', D='P', T='O', M='R', U='K', L='K', B='K'),
        dict(h='P', S='N', H='N', F='P', E='K', D='P', T='N', M='W', U='O', L='P', B='K'),
        dict(h='P', S='W', H='K', F='P', E='K', D='W', T='K', M='W', U='K', L='W', B='K'),
        dict(h='P', S='W', H='O', F='P', E='K', D='P', T='C', M='W', U='C', L='P', B='K'))
CATCH = '''
......
h....h
SKHHKS
SHHHHS
SFFEFS
SFFFFS
.DFFD.
.KTTK.
KTMMTK
KTMMTK
.TMMT.
.TMMT.
.UUUU.
.UUUU.
.UU.U.
.L..L.
.L..L.
.L..L.
.L..L.
BB..BB
'''


def folk(figures, h):
    """The four in their figures (pixel maps of FOLK's letters), side by side."""
    g = [['.'] * 30 for _ in range(h)]
    for k, fig in enumerate(figures):
        for y, row in enumerate(rows_of(fig)):
            for x, ch in enumerate(row):
                if ch != '.':
                    g[y][8 * k + x] = FOLK[k].get(ch, ch)
    return '\n'.join(''.join(r) for r in g)


pose('A', 'the folk catch', '42 40 3E 3C 3A 38 / 36 34 32 30 2E 2C / 2A 28 26 24 22 20',
     folk([CATCH] * 4, 24))
pose('A', 'the folk throw', '5A 58 56 54 52 50 / 4E 4C 4A 48 46 44', folk(['''
......
.KHHK.
KHHHHK
SFFEFS
SFFFFS
hDFFDh
STMMTS
KTMMTK
.TMMT.
UUUUUU
UU..UU
LL..LL
LL..LL
BB..BB
'''] * 4, 16))
pose('A', 'the folk cheer', '1E 1C 1A 18 16 14 / 12 10 32 0E 0C 0A / 08 06 26 24 04 02', folk(['''
.HH...
hHH...
S.KK..
SKHHK.
SHHHHK
SFFEFS
.DFFDS
.KTTKh
KTMMT.
KTMMT.
.TMMT.
.TMMT.
.UUUU.
.UUUU.
.UU.U.
.L...L
.L...L
.L...L
.L...L
BB...B
''', CATCH, '''
......
....KK
....hH
.KHHS.
KHHHS.
SFFES.
SFFFS.
.DFFD.
KTMMTK
hTMMTK
.TMMT.
.TMMT.
.UUUU.
.UUUU.
.UU.U.
.L..L.
.L..L.
.L..L.
.L..L.
BB..BB
''', '''
......
......
......
.KHHK.
KHHHHK
SFFEFS
SFFFFS
.DFFD.
.KTTK.
KThhTK
KThhTK
.TMMT.
UUUUUU
UUUUUU
UUUUUU
.L..L.
.L..L.
.L..L.
.L..L.
BB..BB
'''], 24))

# A's: the girl who walks in, the driver tossed (set 26's second block)
pose('A2', 'dirndl girl walks', '9C / 9A', '''
.....
.KKK.
KOOOK
PPPOO
PKPOO
.PPOO
KWWWO
PKWKP
RRWRR
RRWRR
RRWRR
.P.P.
P..P.
P...P
P...P
K...K
''')
pose('A2', 'dirndl girl walks, on', '98 / 96', '''
.....
.....
.KKK.
KOOOK
PPPOO
PKPOO
.PPOO
KWWWO
PKWKP
RRWRR
RRWRR
RRWRR
.PP..
.PP..
.PP..
.KK..
''')
pose('A2', 'dirndl girl stands', '94 / 92', '''
.....
.KKK.
KOOOK
PPPOO
PKPOO
.PPOO
KWWWO
PKWKP
RRWRR
RRWRR
RRWRR
.P.P.
.P.P.
.P.P.
.P.P.
.K.K.
''')
pose('A2', 'the driver tossed', '90 8E 8C 8A', '''
........P....P......
.........C..C.......
..W.......KK.PPPK...
..WKKKKKCCCCPPKPGK..
......KKCCCCPPPPKK..
..WKKKKKCCCCKPPKKK..
..W.......KK.KKKK...
''')

# B's: the engine's smoke over the hood (set 27's second block)
pose('B', 'smoke rises', '8C', '''
.....
.....
.....
..KK.
.KWWK
..KK.
''')
pose('B', 'smoke puffs', '8A', '''
.KK..
KWWKK
KWWWK
KWWGK
.KKK.
''')
pose('B', 'smoke clears', '8E', '''
..KK.
.KWWK
..KK.
''')

# the car frames (img_ending, v_car_frame $BD-$C1: art/other.aseprite), over the
# picture's roadster (sunset.py car: its cockpit at x 70-79 over the door's
# top, line 168: the seated heads lines 158-167; the windscreen 80-83): the
# two seated, the driver looking round, hopping out over the door, standing
# beside it in front of the blonde (frame 3: its ZX0 stream at most gfx.py
# ENDING_STEP, 80 bytes); frame 4's first column the driver beside the car
# (C, D and E show it alone)
CAR = 'A8 A6 A4 A2 / A0 9E 9C 9A'
pose('car0', 'seated', CAR, '''
....................
.KKK..KKK...........
KGKKKKWYYK..........
KKPPPYYPPP..........
KPPKPOYPKP..........
.KPP.YYPP...........
''')
pose('car1', 'seated, looking', CAR, '''
....................
.KKK..KKK...........
KGKKKKWYYK..........
PPPKKYYPPP..........
PKPPKOYPKP..........
.PPK.YYPP...........
''')
pose('car2', 'hopping out', CAR, '''
.KKK................
KGKKK.KKK...........
PPPKKKWYYK..........
PKPPKYYPPP..........
.PPK.OYPKP..........
KCCCKYYPP...........
KCCCK...............
PCCCP...............
.KKK................
KKK.................
K...................
WW..................
''')
pose('car3', 'out', CAR, '''
....................
......KKKKKK........
.....KWYKGKKK.......
.....YYPPPPKK.......
.....OYPPKPPK.......
.....YYPPPPK........
........KCCCK.......
........KCCCK.......
........PCCCP.......
.........CCC........
.........KKK........
.........KKK........
.........K.K........
.........K.K........
.........K.K........
........WW.WW.......
''')
pose('car4', 'beside the car', 'A8 / A6', DRIVER)


# --- the script's cells: B's two out of the car, C's village round it
# (tools/native/endings.py draws them over the picture, a row on two lines)
DRIVER_PUZZLED = '''
....P
.KKKP
KGKKC
PPPKC
PKPPC
.PPKC
KCCCK
KCCCK
PCCCK
.CCC.
.KKK.
.KKK.
.K.K.
.K.K.
.K.K.
WW.WW
'''
BLONDE_AKIMBO = '''
.....
.KKK.
KWYYK
PPPYY
PKPYO
.PPYY
..YYO
KWWWY
P.W.P
.PWP.
WWWWW
.P.P.
.P.P.
.P.P.
.P.P.
.R.R.
'''


def b_two(step):
    """B's two at the script's step (1-5: out of the car, beside it):
    [(picture, x, line)]."""
    if step < 5:
        return [(rows_of(DRIVER), 78, 157), (rows_of(BLONDE), 84, 157)]
    return [(rows_of(DRIVER_PUZZLED), 78, 157), (rows_of(BLONDE_AKIMBO), 84, 157)]


# C's village: two girls in bonnets, red and cyan, the driver with his
# tulips up, the farmer waving his cap; petals in the air
VILLAGE = (dict(h='P', H='W', F='P', E='K', D='P', S='W', T='R', M='W', U='R', L='W', B='Y', A='Y'),
           dict(h='P', H='K', F='P', E='K', D='P', S='C', T='C', M='C', U='K', L='K', B='W', A='K'),
           dict(h='P', H='W', F='P', E='K', D='P', S='W', T='C', M='W', U='C', L='W', B='Y', A='O'),
           dict(h='P', H='K', F='P', E='K', D='W', S='W', T='W', M='R', U='K', L='K', B='Y', A='W'))
GIRL = '''
R.....
N.....
hKHHK.
SHHHHK
SAFEFA
SFFFFK
.KFFK.
STMMTh
.TMMT.
UUMMUU
UUMMUU
UUMMUU
UUUUUU
.L..L.
.L..L.
.L..L.
BB..BB
'''


def c_crowd():
    """C's village round the driver (x 64-93, from line 156): [(picture,
    x, line)]."""
    figs = [GIRL, '''
.RNR..
RNRNR.
.hNh..
SKHHKS
SHHHHS
SFFEFS
.FFFF.
.KFFK.
STMMTS
.TMMT.
.UUUU.
.UUUU.
.UU.U.
.L..L.
.L..L.
.L..L.
BB..BB
''', '''
.....R
.....N
.KHHKh
KHHHHS
AFEFFA
KFFFFS
.KFFK.
hTMMTS
.TMMT.
UUMMUU
UUMMUU
UUMMUU
UUUUUU
.L..L.
.L..L.
.L..L.
BB..BB
''', '''
....KK
....hK
....S.
.KHHS.
KHHHS.
SFFES.
SFFFS.
.DDD..
STMMT.
.TMMT.
.UUUU.
.UUUU.
.UU.U.
.L..L.
.L..L.
.L..L.
BB..BB
''']
    g = [['.'] * 30 for _ in range(18)]
    for k, fig in enumerate(figs):
        for y, row in enumerate(rows_of(fig)):
            for x, ch in enumerate(row):
                if ch != '.':
                    g[y + 1][8 * k + x] = VILLAGE[k].get(ch, ch)
    for x, y, c in ((6, 0, 'P'), (15, 0, 'R'), (21, 1, 'Y'), (27, 0, 'P'), (12, 3, 'Y')):
        g[y][x] = c
    return [([''.join(r) for r in g], 64, 156)]


# --- the poses into tiles, the sheets -------------------------------------------
def tiles(block):
    """{tile: its 4 rows of 8 pens}: the block's poses cut into their
    sprites (a sprite's columns 0, 2, 3, 5, 6 the pose's, the others a
    neighbour's: EXPAND), a tile two poses share drawn alike; nothing drawn
    where a pose has no sprite."""
    out = {}
    for b, name, lay, rows in POSES:
        if block not in GROUP[b]:
            continue
        px = pens(rows)
        cells = {(r, c) for r, c, _ in lay}
        for y, row in enumerate(px):
            for x, p in enumerate(row):
                assert p == 0 or (y // 8, x // 5) in cells, f'{name}: drawn where it has no sprite ({x}, {y})'
                assert p == 0 or 7 <= p <= 15, f'{name}: pen {p} ({x}, {y})'
        for r, c, t in lay:
            if owner(b, t) != block:
                continue
            for half in range(2):
                img = [[px[8 * r + 4 * half + y][5 * c + EXPAND[i]] for i in range(8)] for y in range(4)]
                assert out.get(t + half, img) == img, f'{name}: tile {t + half:02X} drawn two ways'
                out[t + half] = img
    return out


def owner(block, t):
    """The block of the pose's set (GROUP) that tile t is in."""
    keys = [k for k in GROUP[block] if 0 <= t - first_tile(k) < len(places(k))]
    assert len(keys) == 1, f'{block}: tile {t:02X} in {keys}'
    return keys[0]


_PLACES = {}


def places(key):
    """{tile: (x, y)}: the block's tiles' places in its sheet."""
    if key not in _PLACES:
        sheet, label = BLOCKS[key]
        first = first_tile(key)
        _PLACES[key] = {first + i: (x, y) for i, (x, y) in
                        enumerate(art.block_tiles(art.manifest()[sheet], label))}
    return _PLACES[key]


def sheet(name, write):
    """The sheet's blocks (BLOCKS) against the drawing (write: drawn into
    it, the tiles no pose shows blank): per block its pixels apart."""
    path = os.path.join(art.ART, f'{name}.aseprite')
    w, h, px = art.read_aseprite(path)
    apart = {}
    for key, (sh, _) in BLOCKS.items():
        if sh != name:
            continue
        drawn, where = tiles(key), places(key)
        assert set(drawn) <= set(where), f'{key}: tiles past its block'
        n = 0
        for t, (x, y) in where.items():
            rows = drawn.get(t, [[0] * 8] * art.TILE_H)
            for r in range(art.TILE_H):
                for i in range(8):
                    n += px[(y + r) * w + x + i] != rows[r][i]
                    if write:
                        px[(y + r) * w + x + i] = rows[r][i]
        apart[key] = n
    if write:
        art.write_aseprite(path, w, h, px)
    return apart


def rgb(ink):
    """A firmware colour's RGB (art.py write_aseprite's levels)."""
    g, rest = divmod(ink, 9)
    r, b = divmod(rest, 3)
    return tuple((0, 128, 255)[v] for v in (r, g, b))


def png(path):
    """Every pose on the road's grey (a pixel 8 x 8), its name and tiles;
    then the cells' people (b_two, c_crowd)."""
    from PIL import Image, ImageDraw
    import convert
    S, PAD = 8, 14
    pics = []
    cells = [('cells', name, [], [a + '.' + b for a, b in zip(*(rows for rows, _, _ in b_two(step)))])
             for name, step in (('B: the two', 1), ('B: the two, at the end', 5))]
    cells.append(('cells', 'C: the village', [], c_crowd()[0][0]))
    for block, name, lay, rows in POSES + cells:
        w, h = 5 * len(rows[0]) // 5, len(rows)
        im = Image.new('RGB', (w * S, h * S), rgb(13))
        d = ImageDraw.Draw(im)
        for y, row in enumerate(pens(rows)):
            for x, p in enumerate(row):
                if p:
                    d.rectangle([x * S, y * S, x * S + S - 1, y * S + S - 1], fill=rgb(convert.INKS[p]))
        pics.append((f'{block}: {name}', ' '.join(f'{t:02X}' for _, _, t in lay), im))
    cols, cw = 8, max(im.width for _, _, im in pics) + 20
    rows_h = []
    for i in range(0, len(pics), cols):
        rows_h.append(max(im.height for _, _, im in pics[i:i + cols]) + 3 * PAD)
    out = Image.new('RGB', (cols * cw + 20, sum(rows_h) + 20), (24, 24, 28))
    d = ImageDraw.Draw(out)
    y = 10
    for i in range(0, len(pics), cols):
        for j, (label, tl, im) in enumerate(pics[i:i + cols]):
            x = 10 + j * cw
            d.text((x, y), label[:cw // 6], fill=(230, 230, 230))
            d.text((x, y + PAD), tl[:cw // 6], fill=(150, 150, 150))
            out.paste(im, (x, y + 2 * PAD + 4))
        y += rows_h[i // cols]
    out.save(path)


def main(cmd, *rest):
    if cmd == 'png' and len(rest) == 1:
        png(rest[0])
    elif cmd in ('write', 'check') and not rest:
        for name in ('scenery', 'other'):
            apart = sheet(name, cmd == 'write')
            print(f'{name}: ' + ('drawn: ' if cmd == 'write' else 'pixels apart from the drawing: ')
                  + ', '.join(f'{BLOCKS[k][1]} {v}' for k, v in apart.items()))
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
