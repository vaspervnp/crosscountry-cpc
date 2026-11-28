#!/usr/bin/env python3
"""The game's graphic sets: what each one streams into the sprite image.

The game asks for a set by number (gfx_set, a = set): the set image's
table (SET_TABLE) points to a count and that many bytes of job records, 5 bytes each (bank,
VRAM write address | $4000, source in the $8000 window).  The streamer
(gfx_stream) unpacks a job one bitplane at a time: plane p goes to address + p,
+ 4, + 8 ...  Each plane is a run-length stream ending with a 0 byte: a
header n | $80 is followed by n bytes to copy, a header n (1-127) by one
byte to write n times.

Sets 2-16 are the stages' (a scenery block from bank B at $2000, a block of
signs or traffic higher in the sprite area, the horizon's tiles from bank
D); the sprite image's VRAM area is $2000-$3FFF (tiles 256-511).

Each call of the streamer (one per frame interrupt) writes 128 bytes of a
plane, or what is left of it: a plane of n bytes takes n // 128 + 1 calls
(it reads the plane's end on the last).

A module of the build's (gfx.py, coursec.py, texts.py: on the set's image,
its 16K banks).
"""

SET_TABLE = 0x53AB
SETS = 31
SPRITES = 0x2000            # the sprite tiles' VRAM area: $2000-$3FFF


def word(rom, a):
    return rom[a] | rom[a + 1] << 8


def sets(rom):
    """Per set: [(bank, VRAM address, source offset in the bank)]."""
    out = []
    for i in range(SETS):
        p = word(rom, SET_TABLE + 2 * i)
        n = rom[p]
        out.append([(rom[p + 1 + j], word(rom, p + 2 + j) & 0x3FFF,
                     word(rom, p + 4 + j) - 0x8000) for j in range(0, n, 5)])
    return out


def planes(rom, bank, src):
    """A job's four planes' bytes, and the stream's length."""
    hl = bank * 0x4000 + src
    out = []
    for _ in range(4):
        plane = bytearray()
        while True:
            h = rom[hl]
            hl += 1
            if h == 0:
                break
            n = h & 0x7F
            if h & 0x80:
                plane += rom[hl:hl + n]
                hl += n
            else:
                plane += bytes([rom[hl]]) * n
                hl += 1
        out.append(bytes(plane))
    return out, hl - (bank * 0x4000 + src)


def unpack(rom, bank, src):
    """A job's VRAM bytes (interleaved planes) and the stream's length."""
    ps, length = planes(rom, bank, src)
    n = max(len(p) for p in ps)
    vram = bytearray(4 * n)
    for p, data in enumerate(ps):
        vram[p:p + 4 * len(data):4] = data
    return bytes(vram), length
