#!/usr/bin/env python3
"""The core's image (src/native/core.asm assembled whole) split into what the
disc holds: core.bin (base 0, &0000-&3FFF), logic.bin (base 1, from &4000 to
logic_end), screen.bin (src/native/screen.asm, at &C000) and tails.bin (the
flow's code for the screens' tails, the start's banner's after it
(src/native/banner.asm): the 8 of screen B, then the 8 of screen A,
tools/native/tails.py TAILS) and gfx.bin (src/native/gfx.asm, for bank
C6: assembled at GFX_PHYS and GFX_PHYS2, in gaps of screen A's), hz.bin
(src/native/horizon.asm, for bank C4: at HZ_PHYS2, road_form4.asm's, then
at HZ_PHYS, others), start.bin
(src/native/start.asm, for bank C6: at START_PHYS), hud.bin and
hud2.bin (src/native/hud_draw.asm, for bank C5: at HUD_PHYS, HUD_PHYS2;
carc5.bin, its car_prep, at CAR_C5_PHYS), arch.bin, archt.bin and
archr.bin (src/native/arch.asm, for bank C5: at ARCH_PHYS, ARCH_PHYS2,
ARCH_PHYS3), wheelc5.bin (src/native/wheels.asm, for bank C5: at
WHEEL_PHYS).

Usage: split.py image.bin core.sym outdir
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tails import TAILS  # noqa: E402

GFX_PHYS, GFX_PHYS2 = 0x8800, 0x9000   # (src/native/gfx.asm: equs are not in the sym file)
HZ_PHYS, HZ_PHYS2 = 0x9800, 0x8000      # (src/native/horizon.asm: road_form4.asm's at HZ_PHYS2)
START_PHYS = 0xA000                     # (src/native/start.asm)
HUD_PHYS, HUD_PHYS2 = 0xA800, 0xAA00   # (src/native/hud_draw.asm)
CAR_C5_PHYS = 0xB100                    # (src/native/hud_draw.asm car_prep)
ARCH_PHYS, ARCH_PHYS2, ARCH_PHYS3 = 0xB800, 0xBB00, 0xBD00     # (src/native/arch.asm)
WHEEL_PHYS = 0xB300                     # (src/native/wheels.asm)


def main(image, sym_path, outdir):
    img = open(image, 'rb').read()
    sym = {}
    for line in open(sym_path):
        f = line.split()
        if len(f) >= 2 and f[1].startswith('#'):
            sym[f[0].lower()] = int(f[1][1:], 16)
    open(os.path.join(outdir, 'core.bin'), 'wb').write(img[:0x4000])
    open(os.path.join(outdir, 'logic.bin'), 'wb').write(img[0x4000:sym['logic_end']])
    tails = b''.join(img[at:at + n].ljust(n, b'\0') for at, n in TAILS)
    open(os.path.join(outdir, 'tails.bin'), 'wb').write(tails)
    open(os.path.join(outdir, 'screen.bin'), 'wb').write(img[0xC000:sym['screen_file']])
    code = img[GFX_PHYS:GFX_PHYS + sym['gfx_data'] - sym['gfx_start']]
    data = img[GFX_PHYS2:GFX_PHYS2 + sym['gfx_end'] - sym['gfx_data']]
    open(os.path.join(outdir, 'gfx.bin'), 'wb').write(code + data)
    open(os.path.join(outdir, 'hz.bin'), 'wb').write(img[HZ_PHYS2:HZ_PHYS2 + sym['hz_rest'] - sym['hz_start']]
                                                     + img[HZ_PHYS:HZ_PHYS + sym['hz_end'] - sym['hz_rest']])
    open(os.path.join(outdir, 'start.bin'), 'wb').write(
        img[START_PHYS:START_PHYS + sym['start_end'] - sym['start_start']])
    open(os.path.join(outdir, 'hud.bin'), 'wb').write(
        img[HUD_PHYS:HUD_PHYS + sym['hud_c5_end'] - sym['hud_c5_start']])
    open(os.path.join(outdir, 'hud2.bin'), 'wb').write(
        img[HUD_PHYS2:HUD_PHYS2 + sym['hud_c5b_end'] - sym['hud_c5b_start']])
    open(os.path.join(outdir, 'carc5.bin'), 'wb').write(
        img[CAR_C5_PHYS:CAR_C5_PHYS + sym['car_c5_end'] - sym['car_c5_start']])
    open(os.path.join(outdir, 'arch.bin'), 'wb').write(
        img[ARCH_PHYS:ARCH_PHYS + sym['arch_c5_end'] - sym['arch_c5_start']])
    open(os.path.join(outdir, 'archt.bin'), 'wb').write(
        img[ARCH_PHYS2:ARCH_PHYS2 + sym['arch_t5_code_end'] - sym['arch_t5_start']])
    open(os.path.join(outdir, 'archr.bin'), 'wb').write(
        img[ARCH_PHYS3:ARCH_PHYS3 + sym['arch_r5_code_end'] - sym['arch_r5_start']])
    open(os.path.join(outdir, 'wheelc5.bin'), 'wb').write(
        img[WHEEL_PHYS:WHEEL_PHYS + sym['wheel_c5_end'] - sym['wheel_c5_start']])


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
