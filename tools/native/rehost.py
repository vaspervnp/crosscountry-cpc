#!/usr/bin/env python3
"""Our logic's units placed, and the data they read from the course
set's image. Two units, each its file's head alone (every routine ours,
src/native):

  logic   base 1 (logic_code.asm): its routines src/native's (OURS_LOGIC,
          the object loop, every handler, the spawners, the depth sort and
          projection, the gate's flags; the sprite output in base 0:
          src/native/sprite_out.asm sat_out); its data (st_sand, the
          handler table: logic_data.asm)
  flow    the game's flow

Also writes logic_data.asm (the banked data the code reads, the handler
table: base 0), layouts_c6.bin (bank 3's sprite layouts, their pointers
moved to the bank at &4000), sizes_ro.asm and sizes_tc.asm (the objects'
sizes by depth: roadside.asm's ro_pics, ro_gate and ro_arch, traffic.asm's
tc_pics, the course set's), traffic_data.asm (the traffic's and the
crashes' numbers, the course set's: carobj.asm's and traffic.asm's equs),
physics_data.asm and physics_tables.asm (the physics' numbers and bank 9's
torque and ratios, the course set's: engine.asm's and steer.asm's equs,
engine.asm's en_torque, en_ratios and en_squares) and logic_writes.txt
(the logic's variables our logic code writes, or may write through a
pointer: for the harness; OURS_LOGIC's).

It reads the course set's image (setimage.py: the sand's edges, the
stages' colours, the high scores, the sizes, the layouts: the set's
layouts.txt, layouts.py's, or cross/'s without one), the set's traffic.txt
and physics.txt (traffic.py's and physics.py's of_set, cross/'s without
them) and the numbers frozen.py keeps (the object types' handlers, the
points).

Usage: rehost.py set.img SETDIR outdir
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sprites'))
import frozen  # noqa: E402
import sizes  # noqa: E402
import traffic  # noqa: E402
import physics  # noqa: E402

WIN = 0x8000
UNITS = {
    'logic': (                                      # (none here: the object loop ob_loop
                                                    # with ob_type, its jump through a
                                                    # table, and an object's clearing
                                                    # ob_slot_clear: src/native/objloop.asm;
                                                    # the car's objects: src/native/
                                                    # carobj.asm; the steering and
                                                    # the distance: src/native/
                                                    # steer.asm; the engine: src/native/
                                                    # engine.asm; the roadside objects
                                                    # and the gate's flags:
                                                    # src/native/roadside.asm; the
                                                    # flagman's cd_flagman:
                                                    # countdown.asm; the traffic, the
                                                    # collisions and the spawners:
                                                    # traffic.asm's; the sprite output:
                                                    # sprite_out.asm's; the depth lists
                                                    # and the projection:
                                                    # project.asm's; the score's adder
                                                    # score_add, the lap's time lap_time:
                                                    # score.asm's)
             ),
    # the game's flow (screens' states and the race's start and end), run
    # as a coroutine (src/native/flow.asm: flow_frame yields a frame), kept
    # where the screens' memory isn't shown (tools/native/tails.py)
    'flow': (                                       # (none here: a stage's road colours:
                                                    # stage.asm's; states 0 and 1:
                                                    # flow.asm's flow_logo; the states
                                                    # but the race and their codes:
                                                    # states.asm's; the race's start:
                                                    # countdown.asm's; the goal and the
                                                    # endings: goal.asm's; the goal's
                                                    # bonus bonus_step, the clock
                                                    # clock_tick: score.asm's)
             ),
}
# banked data read: (bank, bank window's address from, to) -> its label
SRC = os.path.join(HERE, '..', '..', 'src', 'native')
OURS_LOGIC = ('traffic.asm', 'roadside.asm', 'project.asm', 'engine.asm', 'steer.asm', 'carobj.asm',
              'objloop.asm')       # (the files in the logic unit's place, whose writes
                                    # logic_writes.txt lists as the unit's: logic_test.py's
                                    # owned variables)
SIZE_TABLES = (('sizes_ro.asm', 'ro_pics', 0x3751, 'ro_pics'), ('sizes_ro.asm', 'ro_gate', 0x3582, 'ro_gate'),
               ('sizes_ro.asm', 'ro_arch', 0x3606, 'ro_arch'),
               ('sizes_tc.asm', 'tc_pics', 0x39A6, 'tc_pics'))   # (the sizes by
                                        # depth: ro_pics, ro_gate, ro_arch, tc_pics, 48 bytes each, the
                                        # set's (sizes.txt: sizes.py); written for ours,
                                        # roadside.asm's and traffic.asm's places include them)
STEER_SAND = 0x2A4A                     # (the sand's edges by the shape, #12-#15, 8 bytes, the
                                        # course set's, roadc.py's offroad: steer.asm's st_sand, written
                                        # into logic_code.asm from the set's image)
BANKED = ((2, 0xBEC0, 0xC000, 'b2_hiscores'),               # (bank 2: the high scores)
          (10, 0xBF5B, 0xBFB5, 'b10_stage_colours'))             # (the stages' road colours; each its label,
                                                        # src/native's)
POINTS = 0xBFA0                   # (bank 2: the points table after the high scores, frozen.py's)
OURS_HANDLERS = ('mk_start', 'mk_step',     # (the map's marker's: src/native/states.asm, ours;
                 'cd_flagman',               # the flagman's: countdown.asm; the endings' objects:
                 'en_car_start', 'en_car_step', 'en_a_folk_start', 'en_a_folk_step', 'en_a_blonde_start', 'en_a_blonde_step', 'en_a_girl_start', 'en_a_girl_step',    # goal.asm)
                 'en_a_driver_start', 'en_a_driver_step', 'en_b_smoke_start', 'en_b_smoke_step', 'en_b_panels_start', 'en_b_panels_step', 'en_c_driver_start', 'en_c_driver_step',
                 'en_c_farmer_start', 'en_c_farmer_step', 'en_cde_blonde_step', 'en_de_driver_start', 'en_de_driver_step', 'en_de_girl_start', 'en_de_girl_step',
                 'tc3_start', 'tc3_step', 'tc4_start', 'tc4_step',    # (the traffic's: traffic.asm; the
                 'ro_sign_left', 'ro_sign_right', 'ro_grid_left', 'ro_grid_right',    # roadside objects': roadside.asm)
                 'ro_gate_wait', 'ro_checkpoint', 'ro_arch_mark', 'ro_arch_start', 'ro_arch_step', 'ro_timeup_start', 'ro_timeup_step', 'ro_logo_start', 'ro_logo_step',
                 'cr_start', 'cr_step', 'sm_start', 'sm_step',    # (the car's objects: carobj.asm)
                 'cr_bump', 'cr_second_spin', 'cr_crash_flight', 'cr_crash_spin', 'cr_crash_hop')
LAYOUTS = (0x8000, 0x894C)        # bank 3: per sprite frame -> its layout; the layouts


def unit(name):
    """A unit's code: none (every routine ours, src/native), its file's
    head alone."""
    return [f'; generated by tools/native/rehost.py: unit {name}, its routines '
            'in src/native']


# the sprite table's places core.asm names (not ram.txt's: its labels and
# equs, the logic's RAM's places), for written()
SAT_PLACES = {'v_sat': 0xC600, 'v_sat_y_rest': 0xC601, 'v_sat_x': 0xC680}


def written(line, places):
    """The logic's variables a line writes, or may write through a pointer
    it loads (places: their names -> their addresses in the logic's RAM,
    var_places())."""
    out = {places[v] for v in re.findall(r'ld \((\w+)\),', line) if v in places}
    return out | {places[v] for v in re.findall(r'ld (?:hl|de|ix|iy),(\w+)$', line.split(';')[0].strip())
                  if v in places}


def var_places():
    """The logic's variables' names -> their addresses in the logic's RAM:
    ram.txt's (frozen.py ram_names) and the sprite table's (SAT_PLACES)."""
    out = {name: a for a, name in frozen.ram_names().items()}
    out.update(SAT_PLACES)
    return out


def main(img_path, setdir, outdir):
    rom = open(img_path, 'rb').read()
    assert len(rom) == 0x40000, f'rehost.py: {img_path}: not a set\'s image (setimage.py)'
    writes, places = set(), var_places()
    for name in UNITS:
        out = unit(name)
        if name == 'logic':                 # (steer.asm's table: the course set's)
            out += ['; the sand\'s edges by the shape (st_sand, the course set\'s: roadc.py offroad):',
                    '; steer.asm\'s', 'st_sand:',
                    '        db ' + ','.join('#%02X' % x for x in rom[STEER_SAND:STEER_SAND + 8])]
        open(os.path.join(outdir, f'{name}_code.asm'), 'w').write('\n'.join(out) + '\n')
    for f in OURS_LOGIC:                    # (ours in the unit's place writes them)
        for line in open(os.path.join(SRC, f)):
            writes |= written(line, places)

    # a sign's or a grid car's picture, the checkpoint gate's, an arch's and
    # a traffic car's size, each by its depth (ro_pics, ro_gate, ro_arch, tc_pics:
    # the course set's, its sizes.txt's, ours, sizes.py's DEFAULT, without
    # one) for ours (roadside.asm ro_pics, ro_gate, ro_arch, traffic.asm
    # tc_pics: copies of the set's image's, in their places), each a table
    # the game can take (sizes.py's check)
    sized = {}
    for name, label, a, table_name in SIZE_TABLES:
        t = rom[a:a + sizes.DEPTHS]
        kind = sizes.kind_at(a)
        try:
            sizes.check({kind: sizes.steps(t)})
        except sizes.SizesError as e:
            raise SystemExit(f'rehost.py: {table_name} ({label}): {e}')
        sized.setdefault(name, [f'; generated by tools/native/rehost.py: the sizes by depth (the course set\'s '
                                'sizes.txt, ours without one: tools/native/sizes.py), as the ROM has them'])
        sized[name] += [f'{label}:                          ; ({table_name}, {kind}: '
                        + ' '.join(f'{s}@{d}' for s, d in sizes.steps(t)) + ')']
        sized[name] += ['        db ' + ','.join(str(x) for x in t[i:i + 16]) for i in range(0, len(t), 16)]
    for name, out in sized.items():
        open(os.path.join(outdir, name), 'w').write('\n'.join(out) + '\n')

    # the traffic's and the crashes' numbers (a bump's loss, push and steps,
    # a crash's speeds, push and steps, the models by a random number or by
    # the speed: the course set's, its traffic.txt's, cross/'s without one)
    # for ours (carobj.asm's cr_hit and cr_crash, traffic.asm's tc_make:
    # traffic_data.asm's equs)
    try:
        cars = traffic.of_set(setdir)
    except traffic.TrafficError as e:
        raise SystemExit(f'rehost.py: the traffic\'s and the crashes\' numbers: {e}')
    open(os.path.join(outdir, 'traffic_data.asm'), 'w').write('\n'.join(traffic.equs(cars)) + '\n')

    # the physics (bank 9's torque, $BDA9, and ratios, $BD69; the gears'
    # tops, the start's number, the brakes, the bend's push's divisor and
    # ease: the course set's, its physics.txt's, cross/'s without one) for
    # ours (engine.asm's en_torque, en_ratios and
    # en_squares, the ratios' squares' bits 12-27, rasm's of each:
    # physics_tables.asm, which engine.asm includes in their page; its and
    # steer.asm's operands: physics_data.asm's equs)
    try:
        phys = physics.of_set(setdir)
    except physics.PhysicsError as e:
        raise SystemExit(f'rehost.py: the physics\' numbers: {e}')
    open(os.path.join(outdir, 'physics_data.asm'), 'w').write('\n'.join(physics.equs(phys)) + '\n')
    open(os.path.join(outdir, 'physics_tables.asm'), 'w').write('\n'.join(physics.tables(phys)) + '\n')

    data = ['; generated by tools/native/rehost.py: the data our logic reads (the banks\' tables from the set\'s '
            'image, the high scores and the points, the object types\' handlers)']
    for bank, lo, hi, label in BANKED:
        data.append(f'{label}:')
        b = rom[bank * 0x4000 + lo - WIN:bank * 0x4000 + hi - WIN]
        if (bank, lo) == (2, 0xBEC0):       # (the high scores the set's, the points after them frozen.py's)
            b = b[:POINTS - lo] + frozen.points()
        data += ['        db ' + ','.join('#%02X' % x for x in b[i:i + 16]) for i in range(0, len(b), 16)]
    data.append('; per object type 1-: its handler (ob_loop)')
    data.append('obj_types:')
    gone = []
    for t, name in enumerate(frozen.obj_types(), 1):
        if name not in OURS_HANDLERS:
            gone.append(f'${t:02X} {name}')
        data.append(f'        dw {name}')
    if gone:                            # (a type's handler one of ours)
        raise SystemExit('rehost.py: object types whose handler is none of ours '
                         f'(rehost.py\'s OURS_HANDLERS, each a label of src/native): {", ".join(gone)}')
    open(os.path.join(outdir, 'logic_data.asm'), 'w').write('\n'.join(data) + '\n')

    # the layouts (the set's image's bank 3: its layouts.txt, layouts.py's,
    # or cross/'s without one), for bank C6 at &4000:
    # the pointers moved there
    src = bytes(rom[3 * 0x4000 + LAYOUTS[0] - WIN:3 * 0x4000 + LAYOUTS[1] - WIN])
    lay = bytearray(src)
    first = min(lay[2 * f] | lay[2 * f + 1] << 8 for f in range(8))
    for f in range((first - LAYOUTS[0]) // 2):
        p = lay[2 * f] | lay[2 * f + 1] << 8
        if LAYOUTS[0] <= p < LAYOUTS[1]:
            p -= WIN - 0x4000
        lay[2 * f], lay[2 * f + 1] = p & 0xFF, p >> 8
    # the sprite output (src/native/sprite_out.asm) finds a row's first shown
    # and last tile by L alone: each layout's first row in a page (C6's at
    # &4000 as bank 3's at $8000: the same pages)
    for f in range((first - LAYOUTS[0]) // 2):
        p = src[2 * f] | src[2 * f + 1] << 8
        if LAYOUTS[0] <= p < LAYOUTS[1] and ((p + 4) & 0xFF) + src[p - LAYOUTS[0] + 1] - 1 > 0xFF:
            raise SystemExit(f'rehost.py: picture ${f:02X}\'s layout (${p:04X}): its first row crosses a page '
                             '(sprite_out.asm steps it by L alone)')
    open(os.path.join(outdir, 'layouts_c6.bin'), 'wb').write(bytes(lay))
    open(os.path.join(outdir, 'logic_writes.txt'), 'w').write(
        '\n'.join(f'{a:04X}' for a in sorted(writes)) + '\n')


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
