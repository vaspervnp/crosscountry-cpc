#!/usr/bin/env python3
"""The native game's extra banks' images:
  C4: the road data (tools/road/build.py) at &4000; road_buf after it;
      the graphics the game copies as it goes (tools/native/gfx.py) at GFX_C4
  C5: the player car's frames (tools/road/car.py) at &4000, the HUD's
      drawing (src/native/hud_draw.asm) at HUD_C5 and HUD_C5B, its glyphs
      (tools/native/rally.py hud_glyphs) at HUD_AT
  C5 at GFX_C5: the player car's big frames, ZX0 (gfx.py)
  C4 at HZ_AT: the horizon's code (src/native/horizon.asm); its sky at
      HZ_ZERO (a zero image, then a row of cells showing it)
  C5 at GFX_HZ_C5: where each stage's horizon is on the disc (gfx.py);
      at RANK_AT: bank 13's ranking screen, its image ZX0, then the car's
      big frames that did not fit at GFX_C5 (gfx.py rank_c5.bin)
  C5 at TXT_C5: the thin texts' images (tools/native/texts.py)
  C5 at CAR_C5: where the car changed (src/native/hud_draw.asm car_prep),
      at its end; before it at ARCH_C5 the arches' code (src/native/
      arch.asm), their tones, sizes, the sizes' table and feet at ARCH_T5
      (after the car's big frames), the stages' parts and a row's drawing
      at ARCH_R5 (after the texts), its variables in the zeros after the
      HUD's code (hud.bin, hud2.bin: arch.asm ARCH_V4, ARCH_V5)
  C5 at WHEEL_C5: the rear wheels' tread, its code and strips (src/native/
      wheels.asm), after the car's big frames, before ARCH_T5
  C5 at DEPTH_AT: the shapes' depth tables (tools/native/course.py); the
      stages' lists are on the disc
  C6: bank 3's sprite layouts (tools/native/rehost.py) at &4000, the start
      line's code and picture (src/native/start.asm) at START_AT; the
      sprites' images from &5000 (src/native/sprites.asm SPR_IMAGE), their
      code (src/native/gfx.asm) at GFX_AT
  C7: the set image's bank 5 as it is (the curve profiles and their sequences,
      the stages' palettes: read by the logic, src/native/course.asm)

Usage: banks.py set.img road.bin car.bin outdir   (set.img: setimage.py's)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sprites'))
import rally  # noqa: E402

HUD_AT = 0x1800             # in C5 (src/native/hud.asm HUD_GLYPHS)
HUD_C5, HUD_C5B = 0x1680, 0x1B40    # in C5 (src/native/hud_draw.asm)
STAGES_AT = 0x1C00          # (C5: free from here)
GFX_C4 = 0x1C00             # in C4 (tools/native/gfx.py GFX_AT)
GFX_C5 = 0x1C00             # in C5 (tools/native/gfx.py GFX_C5)
TXT_C5 = 0x2A80             # in C5 (src/native/texts.asm TXT_C5)
DEPTH_AT = 0x3000           # in C5 (tools/native/course.py DEPTH_AT)
GFX_HZ_C5 = 0x3840          # in C5: where the horizons are (tools/native/gfx.py)
HZ_ZERO = 0x1B60            # in C4: the horizon's sky (src/native/horizon.asm
HZ_AT = 0x37DE              # HZ_ZERO), its code (HZ_AT)
ROAD_BUF_END = 0x1500 + 1632    # in C4 (road_buf at &5500: tools/road/build.py RUNS_BUF)
SPR_END = 0x1000 + 0x0AA0       # in C6: the sprites' images (src/native/sprites.asm)
GFX_AT = 0x1AA0                 # in C6: their code (src/native/gfx.asm GFX_AT)
RANK_AT = 0x3960                # in C5: bank 13's ranking screen (src/native/flow.asm)
CAR_C5 = 0x3E40                 # in C5: car_prep (src/native/hud_draw.asm CAR_C5)
ARCH_C5, ARCH_T5, ARCH_R5 = 0x3BC0, 0x2955, 0x2F20   # in C5: the arches (src/native/arch.asm)
WHEEL_C5 = 0x27C4               # in C5: the rear wheels (src/native/wheels.asm; gfx.py GFX_C5_END)
START_AT = 0x0950               # in C6: the start line's code and picture (src/native/start.asm)
TAILS_AT = 0x2540               # in C6: the flow's code (src/native/core.asm)


def main(img_path, road_path, car_path, outdir):
    rom = open(img_path, 'rb').read()
    assert len(rom) == 0x40000, f'banks.py: {img_path}: not a set\'s image (setimage.py)'
    road = open(road_path, 'rb').read()
    car = open(car_path, 'rb').read()
    hud = rally.hud_glyphs()
    assert len(road) <= 0x1500 and ROAD_BUF_END <= STAGES_AT and HUD_AT + len(hud) <= STAGES_AT
    gfx_c4 = open(os.path.join(outdir, 'gfx_c4.bin'), 'rb').read()
    assert ROAD_BUF_END <= GFX_C4 and GFX_C4 + len(gfx_c4) <= 0x4000
    c4 = bytearray(road + bytes(GFX_C4 - len(road)) + gfx_c4)
    assert ROAD_BUF_END <= HZ_ZERO and HZ_ZERO + 0xA0 <= GFX_C4
    c4[HZ_ZERO + 0x20:HZ_ZERO + 0xA0] = bytes([0x7C]) * 128     # (HZ_ZERO_M: at +#1C, zeros)
    hz = open(os.path.join(outdir, 'hz.bin'), 'rb').read()
    assert len(c4) <= HZ_AT and HZ_AT + len(hz) <= 0x4000
    c4 += bytes(HZ_AT - len(c4)) + hz
    open(os.path.join(outdir, 'bank4.bin'), 'wb').write(c4)
    depth = open(os.path.join(outdir, 'depth_c5.bin'), 'rb').read()
    hud_code = open(os.path.join(outdir, 'hud.bin'), 'rb').read()
    assert len(car) <= HUD_C5 and HUD_C5 + len(hud_code) <= HUD_AT
    c5 = car + bytes(HUD_C5 - len(car)) + hud_code
    c5 += bytes(HUD_AT - len(c5)) + hud
    hud_code2 = open(os.path.join(outdir, 'hud2.bin'), 'rb').read()
    assert len(c5) <= HUD_C5B and HUD_C5B + len(hud_code2) <= GFX_C5
    c5 += bytes(HUD_C5B - len(c5)) + hud_code2
    gfx_c5 = open(os.path.join(outdir, 'gfx_c5.bin'), 'rb').read()
    assert len(c5) <= GFX_C5
    c5 += bytes(GFX_C5 - len(c5)) + gfx_c5
    wheel = open(os.path.join(outdir, 'wheelc5.bin'), 'rb').read()
    assert len(c5) <= WHEEL_C5 and WHEEL_C5 + len(wheel) <= ARCH_T5
    c5 += bytes(WHEEL_C5 - len(c5)) + wheel
    archt = open(os.path.join(outdir, 'archt.bin'), 'rb').read()
    assert len(c5) <= ARCH_T5
    c5 += bytes(ARCH_T5 - len(c5)) + archt
    texts = open(os.path.join(outdir, 'texts_c5.bin'), 'rb').read()
    assert len(c5) <= TXT_C5
    c5 += bytes(TXT_C5 - len(c5)) + texts
    archr = open(os.path.join(outdir, 'archr.bin'), 'rb').read()
    assert len(c5) <= ARCH_R5
    c5 += bytes(ARCH_R5 - len(c5)) + archr
    assert len(c5) <= DEPTH_AT and DEPTH_AT + len(depth) <= 0x4000
    c5 += bytes(DEPTH_AT - len(c5)) + depth
    hz = open(os.path.join(outdir, 'gfx_hz_c5.bin'), 'rb').read()
    assert len(c5) <= GFX_HZ_C5 and GFX_HZ_C5 + len(hz) <= 0x4000
    c5 += bytes(GFX_HZ_C5 - len(c5)) + hz
    rank = open(os.path.join(outdir, 'rank_c5.bin'), 'rb').read()
    assert len(c5) <= RANK_AT and RANK_AT + len(rank) <= ARCH_C5
    c5 += bytes(RANK_AT - len(c5)) + rank
    arch = open(os.path.join(outdir, 'arch.bin'), 'rb').read()
    assert ARCH_C5 + len(arch) <= CAR_C5
    c5 += bytes(ARCH_C5 - len(c5)) + arch
    carc5 = open(os.path.join(outdir, 'carc5.bin'), 'rb').read()
    assert CAR_C5 + len(carc5) <= 0x4000
    c5 += bytes(CAR_C5 - len(c5)) + carc5
    open(os.path.join(outdir, 'bank5.bin'), 'wb').write(c5)
    layouts = open(os.path.join(outdir, 'layouts_c6.bin'), 'rb').read()
    start = open(os.path.join(outdir, 'start.bin'), 'rb').read()
    tails = open(os.path.join(outdir, 'tails.bin'), 'rb').read()
    assert len(layouts) <= START_AT and START_AT + len(start) <= 0x1000
    gfx = open(os.path.join(outdir, 'gfx.bin'), 'rb').read()
    assert SPR_END <= GFX_AT and GFX_AT + len(gfx) <= TAILS_AT and TAILS_AT + len(tails) <= 0x4000
    c6 = layouts + bytes(START_AT - len(layouts)) + start
    c6 += bytes(GFX_AT - len(c6)) + gfx
    open(os.path.join(outdir, 'bank6.bin'), 'wb').write(c6 + bytes(TAILS_AT - len(c6)) + tails)
    open(os.path.join(outdir, 'bank7.bin'), 'wb').write(rom[5 * 0x4000:6 * 0x4000])


if __name__ == '__main__':
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
