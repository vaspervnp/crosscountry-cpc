#!/usr/bin/env python3
"""Files on the native disc as raw sectors (AMSDOS never sees them): each
from the start of a track, on as far as it goes (src/native: read with
disc_read).

Usage: disc_put.py crosscountry.dsk track file [track file ...]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from screens_disc import write  # noqa: E402


def main(dsk_path, *pairs):
    dsk = bytearray(open(dsk_path, 'rb').read())
    for track, path in zip(pairs[::2], pairs[1::2]):
        write(dsk, int(track), open(path, 'rb').read())
    open(dsk_path, 'wb').write(dsk)


if __name__ == '__main__':
    if len(sys.argv) < 4 or len(sys.argv) % 2:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
