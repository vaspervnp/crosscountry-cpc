#!/usr/bin/env python3
"""The sound on the native disc (src/native/core.asm init, sound_load): its
code and what stays (src/native/sound.asm: for bank C6 at SND_BASE) from
track SOUND_TRACK, then the big songs (tools/native/sound.py, for the slot)
a track each, as raw sectors (AMSDOS never sees them). --over: a copy of a
disc with another sound's code on its track (make's other effect sets:
sound_test.py on each; sound_mutants.py's driver).

Usage: sound_disc.py crosscountry.dsk sound.bin song_81.bin song_82.bin song_83.bin
       sound_disc.py --over crosscountry.dsk OUT.dsk sound.bin
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from screens_disc import write  # noqa: E402

SOUND_TRACK, TRACK = 32, 9 * 512


def over(dsk, code):
    """The disc's bytes with the sound's code on its track in place of what
    was there (its sectors blank first)."""
    dsk = bytearray(dsk)
    size = dsk[0x32] | dsk[0x33] << 8
    at = 0x100 + SOUND_TRACK * size + 0x100
    dsk[at:at + size - 0x100] = b'\xE5' * (size - 0x100)
    assert len(code) <= TRACK, len(code)
    write(dsk, SOUND_TRACK, code)
    return dsk


def main(dsk_path, code, *songs):
    dsk = bytearray(open(dsk_path, 'rb').read())
    for k, path in enumerate((code,) + songs):
        data = open(path, 'rb').read()
        assert len(data) <= TRACK, (path, len(data))
        write(dsk, SOUND_TRACK + k, data)
    open(dsk_path, 'wb').write(dsk)


if __name__ == '__main__':
    if len(sys.argv) == 5 and sys.argv[1] == '--over':
        open(sys.argv[3], 'wb').write(over(open(sys.argv[2], 'rb').read(),
                                           *(open(p, 'rb').read() for p in sys.argv[4:])))
    elif len(sys.argv) == 6:
        main(*sys.argv[1:])
    else:
        raise SystemExit(__doc__)
