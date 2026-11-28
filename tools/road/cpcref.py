"""What the CPC road renderer (the native's road_draw.asm) must put on screen, computed
in Python from the logic's RAM state and the road data (tools/road/build.py):
the golden reference for the emulator tests.

The CPC shows the logic's lines 92-191 (the bottom 100) in pairs: each pair
from its first line, on four scanlines (half the logic's vertical
resolution, for speed).  And the logic's columns 48-207 (160 Mode 0 pixels), from a screen at
&4000.
"""

FIRST_LINE = 92         # the logic's line shown on the CPC's top line
PAIRS = 50              # pairs of the logic's lines shown
LEFT = 48               # the logic's column shown on the CPC's left edge
SKY = 0                 # pen above the road (the horizon comes later)
SAND = 8
WHITE = 7
RED = 13                # the road's edges' marks (tools/road/build.py: $18 + k)
BASE = 0x4000


def lit(k, phase):
    """Band class k (1-6) shows its light road and white marks."""
    return (k - 1 + phase) % 6 < 3


def mode0(left, right):
    """The Mode 0 byte for two pixels of pens left, right."""
    b = 0
    for bit, (l, r) in enumerate(((7, 6), (3, 2), (5, 4), (1, 0))):
        if left >> bit & 1:
            b |= 1 << l
        if right >> bit & 1:
            b |= 1 << r
    return b


def mode0_pens(b):
    """A Mode 0 byte's two pixels' pens (left, right)."""
    left = right = 0
    for bit, (l, r) in enumerate(((7, 6), (3, 2), (5, 4), (1, 0))):
        left |= (b >> l & 1) << bit
        right |= (b >> r & 1) << bit
    return left, right


def screen_address(cpc_line):
    return 0x4000 + (cpc_line & 7) * 0x800 + (cpc_line >> 3) * 80


def runs_at(data, addr):
    """The descriptor at CPU address addr, as full runs [(end, pen)]."""
    o = addr - BASE
    n = data[o]
    pairs = [(data[o + 2 + 2 * i], data[o + 3 + 2 * i]) for i in range(n & 0x7F)]
    if n & 0x80:
        return [(e or 256, p) for e, p in pairs]
    starts = [0] + [e for e, _ in pairs[:-1]]
    full = pairs[:-1]
    full.append((256 - starts[-1], pairs[-1][1]))
    for i in range(len(pairs) - 2, -1, -1):
        full.append((256 - starts[i], pairs[i][1]))
    return full


def pen_at(runs, x, phase):
    for e, p in runs:
        if x < e:
            if p >= 0x10:
                k = p & 0x07
                return (RED if p & 0x08 else WHITE) if lit(k, phase) else k
            return p
    raise ValueError(x)


def frame(data, ram, masks):
    """{line: 80 screen bytes} for the first lines of the pairs (92,
94, ... 190), and the band phase.
    ram: the logic's work RAM ($C000-$DFFF); masks: per road row (b,
    negative), as the road builder (rm_build) leaves them on screen: its scroll
    entry's byte 8 >> 2 & $3E, byte 9's sign (tools/native/trace.py's)."""
    shape = ram[0x1B4]
    d = data[4 * shape:4 * shape + 4]
    table, first, n = d[0] | d[1] << 8, d[2], d[3]
    phase = ram[0x14D]
    hi = ram[0x1E88]
    out = {}
    for y in range(FIRST_LINE, 192, 2):
        if y < first:
            out[y] = bytes([mode0(SKY, SKY)] * 80)
            continue
        i = (y - first) // 2             # pairs
        t = table - BASE + 2 * i
        runs = runs_at(data, data[t] | data[t + 1] << 8)
        alt = None
        if shape >= 0x13:
            t += n
            alt = runs_at(data, data[t] | data[t + 1] << 8)
        b, negative = masks[i // 4]             # rows of 4 pairs
        mask = None
        if b:
            m = 256 - 4 * b
            mask = (0, m) if negative else (m, 256)
        hs = ram[((hi << 8) | ((2 * (y - 1)) & 0xFF)) - 0xC000]
        pens = []
        for x in range(LEFT, LEFT + 160):
            vx = (x - hs) & 0xFF
            if mask and mask[0] <= vx < mask[1]:
                pens.append(pen_at(alt, vx, phase) if alt else SAND)
            else:
                pens.append(pen_at(runs, vx, phase))
        out[y] = bytes(mode0(pens[2 * j], pens[2 * j + 1]) for j in range(80))
    return out, phase
