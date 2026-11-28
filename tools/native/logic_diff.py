#!/usr/bin/env python3
"""A routine of the logic, the build's against the reference's: the
native's (tools/cpcdbg, make's disc) and the reference's
(tools/native/reference.py: a blessed build of the native,
tests/reference/<set>/, a machine of its own) each run alone from the same
RAM image and registers, then the RAM compared (the logic's pages at their
native places: course.py's PAGES and FLOW_PAGES, the sprite table $C600 at
v_sat; the stage area, a staged case's, and depth_buf) and every register
(AF, BC, DE, HL, IX, IY: but those a routine's entry says, and why), the
stack.  Nothing else may change: the native's base RAM outside the pages'
places, the stub's and the routine's allow-list (the native's own
scratch), its extra banks (put back if they did; C6, the graphics' code,
where a routine asks a set of the sprites' graphics: the set compared
instead, by its script, and C6 changed only where a set's request
writes), its RAM configuration at the end (base 1's).  This reaches what
no flow does (an R a test never reads, an edge a flow never takes).

How each runs: a stub in screen B at &C100, after the booted game's base
RAM put back whole: interrupts off, base 1 paged in; I set; the registers
popped; the routine called (its stack in screen B); the registers pushed;
jr $.  The value ld a,r reads is the case's: cpcdbg sets R at each
(fixed_r: any code, ours too; checked first by an ld a,r of its own); 2,
what every ld a,r reads in the flows (R cleared at its ED's fetch), or
swept over 0-255 where a routine reads it.  The
registers not a routine's inputs, and F, at random (seeded): a routine
that reads one it shouldn't, or leaves one it should keep, shows.

The images: the reference's recordings of the flows at their handshakes
(ref_record.py's, --rec: the attract flow's demo race), as they are or
with the routine's inputs poked (edges,
random numbers: seeded, the same every run); in a race the stage's lists
and the shape's depth table put in the native's places and the course's
pointers translated both ways (logic_map.py's Map), else the ranking's
page ($D400) compared too.  A pointer register into the pages is compared
at its native place.  A chain (a case's sixth item, n): a loop in the
stub's area calls the routine n times and gives back a hash of what each
call gave back (chain()): the LFSR's whole period.  The tables the plans
read the set's image (core.sym's directory's set.img), the physics' and
the traffic's numbers the set's texts (--set: physics.py's and
traffic.py's of_set; the mutants of the numbers by them too).  Each case
run on the reference as on the game's (Ref: a Game of
its own, native_side), its result as projection() gives it (a register of
a routine's own translation, a pointer of the build's own, by its symbol;
the routine's display's bytes too, the stage area raw and
depth_buf), its digest cached in NB/ref_cache; the game's the same, byte
for byte, its own strays none.

  ROUTINES   what each takes and gives back, its cases (Routine)
  MUTANTS    changes to the native's copies (its base RAM, at a label's
             k-th instruction), each one some case must catch (--mutants)

  --quick    fewer cases (make native-test's, with --mutants)
  --cover=F  the native's instructions the cases ran, as logic_cover.py's
             runs' (report --with=F: which of those the tests never run
             the cases reach); the reference's runs not counted (cpcdbg's
             profile, the process's, off while one runs)
  --ref=DIR  the reference (tests/reference/cross by default)
  --rec=DIR  the reference's recordings (ref_record.py --where's)
  --set=DIR  the course set (make's SET_DIR)

Usage: logic_diff.py crosscountry.dsk core.sym [routine ...] --rec=DIR --set=DIR [--ref=DIR] [--quick] [--mutants]
       [--show=N] [--cover=F]
"""
import collections
import json
import os
import random
import re
import sys
import time
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'cpcdbg'))
sys.path.insert(0, HERE)
from flow_test import Flow  # noqa: E402
from course import PAGES, FLOW_PAGES, STAGE_AREA, native  # noqa: E402
from logic_map import Map, translate, word, page_ptr, PTR_PAGE, PTR_SAT  # noqa: E402
import traffic  # noqa: E402
import physics  # noqa: E402
import logic_cover  # noqa: E402
import z80  # noqa: E402  (the Z80 decoder, ours)
import reference  # noqa: E402
import cpcdbg  # noqa: E402  (its profile paused while the reference runs: --cover)

REGS = ('af_', 'bc_', 'de_', 'hl_', 'af', 'bc', 'de', 'hl', 'ix', 'iy')     # (_: the shadow set)
COMPARED = ('a', 'f', 'bc', 'de', 'hl', 'ix', 'iy', 'af_', 'bc_', 'de_', 'hl_')
SAT = (0xC600, 0xC700)
DEPTH_LISTS = (0xCE00, 0xD100)          # (48 rows of 16: a count, then the objects' slots)
F_UNDOC = 0x28                          # (F's bits 5 and 3: no instruction branches on them)
RANK = (0xD400, 0xDA00)                 # (in a race the native's stage area)
# the stub's place: (stub, its registers in, out, the routine's stack)
CPC_AT = (0xC100, 0xC1C0, 0xC200, 0xC400)
DEPTH_SYNTH = 0xDD00                    # (a depth table of a case's own, in the image's $DD00, under its
                                        # stack: the projection's every row and

                                        # scale; the native's its copy)
I_APART = 0xA5                          # (the native's I: the case's R xor this, so that an
                                        # ld a,i where ld a,r was shows)


OUT_N = 2 * len(REGS) + 2              # (the registers given back, the stack pointer below)


def stub(at, call, regs, i):
    """di; the CPC's base 1; I (i);
    the registers, the shadow set's too; call; di (a routine may leave the
    interrupts on: gs_step's graphics sets, s_flush's reads, and step
    1.11b's stage_lists, the disc's read; an interrupt's push would land on the
    registers'); the registers pushed below `out` (the shadows lowest); jr
    $: -> bytes, the jr's address."""
    s, rin, out, stack = at
    b = bytearray([0xF3])
    b += bytes([0x01, 0xC0, 0x7F, 0xED, 0x49])                      # ld bc,#7FC0; out (c),c
    b += bytes([0x3E, i, 0xED, 0x47])                               # ld a,n; ld i,a
    b += bytes([0x31, rin & 0xFF, rin >> 8])                        # ld sp,rin
    b += bytes([0xF1, 0xC1, 0xD1, 0xE1, 0xD9, 0x08])               # pop af bc de hl; exx; ex af,af'
    b += bytes([0xF1, 0xC1, 0xD1, 0xE1, 0xDD, 0xE1, 0xFD, 0xE1])   # pop af bc de hl ix iy
    b += bytes([0x31, stack & 0xFF, stack >> 8, 0xCD, call & 0xFF, call >> 8, 0xF3])
    b += bytes([0xED, 0x73, (out - OUT_N) & 0xFF, (out - OUT_N) >> 8])   # ld (out-OUT_N),sp
    b += bytes([0x31, out & 0xFF, out >> 8])
    b += bytes([0xFD, 0xE5, 0xDD, 0xE5, 0xE5, 0xD5, 0xC5, 0xF5])   # push iy ix hl de bc af
    b += bytes([0xD9, 0x08, 0xE5, 0xD5, 0xC5, 0xF5])               # exx; ex af,af'; push hl de bc af
    end = s + len(b)
    b += bytes([0x18, 0xFE])
    regs_in = b''.join(regs[r].to_bytes(2, 'little') for r in REGS)
    assert len(b) <= CHAIN_AT, 'the stub runs into the chain\'s place'
    assert rin + len(regs_in) <= out - OUT_N, 'the registers in run into those out'
    return bytes(b), end, regs_in


def regs_out(raw):
    """The pushed registers (the shadows' af lowest), the stack pointer
    after."""
    v = [raw[k] | raw[k + 1] << 8 for k in range(0, OUT_N, 2)]
    return dict(zip(REGS, v[1:])), v[0]


# the gate array put back before a case (Game.gate_back): a fix-up in #8000-#BFFF, base bank 2 in every RAM
# configuration but C2's (bank 6) and no ROM's in any: di; the mode and ROMs (core.asm GA_MODE #8C: mode 0, both
# ROMs off); RAM C0; jr $.  PROBES: where a ROM on would show (the lower's #0000-#3FFF, the upper's #C000-#FFFF)
GATE_FIX = 0x8000
GATE_CODE = bytes([0xF3, 0x01, 0x8C, 0x7F, 0xED, 0x49, 0x01, 0xC0, 0x7F, 0xED, 0x49, 0x18, 0xFE])
GATE_PROBES = (0x0000, 0x0038, 0x0100, 0x1000, 0x2000, 0x3000, 0x3FF0,
               0xC000, 0xC006, 0xD000, 0xE000, 0xF000, 0xFFF0)


class Game:
    """The native: the game booted (flow_test.py's Flow), its base RAM kept
    and put back whole before each case, its extra banks kept (checked
    after each, put back if a case changed them), the gate array's RAM
    configuration and ROMs put back if a case left them otherwise
    (gate_back)."""

    def __init__(self, dsk, sym_path, ref=False):
        self.dsk, self.sym_path = dsk, sym_path
        f = Flow(dsk, sym_path)
        self.c, self.sym = f.c, dict(f.sym)
        for line in open(os.path.join(os.path.dirname(sym_path), 'sound.sym')):    # (the sound's state in
            name, at = line.split()[:2]                                             # C6: sets_c6's 'irq')
            if name in ('SND_SLOTS', 'SND_END'):
                self.sym[name.lower()] = int(at[1:], 16)
        self.map = Map(os.path.join(os.path.dirname(sym_path), 'course_map.json'), self.sym)
        self.sites = [] if ref else [i.addr for i in logic_cover.instructions(os.path.dirname(sym_path))
                                     if re.match(r'ld\s+a,r\b', i.text)]     # (a reference's: its build's
                                                                                # listings not with it)
        self.base = bytearray(self.c.read_ram(0, 0x10000))
        # the sprite writer's rows' first x and shown (the immediates of its loops' ld bc) as a
        # 1-column sprite at x #40 leaves them, not the boot's 0: one left unstored (a mutant) draws
        # that sprite's columns, a wrong sprite, not 64K by ldi
        for k in ROW_IMMEDIATES:
            a = self.sym[k] + 1
            self.base[a:a + 2] = bytes([1, 0x40])
        self.banks = [self.c.extra_bank(k) for k in range(4)]
        self.gate_fixes = 0
        self.sat = self.sym['v_sat']
        for v in (0, 0x5A, 0x80, 0xFF):     # (the R cpcdbg sets: ld a,r; ret, in the stub's area)
            got = self.run(CPC_AT[0] + 0x80, bytes(0x2000), dict.fromkeys(REGS, 0), v, None,
                           code=b'\xED\x5F\xC9')[1]['af'] >> 8
            if got != v:
                raise SystemExit(f'logic_diff.py: ld a,r read {got:02X}, not the case\'s {v:02X} (cpcdbg\'s fixed_r)')

    def reboot(self):
        """A machine of its own again, booted as the first (Flow's): after a
        disc row's case that never ended (a mutant's read of a block at
        random), the floppy controller left mid-command, which a seek can't
        undo; the base RAM and the banks this Game's as they were."""
        self.c = Flow(self.dsk, self.sym_path).c

    def home(self):
        """The disc's head back on the base's track (disc_track's: a seek
        from the stub, disc_seek), the controller idle: a case's reads leave
        it elsewhere, and the harness can't put the controller back."""
        code = bytes([0x16, self.base[self.sym['disc_track']], 0xCD]) + self.sym['disc_seek'].to_bytes(2, 'little')
        self.run(CPC_AT[0] + 0x80, bytes(0x2000), dict.fromkeys(REGS, 0), FIXED_R, None, code=code + b'\xC9')

    def places(self, staged):
        out = [(lo, at, hi - lo) for lo, hi, at in PAGES + FLOW_PAGES if not (staged and lo == RANK[0])]
        return out + [(SAT[0], self.sat, SAT[1] - SAT[0])]

    def pointers(self, ram, to_native):
        """Out of a race (no stage): the pointers that are the pages' own
        (the sprite table's ends, the scroll table's page), translated."""
        out = bytearray(ram)
        for a in PTR_PAGE + PTR_SAT:
            p = word(ram, a)
            if a in PTR_SAT:
                p = (p - 0xC600 + self.sat if to_native else p - self.sat + 0xC600) & 0xFFFF
            else:
                p = page_ptr(p, to_native)
            out[a], out[a + 1] = p & 0xFF, p >> 8
        return out

    def unchecked(self, staged, allow):
        """The base RAM's places not checked for stray writes: the pages'
        (compared), the stub's area, the routine's allow-list."""
        out = [(at, n) for _, at, n in self.places(staged)] + [(CPC_AT[0], CPC_AT[3] - CPC_AT[0])]
        return out + [(self.at(name), n) for name, n in allow]

    def at(self, name):
        """A place by its symbol (+ an offset: 'lu_row+1'), or as it is."""
        if not isinstance(name, str):
            return name
        base, _, k = name.partition('+')
        return self.sym[base] + int(k or 0)

    def gate_back(self):
        """Before a case: the gate array as the game has it (RAM C0, base 1
        paged; both ROMs off), where the case before left it otherwise (its
        code astray: a mutant's), seen by the RAM configuration and the CPU's
        view of the ROMs' places against the base RAM.  Else the stub (at
        CPC_AT, #C000-#FFFF: bank 7 under C1-C3, the upper ROM's place) is
        not what runs, and every case after fails (a mutant of ob_loop+2's,
        on goal RRRR's handshake 25694, left C2).  The fix-up in
        #8000-#BFFF (GATE_FIX: base bank 2, or C2's bank 6), both put back
        after it."""
        c = self.c
        if not c.ram_config() and all(c.peek(a) == c.read_ram(a, 1)[0] for a in GATE_PROBES):
            return
        self.gate_fixes += 1
        b2 = c.read_ram(GATE_FIX, len(GATE_CODE))
        b6 = c.extra_bank(2)
        c.write_ram(GATE_FIX, GATE_CODE)
        c.write_extra_bank(2, GATE_CODE + b6[len(GATE_CODE):])
        c.set_pc(GATE_FIX)
        ok = c.run_until(GATE_FIX + len(GATE_CODE) - 2, 1000)
        c.write_ram(GATE_FIX, b2)
        c.write_extra_bank(2, b6)
        if not ok or c.ram_config() or any(c.peek(a) != c.read_ram(a, 1)[0] for a in GATE_PROBES):
            raise RuntimeError(f'the gate array not put back (RAM C{c.ram_config()}, pc &{c.regs()["pc"]:04X})')

    def run(self, call, ram, regs, i, stage, allow=(), code=b'', us=1_000_000, sets=False, scrub=()):
        c = self.c
        self.set = None
        self.gate_back()
        c.write_ram(0, bytes(self.base))
        ram64 = bytearray(0x10000)
        ram64[0xC000:0xE000] = ram
        if stage is not None:
            m = self.map
            c.write_ram(m.area, m.blocks[stage])
            p = word(ram64, 0xC1B5)
            if DEPTH_SYNTH <= p < DEPTH_SYNTH + 0x100:     # (a case's own table, in the stub's area)
                c.write_ram(self.sym['depth_buf'], bytes(ram64[p:p + 96]))
            else:
                c.write_ram(self.sym['depth_buf'], m.depth[p - m.depth_at:p - m.depth_at + 96])
            ram64 = translate(ram64, m, True, stage)
        else:
            ram64 = self.pointers(ram64, True)
        for lo, at, n in self.places(stage is not None):
            c.write_ram(at, bytes(ram64[lo:lo + n]))
        for at, data, *old in scrub:    # (a third: the bytes there before, checked)
            assert not old or bytes(self.base[self.at(at):self.at(at) + len(old[0])]) == old[0], at
            c.write_ram(self.at(at), data)
        if code:
            c.write_ram(call, code)
        code, end, rin = stub(CPC_AT, call, regs, i ^ I_APART)
        c.write_ram(CPC_AT[0], code)
        c.write_ram(CPC_AT[1], rin)
        c.fixed_r(True, r=i)
        before = bytearray(c.read_ram(0, 0x10000))
        c.set_pc(CPC_AT[0])
        if not c.run_until(end, us):
            for k in range(4):
                c.write_extra_bank(k, self.banks[k])
            raise RuntimeError(f'the native\'s &{call:04X} never returned (pc &{c.regs()["pc"]:04X})')
        whole = bytearray(c.read_ram(0, 0x10000))
        for at, n in self.unchecked(stage is not None, allow):
            before[at:at + n] = whole[at:at + n]
        extra = [] if before == whole else \
            [f'&{a:04X} changed {before[a]:02X}/{whole[a]:02X} (no place compared)' for a in range(0x10000)
             if before[a] != whole[a]]
        for k in range(4):
            bank = c.extra_bank(k)
            if bank != self.banks[k]:
                if sets and k == 2:     # (C6: gfx.asm's; the set asked by str_next, gfx_set's: past
                    at = self.sym['str_next'] - 0x4000      # its set's first entry)
                    p = word(bank, at)
                    if p != word(self.banks[2], at):
                        self.set = next((n for n in range(31) if self.sym[f'gfx_sets_{n}'] + 2 == p), -1)
                    extra += [f'C6 &{a:04X} changed {self.banks[2][a - 0x4000]:02X}/{bank[a - 0x4000]:02X} '
                              f'(not the set request\'s)' for a in c6_stray(self.banks[2], bank, sets_c6(self.sym, sets))]
                else:
                    extra.append(f'the extra bank C{4 + k} changed')
                c.write_extra_bank(k, self.banks[k])
        if c.ram_config():
            extra.append(f'the RAM configuration C{c.ram_config()} at the end (base 1\'s: C0)')
        after = bytearray(0x10000)
        for lo, at, n in self.places(stage is not None):
            after[lo:lo + n] = c.read_ram(at, n)
        after = translate(after, self.map, False, stage) if stage is not None else self.pointers(after, False)
        r, sp = regs_out(c.read_ram(CPC_AT[2] - OUT_N, OUT_N))
        return after, r, sp - CPC_AT[3], extra


SPR_IMAGE = 0x5000                      # (sprites.asm's: the sprites' image in C6, every other row of
                                        # the sprite image's tiles from VRAM $2000)


def sets_c6(sym, kind=True):
    """C6's places a set's request writes (gfx_set, tile_script's): the
    goal's set's (#14: resident in C4, unpacked at once) rows of the image,
    VRAM $2FC0-$353F, up to gfx.asm's code; the queue's state, str_next,
    str_entry, str_left, s_ptr (s_n after them: its parts not in the image,
    none of a set's).  kind 'any' (gs_step's: the stages' sets, the shape
    list's): any row of the image, s_n too (a set with parts from the disc).
    (from, to) CPU addresses, C6 at &4000.  kind 'irq' (a routine that
    turns the interrupts on: stage_lists while the disc's read goes
    on): none of a set's, the sound's state its tick writes (SND_SLOTS to
    SND_END, sound.sym's); 'any_irq' both 'any''s and it."""
    snd = ((sym['snd_slots'], sym['snd_end']),) if 'irq' in str(kind) else ()
    if kind == 'irq':
        return snd
    if kind in ('any', 'any_irq'):
        return ((SPR_IMAGE, sym['gfx_start']), (sym['str_next'], sym['s_n'] + 1)) + snd
    return ((SPR_IMAGE + (0x2FC0 - 0x2000) // 2, sym['gfx_start']), (sym['str_next'], sym['s_n']))


def c6_stray(before, after, ok):
    """C6's bytes changed outside the places ok (CPU addresses), slice by
    slice: the first 8."""
    cut = [0x4000] + [x for lo, hi in sorted(ok) for x in (lo, hi)] + [0x8000]
    out = []
    for lo, hi in zip(cut[::2], cut[1::2]):
        if before[lo - 0x4000:hi - 0x4000] != after[lo - 0x4000:hi - 0x4000]:
            out += [a for a in range(lo, hi) if before[a - 0x4000] != after[a - 0x4000]]
    return out[:8]


# the cases made from what a build has: the flows' images the reference's
# recordings (REC: ref_record.py's, each flow_<F>.flow, the reference
# replayed from its own scripts, its RAM at the logic's addresses), the
# tables the set's image (NB/set.img: the same bytes at every place the
# plans read), the physics' and the traffic's numbers the set's
# texts (SET_DIR: physics.py's and traffic.py's of_set)
REC = None
SET_DIR = None


def rom_image():
    """The tables the plans read: the set's image (setimage.py's: the
    same bytes at every place the plans read)."""
    return open(os.path.join(NB, 'set.img'), 'rb').read()


def snapshots(path, want):
    """[(handshake, RAM)] of the reference's recording of a flow (REC's,
    flow_<F>.flow: ref_record.py's, each RAM XOR'ed with the one before)
    at the handshakes for which
    want(ram) is true."""
    path = os.path.join(REC, os.path.basename(path))
    data = open(path, 'rb').read()
    nl = data.index(b'\n')
    head = json.loads(data[:nl])
    raw = zlib.decompress(data[nl + 1:])
    prev, out = 0, []
    for h in range(head['handshakes']):
        prev ^= int.from_bytes(raw[h * 0x2004 + 4:(h + 1) * 0x2004], 'little')
        ram = prev.to_bytes(0x2000, 'little')
        if want(ram):
            out.append((h, ram))
    return out


# --- the routines and their cases ----------------------------------------------
# a case: (what, RAM image $C000-$DFFF, registers, I: what ld a,r reads,
# the stage whose lists are in: None, or 'auto': the image's)
FIXED_R = 2                             # (what ld a,r reads in the flows: R cleared at its
                                        # ED's fetch, two refreshes on)
EDGES16 = (0, 1, 2, 0x7F, 0x80, 0xFF, 0x100, 0x1234, 0x7FFF, 0x8000, 0x8001, 0xFFFE, 0xFFFF)
EDGES8 = (0, 1, 2, 0x7F, 0x80, 0x81, 0xFE, 0xFF)
CAR, TRAFFIC, TRAFFIC2 = 0xC320, 0xC360, 0xC380   # (the player car's slot, the traffic's two)


def regs(rng, **kw):
    """The registers: kw's (the routine's inputs), every other (and F) at
    random."""
    r = {x: rng.randrange(0x10000) for x in REGS}
    r.update(kw)
    return r


def poke(ram, a, data):
    ram = bytearray(ram)
    ram[a - 0xC000:a - 0xC000 + len(data)] = data
    return bytes(ram)


def pairs(edges_x, edges_y, n, rng, ram, make):
    """Every pair of edges, then n random pairs: make(x, y, rng) ->
    registers."""
    out = [(f'{x:04X} {y:04X}', ram, make(x, y, rng), FIXED_R, None) for x in edges_x for y in edges_y]
    return out + [('random', ram, make(rng.randrange(0x10000), rng.randrange(0x10000), rng), FIXED_R, None)
                  for _ in range(n)]


def swept(seeds, step, ram, make, rng):
    """v_random's seeds (the LFSR's), each with R from 0 by step."""
    return [(f'v_random {v:04X}, R {i:02X}', poke(ram, 0xC10C, v.to_bytes(2, 'little')), make(rng), i, None)
            for v in seeds for i in range(0, 256, step)]


LFSR_PERIOD = 63_457                    # (from #733C, the reseed: every state but 2,079)


def c_lfsr(ram, rng, q, snaps):
    """Seeds by every R (quick: 10 by every 17th); not quick, every state
    once (R at random) and the whole period from the reseed by every R
    (a chain: 63,457 calls, a hash of each A and HL); quick, the period by
    R 2."""
    seeds = (0, 1, 0x733C, 0x8000, 0xFFFF, 0x4000) + tuple(rng.randrange(0x10000) for _ in range(4 if q else 30))
    out = swept(seeds, 17 if q else 1, ram, regs, rng)
    if not q:
        out += [(f'v_random {v:04X}', poke(ram, 0xC10C, v.to_bytes(2, 'little')), regs(rng), rng.randrange(256), None)
                for v in range(0x10000)]
    seed = poke(ram, 0xC10C, (0x733C).to_bytes(2, 'little'))
    return out + [(f'the period, R {i:02X}', seed, regs(rng), i, None, LFSR_PERIOD)
                  for i in ((FIXED_R,) if q else range(256))]


def c_mul8(ram, rng, q, snaps):
    """Every H and E (quick: the edges' pairs and 200 at random), L and D
    at random."""
    def make(x, y, rng):
        return regs(rng, hl=(x & 0xFF) << 8 | rng.randrange(256), de=rng.randrange(256) << 8 | y & 0xFF)
    if q:
        return pairs(EDGES8, EDGES8, 200, rng, ram, make)
    return [(f'{h:02X} x {e:02X}', ram, make(h, e, rng), FIXED_R, None) for h in range(256) for e in range(256)]


def c_mul16(ram, rng, q, snaps):
    return pairs(EDGES16, EDGES16, 200 if q else 3000, rng, ram, lambda x, y, rng: regs(rng, de=x, bc=y))


def c_div8(ram, rng, q, snaps):
    return pairs(EDGES16, EDGES8, 200 if q else 3000, rng, ram,
                 lambda x, y, rng: regs(rng, hl=x, de=rng.randrange(256) << 8 | y & 0xFF))


def c_div16(ram, rng, q, snaps):
    out = pairs(EDGES16, EDGES16, 300 if q else 4000, rng, ram, lambda x, y, rng: regs(rng, hl=x, de=y))
    for _ in range(300 if q else 4000):         # (the native's fast path: HL < DE < #8000)
        d = rng.randrange(1, 0x8000)
        out.append(('HL < DE', ram, regs(rng, hl=rng.randrange(d), de=d), FIXED_R, None))
    return out


def c_sdiv(ram, rng, q, snaps):
    """HL:A:C / DE: A (the dividend's third byte) and C at random."""
    return pairs(EDGES16, EDGES16, 200 if q else 3000, rng, ram, lambda x, y, rng: regs(rng, hl=x, de=y))


def c_score(ram, rng, q, snaps):
    """Every step of the table (A), scores at random, carries through
    99s, the score not counted (v_hud_off)."""
    def bcd():
        return rng.randrange(10) << 4 | rng.randrange(10)
    out = []
    for a in range(0, 0x5D, 3 if q else 1):
        for k in range(3 if q else 6):
            score = bytes([bcd(), 0x99 if k == 1 else bcd(), 0x99 if k == 1 else bcd(), bcd()])
            r = poke(poke(ram, 0xDE21, score), 0xDE2B, bytes([k == 2]))
            out.append((f'a {a:02X}, score {score.hex()}', r, regs(rng, af=a << 8 | rng.randrange(256)),
                        FIXED_R, None))
    return out


def c_clock(ram, rng, q, snaps):
    """clock_tick: the second's frames (v_second_frames) at its edges, the time left
    (v_time: every byte; quick, BCD's edges), the clock stopped (v_goal),
    slot 0 free or not (v_slots), the stage's frames (v_lap_time) at random or
    their low byte's carry's edges."""
    lefts = range(256) if not q else (0, 1, 2, 9, 0x10, 0x0A, 0x99, 0xFF)
    out = []
    for stop in (0, 1):
        for frame in (0, 1, 0x3B, 0x7F, 0x80, 0xFF):
            for left in lefts:
                for slot in (0, 0x10):
                    stage = rng.choice((0x00FF, 0x12FF, 0xFFFF, rng.randrange(0x10000)))
                    r = poke(ram, 0xDE01, bytes([left, frame]) + stage.to_bytes(2, 'little'))
                    r = poke(poke(r, 0xC242, bytes([stop])), 0xC300, bytes([slot]))
                    out.append((f'v_goal {stop}, v_time {left:02X}, v_second_frames {frame:02X}, v_slots {slot:02X}', r,
                                regs(rng), FIXED_R, None))
    return out


def c_lap(ram, rng, q, snaps):
    """lap_time: the stage's frames (v_last_lap_time: every value, R at random; quick,
    edges and 300 at random), and a few by every R (its hundredths' bit)."""
    edges = (0, 1, 5, 6, 59, 60, 599, 600, 3599, 3600, 3601, 35999, 36000, 0x7FFF, 0xFFFF)
    frames = range(0x10000) if not q else edges + tuple(rng.randrange(0x10000) for _ in range(300))
    out = [(f'v_last_lap_time {v:04X}', poke(ram, 0xDE05, v.to_bytes(2, 'little')), regs(rng), rng.randrange(256), None)
           for v in frames]
    for v in edges[:6]:
        out += [(f'v_last_lap_time {v:04X}, R {i:02X}', poke(ram, 0xDE05, v.to_bytes(2, 'little')), regs(rng), i, None)
                for i in range(0, 256, 17 if q else 1)]
    return out


def c_bonus(ram, rng, q, snaps):
    """bonus_step: its states (v_bonus 0-3 and past), the race loop's job or not
    (v_frame_job), the pause (v_bonus_pause); counting: every time left (v_bonus_seconds: every
    byte; quick, BCD's edges) by the tenths (v_bonus_tenths 0-10 and past), the
    score counted or not (v_hud_off)."""
    out = []
    for st in (0, 1, 3, 4, 0x80, 0xFF):
        for job in (0x12, 0x0C):
            for wait in (0, 1, 0x1E, 0xFF):
                r = poke(poke(poke(ram, 0xC24E, bytes([st])), 0xC108, bytes([job])), 0xC245, bytes([wait]))
                out.append((f'v_bonus {st:02X}, v_frame_job {job:02X}, v_bonus_pause {wait:02X}', r, regs(rng), FIXED_R, None))
    for wait in (1, 0x1E, 0xFF):
        r = poke(poke(ram, 0xC24E, bytes([2])), 0xC245, bytes([wait]))
        out.append((f'v_bonus 02, v_bonus_pause {wait:02X}', r, regs(rng), FIXED_R, None))
    secs = range(256) if not q else (0, 1, 2, 9, 0x10, 0x0A, 0x99, 0xFF)
    for sec in secs:
        for tenth in (0, 1, 2, 9, 10, 0x80, 0xFF) if not q else (0, 1, 2, 10, 0x80):
            for counted in (0, 1):
                score = bytes(rng.randrange(10) << 4 | rng.randrange(10) for _ in range(4))
                r = poke(ram, 0xC243, bytes([sec, tenth, 0]))
                r = poke(poke(r, 0xC24E, bytes([2])), 0xDE2B, bytes([counted]))
                r = poke(r, 0xDE21, score)
                out.append((f'v_bonus_seconds {sec:02X}, v_bonus_tenths {tenth:02X}, v_hud_off {counted}', r, regs(rng), FIXED_R, None))
    return out


def c_lap_shown(ram, rng, q, snaps):
    """lap_shown: A (v_lap_shown's) at its edges, the sign's request
    (v_sign_frame) the lap's or not, the car crashing (v_bend) or not, from the
    demo race."""
    out = []
    for h, r in driving(snaps, True, CAR, 0x02)[:2 if q else 12]:
        for left in (1, 2, 0x40, 0x80, 0xFF):
            for sign in (0x48, 0x47, 0):
                for crash in (0, 1):
                    r2 = poke(poke(poke(r, 0xDE1F, bytes([left])), 0xC204, bytes([sign])), 0xC1E1, bytes([crash]))
                    out.append((f'handshake {h}, A {left:02X}, v_sign_frame {sign:02X}, v_bend {crash}', r2,
                                regs(rng, af=left << 8 | rng.randrange(256)), FIXED_R, 'auto'))
    return out


def bcd_digits(d):
    """Eight digits (high first) -> 4 BCD bytes."""
    return bytes(d[k] << 4 | d[k + 1] for k in range(0, 8, 2))


def c_digits(ram, rng, q, snaps):
    """rk_digits: a score's digits (HL its 4 BCD bytes, the score's v_score or
    an entry's v_hiscores + 32 k; DE their 8 bytes, v_score_digits or the entry's + 5):
    zeros down to each digit, the first byte's high digit (never shown) set
    or not, every digit 9, non-BCD nibbles, random BCD."""
    scores = [bytes(4), bytes([0, 0, 0, 0x10]), bytes([0x99] * 4), bytes([0xF0, 0, 0, 0]), bytes([0xFA, 0xBC, 0xDE, 0xF1])]
    for k in range(8):
        for top in (0, 7):
            scores.append(bcd_digits([top] + [0] * k + [rng.randrange(1, 10)]
                                     + [rng.randrange(10) for _ in range(6 - k)]) if k < 7 else
                          bcd_digits([top] + [0] * 7))
    scores += [bcd_digits([rng.randrange(10) for _ in range(8)]) for _ in range(60 if q else 2000)]
    out = []
    for n, sc in enumerate(scores):
        k = rng.randrange(7)
        hl, de = (0xDE21, 0xC23A) if n % 2 else (0xDF00 + 32 * k, 0xDF05 + 32 * k)
        out.append((f'HL {hl:04X} {sc.hex()}, DE {de:04X}', poke(ram, hl, sc), regs(rng, hl=hl, de=de), FIXED_R,
                    None))
    return out


def c_put(ram, rng, q, snaps):
    """rk_put: B tiles (1-27: YOUR SCORE's 10, the digits' 8, an entry's
    27, any) from HL (an entry's tiles, v_hiscores_digits + 32 k) into the ranking's
    image at DE (its rows, v_rank_rows + 128 k; v_rank_your_score, v_rank_your_digits), zeros among them
    (none, some, all)."""
    out = []
    for n in range(80 if q else 2000):
        b = (10, 8, 27, 1)[n % 4] if n % 8 < 4 else rng.randrange(1, 28)
        zeros = (0, 0.3, 1)[n % 3]
        tiles = bytes(0 if rng.random() < zeros else rng.randrange(1, 256) for _ in range(b))
        k = rng.randrange(6 if b == 27 else 7)      # (HL given back in the page: the last's 27 end it)
        hl, de = 0xDF05 + 32 * k, (0xD586 + 0x80 * k, 0xD94C, 0xD962)[n % 3]
        out.append((f'B {b}, HL {hl:04X} {tiles.hex()}, DE {de:04X}', poke(ram, hl, tiles),
                    regs(rng, hl=hl, de=de, bc=b << 8 | rng.randrange(256)), FIXED_R, None))
    return out


def c_time(ram, rng, q, snaps):
    """rk_time: the goal's frames (v_total_time: every value; quick, edges and 300
    at random) into an entry's time (IX v_hiscores_time + 32 k), R at random; the
    edges by every R (quick, every 17th)."""
    edges = (0, 1, 5, 6, 11, 59, 60, 359, 360, 3599, 3600, 3601, 35999, 36000, 0x7FFF, 0xFFFF)
    frames = range(0x10000) if not q else edges + tuple(rng.randrange(0x10000) for _ in range(300))
    out = [(f'v_total_time {v:04X}', poke(ram, 0xDE07, v.to_bytes(2, 'little')), regs(rng, ix=0xDF19 + 32 * rng.randrange(7)),
            rng.randrange(256), None) for v in frames]
    for v in edges[:8]:
        out += [(f'v_total_time {v:04X}, R {i:02X}', poke(ram, 0xDE07, v.to_bytes(2, 'little')), regs(rng, ix=0xDF19), i,
                 None) for i in range(0, 256, 17 if q else 1)]
    return out


def c_traffic_new(slot):
    """tc3_start, tc4_start (ours: traffic.asm): the traffic's car made in slot 3
    or 4 (its lane, speed, model: math_random three times), a few seeds by every
    R (quick: every 15th); the slot's other bytes, the models' flags and
    words ($C206-$C20B: the models' numbers) as they were at random."""
    def cases(ram, rng, q, snaps):
        seeds = (0, 0x733C) + tuple(rng.randrange(0x10000) for _ in range(1 if q else 6))
        out = []
        for v in seeds:
            for i in range(0, 256, 15 if q else 1):
                r = poke(ram, 0xC10C, v.to_bytes(2, 'little'))
                r = poke(r, slot, bytes([0x0F if slot == TRAFFIC else 0x11]) + bytes(rng.randrange(256) for _ in range(31)))
                r = poke(r, 0xC206, bytes(rng.randrange(256) for _ in range(6)))
                out.append((f'v_random {v:04X}, R {i:02X}', r, regs(rng, iy=slot), i, None))
        return out
    return cases


def driving(snaps, q, slot, kind):
    snaps = [x for x in snaps if x[1][slot - 0xC000] & 0x7F == kind]
    return snaps[::max(1, len(snaps) // (12 if q else 120))]


def c_traffic(slot, kind):
    """tc3_step, tc4_step (ours): the traffic's car driving (type $10 in slot 3,
    $12 in slot 4), from the demo race where it drives (quick: 12 of its
    handshakes, else 120) as it is; with the start's flags on (v_objects_still), the
    car's pictures at the flag's edge (v_car_frame #09, #0A, #0B, #FF); and its
    depth (+10, +11: the horizon, under 1, the touch's #18, the car's #30)
    by its speed (+29) and the car's (v_speed: 0, its own and one or four
    off it, the top's, past #C00): at the horizon pulling away, from a
    depth to negative, passed (the points), the touch from #18."""
    def cases(ram, rng, q, snaps):
        out = []
        drv = driving(snaps, q, slot, kind)
        for h, r in drv:
            out.append((f'handshake {h}', r, regs(rng, iy=slot), FIXED_R, 'auto'))
        for h, r in drv[:3 if q else 12]:
            out.append((f'handshake {h}, v_objects_still 1', poke(r, 0xC251, b'\x01'), regs(rng, iy=slot), FIXED_R, 'auto'))
            for pic in (0x09, 0x0A, 0x0B, 0xFF):
                out.append((f'handshake {h}, v_car_frame {pic:02X}', poke(r, 0xC321, bytes([pic])), regs(rng, iy=slot),
                            FIXED_R, 'auto'))
        dep = json.load(open(os.path.join(NB, 'course_map.json')))['depth']
        depths = ((0, 0), (0, 0xFF), (0, 0x10), (1, 0), (0x17, 0xFF), (0x17, 0xF0), (0x18, 0), (0x2F, 0xFF),
                  (0x2F, 0), (0x2E, 0xF0), (0x10, 0x80))
        for h, r in drv[:2 if q else 8]:
            for d in depths:
                own = rng.choice((0xA8, 0xE7, rng.randrange(0xA8, 0xE8)))
                speeds = (own, 0, own - 1, own + 1, own - 4, own + 4, 0x125, 0xC70, 0xE000, 0xFFFF,
                          rng.randrange(0x130))
                for v in speeds if not q else (own, own + 1, rng.choice(speeds[4:])):
                    r2 = poke(poke(r, slot + 10, bytes(d)), slot + 29, bytes([own]))
                    r2 = poke(r2, 0xC14A, v.to_bytes(2, 'little'))
                    r2 = poke(r2, 0xC321, bytes([rng.choice((r2[0x321], 0x0A))]))
                    r2 = poke(r2, 0xDE2B, bytes([rng.choice((0, 0, r2[0x1E2B]))]))  # (the points counted)
                    if rng.randrange(2):        # (the touch aimed: the place by the car's)
                        b = bytes.fromhex(dep[1])[word(r2, 0x1B5) - dep[0] + 0x5F]
                        place = word(r2, 0x322) - rng.choice((-0x10, 0x10))
                        mid = touch_mid(b, word(r2, slot + 6 - 0xC000))
                        r2 = poke(r2, 0xCB7C, ((place - 0x80 + mid) & 0xFFFF).to_bytes(2, 'little'))
                    out.append((f'handshake {h}, +10 {d[0]:02X}{d[1]:02X}, +29 {own:02X}, v_speed {v:04X}', r2,
                                regs(rng, iy=slot), FIXED_R, 'auto'))
        # past the horizon from a depth (its new depth negative: gone, no points), the points counted (so
        # that tc_off's sign is caught whatever the draw)
        for d in ((1, 0), (2, 0)):
            for v in (0, 0x20):
                r2 = poke(poke(drv[0][1], slot + 10, bytes(d)), slot + 29, b'\xA8')
                r2 = poke(poke(r2, 0xC14A, v.to_bytes(2, 'little')), 0xDE2B, b'\x00')
                out.append((f'past the horizon: +10 {d[0]:02X}{d[1]:02X}, +29 A8, v_speed {v:04X}, the points counted',
                            r2, regs(rng, iy=slot), FIXED_R, 'auto'))
        # the touch from #18: its new depth's high byte #18 exactly (+10 1800, its speed the car's or one under),
        # the touch aimed either side so that it pushes the car's x (so that tc3_on's cp #18 is caught
        # whatever the draw: the one catching case of a draw, handshake 416's, made fixed)
        h, r = drv[1 if len(drv) > 1 else 0]
        b = bytes.fromhex(dep[1])[word(r, 0x1B5) - dep[0] + 0x5F]
        mid = touch_mid(b, word(r, slot + 6 - 0xC000))
        for v in (0xA8, 0xA9):
            for side in (0x10, -0x10):
                r2 = poke(poke(r, slot + 10, b'\x18\x00'), slot + 29, b'\xA8')
                r2 = poke(poke(r2, 0xC14A, v.to_bytes(2, 'little')), 0xDE2B, b'\x00')
                place = word(r2, 0x322) - side
                r2 = poke(r2, 0xCB7C, ((place - 0x80 + mid) & 0xFFFF).to_bytes(2, 'little'))
                out.append((f'the touch from #18: handshake {h}, +10 1800, +29 A8, v_speed {v:04X}, aimed '
                            f'{"left" if side > 0 else "right"}', r2, regs(rng, iy=slot), FIXED_R, 'auto'))
        return out
    return cases


def touch_mid(b, x):
    """tc_touch's product's middle bytes (math_mul16_signed: x times the table's byte b,
    signed, less #7F)."""
    m = (b - 256 if b >= 0x80 else b) - 0x7F
    return ((m * (x - 0x10000 if x >= 0x8000 else x)) >> 8) & 0xFFFF


def c_touch(ram, rng, q, snaps):
    """tc_touch (ours): the touch (slot 3), from the demo race: v_depth_table at each
    shape's depth table, and at any 96 bytes of them (its byte #5F each
    value there is: 0, #7E, #7F, #80, the top); x (+6, +7) at the clamps' edges,
    out of the game's (-164 to 164) and at random; the car's x (v_car_screen_x)
    #80 (the game's) or at random; v_scroll_at_car put so that the place is the
    car's less -#25 to #25 at the edges, at random, or off the screen (#100
    and past)."""
    dep = json.load(open(os.path.join(NB, 'course_map.json')))['depth']
    at0, depth = dep[0], bytes.fromhex(dep[1])
    tables = list(range(0, len(depth) - 95, 96))
    anyj = list(range(len(depth) - 95))
    edges = [next(j for j in anyj if depth[j + 0x5F] == v) for v in (0, 0x7E, 0x7F, 0x80, max(depth[j + 0x5F] for j in anyj))
             if any(depth[j + 0x5F] == v for j in anyj)]     # (the sign's and #7F's edges: 0, -#100)
    xs = (0xFF5C, 0xFF5F, 0xFF60, 0xFF61, 0xFF63, 0xFF64, 0xFF65, 0xFFFC, 0xFFFF, 0, 3, 4, 0x5F, 0x60,
          0x9B, 0x9C, 0x9F, 0xA0, 0xA1, 0xA4, 0x100, 0xFEFF, 0x7FFF, 0x8000)
    ds = (-0x25, -0x24, -0x23, -1, 0, 1, 0x22, 0x23, 0x24, 0x25)
    out = []
    snapsel = [x for x in snaps if x[1][0x360] & 0x7F == 0x10]
    snapsel = snapsel[::max(1, len(snapsel) // 2)][:2]
    moves = ([(x, d) for d in (-1, -0x24) for x in (0x9B, 0x9C, 0x9D, 0x9F, 0xA0, 0xFFFC, 0xFF60)]
             + [(x, d) for d in (0, 0x23) for x in (0xFF63, 0xFF64, 0xFF65, 0x60, 3, 4, 0xA0)]
             + [(x, d) for d in (0x24, -0x25, None, 'off') for x in (0, 0x9C, 0xFF64)]
             + [(x, d) for d in (0, -1) for x in (0x4000, 0x7FFF, 0x8000)])   # (quick's: each edge)
    for h, r in snapsel:
        js = tables + rng.sample(anyj, 8 if q else 24)
        for j in edges + (js if not q else rng.sample(js, 2)):
            b = depth[j + 0x5F]
            xds = moves if q else [(x, d) for x in list(xs) + [rng.randrange(0x10000) for _ in range(2)]
                                   for d in list(ds) + [None, 'off']]
            for x, d in xds:
                c = 0x80 if q else rng.choice((0x80, 0x80, 0x80, rng.randrange(0x10000)))
                mid = touch_mid(b, x)
                if d is None:
                    place = rng.randrange(0x10000)
                elif d == 'off':
                    place = rng.choice((0x100, 0xFFFF, 0x8000, rng.randrange(0x100, 0x10000)))
                else:
                    place = c - d
                    if not 0 <= place < 0x100:
                        continue
                r2 = poke(r, 0xC1B5, (at0 + j).to_bytes(2, 'little'))
                r2 = poke(r2, TRAFFIC + 6, x.to_bytes(2, 'little'))
                r2 = poke(r2, 0xC322, c.to_bytes(2, 'little'))
                r2 = poke(r2, 0xCB7C, ((place - 0x80 + mid) & 0xFFFF).to_bytes(2, 'little'))
                out.append((f'handshake {h}, table +{j:X} (byte {b:02X}), x {x:04X}, v_car_screen_x {c:04X}, place '
                            f'{place:04X}', r2, regs(rng, iy=TRAFFIC), FIXED_R, 'auto'))
    return out


def c_collide(ram, rng, q, snaps):
    """col_check (ours): the car's collisions, from the demo race (the car
    driving): slots 3-10 each at random (no type, #1E, the traffic's,
    another, bit 7 set; a picture or none; a depth #27-#30, the edges, or
    any; on the screen or not; x the car's less #1C, #1B, the same, plus
    #1C, #1D, or any), v_off_road 0 or not, the car's x #80 (the game's) or
    its window's edges (#1B-#1D, #E2-#E4, 0, #FF)."""
    out = []
    for h, r in driving(snaps, True, CAR, 0x02)[:3 if q else 12]:
        for _ in range(40 if q else 300):
            r2 = bytearray(r)
            cx = rng.choice((0x80,) * 5 + (0, 0x1B, 0x1C, 0x1D, 0xE2, 0xE3, 0xE4, 0xFF))
            r2[CAR + 2 - 0xC000] = cx
            for k in range(8):
                a = TRAFFIC + 32 * k - 0xC000
                r2[a] = rng.choice((0, 0, 0x1E, 0x1E, 0x10, 0x12, 0x9E, 0x80, rng.randrange(1, 0x80)))
                r2[a + 1] = rng.choice((0, rng.randrange(1, 256), rng.randrange(1, 256)))
                r2[a + 10] = rng.choice((0x27, 0x28, 0x2B, 0x2C, 0x2D, 0x2F, 0x30, rng.randrange(256)))
                r2[a + 3] = rng.choice((0, 0, 0, 1, 0xFF))
                r2[a + 2] = (cx + rng.choice((-0x1C, -0x1B, 0, 0x1C, 0x1D, rng.randrange(256)))) & 0xFF
            r2[0x1EB] = rng.choice((0, 1, 0xFF))
            out.append((f'handshake {h}, the car\'s x {cx:02X}', bytes(r2), regs(rng, iy=CAR), FIXED_R, None))
    # the car's x at its window's edges (#1B, #1C, #E3, #E4: col_k's wrap, its x less #1C under #C8), a car in
    # slot 3 beside it (type #10, a picture, its depth #2C, +3 0; its x the car's, #1B under or #1C over), the
    # other slots empty, v_off_road 0 (so that col_k's cp #C8 is caught whatever the draw)
    h, r = driving(snaps, True, CAR, 0x02)[0]
    for cx in (0x1B, 0x1C, 0xE3, 0xE4):
        for dx in (0, -0x1B, 0x1C):
            r2 = bytearray(r)
            r2[CAR + 2 - 0xC000] = cx
            for k in range(8):
                r2[TRAFFIC + 32 * k - 0xC000] = 0
            a = TRAFFIC - 0xC000
            r2[a], r2[a + 1], r2[a + 2], r2[a + 3], r2[a + 10] = 0x10, 1, (cx + dx) & 0xFF, 0, 0x2C
            r2[0x1EB] = 0
            out.append((f'the window\'s edge: handshake {h}, the car\'s x {cx:02X}, slot 3\'s {(cx + dx) & 0xFF:02X}',
                        bytes(r2), regs(rng, iy=CAR), FIXED_R, None))
    return out


def c_roadside(ram, rng, q, snaps):
    """spawn_roadside (ours): the roadside objects' spawner, from the demo race:
    the distance run (v_distance) at the stage's lists' next entry's (v_object_list)
    less 1, at it, past it, far past, at random; slots 5-10 all taken, or
    the first free each of them (their bytes at random)."""
    rom = rom_image()
    out = []
    drv = driving(snaps, False, CAR, 0x02)
    for h, r in drv[::max(1, len(drv) // (4 if q else 40))]:
        p = word(r, 0x202)
        dist = word(rom, 3 * 0x4000 + p - 0x8000)
        for dd in (-1, 0, 1, 0x100, None) if not q else (-1, 0, None):
            for free in (None, 0, 1, 2, 3, 4, 5) if not q else (None, 0, 5):
                v = rng.randrange(0x10000) if dd is None else (dist + dd) & 0xFFFF
                r2 = poke(r, 0xC1A9, v.to_bytes(2, 'little'))
                for k in range(6):
                    t = 0 if k == free else rng.randrange(1, 256) if free is None or k < free else \
                        rng.choice((0, rng.randrange(1, 256)))
                    r2 = poke(r2, 0xC3A0 + 32 * k, bytes([t]) + bytes(rng.randrange(256) for _ in range(31)))
                out.append((f'handshake {h}, v_distance {v:04X} (the entry\'s {dist:04X}), slot free {free}', r2,
                            regs(rng, iy=TRAFFIC), FIXED_R, 'auto'))
    return out


def c_spawner(ram, rng, q, snaps):
    """spawn_traffic (ours): the traffic's spawner, from the demo race: slots 3 and
    4 with a type or none and their depths (v_slot3_depth, v_slot4_depth) 0 or not, the
    count (v_spawn_wait) out or not, by every R (quick: 0, 1, 2, #FF); and each
    of its tests alone: the car's object (v_car_object 2, 0, 3, #82), the goal
    (v_goal), the car's speed (v_speed 0, 1, #100, #FFFF), the count's edges
    (0, 1, #80, #FF) and start (v_spawn_period)."""
    out = []
    h, r = snaps[len(snaps) // 3]
    base = poke(poke(poke(r, 0xC320, b'\x02'), 0xC242, b'\x00'), 0xC14A, (0x100).to_bytes(2, 'little'))
    for t3 in (0, 0x10):
        for t4 in (0, 0x12):
            for d3 in (0, 0x20):
                for d4 in (0, 0x20):
                    for count in (0, 1) if not q else (0,):
                        for i in range(256) if not q else (0, 1, 2, 0xFF):
                            r2 = poke(poke(base, 0xC360, bytes([t3])), 0xC380, bytes([t4]))
                            r2 = poke(poke(r2, 0xC36A, bytes([d3])), 0xC38A, bytes([d4]))
                            r2 = poke(r2, 0xC219, bytes([count, rng.randrange(256)]))
                            out.append((f'slot 3 {t3:02X} +10 {d3:02X}, slot 4 {t4:02X} +10 {d4:02X}, v_spawn_wait '
                                        f'{count:02X}, R {i:02X}', r2, regs(rng), i, None))
    for obj in (2, 0, 3, 0x82):
        for goal in (0, 1):
            for v in (0, 1, 0x100, 0xFFFF):
                for count in (0, 1, 0x80, 0xFF):
                    r2 = poke(poke(poke(r, 0xC320, bytes([obj])), 0xC242, bytes([goal])), 0xC14A,
                              v.to_bytes(2, 'little'))
                    r2 = poke(r2, 0xC219, bytes([count, rng.randrange(256)]))
                    r2 = poke(poke(r2, 0xC360, bytes([rng.choice((0, 0x10))])), 0xC380, bytes([rng.choice((0, 0x12))]))
                    out.append((f'v_car_object {obj:02X}, v_goal {goal}, v_speed {v:04X}, v_spawn_wait {count:02X}', r2, regs(rng),
                                rng.randrange(256), None))
    return out


def eng_ratios():
    """Bank 9's 32 ratios (engine.asm's en_ratios): the
    set's physics.txt's (rehost.py's physics_data.asm's)."""
    return list(physics_of()['ratios'])


def eng_bases(q):
    """[(where, RAM)] for the engine: the demo's race (the attract flow), the
    time up flow's countdown and race, the goal flow's race and its goal."""
    out = []
    for fl, want, key in (('attract', lambda r: r[0x102] == 5, 'demo'),
                          ('timeup', lambda r: r[0x102] == 9, 'countdown'),
                          ('timeup', lambda r: r[0x102] == 0x0B, 'race'),
                          ('goal', lambda r: r[0x102] == 0x0B and not r[0x242], 'race on'),
                          ('goal', lambda r: r[0x102] == 0x0B and r[0x242], 'goal')):
        got = traced(fl, want, 'engine ' + key)
        out += [(f'{fl} {key} handshake {h}', r) for h, r in got[::max(1, len(got) // (6 if q else 60))]]
    return out


def eng_next(idx, gear):
    """The ratio's place after the gears' step (under way, the gear set the
    gear's, no shift on)."""
    if gear:
        return idx + 1 if idx < 0x1F else idx
    return idx + 1 if idx < 0x10 else max(idx - 4, 0x10) if idx > 0x10 else idx


def eng_steady(r, idx, t, ba, b8=None):
    """r under way with the gears steady from ratio idx (the gear set the
    gear's, no shift, no fade, no crash: v_ratio the ratio the gears' step
    gives, so that the ratio is the same) and the revs ba:b8; -> (r, that
    ratio)."""
    gear = r[0x1C0]
    t2 = t[eng_next(idx, gear)]
    r = poke(r, 0xC1BE, bytes([idx, 0]))
    r = poke(r, 0xC1BC, t2.to_bytes(2, 'little'))
    r = poke(r, 0xC1C1, bytes([1 if gear else 0, 0]))
    r = poke(r, 0xC1C2, b'\x00')
    r = poke(r, 0xC1CB, b'\x00')
    r = poke(r, 0xC1CF, b'\x01')
    r = poke(r, 0xC1D7, b'\x00')
    r = poke(r, 0xC1BA, ba.to_bytes(2, 'little'))
    if b8 is not None:
        r = poke(r, 0xC1B8, b8.to_bytes(2, 'little'))
    return r, t2


def eng_pad(r, held, gear=None):
    """r with the race's controls: the pad held (v_pad), no demo, the HUD on,
    no paddle; the gear (v_gear) so if given; the time left, no bump."""
    r = poke(r, 0xC104, bytes([held]))
    r = poke(r, 0xC107, b'\x00')
    r = poke(r, 0xC248, b'\x00\x00')
    r = poke(r, 0xDE2B, b'\x00')
    r = poke(r, 0xC1DD, b'\x00')
    r = poke(r, 0xDE01, b'\x30')
    if gear is not None:
        r = poke(r, 0xC1C0, bytes([gear]))
    return r


def eng_v(ba, ratio):
    """The speed the revs give (en_revs_speed's, the game's v_revs under v_ratio)."""
    return ((ba * 425 & ~0xF) << 8) // ratio * 9 >> 9


def c_engine(ram, rng, q, snaps):
    """en_step (ours: engine.asm), the engine's step: the demo's race, the
    time up flow's countdown and race, the goal flow's race and goal as
    they are; the controls (v_hud_off, v_demo_drive each on or off by every pad held,
    v_pad 0-#3F; quick its gear's, brake's and pedal's bits), the
    pedal's every case (v_off_road 0-3, #FF by the gear, a bump's push, the
    goal, the time); a crash (v_crash) by the speed's edges; standing (v_under_way
    0) by the crash's wait (v_crash_wait, v_crash_wait_steps) and the state, the revs' high
    word at the torque's edges; the gears (the low's and the high's, set
    or to shift, v_ratio_index at each edge, the squeal's speed and pedal); the
    revs at the change's every path (the same and the pedal's: v_revs so
    that P's high word is the pedal's, one under, one past; a shift's
    steps and its end's edges; a fade's steps from 1, 8, 9; the brake; the
    clamps), the ratio as it was another's or #1000, v_revs to v_ratio less
    1; the start's revs shown (v_start_revs_steps 0-3, #0E, #FF by v_start_revs about the
    revs, the pedal, the gear); the speed at its target's edges (less 3 to
    plus 9, braking or not; v_top_speed under the revs' speed, or past it) and
    the other inputs at random.  Inside what the game keeps: v_revs under
    v_ratio, v_ratio_index 0-#1F, v_ratio_index_hi 0, v_paddle 0 (the paddle out: no native code
    writes it; every case so)."""
    t = eng_ratios()
    out = []
    bases = eng_bases(q)
    for where, r in bases:
        out.append((where, r, regs(rng), FIXED_R, None))
    race = [r for w, r in bases if 'race' in w and r[0x1CF] and not r[0x1D7]]
    base = race[len(race) // 2]

    def add(what, r):
        out.append((what, r, regs(rng), FIXED_R, None))
    # the controls
    for hud in (0, 1):
        for demo in (0, 1):
            for held in range(0x40) if not q else (0, 1, 2, 3, 0x10, 0x20, 0x30, 0x3F):
                r2 = poke(base, 0xC104, bytes([held | rng.randrange(4) << 6]))
                r2 = poke(r2, 0xDE2B, bytes([hud]))
                r2 = poke(r2, 0xC248, bytes([demo * rng.randrange(1, 256), rng.randrange(256)]))
                r2 = poke(r2, 0xC24A, bytes([rng.choice((0, 1, 0xFF))]))
                r2 = poke(r2, 0xC1C0, bytes([rng.choice((0, 1))]))
                r2 = poke(r2, 0xC14A, rng.choice((0x9F, 0xA0, rng.randrange(0x130))).to_bytes(2, 'little'))
                add(f'v_hud_off {hud}, v_demo_drive {demo}, v_pad {held:02X}', r2)
    # the pedal's
    for eb in (0, 1, 2, 3, 0xFF):
        for gear in (0, 1):
            for bump in (0, 1):
                for goal in (0, 1):
                    for time in (0, 1):
                        for demo in (0, 1):
                            r2 = eng_pad(base, 0x20, gear)
                            r2 = poke(r2, 0xC1EB, bytes([eb]))
                            r2 = poke(r2, 0xC1DD, bytes([bump * rng.choice((1, 0x14))]))
                            r2 = poke(r2, 0xC242, bytes([goal]))
                            r2 = poke(r2, 0xDE01, bytes([time * rng.choice((1, 0x59))]))
                            r2 = poke(r2, 0xC248, bytes([demo, 0]))
                            add(f'the pedal: v_off_road {eb:02X}, gear {gear}, v_bump_steps {bump}, v_goal {goal}, v_time {time}, '
                                f'v_demo_drive {demo}', r2)
    # a crash
    for v in EDGES16 + (0x1F, 0x20, 0x21, 0x125, 0x7F00) + tuple(rng.randrange(0x10000) for _ in range(4 if q else 20)):
        r2 = poke(poke(base, 0xC1D7, b'\xFF'), 0xC14A, v.to_bytes(2, 'little'))
        r2 = poke(r2, 0xC1B8, bytes(rng.randrange(256) for _ in range(6)))     # (the revs, v_ratio at random)
        r2 = poke(r2, 0xC1C0, bytes([rng.randrange(256), rng.randrange(256)]))
        r2 = poke(r2, 0xC1CB, bytes([rng.randrange(1, 256)]))
        add(f'a crash, v_speed {v:04X}', r2)
    # standing
    for wait in (0, 1):
        for steps in (0, 1, 2):
            for state in (5, 9, 0x0A, 0x0B):
                for ba in (0, 0xFF, 0x100, 0x13C) if q else (0, 1, 0x7F, 0xB0, 0xFF, 0x100, 0x13C, None):
                    r2 = poke(base, 0xC1CF, b'\x00')
                    r2 = poke(r2, 0xC1D7, b'\x00')
                    r2 = poke(r2, 0xC1D9, bytes([wait * rng.choice((1, 0x1E))]))
                    r2 = poke(r2, 0xC1DB, bytes([steps]))
                    r2 = poke(r2, 0xC102, bytes([state]))
                    v = rng.randrange(0x13D) if ba is None else ba
                    r2 = poke(r2, 0xC1BA, v.to_bytes(2, 'little'))
                    r2 = poke(r2, 0xC1BC, rng.choice(t + [0x1000]).to_bytes(2, 'little'))
                    r2 = poke(r2, 0xC1C2, bytes([rng.choice((0, 0, 1, 3))]))
                    add(f'standing, v_crash_wait {wait}, v_crash_wait_steps {steps}, v_state {state:02X}, v_revs {v:04X}', r2)
    # the gears
    for gear in (0, 1):
        for gset in (0, 1, 2):
            for idx in (0, 0x0F, 0x10, 0x11, 0x13, 0x14, 0x15, 0x1E, 0x1F):
                for speed in (0x4F, 0x50, 0xFF, 0x100) if not q else (0x4F, 0x50):
                    for pedal in (0, 0x20):
                        r2, _ = eng_steady(eng_pad(base, pedal, gear), idx, t, rng.randrange(0x13D))
                        r2 = poke(r2, 0xC1C1, bytes([gset]))
                        r2 = poke(r2, 0xC1C2, b'\x00')
                        r2 = poke(r2, 0xC14A, speed.to_bytes(2, 'little'))
                        r2 = poke(r2, 0xC1EB, bytes([rng.choice((0, 0, 1, 2))]))
                        add(f'the gears: gear {gear}, v_gear_set {gset}, v_ratio_index {idx:02X}, v_speed {speed:04X}, '
                            f'pedal {pedal:02X}', r2)
    # the revs' change: P's high word the pedal's, one under, one past
    lasts = (0, 1, 0xFFFFFFFF, 0x7FFFFFFF, 0x80000000, 0x10, 0xFFFFFFF0)
    for idx in (0, 3, 0x10, 0x1F) if q else range(32):
        for gear in (0, 1):
            for pedal, eb in ((0x20, 0), (0x20, 1), (0x20, 2), (0, 0), (0x30, 0)):
                acc = 0xFF if not eb else (0x4C if gear else 0x99) * (1 if eb == 2 else 2.5)
                acc = int(acc) if pedal & 0x20 else 0
                for d in (-1, 0, 1):
                    ph = acc + d
                    r2, t2 = eng_steady(eng_pad(base, pedal, gear), idx, t, 0)
                    if not 0 <= ph < min(0x13D, t2):
                        continue
                    lo = (-(ph << 16)) % t2         # (the revs a multiple of the ratio: P them)
                    r2 = poke(poke(r2, 0xC1BA, ph.to_bytes(2, 'little')), 0xC1B8, lo.to_bytes(2, 'little'))
                    r2 = poke(r2, 0xC1EB, bytes([eb]))
                    r2 = poke(r2, 0xC1C2, b'\x00')
                    r2 = poke(r2, 0xC14A, rng.choice((0x13, 0x14, rng.randrange(0x130))).to_bytes(2, 'little'))
                    last = rng.choice(lasts + (rng.randrange(1 << 32),))
                    r2 = poke(r2, 0xC1C7, last.to_bytes(4, 'little'))
                    add(f'the revs: ratio {idx:02X}, gear {gear}, pad {pedal:02X}, v_off_road {eb}, P\'s high '
                        f'{ph:04X} (the pedal {acc:04X})', r2)
    for idx in (0, 3, 0x0B, 0x10, 0x1F) if q else range(32):
        for k in range(2 if q else 6):
            for old in (None, 0x1000, 'other'):
                r2, t2 = eng_steady(eng_pad(base, rng.choice((0, 0x20, 0x30, 0x10)), rng.choice((0, 1))), idx, t, 0,
                                    rng.choice((0, 0xFFFF, rng.randrange(0x10000))))
                ba = rng.choice((0, 1, 0x1F, 0xFF, 0x100, 0x13B, 0x13C, t2 - 1, rng.randrange(0x13D)))
                r2 = poke(r2, 0xC1BA, ba.to_bytes(2, 'little'))
                if old == 0x1000:
                    r2 = poke(r2, 0xC1BC, b'\x00\x10')
                elif old:
                    r2 = poke(r2, 0xC1BC, rng.choice([x for x in t if x != t2 and x > ba]).to_bytes(2, 'little'))
                r2 = poke(r2, 0xC1EB, bytes([rng.choice((0, 0, 1, 2))]))
                r2 = poke(r2, 0xC14A, rng.choice((0, 0x13, 0x14, rng.randrange(0x130))).to_bytes(2, 'little'))
                r2 = poke(r2, 0xC1C7, rng.choice(lasts + (rng.randrange(1 << 32),)).to_bytes(4, 'little'))
                add(f'the revs: ratio {idx:02X}, v_revs {ba:04X}, the ratio before {old}', r2)
    # a shift's steps, a fade's
    for steps in (1, 2, 4):
        for ph in (0xDF, 0xE0, 0xE1, 0xFF, 0x100) if steps == 1 else (0xE0, 0x100):
            for pedal, eb in ((0x20, 0), (0x20, 1), (0x20, 2), (0, 0)):
                for fade in (0, 1, 8, 9) if not q else (0, 9):
                    idx = rng.choice((0x10, 0x1F))
                    r2 = eng_pad(base, pedal, rng.choice((0, 1)))
                    r2, _ = eng_steady(r2, idx, t, ph, (-(ph << 16)) % t[idx])
                    r2 = poke(r2, 0xC1BC, t[idx].to_bytes(2, 'little'))    # (a shift on: the gears wait)
                    r2 = poke(r2, 0xC1EB, bytes([eb]))
                    r2 = poke(r2, 0xC1C2, bytes([steps]))
                    r2 = poke(r2, 0xC1CB, bytes([fade]))
                    r2 = poke(r2, 0xC1C7, rng.choice(lasts + (rng.randrange(1 << 32),)).to_bytes(4, 'little'))
                    add(f'a shift\'s {steps}, P\'s high {ph:04X}, pad {pedal:02X}, v_off_road {eb}, v_revs_fade {fade}', r2)
    for fade in (1, 2, 7, 8, 9, 0x1F, 0x9E, 0xFF):
        for k in range(2 if q else 6):
            r2, _ = eng_steady(eng_pad(base, rng.choice((0, 0x20, 0x30)), rng.choice((0, 1))), rng.randrange(32), t,
                               rng.randrange(0x13D))
            r2 = poke(r2, 0xC1CB, bytes([fade]))
            r2 = poke(r2, 0xC1C2, b'\x00')
            r2 = poke(r2, 0xC1C7, rng.choice(lasts + (rng.randrange(1 << 32),)).to_bytes(4, 'little'))
            add(f'a fade, v_revs_fade {fade:02X}', r2)
    # the clamps: past the top, under 0 (the brake), at the top
    for ba in (0x13B, 0x13C, 0, 1, 2, 4):
        for pad in (0x20, 0x30, 0x10, 0):
            for eb in (0, 1):
                r2, _ = eng_steady(eng_pad(base, pad, 0), rng.choice((0, 0x10, 0x1F)), t, ba,
                                   rng.choice((0, 0xFFFF, rng.randrange(0x10000))))
                r2 = poke(r2, 0xC1EB, bytes([eb]))
                r2 = poke(r2, 0xC1C2, b'\x00')
                add(f'the clamps: v_revs {ba:04X}, pad {pad:02X}, v_off_road {eb}', r2)
    # the start's revs shown: the revs as they are after the change (none:
    # at the pedal, a multiple of the ratio), so that v_start_revs is at the edges
    # of m (the revs' high word, #1F at least) and of the halvings' tests
    for d1 in (0, 1, 2, 3, 0x0E, 0xFF):
        for pedal, eb, gear, ba in ((0, 0, None, 0), (0x20, 0, None, 0xFF), (0x20, 2, 1, 0x4C), (0x20, 2, 0, 0x99),
                                    (None, None, None, None)):
            for f, g, e in ((1, 0, -1), (1, 0, 0), (1, 0, 1), (2, 0, 0), (2, 1, -1), (2, 1, 0), (2, 1, 1),
                            (4, 2, 0), (4, 3, -1), (4, 3, 0), (4, 3, 2), (None, None, None)) if not q else \
                    ((1, 0, -1), (1, 0, 0), (2, 1, -1), (2, 1, 0), (4, 3, -1), (4, 3, 0), (None, None, None)):
                idx = rng.randrange(32)
                if pedal is None:
                    r2, t2 = eng_steady(eng_pad(base, rng.choice((0, 0x20)), rng.choice((0, 1))), idx, t,
                                        rng.randrange(0x13D))
                    m = None
                else:
                    r2, t2 = eng_steady(eng_pad(base, pedal, gear if gear is not None else rng.choice((0, 1))),
                                        idx, t, ba)
                    r2 = poke(r2, 0xC1B8, ((-(ba << 16)) % t2).to_bytes(2, 'little'))
                    r2 = poke(r2, 0xC1EB, bytes([eb]))
                    m = max(ba, 0x1F)
                k = d1 | rng.choice((0, 0, rng.randrange(256))) << 8
                r2 = poke(r2, 0xC1D1, k.to_bytes(2, 'little'))
                if m is None or f is None:
                    d3 = rng.choice((rng.randrange(0x10000), 0xFFFF, rng.randrange(0x400)))
                else:
                    d3 = (m * f + (k if pedal else 0) * g + e) & 0xFFFF
                r2 = poke(r2, 0xC1D3, d3.to_bytes(2, 'little'))
                add(f'the revs shown: v_start_revs_steps {k:04X}, v_start_revs {d3:04X}, m {m}, pad {pedal}', r2)
    # the speed at its target's edges: the revs #FF:lo, a multiple of the
    # ratio, at the pedal's (#FF: no change), less the brake's fall braking
    # (the set's)
    fall = physics_of()['brake']
    for k in range(4 if q else 24):
        idx = rng.randrange(32)
        gear = rng.choice((0, 1))
        for top in ('revs', 'limit'):
            for d in (-3, -2, -1, 0, 1, 2, 3, 7, 8, 9) if not q else (-3, -2, 0, 2, 3, 8, 9):
                for brake in (0, 0x10):
                    r2, t2 = eng_steady(eng_pad(base, 0x20 | brake, gear), idx, t, 0xFF)
                    revs = 0xFF << 16 | (-(0xFF << 16)) % t2
                    r2 = poke(r2, 0xC1B8, (revs & 0xFFFF).to_bytes(2, 'little'))
                    r2 = poke(r2, 0xC1EB, b'\x00')
                    r2 = poke(r2, 0xC1C2, b'\x00')
                    v = eng_v((revs - (fall if brake else 0)) >> 16, t2)
                    lim = max(0, v - rng.randrange(1, 0x40)) if top == 'limit' else rng.choice((v, v + 1, 0xFFFF))
                    r2 = poke(r2, 0xC1CD, lim.to_bytes(2, 'little'))
                    r2 = poke(r2, 0xC1D1, b'\x00')
                    sp = (min(v, lim) + d) & 0xFFFF
                    r2 = poke(r2, 0xC14A, sp.to_bytes(2, 'little'))
                    add(f'the speed: ratio {idx:02X}, its target {min(v, lim):04X} ({top}), v_speed {sp:04X}, '
                        f'brake {brake:02X}', r2)
    # the speed's dividend: v_revs x 425's low 4 bits dropped, where that
    # moves the speed (every v_revs and ratio so: 101 pairs), the revs aimed
    # (the pedal off: down by 68 x the ratio from a multiple of it, the high
    # gear's step to the ratio), the speed at it, within 1 (quick: at it)
    for i in range(1, 32):
        for x in range(0x13D):
            v = eng_v(x, t[i])
            if v == ((x * 425) << 8) // t[i] * 9 >> 9:
                continue
            k = -(-(x << 16) // t[i]) + 68
            for d in (-1, 0, 1) if not q else (0,):
                r2, t2 = eng_steady(eng_pad(base, 0, 1), i - 1, t, 0)
                assert t2 == t[i]
                r2 = poke(r2, 0xC1B8, (k * t2).to_bytes(4, 'little'))
                r2 = poke(r2, 0xC1EB, b'\x00')
                r2 = poke(r2, 0xC1CD, b'\xFF\xFF')
                r2 = poke(r2, 0xC1D1, b'\x00')
                r2 = poke(r2, 0xC14A, ((v + d) & 0xFFFF).to_bytes(2, 'little'))
                add(f'the speed\'s dividend: ratio {i:02X}, v_revs {x:04X} after the pull down, v_speed {v + d:04X}', r2)
    # the gear's buttons from either gear (low 1, high 2 and 3: the race's, the HUD on, no demo; so that
    # the gear's write is caught whatever the draw)
    for held in (1, 2, 3):
        for gear in (0, 1):
            add(f'the gear\'s buttons {held}, from gear {gear}', eng_pad(base, held, gear))
    return [(w, poke(r, 0xC107, b'\x00'), *rest) for w, r, *rest in out]     # (the paddle out: v_paddle 0)


def c_engine_start(ram, rng, q, snaps):
    """en_init (ours): the physics' start, from the engine's images (its
    fields at random)."""
    out = []
    for where, r in eng_bases(True)[::1 if not q else 3]:
        for k in range(1 if q else 4):
            r2 = poke(r, 0xC1B8, bytes(rng.randrange(256) for _ in range(0x22)))
            out.append((where, r2 if k else r, regs(rng), FIXED_R, None))
    return out


def st_bases(q):
    """[(where, RAM)] for the steering: the demo's race (the attract flow:
    v_demo_steer, the demo's drive), the time up flow's race, the goal flow's race
    and its goal (the bonus shown: v_bonus), the goal RRLR flow's crashes."""
    out = []
    for fl, want, key in (('attract', lambda r: r[0x102] == 5, 'demo'),
                          ('timeup', lambda r: r[0x102] == 0x0B, 'race'),
                          ('goal', lambda r: r[0x102] == 0x0B and not r[0x242], 'race on'),
                          ('goal', lambda r: r[0x102] == 0x0B and r[0x242], 'goal'),
                          ('goal_RRLR', lambda r: r[0x102] == 0x0B and r[0x1D7], 'crash')):
        got = [(h, r) for h, r in traced(fl, want, 'steer ' + key)
               if min(word(r, 0x117), word(r, 0x119)) >= 0xC600]       # (the demo's first: the table's ends 0)
        out += [(f'{fl} {key} handshake {h}', r) for h, r in got[::max(1, len(got) // (6 if q else 60))]]
    return out


def st_points_ok(r):
    """r with the HUD off (v_hud_off: score_add adds no points) where the speed's
    points (bits 4-9) are past bank 2's table (score_add's own domain, step
    1.3's: the speed #184 up, its bits 4-9 past #18)."""
    v = word(r, 0x14A)
    return poke(r, 0xDE2B, b'\x01') if v >> 4 & 0x3F > 0x18 else r


def st_w(r, a, v):
    return poke(r, a, (v & 0xFFFF).to_bytes(2, 'little'))


def c_steer(ram, rng, q, snaps):
    """st_steer (ours: steer.asm), a race step's steering and distance: the
    demo's race, the time up flow's race, the goal flow's race and its goal,
    goal RRLR's crashes as they are; the target (v_pad every pad, quick its
    bits 2 and 3 with others; a crash; the fork, v_fork_steer 0, 1, #FF by v_off_road
    0-3 and x's high byte); the lean at its step's edges (the difference's low
    byte #3F-#41, #BF-#C1, its high byte other); the car across the road
    (the speed 0-2, #7F, #80, #93-#95, #FF, #100, its top; v_off_road; the lean
    in a byte and past it; v_bend_sharpness 0, 1, #3F, #40, #41, #FF; the share by
    the lean aimed where its quotient is at a multiple of 8's edge); the
    distance (v_bend 0-3 by v_bend_sharpness, x at /32's edges, the distance's
    carries); the pulls (v_bend_sharpness about #7F by the speed, v_bend_pull aimed at the
    pull); the horizon's scroll back (v_bend_next_way by v_bg_scroll at its ends' edges);
    the pull's ease at its edges; a bump's push; the sand (v_shape 0-#15 by
    |x| at each edge, either side; the sound by a crash and the speed); the
    road's edges; the squeal (v_bend by the pad's targets and a crash's by
    x against v_squeal_x, less, the same, more, signed past #7FFF); the
    points; the fork's steering (v_fork_steer 1, x less v_car_x_drawn at -9 to 9, signed
    past #7FFF); a crash's end (v_car_object 2 or not, x at -9 to 9, #7FFF, #8000);
    the demo's drive (v_demo_steer: v_demo_glide 0-2, #FF by x at the glide's edges; off
    the road; the next bend within its distance less 6 or #30, at it, one
    past, its direction 0-2 or this one's, x about -#60, 0, #60 by 14-16).
    Inside what the game keeps: v_shape 0-#15; the speed's
    points (bits 4-9) to #18 (else the HUD off: st_points_ok); v_paddle 0 (the
    paddle out: no native code writes it; every case so), so the target's
    low byte 0, #7F, #81 or the demo's."""
    rom = rom_image()
    bases = st_bases(q)
    out = []

    def add(what, r):
        out.append((what, st_points_ok(r), regs(rng), FIXED_R, 'auto'))
    for where, r in bases:
        add(where, r)
    race = [r for w, r in bases if 'race' in w and not r[0x1D7]]
    demo = [r for w, r in bases if 'demo' in w]
    base, dbase = race[len(race) // 2], demo[len(demo) // 2]
    bend = [r for r in race if r[0x1E1]]
    bend = bend[len(bend) // 2]
    straight = [r for r in race if not r[0x1E1]][0]
    pick = lambda: rng.choice(race)
    # the target
    pads = range(256) if not q else (0, 4, 8, 0x0C, 0xF3, 0xFF, 0x34, 0xC8)
    for pad in pads:
        for k in range(2):
            r2 = poke(pick(), 0xC104, bytes([pad]))
            r2 = poke(r2, 0xC1D7, bytes([rng.choice((0, 0, 0, 0xFF))]))
            add(f'v_pad {pad:02X}', r2)
    for fork in (0, 1, 0xFF):
        for eb in (0, 1, 2, 3):
            for xh in (0, 1, 0xFF):
                for crash in (0, 0xFF):
                    r2 = poke(poke(pick(), 0xC222, bytes([fork])), 0xC1EB, bytes([eb]))
                    r2 = st_w(r2, 0xC1E5, xh << 8 | rng.randrange(256))
                    r2 = poke(r2, 0xC1D7, bytes([crash]))
                    r2 = poke(r2, 0xC104, bytes([rng.randrange(256)]))
                    add(f'v_fork_steer {fork:02X}, v_off_road {eb}, x {xh:02X}xx, v_crash {crash:02X}', r2)
    # the lean
    for t in (0, 0x7F, 0xFF81):
        for d in (0x3F, 0x40, 0x41, 0xBF, 0xC0, 0xC1, 0, 0xFF, 0x13F, 0xFEC1, 0xFF40, 0x0140, 0x8000, 0x7FFF):
            r2 = poke(pick(), 0xC104, bytes([{0: 0, 0x7F: 8, 0xFF81: 4}[t]]))
            r2 = poke(r2, 0xC1D7, b'\x00')
            r2 = poke(r2, 0xC222, b'\x00')
            r2 = st_w(r2, 0xC1EE, t - d)
            add(f'the target {t:04X}, the lean {(t - d) & 0xFFFF:04X}', r2)
    # the car across the road, the distance, the pulls
    speeds = (0, 1, 2, 0x7F, 0x80, 0x93, 0x94, 0x95, 0xFF, 0x100, 0x13F, 0x7FFF, 0x8000, 0xFFFF)
    for sp in speeds:
        for eb in (0, 1):
            for lean in (0, 0x7F, 0xFF81, 0x80, 0xFF7F, 0x1234, 0xEDCC) if not q else (0x7F, 0xFF81, 0x1234):
                for e2 in (0, 1, 0x3F, 0x40, 0x41, 0xFF, 0x30) if not q else (0, 0x3F, 0x40, 0x30):
                    for e1 in (0, 1, 2) if not q else (rng.randrange(3),):
                        r2 = st_w(pick(), 0xC14A, sp)
                        r2 = poke(r2, 0xC1EB, bytes([eb]))
                        r2 = poke(r2, 0xC1E1, bytes([e1, e2]))
                        r2 = st_w(r2, 0xC1EE, lean)
                        r2 = poke(r2, 0xC104, bytes([4 if lean & 0x8000 else 8]))     # (the target the lean's way)
                        r2 = poke(r2, 0xC1D7, b'\x00')
                        r2 = poke(r2, 0xC222, b'\x00')
                        r2 = poke(r2, 0xC24E, b'\x00')
                        add(f'v_speed {sp:04X}, v_off_road {eb}, the lean {lean:04X}, v_bend {e1}, v_bend_sharpness {e2:02X}', r2)
    def still(r2, lean, sp, e1, e2):
        """r2 with the target 0 and the lean what the step leaves (the
        lean's step of #40 toward it taken: its low byte 1-#BF), x 0, the
        pull eased from v_bend_pull as poked, no bump, the sand's way open."""
        r2 = st_w(r2, 0xC14A, sp)
        r2 = poke(r2, 0xC1E1, bytes([e1, e2]))
        r2 = st_w(r2, 0xC1EE, lean + 0x40 if lean > 0 else lean - 0x40 if lean < 0 else 0)
        for a, v in ((0xC104, 0), (0xC106, 0), (0xC107, 0), (0xC1D7, 0), (0xC222, 0), (0xC24E, 0), (0xC1EB, 0),
                     (0xC1DD, 0), (0xC1FA, 0), (0xC249, 0)):
            r2 = poke(r2, a, bytes([v]))
        return st_w(r2, 0xC1E5, 0)
    # the share at its edges: the speed past #93, the lean where its quotient by #24C0 is at a multiple of 8's
    # edge (by #24C1 under it) and a multiple of 8 (any share under it), either side
    for sp in (0x93, 0x94, 0x95, 0x9F, 0xC0):
        for e2 in (1, 0x20, 0x3F, 0x40):
            p1 = max(sp - 0x93, 1) * (0x40 - min(e2, 0x3F))
            edge = [b for b in range(0x101, 0x500) if 0 < b & 0xFF < 0xC0 and
                    (b * (0x24C0 - p1) // 0x24C0) >> 3 != (b * (0x24C0 - p1) // 0x24C1) >> 3][:1]
            for b in edge + [0x408]:
                for side in (1, -1):
                    r2 = st_w(still(pick(), side * b, sp, 0, e2), 0xC217, 0)
                    add(f'the share: v_speed {sp:04X}, v_bend_sharpness {e2:02X}, the lean {side * b & 0xFFFF:04X}', r2)
    # the bends' pulls at their edges: v_bend_sharpness about #7F by the speed, v_bend_pull aimed at the pull (the ease reaching
    # it, or 2 under the ease short; the push's divisor and the ease the set's)
    ph = physics_of()
    for e1 in (1, 2):
        for e2 in (0x40, 0x6F, 0x70, 0x7E, 0x7F, 0x80, 0xFF):
            for sp in (0x50, 0xA0, 0x13F):
                pull = ((0x443 // min(e2, 0x7F)) - 1) * sp // ph['push_div']
                for d in (0, max(1, ph['ease'] - 2)):
                    r2 = st_w(still(pick(), 0, sp, e1, e2), 0xC217, (pull + d) * (-1 if e1 == 2 else 1))
                    add(f'the pull: v_bend {e1}, v_bend_sharpness {e2:02X}, v_speed {sp:04X}, v_bend_pull {d} from it', r2)
    for bonus in (1, 2, 3, 0xFF):
        for k in range(2 if q else 8):
            r2 = poke(pick(), 0xC24E, bytes([bonus]))
            r2 = st_w(r2, 0xC1AE, rng.randrange(0x10000))
            add(f'the goal\'s bonus shown, v_bonus {bonus:02X}', r2)
    for e1 in (0, 1, 2, 3):
        for x in (0x1F, 0x20, 0xFFE0, 0xFFDF, 0xC8, 0xFF38, 0, 0xFFFF, 0x7FFF, 0x8000, 0x7C0, 0xF840):
            for dist in (0xFFFFFF, 0x00FFFF, 0x00FF00, rng.randrange(1 << 24)) if not q else (0xFFFFFF, 0x1234):
                r2 = poke(bend, 0xC1E1, bytes([e1, rng.choice((0x28, 0x3F, 0x40, 0x5A, 0x7F, 0x80, 0xFF, 1))]))
                r2 = st_w(r2, 0xC1E5, x)
                r2 = poke(r2, 0xC1A8, dist.to_bytes(3, 'little'))
                r2 = st_w(r2, 0xC14A, rng.choice((0, 0x7F, 0xA0, 0x13F, rng.randrange(0x184))))
                add(f'v_bend {e1}, x {x:04X}, the distance {dist:06X}', r2)
    # the horizon's scroll back
    for fa in (0xFF, 0, 1):
        for b1 in (7, 8, 9, 5, 6, 0x0A, 0x0B, 0x0C, 0x206, 0x207, 0x208, 0x209, 0x405, 0x406, 0x3FF, 0x107, 0x108, 0x109, 0x106,
                   0x105, 0xFFFF, 0x8007, rng.randrange(0x10000)):
            r2 = poke(straight, 0xC1FA, bytes([fa]))
            r2 = st_w(r2, 0xC1B1, b1)
            r2 = poke(r2, 0xC1B0, bytes([rng.randrange(256)]))
            add(f'v_bend_next_way {fa:02X}, v_bg_scroll {b1:04X}', r2)
    # the pull's ease
    for tgt_bend in (0, 1):
        for d in (4, 5, 6, 0xFFFB, 0xFFFA, 0xFFFC, 0, 0x104, 0x105, 0xFEFB, 0xFEFA, 0x8000):
            r2 = bend if tgt_bend else poke(straight, 0xC1FA, b'\x00')
            r2 = st_w(r2, 0xC217, rng.randrange(0x10000) if d == 0x8000 else -d)
            add(f'the pull {"in a bend" if tgt_bend else "off them"}, v_bend_pull less {d:04X}', r2)
    # a bump's push
    for n in (0, 1, 2, 0x14, 0xFF):
        for p in (0, 12, 0xFFF4, 24, 0xFFE8, 0x7FFF):
            r2 = poke(pick(), 0xC1DD, bytes([n]))
            r2 = st_w(r2, 0xC1DF, p)
            add(f'v_bump_steps {n:02X}, v_bump_push {p:04X}', r2)
    # the sand, the road's edges
    edges = [rom[0x2A4A + k] for k in range(8)]
    for shape in range(0x16):
        k = max(shape - 0x12, 0) * 2
        lo, hi = edges[k], edges[k + 1]
        for ax in (lo - 1, lo, hi - 1, hi, 0, 0xC8, 0xC9, 0xFF, 0x100, 0x101) if not q else (lo - 1, lo, hi - 1, hi):
            for side in (1, -1):
                r2 = poke(pick(), 0xC1B4, bytes([shape]))
                r2 = st_w(r2, 0xC1B5, 0xB680 + 96 * shape)    # (its depth table, as shape_set sets it)
                r2 = poke(r2, 0xC24E, b'\x00')
                r2 = st_w(r2, 0xC14A, rng.choice((0, 0xA0)))
                r2 = poke(r2, 0xC1D7, bytes([rng.choice((0, 0, 0xFF))]))
                r2 = poke(r2, 0xC1DD, b'\x00')
                r2 = st_w(r2, 0xC217, 0)
                r2 = st_w(r2, 0xC1EE, 0)
                r2 = poke(r2, 0xC1E1, b'\x00\x00')
                r2 = poke(r2, 0xC1FA, b'\x00')
                r2 = poke(r2, 0xC104, b'\x00')
                r2 = st_w(r2, 0xC1E5, side * ax)
                add(f'v_shape {shape:02X}, x {side * ax}', r2)
    for x in (0xC7, 0xC8, 0xC9, 0xFF38, 0xFF37, 0xFF39, 0x7FFF, 0x8000, 0x100, 0xFF00):
        r2 = st_w(poke(pick(), 0xC1DD, b'\x00'), 0xC1E5, x)
        r2 = st_w(r2, 0xC14A, 0)
        r2 = st_w(r2, 0xC217, 0)
        r2 = poke(r2, 0xC1FA, b'\x00')
        add(f'standing at x {x:04X}', r2)
    # the squeal
    for e1 in (0, 1, 2, 3):
        for pad in (0, 4, 8, 0x0C):
            for dx in (-1, 0, 1, None):
                for crash in (0, 0xFF):
                    r2 = poke(poke(bend, 0xC1E1, bytes([e1])), 0xC1D7, bytes([crash]))
                    r2 = st_w(r2, 0xC14A, 0)
                    r2 = st_w(r2, 0xC217, 0)
                    r2 = poke(r2, 0xC1DD, b'\x00')
                    r2 = poke(r2, 0xC249, b'\x00')
                    r2 = poke(r2, 0xC222, b'\x00')
                    r2 = poke(r2, 0xC104, bytes([pad]))
                    if crash:                                       # (a target in a crash: the fork's)
                        r2 = poke(poke(r2, 0xC222, b'\x01'), 0xC1EB, b'\x02')
                    x = rng.randrange(-200, 200)
                    r2 = st_w(r2, 0xC1E5, x)
                    if dx is None:
                        r2 = st_w(r2, 0xC1E7, rng.choice((0x7FFF, 0x8000)))
                    else:
                        r2 = st_w(r2, 0xC1E7, x + dx)
                    add(f'the squeal: v_bend {e1}, v_pad {pad:02X}, v_squeal_x x {dx}, v_crash {crash:02X}', r2)
    # the points
    for sp in (0, 0x0F, 0x10, 0x11, 0x13F, 0x180, 0x183, 0x184, 0x18F, 0x400, 0x40F, 0x410):
        for hud in (0, 1):
            r2 = st_w(poke(poke(pick(), 0xC1EB, b'\x00'), 0xDE2B, bytes([hud])), 0xC14A, sp)
            r2 = st_w(r2, 0xC1E5, 0)
            add(f'the points: v_speed {sp:04X}, v_hud_off {hud}', r2)
    # the fork's steering, a crash's end
    for d in range(-9, 10):
        for fork in (1, 0xFF, 0, 2):
            r2 = poke(poke(pick(), 0xC222, bytes([fork])), 0xC1EB, b'\x00')
            r2 = st_w(r2, 0xC14A, 0)
            r2 = st_w(r2, 0xC217, 0)
            r2 = poke(r2, 0xC1DD, b'\x00')
            x = rng.randrange(-190, 190)
            r2 = st_w(st_w(r2, 0xC1E5, x), 0xC1E9, x - d)
            add(f'v_fork_steer {fork:02X}, x less v_car_x_drawn {d}', r2)
    for xs in ((0x7FFF, 0x8000), (0x8000, 0x7FFF), (0x7FF8, 0x8000), (0x8007, 0x7FFF), (0x7FFB, 0x8003)):
        r2 = poke(poke(pick(), 0xC222, b'\x01'), 0xC14A, b'\x00\x00')
        r2 = poke(r2, 0xC1FA, b'\x00')
        r2 = st_w(st_w(r2, 0xC1E5, xs[0]), 0xC1E9, xs[1])
        add(f'v_fork_steer 1, x {xs[0]:04X}, v_car_x_drawn {xs[1]:04X}', r2)
    for obj in (2, 1, 0x13):
        for crash in (0xFF, 0):
            for x in tuple(range(-9, 10)) + (0x7FFF, 0x8000, 0xC8, 0xFF38, 0x100, 0x1FF, 0xFE00):
                r2 = poke(poke(pick(), 0xC320, bytes([obj])), 0xC1D7, bytes([crash]))
                r2 = st_w(r2, 0xC14A, 0)
                r2 = st_w(r2, 0xC217, 0)
                r2 = poke(r2, 0xC1DD, b'\x00')
                r2 = poke(r2, 0xC1CF, bytes([rng.randrange(256)]))
                r2 = st_w(r2, 0xC1E5, x)
                add(f'v_car_object {obj:02X}, v_crash {crash:02X}, x {x & 0xFFFF:04X}', r2)
    # the demo's drive
    for c in (0, 1, 2, 0xFF):
        for x in tuple(range(-9, 10)) + (0x7FFF, 0x8000, 0x60, 0xFFA0, 0x100, 0x1FF, 0xFE00):
            r2 = poke(poke(dbase, 0xC24C, bytes([c])), 0xC1EB, bytes([rng.choice((0, 0, 1, 2))]))
            r2 = poke(r2, 0xC104, bytes([rng.choice((0, 4, 8))]))
            r2 = st_w(r2, 0xC1E5, x)
            add(f'the demo: v_demo_glide {c:02X}, x {x & 0xFFFF:04X}', r2)
    demos = [r for r in demo if not r[0x24C]]
    for r in demos[::max(1, len(demos) // (3 if q else 12))]:
        p = word(r, 0x1E3)
        nxt = word(rom, 3 * 0x4000 + p - 0x8000)
        for e1 in (0, 1, 2):
            k = 6 if e1 else 0x30
            for dd in (-1, 0, 1, None):
                for x0 in (0xFFA0, 0, 0x60):
                    for dx in (-16, -15, -14, 14, 15, 16, 0) if not q else (-15, -14, 14, 15):
                        r2 = poke(poke(r, 0xC1E1, bytes([e1])), 0xC1EB, b'\x00')
                        v = rng.randrange(0x10000) if dd is None else (nxt - k + dd) & 0xFFFF
                        r2 = st_w(r2, 0xC1A9, v)
                        r2 = st_w(r2, 0xC1E5, x0 + dx)
                        add(f'the demo\'s drive: v_bend {e1}, v_distance {v:04X} (the next {nxt:04X}, its way '
                            f'{rom[3 * 0x4000 + p + 2 - 0x8000]}), x {(x0 + dx) & 0xFFFF:04X}', r2)
    # the pull's ease at the set's own edges (ST_EASE_BY, physics.txt's ease, and its way down; the ease's
    # cases above at 5's): off the bends, the target 0, v_bend_pull less d, the difference's low byte at
    # the ease's edge with its high byte 0 or not (so that st_ease's cp is caught whatever the draw)
    e = ph['ease']
    for d in (e - 1, e, e + 1, 0x100 + e - 1, 0x100 + e, 0x100 + e + 1, 0x7F00 + e,
              -e - 1, -e, -e + 1, -0x100 - e, -0x100 - e + 1, -0x7F00 - e):
        r2 = st_w(poke(straight, 0xC1FA, b'\x00'), 0xC217, -d)
        add(f'the pull off them at the set\'s ease ({e}), v_bend_pull less {d & 0xFFFF:04X}', r2)
    return [(w, poke(r, 0xC107, b'\x00'), *rest) for w, r, *rest in out]     # (the paddle out: v_paddle 0)


SMOKE = 0xC340                          # (the car's smoke's slot, 2)


def cr_bases(q, kinds, slot=CAR):
    """[(where, RAM)]: the races' handshakes where the slot's type is one of
    kinds (the demo's race, the timeup flow's, the goal flow's race and its
    goal, goal RRLR's and RRRR's crashes; quick: 4 of each, else 40), the
    sprite table's ends set (the demo's first: 0)."""
    out = []
    for fl, key in (('attract', 'demo'), ('timeup', 'race'), ('goal', 'race'), ('goal_RRLR', 'race'),
                    ('goal_RRRR', 'race')):
        got = [(h, r) for h, r in traced(fl, lambda r: r[0x102] in (5, 0x0B), 'car ' + key)
               if r[slot - 0xC000] & 0x7F in kinds and min(word(r, 0x117), word(r, 0x119)) >= 0xC600]
        out += [(f'{fl} handshake {h}', r) for h, r in got[::max(1, len(got) // (4 if q else 40))]]
    return out


def cr_any(q):
    """A race's handshakes with the car driving (type 2), the base the
    pokes start from: the demo's, the timeup flow's, goal RRLR's."""
    return [r for w, r in cr_bases(True, (2,))]


def cr_hit_at(r, k, kind, rng, dx=0, gate_depth=None):
    """r with slots 3-10 empty but slot k (0-7): kind, a picture, at a depth
    col_check hits (#2C-#2F; the gate #28-#2F, v_off_road not 0), on the screen, its
    x the car's (+2, #1C-#E3) plus dx (-#1B to #1C)."""
    r2 = bytearray(r)
    for j in range(8):
        r2[TRAFFIC + 32 * j - 0xC000] = 0
    a = TRAFFIC + 32 * k - 0xC000
    cx = r2[CAR + 2 - 0xC000]
    if not 0x1C <= cx <= 0xE3:
        cx = r2[CAR + 2 - 0xC000] = 0x80
    r2[a:a + 32] = bytes(rng.randrange(256) for _ in range(32))
    r2[a] = kind
    r2[a + 1] = rng.randrange(1, 256)
    r2[a + 3] = 0
    r2[a + 10] = gate_depth if gate_depth is not None else rng.choice((0x2C, 0x2D, 0x2E, 0x2F))
    r2[a + 2] = (cx + dx) & 0xFF
    if kind == 0x1E:
        r2[0x1EB] = r2[0x1EB] or rng.choice((1, 2))
    return bytes(r2)


def cr_x_at(r, d):
    """r with v_car_x_drawn less v_car_x d (the car's x on the screen #80 + d)."""
    x = word(r, 0x1E5)
    return st_w(r, 0xC1E9, x + d)


def c_car_drive(ram, rng, q, snaps):
    """cr_step (ours: carobj.asm), the car's race step: the races as they are;
    each test alone (a crash v_crash, the start v_objects_still, under way v_under_way, the goal
    v_goal 0-8, #FF); the picture by the target's low byte (0, 1, #7F, #80,
    #FF) and the pitch (v_shape_pitch 0-2, the game's, and to #F0: the picture under
    248, not GAME OVER's: pitch_any); off the road (v_off_road 0-3,
    #FF) by the speed at each edge (#0A, #0B, #1E, #1F, #3C, #3D, #78, #79,
    #FF, #100, #FFFF) by every R (quick: 0-3 and 5 more), y odd or even; x on
    the screen at its edges (v_car_x_drawn less v_car_x -#81, -#80, #7F, #80, far); a
    hit (col_check's) of each kind (the traffic's #0F-#12, bit 7 on, the
    roadside's 1-#0E, the gate #1E) in each slot, by the speed at the crashes'
    edges (#64, #65, #96, #97, #C8, #C9, #FF, #100, #FFFF), the traffic's +29
    (0, #4F-#51, #FF), x less, the same, more, v_car_x_hi for the gate, every R for
    the bump (quick: 0-4, 8, #0C, #FF)."""
    out = []

    def add(what, r):
        out.append((what, r, regs(rng, iy=CAR), FIXED_R, 'auto'))
    base = cr_any(q)
    pick = lambda: rng.choice(base)
    for w, r in cr_bases(q, (2,)):
        add(w, r)

    def going(r):
        for a, v in ((0xC1D7, 0), (0xC251, 0), (0xC242, 0)):
            r = poke(r, a, bytes([v]))
        return poke(r, 0xC1CF, bytes([r[0x1CF] or 1]))
    for d7 in (0, 1, 0xFF):
        for st in (0, 1, 0xFF):
            for cf in (0, 1, 0xFF):
                r2 = poke(poke(poke(pick(), 0xC1D7, bytes([d7])), 0xC251, bytes([st])), 0xC1CF, bytes([cf]))
                add(f'v_crash {d7:02X}, v_objects_still {st:02X}, v_under_way {cf:02X}', r2)
    for g in tuple(range(9)) + (0xFF, 0x85):
        for k in range(2 if q else 6):
            add(f'v_goal {g:02X}', poke(going(pick()), 0xC242, bytes([g])))
    for lo in (0, 1, 0x7F, 0x80, 0xFF):
        for pitch in (0, 1, 2, 0x7F, 0xF0, pitch_any(rng)):
            r2 = poke(going(pick()), 0xC1EC, bytes([lo]))
            add(f'v_steer_target low {lo:02X}, v_shape_pitch {pitch:02X}', poke(r2, 0xC1A1, bytes([pitch])))
    speeds = (0, 0x0A, 0x0B, 0x1E, 0x1F, 0x3C, 0x3D, 0x78, 0x79, 0xFF, 0x100, 0xFFFF)
    rs = range(256) if not q else (0, 1, 2, 3, 4, 5, 0x40, 0x81, 0xFE)
    for eb in (0, 1, 2, 3, 0xFF):
        for sp in speeds:
            for i in (rs if eb else (2,)):
                r2 = poke(going(pick()), 0xC1EB, bytes([eb]))
                for j in range(8):      # (no hit)
                    r2 = poke(r2, TRAFFIC + 32 * j, b'\x00')
                r2 = st_w(r2, 0xC14A, sp)
                r2 = poke(r2, CAR + 4, bytes([rng.choice((0xBF, 0xBE, 0, 0xFF, rng.randrange(256)))]))
                out.append((f'v_off_road {eb:02X}, v_speed {sp:04X}, R {i:02X}', r2, regs(rng, iy=CAR), i, 'auto'))
    for d in (-0x81, -0x80, 0x7F, 0x80, 0x1234, -0x1234, 0, 1, -1):
        for st in (0, 1):
            r2 = cr_x_at(poke(pick(), 0xC251, bytes([st])), d)
            add(f'x on the screen #80 + {d}, v_objects_still {st}', r2)
    kinds = (0x0F, 0x10, 0x11, 0x12, 0x80, 0x9E, 0xFF, 1, 5, 8, 9, 0x0A, 0x0C, 0x0E, 0x1E) if not q else \
        (0x10, 0x12, 0x9E, 5, 0x0E, 0x1E)
    cars = cars_of()                    # (the course set's crash speeds and bump: their edges)
    hop, spin, flight, loss = cars['crash']['hop'], cars['crash']['spin'], cars['crash']['flight'], cars['bump']['loss']
    crash_speeds = (0, hop, hop + 1, spin, spin + 1, flight, flight + 1, 0xFF, 0x100, 0xFFFF)
    for kind in kinds:
        for k in (range(8) if not q else (0, 7)):
            for dx in (-0x1B, -1, 0, 1, 0x1C):
                for sp in (crash_speeds if kind < 0x0F or kind == 0x1E else (0x80,)):
                    r2 = cr_hit_at(going(pick()), k, kind, rng, dx)
                    r2 = st_w(r2, 0xC14A, sp)
                    r2 = poke(r2, 0xC1E6, bytes([rng.choice((0, 1, 0xFF))]))
                    add(f'a hit: type {kind:02X} in slot {k + 3}, x the car\'s + {dx}, v_speed {sp:04X}', r2)
    for t29 in (0, loss - 1, loss, loss + 1, 0xFF):
        for i in (range(256) if not q else (0, 1, 2, 3, 4, 8, 0x0C, 0xFF)):
            r2 = cr_hit_at(going(pick()), rng.randrange(8), rng.choice((0x10, 0x12)), rng, rng.choice((-1, 0, 1)))
            r2 = poke(r2, TRAFFIC + 32 * 0 + 29, bytes([t29]))
            for j in range(8):
                r2 = poke(r2, TRAFFIC + 32 * j + 29, bytes([t29]))
            out.append((f'the bump: +29 {t29:02X}, R {i:02X}', r2, regs(rng, iy=CAR), i, 'auto'))
    for e6 in (0, 1, 0xFF):
        for sp in (hop, hop + 1, flight + 1):
            r2 = cr_hit_at(going(pick()), rng.randrange(8), 0x1E, rng, rng.choice((-1, 0, 1)),
                           gate_depth=rng.choice((0x28, 0x2B, 0x2F)))
            r2 = poke(st_w(r2, 0xC14A, sp), 0xC1E6, bytes([e6]))
            add(f'the gate: v_car_x_hi {e6:02X}, v_speed {sp:04X}', r2)
    return out


def c_car_start(kind, slot):
    """cr_start, sm_start (ours): the car's and the smoke's starts, their slots'
    bytes at random, the type and with bit 7."""
    def cases(ram, rng, q, snaps):
        out = []
        base = cr_any(q)
        for k in range(4 if q else 24):
            for t in (kind, kind | 0x80):
                r2 = poke(rng.choice(base), slot, bytes([t]) + bytes(rng.randrange(256) for _ in range(31)))
                out.append((f'type {t:02X}, its bytes at random', r2, regs(rng, iy=slot), FIXED_R, 'auto'))
        return out
    return cases


def c_smoke(ram, rng, q, snaps):
    """sm_step (ours): the smoke's step: the races as they are; the car's
    picture (v_car_frame 0, 9, #0A, #FF) by the push (v_bump_steps 0, 1, #FF) and the
    squeal (v_squeal 0, 1, #FF), the start (v_objects_still), the smoke's picture (#1A,
    #1B, #1C, 0, at random under 248), the car's x (v_car_screen_x)."""
    out = []
    for w, r in cr_bases(q, (4,), SMOKE):
        out.append((w, r, regs(rng, iy=SMOKE), FIXED_R, 'auto'))
    base = [r for w, r in cr_bases(True, (4,), SMOKE)]
    for pic in (0, 9, 0x0A, 0xFF):
        for dd in (0, 1, 0xFF):
            for cc in (0, 1, 0xFF):
                for st in (0, 1):
                    for sm in ((0x1A, 0x1B, 0x1C, 0, rng.randrange(0xF8)) if not q else (0x1A, 0x1B, 0)):
                        r2 = poke(rng.choice(base), 0xC321, bytes([pic, rng.randrange(256)]))
                        r2 = poke(poke(poke(r2, 0xC1DD, bytes([dd])), 0xC1CC, bytes([cc])), 0xC251, bytes([st]))
                        r2 = poke(r2, SMOKE + 1, bytes([sm]))
                        out.append((f'v_car_frame {pic:02X}, v_bump_steps {dd:02X}, v_squeal {cc:02X}, v_objects_still {st}, its picture '
                                    f'{sm:02X}', r2, regs(rng, iy=SMOKE), FIXED_R, 'auto'))
    return out


SLOW_SPEEDS = (0, 1, 2, 0x1F, 0x20, 0x21, 0x3F, 0x40, 0x41, 0xFF, 0x100, 0x13F, 0x7FFF, 0x8000, 0xFFE0, 0xFFFF)


def cr_kind(r, kind, rng, fields=()):
    """r with the car's slot the kind, its +18, +26-+28 at random unless
    fields [(offset, byte)] say."""
    r2 = poke(r, CAR, bytes([kind]))
    for off in (14, 18, 26, 27, 28):
        r2 = poke(r2, CAR + off, bytes([rng.randrange(256)]))
    for off, v in fields:
        r2 = poke(r2, CAR + off, bytes([v]))
    return r2


def pitch_any(rng):
    """A shape's pitch (v_shape_pitch) at random past the game's 0-2, the car's
    pictures by it (the pitch plus 1, 4 or 7: cr_step's, cr_bump's) under 248
    and none GAME OVER's (#9A, which the native's sat_out
    draws 27 lines lower by design: a pitch of #93, #96 or #99 one less,
    no number drawn again)."""

    p = rng.randrange(0xF1)
    return p - 1 if GAME_OVER - p in (1, 4, 7) else p


def c_bump(ram, rng, q, snaps):
    """cr_bump (ours): the bump's step: the attract flow's bumps as they are;
    at its start (+18's bit 7 clear) and on, the push's way (v_bump_push_hi 0, #7F,
    #80, #FF) by the pitch, the push done or not (v_bump_steps 0, 1, #FF), the
    start (v_objects_still), the speed at the slow-down's edges, x on the screen
    and off."""
    out = []
    for w, r in cr_bases(q, (0x13,)):
        out.append((w, r, regs(rng, iy=CAR), FIXED_R, 'auto'))
    base = cr_any(q)
    for b18 in (0, 0x80, 0x7F, 0xFF):
        for e0 in (0, 0x7F, 0x80, 0xFF):
            for dd in (0, 1, 0xFF):
                for st in (0, 1):
                    for sp in (SLOW_SPEEDS if not q else (0, 0x20, 0x21, 0xFFFF)):
                        r2 = cr_kind(rng.choice(base), 0x13, rng, ((18, b18),))
                        r2 = poke(poke(poke(r2, 0xC1E0, bytes([e0])), 0xC1DD, bytes([dd])), 0xC251, bytes([st]))
                        r2 = st_w(poke(r2, 0xC1A1, bytes([rng.choice((0, 1, 2, pitch_any(rng)))])), 0xC14A, sp)
                        if rng.randrange(4) == 0:
                            r2 = cr_x_at(r2, rng.choice((-0x81, 0x80, 0x7F, -0x80)))
                        out.append((f'+18 {b18:02X}, v_bump_push_hi {e0:02X}, v_bump_steps {dd:02X}, v_objects_still {st}, v_speed {sp:04X}',
                                    r2, regs(rng, iy=CAR), FIXED_R, 'auto'))
    return out


def cr_glances(rng, base, kind, fields):
    """A hit (col_check's) in a crash's spin or flight aimed at each push's way:
    v_car_x_hi 0, 1, 2, #7F, #80, #FF by each kind of object hit, x on the
    screen (the car's +2 the object's), the start on or off."""
    out = []
    for e6 in (0, 1, 2, 0x7F, 0x80, 0xFF):
        for obj in (0x10, 5, 0x1E, 0x9E):
            r2 = poke(cr_kind(rng.choice(base), kind, rng, fields), 0xC1E6, bytes([e6]))
            r2 = poke(cr_x_at(r2, 0), CAR + 2, b'\x80')     # (x on the screen #80, the object's the same)
            r2 = cr_hit_at(r2, rng.randrange(8), obj, rng, 0)
            r2 = poke(r2, 0xC251, bytes([rng.choice((0, 1))]))
            out.append((f'a hit: type {obj:02X}, v_car_x_hi {e6:02X}', r2, regs(rng, iy=CAR), FIXED_R, 'auto'))
    return out


def c_spin2(label, kind):
    """cr_second_spin, cr_crash_spin (ours): the second spin's step and the spin's crash's:
    the flows' as they are (#16: goal RRLR's, RRRR's); at its start (+18's
    bit 7 clear) by the push's way (v_bump_push_hi) and on, each way (+18's bit 0),
    the frame (+26 0-7, past), the turns (+28 0, 1, #7F, #80, #81, #FF)
    by a crash (v_crash) and the speed's low byte (0, not), the start
    (v_objects_still), the speed at the slow-down's edges; x on the screen and off;
    for #16 a hit (col_check's) by v_car_x_hi (0, 1, #FF; aimed: cr_glances)."""
    def cases(ram, rng, q, snaps):
        out = []
        for w, r in cr_bases(q, (kind,)):
            out.append((w, r, regs(rng, iy=CAR), FIXED_R, 'auto'))
        base = cr_any(q)
        for b18 in (0, 1, 0x80, 0x81, 0x7E, 0xFF):
            for t28 in (0, 1, 0x7F, 0x80, 0x81, 0xFF):
                for d7 in (0, 0xFF):
                    for lo in (0, 1, 0x80):
                        for k in range(1 if q else 3):
                            r2 = cr_kind(rng.choice(base), kind, rng, ((18, b18), (28, t28)))
                            r2 = poke(r2, CAR + 26, bytes([rng.choice((0, 7, 3, rng.randrange(256)))]))
                            r2 = poke(r2, 0xC1E0, bytes([rng.choice((0, 0x7F, 0x80, 0xFF))]))
                            r2 = poke(poke(r2, 0xC1D7, bytes([d7])), 0xC251, bytes([rng.choice((0, 0, 0, 1))]))
                            r2 = st_w(r2, 0xC14A, lo | rng.choice((0, 0x100, rng.randrange(256) << 8)))
                            if rng.randrange(4) == 0:
                                r2 = cr_x_at(r2, rng.choice((-0x81, 0x80, 0x7F, -0x80)))
                            if kind == 0x16 and rng.randrange(2):
                                r2 = cr_hit_at(r2, rng.randrange(8), rng.choice((0x10, 5, 0x1E, 0x9E)), rng,
                                               rng.choice((-1, 0, 1)))
                                r2 = poke(r2, 0xC1E6, bytes([rng.choice((0, 1, 0xFF))]))
                            out.append((f'+18 {b18:02X}, +28 {t28:02X}, v_crash {d7:02X}, v_speed low {lo:02X}', r2,
                                        regs(rng, iy=CAR), FIXED_R, 'auto'))
        for sp in SLOW_SPEEDS:
            r2 = cr_kind(rng.choice(base), kind, rng, ((18, 0x80), (28, 5)))
            out.append((f'the slow-down: v_speed {sp:04X}', poke(st_w(r2, 0xC14A, sp), 0xC251, b'\x00'),
                        regs(rng, iy=CAR), FIXED_R, 'auto'))
        if kind == 0x16:
            out += cr_glances(rng, base, kind, ((18, 0x80), (28, 5)))
        return out
    return cases


def c_flight(ram, rng, q, snaps):
    """cr_crash_flight (ours): the flight's step: the attract flow's flights as they
    are; each phase (+18 0, #80, #81, #83, #87, and with other bits) by its
    count (+27 0, 1, 4, #7F, #80, #FF), the fall's speed and y aimed at
    each phase's end (y next #AF, #B0, #A3, #A4, the speed under 0 or
    not), the picture (+1 #18, #19, #1A), the start (v_objects_still), the speed at
    the slow-down's edges; x on the screen and off; a hit (col_check's) by
    v_car_x_hi (0, 1, #FF; aimed: cr_glances)."""
    out = []
    for w, r in cr_bases(q, (0x15,)):
        out.append((w, r, regs(rng, iy=CAR), FIXED_R, 'auto'))
    base = cr_any(q)
    for b18 in (0, 0x80, 0x81, 0x83, 0x87, 0x40, 0xC1, 0xF3, 0xFF):
        for t27 in (0, 1, 4, 0x7F, 0x80, 0xFF):
            for aim in (0xAF, 0xB0, 0xA3, 0xA4, None):
                for v in (0xFC, 0xFE, 0xFF, 0, 0x10):
                    if q and v not in (0xFE, 0):
                        continue
                    r2 = cr_kind(rng.choice(base), 0x15, rng, ((18, b18), (27, t27), (14, v)))
                    y = rng.randrange(256) if aim is None else (aim - ((v + 2) & 0xFF)) & 0xFF
                    r2 = poke(r2, CAR + 4, bytes([y]))
                    r2 = poke(r2, CAR + 1, bytes([rng.choice((0x18, 0x19, 0x1A, 0x12, rng.randrange(256)))]))
                    r2 = poke(r2, 0xC251, bytes([rng.choice((0, 0, 0, 1))]))
                    r2 = st_w(r2, 0xC14A, rng.choice(SLOW_SPEEDS))
                    if rng.randrange(4) == 0:
                        r2 = cr_x_at(r2, rng.choice((-0x81, 0x80, 0x7F, -0x80)))
                    if rng.randrange(3) == 0:
                        r2 = cr_hit_at(r2, rng.randrange(8), rng.choice((0x10, 5, 0x1E, 0x9E)), rng,
                                       rng.choice((-1, 0, 1)))
                        r2 = poke(r2, 0xC1E6, bytes([rng.choice((0, 1, 0xFF))]))
                    out.append((f'+18 {b18:02X}, +27 {t27:02X}, +14 {v:02X}, y next {aim}', r2, regs(rng, iy=CAR),
                                FIXED_R, 'auto'))
    return out + cr_glances(rng, base, 0x15, ((18, 0x87), (27, 5)))


def c_hop(ram, rng, q, snaps):
    """cr_crash_hop (ours): the hop's step (no flow on cross/'s set reaches
    it): at its start (+18's bit 7 clear) by the
    speed's low byte (every one; quick: each nibble), then falling to #BF (y
    next #BE, #BF, the speed under 0 or not), the wait (+27 0, 1, #7F, #80,
    #FF), the start (v_objects_still); x on the screen and off."""
    out = []
    base = cr_any(q)
    for lo in (range(256) if not q else range(0, 256, 17)):
        r2 = cr_kind(rng.choice(base), 0x17, rng, ((18, rng.choice((0, 0x01, 0x7E)) & 0x7F),))
        r2 = poke(poke(r2, 0xC14A, bytes([lo, rng.randrange(256)])), 0xC251, b'\x00')
        out.append((f'its start, v_speed low {lo:02X}', r2, regs(rng, iy=CAR), FIXED_R, 'auto'))
    for b18 in (0x80, 0x81, 0xFE, 0xFF):
        for t27 in (0, 1, 0x7F, 0x80, 0xFF):
            for aim in (0xBE, 0xBF, 0xC0, None):
                for v in (0xFC, 0xFE, 0, 2):
                    r2 = cr_kind(rng.choice(base), 0x17, rng, ((18, b18), (27, t27), (14, v)))
                    y = rng.randrange(256) if aim is None else (aim - ((v + 2) & 0xFF)) & 0xFF
                    r2 = poke(poke(r2, CAR + 4, bytes([y])), 0xC251, bytes([rng.choice((0, 0, 1))]))
                    if rng.randrange(4) == 0:
                        r2 = cr_x_at(r2, rng.choice((-0x81, 0x80, 0x7F, -0x80)))
                    out.append((f'+18 {b18:02X}, +27 {t27:02X}, +14 {v:02X}, y next {aim}', r2, regs(rng, iy=CAR),
                                FIXED_R, 'auto'))
    return out


# --- the road's geometry ----------------------------------------------------------
_GEO = {}
_CARS = {}
_PHYS = {}


def physics_of():
    """The physics' numbers the build has: the set's texts (physics.py
    of_set, cross/'s without one: rehost.py's, the native's
    physics_data.asm's)."""
    if not _PHYS:
        P = physics.of_set(SET_DIR)
        _PHYS.update({k: v for k, v in P.items() if k != 'rules'})
    return _PHYS


def cars_of():
    """The traffic's and the crashes' numbers the build has: the set's texts
    (traffic.py of_set, cross/'s without one: rehost.py's
    traffic_data.asm's)."""
    if not _CARS:
        _CARS.update(json.loads(json.dumps(traffic.of_set(SET_DIR))))
    return _CARS


def geo_data():
    """The set's image ('rom') and the course's lists (course_map.json): per
    stage its lists' places (profiles, physics, objects, shapes: the logic's
    addresses),
    the resident ones, the shape sequences' pairs, bank 5's profile
    sequences' bytes; and a race image of each stage (the goal flows' and
    the timeup flow's races)."""
    if not _GEO:
        m = json.load(open(os.path.join(NB, 'course_map.json')))
        rom = rom_image()
        _GEO['rom'], _GEO['map'] = rom, m
        pairs = set()
        for s in range(1, 30):                          # (shape_seqs: per sequence its pairs, #FF ending)
            p = rom[0x48E3 + 2 * s] | rom[0x48E4 + 2 * s] << 8
            while rom[p] != 0xFF:
                pairs.add(p)
                p += 2
        _GEO['pairs'] = sorted(pairs)
        seqs = set()                                    # (bank 5's $BEF4 table: the bytes of each
        firsts = set()                                  # sequence a profile list names)
        for lists in m['stages'] + [[(p, n, 0)] for p, n, label in m['resident'] if 'profiles' in label]:
            lo, n, _ = lists[0]
            firsts.update(rom[3 * 0x4000 + lo + 3 * k + 2 - 0x8000] for k in range(n // 3))
        for f in firsts - {0xFF}:
            p = bank_word(rom, 5, 0xBEF4 + (f & 0x7F))
            while True:
                seqs.add(p)
                if rom[5 * 0x4000 + p - 0x8000] == 0xFF:
                    break
                p += 1
        _GEO['seqs'] = sorted(seqs)
        by_stage = {}
        for fl in ('goal', 'goal_LLLL', 'goal_RRRR', 'goal_LRLL', 'goal_RRLR', 'timeup'):
            for h, r in traced(fl, lambda r: r[0x102] == 0x0B, 'race')[::50]:
                ram64 = bytearray(0x10000)
                ram64[0xC000:0xE000] = r
                st = stage_of_map(m, ram64)
                if st is not None and len(by_stage.setdefault(st, [])) < 6:
                    by_stage[st].append((fl, h, r))
        _GEO['stages'] = by_stage
    return _GEO


def stage_of_map(m, ram64):
    p = word(ram64, 0xC202)
    for st, lists in enumerate(m['stages']):
        lo, n, _ = lists[2]
        if lo <= p <= lo + n:
            return st
    return None


def bank_word(rom, bank, p):
    return rom[bank * 0x4000 + p - 0x8000] | rom[bank * 0x4000 + p - 0x7FFF] << 8


def geo_images(q):
    """[(what, RAM, stage)]: a race image of each stage (quick: 1 a stage,
    else 3)."""
    g = geo_data()
    out = []
    for st, got in sorted(g['stages'].items()):
        for fl, h, r in got[:1 if q else 3]:
            out.append((f'{fl} handshake {h} (stage {st})', r, st))
    return out


X_EDGES = (0x0000, 0x002F, 0x0030, 0x00CF, 0x00D0, 0x00FF, 0xFF00, 0xFF2F, 0xFF30, 0xFFCF, 0xFFD0, 0xFFFF,
           0x7F30, 0x8000, 0x80D0)


def geo_x(r, rng, x=None):
    """x across the road (v_car_x) at an edge or at random, v_shape_delta at random."""
    x = rng.choice(X_EDGES + (rng.randrange(0x10000),)) if x is None else x
    return poke(poke(r, 0xC1E5, x.to_bytes(2, 'little')), 0xC216, bytes([rng.randrange(256)]))


def c_shapes(ram, rng, q, snaps):
    """gs_step (ours: geometry.asm): the shapes, from a race image of each
    stage: no sequence running (v_shape_seq 0), the shape list at each of its
    records (quick: every other) with the distance run (v_distance) at its
    distance less 1, at it, past it (a graphics set, sequence 0, where the
    list has one; else the sequence's first pair); a sequence running
    (v_shape_seq 1-29), v_shape_dist at random with the distance run at it less 1, at
    it, past it, its repeats left (v_shape_repeats_left) 0, 1, #80, #FF or at random, the
    next pair (v_shape_next) each pair of every sequence (quick: every third);
    x across the road at its edges (the middle's: low byte #CF-#D0,
    #2F-#30) or at random, v_shape_delta at random."""
    g = geo_data()
    rom, m = g['rom'], g['map']
    out = []
    for what, r, st in geo_images(q):
        lo, n, _ = m['stages'][st][3]
        for k in range(0, n // 4, 2 if q else 1):
            p = lo + 4 * k
            d = bank_word(rom, 3, p)
            for dd in (-1, 0, 1) if not q else (-1, 0):
                r2 = poke(poke(r, 0xC20F, b'\x00'), 0xC20D, p.to_bytes(2, 'little'))
                r2 = geo_x(poke(r2, 0xC1A9, ((d + dd) & 0xFFFF).to_bytes(2, 'little')), rng)
                out.append((f'{what}, record {k} ({d:04X}, {rom[3 * 0x4000 + p + 2 - 0x8000]:02X}), v_distance '
                            f'{dd:+d}', r2, regs(rng), FIXED_R, 'auto'))
        for p in g['pairs'][::3 if q else 1]:
            for left in (0, 1, 0x80, 0xFF, None) if not q else (0, 1):
                d = rng.randrange(0x10000)
                dd = rng.choice((-1, 0, 1))
                r2 = poke(r, 0xC20F, bytes([rng.randrange(1, 30)]))
                r2 = poke(r2, 0xC210, bytes([rng.randrange(256), rng.randrange(256) if left is None else left]))
                r2 = poke(poke(r2, 0xC212, d.to_bytes(2, 'little')), 0xC214, p.to_bytes(2, 'little'))
                r2 = geo_x(poke(r2, 0xC1A9, ((d + dd) & 0xFFFF).to_bytes(2, 'little')), rng)
                out.append((f'{what}, a sequence, v_shape_repeats_left {left}, v_shape_next {p:04X}, v_distance {dd:+d}', r2, regs(rng),
                            FIXED_R, 'auto'))
        if not q:
            for x in X_EDGES:                           # (each x edge on a new pair)
                p = rng.choice(g['pairs'])
                r2 = poke(poke(r, 0xC20F, b'\x05'), 0xC210, b'\x03\x00')
                r2 = poke(poke(r2, 0xC212, b'\x10\x00'), 0xC214, p.to_bytes(2, 'little'))
                r2 = geo_x(poke(r2, 0xC1A9, b'\x20\x00'), rng, x)
                out.append((f'{what}, a new pair, x {x:04X}', r2, regs(rng), FIXED_R, 'auto'))
    return out


def c_flat(ram, rng, q, snaps):
    """gs_flat_road (ours: geometry.asm): the flat road, from a race image of
    each stage, v_shape_seq, v_shape, v_horizon_row, v_masks_redo and the record ($C192-$C1A1) at
    random."""
    out = []
    for what, r, st in geo_images(q):
        for _ in range(2 if q else 6):
            r2 = poke(r, 0xC192, bytes(rng.randrange(256) for _ in range(16)))
            r2 = poke(poke(poke(r2, 0xC20F, bytes([rng.randrange(256)])), 0xC246, bytes([rng.randrange(256)])),
                      0xC1B7, bytes([rng.randrange(256)]))
            r2 = poke(r2, 0xC1B4, bytes([rng.randrange(256)]))      # (at random too: not 0 in every case)
            out.append((what, r2, regs(rng), FIXED_R, 'auto'))
    return out


def c_curves(ram, rng, q, snaps):
    """cv_step (ours: geometry.asm): the curves, from a race image of each
    stage: the physics list (v_physics_list) at each of its records (and the
    fork's and stage 0's: the resident lists; quick, every other) with the
    distance run at its distance less 1, at it, past it, on the fork's
    other road or not (v_fork_way 0, 1, #80); the profile list (v_profile_list) at each of
    its records (the resident lists' too: stage 0's last, #FF, the course's
    end) so, no sequence running (v_profile_seq 0); a sequence running (v_profile_seq #FE,
    #FF, #80, #81: bit 0 negated) with v_profile_dist at random and the distance run
    at it less 1, at it, past it, its next byte (v_profile_next) each byte of
    bank 5's sequences (#FF their ends; quick: every fourth)."""
    g = geo_data()
    rom, m = g['rom'], g['map']
    res = {label: (p, n) for p, n, label in m['resident']}
    out = []
    for what, r, st in geo_images(q):
        lists = m['stages'][st]
        phys = [lists[1][0] + 4 * k for k in range(lists[1][1] // 4 - 1)]       # (not the lists' last: their
        phys += [res[x][0] + 4 * k for x in ('start_physics', 'fork_physics')    # end marks, never reached)
                 for k in range(res[x][1] // 4 - 1)]
        for p in phys[::2 if q else 1]:
            d = bank_word(rom, 3, p)
            for dd in (-1, 0, 1) if not q else (-1, 0):
                for f9 in (0, 1, 0x80) if not q else (rng.choice((0, 1)),):
                    r2 = poke(poke(r, 0xC1E3, p.to_bytes(2, 'little')), 0xC1F9, bytes([f9]))
                    r2 = poke(poke(r2, 0xC1A9, ((d + dd) & 0xFFFF).to_bytes(2, 'little')), 0xC1A3, b'\x00')
                    q6 = rng.choice([lists[0][0] + 3 * k for k in range(lists[0][1] // 3)])
                    r2 = poke(r2, 0xC1A6, q6.to_bytes(2, 'little'))
                    out.append((f'{what}, physics {p:04X} ({d:04X}), v_distance {dd:+d}, v_fork_way {f9:02X}', r2,
                                regs(rng), FIXED_R, 'auto'))
        profs = [lists[0][0] + 3 * k for k in range(lists[0][1] // 3)]
        profs += [res[x][0] + 3 * k for x in ('start_profiles', 'fork_profiles') for k in range(res[x][1] // 3)]
        for p in profs[::2 if q else 1]:
            d = bank_word(rom, 3, p)
            for dd in (-1, 0, 1) if not q else (-1, 0):
                r2 = poke(poke(r, 0xC1A6, p.to_bytes(2, 'little')), 0xC1A3, b'\x00')
                r2 = poke(r2, 0xC1A9, ((d + dd) & 0xFFFF).to_bytes(2, 'little'))
                ph = rng.choice(phys)
                r2 = poke(r2, 0xC1E3, ph.to_bytes(2, 'little'))
                out.append((f'{what}, profiles {p:04X} ({d:04X}, {rom[3 * 0x4000 + p + 2 - 0x8000]:02X}), '
                            f'v_distance {dd:+d}', r2, regs(rng), FIXED_R, 'auto'))
        for p in g['seqs'][::4 if q else 1]:
            a3 = rng.choice((0xFE, 0xFF, 0x80, 0x81))
            d = rng.randrange(0x10000)
            dd = rng.choice((-1, 0, 1))
            r2 = poke(poke(r, 0xC1A3, bytes([a3])), 0xC1A4, p.to_bytes(2, 'little'))
            r2 = poke(poke(r2, 0xC1AB, d.to_bytes(2, 'little')), 0xC1A9, ((d + dd) & 0xFFFF).to_bytes(2, 'little'))
            r2 = poke(r2, 0xC1E3, rng.choice(phys).to_bytes(2, 'little'))
            out.append((f'{what}, a sequence, v_profile_seq {a3:02X}, v_profile_next {p:04X} '
                        f'({rom[5 * 0x4000 + p - 0x8000]:02X}), v_distance {dd:+d}', r2, regs(rng), FIXED_R, 'auto'))
    return out


def c_curve_end(ram, rng, q, snaps):
    """cv_step (ours: geometry.asm) at a physics list's end mark (its way
    #FF, at #0800: never reached in the game, the course's end first), a
    way past 2 on the fork's other road 1 (the way less 1: a mutant's);
    from a race image of each stage, each list's
    end mark (the stage's, the resident start_physics' and fork_physics')
    with the distance run at it and past it, v_fork_way 0, 1, #80 (quick: at it,
    1 and #80), a sequence running whose next profile is never there
    (v_profile_seq #FE, v_profile_dist #FFFF)."""
    g = geo_data()
    rom, m = g['rom'], g['map']
    res = {label: (p, n) for p, n, label in m['resident']}
    out = []
    for what, r, st in geo_images(q):
        ends = [(lo + 4 * (n // 4 - 1), 'stage') for lo, n in (m['stages'][st][1][:2],)]
        ends += [(res[x][0] + 4 * (res[x][1] // 4 - 1), x) for x in ('start_physics', 'fork_physics')]
        for p, name in ends:
            d = bank_word(rom, 3, p)
            assert d == 0x0800 and rom[3 * 0x4000 + p + 2 - 0x8000] == 0xFF, (name, hex(p))
            for dd in (0, 1) if not q else (0,):
                for f9 in (0, 1, 0x80) if not q else (1, 0x80):
                    r2 = poke(poke(r, 0xC1E3, p.to_bytes(2, 'little')), 0xC1F9, bytes([f9]))
                    r2 = poke(poke(r2, 0xC1A9, (d + dd).to_bytes(2, 'little')), 0xC1A3, b'\xFE')
                    r2 = poke(r2, 0xC1AB, b'\xFF\xFF')
                    out.append((f'{what}, {name}\'s end mark {p:04X}, v_distance {dd:+d}, v_fork_way {f9:02X}', r2,
                                regs(rng), FIXED_R, 'auto'))
    return out


def c_scroll_bg(ram, rng, q, snaps):
    """cv_bg_scroll (ours: geometry.asm): the background's scroll, from a race
    image of each stage: the push (v_curve_push) at EDGES16's or at random, v_bg_scroll_frac
    so, v_bg_scroll_hi 0-3, #04, #80, #FC, #FF or at random."""
    out = []
    for what, r, st in geo_images(q):
        for ae in EDGES16[::3 if q else 1] + (rng.randrange(0x10000),):
            for b0 in (EDGES16[::4] if q else EDGES16) + (rng.randrange(0x10000),):
                b2 = rng.choice((0, 1, 2, 3, 4, 0x80, 0xFC, 0xFF, rng.randrange(256)))
                r2 = poke(poke(r, 0xC1AE, ae.to_bytes(2, 'little')), 0xC1B0, b0.to_bytes(2, 'little') + bytes([b2]))
                out.append((f'{what}, v_curve_push {ae:04X}, v_bg_scroll_frac {b0:04X}, v_bg_scroll_hi {b2:02X}', r2, regs(rng), FIXED_R,
                            'auto'))
    return out


def depth_expected(ram, game):
    """depth_buf (the native's copy of the shape's depth table, gs_step's and
    gs_flat_road's) against bank 2's table the shape's (v_shape: compared, its
    v_depth_table too: the translation takes the native's back by the
    shape), and the native's v_depth_table depth_buf."""
    shape = game.c.read_ram(native(0xC1B4), 1)[0]
    m = game.map
    want = m.depth[96 * shape:96 * shape + 96]
    got = game.c.read_ram(game.sym['depth_buf'], 96)
    out = [] if got == want or len(want) < 96 else [f'depth_buf: not shape {shape}\'s table']
    p = int.from_bytes(game.c.read_ram(native(0xC1B5), 2), 'little')
    return out + ([] if p == game.sym['depth_buf'] else [f'v_depth_table {p:04X}, not depth_buf'])


# --- the stages and their colours -------------------------------------------------
LEVEL_OF = (0, 1, 1, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 4)   # (a stage's level: stage 0, 1-2, 3-5, 6-9, 10-14)
STAGE_JUNK = b'\xA5\x5A\xC3\x3C' * 0x180                 # (the stage area before: its STAGE_ROOM, #600)
STAGE_SCRUB = (('stage_area', STAGE_JUNK), ('job_on', b'\0'), ('snd_irq_tick+16', b'\xC3', b'\xF2'))
                                        # (and the disc's reader idle, not the booted game's horizon's read
                                        # at its phase 5: each case's own reads start the controller anew,
                                        # whatever state the case before left it in, which the harness
                                        # can't put back; and the interrupt's sound tick not taking the
                                        # game's command, v_sound_cmd, sprites.asm snd_irq_tick's jp p -> jp: the
                                        # harness lets interrupts in while it reads the disc, so one may fall
                                        # after the gate's v_sound_cmd #85 and take it)


def stage_imgs(q):
    """[(what, RAM, stage)]: geo_images' race images (each stage's), v_stage
    the stage and v_level its level, as the game has them there."""
    return [(what, poke(poke(r, 0xC1F6, bytes([st])), 0xC11D, bytes([LEVEL_OF[st]])), st)
            for what, r, st in geo_images(q)]


def at_dist(r, d):
    return poke(r, 0xC1A9, (d & 0xFFFF).to_bytes(2, 'little'))


def c_stage_step(ram, rng, q, snaps):
    """stage_step (ours: stage.asm): from a race image of each stage (v_stage the
    stage, v_level its level), v_fork each part (0-5; and 6, #80, #FF: 5's)
    with the distance run at its part's distance less 1, at it, past it
    (#079C, #3F, #A0, #16A; quick: less 1 and at it): the stage's by the
    crash (v_crash 0, 1, #80; quick: 0, #80) and every level (v_level 0-4: the last's goal's
    road), $DE03-$DE08 at random; the fork's straight's (v_fork 1, 2) by x's
    side (v_car_x_hi #00, #7F, #80, #FF) and every level; the fork taken's by the
    goal's road or not (v_goal), every level (4 off the goal's road: the
    level past 4's pick, never in the game; a stage of the last level's at
    4 alone) and the side (v_fork_way 0, 1); to the
    checkpoint's by the goal's road or not; the gate's by slots 0 and 5
    (v_slots, v_slot5) on or off, the difficulty (v_difficulty's bits 0-1 0-2; its others
    at random), the time (v_time) at BCD edges, the lap's time and the
    total at random, every level (4: the level past 4, never); each part
    at a random distance too; and the level past 127 (v_level #7F, #80,
    #FF, never) at the stage's end and the fork's straight's mark, either
    side (the marks' place by 2 x the level in 8 bits)."""
    out = []
    times = (0x00, 0x09, 0x10, 0x45, 0x60, 0x89, 0x99)
    for what, r, st in stage_imgs(q):
        lv = LEVEL_OF[st]
        levels = (0, 1, 2, 3, 4) if not q else (lv, 4)
        for dd in (-1, 0, 1) if not q else (-1, 0):
            for d7 in (0, 1, 0x80) if not q else (0, 0x80):
                for v in levels:
                    r2 = poke(poke(poke(at_dist(r, 0x079C + dd), 0xC1F8, b'\x00'), 0xC1D7, bytes([d7])),
                              0xC11D, bytes([v]))
                    r2 = poke(r2, 0xDE03, bytes(rng.randrange(256) for _ in range(6)))
                    out.append((f'{what}, v_fork 0, v_distance {0x079C + dd:04X}, v_crash {d7:02X}, v_level {v}', r2,
                                regs(rng), FIXED_R, 'auto'))
            for f8 in (1, 2):
                for e6 in (0x00, 0x7F, 0x80, 0xFF) if not q else (rng.choice((0x00, 0x7F)), rng.choice((0x80, 0xFF))):
                    for v in levels:
                        r2 = poke(poke(poke(at_dist(r, 0x3F + dd), 0xC1F8, bytes([f8])), 0xC1E6, bytes([e6])),
                                  0xC11D, bytes([v]))
                        out.append((f'{what}, v_fork {f8}, v_distance {0x3F + dd:04X}, v_car_x_hi {e6:02X}, v_level {v}', r2,
                                    regs(rng), FIXED_R, 'auto'))
            for g in (0, 1):
                for v in levels if lv < 4 else (4,):    # (a stage of the last level at a level under 4:
                    for f9 in (0, 1):                   # outside what the game keeps)
                        r2 = poke(poke(poke(at_dist(r, 0xA0 + dd), 0xC1F8, bytes([3, f9])), 0xC242, bytes([g])),
                                  0xC11D, bytes([v]))
                        out.append((f'{what}, v_fork 3, v_distance {0xA0 + dd:04X}, v_goal {g}, v_level {v}, v_fork_way {f9}',
                                    r2, regs(rng), FIXED_R, 'auto'))
                r2 = poke(poke(at_dist(r, 0x016A + dd), 0xC1F8, b'\x04'), 0xC242, bytes([g]))
                out.append((f'{what}, v_fork 4, v_distance {0x016A + dd:04X}, v_goal {g}', r2, regs(rng), FIXED_R,
                            'auto'))
        for f8 in (5, 6, 0x80, 0xFF) if not q else (5, 0x80):
            for s0, s5 in ((0, 0), (0x0B, 0), (0, 0x0B), (0x0E, 0x0C)):
                for v in levels if (s0, s5) == (0, 0) else (lv,):
                    r2 = poke(poke(poke(r, 0xC1F8, bytes([f8])), 0xC300, bytes([s0])), 0xC3A0, bytes([s5]))
                    r2 = poke(poke(r2, 0xC11D, bytes([v])), 0xDE27, bytes([rng.randrange(3) | rng.randrange(64) << 2]))
                    r2 = poke(r2, 0xDE01, bytes([rng.choice(times)]))
                    r2 = poke(r2, 0xDE03, rng.randrange(36000).to_bytes(2, 'little') +
                              bytes(rng.randrange(256) for _ in range(4)))
                    out.append((f'{what}, v_fork {f8:02X}, v_slots {s0:02X}, v_slot5 {s5:02X}, v_level {v}', r2,
                                regs(rng), FIXED_R, 'auto'))
        for f8 in range(6):
            r2 = poke(at_dist(r, rng.randrange(0x10000)), 0xC1F8, bytes([f8]))
            out.append((f'{what}, v_fork {f8}, v_distance at random', r2, regs(rng), FIXED_R, 'auto'))
        for v in (0x7F, 0x80, 0xFF):                    # (the level past 127, never: the marks' doubling
            r2 = poke(poke(poke(at_dist(r, 0x079C), 0xC1F8, b'\x00'), 0xC1D7, b'\x00'), 0xC11D, bytes([v]))
            out.append((f'{what}, v_fork 0, v_distance 079C, v_level {v:02X}', r2, regs(rng), FIXED_R, 'auto'))
            for f8, e6 in ((1, 0x00), (2, 0x80)):       # in 8 bits)
                r2 = poke(poke(poke(at_dist(r, 0x3F), 0xC1F8, bytes([f8])), 0xC1E6, bytes([e6])), 0xC11D,
                          bytes([v]))
                out.append((f'{what}, v_fork {f8}, v_distance 003F, v_car_x_hi {e6:02X}, v_level {v:02X}', r2, regs(rng),
                            FIXED_R, 'auto'))
    return out


def c_stage_lists(ram, rng, q, snaps):
    """stage_lists (ours: stage.asm): a stage's lists, from a race image of each
    stage, v_stage its own (natively read again into the stage area, which
    is junk before: from the disc), the distance, v_fork and v_fork_way,
    $C1B0-$C1B2 at random, the four lists' places before (v_profile_list, v_physics_list,
    v_object_list, v_shape_list) the stage's own, none (0) or the resident lists' (the
    start's profiles, the fork's physics; the objects and shapes none)."""
    g = geo_data()
    res = {label: p for p, n, label in g['map']['resident']}
    before = {'its own': None, 'none': (0, 0, 0, 0),
              'the resident lists\'': (res['start_profiles'], res['fork_physics'], 0, 0)}
    out = []
    for what, r, st in stage_imgs(q):
        for k in (rng.choice(tuple(before)[1:]),) if q else tuple(before):
            r2 = poke(r, 0xC1A8, bytes(rng.randrange(256) for _ in range(3)))
            r2 = poke(poke(r2, 0xC1F8, bytes(rng.randrange(256) for _ in range(2))),
                      0xC1B0, bytes(rng.randrange(256) for _ in range(3)))
            for a, v in zip((0xC1A6, 0xC1E3, 0xC202, 0xC20D), before[k] or ()):
                r2 = poke(r2, a, v.to_bytes(2, 'little'))
            out.append((f'{what}, the places before {k}', r2, regs(rng), FIXED_R, st))     # (the stage's
                                                    # lists in: none of the places before may name it)
    return out


def c_stage_objects(ram, rng, q, snaps):
    """stage_objects (ours: stage.asm): a stage's objects, from a race image of
    each stage, v_stage every stage 0-14 (quick: its own and one at random)."""
    out = []
    for what, r, st in stage_imgs(q):
        for s in range(15) if not q else (st, rng.randrange(15)):
            out.append((f'{what}, v_stage {s}', poke(r, 0xC1F6, bytes([s])), regs(rng), FIXED_R, 'auto'))
    return out


def c_stage_time(ram, rng, q, snaps):
    """stage_time (ours: stage.asm): a stage's time, every stage 0-14 by every
    difficulty (v_difficulty's bits 0-1 0-2, its others at random), the time (v_time)
    at its BCD edges (#00, #09, #10, #50, #59, #60, #89, #90, #99; quick:
    #00, #09, #50, #89: #09 and an extension #91-#96 past #99 by its high
    digit alone) and at random."""
    out = []
    times = (0x00, 0x09, 0x10, 0x50, 0x59, 0x60, 0x89, 0x90, 0x99)
    what, r, st = stage_imgs(True)[0]
    for s in range(15):
        for d in range(3):              # (v_difficulty's bits 0-1 3: outside what the game keeps)
            for t in (times if not q else (0x00, 0x09, 0x50, 0x89)) + (rng.randrange(256),):
                r2 = poke(poke(r, 0xC1F6, bytes([s])), 0xDE27, bytes([d | rng.randrange(64) << 2]))
                out.append((f'v_stage {s}, v_difficulty {d}, v_time {t:02X}', poke(r2, 0xDE01, bytes([t])), regs(rng),
                            FIXED_R, 'auto'))
    return out


def stage_fades(rom):
    """The fades' first palettes' places in bank 5 (stage_fades's 20 words, each
    a record's count before them)."""
    return sorted({word(rom, 0x52FB + 2 * k) + 1 for k in range(20)})


def c_phase(ram, rng, q, snaps):
    """ph_step (ours: stage.asm): the band's phase and a stage's fading
    colours, from a race image of each stage: v_fade_count 0-17, #80, #81, #FF
    (quick: 0, 1, 8, 9, #81; a fade's step where it is one more than a
    multiple of 8) with v_fade_next a fade's palettes (stage_fades's, each of its first
    4 at random), the speed (v_speed) at EDGES16's or at random, the phase
    (v_band_phase) at its wrap's edges (#05FE-#0601, 0) or at random; and
    standing (v_speed 0, no fade) with the phase #0600 and #8000."""
    rom = geo_data()['rom']
    fades = stage_fades(rom)
    out = []
    for what, r, st in stage_imgs(q):
        for n in tuple(range(18)) + (0x80, 0x81, 0xFF) if not q else (0, 1, 8, 9, 0x81):
            p = rng.choice(fades) + 6 * rng.randrange(4)
            sp = rng.choice(EDGES16 + (rng.randrange(0x10000),))
            ph = rng.choice((0x05FF, 0x0600, 0x0601, 0x0000, 0x05FE, rng.randrange(0x600), rng.randrange(0x10000)))
            r2 = poke(poke(r, 0xC21F, bytes([n])), 0xC220, p.to_bytes(2, 'little'))
            r2 = poke(poke(r2, 0xC14A, sp.to_bytes(2, 'little')), 0xC14C, ph.to_bytes(2, 'little'))
            out.append((f'{what}, v_fade_count {n:02X}, v_fade_next {p:04X}, v_speed {sp:04X}, v_band_phase {ph:04X}', r2, regs(rng),
                        FIXED_R, 'auto'))
        for ph in (0x0600, 0x8000):
            r2 = poke(poke(r, 0xC21F, b'\x00'), 0xC14A, b'\x00\x00')
            out.append((f'{what}, standing, v_band_phase {ph:04X}', poke(r2, 0xC14C, ph.to_bytes(2, 'little')), regs(rng),
                        FIXED_R, 'auto'))
    return out


def c_road_colours(ram, rng, q, snaps):
    """stage_road_colours (ours: stage.asm): a stage's road colours, HL each stage's
    record of bank 10's (natively b10_stage_colours: 15 of 6 bytes), bank 10 in the
    bank window (its number at $DFFF, as demo_start has it)."""
    what, r, st = stage_imgs(True)[0]
    r = poke(r, 0xDFFF, b'\x0A')
    return [(f'stage {s}\'s record', r, regs(rng, hl=0xBF5B + 6 * s), FIXED_R, 'auto') for s in range(15)]


def b10_place(p, game):
    """A bank window's place in bank 10's colours ($BF5B on) natively
    (b10_stage_colours)."""
    return (game.sym['b10_stage_colours'] + p - 0xBF5B) & 0xFFFF


_HZ = {}


def hz_c5(name='GFX_HZ_C5'):
    """gfx.py's GFX_HZ_C5 (gfx_data.asm): the horizons' parts' heads in C5,
    18 bytes a stage (or another of its equ's: AHEAD_SET)."""
    if not _HZ:
        for line in open(os.path.join(NB, 'gfx_data.asm')):
            m = re.match(r'(\w+)\s+equ\s+#?([0-9A-Fa-f]+)\b', line)
            if m:
                _HZ[m.group(1)] = int(m.group(2), 16 if '#' in line.split('equ')[1].split(';')[0] else 10)
    return _HZ[name]


def area_expected(game, st):
    """The stage area (the native's: its stage's lists) stage st's block of
    the disc's lists (read: course.py's, the native's own output), or, st
    None, the junk it had before (not read)."""
    want = game.map.blocks[st] if st is not None else STAGE_JUNK
    got = game.c.read_ram(game.map.area, len(want))
    return [] if got == want else [f'the stage area: not {"the junk before" if st is None else f"stage {st}"}\'s']


def hz_expected(game, asked):
    """hz_stage's request (stage_objects's natively: the stage's horizon from the
    disc): asked, the job's parts' head (job_ptr) the stage's (v_stage's,
    after) in GFX_HZ_C5 and H on (h_on 1); else both as they were."""
    st = game.c.read_ram(native(0xC1F6), 1)[0]
    ptr = word(game.c.read_ram(game.sym['job_ptr'], 2), 0)
    on = game.c.read_ram(game.sym['h_on'], 1)[0]
    if asked:
        return [] if (ptr, on) == (hz_c5() + 18 * st, 1) else [f'the horizon asked: job_ptr {ptr:04X}, h_on {on}']
    was = word(game.base, game.sym['job_ptr']), game.base[game.sym['h_on']]
    return [] if (ptr, on) == was else [f'the horizon asked, not by the case: job_ptr {ptr:04X}, h_on {on}']


def ahead_expected(game, asked, fork=None):
    """lists_ahead's request (the checkpoint's natively: the next stage's
    lists into C4, by X): asked, rec_new + 1 the stage (v_stage); fork, the
    next stage's graphics read ahead at its fork (disc_job_x.asm
    fork_ahead): rec_new + 1 its set | #80 (AHEAD_SET + the stage; ahead_ask
    the stage, cleared again where the step picks it, tile_script); else as
    it was."""
    st = game.c.read_ram(native(0xC1F6), 1)[0]
    got = game.c.read_ram(game.sym['rec_new'] + 1, 1)[0]
    if asked:
        return [] if got == st else [f'the lists ahead asked for {got}, not stage {st}']
    if fork is not None:
        want = (fork + hz_c5('AHEAD_SET')) | 0x80
        return [] if got == want else [f'the next stage\'s graphics ahead asked ({got}), not stage {fork}\'s ({want})']
    was = game.base[game.sym['rec_new'] + 1]
    return [] if got == was else [f'the lists ahead asked ({got}), not by the case']


def fork_ahead(ram, game):
    """The stage the fork reads ahead (stage.asm's sg_on+2 to disc_job_x.asm
    fork_next while v_fork is 3, before sg_fork's part: fork_ahead), the
    case's way (v_fork_way), level (v_level) and stage (v_stage): (v_level + 1 + v_fork_way
    + v_stage) & 15; None at the level 4 and up (the goal's fork: none) or
    where ahead_ask has it already (asked once)."""
    if ram[0x1F8] != 3 or ram[0x11D] + 1 >= 5:
        return None
    st = (ram[0x11D] + 1 + ram[0x1F9] + ram[0x1F6]) & 0x0F
    return None if st == game.base[game.sym['ahead_ask']] else st


def lists_expected(ram, game):
    """stage_lists's natively: the stage area its stage's (v_stage's) lists."""
    return area_expected(game, ram[0x1F6])


def objects_expected(ram, game):
    """stage_objects's natively: its horizon asked."""
    return hz_expected(game, True)


def step_expected(ram, game):
    """stage_step's natively, each by the case's part, its distance, the goal's
    road (v_goal) and the gate's slots: the depth table (gs_flat_road's, the
    stage's end), the stage area (the gate's stage_lists: the stage's lists, else
    as it was), the horizon asked (the next stage's stage_objects) and the next
    stage's lists read ahead (the checkpoint's)."""
    f8, d, g = ram[0x1F8], word(ram, 0x1A9), ram[0x242]
    gate = f8 >= 5 and not ram[0x300] and not ram[0x3A0]
    return (depth_expected(ram, game) + area_expected(game, ram[0x1F6] if gate else None) +
            hz_expected(game, f8 == 3 and d >= 0xA0 and not g) +
            ahead_expected(game, f8 == 4 and d >= 0x016A and not g, fork_ahead(ram, game)))


def sky_expected(ram, game):
    """ph_step's natively: at a fade's step (v_fade_count not 0, one more than a
    multiple of 8) the sky's colour (stage_sky) bank 5's byte at v_fade_next;
    else as it was."""
    rom = geo_data()['rom']
    n, p = ram[0x21F], word(ram, 0x220)
    got = game.c.read_ram(game.sym['stage_sky'], 1)[0]
    want = rom[5 * 0x4000 + (p & 0x3FFF)] if n and not (n - 1) & 7 else game.base[game.sym['stage_sky']]
    return [] if got == want else [f'stage_sky {got:02X}, not {want:02X}']


RO_TYPES = {'ro_sign_left': (5, 6, 7), 'ro_sign_right': (8,), 'ro_grid_left': (9,), 'ro_grid_right': (0x0A,), 'ro_checkpoint': (0x0C,),
            'ro_arch_step': (0x1E,)}           # (the moving objects: their types)
RO_SIGNS = ('ro_sign_left', 'ro_sign_right')


def in_races(snaps, types):
    """[(flow, handshake, RAM, slot)] where a slot's type is one of types:
    the attract flow's demo race (snaps), the timeup and the goal flows'
    races (v_state #0B)."""
    out = []
    for fl, got in (('attract', snaps), ('timeup', traced('timeup', lambda r: r[0x102] == 0x0B, 'race')),
                    ('goal', traced('goal', lambda r: r[0x102] == 0x0B, 'race'))):
        for h, r in got:
            out += [(fl, h, r, 0xC300 + 32 * k) for k in range(16) if r[0x300 + 32 * k] & 0x7F in types]
    return out


def c_moving(label):
    """The moving objects (ours: roadside.asm): each where its type is
    in the races (the demo's, the timeup and the goal flows'; quick: 12 of
    the handshakes, else 120) as it is; with the start's flags on (v_objects_still);
    the signs' with time out (v_time 0) and at their first step (+18's bit 7
    clear, the sign's request v_sign_frame the frame's or not); and the depth
    (+10, +11: 0, under 1, the gates' and the pictures' steps, #2F) by the
    car's speed (v_speed 0, 1, 7, 8, #2A, #2B, the top's, #FFFF, at random;
    quick: 0, 1 and one other): kept, at #30, past it; and still (v_speed 0)
    at every depth 0-#2F: each of the pictures' and the sizes' steps."""
    def cases(ram, rng, q, snaps):
        found = in_races(snaps, RO_TYPES[label])
        sel = found[::max(1, len(found) // (12 if q else 120))]
        out = [(f'{fl} handshake {h}, slot {(slot - 0xC300) // 32}', r, regs(rng, iy=slot), FIXED_R, 'auto')
               for fl, h, r, slot in sel]
        for fl, h, r, slot in sel[:3 if q else 12]:
            what = f'{fl} handshake {h}, slot {(slot - 0xC300) // 32}'
            out.append((what + ', v_objects_still 1', poke(r, 0xC251, b'\x01'), regs(rng, iy=slot), FIXED_R, 'auto'))
            if label in RO_SIGNS:
                out.append((what + ', v_time 0', poke(r, 0xDE01, b'\x00'), regs(rng, iy=slot), FIXED_R, 'auto'))
                first = poke(r, slot + 18, bytes([r[slot + 18 - 0xC000] & 0x7F]))
                for req in (r[slot + 19 - 0xC000], rng.randrange(256)):
                    out.append((what + f', its first step, v_sign_frame {req:02X}', poke(first, 0xC204, bytes([req])),
                                regs(rng, iy=slot), FIXED_R, 'auto'))
                out.append((what + ', its first step, time out', poke(first, 0xDE01, b'\x00'), regs(rng, iy=slot),
                            FIXED_R, 'auto'))
        depths = ((0, 0), (0, 0xFF), (0, 0x10), (5, 0xFF), (0x0B, 0xFF), (0x17, 0xF0), (0x2A, 0), (0x2E, 0xF0),
                  (0x2F, 0), (0x2F, 0xFF))
        speeds = (0, 1, 7, 8, 0x2A, 0x2B, 0x125, 0xFFFF)
        for fl, h, r, slot in sel[:2 if q else 8]:
            for d in depths:
                for v in speeds + (rng.randrange(0x130),) if not q else (0, 1, rng.choice(speeds[2:])):
                    r2 = poke(poke(r, slot + 10, bytes(d)), 0xC14A, v.to_bytes(2, 'little'))
                    out.append((f'{fl} handshake {h}, slot {(slot - 0xC300) // 32}, +10 {d[0]:02X}{d[1]:02X}, '
                                f'v_speed {v:04X}', r2, regs(rng, iy=slot), FIXED_R, 'auto'))
        for fl, h, r, slot in sel[:1]:
            for d in range(0x30):
                r2 = poke(poke(r, slot + 10, bytes([d, rng.randrange(256)])), 0xC14A, b'\x00\x00')
                out.append((f'{fl} handshake {h}, slot {(slot - 0xC300) // 32}, +10 {d:02X}, still', r2,
                            regs(rng, iy=slot), FIXED_R, 'auto'))
        return out
    return cases


def race_base(snaps, k):
    """A race's handshake (the timeup flow's, the k-th of 6 through it)."""
    got = traced('timeup', lambda r: r[0x102] == 0x0B, 'race')
    return got[len(got) * (k + 1) // 7]


def c_slot(label, kind, slot, variants, fields=None):
    """A type the races hold seldom or never: put in a slot (its other bytes
    at random, or fields: a drawn one's as its start leaves them) of race
    handshakes (the timeup flow's; quick: 2, else 6), each of variants'
    pokes [(what, [(address, bytes)])]."""
    def cases(ram, rng, q, snaps):
        out = []
        for k in range(2 if q else 6):
            h, r = race_base(snaps, k)
            for what, pokes in variants(rng, q):
                r2 = poke(r, slot, bytes([kind]) + (fields or bytes(rng.randrange(256) for _ in range(31))))
                for a, data in pokes:
                    r2 = poke(r2, a, data)
                out.append((f'timeup handshake {h}, {what}', r2, regs(rng, iy=slot), FIXED_R, 'auto'))
        return out
    return cases


def v_fork_gate(rng, q):          # ro_gate_wait: the distance run's edges
    return [(f'v_distance {v:04X}', [(0xC1A9, v.to_bytes(2, 'little'))])
            for v in (0, 0x19F, 0x1A0, 0x1A1, 0xFFFF, rng.randrange(0x10000))]


def v_mark(rng, q):               # ro_arch_mark: v_fork_steer off, on, as the fork leaves it
    return [(f'v_fork_steer {v:02X}', [(0xC222, bytes([v])), (0xC247, bytes([rng.randrange(256)]))])
            for v in (0, 1, 0xFF, rng.randrange(256))]


def v_none(rng, q):
    return [('at random', [])] * (2 if q else 6)


def v_time_up(rng, q):            # ro_timeup_start, ro_timeup_step: the goal on or not, time left or not, the start's flags
    return [(f'v_objects_still {f}, v_goal {g}, v_time {t:02X}', [(0xC251, bytes([f])), (0xC242, bytes([g])),
                                                     (0xDE01, bytes([t]))])
            for f in (0, 1) for g in (0, 1) for t in (0, 1, 0x59)]


TIME_UP = bytes([0x9A, 0x60, 0, 0x50]) + bytes(27)    # (the time up's sign as ro_timeup_start leaves it: +1 to +31)


def c_logo(ram, rng, q, snaps):
    """ro_logo_step (ours): the demo's logo (slot 0, #37), where the attract flow
    has it (quick: 8 of its handshakes, else 80); and so by the states
    (v_state 2, 3, others), its frames (+27: 0, 1, #80, #FF, at random) and
    pictures (+1, the game's #F5-#F7: the sprite writer's domain)."""
    got = traced('attract', lambda r: r[0x300] == 0x37, 'logo')
    sel = got[::max(1, len(got) // (8 if q else 80))]
    out = [(f'attract handshake {h}', r, regs(rng, iy=0xC300), FIXED_R, None) for h, r in sel]
    for h, r in sel[:2 if q else 8]:
        for state in (2, 3, 0, 4, 5, 0x0B):
            for frames in (0, 1, 0x80, 0xFF, rng.randrange(256)) if not q else (0, 1):
                for pic in (0xF5, 0xF6, 0xF7):
                    r2 = poke(poke(poke(r, 0xC102, bytes([state])), 0xC300 + 27, bytes([frames])), 0xC301,
                              bytes([pic]))
                    out.append((f'attract handshake {h}, v_state {state:02X}, +27 {frames:02X}, +1 {pic:02X}', r2,
                                regs(rng, iy=0xC300), FIXED_R, None))
    return out


def c_logo_pictures(ram, rng, q, snaps):
    """ro_logo_step (ours) past the game's pictures: every +1 (quick: every 8th,
    #F4-#F8, #FE, #FF) at its frames' last (+27 0), in states 3 and #0B,
    from two of the attract flow's logo handshakes; the sprite table not
    compared (the sprite writer's: a picture not the logo's)."""
    got = traced('attract', lambda r: r[0x300] == 0x37, 'logo')
    out = []
    pics = range(256) if not q else sorted(set(range(0, 256, 8)) | {0xF4, 0xF5, 0xF6, 0xF7, 0xF8, 0xFE, 0xFF})
    for h, r in (got[0], got[len(got) // 2]):
        for state in (3, 0x0B):
            for pic in pics:
                r2 = poke(poke(poke(r, 0xC102, bytes([state])), 0xC300 + 27, b'\x00'), 0xC301, bytes([pic]))
                out.append((f'attract handshake {h}, v_state {state:02X}, +1 {pic:02X}', r2, regs(rng, iy=0xC300),
                            FIXED_R, None))
    return out


# --- the projection, the depth lists, the sprite output ---------------------------
SLOT_P = 0xC3C0                         # (a roadside slot, 7: the sprite output's and projection's cases')
LAYOUT_PICS = 248                       # (bank 3's layouts' table: pictures 1-247 its; 248-255 past it)
GAME_OVER = 0x9A                        # (its picture: the native's sat_out 27 lines lower, by design)


def layouts():
    """{picture: (rows, columns, y offset, x offset, tiles)}: bank 3's
    layouts (rehost.py's layouts_c6.bin, C6's from &4000), 1-247."""
    lay = open(os.path.join(NB, 'layouts_c6.bin'), 'rb').read()
    out = {}
    for p in range(1, LAYOUT_PICS):
        o = word(lay, 2 * p) - 0x4000
        r, c, yo, xo = lay[o:o + 4]
        out[p] = (r, c, yo, xo, lay[o + 4:o + 4 + r * c])
    return out


def sprite_xs(c, xo):
    """x at the sprite output's edges for c columns, the x offset xo: x's
    sign (#7F, #80); x0 (x + xo) at #C0 (the left's clip) and at 256 - 8k
    (a column's x past #FF); xr (x0 + 8 x (c - 1)) at #40 (the right's clip)
    and at 8k (a column's x under 0): each and +-1."""
    xs = {0, 1, 0x7F, 0x80, 0x81, 0xFF}
    for b in [0xC0, 0x40 - 8 * (c - 1)] + [-8 * k for k in range(c + 2)] + \
            [8 * k - 8 * (c - 1) for k in range(c + 2)]:
        for d in (-1, 0, 1):
            xs.add((b - xo + d) & 0xFF)
    return sorted(xs)


def sprite_case(ram, rng, pic, x, y, order, k=None):
    """The object at SLOT_P (picture, x, y; its other bytes at random), v_sprite_order
    (its order), the table's next places v_sat_y_next, v_sat_x_next (k entries on: the
    start's, or at random up to 24)."""
    if k is None:
        k = rng.choice((0, 0, rng.randrange(25)))
    slot = bytes([rng.randrange(256), pic, x, rng.randrange(256), y]) + bytes(rng.randrange(256) for _ in range(27))
    r = poke(poke(ram, SLOT_P, slot), 0xC20C, bytes([order]))
    r = poke(poke(r, 0xC117, (0xC600 + k).to_bytes(2, 'little')), 0xC119, (0xC680 + 2 * k).to_bytes(2, 'little'))
    return (f'picture {pic:02X}, x {x:02X}, y {y:02X}, v_sprite_order {order:02X}, {k} on', r, regs(rng, iy=SLOT_P),
            FIXED_R, None)


def c_sprite_out(ram, rng, q, snaps):
    """sat_out (ours: sprite_out.asm): every picture of the
    layouts (1-247, but GAME OVER's: its own) in both orders (v_sprite_order #FF, 0,
    and its bit 7 with others at random) at every x of its edges
    (sprite_xs), y at random, the table's places at the start or on; every
    x 0-255 for one picture of each columns and x offset (34 of them) in
    both orders; y at its edges (0, #F0, #FF, so that a row's y wraps);
    picture 0 (none).  Quick: the one picture of each columns and x offset
    at its edges, both orders (v_sprite_order's bit 7 with others at random)."""
    lay = layouts()
    groups = {}
    for p, (rows, c, yo, xo, tiles) in sorted(lay.items()):
        if p != GAME_OVER:
            groups.setdefault((c, xo), p)
    out = []
    orders = lambda: (0xFF, 0, rng.randrange(0x80, 0x100), rng.randrange(0x80))
    for p in (sorted(groups.values()) if q else [p for p in sorted(lay) if p != GAME_OVER]):
        rows, c, yo, xo, tiles = lay[p]
        for order in orders()[2:] if q else orders():
            for x in sprite_xs(c, xo):
                out.append(sprite_case(ram, rng, p, x, rng.randrange(256), order))
    for p in ([] if q else sorted(groups.values())):
        for order in (0xFF, 0):
            for x in range(256):
                out.append(sprite_case(ram, rng, p, x, rng.randrange(256), order))
    for p in sorted(groups.values())[::4 if q else 1]:
        rows, c, yo, xo, tiles = lay[p]
        for y in (0, 0xF0, 0xFF, -yo & 0xFF, (0xF0 - yo) & 0xFF, (0x100 - 16 * rows - yo) & 0xFF):
            out.append(sprite_case(ram, rng, p, rng.randrange(256), y, rng.choice((0xFF, 0))))
    for order in (0xFF, 0):
        out.append(sprite_case(ram, rng, 0, rng.randrange(256), rng.randrange(256), order))
    return out


def c_game_over(ram, rng, q, snaps):
    """sat_out (ours) on GAME OVER (picture #9A: the model's y 27 lower, by
    design, the slot's +4 not compared): both orders at every x of its
    edges and at random (quick: its edges, v_sprite_order #FF and 0)."""
    rows, c, yo, xo, tiles = layouts()[GAME_OVER]
    xs = sprite_xs(c, xo) + ([] if q else [rng.randrange(256) for _ in range(20)])
    return [sprite_case(ram, rng, GAME_OVER, x, rng.choice((0x50, rng.randrange(256))), order)
            for order in ((0xFF, 0) if q else (0xFF, 0, 0x80, 0x7F)) for x in xs]


def game_over_ram(ram):
    """The model's image of a GAME OVER case: its y (+4) 27 lower (the native's
    sat_out's GAME_OVER_DOWN)."""
    return poke(ram, SLOT_P + 4, bytes([(ram[SLOT_P + 4 - 0xC000] + 108 - 81) & 0xFF]))


def c_lists_put(ram, rng, q, snaps):
    """pl_add (ours): a slot (one of the 16, at random) into its depth's
    list: every depth (+10) 0-#2F, #30, #31, #7F, #80, #FF, by the list's
    count 0-8, #FF and at random (quick: 0, 6, 7 and one under 7), the
    list's other bytes at random."""
    out = []
    for d in list(range(0x30)) + [0x30, 0x31, 0x7F, 0x80, 0xFF]:
        for n in ((0, 6, 7, rng.randrange(6)) if q else list(range(9)) + [0xFF, rng.randrange(256)]):
            slot = 0xC300 + 32 * rng.randrange(16)
            r = poke(ram, slot + 10, bytes([d, rng.randrange(256)]))
            if d < 0x30:
                r = poke(r, 0xCE00 + 16 * d, bytes([n]) + bytes(rng.randrange(256) for _ in range(15)))
            out.append((f'slot {(slot - 0xC300) // 32}, +10 {d:02X}, count {n:02X}', r,
                        regs(rng, iy=slot), FIXED_R, None))
    return out


def lists_filled(ram, rng, objs, lay):
    """The 48 lists emptied, then objs [(slot, depth)] put in, in turn (as
    pl_add does: up to 7 a list), each slot's picture, x and y at random
    (a picture of the layouts), the table's ends its start's (ob_loop's)
    or on, v_sprite_order at random: the sprites 64 at most."""
    r = bytearray(ram)
    for d in range(0x30):
        r[0xE00 + 16 * d] = 0
    tiles, pics = 0, {}
    for slot, d in objs:
        n = r[0xE00 + 16 * d]
        if n >= 7:
            continue
        pic = pics.get(slot) or rng.randrange(1, LAYOUT_PICS)
        if pic == GAME_OVER:
            pic = 1
        if tiles + len(lay[pic][4]) > 64:
            continue
        tiles += len(lay[pic][4])
        if slot not in pics:            # (a slot twice: its picture, x and y the first's)
            pics[slot] = pic
            r[slot - 0xC000 + 1:slot - 0xC000 + 5] = bytes([pic, rng.randrange(256), rng.randrange(256),
                                                            rng.randrange(256)])
        r[0xE00 + 16 * d] = n + 1
        r[0xE00 + 16 * d + 2 * (n + 1):0xE00 + 16 * d + 2 * (n + 2)] = slot.to_bytes(2, 'little')
    k = rng.choice((0, 0, rng.randrange(64 - tiles + 1)))
    r[0x117:0x119] = (0xC600 + k).to_bytes(2, 'little')
    r[0x119:0x11B] = (0xC680 + 2 * k).to_bytes(2, 'little')
    r[0x20C] = rng.randrange(256)
    return bytes(r)


def c_lists_draw(ram, rng, q, snaps):
    """pl_sprites (ours): the lists filled (lists_filled): the demo race's
    objects at their depths (+10 under #30, a picture on: as ob_loop's
    steps leave them; quick: 4 handshakes, else 40); and 0-14 objects at
    random (the 16 slots, some twice, some in one list: quick 30 cases,
    else 400), each list's last put in drawn first; none (every list
    empty)."""
    lay = layouts()
    out = []
    for h, r in snaps[::max(1, len(snaps) // (4 if q else 40))]:
        objs = [(0xC300 + 32 * k, r[0x30A + 32 * k]) for k in range(16)
                if r[0x300 + 32 * k] & 0x7F and r[0x30A + 32 * k] < 0x30]
        out.append((f'attract handshake {h}, {len(objs)} objects', lists_filled(r, rng, objs, lay),
                    regs(rng), FIXED_R, None))
    for n in range(30 if q else 400):
        k = rng.randrange(15)
        objs = [(0xC300 + 32 * rng.randrange(16), rng.choice((rng.randrange(0x30), 0, 0x2F, 7)))
                for _ in range(k)]
        out.append((f'{k} objects at random ({n})', lists_filled(ram, rng, objs, lay), regs(rng), FIXED_R, None))
    out.append(('every list empty', lists_filled(ram, rng, [], lay), regs(rng), FIXED_R, None))
    return out


def lists_native(ram):
    """The image with the depth lists' slots (their words $C300-$C4FF) at
    their native places, as the native's pl_add puts them."""
    r = bytearray(ram)
    for d in range(0x30):
        for k in range(1, 8):
            a = 0xE00 + 16 * d + 2 * k
            w = word(r, a)
            if 0xC300 <= w < 0xC500:
                r[a:a + 2] = native(w).to_bytes(2, 'little')
    return bytes(r)


def tramp(target):
    """call target; ld ix,#5A5A; ret: where the routine may return from its
    caller (the projection off the screen: pop hl; ret), IX says which."""
    return bytes([0xCD, target & 0xFF, target >> 8, 0xDD, 0x21, 0x5A, 0x5A, 0xC9])


def c_project(label):
    """The projection (ours: project.asm): pr_car3, pr_car4 (the traffic's: x
    by the scale, math_mul16_signed), pr_roadside_left, pr_roadside_right (the roadside's: x by the offset),
    run from a trampoline (tramp: off the screen seen by IX); from the
    demo race's handshakes (quick: 1, else 4), v_depth_table at each shape's depth
    table and at random places in them (8, quick 2: any 96 bytes, each byte
    there a row and a scale or an offset), at every depth 0-#2F (+10;
    quick: 0, 1, #17, #2F and 4 at random); the row's middle (the scroll
    table's word for the row) as it is, at 0, #7F, #80, #FF, #100, #FF00,
    #FF80, at random, and so that x is #FF, #100, -1 or 0 (the screen's
    edges); the cars' x (+6, +7) EDGES16's and at random; and a depth
    table of its own (DEPTH_SYNTH: every row and scale or offset at its
    edges, 0-3, #7F-#81, #FE, #FF, at random; quick once each, else 6
    times) at a depth at random, the row's middle at its edges or at
    random."""
    car = label in ('pr_car3', 'pr_car4')

    def cases(ram, rng, q, snaps):
        dep = json.load(open(os.path.join(NB, 'course_map.json')))['depth']
        at0, depth = dep[0], bytes.fromhex(dep[1])
        tables = list(range(0, len(depth) - 95, 96))
        anyj = list(range(len(depth) - 95))
        out = []
        for h, r in snaps[len(snaps) // 3::max(1, len(snaps) // (1 if q else 4))][:1 if q else 4]:
            for j in tables + rng.sample(anyj, 2 if q else 8):
                for d in ((0, 1, 0x17, 0x2F) + tuple(rng.sample(range(0x30), 4)) if q else range(0x30)):
                    b0, b1 = depth[j + 2 * d], depth[j + 2 * d + 1]
                    y = (b0 & 0xFE) + (label == 'pr_car3') if car else b0
                    row = 0xCB00 + ((2 * y - 2) & 0xFF)
                    x = rng.choice(EDGES16 + (rng.randrange(0x10000),) * 3) if car else 0
                    if car:
                        sx = x - 0x10000 if x & 0x8000 else x
                        sc = (b1 - 0x100 if b1 & 0x80 else b1) - 0x7F
                        add = (0x80 - ((sx * sc) >> 8)) & 0xFFFF
                    elif label == 'pr_roadside_left':
                        add = b1 - 0x100 if b1 & 0x80 else b1
                    else:
                        e = -b1 & 0xFF
                        add = e + (0x100 if e < 0x80 else 0)
                    kind = rng.choice(('as', 0, 0x7F, 0x80, 0xFF, 0x100, 0xFF00, 0xFF80, 'random',
                                       0xFF - add, 0x100 - add, -1 - add, -add))
                    r2 = poke(r, 0xC1B5, (at0 + j).to_bytes(2, 'little'))
                    r2 = poke(r2, SLOT_P + 10, bytes([d, rng.randrange(256)]))
                    r2 = poke(r2, SLOT_P + 6, x.to_bytes(2, 'little'))
                    if kind == 'random':
                        r2 = poke(r2, row, rng.randrange(0x10000).to_bytes(2, 'little'))
                    elif kind != 'as':
                        r2 = poke(r2, row, (kind & 0xFFFF).to_bytes(2, 'little'))
                    ix = rng.randrange(0x5A5A)
                    out.append((f'handshake {h}, table +{j:X}, +10 {d:02X} ({b0:02X} {b1:02X}), x {x:04X}, '
                                f'the row\'s middle {kind if isinstance(kind, str) else "%04X" % (kind & 0xFFFF)}',
                                r2, regs(rng, iy=SLOT_P, ix=ix), FIXED_R, 'auto'))
        h, r = snaps[len(snaps) // 3]
        b0s = (0, 1, 2, 3, 0x7F, 0x80, 0x81, 0xFE, 0xFF)
        b1s = (0, 1, 0x7E, 0x7F, 0x80, 0x81, 0xFE, 0xFF)
        for b0 in b0s + (rng.randrange(256),):
            for b1 in b1s + (rng.randrange(256),):
                for _ in range(1 if q else 6):
                    d = rng.randrange(0x30)
                    table = bytearray(rng.randrange(256) for _ in range(96))
                    table[2 * d:2 * d + 2] = bytes([b0, b1])
                    y = (b0 & 0xFE) + (label == 'pr_car3') if car else b0
                    row = 0xCB00 + ((2 * y - 2) & 0xFF)
                    x = rng.choice(EDGES16 + (rng.randrange(0x10000),) * 3) if car else 0
                    mid = rng.choice((0, 0x7F, 0x80, 0xFF, 0x100, 0xFF00, 0xFF80, rng.randrange(0x10000)))
                    r2 = poke(poke(r, DEPTH_SYNTH, bytes(table)), 0xC1B5, DEPTH_SYNTH.to_bytes(2, 'little'))
                    r2 = poke(poke(r2, SLOT_P + 10, bytes([d, rng.randrange(256)])), SLOT_P + 6,
                              x.to_bytes(2, 'little'))
                    r2 = poke(r2, row, mid.to_bytes(2, 'little'))
                    out.append((f'handshake {h}, a table of its own, +10 {d:02X} ({b0:02X} {b1:02X}), x {x:04X}, '
                                f'the row\'s middle {mid:04X}', r2, regs(rng, iy=SLOT_P, ix=rng.randrange(0x5A5A)),
                                FIXED_R, 'auto'))
        return out
    return cases


def arches(rng, r):
    """Slots 5-10 at random: arches (#1E) of a size 0-9 or none, others."""
    for k in range(6):
        a = 0xC3A0 + 32 * k
        r = poke(r, a, bytes([rng.choice((0x1E, 0x1E, 0, 5, 0x0C, 0x9E)), rng.choice((0, 1, 2, 9, rng.randrange(10)))]))
    return r


def arch_on_expected(ram, game):
    """ro_gate_or_arches's glue's arch_on (objects.asm: arch_tiles with no gate, v_gate_size
    0; else gate_none's 0): with the arches on (v_arches_on) a bit for each size
    2-9 of slots 5-10's arches (#1E, size +1), else 0; and with no gate
    arch_pp (the tulips' design on stage 12, v_stage, else the town's); the
    native's against them."""
    want = 0
    if not ram[0x223] and ram[0x247]:
        for k in range(6):
            t, size = ram[0x3A0 + 32 * k], ram[0x3A1 + 32 * k]
            if t == 0x1E and size >= 2:
                want |= 1 << (size - 2) & 0xFF
    got = game.c.read_ram(game.sym['arch_on'], 1)[0]
    out = [] if got == want else [f'arch_on {got:02X}, the arches\' {want:02X}']
    if not ram[0x223]:                  # (arch_pp, the arches' design: the tulips' on stage 12, else the town's)
        pp = int.from_bytes(game.c.read_ram(game.sym['arch_pp'], 2), 'little')
        if pp != game.sym['arch_tulips' if ram[0x1F6] == 12 else 'arch_town']:
            out.append(f'arch_pp {pp:04X} on stage {ram[0x1F6]}')
    return out


def c_gate_flags(ram, rng, q, snaps):
    """ro_gate_or_arches, ro_masks_again (ours): the gate's flags, from race handshakes (the
    timeup and goal flows'; quick: 4, else 40) as they are; and by the
    gate's size (v_gate_size 0, 1, 2, 8), the arches on (v_arches_on) or not, slots
    5-10 arches of every size or none (v_masks_redo and v_arch_size1 before at random);
    an arch in each of slots 5-10 alone (size 1; 2-9, on stage 12: the
    tulips' design); ro_gate_or_arches's arch_on and arch_pp against the arches' and
    the stage's (arch_on_expected)."""
    out = []
    for fl in ('timeup', 'goal'):
        got = traced(fl, lambda r: r[0x102] == 0x0B, 'race')
        for h, r in got[::max(1, len(got) // (2 if q else 20))]:
            out.append((f'{fl} handshake {h}', r, regs(rng), FIXED_R, 'auto'))
    for k in range(2 if q else 6):
        h, r = race_base(snaps, k)
        for size in (0, 1, 2, 8):
            for on in (0, 0xFF):
                for _ in range(2 if q else 6):
                    r2 = poke(poke(arches(rng, r), 0xC223, bytes([size])), 0xC247, bytes([on]))
                    r2 = poke(poke(r2, 0xC1B7, bytes([rng.randrange(256)])), 0xC252, bytes([rng.choice((0, 0xFF))]))
                    out.append((f'timeup handshake {h}, v_gate_size {size}, v_arches_on {on:02X}', r2, regs(rng), FIXED_R,
                                'auto'))
    h, r = race_base(snaps, 0)
    for k in range(6):
        for size in (1, rng.randrange(2, 10)):
            r2 = r
            for j in range(6):
                r2 = poke(r2, 0xC3A0 + 32 * j, bytes([0x1E, size]) if j == k else b'\x00\x00')
            r2 = poke(poke(poke(r2, 0xC223, b'\x00'), 0xC247, b'\xFF'), 0xC1B7, b'\x00')
            if size > 1:                # (the stage: the town's arches, the tulips' on stage 12)
                r2 = poke(r2, 0xC1F6, b'\x0C')
            out.append((f'timeup handshake {h}, an arch of size {size} in slot {5 + k} alone'
                        + (', stage 12' if size > 1 else ''), r2, regs(rng), FIXED_R, 'auto'))
    return out


def c_lights(ram, rng, q, snaps):
    """cd_lights (ours: countdown.asm): the lights (v_lights: L lit, H the frames
    to the next): every L at its frames' last (H 1) and at others, every H
    on L 0-5, the first light's song by every choice (v_music_choice), the sound's
    command (v_sound_cmd) before at random."""
    out = []

    def one(lit, frames, choice):
        r = poke(ram, 0xC1F4, bytes([lit, frames]))
        r = poke(poke(r, 0xDE2D, bytes([choice])), 0xC000, bytes([rng.randrange(256)]))
        out.append((f'v_lights {frames:02X}{lit:02X}, v_music_choice {choice:02X}', r, regs(rng), FIXED_R, None))
    for lit in range(256) if not q else (0, 1, 2, 3, 4, 5, 0x7F, 0x80, 0xFF):
        for frames in (1, 0, 2, 60):
            one(lit, frames, rng.randrange(256))
    for frames in range(256) if not q else (0, 1, 2, 0x3C, 0x7F, 0x80, 0xFF):
        for lit in range(6):
            one(lit, frames, rng.randrange(256))
    for choice in range(256) if not q else range(0, 256, 17):
        one(0, 1, choice)
    return out


FLAGMAN = 0xC300                        # (slot 0: the flagman's, from the race's start)


def c_flagman(ram, rng, q, snaps):
    """cd_flagman (ours: countdown.asm): the flagman (type #0E in slot 0, #0D
    in slot 5 a few), its parts' fields as the game keeps them (its
    contract): the flag down (iy+18's bits 0-3 0) and up (1) by every
    light count (v_lights's L), waving (3, or 11) by its picture 1-6, count
    1-5, the next count's place 0, 2 or 4 and frames 0-7, a pause (7) by its
    picture 8 or 9, count 1-3, place 1, 3 or 5 and frames 0-7, done (15);
    iy+18's bits 4-7 and the slot's other bytes at random (no part of
    them); quick, every part's edges."""
    out = []

    def one(flags, pic, place, count, tick, lit, slot=FLAGMAN, kind=0x0E):
        body = bytearray(rng.randrange(256) for _ in range(32))
        body[0], body[1], body[18] = kind, pic, flags | rng.randrange(16) << 4
        body[20], body[26], body[27] = place, count, tick
        r = poke(poke(ram, slot, bytes(body)), 0xC1F4, bytes([lit, rng.randrange(256)]))
        out.append((f'slot {slot:04X} {kind:02X}: iy+18 {body[18]:02X}, picture {pic:02X}, place {place}, '
                    f'count {count}, frames {tick}, lights {lit}', r, regs(rng, iy=slot), FIXED_R, None))
    for flags in (0, 1):
        for lit in range(256) if not q else (0, 1, 2, 3, 4, 5, 0xFF):
            one(flags, rng.randrange(256), rng.randrange(256), rng.randrange(256), rng.randrange(256), lit)
    for pic in range(1, 7):
        for count in range(1, 6) if not q else (1, 2, 5):
            for place in (0, 2, 4):
                for tick in range(8) if not q else (0, 1, 7):
                    one(rng.choice((3, 11)), pic, place, count, tick, rng.randrange(256))
    for pic in (8, 9):
        for count in range(1, 4):
            for place in (1, 3, 5):
                for tick in range(8) if not q else (0, 1, 7):
                    one(7, pic, place, count, tick, rng.randrange(256))
    for _ in range(4 if q else 16):
        one(15, 0x0A, 6, 0xFF, rng.randrange(8), rng.randrange(256))
    for flags, pic, place, count in ((0, 0, 0, 0), (1, 7, 0, 0), (3, 6, 0, 1), (7, 9, 5, 1), (7, 9, 1, 1)):
        one(flags, pic, place, count, 0, 4, 0xC3A0, 0x0D)
    return out


ENDINGS = (('goal_LLLL', 0x0A), ('goal_LRLL', 0x0B), ('goal', 0x0C), ('goal_RRLR', 0x0D), ('goal_RRRR', 0x0E))
_TRACED = {}
NB = None                               # (the build's directory: main's, the goal flows' traces there)


def traced(fl, want, key):
    """A goal flow's handshakes (snapshots) for which want(ram), once."""
    if (fl, key) not in _TRACED:
        _TRACED[fl, key] = snapshots(os.path.join(NB, f'flow_{fl}.flow'), want)
    return _TRACED[fl, key]


def c_goal(ram, rng, q, snaps):
    """goal_step (ours: goal.asm): the goal, from the goal flows' races past
    their goals (v_goal not 0), as they are; and by every part (v_goal 0-7,
    #80, #FF) with its inputs poked, each edge of each: the sprites' stream
    (v_stream_queue 0, 1, #FF), the bonus done or not (v_bonus 0, 1) by v_demo_glide 0-2, the
    car's speed (v_speed) at each part's limits, the last stage (v_stage) each
    ending's; the time left's frames (v_second_frames: every byte; quick, its edges)
    and seconds; the other inputs at random."""
    out = []
    for fl, stage in ENDINGS:
        got = traced(fl, lambda r: r[0x102] == 0x0B and r[0x242], 'goal')
        for h, r in got[::max(1, len(got) // (6 if q else 60))]:
            out.append((f'{fl} handshake {h}, v_goal {r[0x242]}', r, regs(rng), FIXED_R, None))
    base = traced('goal', lambda r: r[0x102] == 0x0B and r[0x242], 'goal')[0][1]
    speeds = (0, 1, 2, 99, 100, 101, 149, 150, 151, 0x100, 0x7FFF, 0x8000, 0xFFFF)
    for part in (0, 1, 2, 3, 4, 5, 6, 7, 0x80, 0xFF):
        for stream in (0, 1, 0xFF):
            for done in (0, 1):
                for c in (0, 1, 2):
                    for speed in speeds:
                        for stage in range(0x0A, 0x0F):
                            if q and (stream, done, c, speed, stage) != (0, 0, 1, 0, 0x0A) and \
                                    (stream, done, c, stage) != (0, 0, 1, 0x0A) and \
                                    (stream, done, c, speed) != (0, 0, 1, 0) and (speed, stage) != (0, 0x0A):
                                continue        # (quick: each edge alone)
                            r = poke(base, 0xC242, bytes([part]))
                            r = poke(r, 0xC122, bytes([stream]))
                            r = poke(r, 0xDE01, bytes([rng.randrange(256), rng.randrange(256)]))
                            r = poke(r, 0xC24E, bytes([done]))
                            r = poke(r, 0xC24C, bytes([c]))
                            r = poke(r, 0xC14A, speed.to_bytes(2, 'little'))
                            r = poke(r, 0xC1F6, bytes([stage]))
                            out.append((f'v_goal {part:02X}, v_stream_queue {stream:02X}, v_bonus {done}, v_demo_glide {c}, v_speed '
                                        f'{speed}, v_stage {stage:02X}', r, regs(rng), FIXED_R, None))
    for frames in range(256) if not q else (0, 1, 5, 6, 11, 12, 59, 60, 0x7F, 0x80, 0xFF):
        r = poke(poke(base, 0xC242, b'\x02'), 0xC122, b'\x00')
        r = poke(r, 0xDE01, bytes([rng.randrange(256), frames]))
        out.append((f'v_goal 2, v_second_frames {frames}', r, regs(rng), FIXED_R, None))
    return out


def c_mover(ram, rng, q, snaps):
    """en_mover (ours: goal.asm): the endings' slots as the flows
    have them (state #13: each of slots 0-3), with HL its callers' (#0050,
    #FFB0, #0028) or at random; and poked: y (+2, +3) every high byte's
    edges, the frames (+27) 0, 1, 7, #80, #FF, the picture (+1) +19's, the
    next, others."""
    out = []
    for fl, stage in ENDINGS:
        got = traced(fl, lambda r: r[0x102] == 0x13, 'end')
        for h, r in got[::max(1, len(got) // (3 if q else 30))]:
            for slot in range(4):
                at = 0xC300 + 0x20 * slot
                hl = rng.choice((0x0050, 0xFFB0, 0x0028, rng.randrange(0x10000)))
                out.append((f'{fl} handshake {h}, slot {slot}, HL {hl:04X}', r, regs(rng, iy=at, hl=hl), FIXED_R,
                            None))
    base = traced('goal', lambda r: r[0x102] == 0x13, 'end')[0][1]
    for k in range(60 if q else 600):
        at = 0xC300 + 0x20 * rng.randrange(4)
        alt = rng.choice((0xC2, 0xCD, 0xDC, 0xE5, 0xE3, 0xFF, 0x00, rng.randrange(256)))
        pic = rng.choice((alt, (alt + 1) & 0xFF, (alt - 1) & 0xFF, rng.randrange(256)))
        frames = rng.choice((0, 1, 7, 0x80, 0xFF, rng.randrange(256)))
        y = rng.choice((0, 0x00B0, 0xFF50, 0xFFFF, 0x7FB0, 0x8000, rng.randrange(0x10000)))
        hl = rng.choice((0x0050, 0xFFB0, 0x0028, rng.randrange(0x10000)))
        r = poke(base, at + 1, bytes([pic]))
        r = poke(r, at + 2, bytes([y >> 8, y & 0xFF]))
        r = poke(r, at + 19, bytes([alt]))
        r = poke(r, at + 27, bytes([frames]))
        out.append((f'slot {(at - 0xC300) // 0x20}, y {y:04X}, HL {hl:04X}, +1 {pic:02X}, +19 {alt:02X}, +27 '
                    f'{frames:02X}', r, regs(rng, iy=at, hl=hl), FIXED_R, None))
    return out


# the endings' objects: (type, its slot, the endings it is in), by its handler
OBJECTS = {'en_car_start': (0x1F, 1, 'BCDE'), 'en_car_step': (0x20, 1, 'BCDE'), 'en_a_folk_start': (0x21, 0, 'A'), 'en_a_folk_step': (0x22, 0, 'A'),
           'en_a_blonde_start': (0x23, 1, 'A'), 'en_a_blonde_step': (0x24, 1, 'A'), 'en_a_girl_start': (0x25, 2, 'A'), 'en_a_girl_step': (0x26, 2, 'A'),
           'en_a_driver_start': (0x27, 3, 'A'), 'en_a_driver_step': (0x28, 3, 'A'), 'en_b_smoke_start': (0x29, 0, 'B'), 'en_b_smoke_step': (0x2A, 0, 'B'),
           'en_b_panels_start': (0x2B, 1, 'B'), 'en_b_panels_step': (0x2C, 1, 'B'), 'en_c_driver_start': (0x2D, 1, 'C'), 'en_c_driver_step': (0x2E, 1, 'C'),
           'en_c_farmer_start': (0x2F, 0, 'C'), 'en_c_farmer_step': (0x30, 0, 'C'), 'en_cde_blonde_step': (0x31, 2, 'CDE'), 'en_de_driver_start': (0x32, 1, 'DE'),
           'en_de_driver_step': (0x33, 1, 'DE'), 'en_de_girl_start': (0x34, 0, 'DE'), 'en_de_girl_step': (0x35, 0, 'DE')}


def turns(r, nxt, at):
    """Whether the handshake after r (nxt) shows a turn of the slot at at
    (not its moves and frames alone): its fields but y, x, the speed and the
    frames (+2-+5, +14, +15, +27), another slot's type, v_ending_car_on, v_car_flags (slot
    1's flags), the timer set (v_screen_timer up)."""
    a = at - 0xC000
    if any(r[a + k] != nxt[a + k] for k in range(32) if k not in (2, 3, 4, 5, 14, 15, 27)):
        return True
    if any(r[0x300 + 0x20 * k] != nxt[0x300 + 0x20 * k] for k in range(4)):
        return True
    return any(r[k] != nxt[k] for k in (0x250, 0x332)) or word(nxt, 0x10E) > word(r, 0x10E)


# per handler, what it tests that another slot (or its own first step) sets
# in the same frame, so no handshake shows it before, and a state no turn
# shows (its last picture held): each a set of pokes (an address, or its
# slot's offset under #20; the value)
def _pokes(a, *values):
    return tuple(((a, v),) for v in values)


OBJ_POKES = {'en_a_folk_step': _pokes(0xC341, 0xCF, 0xCE) + _pokes(0xC364, 0x97, 0x98), 'en_a_blonde_step': _pokes(0xC341, 0xCF),
             'en_a_driver_step': _pokes(4, 0x97, 0x98) + _pokes(0xC301, 0xD5),
             'en_b_smoke_step': _pokes(0xC320, 0x20, 0x2B) + _pokes(1, 0xD6, 0xD8), 'en_b_panels_step': _pokes(1, 3, 4),
             'en_c_driver_step': _pokes(0xC301, 0xDE, 0xE0, 0xDB), 'en_c_farmer_start': _pokes(0xC321, 0xCB),
             'en_c_farmer_step': _pokes(0xC321, 0xCC) + _pokes(2, 0x6B, 0x6C),
             'en_cde_blonde_step': _pokes(18, 0) + _pokes(0xC301, 0xE7) + (((1, 0xF1), (27, 0)), ((1, 0xF0), (27, 0))),
             'en_de_driver_step': _pokes(0xC302, 0x5F, 0x60, 0x7F, 0x80) + _pokes(0xC301, 0xE8),
             'en_de_girl_start': _pokes(0xC321, 0xC9), 'en_car_step': _pokes(0xC1F6, 0x0B, 0x0C, 0x0D, 0x0E)}


def c_object(label):
    """An ending's object (ours: goal.asm): its slot at every handshake of
    its endings (the goal flows' traces, state #13) where it is the type
    (quick: those before a turn of it, its parts' first two, a dozen
    more), and those with each of OBJ_POKES's sets; a type its start makes
    before the first (goal_ending_start's) as each ending's first handshake with it
    poked so."""
    kind, slot, ends = OBJECTS[label]
    at = 0xC300 + 0x20 * slot

    def cases(ram, rng, q, snaps):
        out, poked = [], []
        for fl, stage in ENDINGS:
            if 'ABCDE'[stage - 0x0A] not in ends:
                continue
            got = traced(fl, lambda r: r[0x102] == 0x13, 'end')
            nxt = {h: r for h, r in got}
            mine = [(h, r) for h, r in got if r[at - 0xC000] & 0x7F == kind]
            some = set(h for h, _ in mine[::max(1, len(mine) // 12)])
            phases = {}                 # (each part of it: its flags' first two handshakes)
            for h, r in mine:
                hs = phases.setdefault(r[at - 0xC000 + 18], [])
                hs += [h][:2 - len(hs)]
            some |= set(h for hs in phases.values() for h in hs)
            out += [(f'{fl} handshake {h}', r, regs(rng, iy=at), FIXED_R, None) for h, r in mine
                    if not q or h in some or (h + 1 in nxt and turns(r, nxt[h + 1], at))]
            for pokes in OBJ_POKES.get(label, ()):
                for h, r in mine:
                    if h in some:
                        for a, v in pokes:
                            r = poke(r, a if a > 0x20 else at + a, bytes([v]))
                        out.append((f'{fl} handshake {h}, ' + ', '.join(f'${a if a > 0x20 else at + a:04X} {v:02X}'
                                    for a, v in pokes) + ' poked', r, regs(rng, iy=at), FIXED_R, None))
            poked.append((f'{fl} handshake {got[0][0]}, type {kind:02X} poked', poke(got[0][1], at, bytes([kind])),
                          regs(rng, iy=at), FIXED_R, None))
        return out or poked
    return cases



# --- the object loop, a slot cleared ----------------------------------------------
ROADSIDE = set(range(5, 0x0D)) | {0x1C, 0x1D, 0x1E}   # (the roadside objects' types: the spawner's slots 5-10,
                                        # each step by IY alone)
SIGN = 0x19                             # (the time up's sign, GAME OVER, picture #9A in slot 0: the
                                        # native's sat_out 27 lines lower, by design; the flows' always so)


def loop_images(q, snaps):
    """[(what, RAM, stage)]: the states that run the object loop (ob_loop),
    from the flows' handshakes: the attract flow's title card (the logo,
    v_slots #37: states 2 and 3) and demo race (5), the timeup flow's
    countdown (9), race (#0B), time up (#0D) and map (#0F), each goal
    flow's race, its goal (v_goal not 0) and its ending (#13): quick 1-4 of
    each, else ten times as many; a stage's lists where the race's objects
    may be (the stage the image's v_object_list names, if any: 'auto'; the title
    card's after the demo race too), none on the map and the ending (the
    ranking's page theirs)."""
    out = []

    def take(fl, got, k, stage, what):
        for h, r in got[::max(1, len(got) // (k if q else 10 * k))][:k if q else 10 * k]:
            out.append((f'{fl} handshake {h}, {what}', r, stage))
    take('attract', traced('attract', lambda r: r[0x300] == 0x37, 'logo'), 2, 'auto', 'the title card')
    take('attract', snaps, 4, 'auto', 'the demo race')
    take('timeup', traced('timeup', lambda r: r[0x102] == 9, 'countdown'), 2, 'auto', 'the countdown')
    take('timeup', traced('timeup', lambda r: r[0x102] == 0x0B, 'race'), 4, 'auto', 'the race')
    take('timeup', traced('timeup', lambda r: r[0x102] == 0x0D, 'time up'), 2, 'auto', 'the time up')
    take('timeup', traced('timeup', lambda r: r[0x102] == 0x0F, 'map'), 1, None, 'the map')
    for fl, _ in ENDINGS:
        take(fl, traced(fl, lambda r: r[0x102] == 0x0B, 'race'), 1, 'auto', 'the race')
        take(fl, traced(fl, lambda r: r[0x102] == 0x0B and r[0x242], 'goal'), 1, 'auto', 'the goal')
        take(fl, traced(fl, lambda r: r[0x102] == 0x13, 'end'), 1, None, 'the ending')
    return out


def over(r):
    """The time up's sign (GAME OVER) in a slot."""
    return any(r[0x300 + 32 * k] & 0x7F == SIGN for k in range(16))


def c_objloop(sign):
    """ob_loop (ours: objloop.asm): the object loop, from the game's states
    that run it (loop_images) as they are; and from one image of each of
    those (quick: the demo race's, the timeup flow's race's, the goal
    flow's goal's, its ending's), each slot emptied in turn (+0 0; quick:
    slots 0, 1, 15 and one at random), each as #80 (bit 7 alone: none;
    quick: slot 0 and one at random), each slot past the first emptied
    (only slot 0's object), a random half emptied (quick 1, else 4 times)
    and every slot empty; and a roadside object of the image's (its last
    in slots 5-10, the spawner's) copied into each of slots 11-15 (quick:
    15), which the game never fills, and into all five; R the game's
    (FIXED_R), the registers at random.
    sign: the images with the time up's sign (GAME OVER; its row's: the
    model's y 27 lower, by design), else those without."""
    def cases(ram, rng, q, snaps):
        imgs = [(w, r, st) for w, r, st in loop_images(q, snaps) if over(r) == sign]
        out = [(w, r, regs(rng), FIXED_R, st) for w, r, st in imgs]
        firsts = {}
        for w, r, st in imgs:
            firsts.setdefault(w.split(' handshake')[0] + w.split(',')[-1], (w, r, st))
        bases = list(firsts.values())
        if q:
            bases = bases[:2] if sign else [b for b in bases if b[0].endswith(('demo race', 'the race'))][:2] + \
                [b for b in bases if b[0].endswith(('the goal', 'the ending'))][:2]
        for w, r, st in bases:
            slots = range(16) if not q else sorted({0, 1, 15, rng.randrange(16)})
            for k in slots:
                if sign and k == 0:
                    continue            # (the sign's own slot: its row's design)
                out.append((f'{w}, slot {k} empty', poke(r, 0xC300 + 32 * k, b'\x00'), regs(rng), FIXED_R, st))
            for k in range(16) if not q else sorted({0, rng.randrange(16)}):
                if sign and k == 0:
                    continue
                out.append((f'{w}, slot {k} #80', poke(r, 0xC300 + 32 * k, b'\x80'), regs(rng), FIXED_R, st))
            r1 = r
            for k in range(1, 16):
                r1 = poke(r1, 0xC300 + 32 * k, b'\x00')
            out.append((f'{w}, slot 0 alone', r1, regs(rng), FIXED_R, st))
            for n in range(1 if q else 4):
                r1, gone = r, []
                for k in range(1 if sign else 0, 16):
                    if rng.randrange(2):
                        r1, gone = poke(r1, 0xC300 + 32 * k, rng.choice((b'\x00', b'\x80'))), gone + [k]
                out.append((f'{w}, slots {",".join(map(str, gone))} empty', r1, regs(rng), FIXED_R, st))
            if not sign:
                r1 = r
                for k in range(16):
                    r1 = poke(r1, 0xC300 + 32 * k, b'\x00')
                out.append((f'{w}, every slot empty', r1, regs(rng), FIXED_R, st))
            ro = [k for k in range(5, 11) if r[0x300 + 32 * k] & 0x7F in ROADSIDE]
            if ro:                      # (slots 11-15, the game's never: a roadside object there)
                obj = bytes(r[0x300 + 32 * ro[-1]:0x320 + 32 * ro[-1]])
                r1 = r
                for k in range(11, 16) if not q else (15,):
                    out.append((f'{w}, slot {ro[-1]}\'s object in slot {k} too', poke(r, 0xC300 + 32 * k, obj),
                                regs(rng), FIXED_R, st))
                    r1 = poke(r1, 0xC300 + 32 * k, obj)
                if not q:
                    out.append((f'{w}, slot {ro[-1]}\'s object in slots 11-15 too', r1, regs(rng), FIXED_R, st))
        return out
    return cases


def objloop_ram(ram):
    """The model's image of a GAME OVER case: the sign's y (+4) 27 lower (the
    native's sat_out's GAME_OVER_DOWN)."""
    assert ram[0x300] == SIGN and ram[0x301] == GAME_OVER, 'the sign not GAME OVER in slot 0'
    return poke(ram, 0xC304, bytes([(ram[0x304] + 108 - 81) & 0xFF]))


def c_slot_clear(ram, rng, q, snaps):
    """ob_slot_clear (ours: objloop.asm): each slot (quick: 0, 5, 15 and one at
    random) of the game's states' images (loop_images: quick the demo
    race's, the goal flow's ending's, else one of each state), as it is;
    and a slot at random of the demo race's image with its 32 bytes at
    random (quick 16, else 160 times); IY the slot, the registers at
    random."""
    out = []
    firsts = {}
    for w, r, st in loop_images(True, snaps):
        firsts.setdefault(w.split(' handshake')[0] + w.split(',')[-1], (w, r))
    bases = list(firsts.values())
    if q:
        bases = [b for b in bases if b[0].endswith(('demo race', 'the ending'))][:2]
    for w, r in bases:
        for k in range(16) if not q else sorted({0, 5, 15, rng.randrange(16)}):
            at = 0xC300 + 32 * k
            out.append((f'{w}, slot {k}', r, regs(rng, iy=at), FIXED_R, None))
    for n in range(16 if q else 160):
        at = 0xC300 + 32 * rng.randrange(16)
        out.append((f'slot {(at - 0xC300) // 32} at random ({n})', poke(ram, at, bytes(rng.randrange(256)
                    for _ in range(32))), regs(rng, iy=at), FIXED_R, None))
    return out


def slots_place(v, game):
    """IY at the object loop's end (v_slots + #200: past the slots, v_slots_end's
    next) natively."""
    return (v - 0xC300 + native(0xC300)) & 0xFFFF


def sat_place(v, game):
    """HL at the object loop's end (v_sat_y_next's: into the sprite table) natively."""
    return (v - 0xC600 + game.sat) & 0xFFFF




# per routine: the reference's label, the native's, what it is, its cases (the
# background RAM, a seeded Random, quick, the demo race's handshakes); the
# registers given pointing into the pages (given, and compared, at their
# native places), those it gives back pointing there (compared so); the
# registers not compared, each with why (a, f, f53: F's bits but 5 and 3,
# bc, de, hl, ix, iy); the native's own scratch the routine may change
# (labels, bytes); the pages' bytes that are the logic's display (display:
# from, to), which logic_spec.py's models leave out (two natives' compared
# whole: projection); sets: the graphics' set the routine asks
# (tile_script, gfx_set) compared by its script (the set asked: the
# reference's), C6 changed only at sets_c6's places, the set request's own
Routine = collections.namedtuple('Routine', 'ref_name native what cases ptrs outs skip allow display sets expect tramp '
                                  'ram_in native_in scrub disc')


def routine(ref_name, native_label, what, cases, ptrs=(), outs=(), skip=None, allow=(), display=(), sets=False,
            expect=None, tramp=False, ram_in=None, native_in=None, scrub=(), disc=False):
    """expect: (the case's image, the game after its run) -> differences of
    a native variable the routine's glue makes, against what the image
    says it must be (none of the reference's to compare by).  tramp: each called
    through a trampoline (tramp(): a routine that may return from its
    caller).  ram_in: the case's image -> the model's, the image
    logic_spec.py's model is given (a difference by design: GAME OVER's
    y); native_in: -> the native's (its pointers at
    their native places: the depth lists' slots); scrub: [(a native place,
    bytes)] put there after the image (the native's own state the routine
    must set: gs_flat_road's v_depth_table and depth_buf, which the image's translation
    gives as they must be after).  disc: a routine whose cases read the
    disc (gs_step's graphics sets, their parts; a stage's lists): the
    head put back on the base's track after each (Game.home),
    the machine booted anew after one that never ended (Game.reboot), so
    that no case's reads depend on what the cases (and mutants) before it
    left.  ptrs: a register that points into the pages, or a pair (it, a
    function of the logic's value and the Game giving the native's: a place
    of the native's own)."""
    return Routine(ref_name, native_label, what, cases, ptrs, outs, skip or {}, allow, display, sets, expect, tramp, ram_in,
                   native_in, scrub, disc)


CONTRACT = {'f': 'the contract\'s: no caller reads the flags it leaves'}
AF_ = 'math_mul16\'s scratch (as course.py\'s MUL_NATIVE\'s was): the logic keeps nothing in AF\' across a call, the ' \
      'interrupt its own (sprites.asm snd_irq_tick)'
MUL = dict(CONTRACT, af_=AF_)
OBJ_SKIP = dict(dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'the native\'s sat_out (the sprite writer) '
                              'leaves its own: ob_loop, the one caller, keeps BC on the stack, loads DE and HL '
                              'before it uses them'),
                **dict.fromkeys(('af_', 'bc_', 'de_', 'hl_'), 'the sprite writer\'s (sat_out, sat_out\'s) across its '
                                'exx: nothing keeps the shadow set across the object loop'))
OBJ_LOOP = 'ob_loop, the one caller, keeps BC on the stack and loads DE and HL before it uses them'
TRAFFIC_SKIP = dict(dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), OBJ_LOOP + ' (here pointers into the pages, or off '
                                  'the road the image\'s data, at another place in each)'),
                    af_='through math_mul16 (the touch\'s, tc_touch): ' + AF_)
RO_WHAT = {'ro_sign_left': 'signs on the left (types 5-7)', 'ro_sign_right': 'signs on the right (type 8)',
           'ro_grid_left': 'start grid\'s left cars (type 9)', 'ro_grid_right': 'start grid\'s right cars (type $0A)',
           'ro_checkpoint': 'checkpoint\'s gate (type $0C)', 'ro_arch_step': 'arches (type $1E)'}
RO_SKIP = dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), OBJ_LOOP)
JOB12 = 'the race loop\'s end\'s (race.asm race_loop\'s rl_done, course_loop\'s too), its one caller: spawn_traffic next ' \
        'loads its own, then v_fork the fork\'s end through HL'
ROW_IMMEDIATES = ('lu_row', 'lc_row', 'rl_row')
OBJ_ALLOW = tuple((k + '+1', 2) for k in ROW_IMMEDIATES)   # (the sprite writer's: sprite_out.asm's rows'
                                        # first x and shown, the immediates of its loops' ld bc, a sprite's own)
SAT_SKIP = dict(dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'its callers\' (the objects\' handlers\' jp sat_out: back '
                              'to ob_loop, which keeps BC on the stack and loads A, DE and HL before it uses them; '
                              'pl_sprites\'s pl_draw pops BC and HL; states.asm\'s rk_entries pops HL and DE): HL v_sat_y_next\'s '
                              '(v_sat_y_next compared)'),
                **dict.fromkeys(('af_', 'bc_', 'de_', 'hl_'), 'the sprite writer\'s across its exx (its '
                                'right to left rows its AF\' too): nothing keeps the shadow set across it'))
LISTS_PUT = 'its callers\' (the objects\' steps\' jp pl_add, back to ob_loop, which keeps BC on the stack and loads A, DE ' \
            'and HL): A the slot\'s high byte, B and DE as they were'
LISTS_DRAW = dict(f='P/V (cp\'s overflow): its callers\' (race.asm race_loop and '
                    'course_loop, tit_card, title_step, timeup_step, cd_step) next a load, then cpl, xor or a call, none reading it',
                  hl='v_sat_y_next\'s (the sprite table\'s y\'s end; v_sat_y_next compared, at its native place): no caller reads it',
                  **dict.fromkeys(('af_', 'bc_', 'de_', 'hl_'), SAT_SKIP['af_']))
PROJ = {'pr_car3': 'the traffic\'s first car (tc3_step\'s; x by the scale, math_mul16_signed)', 'pr_car4': 'the traffic\'s second car '
        '(tc4_step\'s)', 'pr_roadside_left': 'the left\'s roadside objects (ro_sign_left\'s, ro_grid_left\'s; x by the offset)',
        'pr_roadside_right': 'the right\'s roadside objects (ro_sign_right\'s, ro_grid_right\'s)'}
PROJ_CALLERS = 'its callers\' (tc3_place, tc4_place, the roadside\'s ro_*_place): tc_show and ro_show next load their ' \
               'own, pl_add its; HL off the screen the trampoline\'s return, each at its own place'
PROJ_SKIP = {label: dict(dict.fromkeys(('bc', 'de', 'hl'), PROJ_CALLERS),
                         **({'af_': 'through math_mul16_signed (math_mul16\'s): ' + AF_} if label in ('pr_car3', 'pr_car4') else {}))
             for label in PROJ}
SECTOR_BUF = 0x3C00                     # (core.asm's equ, not in core.sym: the disc's sector, the
                                        # graphics' loads' too)
v_depth_table_AT = native(0xC1B5)
GEO_SET = (('spr_img_v', 1), ('disc_track', 7), ('disc_prev', 0x15), ('job_lane', 12), ('snd_div', 1),
           ('frames', 2))               # (a graphics set's request, gs_step's: tile_script's, gfx_set's, which
                                        # may read the set's parts from the disc at once, the interrupts on
                                        # meanwhile, s_flush: the image's version, the disc reader's, the jobs'
                                        # and their lanes' state, the sound's divider its wait ticks, the frame
                                        # counter a VSYNC in the read: the case's timing, the frame's phase
                                        # the emulator's from the cases before it)

# --- the scroll table and the row masks -------------------------------------------
SHAPE_RECS, SHAPE_COUNT = 0x4A74, 22    # (course.py's SHAPES and SHAPE_N: the shapes' records, 16 bytes each)


def shape_rec(rom, s):
    return bytes(rom[SHAPE_RECS + 16 * s:SHAPE_RECS + 16 * s + 16])


def scroll_reach(lines, step, frac):
    """The profile's last byte the scroll table reads (its place's whole
    part at its last line): within v_profile's page, both sides alike."""
    n = lines or 256
    return n - 1 + (frac + (n - 1) * step) // 256


def c_scroll_table(ram, rng, q, snaps):
    """tb_build (ours: scroll.asm): the scroll table, from a race image of
    each stage, each shape's record ($C192-$C1A1; quick: every fourth) by
    the stage's part and the side (v_fork:v_fork_way 0:0, 0:1, 3:#80, 5:0 one
    road, the other way by v_fork_way not 0; 1:0, 2:1 the fork's straight,
    both; quick 0:0, 0:1, 5:#80, 1:0; #80's with a profile at random), x
    across the road (v_car_x_drawn) at its 16-bit edges or at random; then, each
    image, 16 (quick: 4) shapes' records at random with the lines (v_shape_lines)
    1, 2, 3, the shape's less 1 or plus 1, or at random (the fork's even;
    the first's 0, 256 lines, with the step v_shape_profile_step and the fraction v_shape_profile_frac
    0), the profile's step (v_shape_profile_step 0, 1, #80, #FF or at random) and its
    fraction at random, the slope (v_shape_slope) the shape's or at random, the
    profile ($CA00-$CAFF) at random or not (the fork's always), on one
    road (v_fork 0, 3, 4, 5, #80 by v_fork_way 0, 1, #FF) and, every fourth, on
    the fork's straight (v_fork 1 or 2); the profile read within its page
    (scroll_reach)."""
    g = geo_data()
    rom = g['rom']
    out = []
    xs = tuple(EDGES16) + (0x00C0, 0xFF40)
    for what, r, st in geo_images(q):
        for s in range(0, SHAPE_COUNT, 4 if q else 1):
            rec = shape_rec(rom, s)
            r1 = poke(r, 0xC192, rec)
            parts = ((0, 0), (0, 1), (3, 0x80), (5, 0), (1, 0), (2, 1)) if not q else ((0, 0), (0, 1), (5, 0x80),
                                                                                    (1, 0))
            for f8, f9 in parts:
                x = rng.choice(xs + (rng.randrange(0x10000),))
                r2 = poke(poke(r1, 0xC1F8, bytes([f8, f9])), 0xC1E9, x.to_bytes(2, 'little'))
                if f9 == 0x80:                          # (a profile of its own: a straight's, 0, the same
                    r2 = poke(r2, 0xCA00, bytes(rng.randrange(256) for _ in range(256)))  # either way)
                out.append((f'{what}, shape {s}, v_fork {f8}, v_fork_way {f9:02X}, v_car_x_drawn {x:04X}', r2, regs(rng),
                            FIXED_R, 'auto'))
        for k in range(4 if q else 16):
            s = rng.randrange(SHAPE_COUNT)
            rec = bytearray(shape_rec(rom, s))
            fork = k % 4 == 3
            while True:
                lines = rng.choice((1, 2, 3, rec[1] - 1, rec[1] + 1, rng.randrange(1, 129), rng.randrange(256)))
                if fork:
                    lines &= 0xFE
                step, frac = rng.choice((0, 1, 0x80, 0xFF, rng.randrange(256))), rng.randrange(256)
                if lines and scroll_reach(lines, step, frac) < 256:
                    break
            if k == 0:
                lines, step, frac = 0, 0, 0             # (256 lines: the profile's every byte)
            rec[1], rec[13], rec[14] = lines, step, frac
            if rng.randrange(2):
                rec[11:13] = rng.randrange(0x10000).to_bytes(2, 'little')
            r2 = poke(r, 0xC192, bytes(rec))
            if fork or rng.randrange(2):               # (the fork's: its ways told apart)
                r2 = poke(r2, 0xCA00, bytes(rng.randrange(256) for _ in range(256)))
            f8, f9 = (rng.choice((1, 2)), 0) if fork else (rng.choice((0, 3, 4, 5, 0x80)), rng.choice((0, 1, 0xFF)))
            x = rng.choice(xs + (rng.randrange(0x10000),))
            r2 = poke(poke(r2, 0xC1F8, bytes([f8, f9])), 0xC1E9, x.to_bytes(2, 'little'))
            out.append((f'{what}, shape {s}, v_shape_lines {lines}, v_shape_profile_step {step:02X}, v_shape_profile_frac {frac:02X}, v_shape_slope '
                        f'{rec[11] | rec[12] << 8:04X}, v_fork {f8}, v_fork_way {f9:02X}, v_car_x_drawn {x:04X}', r2, regs(rng),
                        FIXED_R, 'auto'))
    return out


MASK_JUNK = bytes((0x5A, 0xA5) * 16)    # (mask_rows before: its 16 rows' bytes, none a mask's)


def masks_expected(ram, game):
    """mask_rows (the native's own: the masks' output, the road's
    picture's) against the case's: per row, from the record's +8 (bits
    3-7) and +9 (bit 7) at v_shape_masks + 16 x the row (its low byte); every row
    on a new shape (v_masks_redo not 0: the rest #FF), on the fork's shapes (v_shape
    #13 on), else the last 9 (the rows before as they were: MASK_JUNK)."""
    rows, new, shape = ram[0x192], ram[0x1B7], ram[0x1B4]
    rec = ram[0x199] | ram[0x19A] << 8
    m = bytearray(b'\xFF' * 32 if new else MASK_JUNK)
    for k in range(rows):
        if new or shape >= 0x13 or rows - k < 10:
            at = (rec & 0xFF00 | (rec + 16 * k) & 0xFF) + 8
            m[2 * k] = ram[at - 0xC000] >> 2 & 0x3E
            m[2 * k + 1] = ram[at + 1 - 0xC000] & 0x80
    got = game.c.read_ram(game.sym['mask_rows'], 32)
    return [] if got == bytes(m) else [f'mask_rows {got.hex()}, not {bytes(m).hex()}']


def c_masks(ram, rng, q, snaps):
    """rm_build (ours: scroll.asm): the row masks, from a race image of each
    stage, each shape's record ($C192-$C1A1; quick: every fourth) as it is
    (v_shape the shape) by v_masks_redo 0, 1, #FF (quick: 0, 1); then, each image,
    24 (quick: 4) shapes' records at random with the rows (v_shape_rows) 1, 8-12
    or at random (the game's 5-11), the shape v_shape #12, #13, its own or
    at random, v_masks_redo 0 or 1 (the first two the fork's shapes' edge: v_shape
    #12 and #13 by the most rows, 10 or 11, v_masks_redo 0: more than the last
    9), the scroll tables' pages ($CB00-$CCFF: the rows' records' bytes)
    at random or not; the rows no more than the shape's own (12 at most);
    mask_rows MASK_JUNK before."""
    g = geo_data()
    rom = g['rom']
    out = []
    for what, r, st in geo_images(q):
        for s in range(0, SHAPE_COUNT, 4 if q else 1):
            r1 = poke(poke(r, 0xC192, shape_rec(rom, s)), 0xC1B4, bytes([s]))
            for b7 in (0, 1, 0xFF) if not q else (0, 1):
                out.append((f'{what}, shape {s}, v_masks_redo {b7:02X}', poke(r1, 0xC1B7, bytes([b7])), regs(rng),
                            FIXED_R, 'auto'))
        for k in range(4 if q else 24):
            s = rng.randrange(SHAPE_COUNT) if k >= 2 else rng.choice((1, 2, 3, 7, 8))    # (10 rows or 11)
            rec = bytearray(shape_rec(rom, s))
            top = min(12, rec[0])           # (the shape's own rows, 12 at most)
            rec[0] = rng.choice(tuple(n for n in (1, 8, 9, 10, 11, 12) if n <= top) + (rng.randrange(1, top + 1),))
            shape, b7 = rng.choice((0x12, 0x13, s, rng.randrange(256))), rng.choice((0, 1))
            if k < 2:                                   # (the fork's shapes' edge: more rows than the
                shape, b7, rec[0] = 0x12 + k, 0, top    # last 9, as no fork's shape has)
            r2 = poke(poke(poke(r, 0xC192, bytes(rec)), 0xC1B4, bytes([shape])), 0xC1B7, bytes([b7]))
            if rng.randrange(2):
                r2 = poke(r2, 0xCB00, bytes(rng.randrange(256) for _ in range(512)))
            out.append((f'{what}, shape {s}\'s record, v_shape_rows {rec[0]}, v_shape {shape:02X}', r2, regs(rng), FIXED_R,
                        'auto'))
    return out

GEO_ALLOW = (('depth_buf', 96), (SECTOR_BUF, 512), ('stage_cfg', 1))   # (the depth table's copy: stage_load's
                                        # place, its sector's way through base 0, its bank)
HZ_MAGIC, GATE_MAGIC = 0x8640 + 57, 0x8640 + 60     # (horizon.asm's HZ_T+57, gate.asm's HZ_T+60: equ's)
STAGE_ALLOW = GEO_ALLOW + GEO_SET + (('stage_area', len(STAGE_JUNK)), ('rec_b', 10), ('rec_new', 2),
                                     ('ahead_st', 2), (HZ_MAGIC, 2), (GATE_MAGIC, 2), ('prof_buf', 80),
                                     ('keys_irq+1', 1), ('clock', 2), ('ahead_ask', 4))
                                        # (the stage's lists read into the stage area (an
                                        # expect: its stage's block, else as it was), from the disc (the
                                        # interrupts on: GEO_SET's), the next stage's asked ahead (X: rec_b,
                                        # rec_new, ahead_st #FE meanwhile), its horizon asked (the tails'
                                        # magic words cleared), bank 5's bytes by prof_buf (copy5's);
                                        # the interrupt's while the lists are read (stage_lists's ei) and after
                                        # (the gate's, till the race step's end): its keys' odd frame
                                        # (keys_odd), the step clock and the steps due (clock, steps_due),
                                        # the sound's tick (C6: sets 'irq'); the next stage's graphics
                                        # read ahead at its fork (the join's: fork_ahead, ahead_ask and
                                        # ahead_at, hz_have between them, the read asked as the lists'))
OBJ_LOOP_SKIP = dict(CONTRACT, a='its callers\' (race.asm race_loop and course_loop, the countdown\'s cd_step, tit_card, '
                     'title_step and timeup_step: '
                     'pl_sprites next, its xor a; map_step: ld a,h; goal_ending_step: ld a,(hl); goal_ending_start\'s jp, flow_ending: ld a,'
                     '(v_stage); map_step\'s jp, flow_main: ld de, ld a,(v_state)): the last slot\'s step\'s (each side\'s own)',
                     **dict.fromkeys(('af_', 'bc_', 'de_', 'hl_'), 'the sprite writer\'s (sat_out, sat_out\'s) across '
                                     'its exx, the objects\' steps\': nothing keeps the shadow set across the '
                                     'object loop'))
SLOT_CLEAR = 'its callers\' (the objects\' starts: cr_start, sm_start, ro_gate_wait, ro_arch_start, ro_timeup_start, ro_logo_start, tc3_start, tc4_start, ' \
             'mk_start): each next loads A, B, C, D, E or F before it reads it, or returns to ob_loop, which keeps ' \
             'BC on the stack and loads A, DE and HL'
ROUTINES = {
    'math_random': routine('math_random', 'math_random', 'the random numbers: the LFSR at v_random, xor R (ours)', c_lfsr, skip=CONTRACT),
    'math_mul8': routine('math_mul8', 'math_mul8', '8 x 8: HL = H x E, D 0 (ours)', c_mul8, skip=CONTRACT),
    'math_mul16': routine('math_mul16', 'math_mul16', '16 x 16: DE:HL = DE x BC (ours)', c_mul16, skip=MUL),
    'math_mul16_signed': routine('math_mul16_signed', 'math_mul16_signed', '16 x 16 signed: DE:HL = DE x BC (ours)', c_mul16, skip=MUL),
    'math_mul16_by_signed': routine('math_mul16_by_signed', 'math_mul16_by_signed', '16 x 16: DE:HL = DE x signed BC (ours)', c_mul16, skip=MUL),
    'math_div8': routine('math_div8', 'math_div8', 'HL = HL / E, A the remainder (ours)', c_div8, skip=CONTRACT),
    'math_div16': routine('math_div16', 'math_div16', 'DE = HL:A:C / DE, HL the remainder (ours, its fast path HL < DE < #8000)',
                     c_div16, skip=CONTRACT),
    'math_div16_signed': routine('math_div16_signed', 'math_div16_signed', 'DE = HL:A:C / DE, both signed (toward 0), HL the magnitudes\' remainder '
                     '(ours)', c_sdiv, skip=CONTRACT),
    'score_add': routine('score_add', 'score_add', 'the score\'s adder: step A of bank 2\'s table onto $DE21-$DE24 (ours)',
                     c_score, outs=('de',), skip={'hl': 'into bank 2\'s table: the image\'s data, at another place '
                                                        'in each'}),
    'clock_tick': routine('clock_tick', 'clock_tick', 'the clock (ours)', c_clock,
                     skip=dict.fromkeys(('a', 'f', 'hl'), 'the jobs\' (C, E, #10, #12, the lights\'), its only '
                                        'callers: what a job leaves is dead (flow_frame, flow_yield)')),
    'lap_time': routine('lap_time', 'lap_time', 'the lap\'s time as tiles (ours; its hundredths by R)', c_lap,
                     outs=('ix',), skip=dict.fromkeys(('f', 'de', 'hl'), 'stage_step\'s gate\'s jp lap_time (stage.asm) '
                                                       'its one call: the race loop\'s next, cv_step, loads them '
                                                       'first')),
    'bonus_step': routine('bonus_step', 'bonus_step', 'the goal\'s bonus counted (ours)', c_bonus,
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'the jobs\' (C, E, #10, #12: jobs.asm), its only '
                                        'callers: each next a call or a load of its own (#12\'s ld a,(v_shape_line_irq)), '
                                        'what a job leaves dead')),
    'lap_shown': routine('lap_shown', 'lap_shown', 'the lap\'s time shown (ours: course.asm lap_shown)', c_lap_shown,
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'race_loop\'s call nz,lap_shown (race.asm) its one '
                                        'call: its ld hl,v_sprite_order : ld a,(hl) next')),
    'rk_digits': routine('rk_digits', 'rk_digits', 'a score\'s digits as tiles (ours: states.asm rk_digits)', c_digits,
                     ptrs=('hl', 'de'), outs=('hl', 'de'),
                     skip=dict(CONTRACT, bc='its callers\' (rk_none, rk_start\'s loop: B reloaded or pushed): ours '
                                            'counts in B; C no caller reads')),
    'rk_put': routine('rk_put', 'rk_put', 'tiles into the ranking\'s image (ours: states.asm rk_put)', c_put,
                     ptrs=('hl', 'de'), outs=('hl', 'de'),
                     skip=dict(CONTRACT, bc='C: 1 (the attribute); no '
                                            'caller reads it (rk_entries\'s pop bc, rk_none, rk_image\'s pop bc)')),
    'rk_time': routine('rk_time', 'rk_time', 'the goal\'s time as tiles (ours: states.asm rk_time; by R)', c_time,
                     ptrs=('ix',), outs=('ix',),
                     skip=dict(CONTRACT, **dict.fromkeys(('de', 'hl'), 'rk_new\'s last: rk_start loads them after'))),
    'cd_lights': routine('cd_lights', 'cd_lights', 'the start\'s lights (ours: countdown.asm)', c_lights,
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'job_lights\'s (frames.asm), its one caller: '
                                        'job_pad then loads A, B and HL, clock_tick and the timer theirs')),
    'cd_flagman': routine('cd_flagman', 'cd_flagman', 'the flagman (object types $0D, $0E; ours: countdown.asm)', c_flagman,
                     ptrs=('iy',), skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'ob_loop, the one caller, keeps '
                                                      'BC on the stack and loads DE and HL before it uses them')),
    'goal_step': routine('goal_step', 'goal_step', 'the goal (ours: goal.asm)', c_goal,
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'race_loop\'s (race.asm), its one caller: '
                                        'flow_frame next, with its own A'),
                     display=((0xC122, 0xC148),     # (the tile stream's queue and place, the logic's display;
                              (0xD500, 0xDA00)),    # its ending's road and backdrop: the native's ending draws its own)
                     allow=(('spr_img_v', 1), (SECTOR_BUF, 512), ('s_hdr', 6)), sets=True),   # (tile_script's,
                                        # the native's gfx_set: the sprites' image's version, the sector its
                                        # tiles pass through, the disc's request)
    'en_mover': routine('en_mover', 'en_mover', 'the endings\' objects\' mover: y + HL, the picture by +19 each 8 frames '
                     '(ours: goal.asm)', c_mover, ptrs=('iy',),
                     skip=dict.fromkeys(('a', 'f', 'de', 'hl'), 'its callers\' (en_a_girl_step, en_c_farmer_step, en_cde_blonde_step, en_de_girl_step): '
                                        'each reads the slot after it, none A, F, DE or HL')),
    **{label: routine(label, label.lower(), f'the endings\' object ${OBJECTS[label][0]:02X} (ours: goal.asm)',
                      c_object(label), ptrs=('iy',), skip=OBJ_SKIP, allow=OBJ_ALLOW) for label in OBJECTS},
    'tc3_start': routine('tc3_start', 'tc3_start', 'the traffic\'s first car made (object type $0F, slot 3; ours: traffic.asm)',
                     c_traffic_new(TRAFFIC), ptrs=('iy',), skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), OBJ_LOOP)),
    'tc4_start': routine('tc4_start', 'tc4_start', 'the traffic\'s second car made (object type $11, slot 4; ours)',
                     c_traffic_new(TRAFFIC2), ptrs=('iy',), skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), OBJ_LOOP)),
    'tc3_step': routine('tc3_step', 'tc3_step', 'the traffic\'s first car driving (object type $10; ours)',
                     c_traffic(TRAFFIC, 0x10), ptrs=('iy',), skip=TRAFFIC_SKIP),
    'tc4_step': routine('tc4_step', 'tc4_step', 'the traffic\'s second car driving (object type $12; ours)',
                     c_traffic(TRAFFIC2, 0x12), ptrs=('iy',), skip=TRAFFIC_SKIP),
    'tc_touch': routine('tc_touch', 'tc_touch', 'a car\'s touch: pushed aside by the car (ours)', c_touch, ptrs=('iy',),
                     skip=dict(dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'its callers\' (tc3_step, tc4_step): the '
                                             'projection next loads its own'), af_='through math_mul16 (math_mul16_signed\'s): ' + AF_),
                     display=((0xC1B5, 0xC1B7),)),  # (v_depth_table given at any 96 bytes of the depth tables, the byte
                                        # #5F each value there is; the native's copy's pointer goes back as the
                                        # shape's, v_shape's: not compared, tc_touch only reads it)
                                        # ($C1B5-$C1B6 not compared here: a stray write there is
                                        # caught by tc3_step's and tc4_step's cases, which call tc_touch)
    'col_check': routine('col_check', 'col_check', 'the car\'s collisions: the first slot it hits (ours)', c_collide,
                     ptrs=('iy',), outs=('ix',),
                     skip=dict(f='its callers\' (carobj.asm\'s cr_step '
                                 'and cr_glance) or a first',
                               **dict.fromkeys(('de', 'hl'), 'its callers load them before they use them (cr_off\'s, cr_hit\'s, cr_crash\'s, cr_shake\'s and '
                                               'cr_x\'s loads, cr_glance\'s ld h,a and ld l,a)'))),
    'spawn_roadside': routine('spawn_roadside', 'spawn_roadside', 'the roadside objects\' spawner (ours)', c_roadside, ptrs=('iy',),
                     outs=('iy',), skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), JOB12)),
    'spawn_traffic': routine('spawn_traffic', 'spawn_traffic', 'the traffic\'s spawner, its slot by R (ours)', c_spawner,
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), JOB12)),
    **{label: routine(label, label.lower(), f'the roadside objects\' {RO_WHAT[label]} (ours: roadside.asm)',
                      c_moving(label), ptrs=('iy',), skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), OBJ_LOOP))
       for label in RO_TYPES},
    'ro_gate_wait': routine('ro_gate_wait', 'ro_gate_wait', 'the fork\'s gate waiting (object type $0B; ours)',
                     c_slot('ro_gate_wait', 0x0B, 0xC3A0, v_fork_gate), ptrs=('iy',), skip=RO_SKIP),
    'ro_arch_mark': routine('ro_arch_mark', 'ro_arch_mark', 'the arches\' mark (object type $1C; ours)',
                     c_slot('ro_arch_mark', 0x1C, 0xC3A0, v_mark), ptrs=('iy',), skip=RO_SKIP),
    'ro_arch_start': routine('ro_arch_start', 'ro_arch_start', 'an arch made (object type $1D; ours)', c_slot('ro_arch_start', 0x1D, 0xC3A0, v_none),
                     ptrs=('iy',), skip=RO_SKIP),
    'ro_timeup_start': routine('ro_timeup_start', 'ro_timeup_start', 'the time up\'s sign made (object type $18; ours)',
                     c_slot('ro_timeup_start', 0x18, 0xC300, v_time_up), ptrs=('iy',), skip=RO_SKIP),
    'ro_timeup_step': routine('ro_timeup_step', 'ro_timeup_step', 'the time up\'s sign (object type $19; ours)',
                     c_slot('ro_timeup_step', 0x19, 0xC300, v_time_up, TIME_UP), ptrs=('iy',), skip=OBJ_SKIP,
                     allow=OBJ_ALLOW, display=((0xC600, 0xC640),)),    # (the sprite table's y's: the native's
                                        # sat_out puts GAME OVER, picture #9A, 27 lines down, under the HUD, by
                                        # design (objects_core.asm GAME_OVER_DOWN); its x's and tiles compared)
    'ro_logo_start': routine('ro_logo_start', 'ro_logo_start', 'the logo made (object type $36; ours)', c_slot('ro_logo_start', 0x36, 0xC300, v_none),
                     ptrs=('iy',), skip=RO_SKIP),
    'ro_logo_step': routine('ro_logo_step', 'ro_logo_step', 'the logo (object type $37; ours)', c_logo, ptrs=('iy',), skip=OBJ_SKIP,
                     allow=OBJ_ALLOW),
    'ro_logo_step pictures': routine('ro_logo_step', 'ro_logo_step', 'the logo by every picture (ours; the sprite table not compared)',
                              c_logo_pictures, ptrs=('iy',), skip=OBJ_SKIP, allow=OBJ_ALLOW,
                              display=((0xC600, 0xC700),)),   # (the sprite writer's, on a picture not
                                                              # the logo's #F5-#F7)
    'ro_gate_or_arches': routine('ro_gate_or_arches', 'ro_gate_or_arches', 'the gate\'s flags: the arches\' sizes or none (ours)', c_gate_flags,
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'gate_step\'s jp ro_gate_or_arches, the race loop\'s: its '
                                        'next loads A (v_goal), goal_step and flow_frame their own'),
                     allow=(('arch_on', 1), ('arch_pp', 2)), expect=arch_on_expected),
    'ro_masks_again': routine('ro_masks_again', 'ro_masks_again', 'the gate\'s flags: the masks taken again (ours)', c_gate_flags,
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'the race loop\'s (race.asm race_loop, course_loop): '
                                        'the objects (ob_loop) next load their own')),
    'sat_out': routine('sat_out', 'sat_out', 'the sprite output: an object\'s sprites by its picture\'s layout (ours: '
                     'sprite_out.asm, natively sat_out)', c_sprite_out, ptrs=('iy',), skip=SAT_SKIP, allow=OBJ_ALLOW),
    'sat_out game over': routine('sat_out', 'sat_out', 'the sprite output on GAME OVER (ours; the model\'s y 27 lower, by '
                               'design)', c_game_over, ptrs=('iy',), skip=SAT_SKIP, ram_in=game_over_ram, allow=OBJ_ALLOW,
                               display=((SLOT_P + 4, SLOT_P + 5),)),   # (its y: the model's image's 27 lower)
    'pl_add': routine('pl_add', 'pl_add', 'the depth lists: an object put in (ours: project.asm)', c_lists_put,
                     ptrs=('iy',), outs=('hl',), skip=dict.fromkeys(('a', 'f', 'bc', 'de'), LISTS_PUT)),
    'pl_sprites': routine('pl_sprites', 'pl_sprites', 'the sprites from the depth lists, far to near (ours: project.asm)',
                     c_lists_draw, outs=('iy',), skip=LISTS_DRAW, native_in=lists_native, allow=OBJ_ALLOW),
    **{label: routine(label, label.lower(), f'the projection: {PROJ[label]} (ours: project.asm)', c_project(label),
                      ptrs=('iy',), skip=PROJ_SKIP[label], tramp=True,
                      display=((0xC1B5, 0xC1B7),)) for label in PROJ},   # (v_depth_table given at any 96 bytes of the
                                        # depth tables: the native's copy's pointer goes back as the shape's,
                                        # v_shape's; not compared here, the projection only reads it: a stray
                                        # write there caught by its callers' cases, tc3_step's to ro_grid_right's)
    'en_step': routine('en_step', 'en_step', 'the engine, a step (ours: engine.asm)', c_engine,
                     skip=dict(dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'its callers\' (race.asm race_loop and '
                                             'course_loop: gs_step and rm_build next load their own; cd_step\'s '
                                             'cd_frame its A)'), af_='through math_mul16: ' + AF_)),
    'st_steer': routine('st_steer', 'st_steer', 'the steering and the distance, a race step (ours: steer.asm)', c_steer,
                     skip=dict(dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'its callers\' (race.asm race_loop and '
                                             'course_loop: tb_build next loads its own)'), af_='through math_mul16: ' + AF_)),
    'en_init': routine('en_init', 'en_init', 'the physics\' start (ours: engine.asm)', c_engine_start,
                     skip={'hl': 'its callers\' (cd_start: IX, HL, DE and B loaded next; demo_start: gs_flat_road\'s A)'}),
    'cr_start': routine('cr_start', 'cr_start', 'the car\'s start (object type 1, slot 1; ours: carobj.asm)',
                     c_car_start(1, CAR), ptrs=('iy',), skip=RO_SKIP),
    'sm_start': routine('sm_start', 'sm_start', 'the smoke\'s start (object type 3, slot 2; ours)', c_car_start(3, SMOKE),
                     ptrs=('iy',), skip=RO_SKIP),
    'cr_step': routine('cr_step', 'cr_step', 'the car, a race step: its picture, a hit\'s outcome, the shake (type 2; '
                     'ours)', c_car_drive, ptrs=('iy',), outs=('ix',), skip=OBJ_SKIP, allow=OBJ_ALLOW),
    'sm_step': routine('sm_step', 'sm_step', 'the smoke, a race step (type 4; ours)', c_smoke, ptrs=('iy',),
                     skip=OBJ_SKIP, allow=OBJ_ALLOW),
    'cr_bump': routine('cr_bump', 'cr_bump', 'the bump, a step (type $13; ours)', c_bump, ptrs=('iy',), skip=OBJ_SKIP,
                     allow=OBJ_ALLOW),
    'cr_second_spin': routine('cr_second_spin', 'cr_second_spin', 'the second spin, a step (type $14: no flow reaches it; ours)',
                     c_spin2('cr_second_spin', 0x14), ptrs=('iy',), skip=OBJ_SKIP, allow=OBJ_ALLOW),
    'cr_crash_flight': routine('cr_crash_flight', 'cr_crash_flight', 'the crash\'s flight, a step (type $15; ours)', c_flight, ptrs=('iy',),
                     outs=('ix',), skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), OBJ_LOOP + ' (here after '
                                                      'pl_add, the depth lists\')')),
    'cr_crash_spin': routine('cr_crash_spin', 'cr_crash_spin', 'the crash\'s spin, a step (type $16; ours)', c_spin2('cr_crash_spin', 0x16),
                     ptrs=('iy',), outs=('ix',), skip=OBJ_SKIP, allow=OBJ_ALLOW),
    'cr_crash_hop': routine('cr_crash_hop', 'cr_crash_hop', 'the crash\'s hop, a step (type $17: no flow on cross/\'s set '
                     'reaches it; ours)', c_hop,
                     ptrs=('iy',), skip=OBJ_SKIP, allow=OBJ_ALLOW),
    'gs_step': routine('gs_step', 'gs_step', 'the road\'s shapes, a race step (ours: geometry.asm)', c_shapes,
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'its callers\' (race.asm race_loop and course_loop: '
                                        'stage_step next loads its own)'),
                     allow=GEO_ALLOW + GEO_SET + (('keys_irq+1', 1),), sets='any_irq',
                     # (the interrupt's while a set's parts are read, as stage_step's: its keys' odd
                     # frame, keys_irq+1, and the sound's tick, C6's slots: cross/'s goal RRRR handshake
                     # 5348's stage 2, record 6, its set's read long enough for both)
                     expect=depth_expected,
                     display=((0xC122, 0xC148),),   # (the tile stream's queue and place: the set asked
                                        # by its script, as goal_step's)
                     disc=True, scrub=(('job_on', b'\0'),)),   # (the disc's reader idle, not the booted game's
                                        # horizon's read at its phase 5: each case's own reads, a set's parts,
                                        # start the controller anew, whatever state the case before left it
                                        # in, which the harness can't put back)
    'gs_flat_road': routine('gs_flat_road', 'gs_flat_road', 'the flat road (ours: geometry.asm)', c_flat,
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'its callers\' (cd_tile, demo_record, '
                                        'stage_step: each loads its own next)'),
                     allow=GEO_ALLOW, expect=depth_expected,
                     scrub=((v_depth_table_AT, b'\0\0'), ('depth_buf', b'\x5A' * 96))),   # (v_depth_table and its table set by
                                        # it: given otherwise, the translation's depth_buf and the shape's)
    'cv_step': routine('cv_step', 'cv_step', 'the curves and their profiles, a race step (ours: geometry.asm)', c_curves,
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'its callers\' (race.asm race_loop and course_loop: '
                                        'st_steer next loads its own)'),
                     allow=(('prof_buf', 80),)),
    'cv_step end': routine('cv_step', 'cv_step', 'the curves at a physics list\'s end mark, its way #FF on either road '
                         '(ours: geometry.asm)', c_curve_end,
                         skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'its callers\' (race.asm race_loop and '
                                            'course_loop: st_steer next loads its own)'),
                         allow=(('prof_buf', 80),),
                         display=((0xC1E3, 0xC1E5), (0xC1FA, 0xC1FB))),   # (the record after the list's end and
                                        # its way, read past it: natively the stage area's next list, and
                                        # v_physics_list there no place the translation takes back)
    'cv_bg_scroll': routine('cv_bg_scroll', 'cv_bg_scroll', 'the background\'s scroll, a race step (ours: '
                     'geometry.asm)', c_scroll_bg,
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl', 'ix', 'iy'), 'its callers\' (race.asm race_loop: '
                                        'the lap\'s time\'s test next, ld a,(v_lap_shown); course_loop: ld a,(phase_n+1))')),
    'stage_step': routine('stage_step', 'stage_step', 'the stage\'s part, a race step: its end, the fork, the next stage, its '
                     'checkpoint and gate (ours: stage.asm)', c_stage_step, outs=('ix',),
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'its callers\' (race.asm race_loop and course_loop: '
                                        'cv_step next loads its own)'),
                     disc=True, allow=STAGE_ALLOW, sets='any_irq', expect=step_expected, scrub=STAGE_SCRUB,
                     display=((0xC122, 0xC148),)),  # (the tile stream's queue and place: the next
                                        # stage's set asked by its script, as gs_step's)
    'stage_lists': routine('stage_lists', 'stage_lists', 'a stage\'s lists (ours: stage.asm; natively read into the stage area)',
                     c_stage_lists,
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'its callers\' (countdown.asm cd_start: stage_objects '
                                        'next; states.asm demo_start: stage_gfx next; stage_step\'s gate: stage_time next: each '
                                        'loads its own)'),
                     disc=True, allow=STAGE_ALLOW, sets='irq', expect=lists_expected, scrub=STAGE_SCRUB),
    'stage_objects': routine('stage_objects', 'stage_objects', 'a stage\'s objects (ours: stage.asm; natively its horizon asked)',
                     c_stage_objects,
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'its callers\' (countdown.asm cd_start: v_lights\'s '
                                        'load next; states.asm demo_start: stage_lists next; stage_step\'s next stage: v_fork 4, '
                                        'then race_loop\'s cv_step: each loads its own)'),
                     allow=STAGE_ALLOW, expect=objects_expected, scrub=STAGE_SCRUB[1:]),   # (the reader
                                        # idle: hz_stage's disc_hold waits for a read going to its end)
    'stage_time': routine('stage_time', 'stage_time', 'a stage\'s time (ours: stage.asm)', c_stage_time,
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'its callers\' (countdown.asm cd_start: gs_flat_road '
                                        'next; stage_step\'s gate: v_stage\'s load next, then lap_time: each loads its own)')),
    'ph_step': routine('ph_step', 'ph_step', 'the band\'s phase and a stage\'s fading colours (ours: stage.asm)', c_phase,
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl'), 'its callers\' (jobs.asm job_race_car: img_player '
                                        'next, its ld a,(v_car_frame); job_race_sign: bonus_step next, its ld a,(v_bonus); stage.asm '
                                        'phases, course_loop\'s: AF on the stack, then en_step, loading its own)'),
                     allow=(('prof_buf', 80), ('stage_sky', 1)), expect=sky_expected),
    'stage_road_colours': routine('stage_road_colours', 'stage_road_colours', 'a stage\'s road colours from bank 10 (ours: stage.asm)', c_road_colours,
                     ptrs=(('hl', b10_place),), outs=('hl',),
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de'), 'its caller\'s (states.asm demo_start: stage_objects next, '
                                        'which loads its own)')),
    'tb_build': routine('tb_build', 'tb_build', 'the scroll table, a race step: one road, the profile as it is or the '
                     'other way, or the fork\'s both (ours: scroll.asm)', c_scroll_table,
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl', 'ix', 'iy', 'af_', 'bc_', 'de_', 'hl_'),
                                        'its callers\' (race.asm race_loop: ld a,#0E, then '
                                        'flow_frame; course_loop: ro_masks_again, loading its own; the shadows none of the '
                                        'logic keeps)')),
    'rm_build': routine('rm_build', 'rm_build', 'the row masks, a race step (ours: scroll.asm; natively '
                     'mask_rows)', c_masks,
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de', 'hl', 'ix', 'iy'), 'its callers\' (race.asm race_loop '
                                        'and course_loop: gate_step, ro_gate_or_arches, next, its own)'),
                     allow=(('mask_rows', 32),), expect=masks_expected, scrub=(('mask_rows', MASK_JUNK),),
                     display=((0xC1B5, 0xC1B7),)),     # (v_depth_table, the depth table's place, which it neither
                                        # reads nor writes: the translation takes the native's back by the
                                        # shape, v_shape, which the cases set apart from it)
    'ob_loop': routine('ob_loop', 'ob_loop', 'the object loop: each slot\'s step by its type, the sprite table\'s ends '
                     '(ours: objloop.asm)', c_objloop(False), ptrs=(('iy', slots_place), ('hl', sat_place)),
                     outs=('ix',), skip=OBJ_LOOP_SKIP, allow=OBJ_ALLOW, native_in=lists_native),
    'ob_loop game over': routine('ob_loop', 'ob_loop', 'the object loop with the time up\'s sign (GAME OVER: the '
                               'model\'s y 27 lower, by design; ours)', c_objloop(True),
                               ptrs=(('iy', slots_place), ('hl', sat_place)), outs=('ix',), skip=OBJ_LOOP_SKIP,
                               allow=OBJ_ALLOW,
                               native_in=lists_native, ram_in=objloop_ram,
                               display=((0xC304, 0xC305),)),   # (the sign's y: the model's image's 27 lower)
    'ob_slot_clear': routine('ob_slot_clear', 'ob_slot_clear', 'an object\'s slot cleared, its type kept (ours: objloop.asm)',
                     c_slot_clear, ptrs=('iy',), outs=('hl',),
                     skip=dict.fromkeys(('a', 'f', 'bc', 'de'), SLOT_CLEAR)),
}
# each routine's seed: its cases' random numbers (main's plan; logic_spec.py's
# the same), a number of its own (not its name: a name changed would draw
# every case again)
SEEDS = {'math_random': 1, 'math_mul8': 2, 'math_mul16': 3, 'math_mul16_signed': 4, 'math_mul16_by_signed': 5,
         'math_div8': 6, 'math_div16': 7, 'math_div16_signed': 8, 'score_add': 9, 'clock_tick': 10,
         'lap_time': 11, 'bonus_step': 12, 'lap_shown': 13, 'rk_digits': 14, 'rk_put': 15,
         'rk_time': 16, 'cd_lights': 17, 'cd_flagman': 18, 'goal_step': 19, 'en_mover': 20,
         'en_car_start': 21, 'en_car_step': 22, 'en_a_folk_start': 23, 'en_a_folk_step': 24, 'en_a_blonde_start': 25,
         'en_a_blonde_step': 26, 'en_a_girl_start': 27, 'en_a_girl_step': 28, 'en_a_driver_start': 29, 'en_a_driver_step': 30,
         'en_b_smoke_start': 31, 'en_b_smoke_step': 32, 'en_b_panels_start': 33, 'en_b_panels_step': 34, 'en_c_driver_start': 35,
         'en_c_driver_step': 36, 'en_c_farmer_start': 37, 'en_c_farmer_step': 38, 'en_cde_blonde_step': 39, 'en_de_driver_start': 40,
         'en_de_driver_step': 41, 'en_de_girl_start': 42, 'en_de_girl_step': 43, 'tc3_start': 44, 'tc4_start': 45,
         'tc3_step': 46, 'tc4_step': 47, 'tc_touch': 48, 'col_check': 49, 'spawn_roadside': 50,
         'spawn_traffic': 51, 'ro_sign_left': 52, 'ro_sign_right': 53, 'ro_grid_left': 54, 'ro_grid_right': 55,
         'ro_checkpoint': 56, 'ro_arch_step': 57, 'ro_gate_wait': 58, 'ro_arch_mark': 59, 'ro_arch_start': 60,
         'ro_timeup_start': 61, 'ro_timeup_step': 62, 'ro_logo_start': 63, 'ro_logo_step': 64, 'ro_logo_step pictures': 65,
         'ro_gate_or_arches': 66, 'ro_masks_again': 67, 'sat_out': 68, 'sat_out game over': 69, 'pl_add': 70,
         'pl_sprites': 71, 'pr_car3': 72, 'pr_car4': 73, 'pr_roadside_left': 74, 'pr_roadside_right': 75,
         'en_step': 76, 'st_steer': 77, 'en_init': 78, 'cr_start': 79, 'sm_start': 80,
         'cr_step': 81, 'sm_step': 82, 'cr_bump': 83, 'cr_second_spin': 84, 'cr_crash_flight': 85,
         'cr_crash_spin': 86, 'cr_crash_hop': 87, 'gs_step': 88, 'gs_flat_road': 89, 'cv_step': 90,
         'cv_step end': 91, 'cv_bg_scroll': 92, 'stage_step': 93, 'stage_lists': 94, 'stage_objects': 95,
         'stage_time': 96, 'ph_step': 97, 'stage_road_colours': 98, 'tb_build': 99, 'rm_build': 100,
         'ob_loop': 101, 'ob_loop game over': 102, 'ob_slot_clear': 103}
assert set(SEEDS) == set(ROUTINES) and len(set(SEEDS.values())) == len(SEEDS), 'logic_diff.py: SEEDS: a seed each'
# mutants of the native's copies: (routine, label (+ bytes: a record's), its
# k-th instruction, the bytes put over its first, what; none that sends the
# native's code off at random: a case doesn't put the gate array back, and
# a ROM left paged in would fail every case after it; a case's own check of
# the RAM's configuration at its end catches one that returns with a bank
# in); the bytes a list of (label, k, bytes or a function of the Game giving
# them) for several places at once (the entry's label and k its first's);
# STRAY: the instruction moved to STRAY_AT
# and a call there put in its place, after it there &B000 complemented, AF
# kept (a write no compared place sees: only the stray writes' check);
# STRAY_C6 the same, C6 paged in for it and out again, its byte at &5100
# (the sprites' image, not a set's rows: only goal_step's C6 check sees it)
STRAY, STRAY_AT, STRAY_C6 = b'', 0xC500, b'C6'
PICTURE_0 = ('sat_out', 'sat_out', 2, b'\x00', 'ret z left out: picture 0 drawn')


def layout_mutants():
    """The sprite output's mutant on picture 0 (sat_out's ret z left out: its
    layout drawn), where picture 0's layout has a sprite to draw; a set's
    own layouts (layouts.py's: picture 0 no
    picture, its layout one cell, no sprite) leave the ret z only the early
    way out, nothing to tell it by: no mutant then (the layout's none-ness
    layouts.py check's)."""
    lay = open(os.path.join(NB, 'layouts_c6.bin'), 'rb').read()
    o = word(lay, 0) - 0x4000
    r, c = lay[o:o + 2]
    return [] if all(t & 1 for t in lay[o + 4:o + 4 + r * c]) else [PICTURE_0]


def physics_mutants():
    """The mutants of the course set's physics' numbers (physics.py; the
    native's physics_data.asm), each
    a number one off the set's (its physics.txt's): the gears' tops (the low gear's at en_init
    and at a shift down, the high gear's), the start's number, the brake's
    fall (its bytes 1 and 2: 256 more, #10000 less) and its step, the
    push's divisor and its ease (up, held, and both down)."""
    P = physics_of()
    w = lambda op, v: bytes([op]) + (v & 0xFFFF).to_bytes(2, 'little')
    lo, hi, st, b, e = P['top_lo'], P['top_hi'], P['start'], P['brake'], P['ease']
    bh, be = physics.brake_bytes(P)
    return [('en_init', 'en_init', 0, w(0x21, lo + 1), f'the low gear\'s top speed #{lo:X} -> #{lo + 1:X}'),
            ('en_step', 'en_up', 1, w(0x21, hi - 1), f'the high gear\'s top speed #{hi:X} -> #{hi - 1:X}'),
            ('en_step', 'en_down', 1, w(0x21, lo - 1), f'the low gear\'s top speed (a shift down) #{lo:X} -> '
             f'#{lo - 1:X}'),
            ('en_step', 'en_go', 15, bytes([0x3E, st + 1]), f'the start\'s ratio #{st:X} -> #{st + 1:X} less the torque'),
            ('en_step', 'en_brakes', 4, bytes([0xC6, bh - 1]), f'the brake -#{b:X} -> -#{b + 0x100:X}'),
            ('en_step', 'en_brakes', 7, bytes([0xCE, be + 1]), f'the brake -#{b:X} -> -#{b - 0x10000:X}'),
            ('en_step', 'en_rev_ok', 67, bytes([0x0E, P['bstep'] - 1]), f'braking down by {P["bstep"]} -> '
             f'{P["bstep"] - 1}'),
            ('st_steer', 'st_sharp', 11, w(0x11, P['push_div'] + 1), f'the pull / #{P["push_div"] + 1:02X}'),
            ('st_steer', 'st_ease', 8, bytes([0xFE, e + 1]), f'the pull {e} up -> {e + 1}'),
            ('st_steer', 'st_ease', 10, w(0x21, e - 1), f'the pull held to {e - 1}'),
            ('st_steer', 'st_ease_under', 0, bytes([0xC6, e + 1]), f'the pull\'s low side -{e + 1}'),
            ('st_steer', 'st_ease_under', 2, w(0x21, -(e + 1)), f'the pull held to -{e + 1}')]


def traffic_mutants():
    """The mutants of the course set's traffic's and crashes' numbers
    (traffic.py; the native's traffic_data.asm), each a number one off
    the set's (its traffic.txt's): a bump's loss, its
    push and its steps; a crash's flight, spin and hop speeds, its push and
    its steps; and tc_make's model, by a random number or by
    the speed's band (its 168, its cpl and an rrca)."""
    t = cars_of()
    b, c = t['bump'], t['crash']
    model = 24 if t['models'] == 'speed' else 20       # (tc_make's and 6: after its cpl, or its call; its
    out = [('tc3_start', 'tc_make', model, b'\xE6\x0E',       # instructions on)
            'its model: and 6 -> and #0E (a number past 4)'),
           ('tc3_start', 'tc_make', model + 2, b'\x00', 'its model\'s number 0-3 (its inc a left out)'),
           ('tc4_start', 'tc_make', model + 5, b'\x36\x01', 'its model\'s high byte 1 (ld (hl),0 -> ld (hl),1)')]
    if t['models'] == 'speed':
        out += [('tc3_start', 'tc_make', 19, b'\xD6\xA0',
                 'its model by the band: sub #A8 -> sub #A0 (the bands 8 off: the speed\'s own bits 4-5)'),
                ('tc3_start', 'tc_make', 23, b'\x00', 'its model by the band: cpl left out (the van the fastest)'),
                ('tc4_start', 'tc_make', 22, b'\x00', 'its model by the band: an rrca left out (bits 3-4)')]
    out += [('cr_step', 'cr_hit', 9, bytes([0xD6, b['loss'] - 1]), f'the bump\'s speed +29 less #{b["loss"] - 1:02X}'),
            ('cr_step', 'cr_hit', 13, bytes([0x11, b['push'] + 1, b['steps']]), f'the bump\'s push {b["push"] + 1}'),
            ('cr_step', 'cr_hit', 13, bytes([0x11, b['push'], b['steps'] + 1]),
             f'the bump\'s push {b["steps"] + 1} steps'),
            ('cr_step', 'cr_crash', 7, bytes([0xFE, c['flight'] + 2]), f'the flight past #{c["flight"] + 1:02X}'),
            ('cr_step', 'cr_crash', 10, bytes([0xFE, c['spin'] + 2]), f'the turns #0F past #{c["spin"] + 1:02X}'),
            ('cr_step', 'cr_pace', 1, bytes([0xFE, c['hop'] + 2]), f'the hop to #{c["hop"] + 1:02X}'),
            ('cr_step', 'cr_thrown', 1, bytes([0x11, c['push'] - 1, c['steps']]), f'a crash\'s push {c["push"] - 1}'),
            ('cr_step', 'cr_thrown', 1, bytes([0x11, c['push'], c['steps'] - 1]),
             f'a crash\'s push {c["steps"] - 1} steps')]
    return out


MUTANTS = (
    ('math_random', 'math_random', 3, b'\xE6\xA1', 'and #A0 -> and #A1: bit 8 in the parity'),
    ('math_random', 'math_random', 6, b'\x00\x00', 'xor #01 left out: bits 15 and 13 apart not counted'),
    ('math_random', 'math_r1', 0, b'\xE6\x10', 'and #11 -> and #10: bit 0 out of the parity'),
    ('math_random', 'math_r2', 0, b'\xED\x52', 'adc hl,hl -> sbc hl,de'),
    ('math_random', 'math_r2', 2, b'\x21\x3D\x73', 'the reseed #733C -> #733D (a seed of 0 only)'),
    ('math_random', 'math_r3', 1, b'\xED\x57', 'ld a,r -> ld a,i'),
    ('math_random', 'math_r3', 2, b'\xAC', 'xor l -> xor h, after ld a,r'),
    ('math_random', 'math_r3', 0, STRAY, 'ld (v_random),hl, then a stray write'),
    ('math_mul8', 'math_mul8', 1, b'\x06\x07', 'ld b,8 -> ld b,7: a bit short'),
    ('math_mul8', 'math_mul8', 2, b'\x00\x00', 'ld d,0 left out: D as given'),
    ('math_mul8', 'math_mul8', 3, b'\x00', 'ld l,d left out: L as given'),
    ('math_mul8', 'math_m8', 1, b'\x38', 'jr nc -> jr c: the bits the other way'),
    ('math_mul16', 'math_mul16', 14, b'\x00\x00', 'B 0: a step\'s adc a,0 left out (a carry out of HL lost)'),
    ('math_mul16', 'math_mul16', 46, b'\x16\x01', 'B 0: ld d,0 -> ld d,1'),
    ('math_mul16', 'math_mbc', 92, b'\x00', 'the middle bytes\' carry into D lost'),
    ('math_mul16', 'math_mbc', 100, b'\x00', 'the low half\'s carry through E into D lost'),
    ('math_mul16', 'math_mout', 0, b'\x00', 'the caller\'s A not put back'),
    ('math_mul16', 'math_md0', 0, b'\x00', 'D 0: the product\'s high byte left out'),
    ('math_mul16_signed', 'math_mul16_signed', 1, b'\xA9', 'xor b -> xor c: the sign from C'),
    ('math_mul16_signed', 'math_mul16_signed', 10, b'\x00', 'xor a left out: A the sign\'s when positive'),
    ('math_mul16_signed', 'math_negde', 4, b'\x92', 'sbc a,d -> sub d: DE\'s negation\'s borrow lost'),
    ('math_mul16_by_signed', 'math_mul16_by_signed', 2, b'\xFA', 'jp p -> jp m: the sign the other way'),
    ('math_mul16_by_signed', 'math_negbc', 4, b'\x90', 'sbc a,b -> sub b: BC\'s negation\'s borrow lost'),
    ('math_mul16_by_signed', 'math_neg32', 7, b'\x93', 'sbc a,e -> sub e: the product\'s negation\'s borrow lost'),
    ('math_div8', 'math_div8', 0, b'\x00', 'xor a left out: the remainder starts at the caller\'s A'),
    ('math_div8', 'math_div8', 1, b'\xCB\x73', 'bit 7,e -> bit 6,e: E #80 up on the 8-bit steps'),
    ('math_div8', 'math_div8', 5, b'\xBA', 'cp e -> cp d: the first step'),
    ('math_div8', 'math_d8', 2, b'\x00\x00', 'E #80 up: A past 8 bits not taken as past E'),
    ('math_div16', 'math_div16', 0, b'\xCB\x7A', 'the same bytes (a control: none differ)'),
    ('math_div16', 'math_div16', 0, b'\xCB\x72', 'bit 7,d -> bit 6,d: DE #8000-#BFFF on the fast path'),
    ('math_div16', 'math_div16', 3, b'\xED\x5A', 'sbc hl,de -> adc hl,de: the fast path\'s test'),
    ('math_div16', 'math_div16', 9, b'\x00\x00', 'the first step\'s borrow not put back'),
    ('math_div16', 'math_div16', 88, b'\x00', 'cpl left out: the quotient\'s high byte complemented'),
    ('math_div16', 'math_div16', 93, b'\x00', 'ld e,a left out: E as given'),
    ('math_div16', 'math_d16n', 2, b'\x00\x00', 'the general steps: the last bit not taken in'),
    ('math_div16', 'math_d16', 0, b'\x00', 'the general steps: ccf left out, the bits complemented'),
    ('math_div16', 'math_d16c', 2, b'\x19\x00', 'the general steps: put back without HL\'s 17th bit'),
    ('math_div16_signed', 'math_div16_signed', 2, b'\xAD', 'xor h -> xor l: the sign from L'),
    ('math_div16_signed', 'math_div16_signed', 12, b'\x9F', 'sbc a,b -> sbc a,a: the dividend\'s third byte\'s negation'),
    ('math_div16_signed', 'math_sd', 4, b'\x3E\x01', 'ld a,0 -> ld a,1: A when positive'),
    ('score_add', 'score_add', 3, b'\x00', 'ret nz left out: counted while v_hud_off is set'),
    ('score_add', 'score_add', 12, b'\x8E', 'add a,(hl) -> adc a,(hl): a carry in first'),
    ('score_add', 'score_add', 13, b'\x00', 'daa left out (the lowest byte\'s)'),
    ('score_add', 'score_add', 16, b'\x13', 'dec de -> inc de: the entry\'s next byte the wrong way'),
    ('score_add', 'score_add', 32, b'\x00', 'the top byte not stored'),
    ('score_add', 'score_add', 35, b'\x00', 'v_score_redraw not set: the score not drawn again'),
    ('score_add', 'score_add', 36, b'\x00', 'ex de,hl left out: DE not v_score_redraw'),
    ('clock_tick', 'clock_tick', 4, b'\x00', 'the stage\'s frames not counted'),
    ('clock_tick', 'clock_tick', 6, b'\x00', 'inc l left out: the low byte\'s carry into itself'),
    ('clock_tick', 'clock_tick', 3, STRAY, 'ld hl,v_lap_time, then a stray write'),
    ('clock_tick', 'clock_second', 2, b'\xF8', 'ret p -> ret m'),
    ('clock_tick', 'clock_second', 3, b'\x36\x3A', 'the second\'s frames 59 -> 58'),
    ('clock_tick', 'clock_second', 8, b'\x00', 'daa left out'),
    ('clock_tick', 'clock_second', 10, b'\x2E\xFE', 'the time\'s flag #FF -> #FE'),
    ('clock_tick', 'clock_up', 3, b'\x3E\x17', 'the time up\'s object #18 -> #17'),
    ('lap_time', 'lap_time', 2, b'\x11\xF1\xF1', 'a minute\'s frames -3600 -> -3599'),
    ('lap_time', 'lap_tens_k', 1, b'\xD6\x09', 'sub 10 -> sub 9'),
    ('lap_time', 'lap_tenths', 6, b'\xFE\xBD', 'cp #BC -> cp #BD: 5 left over 10'),
    ('lap_time', 'lap_hundredths', 2, b'\xE6\x03', 'and #01 -> and #03: R\'s bit 1 too'),
    ('lap_time', 'lap_hundredths', 5, b'\x3E\x41', 'v_lap_shown #40 -> #41'),
    ('bonus_step', 'bonus_step', 7, b'\xFE\x13', 'cp #12 -> cp #13: the race loop\'s job'),
    ('bonus_step', 'bonus_on', 3, b'\xD6\x02', 'sub 1 -> sub 2: the pause a frame short'),
    ('bonus_step', 'bonus_tenth', 9, b'\x16\x09', 'ld d,10 -> ld d,9: a tenth short'),
    ('bonus_step', 'bonus_point', 2, b'\xCB\x4A', 'bit 0,d -> bit 1,d: the tick\'s frames'),
    ('bonus_step', 'bonus_add', 0, b'\x3E\x50', 'the points\' entry #54 -> #50'),
    ('bonus_step', 'bonus_done', 0, b'\x3E\x1F', 'the pause 30 -> 31'),
    ('bonus_step', 'bonus_last', 2, b'\x00', 'ret nz left out: 0 at once'),
    ('lap_shown', 'lap_shown', 0, b'\x00', 'dec a left out'),
    ('lap_shown', 'lap_shown', 3, b'\xD6\x49', 'sub #48 -> sub #49'),
    ('lap_shown', 'lap_shown', 5, b'\x00', 'or (hl) left out: shown while the car crashes'),
    ('rk_digits', 'rk_digits', 0, b'\x01\x00\x06', 'ld bc,#0700 -> #0600: six digits'),
    ('rk_digits', 'rk_digits', 0, STRAY, 'ld bc,#0700, then a stray write'),
    ('rk_digits', 'rk_digit_hi', 5, b'\x00', 'three rrca\'s, not four'),
    ('rk_digits', 'rk_digit', 0, b'\xE6\x07', 'and #0F -> and #07'),
    ('rk_digits', 'rk_digit', 2, b'\x0E\x02', 'ld c,1 -> ld c,2: the digits after the first'),
    ('rk_digits', 'rk_digit_0', 5, b'\xCB\x48', 'bit 0,b -> bit 1,b: the digits\' order'),
    ('rk_digits', 'rk_digit_end', 0, b'\x3E\x02', 'the last #01 -> #02'),
    ('rk_put', 'rk_put_k', 1, b'\x00', 'inc hl left out'),
    ('rk_put', 'rk_put_k', 3, b'\xC2', 'jp z -> jp nz: the zeros put'),
    ('rk_put', 'rk_put', 0, b'\x0E\x02', 'the attribute #01 -> #02'),
    ('rk_put', 'rk_put_0', 1, b'\x00', 'a zero\'s place one byte, not two'),
    ('rk_time', 'rk_time', 1, b'\x11\xF1\xF1', 'a minute\'s frames -3600 -> -3599'),
    ('rk_time', 'rk_time_m', 3, STRAY, 'ld (ix+0),a, then a stray write'),
    ('rk_time', 'rk_time_m', 5, b'\xDD\x36\x04\x2A', 'the seconds\' mark #29 -> #2A'),
    ('rk_time', 'rk_time_m', 8, b'\x1E\x3B', 'ld e,60 -> 59'),
    ('rk_time', 'rk_time_s', 3, b'\xC6\x0A', 'add a,11 -> add a,10'),
    ('rk_time', 'rk_time_t', 1, b'\xD6\x05', 'sub 6 -> sub 5'),
    ('rk_time', 'rk_time_t', 5, b'\xC6\x0C', 'add a,13 -> add a,12'),
    ('rk_time', 'rk_time_t', 8, b'\x3E\x0A', 'the hundredths\' cap 9 -> 10'),
    ('rk_time', 'rk_time_h', 1, b'\xED\x57', 'ld a,r -> ld a,i'),
    ('rk_time', 'rk_time_h', 2, b'\xE6\x03', 'and 1 -> and 3'),
    ('rk_time', 'rk_time', 2, b'\xAF', 'xor a -> xor a (a control: none differ)'),
    ('cd_lights', 'cd_lights', 1, b'\x34', 'dec (hl) -> inc (hl): the frames to the next light up'),
    ('cd_lights', 'cd_lights', 3, b'\x36\x3B', 'a light\'s frames 60 -> 59'),
    ('cd_lights', 'cd_lights', 6, b'\xFE\x05', 'the lights 4 -> 5'),
    ('cd_lights', 'cd_lights', 9, b'\xB7', 'or a -> or a (a control: none differ)'),
    ('cd_lights', 'cd_lights', 10, b'\xC8', 'ret nz -> ret z: the song at every light but the first'),
    ('cd_lights', 'cd_lights', 12, b'\xE6\x07', 'the choice & 3 -> & 7'),
    ('cd_lights', 'cd_lights', 13, b'\xC6\x82', 'the song #81 + the choice -> #82 +'),
    ('cd_lights', 'cd_lights', 14, STRAY, 'ld (v_sound_cmd),a, then a stray write'),
    ('cd_flagman', 'cd_flagman', 4, b'\xDA', 'jp nc,fl_up -> jp c: waving\'s parts as the flag\'s up'),
    ('cd_flagman', 'cd_flagman', 5, b'\x01\x05\x01', 'waving\'s last picture 6 -> 5'),
    ('cd_flagman', 'cd_flagman', 6, b'\x11\x04\x08', 'waving\'s pictures every 6 frames -> 5'),
    ('cd_flagman', 'cd_flagman', 6, b'\x11\x05\x09', 'a pause\'s first picture 8 -> 9 after the waves'),
    ('cd_flagman', 'cd_flagman', 10, b'\x00', 'ret c left out: done, on as a pause'),
    ('cd_flagman', 'cd_flagman', 11, b'\x01\x09\x07', 'a pause\'s first picture 8 -> 7'),
    ('cd_flagman', 'cd_flagman', 12, b'\x11\x06\x01', 'a pause\'s pictures every 8 frames -> 7'),
    ('cd_flagman', 'fl_part', 1, b'\xF8', 'ret p -> ret m: the frames\' test the other way'),
    ('cd_flagman', 'fl_part', 2, STRAY, 'ld (iy+27),e, then a stray write'),
    ('cd_flagman', 'fl_part', 5, b'\xDA', 'jp nc -> jp c: past the last picture the other way'),
    ('cd_flagman', 'fl_round', 2, b'\xC8', 'ret nz -> ret z: the count\'s end at once'),
    ('cd_flagman', 'fl_round', 4, b'\x00\x00\x00', 'the next count\'s place not moved on'),
    ('cd_flagman', 'fl_round', 7, b'\x09', 'add hl,bc -> add hl,bc (a control: none differ)'),
    ('cd_flagman', 'fl_round', 14, b'\xEE\x0C', 'xor 4 -> xor 12: bit 3 too, the other part done'),
    ('cd_flagman', 'fl_done', 0, b'\xFD\x36\x01\x0B', 'done\'s picture #0A -> #0B'),
    ('cd_flagman', 'fl_down', 1, b'\xFE\x03', 'the flag up at the third light, not the second'),
    ('cd_flagman', 'fl_up', 4, b'\xFD\x36\x1A\x04', 'the first waves 5 -> 4'),
    ('cd_flagman', 'fl_counts', 4, b'\x02', 'the last pause\'s count 3 -> 2'),
    ('tc3_start', 'tc3_start', 2, STRAY, 'ld (v_slot3_shown),a, then a stray write'),
    ('tc3_start', 'tc3_start', 4, b'\x01\x1C\x25', 'its picture +1 #24 -> #25'),
    ('tc4_start', 'tc4_start', 2, b'\x32\x06\x42', 'its flag v_slot4_shown -> v_slot3_shown'),
    ('tc4_start', 'tc4_start', 4, b'\x01\x26\x2D', 'its +19 #25 -> #26'),
    ('tc3_start', 'tc_make', 0, b'\x00\x00\x00', 'its type not one on (inc (iy+0) left out)'),
    ('tc3_start', 'tc_make', 5, b'\xCB\x3F', 'srl a -> srl a (a control: none differ)'),
    ('tc3_start', 'tc_make', 6, b'\x00\x00', 'x: n + n/2 (an srl a left out)'),
    ('tc4_start', 'tc_make', 9, b'\x00\x00', 'x: past 255\'s carry lost (rl d left out)'),
    ('tc3_start', 'tc_make', 10, b'\xD6\xA1', 'x: less 160 -> less 161'),
    ('tc4_start', 'tc_make', 13, b'\xDE\x01', 'x\'s high byte: sbc a,0 -> sbc a,1'),
    ('tc3_start', 'tc_make', 11, STRAY, 'ld (iy+6),a, then a stray write'),
    ('tc3_start', 'tc_make', 16, b'\xE6\x1F', 'its speed: and #3F -> and #1F'),
    ('tc4_start', 'tc_make', 17, b'\xD6\x57', 'its speed #A8 + n -> #A9 + n'),
    # (tc_make's model: traffic_mutants, by the course set's numbers)
    ('tc3_step', 'tc3_step', 2, b'\x18', 'jr nz -> jr: never moved'),
    ('tc3_step', 'tc3_step', 8, b'\x00', 'the difference\'s borrow lost (dec h left out)'),
    ('tc3_step', 'tc3_4x', 0, b'\x00', 'the speed difference x 2 only (an add hl,hl left out)'),
    ('tc3_step', 'tc3_4x', 2, b'\xFD\x5E\x0A', 'ld e,(iy+11) -> ld e,(iy+10)'),
    ('tc4_step', 'tc4_4x', 8, b'\xB4', 'or h -> or h (a control: none differ)'),
    ('tc4_step', 'tc4_4x', 9, b'\x00', 'ret m left out: at the horizon pulling away, gone'),
    ('tc3_step', 'tc3_on', 1, b'\xFE\x31', 'passed at #31, not #30'),
    ('tc3_step', 'tc3_on', 5, b'\xFE\x19', 'the touch from #19, not #18'),
    ('tc4_step', 'tc4_on', 3, STRAY, 'ld (iy+11),l, then a stray write'),
    ('tc4_step', 'tc4_on', 4, b'\xFD\x77\x0B', 'its depth\'s high byte into +11'),
    ('tc3_step', 'tc3_place', 1, b'\x21\x07\x42', 'its flag v_slot3_shown -> v_slot4_shown'),
    ('tc3_step', 'tc_pics+24', 0, b'\x08', 'the picture at depth #18 +7 -> +8'),
    ('tc3_step', 'tc_show', 6, STRAY, 'ld (iy+1),a, then a stray write'),
    ('tc4_step', 'tc_show', 8, b'\xFE\x0B', 'the car\'s big pictures from #0B, not #0A'),
    ('tc4_step', 'tc_show', 10, b'\x36\x01', 'its flag 0 -> 1'),
    ('tc3_step', 'tc_off', 4, b'\x00', 'ret m left out: past the horizon, the points too'),
    ('tc3_step', 'tc_off', 5, b'\x3E\x4F', 'the points #50 -> #4F (the adder\'s step)'),
    ('tc4_step', 'tc_off', 1, b'\x00\x00\x00', 'gone, its depth not cleared'),
    ('tc4_step', 'tc_off', 2, STRAY, 'ld (iy+0),a, then a stray write'),
    ('tc_touch', 'tc_touch', 1, b'\x11\x5E\x00', 'the table\'s byte #5E, not #5F'),
    ('tc_touch', 'tc_touch', 4, b'\xD6\x7E', 'the byte less #7E, not #7F'),
    ('tc_touch', 'tc_touch', 8, b'\x00', '#7F\'s 0 lost (inc d left out): -#100'),
    ('tc_touch', 'tch_mul', 3, b'\x4C', 'ld c,h -> ld c,h (a control: none differ)'),
    ('tc_touch', 'tch_mul', 4, b'\x42', 'ld b,e -> ld b,d: the product\'s top byte'),
    ('tc_touch', 'tch_mul', 6, b'\x11\x81\x00', 'the screen\'s middle #80 -> #81'),
    ('tc_touch', 'tch_mul', 22, b'\xFE\xDD', 'the car to the left from -#23, not -#24'),
    ('tc_touch', 'tch_mul', 25, b'\xC6\x05', 'x 5 more, not 4'),
    ('tc_touch', 'tch_mul', 27, STRAY, 'ld (iy+6),a, then a stray write'),
    ('tc_touch', 'tch_mul', 33, b'\xFE\x9F', 'the right clamp from #9F'),
    ('tc_touch', 'tch_mul', 35, b'\xFD\x36\x06\x9F', 'clamped to 159, not 160'),
    ('tc_touch', 'tch_left', 1, b'\xFE\x25', 'the car to the right to #24, not #23'),
    ('tc_touch', 'tch_left', 9, STRAY, 'ld (iy+7),a, then a stray write'),
    ('tc_touch', 'tch_left', 10, b'\x00', 'ret p left out: the left clamp on x not negative too'),
    ('tc_touch', 'tch_left', 12, b'\xFE\x5F', 'the left clamp under #5F'),
    ('tc_touch', 'tch_left', 15, b'\xFD\x36\x07\xFE', 'clamped to #FE60'),
    ('col_check', 'col_check', 2, b'\x06\x07', 'slots 3-9 only (ld b,8 -> 7)'),
    ('col_check', 'col_k', 0, STRAY, 'ld a,(ix+0), then a stray write'),
    ('col_check', 'col_k', 3, b'\xFE\x1F', 'the gate\'s type #1E -> #1F'),
    ('col_check', 'col_k', 7, b'\x00\x00', 'a slot with no picture hit too'),
    ('col_check', 'col_k', 9, b'\xD6\x2B', 'the depths from #2B'),
    ('col_check', 'col_k', 10, b'\xFE\x05', 'the depths to #30'),
    ('col_check', 'col_k', 14, b'\x00\x00', 'off the screen (+3) hit too'),
    ('col_check', 'col_k', 17, b'\xC6\x1C', 'the window one to the left (#1B -> #1C)'),
    ('col_check', 'col_k', 18, b'\xFE\x37', 'the window #38 -> #37 wide'),
    ('col_check', 'col_k', 21, b'\xD6\x1B', 'the car\'s x from #1B (its window wrapping)'),
    ('col_check', 'col_k', 22, b'\xFE\xC9', 'the car\'s x to #E4 (its window wrapping)'),
    ('col_check', 'col_next', 2, b'\xAF', 'xor a -> xor a (a control: none differ)'),
    ('col_check', 'col_gate', 2, b'\x00\x00', 'the gate hit with v_off_road 0'),
    ('col_check', 'col_gate', 4, b'\xD6\x29', 'the gate\'s depths from #29'),
    ('col_check', 'col_gate', 5, b'\xFE\x07', 'the gate\'s depths to #2E'),
    ('col_check', 'col_hit', 0, b'\x3E\xFE', 'a hit #FF -> #FE'),
    ('spawn_roadside', 'spawn_roadside', 6, b'\x00', 'ret c left out: the entry before its distance'),
    ('spawn_roadside', 'spawn_roadside', 8, b'\x21\xC0\x43', 'the slots from 6, not 5'),
    ('spawn_roadside', 'spawn_roadside', 10, b'\x06\x05', 'slots 5-9 only'),
    ('spawn_roadside', 'sp_new', 3, b'\x00', 'its +19 the type (an inc hl left out)'),
    ('spawn_roadside', 'sp_new', 6, STRAY, 'ld (v_object_list),hl, then a stray write'),
    ('spawn_roadside', 'sp_new', 9, b'\xFD\xE1', 'pop iy -> pop iy (a control: none differ)'),
    ('spawn_roadside', 'sp_new', 10, b'\x06\x07', 'the slot\'s last 4 bytes not cleared'),
    ('spawn_roadside', 'sp_clear', 10, b'\xFD\x73\x14', 'its +19 -> +20'),
    ('spawn_traffic', 'spawn_traffic', 1, b'\xEE\x03', 'the car\'s object 3, not 2'),
    ('spawn_traffic', 'spawn_traffic', 5, b'\x00', 'the object\'s and the goal\'s test left out'),
    ('spawn_traffic', 'spawn_traffic', 9, b'\x00', 'the car still: a car made too'),
    ('spawn_traffic', 'spawn_traffic', 12, b'\xF0', 'ret p -> ret p (a control: none differ)'),
    ('spawn_traffic', 'spawn_traffic', 12, b'\xF8', 'ret p -> ret m'),
    ('spawn_traffic', 'spawn_traffic', 13, STRAY, 'ld a,(v_spawn_period), then a stray write'),
    ('spawn_traffic', 'spawn_traffic', 15, b'\xED\x57', 'ld a,r -> ld a,i'),
    ('spawn_traffic', 'spawn_traffic', 16, b'\x17', 'rra -> rla: R\'s bit 7 for the slot'),
    ('spawn_traffic', 'spawn_traffic', 19, b'\x01\x0F\x11', 'the types the other way'),
    ('spawn_traffic', 'tr_pick', 7, b'\xC6\x0B', 'the first\'s +11, not its depth +10'),
    ('spawn_traffic', 'tr_pick', 11, b'\x00', 'the first\'s depth not tested'),
    ('spawn_traffic', 'tr_put', 2, b'\x36\x01', 'its +1 0 -> 1'),
    ('ro_sign_left', 'ro_sign_left', 4, b'\x00', 'time out: on (ret z left out)'),
    ('ro_sign_left', 'ro_l_new', 4, STRAY, 'ld (v_sign_frame),a, then a stray write'),
    ('ro_sign_left', 'ro_l_new', 5, b'\xFD\x36\x13\x2F', 'its first picture #2E -> #2F'),
    ('ro_sign_left', 'ro_l_new', 6, b'\x00\x00\x00\x00', 'bit 7 not set: the first step each step'),
    ('ro_sign_left', 'ro_l_on', 8, b'\x00', 'the speed x 3 only (an add hl,hl left out)'),
    ('ro_sign_left', 'ro_l_on', 13, b'\xFD\x8E\x0B', 'adc a,(iy+10) -> adc a,(iy+11)'),
    ('ro_sign_left', 'ro_l_on', 14, b'\xFE\x31', 'gone at #31, not #30'),
    ('ro_sign_left', 'ro_l_on', 16, STRAY, 'ld (iy+11),l, then a stray write'),
    ('ro_sign_left', 'ro_pics+14', 0, b'\x04', 'the picture at depth #0E +5 -> +4'),
    ('ro_sign_right', 'ro_sign_right', 1, b'\x18', 'jr z -> jr: the first step each step'),
    ('ro_sign_right', 'ro_r_new', 5, b'\xFD\x36\x13\x35', 'its first picture #34 -> #35'),
    ('ro_sign_right', 'ro_r_on', 2, b'\x00\x00', 'jr nz left out: moved with v_objects_still on'),
    ('ro_sign_right', 'ro_r_on', 9, b'\x7D', 'ld a,l -> ld a,l (a control: none differ)'),
    ('ro_grid_left', 'ro_grid_left', 4, b'\x4C', 'ld c,l -> ld c,h: 6 x the speed wrong'),
    ('ro_grid_left', 'ro_grid_left', 16, b'\xFD\x75\x0A', 'the depth\'s low byte into +10'),
    ('ro_grid_left', 'ro_show', 5, b'\xFD\x86\x14', 'its picture by +20, not +19'),
    ('ro_grid_left', 'ro_gone', 0, b'\xFD\x36\x00\x01', 'gone: type 1, not 0'),
    ('ro_grid_right', 'ro_grid_right', 15, b'\x30\x00', 'never gone (jr nc to the next)'),
    ('ro_grid_right', 'ro_grid_right', 17, STRAY, 'ld (iy+10),a, then a stray write'),
    ('ro_grid_right', 'ro_show', 6, STRAY, 'ld (iy+1),a, then a stray write'),
    ('ro_gate_wait', 'ro_gate_wait', 1, STRAY, 'ld hl,(v_distance), then a stray write'),
    ('ro_gate_wait', 'ro_gate_wait', 2, b'\x11\x61\xFE', 'the wait to #19F, not #1A0'),
    ('ro_gate_wait', 'ro_gate_wait', 3, b'\x19', 'add hl,de -> add hl,de (a control: none differ)'),
    ('ro_gate_wait', 'ro_gate_wait', 4, b'\xD8', 'ret nc -> ret c'),
    ('ro_checkpoint', 'ro_checkpoint', 2, b'\x00', 'ret nz left out: moved with v_objects_still on'),
    ('ro_checkpoint', 'ro_checkpoint', 22, b'\x32\x24\x42', 'its size into v_gate_size_after, not v_gate_size'),
    ('ro_checkpoint', 'ro_checkpoint', 22, STRAY, 'ld (v_gate_size),a, then a stray write'),
    ('ro_checkpoint', 'ro_gate_off', 2, b'\x00\x00\x00', 'gone: v_gate_size kept'),
    ('ro_checkpoint', 'ro_gate+11', 0, b'\x07', 'the gate at depth #0B 8 -> 7'),
    ('ro_arch_mark', 'ro_arch_mark', 1, b'\x00\x00\x00', 'the mark not gone'),
    ('ro_arch_mark', 'ro_arch_mark', 5, b'\x3C', 'on: #FF -> 1 (dec a -> inc a)'),
    ('ro_arch_mark', 'ro_arch_mark', 7, STRAY, 'ld (v_arches_on),a, then a stray write'),
    ('ro_arch_mark', 'ro_mark_off', 0, b'\x36\x02', 'v_fork_steer 1 -> 2'),
    ('ro_arch_mark', 'ro_mark_off', 1, b'\xB7', 'off: v_arches_on v_fork_steer, not 0 (xor a -> or a)'),
    ('ro_arch_start', 'ro_arch_start', 0, b'\x00\x00\x00', 'the slot not cleared (call ob_slot_clear left out)'),
    ('ro_arch_start', 'ro_arch_start', 1, b'\x00\x00\x00', 'its type not one on'),
    ('ro_arch_step', 'ro_arch_step', 6, b'\x00', 'the speed x 3 only (an add hl,hl left out)'),
    ('ro_arch_step', 'ro_arch_step', 22, b'\xFD\x77\x02', 'its size into +2, not +1'),
    ('ro_arch_step', 'ro_arch+5', 0, b'\x08', 'the arch at depth 5 9 -> 8'),
    ('ro_arch_step', 'ro_arch_off', 0, b'\xFD\x36\x00\x1E', 'gone: kept (type #1E)'),
    ('ro_timeup_start', 'ro_timeup_start', 3, b'\xB1', 'or c -> or c (a control: none differ)'),
    ('ro_timeup_start', 'ro_timeup_start', 4, b'\x00\x00', 'never gone (jr nz left out)'),
    ('ro_timeup_start', 'ro_timeup_start', 7, b'\xFD\x36\x01\x9B', 'its picture #9A -> #9B'),
    ('ro_timeup_start', 'ro_timeup_start', 9, b'\x3E\x51', 'its y and the sign\'s request #50 -> #51'),
    ('ro_timeup_start', 'ro_timeup_start', 11, STRAY, 'ld (v_sign_frame),a, then a stray write'),
    ('ro_timeup_step', 'ro_timeup_step', 2, b'\x00\x00\x00', 'jp nz,sat_out left out: v_objects_still on as off'),
    ('ro_timeup_step', 'ro_timeup_step', 8, b'\x3E\x0D', 'the state #0C -> #0D'),
    ('ro_timeup_step', 'ro_timeup_step', 9, STRAY, 'ld (v_state),a, then a stray write'),
    ('ro_timeup_step', 'ro_up_off', 0, b'\xFD\x36\x00\x19', 'gone: kept (#19)'),
    ('ro_logo_start', 'ro_logo_start', 2, b'\xFD\x36\x01\xF6', 'its picture #F7 -> #F6'),
    ('ro_logo_start', 'ro_logo_start', 3, b'\xFD\x36\x04\x55', 'its y #54 -> #55'),
    ('ro_logo_start', 'ro_logo_start', 3, STRAY, 'ld (iy+4),#54, then a stray write'),
    ('ro_logo_step', 'ro_logo_step', 1, b'\xD6\x03', 'still in state 3, not 2'),
    ('ro_logo_step', 'ro_logo_step', 3, b'\xFD\x34\x1B', 'dec (iy+27) -> inc'),
    ('ro_logo_step', 'ro_logo_step', 6, b'\x3E\x1E', 'state 3\'s frames #1F -> #1E'),
    ('ro_logo_step', 'ro_logo_step', 8, b'\x3E\x06', 'the others\' frames 7 -> 6'),
    ('ro_logo_step', 'ro_logo_n', 0, STRAY, 'ld (iy+27),a, then a stray write'),
    ('ro_logo_step', 'ro_logo_n', 2, b'\xFE\xF6', 'the wrap from #F6'),
    ('ro_logo_step', 'ro_logo_n', 6, b'\x3E\xF5', 'the wrap to #F6'),
    ('ro_logo_step', 'ro_logo_still', 1, b'\xFD\x77\x1A', 'still: +26 0, not +27'),
    ('ro_logo_step pictures', 'ro_logo_n', 5, b'\x00\x00', 'from #FF #F5, not 0 (jr z left out)'),
    ('ro_logo_step pictures', 'ro_logo_n', 3, b'\x18', 'jr c -> jr: every picture one on'),
    ('ro_gate_or_arches', 'ro_gate_or_arches', 0, STRAY, 'ld a,(v_gate_size), then a stray write'),
    ('ro_gate_or_arches', 'ro_gate_or_arches', 1, b'\xB7', 'or a -> or a (a control: none differ)'),
    ('ro_gate_or_arches', 'ro_gate_or_arches', 2, b'\xC2', 'jp z -> jp nz: the arches\' sizes with the gate'),
    ('ro_masks_again', 'ro_masks_again', 0, STRAY, 'ld a,(v_gate_size), then a stray write'),
    ('ro_masks_again', 'ro_masks_again', 1, b'\x21\x48\x42', 'the arches on by v_demo_drive, not v_arches_on'),
    ('ro_masks_again', 'ro_masks_again', 3, b'\x00', 'ret z left out: the arches looked for with v_arches_on off'),
    ('ro_masks_again', 'ro_masks_again', 4, STRAY, 'ld a,(v_gate_size) again, then a stray write'),
    ('ro_masks_again', 'ro_masks_again', 6, b'\xCA', 'jp nz -> jp z: the masks without the gate'),
    ('ro_masks_again', 'ro_masks_again', 7, b'\x21\xA2\x43', 'the arches\' sizes from +2'),
    ('ro_masks_again', 'ro_masks_again', 9, b'\x06\x05', 'slots 5-9 only'),
    ('ro_masks_again', 'ro_arches', 3, b'\xFE\x1F', 'the arches\' type #1E -> #1F'),
    ('ro_masks_again', 'ro_arches', 6, b'\xB7', 'or a -> or a (a control: none differ)'),
    ('ro_masks_again', 'ro_arches', 7, b'\x00\x00\x00', 'an arch\'s size not looked at'),
    # the sprite output (sprite_out.asm), the depth lists and the projection (project.asm;
    # its ret z on picture 0, layout_mutants')
    ('sat_out', 'sat_out', 6, STRAY, 'ld de,(v_sat_x_next), then a stray write'),
    ('sat_out', 'sat_out', 9, STRAY, 'ld hl,(v_sat_y_next), then a stray write'),
    ('sat_out game over', 'sat_out', 10, b'\xFE\x9B', 'cp #9A -> cp #9B: GAME OVER not lowered'),
    ('sat_out', 'sat_out', 7, b'\xFD\x46\x03', 'x from +3'),
    ('sat_out', 'sat_out', 11, b'\xFD\x5E\x05', 'y from +5'),
    ('sat_out', 'so_order', 0, STRAY, 'ld a,(v_sprite_order), then a stray write'),
    ('sat_out', 'so_order', 3, STRAY, 'ld (ram_cfg),bc, then a stray write'),
    ('sat_out', 'so_order', 1, b'\x87', 'or a -> add a,a: the order by v_sprite_order\'s bit 6'),
    ('sat_out', 'sl_lr', 16, b'\xCB\x70', 'bit 7,b -> bit 6,b: x\'s sign by its bit 6, left to right'),
    ('sat_out', 'sl_lr', 19, b'\xFE\xC1', 'cp #C0 -> cp #C1: the left\'s clip from x0 #C1'),
    ('sat_out', 'lu_test', 2, b'\x00', 'an add a,a left out: the right\'s clip by 4 x the columns'),
    ('sat_out', 'lu_test', 7, b'\x00\x00\x00\x00', 'the rows\' start not stored, left to right'),
    ('sat_out', 'lc_left', 5, b'\x00', 'inc a left out: a column fewer not shown at the left'),
    ('sat_out', 'lc_left', 15, b'\x38', 'jr nc,sl_none -> jr c: none shown where some are, the left\'s clip'),
    ('sat_out', 'lc_left', 16, b'\xED\x4C', 'neg -> neg (a control: none differ)'),
    ('sat_out', 'lc_left', 19, b'\xE6\x0F', 'and 7 -> and #0F: the first shown\'s x by 4 bits, the left\'s clip'),
    ('sat_out', 'lc_left', 7, b'\x57', 'ld e,a -> ld d,a: a row\'s skip as it was, the left\'s clip'),
    ('sat_out', 'lc_right', 6, b'\x00', 'inc a left out: a column fewer at the right\'s edge'),
    ('sat_out', 'lc_right', 11, b'\x57', 'ld e,a -> ld d,a: a row\'s skip as it was, the right\'s clip'),
    ('sat_out', 'lu_tile', 0, b'\xCB\x4E', 'bit 0,(hl) -> bit 1,(hl): the blank tiles by bit 1'),
    ('sat_out', 'lu_tile', 8, b'\xC6\x07', 'add a,8 -> add a,7: the columns 7 apart, left to right'),
    ('sat_out', 'lc_tile', 8, b'\xC6\x07', 'add a,8 -> add a,7: the columns 7 apart, left to right clipped'),
    ('sat_out', 'lu_skip', 0, b'\xC6\x00', 'a blank tile\'s x not stepped, left to right'),
    ('sat_out', 'lu_more', 1, b'\xC6\x11', 'a row\'s y + #11, left to right'),
    ('sat_out', 'lu_more', 0, b'\x79', 'ld a,c -> ld a,c (a control: none differ)'),
    ('sat_out', 'lc_more', 1, b'\xC6\x11', 'a row\'s y + #11, left to right clipped'),
    ('sat_out', 'lu_row', 2, b'\x06\x00', 'ld b,0 -> ld b,0 (a control: none differ)'),
    ('sat_out', 'sl_rl', 16, b'\xCB\x70', 'bit 7,b -> bit 6,b: x\'s sign by its bit 6, right to left'),
    ('sat_out', 'rr_neg', 10, b'\xFE\x41', 'cp #40 -> cp #41: the right\'s clip from xr #41'),
    ('sat_out', 'rr_past', 1, b'\x38', 'jr nc,rc_left -> jr c: past #FF under #40 as those down to 0'),
    ('sat_out', 'rc_right', 5, b'\x00', 'inc a left out: a column fewer not shown at xr 8k'),
    ('sat_out', 'rc_right', 19, b'\xF6\xF0', 'or #F8 -> or #F0: the first shown\'s x 8 more, the right\'s clip'),
    ('sat_out', 'rc_left', 5, b'\x00', 'inc a left out: a column fewer at the left\'s edge, right to left'),
    ('sat_out', 'ru_all', 1, b'\x00\x00\x00\x00', 'the rows\' start not stored, right to left'),
    ('sat_out', 'ru_all', 3, b'\x00', 'add a,a left out: a row\'s skip the columns, right to left'),
    ('sat_out', 'ru_all', 5, b'\x57', 'ld e,a -> ld d,a: a row\'s skip as it was, right to left'),
    ('sat_out', 'rl_tile', 8, b'\xD6\x07', 'sub 8 -> sub 7: the columns 7 apart, right to left'),
    ('sat_out', 'rl_skip', 0, b'\xD6\x00', 'a blank tile\'s x not stepped, right to left'),
    ('sat_out', 'rl_more', 1, b'\xC6\x0F', 'a row\'s y + #0F, right to left'),
    ('sat_out', 'sl_end', 5, STRAY, 'ld (v_sat_x_next),de, then a stray write, left to right'),
    ('sat_out', 'rl_end', 7, STRAY, 'ld (v_sat_x_next),de, then a stray write, right to left'),
    ('sat_out', 'sl_end', 0, b'\x01\xC4\x7F', 'base 1 back as C4, left to right'),
    ('sat_out', 'rl_end', 2, b'\x01\xC4\x7F', 'base 1 back as C4, right to left'),
    ('sat_out', 'sl_none', 0, b'\x01\xC4\x7F', 'base 1 back as C4, none shown'),
    ('sat_out', 'sl_end', 3, b'\x00\x00\x00', 'ld (v_sat_y_next),hl left out, left to right'),
    ('sat_out', 'rl_end', 7, b'\x00\x00\x00\x00', 'ld (v_sat_x_next),de left out, right to left'),
    ('sat_out', 'lc_left', 21, b'\x00\x00\x00\x00', 'the left clip\'s rows\' start not stored: the stale immediate'),
    ('sat_out', 'lc_right', 7, b'\x00\x00\x00', 'the right clip\'s shown not stored'),
    ('sat_out', 'lc_right', 14, b'\x00\x00\x00', 'the right clip\'s first x not stored'),
    ('sat_out', 'rc_left', 6, b'\x00\x00\x00', 'right to left, those down to 0: the shown not stored'),
    ('sat_out', 'rc_right', 20, b'\x00\x00\x00', 'right to left, the right\'s clip: the first x not stored'),
    ('sat_out', 'lu_test', 7, [('lu_test', 7, lambda g: b'\xED\x43' + (g.sym['lc_row'] + 1).to_bytes(2, 'little'))],
     'all shown: the rows\' start stored into lc_row, not lu_row'),
    ('sat_out', 'lu_test', 6, b'\x30', 'jr c,lc_right -> jr nc: all shown taken as clipped'),
    ('sat_out', 'sl_none', 2, b'\x00\x00', 'none shown: out (c),c left out, C6 left in'),
    ('sat_out', 'rr_neg', 9, b'\x30', 'x #80 up: jr c,rr_past -> jr nc'),
    ('pl_add', 'pl_add', 0, STRAY, 'ld a,(iy+10), then a stray write'),
    ('pl_add', 'pl_add', 1, b'\xFE\x2F', 'cp #30 -> cp #2F: depth #2F not listed'),
    ('pl_add', 'pl_add', 15, b'\xFE\x08', 'cp 7 -> cp 8: a list of 8'),
    ('pl_add', 'pl_add', 17, b'\x00', 'inc (hl) left out: the count not raised'),
    ('pl_add', 'pl_add', 18, b'\x00', 'inc a left out: the slot over the last'),
    ('pl_add', 'pl_add', 8, b'\xE6\x0F', 'and #0F -> and #0F (a control: none differ)'),
    ('pl_sprites', 'pl_sprites', 0, STRAY, 'ld hl,v_depth_lists_last, then a stray write'),
    ('pl_sprites', 'pl_sprites', 2, b'\x06\x17', 'ld b,#18 -> #17: depths 0 and 1 not drawn'),
    ('pl_sprites', 'pl_turn', 7, STRAY, 'ld hl,(v_sat_y_next), then a stray write'),
    ('pl_sprites', 'pl_turn', 8, b'\x36\xD1', 'the table\'s end #D1'),
    ('pl_sprites', 'pl_draw', 13, b'\x00\x00\x00', 'the sprites not drawn'),
    ('pl_sprites', 'pl_turn', 3, b'\xBE', 'cp (hl) -> cp (hl) (a control: none differ)'),
    ('pl_sprites', 'pl_draw', 4, b'\x07', 'add a,a -> rlca (a control: a count under #80)'),
    ('pl_sprites', 'pl_turn', 5, b'\x00', 'the second add hl,de left out: a list a turn, depths #17 down not drawn'),
    ('pl_sprites', 'pl_sprites', 0, [('pl_sprites', 0, lambda g: b'\x21' + (word(g.base, g.sym['pl_sprites'] + 1) - 0x2F0).to_bytes(2, 'little')),
                           ('pl_sprites', 1, b'\x11\x10\x00'), ('pl_draw', 19, b'\x11\x10\x00')],
     'the lists near to far (from v_depth_lists up, DE +#10 at both places)'),
    ('pl_sprites', 'pl_draw', 4, [('pl_draw', 4, b'\x2C'), ('pl_draw', 5, b'\x2C'), ('pl_draw', 6, b'\x00')],
     'every slot drawn as its list\'s entry 1 (inc l twice, not the count doubled)'),
    ('pr_car3', 'pr_car3', 2, STRAY, 'ld hl,(v_depth_table), then a stray write'),
    ('pr_car3', 'pr_car3', 8, b'\x00', 'inc a left out: the first car\'s y as the second\'s'),
    ('pr_car3', 'pr_car', 13, b'\xD6\x80', 'sub #7F -> sub #80: the scale one less'),
    ('pr_car3', 'pr_car', 25, b'\x01\x81\x00', 'ld bc,#80 -> #81'),
    ('pr_car3', 'pr_put', 4, b'\x00', 'ret z left out: on the screen as off'),
    ('pr_car4', 'pr_car4', 6, b'\xE6\xFF', 'and #FE -> and #FF: y\'s bit 0 kept'),
    ('pr_car4', 'pr_car', 17, b'\x53', 'ld d,a -> ld d,e: the scale\'s high byte its low'),
    ('pr_car4', 'pr_car', 18, STRAY, 'ld c,(iy+6), then a stray write'),
    ('pr_car4', 'pr_car', 6, b'\x26\xCC', 'the scroll table\'s page one on'),
    ('pr_roadside_left', 'pr_roadside_left', 8, STRAY, 'ld (iy+4),a, then a stray write'),
    ('pr_roadside_left', 'pr_roadside_left', 11, b'\x00', 'dec a left out: the next row\'s middle'),
    ('pr_roadside_left', 'pr_roadside_left', 21, b'\x9F', 'sbc a,a -> sbc a,a (a control: none differ)'),
    ('pr_roadside_left', 'pr_roadside_left', 20, b'\x07', 'rla -> rlca (a control: the carry bit 7\'s either way)'),
    ('pr_roadside_left', 'pr_put', 1, STRAY, 'ld (iy+3),h, then a stray write'),
    ('pr_roadside_right', 'pr_roadside_right', 8, STRAY, 'ld (iy+4),a, then a stray write'),
    ('pr_roadside_right', 'pr_roadside_right', 16, b'\x06\x00', 'ld b,1 -> ld b,0: no #100'),
    ('pr_roadside_right', 'pr_roadside_right', 17, b'\xFA', 'jp p -> jp m: the #100 the other way'),
    ('pr_roadside_right', 'pr_roadside_right', 14, b'\x96', 'sub (hl) -> sub (hl) (a control: none differ)'),
    ('goal_step', 'goal_step', 1, b'\xB7', 'or a -> or a (a control: none differ)'),
    ('goal_step', 'goal_step', 2, b'\x00', 'ret z left out: v_goal 0 as past 6'),
    ('goal_step', 'goal_step', 9, b'\x11\x97\x00', 'the first limit 150 -> 151'),
    ('goal_step', 'goal_step', 12, b'\x1E\x65', 'the second limit 100 -> 101'),
    ('goal_step', 'goal_step', 15, b'\x1E\x00', 'stopped: the speed under 1 -> under 0 (never)'),
    ('goal_step', 'goal_slow', 3, b'\xD8', 'ret nc -> ret c: on at the speed\'s limit and past'),
    ('goal_step', 'goal_slow', 6, b'\xFE\x07', 'the ending from v_goal 6 -> 7'),
    ('goal_step', 'goal_end', 0, b'\x3E\xFE', 'v_bg_scroll #FF -> #FE'),
    ('goal_step', 'goal_end', 2, b'\x3E\x11', 'the ending\'s state #12 -> #11'),
    ('goal_step', 'goal_end', 3, STRAY, 'ld (v_state),a, then a stray write'),
    ('goal_step', 'goal_1', 0, b'\x3E\x03', 'v_goal 1 -> 3, not 2'),
    ('goal_step', 'goal_1', 2, b'\x3E\x15', 'the goal\'s set #14 -> #15'),
    ('goal_step', 'goal_2', 2, b'\xC8', 'ret nz -> ret z: the bonus on while the stream is busy'),
    ('goal_step', 'goal_2', 6, b'\x1E\x05', 'the tenths by 6 -> by 5'),
    ('goal_step', 'goal_2', 9, b'\x67', 'ld h,l -> ld h,a: the seconds as the tenths'),
    ('goal_step', 'goal_2', 11, STRAY, 'ld (v_bonus_seconds),hl, then a stray write'),
    ('goal_step', 'goal_1', 1, STRAY_C6, 'ld (v_goal),a, then a stray write into C6 (the goal\'s set\'s path)'),
    ('goal_step', 'goal_2', 15, STRAY_C6, 'ld (v_goal),a, then a stray write into C6 (the stage\'s set\'s path)'),
    ('goal_step', 'goal_2', 13, b'\x36\x1F', 'the bonus\'s pause 30 -> 31'),
    ('goal_step', 'goal_2', 16, b'\x3E\x02', 'the bonus on: v_bonus 1 -> 2'),
    ('goal_step', 'goal_2', 19, b'\xC6\x0C', 'the stage\'s set v_stage + #0B -> + #0C'),
    ('goal_step', 'goal_3', 3, b'\x00', 'ret nz left out: on while the bonus counts'),
    ('goal_step', 'goal_3', 6, b'\xC8', 'ret nz -> ret z: v_demo_glide 1 the other way'),
    ('goal_step', 'goal_3', 7, b'\x00', 'dec a left out: v_demo_brake 0, not #FF'),
    ('goal_step', 'goal_3', 9, b'\x3E\x05', 'v_goal 3 -> 5, not 4'),
    ('en_mover', 'en_mover', 4, b'\x8C', 'adc a,h -> adc a,h (a control: none differ)'),
    ('en_mover', 'en_mover', 4, b'\x84', 'adc a,h -> add a,h: y\'s carry lost'),
    ('en_mover', 'en_mover', 7, b'\xF8', 'ret p -> ret m: the frames\' test the other way'),
    ('en_mover', 'en_mover', 8, b'\xFD\x36\x1B\x06', 'a picture each 8 frames -> 7'),
    ('en_mover', 'en_mover', 11, b'\xD6\x02', 'sub 1 -> sub 2: +19 + 1 kept'),
    ('en_mover', 'en_mover', 13, b'\xCE\x01', 'adc a,0 -> adc a,1: +19 + 1 or + 2'),
    ('en_mover', 'en_mover', 14, STRAY, 'ld (iy+1),a, then a stray write'),
    ('en_car_start', 'en_make', 0, b'\x00\x00\x00', 'inc (iy+0) left out: the type not on'),
    ('en_car_start', 'en_car+1', 0, b'\x9C', 'the car\'s x #9B -> #9C'),
    ('en_car_start', 'en_car+7', 0, b'\x7E', 'the car\'s frames #7F -> #7E'),
    ('en_car_start', 'en_make_k', 4, b'\x00', 'add a,c left out: the fields at the offsets from v_slots'),
    ('en_car_start', 'en_make', 0, STRAY, 'inc (iy+0), then a stray write'),
    ('en_car_step', 'en_car_step', 4, b'\xFD\x36\x1B\x1E', 'a picture each #20 frames -> #1F'),
    ('en_car_step', 'en_car_step', 7, b'\x3E\xBF', 'B\'s last picture #C0 -> #BF'),
    ('en_car_step', 'car_last', 4, b'\xFE\xC2', 'the man at #C1 -> #C2'),
    ('en_car_step', 'car_last', 6, b'\x3E\x30', 'the man\'s type #31 -> #30'),
    ('en_car_step', 'car_done', 0, b'\xFD\xCB\x12\xCE', 'done: bit 0 -> bit 1'),
    ('en_car_step', 'car_nexts', 0, b'\x2C', 'B\'s next #2B -> #2C'),
    ('en_car_step', 'car_next', 6, STRAY, 'ld (v_car_flags),a, then a stray write'),
    ('en_car_step', 'car_next', 8, b'\x00\x00\x00', 'v_ending_car_on not cleared'),
    ('en_a_folk_start', 'en_a0+3', 0, b'\x69', 'A\'s y #68 -> #69'),
    ('en_a_folk_step', 'en_a_folk_step', 0, b'\xFD\xCB\x12\x46', 'bit 0 -> bit 0 (a control: none differ)'),
    ('en_a_folk_step', 'en_a_folk_step', 3, b'\xFE\xCE', 'slot 2\'s #CF -> #CE'),
    ('en_a_folk_step', 'en_a_folk_step', 6, b'\xFE\x99', 'slot 3\'s x #98 -> #99'),
    ('en_a_folk_step', 'en_a_folk_step', 8, b'\xCE\x01', 'adc a,0 -> adc a,1: #D4 or #D5'),
    ('en_a_folk_step', 'a0_done', 0, b'\xFD\x36\x01\xD6', 'done\'s picture #D5 -> #D6'),
    ('en_a_folk_step', 'a0_done', 1, STRAY, 'set 0,(iy+18), then a stray write'),
    ('en_a_blonde_start', 'en_a1+5', 0, b'\xD0', 'its picture #D1 -> #D0'),
    ('en_a_blonde_step', 'en_a_blonde_step', 5, b'\xFD\x36\x1B\x1F', 'the wait #1E -> #1F'),
    ('en_a_blonde_step', 'a1_wait', 1, b'\xFA', 'jp p -> jp m: the wait\'s test the other way'),
    ('en_a_blonde_step', 'a1_wait', 2, b'\xFD\x36\x01\xD3', 'its picture #D2 -> #D3'),
    ('en_a_girl_start', 'en_a2+5', 0, b'\xCE', 'its picture #CD -> #CE'),
    ('en_a_girl_step', 'en_a_girl_step', 3, b'\xCA', 'jp nz -> jp z: the 256 frames\' end'),
    ('en_a_girl_step', 'en_a_girl_step', 4, b'\xFD\x36\x1B\x06', 'the mover\'s frames 7 -> 6'),
    ('en_a_girl_step', 'en_a_girl_step', 5, b'\xFD\x36\x13\xCE', '+19 #CD -> #CE'),
    ('en_a_girl_step', 'a2_down', 0, b'\xFD\xCB\x12\x56', 'bit 1 -> bit 2: down, done or not'),
    ('en_a_girl_step', 'a2_down', 5, b'\xFE\x51', 'down to y #50 -> #51'),
    ('en_a_girl_step', 'a2_down', 7, b'\xFD\x36\x01\xD0', 'done\'s picture #CF -> #D0'),
    ('en_a_driver_start', 'en_a3+7', 0, b'\x0E', 'its frames #0F -> #0E'),
    ('en_a_driver_step', 'en_a_driver_step', 3, b'\xC6\x11', 'the speed #10 more a frame -> #11'),
    ('en_a_driver_step', 'en_a_driver_step', 7, b'\xCE\x01', 'adc a,0 -> adc a,1: the speed\'s high byte one more'),
    ('en_a_driver_step', 'en_a_driver_step', 16, b'\xFE\x97', 'back at x #98 -> #97'),
    ('en_a_driver_step', 'en_a_driver_step', 19, b'\xFD\x36\x0E\xFE', 'back: the speed #FD00 -> #FE00'),
    ('en_a_driver_step', 'en_a_driver_step', 22, b'\xFE\xD4', 'slot 0\'s #D5 -> #D4'),
    ('en_a_driver_step', 'en_a_driver_step', 25, b'\x21\xF1\x00', 'the timer 240 -> 241'),
    ('en_a_driver_step', 'en_a_driver_step', 26, STRAY, 'ld (v_screen_timer),hl, then a stray write'),
    ('en_a_driver_step', 'a3_still', 2, b'\xFD\x36\x1B\x0E', 'still #10 frames -> #0F'),
    ('en_a_driver_step', 'a3_still', 3, b'\xFD\xCB\x12\x8E', 'res 0 -> res 1: still for ever'),
    ('en_b_smoke_start', 'en_b0+5', 0, b'\xD7', 'its picture #D6 -> #D7'),
    ('en_b_smoke_step', 'en_b_smoke_step', 1, b'\xFE\x21', 'gone once slot 1 isn\'t #20 -> #21'),
    ('en_b_smoke_step', 'en_b_smoke_step', 3, b'\x00\x00\x00\x00', 'never gone'),
    ('en_b_smoke_step', 'b0_on', 2, b'\xFD\x36\x1B\x0E', 'a picture each #10 frames -> #0F'),
    ('en_b_smoke_step', 'b0_on', 4, b'\xFE\xD9', 'the last picture #D8 -> #D9'),
    ('en_b_smoke_step', 'b0_on', 7, b'\x3E\xD5', 'round to #D6 -> #D5'),
    ('en_b_panels_start', 'en_b1+1', 0, b'\x01', 'its count 0 -> 1'),
    ('en_b_panels_step', 'en_b_panels_step', 1, b'\xF8', 'ret p -> ret m'),
    ('en_b_panels_step', 'en_b_panels_step', 2, b'\xFD\x36\x1B\x0E', 'each #10 frames -> #0F'),
    ('en_b_panels_step', 'en_b_panels_step', 5, b'\xD6\x05', 'gone at 4 -> 5'),
    ('en_b_panels_step', 'en_b_panels_step', 8, b'\x21\xEF\x00', 'the timer 240 -> 239'),
    ('en_b_panels_step', 'en_b_panels_step', 9, STRAY, 'ld (v_screen_timer),hl, then a stray write'),
    ('en_c_driver_start', 'en_c1+5', 0, b'\xCC', 'its picture #CB -> #CC'),
    ('en_c_driver_step', 'en_c_driver_step', 4, b'\xFE\xDF', 'slot 0\'s #DE -> #DF'),
    ('en_c_driver_step', 'en_c_driver_step', 6, b'\xFD\x36\x01\xCD', 'its picture #CC -> #CD'),
    ('en_c_driver_step', 'en_c_driver_step', 7, b'\xFD\x36\x1B\x1E', 'each #20 frames -> #1F'),
    ('en_c_driver_step', 'c1_on', 6, b'\xFE\xE1', 'slot 0\'s #E0 -> #E1'),
    ('en_c_driver_step', 'c1_on', 8, b'\xFD\x36\x01\xDE', 'its picture #DF -> #DE'),
    ('en_c_driver_step', 'c1_last', 1, b'\xFE\xDC', 'gone at slot 0\'s #DB -> #DC'),
    ('en_c_driver_step', 'c1_last', 4, b'\x21\xF1\x00', 'the timer 240 -> 241'),
    ('en_c_driver_step', 'c1_flip', 0, b'\x01\xE3\xE1', 'its pictures #E1 #E2 -> #E1 #E3'),
    ('en_c_driver_step', 'c1_on', 9, STRAY, 'set 1,(iy+18), then a stray write'),
    ('en_c_farmer_start', 'en_c_farmer_start', 1, b'\xFE\xCC', 'on at slot 1\'s #CB -> #CC'),
    ('en_c_farmer_start', 'en_c0+5', 0, b'\xDD', '+19 #DC -> #DD'),
    ('en_c_farmer_step', 'en_c_farmer_step', 7, b'\xFE\x6D', 'down to y #6C -> #6D'),
    ('en_c_farmer_step', 'en_c_farmer_step', 9, b'\xFD\x36\x01\xDF', 'its picture #DE -> #DF'),
    ('en_c_farmer_step', 'c0_on', 5, b'\xFE\xE1', 'done at #E0 -> #E1'),
    ('en_c_farmer_step', 'c0_on', 9, b'\xFE\xCD', 'slot 1\'s #CC -> #CD'),
    ('en_c_farmer_step', 'c0_on', 12, b'\xFD\x36\x13\xE4', '+19 #E3 -> #E4'),
    ('en_c_farmer_step', 'c0_done', 0, b'\xFD\xCB\x12\xDE', 'done: bit 2 -> bit 3'),
    ('en_c_farmer_step', 'c0_up', 2, b'\x21\xB1\xFF', 'up -#50 -> -#4F'),
    ('en_c_farmer_step', 'c0_up', 7, b'\xFD\x36\x02\x81', 'at the top y #80 -> #81'),
    ('en_c_farmer_step', 'c0_up', 9, STRAY, 'ld (iy+27),#0F, then a stray write'),
    ('en_c_farmer_step', 'c0_last', 4, b'\xEE\xDB', 'xor #DA -> xor #DB'),
    ('en_c_farmer_step', 'c0_gone', 0, b'\xFD\x36\x01\xDB', 'the last picture #DA -> #DB'),
    ('en_c_farmer_step', 'c0_gone', 1, b'\x00\x00\x00\x00', 'never gone'),
    ('en_cde_blonde_step', 'en_cde_blonde_step', 2, b'\xFD\x36\x13\xC3', '+19 #C2 -> #C3'),
    ('en_cde_blonde_step', 'en_cde_blonde_step', 4, b'\xFD\x36\x04\x98', 'its x #99 -> #98'),
    ('en_cde_blonde_step', 'man_on', 7, b'\xFE\xA1', 'down to y #A0 -> #A1'),
    ('en_cde_blonde_step', 'man_on', 9, b'\xFD\x36\x02\xA9', 'then y #A8 -> #A9'),
    ('en_cde_blonde_step', 'man_across', 2, b'\x01\xC6\xC4', 'its pictures #C4 #C5 -> #C4 #C6'),
    ('en_cde_blonde_step', 'man_across', 3, b'\x3E\x0E', 'a step each #10 frames -> #0F'),
    ('en_cde_blonde_step', 'man_across', 6, b'\xFD\x36\x01\xC7', 'across\'s end #C6 -> #C7'),
    ('en_cde_blonde_step', 'man_d', 3, b'\xFE\x0E', 'D\'s part in E'),
    ('en_cde_blonde_step', 'man_d', 6, b'\xFE\xE8', 'slot 0\'s #E7 -> #E8'),
    ('en_cde_blonde_step', 'man_d', 8, b'\xFD\x36\x01\xEF', 'its picture #EE -> #EF'),
    ('en_cde_blonde_step', 'man_d', 9, STRAY, 'set 3,(iy+18), then a stray write'),
    ('en_cde_blonde_step', 'man_wave', 2, b'\xFD\x36\x1B\x1E', 'each #20 frames -> #1F'),
    ('en_cde_blonde_step', 'man_wave', 4, b'\xFE\xF2', 'up to #F1 -> #F2'),
    ('en_cde_blonde_step', 'en_walk', 2, b'\xFD\x35\x04', 'inc (iy+4) -> dec: the other way'),
    ('en_cde_blonde_step', 'en_walk', 4, b'\xFE\xA0', 'to x #9F -> #A0'),
    ('en_de_driver_start', 'en_de1+5', 0, b'\x02', 'four times -> three'),
    ('en_de_driver_step', 'en_de_driver_step', 3, b'\x01\xCB\xC9', 'its pictures #C9 #CA -> #C9 #CB'),
    ('en_de_driver_step', 'en_de_driver_step', 4, b'\x3E\x3E', 'each #40 frames -> #3F'),
    ('en_de_driver_step', 'en_de_driver_step', 8, b'\xFA', 'jp p -> jp m: the count\'s end the other way'),
    ('en_de_driver_step', 'de1_across', 6, b'\xFD\x36\x01\xCC', 'across\'s end #CB -> #CC'),
    ('en_de_driver_step', 'de1_by', 3, b'\xFE\x61', 'slot 0\'s y #60 -> #61'),
    ('en_de_driver_step', 'de1_by', 5, b'\xFD\x36\x01\xCD', 'its picture #CC -> #CD'),
    ('en_de_driver_step', 'de1_end', 3, b'\xFE\x0E', 'D\'s in E'),
    ('en_de_driver_step', 'de1_end', 6, b'\xFE\x81', 'slot 0\'s y #80 -> #81'),
    ('en_de_driver_step', 'de1_end', 8, b'\xFD\x36\x01\xEC', 'D\'s #EB -> #EC'),
    ('en_de_driver_step', 'de1_e8', 1, b'\xFE\xE9', 'slot 0\'s #E8 -> #E9'),
    ('en_de_driver_step', 'de1_e8', 3, b'\xFD\x36\x1B\x1E', 'its frames #1F -> #1E'),
    ('en_de_driver_step', 'de1_e8', 4, STRAY, 'set 3,(iy+18), then a stray write'),
    ('en_de_driver_step', 'de1_e', 3, b'\xFD\x36\x01\xF3', 'E\'s #F2 -> #F3'),
    ('en_de_driver_step', 'de1_last', 2, b'\x01\xEE\xEC', 'D\'s last pictures #EC #ED -> #EC #EE'),
    ('en_de_driver_step', 'de1_e_last', 4, b'\xD6\xF2', 'E\'s #F3 -> #F2'),
    ('en_de_driver_step', 'de1_f4', 0, b'\xFD\x36\x01\xF5', 'E\'s last picture #F4 -> #F5'),
    ('en_de_driver_step', 'de1_f4', 1, b'\x00\x00\x00', 'slot 0 never gone'),
    ('en_de_driver_step', 'en_flipped', 0, b'\x37', 'and a -> scf: the carry every frame'),
    ('en_de_driver_step', 'en_flipped', 2, b'\xF8', 'ret p -> ret m'),
    ('en_de_driver_step', 'en_flipped', 5, b'\x00', 'inc a left out: the picture B C B C... by C\'s test'),
    ('en_de_driver_step', 'en_flipped', 7, b'\x78', 'ld a,c -> ld a,b'),
    ('en_de_girl_start', 'en_de_girl_start', 1, b'\xFE\xCA', 'on at slot 1\'s #C9 -> #CA'),
    ('en_de_girl_start', 'en_de_girl_start', 4, b'\xD6\x0E', 'D\'s y in E'),
    ('en_de_girl_start', 'en_de_girl_start', 5, b'\x3E\x97', 'D\'s y #98 -> #97'),
    ('en_de_girl_start', 'en_de_girl_start', 7, b'\x3E\x71', 'E\'s y #70 -> #71'),
    ('en_de_girl_start', 'en_de0+1', 0, b'\x9E', 'its x #9F -> #9E'),
    ('en_de_girl_step', 'en_de_girl_step', 1, b'\x1F', 'rra -> rra (a control: none differ)'),
    ('en_de_girl_step', 'en_de_girl_step', 6, b'\xFD\xBE\x1B', 'cp (iy+26) -> cp (iy+27)'),
    ('en_de_girl_step', 'en_de_girl_step', 8, b'\xFD\x36\x01\xE6', 'its picture #E7 -> #E6'),
    ('en_de_girl_step', 'de0_on', 4, b'\xFD\x36\x1B\x13', 'the wait #14 -> #13'),
    ('en_de_girl_step', 'de0_on', 5, b'\xFD\x35\x01', 'inc (iy+1) -> dec'),
    ('en_de_girl_step', 'de0_on', 7, b'\x21\x2D\x01', 'the timer 300 -> 301'),
    ('en_de_girl_step', 'de0_on', 8, STRAY, 'ld (v_screen_timer),hl, then a stray write'),
    # the engine (engine.asm)
    ('en_step', 'en_step', 0, STRAY, 'ld a,(v_demo_drive), then a stray write'),
    ('en_step', 'en_step', 5, b'\x3E\x30', 'the HUD off: the pedal #20 -> #30, the brake too'),
    ('en_step', 'en_step', 9, b'\xE6\x01', 'and 3 -> and 1: the high gear\'s button not seen'),
    ('en_step', 'en_step', 11, b'\x17', 'rra -> rla: the gear 2, 4 or 6'),
    ('en_step', 'en_step', 12, b'\x00\x00\x00', 'the gear not set by its buttons'),
    ('en_step', 'en_brake', 1, b'\xE6\x20', 'and #10 -> and #20: the pedal brakes'),
    ('en_step', 'en_brake', 6, b'\x00\x00\x00', 'the brake not stored'),
    ('en_step', 'en_pedal', 5, b'\x28', 'jr nz -> jr z: the bump\'s push the other way'),
    ('en_step', 'en_pedal', 9, b'\xB7', 'or e -> or a: the goal not seen with the time out'),
    ('en_step', 'en_pedal', 12, b'\x2E\xFE', 'the pedal #FF -> #FE'),
    ('en_step', 'en_sand', 0, b'\xFE\x01', 'cp 2 -> cp 1: off the road\'s kinds swapped'),
    ('en_step', 'en_sand', 4, b'\x21\x7F\x01', 'the low gear off the road #17E -> #17F'),
    ('en_step', 'en_demo', 0, STRAY, 'ld a,(v_gear), then a stray write'),
    ('en_step', 'en_demo', 1, b'\x00', 'ld b,a left out: the pedal off the road by a gear at random'),
    ('en_step', 'en_demo', 3, b'\x11\x61\xFF', 'the demo\'s high gear from #A0 -> #9F'),
    ('en_step', 'en_demo', 13, b'\x00\x00\x00', 'the demo\'s brake not stored'),
    ('en_step', 'en_demo', 14, b'\x0E\x00', 'the demo\'s pedal up'),
    ('en_step', 'en_crash', 0, STRAY, 'ld hl,(v_speed), then a stray write'),
    ('en_step', 'en_crash', 3, b'\xAF', 'xor a -> xor a (a control: none differ)'),
    ('en_step', 'en_crash', 15, b'\x00', 'sub c left out: x 248 / 256\'s borrow lost'),
    ('en_step', 'en_crash', 19, b'\x00\x00\x00', 'a crash: v_revs_fade not 0'),
    ('en_step', 'en_gears', 0, STRAY, 'ld a,(v_under_way), then a stray write'),
    ('en_step', 'en_gears', 5, b'\x28', 'jr nz -> jr z: the gears during a shift'),
    ('en_step', 'en_gears', 17, b'\xFE\x51', 'the squeal under #50 -> #51'),
    ('en_step', 'en_low', 4, b'\xD6\x03', 'the low gear\'s ratio 4 down -> 3'),
    ('en_step', 'en_low_up', 0, b'\xC6\x12', 'the low gear\'s ratio one up -> two'),
    ('en_step', 'en_high', 4, b'\xFE\x20', 'the high gear\'s ratio to #1F -> #20'),
    ('en_step', 'en_shift', 1, b'\x3E\x03', 'a shift\'s 4 steps -> 3'),
    ('en_step', 'en_stand', 0, b'\x65', 'ld h,a -> ld h,l: standing, v_ratio_index_hi the pedal\'s low byte'),
    ('en_step', 'en_stand', 10, b'\x36\x01', 'the crash\'s wait over: v_crash_wait 1'),
    ('en_step', 'en_st_race', 1, b'\xFE\x04', 'under way in the demo\'s race (5) -> 4'),
    ('en_step', 'en_go', 1, STRAY, 'ld (v_under_way),a, then a stray write'),
    ('en_step', 'en_go', 4, b'\x21\x0F\x00', 'v_start_revs_steps #0E -> #0F'),
    ('en_step', 'en_go', 19, b'\xE6\xFF', 'and #3F -> and #FF: the halved\'s bit 0 at 7'),
    ('en_step', 'en_ratio', 0, STRAY, 'ld a,(v_ratio_index), then a stray write'),
    ('en_step', 'en_ratio', 1, b'\x00', 'add a,a left out: the ratio at half its place'),
    ('en_step', 'en_ratio', 9, b'\xB7', 'or a -> or a (a control: none differ)'),
    ('en_step', 'en_ratio', 11, b'\x28', 'jr nz,en_new -> jr z: another ratio taken as the same'),
    ('en_step', 'en_ratio', 24, b'\x00', 'dec hl left out: the remainder\'s borrow lost'),
    ('en_step', 'en_new', 0, b'\x00', 'add hl,de left out: the revs over the difference'),
    ('en_step', 'en_revs', 2, STRAY, 'ld a,(v_shift_steps), then a stray write'),
    ('en_step', 'en_revs', 7, b'\xCA', 'jp nz,en_last -> jp z: the fade the other way'),
    ('en_step', 'en_revs', 13, b'\x30', 'jr c,en_slow -> jr nc: up and down swapped'),
    ('en_step', 'en_revs', 18, b'\x3E\xFB', 'the torque past #FF at #FB\'s'),
    ('en_step', 'en_revs', 27, b'\xFE\x15', 'x 2 under #14 -> #15'),
    ('en_step', 'en_revs', 29, b'\x00\x00', 'x 2 under #14 left out'),
    ('en_step', 'en_fast', 3, b'\x00\x00', 'x 2 under way left out'),
    ('en_step', 'en_fast', 7, b'\xC6\x00', 'the ratio, not its square'),
    ('en_step', 'en_zero', 0, b'\x51', 'ld d,h -> ld d,c: the same, the change\'s high word not 0'),
    ('en_step', 'en_slow', 0, STRAY, 'ld hl,(v_ratio), then a stray write'),
    ('en_step', 'en_slow', 3, b'\xAF', 'xor a -> xor a (a control: none differ)'),
    ('en_step', 'en_slow', 13, b'\x00\x00', 'adc a,0 left out: 17 x\'s carry lost'),
    ('en_step', 'en_slow', 18, b'\x06\x01', 'down by 68 x the ratio -> 34 x'),
    ('en_step', 'en_slow', 20, b'\x06\x03', 'off the road 272 x -> 136 x'),
    ('en_step', 'en_slow', 32, b'\xAF', 'sbc a,a -> xor a: the change\'s top byte 0'),
    ('en_step', 'en_shifting', 1, b'\x00\x00\x00', 'a shift\'s steps not stored'),
    ('en_step', 'en_shifting', 6, b'\x3E\xDF', 'the shift\'s end past #E0 -> #DF'),
    ('en_step', 'en_sh_hot', 1, b'\x01\x21\xFF', 'the fade\'s steps v_pedal - #E0 -> - #DF'),
    ('en_step', 'en_sh_fade', 5, b'\x00\x00', 'a shift: faded twice'),
    ('en_step', 'en_fading', 3, b'\x00\x00\x00', 'the fade\'s steps not stored'),
    ('en_step', 'en_fading', 4, b'\xFE\x09', 'v_squeal from 8 -> 9'),
    ('en_step', 'en_fade', 1, b'\xE5', 'push hl -> push hl (a control: none differ)'),
    ('en_step', 'en_fade', 2, b'\x06\x03', 'less an 8th, not a 16th'),
    ('en_step', 'en_fade', 3, b'\xCB\x3A', 'sra d -> srl d: the sign lost'),
    ('en_step', 'en_brakes', 0, STRAY, 'ld a,(v_brake), then a stray write'),
    ('en_step', 'en_change', 0, STRAY, 'ld (v_revs_change_frac),hl, then a stray write'),
    ('en_step', 'en_change', 1, b'\x00\x00\x00\x00', 'the change\'s high word not stored'),
    ('en_step', 'en_change', 6, b'\x09\x00', 'adc hl,bc -> add hl,bc: the low words\' carry lost'),
    ('en_step', 'en_change', 14, b'\xFE\x3D', 'the revs\' top #13C -> #13D'),
    ('en_step', 'en_rev_top', 0, b'\x21\x3B\x01', 'the revs at the top #13B'),
    ('en_step', 'en_rev_ok', 5, b'\x00', 'ld d,h left out (25 x from D at random)'),
    ('en_step', 'en_rev_ok', 8, b'\x00', '25 x -> 24 x + 2 x'),
    ('en_step', 'en_rev_ok', 15, b'\xAF', 'xor a -> xor a (a control: none differ)'),
    ('en_step', 'en_rev_ok', 25, b'\x00\x00', '425 x\'s carry lost'),
    ('en_step', 'en_rev_ok', 30, b'\x67', 'ld h,b -> ld h,a: the dividend\'s top byte its low\'s'),
    ('en_step', 'en_rev_ok', 28, b'\xE6\xF8', 'and #F0 -> and #F8: 425 x\'s bit 3 kept'),
    ('en_step', 'en_rev_ok', 29, b'\x68', 'ld l,h -> ld l,b: the dividend\'s bits 8-15 its 16-23\'s'),
    ('en_step', 'en_rev_ok', 45, b'\x00', 'x 9 / 256, not / 512'),
    ('en_step', 'en_rev_ok', 53, b'\x38', 'v_top_speed the least -> the most'),
    ('en_step', 'en_rev_ok', 58, b'\x00\x00', 'standing: the speed to its target, not 0'),
    ('en_step', 'en_rev_ok', 63, b'\x01\x03\x00', 'the speed down by 2 -> 3'),
    ('en_step', 'en_faster', 0, b'\x01\x03\x00', 'the speed up by 2 -> 3'),
    ('en_step', 'en_sh_least', 1, STRAY, 'ld hl,(v_start_revs), then a stray write'),
    ('en_step', 'en_shown', 7, b'\x2E\x20', 'm #1F at least -> #20 under #1F'),
    ('en_step', 'en_sh_least', 9, b'\x00\x00', 'v_start_revs_steps less, the pedal off too'),
    ('en_step', 'en_sh_least', 17, b'\x00\x00', 'v_start_revs_steps halved, the revs shown under the revs too'),
    ('en_step', 'en_sh_st', 4, b'\x3E\x00', 'v_start_revs_steps at 1 in the low gear -> 0'),
    ('en_step', 'en_shown_end', 1, b'\x00\x00\x00', 'v_start_revs_steps not 0 past the revs'),
    ('en_init', 'en_init', 0, STRAY, 'ld hl,EN_TOP_LO, then a stray write'),
    ('en_init', 'en_init', 2, b'\x2E\x1E', 'the revs\' low word and the ratio\'s place #1F -> #1E'),
    ('en_init', 'en_init', 7, b'\x26\x11', 'the ratio #1000 -> #1100'),
    ('en_init', 'en_init', 1, b'\x22\xCD\x41', 'ld (v_top_speed),hl -> ld (v_top_speed),hl (a control: none differ)'),
    ('st_steer', 'st_steer', 0, STRAY, 'ld a,(v_fork_steer), then a stray write'),
    ('st_steer', 'st_steer', 2, b'\x18', 'jr z -> jr: the fork\'s target never'),
    ('st_steer', 'st_steer', 4, b'\xFE\x01', 'cp 2 -> cp 1: the fork\'s target on the sand 1'),
    ('st_steer', 'st_steer', 6, b'\x3A\xE5\x41', 'ld a,(v_car_x_hi) -> (v_car_x): the fork\'s side by x\'s low byte'),
    ('st_steer', 'st_pad', 3, b'\x28', 'jr nz -> jr z: a crash\'s target the pad\'s'),
    ('st_steer', 'st_pad', 4, STRAY, 'ld a,(v_pad), then a stray write'),
    ('st_steer', 'st_pad', 5, b'\x2E\x7E', 'the right #7F -> #7E'),
    ('st_steer', 'st_pad', 6, b'\xCB\x57', 'bit 3 -> bit 2: right by the left'),
    ('st_steer', 'st_pad', 9, b'\xE6\x08', 'and 4 -> and 8: left by the right'),
    ('st_steer', 'st_pad', 11, b'\x21\x80\xFF', 'the left #FF81 -> #FF80'),
    ('st_steer', 'st_target', 2, b'\x00\x00\x00', 'the target not stored (v_steer_target)'),
    ('st_steer', 'st_target', 3, b'\x00\x00\x00', 'the demo\'s drive not called'),
    ('st_steer', 'st_target', 4, STRAY, 'ld bc,(v_steer_lean), then a stray write'),
    ('st_steer', 'st_target', 8, b'\x07', 'rla -> rlca (a control: none differ)'),
    ('st_steer', 'st_target', 11, b'\xFE\x41', 'the lean #40 up -> #41'),
    ('st_steer', 'st_target', 13, b'\x21\x3F\x00', 'the lean held to #3F'),
    ('st_steer', 'st_lean_under', 0, b'\xC6\x41', 'the lean\'s low side #C0 -> #BF'),
    ('st_steer', 'st_lean_under', 2, b'\x21\xC1\xFF', 'the lean held to #FFC1'),
    ('st_steer', 'st_leaned', 4, b'\xCA', 'jp nz -> jp z: the goal\'s bonus the other way'),
    ('st_steer', 'st_leaned', 5, STRAY, 'ld bc,(v_speed), then a stray write'),
    ('st_steer', 'st_leaned', 8, b'\x18', 'jr z -> jr: across the road never'),
    ('st_steer', 'st_leaned', 10, b'\xB1', 'or b -> or c: the speed #100 up as under #80'),
    ('st_steer', 'st_leaned', 12, b'\xCB\x71', 'bit 7,c -> bit 6,c: the product under #40 alone'),
    ('st_steer', 'st_leaned', 19, b'\x00', 'add hl,hl -> nop: the product\'s bits 8-15'),
    ('st_steer', 'st_leaned', 21, b'\x42', 'ld b,e -> ld b,d: the product\'s bits 24-31'),
    ('st_steer', 'st_bend_share', 2, b'\xFE\x3E', 'cp #3F -> #3E: a bend of #3F shares none'),
    ('st_steer', 'st_bend_share', 4, STRAY, 'ld hl,(v_speed), then a stray write'),
    ('st_steer', 'st_bend_share', 5, b'\x11\x6D\xFF', 'the speed past #93 -> #92'),
    ('st_steer', 'st_bend_share', 8, b'\x00', 'inc hl left out: the speed less #94'),
    ('st_steer', 'st_bend_share', 11, b'\xE6\x1F', 'and #3F -> #1F: #40 less the bend\'s bit 5 lost'),
    ('st_steer', 'st_bend_share', 19, b'\x3E\x25', '#24C0 -> #25C0 less the product'),
    ('st_steer', 'st_bend_share', 20, b'\x94', 'sbc a,h -> sub h: its borrow lost'),
    ('st_steer', 'st_bend_share', 27, b'\x11\xC1\x24', 'the share / #24C1'),
    ('st_steer', 'st_bend_share', 29, b'\x43', 'ld b,d -> ld b,e: b\'s high byte its low'),
    ('st_steer', 'st_across', 0, b'\x79', 'ld a,c -> ld a,c (a control: none differ)'),
    ('st_steer', 'st_across', 1, b'\xCB\x38', 'sra b -> srl b: b / 8 unsigned'),
    ('st_steer', 'st_across', 5, b'\x00\x00', 'b / 4, not 8'),
    ('st_steer', 'st_across', 9, b'\xCB\x3C', 'sra h -> srl h: b / 32 unsigned'),
    ('st_steer', 'st_across', 14, b'\x00', 'add hl,bc -> nop: b / 32 alone'),
    ('st_steer', 'st_across', 18, b'\xED\x5A', 'sbc hl,de -> adc hl,de: x plus'),
    ('st_steer', 'st_across', 19, b'\x00\x00\x00', 'x across the road not stored'),
    ('st_steer', 'st_run', 2, b'\x18', 'jr nz -> jr: every step a bend'),
    ('st_steer', 'st_run', 6, b'\x00', 'add hl,hl -> nop: 1.5 x the speed'),
    ('st_steer', 'st_run', 7, b'\xCB\x2A', 'srl d -> sra d: the half signed'),
    ('st_steer', 'st_bend', 1, b'\xFE\x01', 'cp 2 -> cp 1: the bends\' ways swapped'),
    ('st_steer', 'st_bend', 6, b'\xAF', 'sbc a,a -> xor a: -x\'s borrow lost'),
    ('st_steer', 'st_outside', 9, b'\x00\x00', 'x / 16, not 32'),
    ('st_steer', 'st_outside', 16, b'\xCE\x01', 'adc a,0 -> adc a,1'),
    ('st_steer', 'st_outside', 18, b'\x11\x81\x02', 'F #280 -> #281'),
    ('st_steer', 'st_outside', 23, STRAY, 'ld de,(v_bend_sharpness), then a stray write'),
    ('st_steer', 'st_outside', 24, b'\x16\x01', 'F / (v_bend_sharpness + #100)'),
    ('st_steer', 'st_outside', 30, b'\x6B', 'ld l,h -> ld l,e: the step\'s bits 0-7 from 16-23'),
    ('st_steer', 'st_step', 1, STRAY, 'ld hl,(v_distance_frac), then a stray write'),
    ('st_steer', 'st_step', 3, b'\x00\x00\x00', 'the distance not stored'),
    ('st_steer', 'st_step', 4, b'\x38', 'jr nc -> jr c: the distance\'s carry the other way'),
    ('st_steer', 'st_ran', 2, b'\x20', 'jr z -> jr nz: the bends\' pulls off them'),
    ('st_steer', 'st_ran', 5, b'\xCB\x77', 'bit 7 -> bit 6: the bend #3F at most'),
    ('st_steer', 'st_ran', 6, b'\x20', 'jr z -> jr nz: the bend #7F under #80'),
    ('st_steer', 'st_sharp', 0, b'\x21\x83\x04', '#443 -> #483'),
    ('st_steer', 'st_sharp', 3, b'\x00', 'dec hl left out: the quotient not less 1'),
    ('st_steer', 'st_sharp', 6, STRAY, 'ld de,(v_speed), then a stray write'),
    ('st_steer', 'st_sharp', 13, b'\x00\x00\x00', 'the pull\'s way not the bend\'s'),
    ('st_steer', 'st_sharp', 17, b'\x01\xA3\x00', 'the horizon\'s #A2 -> #A3'),
    ('st_steer', 'st_sharp', 25, b'\x00\x00\x00', 'the horizon\'s way not the bend\'s'),
    ('st_steer', 'st_sharp', 26, b'\x00\x00\x00\x00', 'v_curve_push not stored in a bend'),
    ('st_steer', 'st_straight', 2, b'\x00\x00\x00', 'v_curve_push not 0 off the bends'),
    ('st_steer', 'st_straight', 4, b'\x00', 'inc a left out: the scroll back with v_bend_next_way 0'),
    ('st_steer', 'st_straight', 6, STRAY, 'ld hl,(v_bg_scroll), then a stray write'),
    ('st_steer', 'st_straight', 7, b'\x11\xF8\xFF', 'the scroll back about 8'),
    ('st_steer', 'st_straight', 10, b'\xCB\x44', 'bit 1,h -> bit 0,h: its way'),
    ('st_steer', 'st_straight', 12, b'\x11\xFD\xFF', 'back by 3, not 2'),
    ('st_steer', 'st_back', 2, b'\xE6\x07', 'bits 0-9 -> 0-10'),
    ('st_steer', 'st_back', 6, b'\xFE\x05', 'cp 4 -> cp 5: home one wider'),
    ('st_steer', 'st_home', 1, b'\x00\x00\x00', 'v_bg_scroll_frac not 0 at home'),
    ('st_steer', 'st_home', 2, b'\x00\x00\x00', 'v_bend_next_way not 0 at home'),
    ('st_steer', 'st_home', 3, b'\x21\x08\x00', 'home at 8'),
    ('st_steer', 'st_ease', 0, STRAY, 'ld bc,(v_bend_pull), then a stray write'),
    ('st_steer', 'st_ease', 5, b'\x07', 'rla -> rlca (a control: none differ)'),
    ('st_steer', 'st_eased', 3, b'\x00', 'add hl,de -> nop: x not by the pull'),
    ('st_steer', 'st_eased', 7, b'\x00', 'dec a left out: a bump\'s push for ever'),
    ('st_steer', 'st_eased', 10, b'\x00', 'add hl,de -> nop: no push'),
    ('st_steer', 'st_pushed', 1, b'\x87', 'add a,a -> add a,a (a control: none differ)'),
    ('st_steer', 'st_pushed', 4, b'\x00\x00', 'neg left out: |x| under 0'),
    ('st_steer', 'st_side_x', 1, STRAY, 'ld a,(v_shape), then a stray write'),
    ('st_steer', 'st_side_x', 2, b'\xD6\x11', 'the shapes from #11'),
    ('st_steer', 'st_shape', 0, b'\x00', 'add a,a left out: the pairs a byte apart'),
    ('st_steer', 'st_shape', 11, b'\x00', 'inc b left out: the sand 0'),
    ('st_steer', 'st_shape', 12, b'\x00', 'inc hl left out: the second edge the first'),
    ('st_steer', 'st_sanded', 2, b'\x00\x00\x00', 'v_off_road not stored'),
    ('st_steer', 'st_sanded', 7, b'\x28', 'jr nz -> jr z: the sand\'s sound in a crash'),
    ('st_steer', 'st_sanded', 12, b'\x3E\x89', 'the sand\'s sound #88 -> #89'),
    ('st_steer', 'st_edges', 3, b'\xD6\xC7', 'the right edge #C7'),
    ('st_steer', 'st_edges', 7, b'\x21\xC9\x00', 'held to #C9'),
    ('st_steer', 'st_x_left', 1, b'\xD6\x37', 'the left edge #FF37'),
    ('st_steer', 'st_x_left', 5, b'\x21\x37\xFF', 'held to #FF37'),
    ('st_steer', 'st_x', 1, STRAY, 'ld de,(v_squeal_x), then a stray write'),
    ('st_steer', 'st_x', 2, b'\x00\x00\x00', 'v_squeal_x not stored'),
    ('st_steer', 'st_x', 12, b'\xEE\x00', 'x\'s sign not turned: against v_squeal_x unsigned'),
    ('st_steer', 'st_x', 19, b'\x18', 'jr z -> jr: no squeal'),
    ('st_steer', 'st_x', 24, b'\x3E\x01', 'x more: bend 1\'s test'),
    ('st_steer', 'st_moved_under', 2, b'\x3E\x02', 'x less: bend 2\'s test'),
    ('st_steer', 'st_squeal', 4, b'\x00\x00\x00', 'v_squeal not stored'),
    ('st_steer', 'st_squeal', 7, b'\x28', 'jr nz -> jr z: the squeal\'s sound in a crash'),
    ('st_steer', 'st_squeal', 8, b'\x3E\x86', 'the squeal\'s sound #87 -> #86'),
    ('st_steer', 'st_points', 2, b'\x28', 'jr nz -> jr z: the points off the road'),
    ('st_steer', 'st_points', 9, b'\xE6\xF8', 'and #FC -> #F8: the speed\'s bit 4 lost'),
    ('st_steer', 'st_points', 11, b'\xD6\x08', 'the points less 8'),
    ('st_steer', 'st_fork', 0, STRAY, 'ld a,(v_fork_steer), then a stray write'),
    ('st_steer', 'st_fork', 2, b'\x18', 'jr nz -> jr: the fork\'s steering never'),
    ('st_steer', 'st_fork', 8, b'\x21\x09\x00', 'the fork\'s y 9 on'),
    ('st_steer', 'st_fork', 11, b'\x21\xF7\xFF', 'the fork\'s y 9 back'),
    ('st_steer', 'st_fork_y', 5, b'\xA8', 'xor c -> xor b: the end\'s sign against B'),
    ('st_steer', 'st_fork_y', 6, b'\xF2', 'jp m -> jp p: the fork\'s end the other way'),
    ('st_steer', 'st_crash', 0, STRAY, 'ld hl,(v_car_x), then a stray write'),
    ('st_steer', 'st_crash', 2, b'\xFE\x03', 'v_car_object 3: the crash\'s end never'),
    ('st_steer', 'st_crash', 6, b'\x20', 'jr z -> jr nz: the end out of a crash'),
    ('st_steer', 'st_crash', 8, b'\x30', 'jr c -> jr nc: the end at once'),
    ('st_steer', 'st_y', 0, b'\x00\x00\x00', 'v_car_x_drawn not x'),
    ('st_steer', 'st_cr_end', 0, b'\x3E\x1D', 'the waits #1D'),
    ('st_steer', 'st_cr_end', 2, b'\x00\x00\x00', 'v_crash_wait not set'),
    ('st_steer', 'st_cr_end', 3, b'\x3E\x02', 'the car\'s object 2 at the end'),
    ('st_steer', 'st_cr_end', 6, b'\x00\x00\x00', 'v_under_way not 0'),
    ('st_steer', 'st_middle', 1, b'\x11\x09\x00', '9 nearer 0 from under 0'),
    ('st_steer', 'st_middle', 4, b'\x11\xF7\xFF', '9 nearer 0 from above'),
    ('st_steer', 'st_mid', 3, b'\x07', 'rla -> rlca (a control: none differ)'),
    ('st_steer', 'st_mid', 3, b'\x1F', 'rla -> rra: the end by bit 0'),
    ('st_steer', 'st_side', 1, b'\x21\x7E\x00', 'the side #7E'),
    ('st_steer', 'st_way', 1, b'\xFE\x01', 'the bends\' ways swapped'),
    ('st_steer', 'st_way', 6, b'\xAF', 'sbc a,a -> xor a: the negation\'s borrow lost'),
    ('st_steer', 'st_demo_drive', 0, STRAY, 'ld a,(v_demo_glide), then a stray write'),
    ('st_steer', 'st_demo_drive', 2, b'\xCA', 'jp nz -> jp z: the glide when driving'),
    ('st_steer', 'st_demo_drive', 5, b'\x20', 'jr z -> jr nz: the drive off the road'),
    ('st_steer', 'st_dd_road', 0, STRAY, 'ld hl,(v_physics_list), then a stray write'),
    ('st_steer', 'st_dd_road', 5, b'\x01\xF9\xFF', 'the next bend within 7 in a bend'),
    ('st_steer', 'st_dd_road', 9, b'\x01\xCF\xFF', 'the next bend within #31 off them'),
    ('st_steer', 'st_dd_near', 4, b'\x38', 'jr nc -> jr c: the next bend\'s way the other side'),
    ('st_steer', 'st_dd_near', 7, b'\x00', 'inc hl -> nop: the next\'s way from its start\'s high byte'),
    ('st_steer', 'st_dd_near', 10, b'\x28', 'jr nz -> jr z: the next\'s way 0 taken'),
    ('st_steer', 'st_dd_way', 3, b'\x21\x61\x00', 'to #61'),
    ('st_steer', 'st_dd_way', 5, b'\x00\x00', 'jr z -> nops: to #60 taken as to 0'),
    ('st_steer', 'st_dd_1', 0, b'\x21\xA1\xFF', 'to -#5F'),
    ('st_steer', 'st_dd_2', 3, b'\xFA', 'jp p -> jp m: short of #60 or 0 and past it swapped'),
    ('st_steer', 'st_dd_2', 2, b'\x11\x80\xFF', 'short of it #FF80'),
    ('st_steer', 'st_dd_2', 4, b'\x00', 'inc d -> nop: past #60 or 0 #FFFF'),
    ('st_steer', 'st_dd_1', 4, b'\xFA', 'jp p -> jp m: short of -#60 and past it swapped'),
    ('st_steer', 'st_dd_1', 5, b'\x1E\x7E', 'past -#60 #007E'),
    ('st_steer', 'st_dd_half', 2, b'\x28', 'jr nz -> jr z: halved in the bends'),
    ('st_steer', 'st_dd_half', 3, b'\xCB\x3A', 'sra d -> srl d: halved unsigned'),
    ('st_steer', 'st_dd_abs', 0, b'\x01\xF0\xFF', 'none within 16'),
    ('st_steer', 'st_dd_abs', 1, b'\x09', 'add hl,bc -> add hl,bc (a control: none differ)'),
    ('st_steer', 'st_dd_abs', 3, b'\x00\x00\x00', 'within 15 not 0'),
    ('st_steer', 'st_dd_set', 1, b'\x00\x00\x00', 'the demo\'s target not stored'),
    ('st_steer', 'st_dg', 1, b'\x20', 'jr z -> jr nz: v_demo_glide 1 glides'),
    ('st_steer', 'st_dg', 5, b'\x00\x00\x00', 'the glide\'s x not stored'),
    ('st_steer', 'st_dg_end', 4, b'\x00\x00\x00', 'v_demo_glide not 1 at the middle'),
    ('st_steer', 'st_dg_none', 1, b'\x00\x00\x00', 'the target not 0 in the glide'),
    ('cr_start', 'cr_start', 1, b'\xFD\x36\x01\x03', 'the car\'s picture 3'),
    ('cr_start', 'cr_start', 4, b'\xFD\x36\x0A\x2E', 'its depth #2E'),
    ('cr_start', 'cr_start', 5, b'\x00\x00\x00', 'the type not one on'),
    ('cr_start', 'cr_start', 3, STRAY, 'ld (iy+4),#BF, then a stray write'),
    ('sm_start', 'sm_start', 1, b'\xFD\x36\x01\x1B', 'the smoke\'s picture #1B'),
    ('sm_start', 'sm_start', 2, b'\xFD\x36\x02\x7F', 'its x #7F'),
    ('sm_start', 'sm_start', 4, STRAY, 'inc (iy+0), then a stray write'),
    ('cr_step', 'cr_step', 3, b'\x00', 'ret nz -> nop: a crash drawn as driving'),
    ('cr_step', 'cr_step', 6, b'\x00\x00', 'jr z -> nops: standing as going'),
    ('cr_step', 'cr_step', 9, b'\x00\x00', 'jr nz -> nops: the start as the race'),
    ('cr_step', 'cr_step', 12, b'\x00\x00', 'jr nz -> nops: the goal as driving'),
    ('cr_step', 'cr_step', 0, STRAY, 'ld hl,v_crash, then a stray write'),
    ('cr_step', 'cr_drive', 2, b'\x0E\x02', 'straight on: the pitch + 2'),
    ('cr_step', 'cr_drive', 5, b'\xF2', 'jp m -> jp p: left and right swapped'),
    ('cr_step', 'cr_drive', 6, b'\x0E\x06', 'right: the pitch + 6'),
    ('cr_step', 'cr_pic', 1, b'\x00', 'add a,c -> nop: the picture the pitch'),
    ('cr_step', 'cr_pic', 5, b'\x00\x00', 'jr nz -> nops: a hit not taken'),
    ('cr_step', 'cr_pic', 8, b'\x00\x00', 'jr nz -> nops: off the road as on it'),
    ('cr_step', 'cr_pic', 9, b'\xFD\x36\x04\xBE', 'on the road y #BE'),
    ('cr_step', 'cr_pic', 2, STRAY, 'ld (iy+1),a, then a stray write'),
    ('cr_step', 'cr_x', 2, b'\x37', 'or a -> scf: x one less'),
    ('cr_step', 'cr_x', 2, b'\xA7', 'or a -> and a (a control: none differ)'),
    ('cr_step', 'cr_x', 5, b'\xC6\x7F', 'x on the screen #7F + d'),
    ('cr_step', 'cr_x', 8, b'\xCE\x01', 'adc a,1: on the screen as off it'),
    ('cr_step', 'cr_x', 9, b'\x00', 'ret nz -> nop: off the screen drawn'),
    ('cr_step', 'cr_x', 6, STRAY, 'ld (iy+2),a, then a stray write'),
    ('cr_step', 'cr_goal', 1, b'\xFE\x03', 'the goal\'s part 7 as 6'),
    ('cr_step', 'cr_goal', 3, b'\xEE\x10', 'the goal\'s pictures swapped'),
    ('cr_step', 'cr_shake', 1, b'\x11\x3D\x7A', 'on the sand R even to #79'),
    ('cr_step', 'cr_shake', 4, b'\x11\x20\x3D', 'past it R a multiple of 4 to #1F'),
    ('cr_step', 'cr_shake', 2, b'\x3C', 'dec a -> inc a: the sand as past it'),
    ('cr_step', 'cr_sand', 2, b'\x00\x00', 'jr nz -> nops: past #FF by its low byte'),
    ('cr_step', 'cr_sand', 4, b'\xFE\x0C', 'no shake to #0B'),
    ('cr_step', 'cr_sand', 7, b'\x00\x00', 'jr c -> nops: the slowest as the middle'),
    ('cr_step', 'cr_rough', 2, b'\x38', 'jr nc -> jr c: fast with R even'),
    ('cr_step', 'cr_rough', 1, b'\x0F', 'rrca -> rrca (a control: none differ)'),
    ('cr_step', 'cr_r2', 2, b'\x30', 'jr c -> jr nc: the middle with R odd'),
    ('cr_step', 'cr_r4', 1, b'\xE6\x07', 'the slowest with R a multiple of 8'),
    ('cr_step', 'cr_jolt', 1, b'\xEE\x02', 'the jolt y\'s bit 1'),
    ('cr_step', 'cr_jolt', 2, STRAY, 'ld (iy+4),a, then a stray write'),
    ('cr_step', 'cr_hit', 0, b'\x3E\x88', 'a hit\'s sound #88'),
    ('cr_step', 'cr_hit', 3, b'\xFE\x0E', 'type #0E a bump'),
    ('cr_step', 'cr_hit', 5, b'\xFE\x1F', 'the gate a bump'),
    ('cr_step', 'cr_hit', 7, b'\x00\x00\x00', 'the bump: the traffic\'s pictures left on'),
    # (the bump's and the crash's numbers: traffic_mutants, by the course set's)
    ('cr_step', 'cr_hit', 18, b'\xE6\x01', 'the second spin with R even'),
    ('cr_step', 'cr_hit', 20, b'\x3E\x14', 'the bump #14, the spin #15'),
    ('cr_step', 'cr_hit', 23, b'\xFD\x36\x1C\x06', 'the bump\'s turns 6'),
    ('cr_step', 'cr_hit', 12, STRAY, 'ld (v_speed),hl, then a stray write'),
    ('cr_step', 'cr_crash', 0, b'\x3E\x01', 'a crash: v_crash 1'),
    ('cr_step', 'cr_crash', 5, b'\x00\x00', 'jr nz -> nops: past #FF by its low byte'),
    ('cr_step', 'cr_crash', 12, b'\x0E\x0E', 'the turns #0E'),
    ('cr_step', 'cr_pace', 4, b'\xFD\x36\x00\x16', 'the hop as the spin'),
    ('cr_step', 'cr_fly', 1, b'\x00\x00\x00', 'the flight: slot 3\'s car left'),
    ('cr_step', 'cr_fly', 3, b'\x0E\x16', 'the flight as the spin'),
    ('cr_step', 'cr_thrown', 3, b'\xFE\x1D', 'the gate\'s push by x'),
    ('cr_step', 'cr_gate', 1, b'\xC6\x00', 'the gate\'s push always -24'),
    ('cr_step', 'cr_away', 1, b'\x00', 'cpl -> nop: the push\'s way turned'),
    ('cr_step', 'cr_away', 4, b'\x00', 'sub h -> nop: -E one less'),
    ('cr_step', 'cr_away', 8, STRAY, 'ld (v_bump_steps),a, then a stray write'),
    ('cr_step', 'cr_off', 2, b'\x00\x00\x00', 'slot 4\'s picture left'),
    ('cr_step', 'cr_off', 5, b'\x22\x07\x42', 'the models\' flags at $C207-$C208'),
    ('sm_step', 'sm_step', 2, b'\x00', 'ret nc -> nop: drawn with the car\'s crash pictures'),
    ('sm_step', 'sm_step', 1, b'\xD6\x09', 'the car\'s picture to 8'),
    ('sm_step', 'sm_step', 5, b'\x00\x00', 'jr nz -> nops: the squeal taken in a push'),
    ('sm_step', 'sm_step', 8, b'\x00', 'ret z -> nop: drawn with neither'),
    ('sm_step', 'sm_step', 9, b'\x36\x01', 'the squeal left 1'),
    ('sm_step', 'sm_on', 4, b'\x00\x00\x00', 'jp nz -> nops: the start\'s picture turned'),
    ('sm_step', 'sm_on', 5, b'\x3E\x1A', '#1A after #1A, else #1A'),
    ('sm_step', 'sm_on', 7, b'\x18', 'jr nz -> jr: #1B after #1B'),
    ('sm_step', 'sm_on', 3, STRAY, 'ld (iy+2),a, then a stray write'),
    ('cr_bump', 'cr_bump', 2, b'\x00\x00\x00', 'jp nz -> nops: the start moves it'),
    ('cr_bump', 'cr_bump', 4, b'\x00\x00', 'jr nz -> nops: its picture every step'),
    ('cr_bump', 'cr_bump', 9, b'\xE6\xFC', 'under 0: the pitch + 3'),
    ('cr_bump', 'cr_bump', 10, b'\xC6\x08', 'the pitch + 8 and + 5'),
    ('cr_bump', 'cr_bump', 13, STRAY, 'ld (iy+1),a, then a stray write'),
    ('cr_bump', 'bp_on', 2, b'\x00\x00', 'jr nz -> nops: back to 2 in the push'),
    ('cr_bump', 'bp_on', 3, b'\xFD\x36\x00\x03', 'back to 3'),
    ('cr_bump', 'bp_slow', 0, b'\x00\x00\x00', 'the speed not slowed'),
    ('cr_bump', 'cr_slow', 13, b'\xC6\x00', 'the slow-down: no 1 less for the remainder'),
    ('cr_bump', 'cr_slow', 4, b'\x00', 'the slow-down by a 64th'),
    ('cr_bump', 'cr_slow', 3, b'\xAF', 'xor a -> xor a (a control: none differ)'),
    ('cr_bump', 'cr_slow', 16, STRAY, 'ld (v_speed),hl, then a stray write'),
    ('cr_second_spin', 'cr_second_spin', 2, b'\xC4', 'call z -> call nz: the spin with the start on'),
    ('cr_second_spin', 'cr_spin', 2, b'\xF2', 'jp m -> jp p: its start every step'),
    ('cr_second_spin', 'cr_spin', 8, b'\x00', 'cpl -> nop: the frame from #FF down, 0 up'),
    ('cr_second_spin', 'cr_spin', 13, b'\x00', 'sub b -> nop: the way up'),
    ('cr_second_spin', 'cr_spin', 14, STRAY, 'ld (iy+18),a, then a stray write'),
    ('cr_second_spin', 'sp_on', 3, b'\x00', 'inc a -> nop: two frames a step down, none up'),
    ('cr_second_spin', 'sp_on', 5, b'\xF2', 'jp m -> jp p: its end turned'),
    ('cr_second_spin', 'sp_on', 7, b'\xE6\x03', '4 frames a turn'),
    ('cr_second_spin', 'sp_on', 9, b'\xC6\x0B', 'the picture #0B + the frame'),
    ('cr_second_spin', 'sp_on', 8, STRAY, 'ld (iy+26),a, then a stray write'),
    ('cr_second_spin', 'sp_end', 3, b'\x3A\x4B\x41', 'the end by the speed\'s high byte'),
    ('cr_second_spin', 'sp_back', 1, b'\xFD\x36\x12\x80', '+18 #80 at its end'),
    ('cr_crash_spin', 'cr_crash_spin', 2, b'\xC4', 'call z -> call nz: the spin with the start on'),
    ('cr_crash_spin', 'cr_glance', 2, b'\xB7', 'or a -> or a (a control: none differ)'),
    ('cr_crash_spin', 'cr_glance', 12, b'\x00', 'ret z -> nop: the push with no hit'),
    ('cr_crash_spin', 'cr_glance', 14, b'\xFE\x02', 'x\'s high byte 1 as 0'),
    ('cr_crash_spin', 'cr_glance', 17, b'\xEE\x0D', 'the push 13'),
    ('cr_crash_spin', 'cr_glance', 21, b'\xB7', 'xor a -> or a: no sprite after a hit'),
    ('cr_crash_spin', 'cr_glance', 20, STRAY, 'ld (v_bump_push),hl, then a stray write'),
    ('cr_crash_flight', 'cr_crash_flight', 2, b'\xC4', 'call z -> call nz: the flight with the start on'),
    ('cr_crash_flight', 'cr_flight', 2, b'\xF2', 'jp m -> jp p: its start every step'),
    ('cr_crash_flight', 'cr_flight', 5, b'\xFD\x36\x1B\x05', 'its first count 5'),
    ('cr_crash_flight', 'cr_flight', 6, b'\xFD\x36\x0E\xF2', 'up at 14'),
    ('cr_crash_flight', 'cr_flight', 7, b'\xFD\x36\x01\x13', 'its first picture #13'),
    ('cr_crash_flight', 'fl_on', 3, b'\xFA', 'jp p -> jp m: a turn all but every 4th step'),
    ('cr_crash_flight', 'fl_on', 4, b'\xFD\x36\x1B\x02', 'a turn every 3 steps'),
    ('cr_crash_flight', 'fl_on', 6, b'\x00\x00\x00', 'the first fall: the depth kept'),
    ('cr_crash_flight', 'fl_fall1', 1, b'\xC6\x03', 'the fall\'s speed 3 more'),
    ('cr_crash_flight', 'fl_fall1', 3, b'\x4F', 'ld c,a -> ld c,a (a control: none differ)'),
    ('cr_crash_flight', 'fl_fall1', 7, b'\x00\x00\x00', 'the bounce rising too'),
    ('cr_crash_flight', 'fl_fall1', 8, b'\xFE\xB1', 'the bounce from #B1'),
    ('cr_crash_flight', 'fl_fall1', 11, b'\xFD\x36\x0E\xF5', 'the bounce up at 11'),
    ('cr_crash_flight', 'fl_fall1', 5, STRAY, 'ld (iy+4),a, then a stray write'),
    ('cr_crash_flight', 'fl_sound', 0, b'\x3E\x8B', 'the sound #8B'),
    ('cr_crash_flight', 'fl_second', 3, b'\xFA', 'jp p -> jp m: the second fall\'s turns'),
    ('cr_crash_flight', 'fl_fall2', 8, b'\xFE\xA5', 'over from #A5'),
    ('cr_crash_flight', 'fl_over', 5, b'\xFE\x1A', 'to picture #1A'),
    ('cr_crash_flight', 'fl_over', 8, b'\xFD\x36\x1B\x0E', 'the wait 15'),
    ('cr_crash_flight', 'fl_wait', 1, b'\xFA', 'jp p -> jp m: the wait\'s end turned'),
    ('cr_crash_flight', 'fl_wait', 4, b'\xFD\x36\x0A\x2E', 'back at the depth #2E'),
    ('cr_crash_hop', 'cr_crash_hop', 2, b'\x00\x00\x00', 'jp nz -> nops: the start moves it'),
    ('cr_crash_hop', 'cr_crash_hop', 8, b'\xE6\xE0', 'up at the speed\'s top 3 bits'),
    ('cr_crash_hop', 'cr_crash_hop', 13, b'\x00\x00', 'neg -> nops: down at it'),
    ('cr_crash_hop', 'cr_crash_hop', 18, b'\x00', 'the speed\'s high byte left'),
    ('cr_crash_hop', 'hp_on', 3, b'\xC6\x01', 'the fall\'s speed 1 more'),
    ('cr_crash_hop', 'hp_on', 7, STRAY, 'ld (iy+4),a, then a stray write'),
    ('cr_crash_hop', 'hp_on', 10, b'\xFE\xC0', 'down at #C0'),
    ('cr_crash_hop', 'hp_on', 12, b'\xFD\x36\x04\xBE', 'y #BE at its end'),
    ('cr_crash_hop', 'hp_on', 13, b'\xFD\x36\x1B\x0E', 'the wait 15'),
    ('cr_crash_hop', 'hp_wait', 3, b'\xFD\x36\x12\x01', '+18 1 at its end'),
    # the road's geometry (geometry.asm)
    ('gs_step', 'gs_step', 3, b'\x28', 'jr nz -> jr z: the sequence\'s test the other way'),
    ('gs_step', 'gs_step', 10, b'\x90', 'sub c -> sub b: the distance\'s low byte against the record\'s high'),
    ('gs_step', 'gs_step', 12, b'\x90', 'sbc a,b -> sub b: the low bytes\' borrow lost'),
    ('gs_step', 'gs_step', 13, b'\xD0', 'ret c -> ret nc: there when not'),
    ('gs_step', 'gs_step', 18, STRAY, 'ld (v_shape_list),hl, then a stray write'),
    ('gs_step', 'gs_step', 19, b'\x00\x00\x00', 'v_shape_seq not stored'),
    ('gs_step', 'gs_step', 23, b'\x00', 'v_shape_repeats not stored'),
    ('gs_step', 'gs_step', 27, b'\x00', 'v_shape_dist the record\'s distance + 1'),
    ('gs_step', 'gs_step', 32, b'\x00', 'the pairs\' word by the sequence, not twice it'),
    ('gs_step', 'gs_step', 34, b'\x26\x01', 'the pairs\' word 256 on'),
    ('gs_step', 'gs_graphics', 0, b'\x7A', 'the set the distance\'s high byte'),
    ('gs_step', 'gs_running', 4, b'\x9D', 'sbc a,h -> sbc a,l: v_shape_dist\'s high byte not tested'),
    ('gs_step', 'gs_running', 6, b'\x00', 'v_shape_dist 1 on'),
    ('gs_step', 'gs_running', 11, b'\xD6\x02', 'the repeats 2 a pair'),
    ('gs_step', 'gs_running', 13, b'\x00', 'v_shape_repeats_left not counted down'),
    ('gs_step', 'gs_again', 3, b'\x00', 'v_shape_repeats_left not again from v_shape_repeats'),
    ('gs_step', 'gs_pair', 4, STRAY, 'ld (v_shape_next),hl, then a stray write'),
    ('gs_step', 'gs_pair', 6, b'\x3D', 'the sequence\'s end #01, not #FF'),
    ('gs_step', 'gs_pair', 8, b'\x00\x00\x00', 'the sequence not ended'),
    ('gs_step', 'gs_more', 1, STRAY, 'ld (v_horizon_row),a, then a stray write'),
    ('gs_step', 'gs_more', 6, b'\x86', 'the deltas\' sum, not their difference'),
    ('gs_step', 'gs_more', 8, b'\xB7', 'the shift\'s sign lost'),
    ('gs_step', 'gs_more', 12, b'\x00\x00\x00', 'v_shape_delta kept'),
    ('gs_step', 'gs_more', 14, b'\xD6\xCF', 'the middle from #CF'),
    ('gs_step', 'gs_more', 15, b'\xFE\x61', 'the middle to #30'),
    ('gs_step', 'gs_more', 20, b'\x20', 'up and down swapped'),
    ('gs_step', 'gs_down', 0, b'\x19\x00', 'down by add hl,de'),
    ('gs_step', 'gs_load', 6, b'\x00', 'the record by 8 x the shape'),
    ('gs_step', 'gs_load', 15, b'\x00', 'the depth table by 64 x the shape'),
    ('gs_step', 'gs_record', 16, b'\x00\x00', 'the record\'s 16th byte not copied'),
    ('gs_step', 'gs_step', 2, b'\xB7',
     'and a -> or a (a control, after the routine\'s mutants: their history shows; none differ)'),
    ('gs_flat_road', 'gs_flat_road', 3, STRAY, 'ld (v_shape_seq),a, then a stray write'),
    ('gs_flat_road', 'gs_flat_road', 4, b'\x00\x00\x00', 'v_shape not cleared'),
    ('gs_flat_road', 'gs_flat_road', 5, b'\x3E\x05', 'the horizon\'s row 5'),
    ('gs_flat_road', 'gs_depth', 1, b'\x00\x00\x00\x00', 'v_depth_table not stored (natively depth_buf)'),
    ('gs_flat_road', 'gs_depth', 2, b'\x01\x5F\x00', 'the depth table\'s last byte not copied'),
    ('gs_flat_road', 'gs_depth', 5, b'\x3E\xFE', 'v_masks_redo #FE'),
    ('cv_step', 'cv_step', 3, b'\xBE', 'sub (hl) -> cp (hl) (a control: none differ)'),
    ('cv_step', 'cv_step', 6, b'\x96', 'sbc a,(hl) -> sub (hl): the low bytes\' borrow lost'),
    ('cv_step', 'cv_step', 7, b'\x30', 'jr c -> jr nc: the record when not there'),
    ('cv_step', 'cv_step', 9, STRAY, 'ld a,(v_fork_way), then a stray write'),
    ('cv_step', 'cv_step', 13, b'\xD6\x02', 'the other road\'s way 2 less'),
    ('cv_step', 'cv_step', 16, b'\x00', 'the other road\'s 2 and up 0, 0 #FF (inc a left out)'),
    ('cv_step', 'cv_two', 0, b'\x3E\x01', 'the other road\'s 1 kept'),
    ('cv_step', 'cv_way', 0, b'\x00\x00\x00', 'v_bend not stored'),
    ('cv_step', 'cv_way', 3, STRAY, 'ld (v_bend_sharpness),a, then a stray write'),
    ('cv_step', 'cv_way', 6, b'\x00', 'v_bend_next_way the record\'s +5'),
    ('cv_step', 'cv_profile', 2, b'\xF2', 'jp m -> jp p: the sequence\'s test the other way'),
    ('cv_step', 'cv_profile', 8, b'\x96', 'sbc a,(hl) -> sub (hl): the profiles\' borrow lost'),
    ('cv_step', 'cv_profile', 13, b'\x00', 'v_profile_dist the record\'s distance + 1'),
    ('cv_step', 'cv_profile', 20, STRAY, 'ld (v_profile_list),hl, then a stray write'),
    ('cv_step', 'cv_profile', 22, b'\x3D', 'the course\'s end #01, not #FF'),
    ('cv_step', 'cv_profile', 25, b'\xE6\xFF', 'the sequence\'s place by all its 8 bits'),
    ('cv_step', 'cv_profile', 32, b'\x01\x01\x00', 'the sequence\'s place\'s high byte not read'),
    ('cv_step', 'cv_profile', 37, b'\xF6\xFC', 'v_profile_seq #FC, #FD'),
    ('cv_step', 'cv_end', 0, b'\x00\x00\x00', 'v_distance_frac kept at the course\'s end'),
    ('cv_step', 'cv_end', 4, [('cv_end', 4, lambda g: b'\x21' + (g.sym['start_profiles'] + 3).to_bytes(2, 'little'))],
     'stage 0\'s profiles from its second record'),
    ('cv_step', 'cv_running', 5, b'\xD0', 'ret c -> ret nc: the next profile when not there'),
    ('cv_step', 'cv_running', 7, b'\x00', 'v_profile_dist 1 on'),
    ('cv_step', 'cv_one', 1, b'\x00', 'v_profile_next not on'),
    ('cv_step', 'cv_one', 4, b'\x20', 'jr z -> jr nz: the sequence\'s end the other way'),
    ('cv_step', 'cv_one', 9, b'\x00', 'the profile at 40 x it'),
    ('cv_step', 'cv_one', 14, b'\x00', 'the profile at 64 x it'),
    ('cv_step', 'cv_one', 21, [('cv_one', 21, lambda g: b'\x11' + native(0xCA4E).to_bytes(2, 'little'))],
     'the profile into v_profile_before_end down'),
    ('cv_step', 'cv_one', 22, b'\x06\x4F', 'the profile\'s last byte not copied'),
    ('cv_step', 'cv_one', 24, b'\x07', 'negated by v_profile_seq\'s bit 7'),
    ('cv_step', 'cv_copy', 3, b'\x1C', 'the profile forward'),
    ('cv_step', 'cv_neg', 1, b'\x86', 'the profile not negated'),
    ('cv_step', 'cv_last', 0, STRAY, 'ld (v_profile_seq),a, then a stray write'),
    ('cv_step end', 'cv_step', 15, [('cv_step', 15, b'\xCE'), ('cv_step', 16, b'\x00')],
     'a way past 2 on the other road less 1 (adc a,0)'),
    ('cv_bg_scroll', 'cv_bg_scroll', 2, b'\x17', 'add a,a -> rla (a control: none differ)'),
    ('cv_bg_scroll', 'cv_bg_scroll', 2, b'\xB7', 'the push\'s sign lost'),
    ('cv_bg_scroll', 'cv_bg_scroll', 5, b'\x00', 'the push not added'),
    ('cv_bg_scroll', 'cv_bg_scroll', 6, STRAY, 'ld (v_bg_scroll_frac),hl, then a stray write'),
    ('cv_bg_scroll', 'cv_bg_scroll', 8, b'\x86', 'adc a,(hl) -> add a,(hl): the carry lost'),
    ('cv_bg_scroll', 'cv_bg_scroll', 9, b'\xE6\x07', 'v_bg_scroll_hi\'s low 3 bits kept'),
    ('stage_step', 'stage_step', 5, b'\xD6\x9D', 'the stage\'s end at #079D'),
    ('stage_step', 'stage_step', 11, b'\x00', 'the crash not tested'),
    ('stage_step', 'stage_step', 13, STRAY, 'ld (v_fork),a, then a stray write'),
    ('stage_step', 'stage_step', 18, b'\x00\x00\x00', 'v_distance_hi not cleared'),
    ('stage_step', 'stage_step', 19, [('stage_step', 19, lambda g: b'\x21' + (g.sym['fork_profiles'] + 3).to_bytes(2, 'little'))],
     'the fork\'s profiles from their second record'),
    ('stage_step', 'stage_step', 25, b'\x00', 'the left mark at v_route_passed + the level'),
    ('stage_step', 'stage_step', 25, b'\x07', 'the left mark\'s doubling by rlca (the level\'s bit 7 into bit 0: at #80 and up '
     'alone)'),
    ('stage_step', 'stage_step', 28, b'\xC6\xC2', 'the left mark\'s place\'s carry left out (adc -> add)'),
    ('stage_step', 'stage_step', 31, b'\x36\xFE', 'the left mark #FE'),
    ('stage_step', 'stage_step', 33, b'\xFE\x03', 'the goal\'s road from level 3'),
    ('stage_step', 'stage_step', 34, b'\xC3', 'jp nz -> jp: the goal\'s road never'),
    ('stage_step', 'stage_step', 37, b'\x00\x00\x00', 'v_slot4\'s car left on'),
    ('stage_step', 'stage_step', 42, b'\x00', 'v_total_time the lap\'s time alone'),
    ('stage_step', 'stage_step', 44, b'\x21\x00\xFF', 'v_demo_drive\'s low byte not #FF'),
    ('stage_step', 'sg_on', 0, b'\xFE\x02', 'cp 3 -> cp 2: v_fork 2 as the fork taken'),
    ('stage_step', 'sg_next', 0, b'\xFE\x05', 'cp 4 -> cp 5: v_fork 4 as the fork taken'),
    ('stage_step', 'sg_next', 2, b'\xDA', 'jp nz -> jp c: v_fork 5 and up as 4'),
    ('stage_step', 'sg_next', 5, b'\xD6\x6B', 'the checkpoint at #016B'),
    ('stage_step', 'sg_next', 11, b'\x21\x0C\x00', 'the checkpoint\'s gate type #0C'),
    ('stage_step', 'sg_next', 17, b'\x00', 'the lists read ahead on the goal\'s road too'),
    ('stage_step', 'sg_next', 18, [('sg_next', 18, lambda g: b'\x3A' + native(0xC11D).to_bytes(2, 'little'))],
     'the lists ahead v_level\'s, not the stage\'s'),
    ('stage_step', 'sg_fork', 2, b'\xD6\x40', 'the fork at #40'),
    ('stage_step', 'sg_fork', 10, b'\x38', 'jr nc -> jr c: the sides swapped'),
    ('stage_step', 'sg_fork', 11, b'\x25', 'v_fork_way #FF for the right (inc h -> dec h)'),
    ('stage_step', 'sg_fork', 12, b'\x1E\xA0', 'the right\'s car v_slot5\'s, not v_slot4\'s'),
    ('stage_step', 'sg_slot', 0, STRAY, 'ld (v_fork),hl (3 and the side), then a stray write'),
    ('stage_step', 'sg_slot', 2, b'\x00', 'the other road\'s car left on'),
    ('stage_step', 'sg_slot', 4, b'\x00', 'the side\'s mark at v_route_way + the level'),
    ('stage_step', 'sg_slot', 4, b'\x07', 'the side\'s mark\'s doubling by rlca (the level\'s bit 7 into bit 0: at #80 and '
     'up alone)'),
    ('stage_step', 'sg_slot', 11, b'\x00', 'the side\'s mark #FE either side'),
    ('stage_step', 'sg_side', 2, b'\xD6\x9F', 'the next stage at #9F'),
    ('stage_step', 'sg_side', 8, b'\x38', 'jr nc -> jr c: the goal\'s road the other way'),
    ('stage_step', 'sg_side', 10, b'\x00\x00\x00', 'v_demo_glide not set'),
    ('stage_step', 'sg_pick', 3, b'\xFE\x06', 'the level past 5'),
    ('stage_step', 'sg_pick', 8, b'\x00', 'the side not added'),
    ('stage_step', 'sg_pick', 10, b'\x00\x00', 'the palettes\' record by the old stage, not twice it'),
    ('stage_step', 'sg_pick', 13, b'\x00', 'the palettes\' record not by the side'),
    ('stage_step', 'sg_pick', 14, b'\x00', 'the palettes\' record\'s place not doubled'),
    ('stage_step', 'sg_past', 1, b'\x00', 'the level past 4\'s palettes by C as it was'),
    ('stage_step', 'sg_new', 1, b'\xC6\x03', 'the graphics set the stage + 3'),
    ('stage_step', 'sg_new', 12, b'\x00', 'v_fade_next the count\'s place'),
    ('stage_step', 'sg_new', 14, b'\x00\x00\x00', 'the objects not set (stage_objects left out)'),
    ('stage_step', 'sg_four', 0, b'\x3E\x05', 'v_fork 5 after the fork'),
    ('stage_step', 'sg_gate', 1, b'\xAF', 'and a -> xor a: slot 0 not waited for'),
    ('stage_step', 'sg_gate', 4, b'\xA6', 'or (hl) -> and (hl): slot 5 not waited for'),
    ('stage_step', 'sg_gate', 6, b'\x00\x00\x00', 'the stage\'s lists not read (stage_lists left out)'),
    ('stage_step', 'sg_gate', 7, b'\x00\x00\x00', 'the time not extended (stage_time left out)'),
    ('stage_step', 'sg_gate', 9, b'\x00\x00\x00', 'v_last_lap_time not stored'),
    ('stage_step', 'sg_gate', 12, b'\x00', 'the total not counted'),
    ('stage_step', 'sg_gate', 20, b'\x00', 'the stages not counted'),
    ('stage_step', 'sg_gate', 21, STRAY, 'ld (v_route_code),a, then a stray write'),
    ('stage_step', 'sg_gate', 25, b'\x00\x00\x00', 'v_lap_time not cleared'),
    ('stage_step', 'sg_gate', 29, b'\x18', 'jr c -> jr: the level past 4 kept'),
    ('stage_step', 'sg_level', 3, b'\x3E\x84', 'the checkpoint\'s sound #84'),
    ('stage_step', 'sg_level', 5, b'\xC9\x00\x00', 'the lap\'s time not shown (jp lap_time -> ret)'),
    ('stage_step', 'sg_fork', 7, b'\x17',
     'add a,a -> rla (a control, after the routine\'s mutants: their history shows; the carry clear there, none differ)'),
    ('stage_step', 'sg_gate', 1, b'\xB7', 'and a -> or a (a control: the same Z)'),
    ('stage_lists', 'stage_lists', 0, [('stage_lists', 0, lambda g: b'\x3A' + native(0xC1F9).to_bytes(2, 'little'))],
     'the lists of v_fork_way as the stage'),
    ('stage_lists', 'stage_lists', 12, b'\x00\x00\x00', 'the lists not read (lists_in left out)'),
    ('stage_lists', 'stage_lists_in', 6, [('stage_lists_in', 6, lambda g: b'\xC6' + bytes([(g.sym['stage_area'] >> 8) + 1]))],
     'the profiles a page into the stage area'),
    ('stage_lists', 'stage_lists_in', 10, [('stage_lists_in', 10, b'\x00\x00\x00'), ('stage_lists_in', 14, b'\x00\x00\x00')],
     'the physics\' place not set'),
    ('stage_lists', 'stage_lists_in', 20, b'\x00\x00', 'the objects\' place not in the stage area (its page not added)'),
    ('stage_lists', 'stage_lists_in', 23, b'\x00', 'the shapes\' place from the objects\' high byte (an inc hl left out)'),
    ('stage_lists', 'stage_lists_in', 31, STRAY, 'ld (v_distance_frac),hl, then a stray write'),
    ('stage_lists', 'stage_lists_in', 32, b'\x00\x00\x00', 'v_distance_hi not cleared'),
    ('stage_lists', 'stage_lists_in', 33, b'\x00\x00\x00', 'v_fork and v_fork_way not cleared'),
    ('stage_lists', 'stage_lists_in', 37, b'\x36\x06', 'v_bg_scroll 6'),
    ('stage_lists', 'stage_block', 7, b'\x00', 'the block at 8 x the stage'),
    ('stage_lists', 'stage_lists_in', 28, b'\x97',
     'xor a -> sub a (a control, after the routine\'s mutants: their history shows; A 0 either way, the flags dead)'),
    ('stage_objects', 'stage_objects', 1, b'\x00\x00\x00', 'the horizon not asked (hz_stage left out)'),
    ('stage_objects', 'stage_objects', 5, b'\x87', 'the objects at 8 x the stage'),
    ('stage_objects', 'stage_objects', 9, b'\x00', 'the objects\' place\'s high byte with its low byte in (sub l left out)'),
    ('stage_objects', 'stage_objects', 11, STRAY, 'ld de,v_panorama_top, then a stray write'),
    ('stage_objects', 'stage_objects', 16, b'\x00\x00', 'the objects\' last byte not copied'),
    ('stage_time', 'stage_time', 1, b'\xE6\x07', 'the difficulty\'s bit 2 too'),
    ('stage_time', 'stage_time', 4, b'\x00', 'the difficulty by 64'),
    ('stage_time', 'stage_time', 8, b'\x00', 'the difficulty not added'),
    ('stage_time', 'stage_time', 12, b'\x00', 'the extension\'s place\'s high byte with its low byte in (sub l left out)'),
    ('stage_time', 'stage_time', 15, b'\x00', 'v_spawn_period not the lanes (ld d,e left out)'),
    ('stage_time', 'stage_time', 17, b'\x00', 'the time plus the lanes\' byte (dec hl left out)'),
    ('stage_time', 'stage_time', 20, b'\x00', 'the time not BCD (daa left out)'),
    ('stage_time', 'stage_time', 21, b'\x38', 'jr nc -> jr c: #99 where it doesn\'t carry'),
    ('stage_time', 'stage_time', 22, b'\x3E\x98', 'the time #98 at most'),
    ('stage_time', 'st_time', 1, b'\x2E\xFE', 'v_time_redraw #FE'),
    ('stage_time', 'st_time', 2, STRAY, 'ld (v_time_redraw),hl, then a stray write'),
    ('ph_step', 'ph_step', 1, b'\xA7', 'or a -> and a (a control: the same Z)'),
    ('ph_step', 'ph_step', 2, b'\x18', 'jr z -> jr: the fade never'),
    ('ph_step', 'ph_step', 5, b'\xE6\x0F', 'a fade\'s step each 16'),
    ('ph_step', 'ph_step', 6, b'\x20', 'jr z -> jr nz: the fade\'s steps the other way'),
    ('ph_step', 'ph_speed', 3, b'\x00', 'standing\'s phase too'),
    ('ph_step', 'ph_add', 0, [('ph_add', 0, b'\x5D'), ('ph_add', 1, b'\x54')],
     'ld d,h : ld e,l the other way round (a control: none differ)'),
    ('ph_step', 'ph_add', 2, b'\x00', 'the phase by 2 x the speed'),
    ('ph_step', 'ph_add', 7, b'\xD6\x07', 'the phase\'s high byte to 6'),
    ('ph_step', 'ph_add', 8, b'\x30', 'jr c -> jr nc: #600 less the other way'),
    ('ph_step', 'ph_set', 0, STRAY, 'ld (v_band_phase),hl, then a stray write'),
    ('ph_step', 'ph_fade', 2, b'\x01\x05\x00', 'the palette\'s last byte not copied'),
    ('ph_step', 'ph_fade', 4, b'\x00\x00\x00', 'v_fade_next not on'),
    ('ph_step', 'ph_fade', 7, b'\x00\x00\x00', 'the sky not set'),
    ('ph_step', 'ph_fade', 9, b'\x00', 'the road\'s colours from +1'),
    ('ph_step', 'ph_fade', 13, b'\xC9\x00\x00', 'no band\'s phase after a fade'),
    ('stage_road_colours', 'stage_road_colours', 1, b'\x00', 'the road\'s colours from +1'),
    ('stage_road_colours', 'stage_road_colours', 2, STRAY, 'ld de,v_road_lit, then a stray write'),
    ('stage_road_colours', 'stage_road_colours', 3, b'\x01\x03\x00', 'v_marks_dark not copied'),
    ('tb_build', 'tb_build', 2, b'\x00', 'dec a left out: v_fork 0 the fork\'s straight, 2 not'),
    ('tb_build', 'tb_build', 3, b'\xFE\x03', 'cp 2 -> cp 3: v_fork 3 the fork\'s straight'),
    ('tb_build', 'tb_build', 7, b'\x28', 'jr nz -> jr z: the roads\' ways swapped'),
    ('tb_build', 'tb_build', 9, b'\xDA', 'jp nc -> jp c: an even count\'s first line left out, an odd\'s more'),
    ('tb_build', 'tb_other', 1, b'\xDA', 'the other way\'s jp nc -> jp c'),
    ('tb_build', 'tb_fork', 4, b'\x00', 'the fork\'s other road\'s table over the first\'s (inc b left out)'),
    ('tb_build', 'tb_fork', 7, [('tb_fork', 7, lambda g: b'\xC3' + g.sym['tb_ab'].to_bytes(2, 'little'))],
     'the fork\'s other road\'s lines in the first\'s turn'),
    ('tb_build', 'tb_set', 3, b'\x7D', 'the step\'s fraction the product\'s bits 0-7'),
    ('tb_build', 'tb_set', 5, b'\xE5', 'the step\'s whole part the product\'s low word'),
    ('tb_build', 'tb_set', 8, STRAY, 'ld bc,(v_shape_scroll), then a stray write'),
    ('tb_build', 'tb_go', 1, b'\x21\x81\xFF', 'the sum 1 more'),
    ('tb_build', 'tb_go', 3, b'\xB7', 'xor a -> or a: the sum\'s fraction not 0 at the start'),
    ('tb_build', 'tb_go', 5, STRAY, 'ld de,(v_shape_profile_step), then a stray write'),
    ('tb_build', 'tb_go', 6, b'\x6B', 'the profile\'s fraction from its step, not v_shape_profile_frac'),
    ('tb_build', 'tb_go', 7, b'\x26\x01', 'the profile from its second byte'),
    ('tb_build', 'tb_go', 8, b'\x16\x00', 'the profile\'s place by its fraction alone'),
    ('tb_build', 'tb_go', 12, b'\x00', 'a pair more (dec a left out)'),
    ('tb_build', 'tb_go', 17, b'\x17', 'rra -> rla: an odd count by bit 7'),
    ('tb_build', 'tb_aa', 1, b'\x1A', 'the profile\'s byte from (de)'),
    ('tb_build', 'tb_aa', 2, b'\x00', 'the profile\'s place not on'),
    ('tb_build', 'tb_aa', 5, b'\xDD\x85', 'the sum\'s fraction by IXL'),
    ('tb_build', 'tb_aa', 6, b'\x19\x00', 'adc hl,de -> add hl,de: the fraction\'s carry lost'),
    ('tb_build', 'tb_aa', 8, b'\xEE\x00', 'the profile\'s byte signed as unsigned'),
    ('tb_build', 'tb_aa', 11, b'\x00', 'the high byte over the low (inc c left out)'),
    ('tb_build', 'tb_aa', 13, b'\xC6\x00', 'adc a,0 -> add a,0: the low byte\'s carry lost'),
    ('tb_build', 'tb_aa2', 17, b'\xDD\x25', 'the pairs counted by IXH'),
    ('tb_build', 'tb_bb', 8, b'\x00', 'the other way the profile as it is, plus 1 (cpl left out)'),
    ('tb_build', 'tb_bb', 9, b'\xC6\x80', 'the other way less 1'),
    ('tb_build', 'tb_bb2', 8, b'\x00', 'the other way\'s second line the profile as it is, plus 1'),
    ('tb_build', 'tb_ab', 8, b'\xEE\x00', 'the fork\'s first road\'s first line signed as unsigned'),
    ('tb_build', 'tb_ab', 25, b'\x00', 'the fork\'s first road\'s second line the profile as it is, plus 1'),
    ('tb_build', 'tb_ba', 8, b'\x00', 'the fork\'s other road\'s first line the profile as it is, plus 1'),
    ('tb_build', 'tb_ba', 26, b'\xEE\x00', 'the fork\'s other road\'s second line signed as unsigned'),
    ('tb_build', 'tb_go', 13, b'\xA7\x1F', 'srl a -> and a : rra (a control, after the routine\'s mutants: the same, '
     'none differ)'),
    ('rm_build', 'rm_build', 1, STRAY, 'ld hl,mask_rows, then a stray write'),
    ('rm_build', 'rm_build', 6, b'\x28', 'jr nz -> jr z: a new shape\'s rows as an old\'s'),
    ('rm_build', 'rm_build', 8, b'\xFE\x14', 'shape #13 as the others\''),
    ('rm_build', 'rm_build', 9, b'\x38', 'jr nc -> jr c: the fork\'s shapes\' last 9 rows, the others\' every row'),
    ('rm_build', 'rm_build', 11, b'\xD6\x0A', 'the last 10 rows'),
    ('rm_build', 'rm_build', 14, b'\x06\x08', 'the last 8 rows'),
    ('rm_build', 'rm_build', 16, b'\x00', 'the rows before the last 9 skipped in mask_rows by 1 byte each'),
    ('rm_build', 'rm_build', 20, b'\x00', 'their records skipped by 8 bytes each'),
    ('rm_build', 'rm_build', 24, b'\x00\x00', 'the last 9 rows\' records from the page\'s start'),
    ('rm_build', 'rm_rows', 0, b'\xFD\x7E\x07', 'the bytes from the record\'s +7'),
    ('rm_build', 'rm_rows', 1, b'\xE6\xFC', 'the bytes\' bit 2 in'),
    ('rm_build', 'rm_rows', 2, b'\x00', 'the bytes shifted once'),
    ('rm_build', 'rm_rows', 5, b'\x00', 'the side over the bytes (inc l left out)'),
    ('rm_build', 'rm_rows', 6, b'\xFD\x7E\x0A', 'the side from the record\'s +10'),
    ('rm_build', 'rm_rows', 7, b'\xE6\xC0', 'the side\'s bit 6 in'),
    ('rm_build', 'rm_rows', 10, b'\x3E\x20', 'the records 32 bytes apart'),
    ('rm_build', 'rm_new', 0, b'\xB7', 'v_masks_redo not cleared (or a for xor a)'),
    ('rm_build', 'rm_new', 1, STRAY, 'ld (v_masks_redo),a, then a stray write'),
    ('rm_build', 'rm_new', 2, b'\x3E\x0F', 'a new shape\'s last row not #FF'),
    ('rm_build', 'rm_new', 10, b'\x3E\xFE', 'a new shape\'s rows past its own #FE'),
    ('rm_build', 'rm_none', 2, b'\x00', 'their sides not #FF'),
    ('rm_build', 'rm_build', 5, b'\xA7', 'or a -> and a (a control, after the routine\'s mutants: the same Z, none differ)'),
    ('ob_loop', 'ob_loop', 0, b'\xFD\x21\x20\x43', 'the slots from slot 1 (slot 0\'s step left out)'),
    ('ob_loop', 'ob_loop', 1, b'\x06\x0F', 'the first 15 slots (slot 15\'s step left out)'),
    ('ob_loop', 'ob_loop', 2, b'\x11\x21\x00', 'the step 33 bytes before the first type (past an empty slot 0)'),
    ('ob_loop', 'ob_loop', 3, [('ob_loop', 3, lambda g: b'\x21' + (g.sym['v_sat'] + 0x81).to_bytes(2, 'little'))],
     'the x\'s and tiles from v_sat_tile'),
    ('ob_loop', 'ob_loop', 4, STRAY, 'ld (v_sat_x_next),hl, then a stray write'),
    ('ob_loop', 'ob_loop', 5, b'\x2E\x01', 'the y\'s from v_sat_y_rest'),
    ('ob_loop', 'ob_loop', 6, b'\x00\x00\x00', 'v_sat_y_next not set (the y\'s end as the last frame left it)'),
    ('ob_loop', 'ob_slot', 5, b'\x11\x40\x00', 'after a type\'s step the slot after the next'),
    ('ob_loop', 'ob_next', 2, b'\x2A\x19\x41', 'the end\'s #D0 at v_sat_x_next\'s place, not v_sat_y_next\'s'),
    ('ob_loop', 'ob_next', 3, b'\x36\xD1', 'the sprites\' end #D1'),
    ('ob_loop', 'ob_type', 5, b'\x2D', 'dec hl -> dec l (a control: a type\'s word within the table\'s page, its '
     'high byte\'s place even; none differ)'),
    ('ob_slot_clear', 'ob_slot_clear', 0, b'\xDD\xE5', 'the slot by IX'),
    ('ob_slot_clear', 'ob_slot_clear', 2, b'\x00', 'the bytes A as given (xor a left out)'),
    ('ob_slot_clear', 'ob_slot_clear', 3, b'\x00', 'from +0: the type cleared, +31 kept'),
    ('ob_slot_clear', 'ob_slot_clear', 5, b'\x06\x0E', '+30 and +31 kept (14 turns)'),
    ('ob_slot_clear', 'ob_clear', 3, b'\x00', 'the even bytes from +2 kept'),
    ('ob_slot_clear', 'ob_clear', 2, b'\x23', 'inc l -> inc hl (a control: a slot within its page; none differ)'),
    ('ob_slot_clear', 'ob_slot_clear', 2, b'\x97', 'xor a -> sub a (a control, after the routine\'s mutants: A 0 either way, the '
     'flags dead)'),
)


def same_word(s, n):
    """A word of the depth lists: the same, or a slot's pointer at its
    native place."""
    if s == n:
        return True
    return 0xC000 <= s < 0xE000 and native(s) is not None and native(s) == n


def chain(target, n):
    """A loop calling target n times (HL #1234 each time), a hash of what
    each gives back in DE (rotated left, A into E, H and L into D): the
    code, at a stub's place + CHAIN_AT."""
    loop = bytes([0xC5, 0xD5, 0x21, 0x34, 0x12, 0xCD, target & 0xFF, target >> 8,  # push bc, de; ld hl,#1234; call
                  0xD1, 0x47, 0xCB, 0x23, 0xCB, 0x12, 0x30, 0x01, 0x1C,           # pop de; ld b,a; DE rotated left
                  0x7B, 0xA8, 0x5F, 0x7A, 0xAC, 0xAD, 0x57,                         # E ^= A; D ^= H ^ L
                  0xC1, 0x0B, 0x78, 0xB1])                                          # pop bc; dec bc; ld a,b; or c
    code = bytes([0x01, n & 0xFF, n >> 8, 0x11, 0, 0]) + loop + bytes([0x20, (-len(loop) - 2) & 0xFF, 0xC9])
    assert CHAIN_AT + len(code) <= CPC_AT[1] - CPC_AT[0], 'the chain runs into the registers\' place'
    return code


CHAIN_AT = 0x50                         # (in the stubs' areas: after the stub, before its registers)
MUTANT_CHAIN = 2048                     # (a chain under a mutant: its first calls, not the period)


def native_side(game, rt, case):
    """A case run on a native (a Game: the game's or the reference's; its
    stage resolved: run_cases) -> its result (Game.run's), the places
    compared, the registers given (the case's and this native's), xl (a
    register's own translation, the
    routine's ptrs' functions bound to this native), the stage."""
    what_case, ram, regs_in, i, stage, *more = case
    n_call = game.sym[rt.native]
    if more:                    # (a chain: the routine called n times, a loop's)
        n = game.run(CPC_AT[0] + CHAIN_AT, ram, dict(regs_in), i, None, rt.allow, chain(n_call, more[0]), 10_000_000)
        return n, game.places(False), (regs_in, regs_in), None, None
    n_regs = dict(regs_in)
    xl = {r[0]: (lambda v, f=r[1]: f(v, game)) for r in rt.ptrs if isinstance(r, tuple)}
    for r in rt.ptrs:           # (a pointer into the pages, or one of its own: xl)
        if isinstance(r, tuple):
            n_regs[r[0]] = xl[r[0]](regs_in[r[0]])
        else:
            n_regs[r] = native(regs_in[r])
    n_at, n_code = n_call, b''
    if rt.tramp:                # (the routine called from a trampoline at CHAIN_AT)
        n_at, n_code = CPC_AT[0] + CHAIN_AT, tramp(n_call)
    n = game.run(n_at, rt.native_in(ram) if rt.native_in else ram, n_regs, i, stage, rt.allow, n_code,
                 sets=rt.sets, scrub=rt.scrub)
    return n, game.places(stage is not None), (regs_in, n_regs), xl, stage


def layout(rt, places):
    """What two natives' results are compared by, in projection's order:
    [(what, length)]: the registers compared (each 2 bytes), the stack, the
    places compared (the logic's addresses), the stage area (a staged case's) and
    depth_buf after them (outside_parts)."""
    out = [(r, 2) for r in COMPARED if r not in rt.skip] + [('the stack', 2)]
    out += [(lo, ln) for lo, _, ln in places]
    out += [(f'{name} +', n) for name, n in outside_parts(places)]
    return out


def staged_of(places):
    """Whether a case's places are a staged case's (the ranking's page left
    out: Game.places)."""
    return not any(lo == RANK[0] for lo, _, _ in places)


def outside_parts(places):
    """The places outside the pages compared between two natives (none
    apart on a build with base 1's symbols moved): (name, length): where
    the case is staged, the stage area raw
    (the stage's lists the native read in: Game.run's m.blocks, and what a
    routine wrote there) and v_depth_table less depth_buf (the pointer rule,
    flow_script.py's 'depth': translate gives the logic's view of v_depth_table by
    v_shape, so that the native's own is otherwise never looked at in a staged
    case); and depth_buf (the shape's depth table, outside the pages:
    Game.run's copy)."""
    staged = [('the stage area', STAGE_AREA), ('v_depth_table less depth_buf', 2)] if staged_of(places) else []
    return staged + [('depth_buf', 96)]


def outside_part(game, name, n):
    """A part of outside_parts as game's machine holds it."""
    if name == 'the stage area':
        return game.c.read_ram(game.map.area, n)
    if name == 'depth_buf':
        return game.c.read_ram(game.sym['depth_buf'], n)
    v = game.c.read_ram(native(0xC1B5), 2)
    return ((v[0] | v[1] << 8) - game.sym['depth_buf'] & 0xFFFF).to_bytes(2, 'little')


def projection(rt, res, places, xl, game):
    """What two natives' results are compared by (Game.run's: its pages
    at the logic's addresses, its translation by this native's own symbols and
    map), as bytes: the registers compared (A; F but its bits 5 and 3 where
    the routine says; a register of the routine's own translation, xl, as
    an offset from this native's own place: a pointer of its own compared
    by its symbol, not its value), the stack, every byte of the places
    compared (the depth lists' slots both natives': the same words; the
    routine's display's bytes too), and outside_parts: the stage area
    raw and v_depth_table less depth_buf (a staged case's) and depth_buf, read from
    game's machine as its run left them (so right after it); the routine's
    skipped registers and its allow-list (the native's own leftovers and
    scratch) still not."""
    ram, regs, sp, _ = res
    out = bytearray()
    for r in COMPARED:
        if r in rt.skip:
            continue
        if r == 'a':
            v = regs['af'] >> 8
        elif r == 'f':
            v = regs['af'] & (0xFF & ~(F_UNDOC if 'f53' in rt.skip else 0))
        else:
            v = regs[r]
            if xl and r in xl:
                v = (v - xl[r](0)) & 0xFFFF
        out += v.to_bytes(2, 'little')
    out += (sp & 0xFFFF).to_bytes(2, 'little')
    for lo, _, ln in places:
        out += ram[lo:lo + ln]
    for name, n in outside_parts(places):
        out += outside_part(game, name, n)
    return bytes(out)


def proj_where(rt, places, mine, theirs, most=12):
    """Where two projections differ: [text], the native's value first."""
    out, at = [], 0
    for what, ln in layout(rt, places):
        a, b = mine[at:at + ln], theirs[at:at + ln]
        if a != b:
            if isinstance(what, str) and what.endswith(' +'):     # (outside_parts)
                out += [f'{what}{k:02X} {p:02X}/{q:02X}' for k, (p, q) in enumerate(zip(a, b)) if p != q]
            elif isinstance(what, str):
                out.append(f'{what} {int.from_bytes(a, "little"):04X}/{int.from_bytes(b, "little"):04X}')
            else:
                out += [f'${what + k:04X} {p:02X}/{q:02X}' for k, (p, q) in enumerate(zip(a, b)) if p != q]
        at += ln
    return out[:most] + (['...'] if len(out) > most else [])


def set_byte(s):
    return 0xFF if s is None else 0xFE if s < 0 else s


class Ref:
    """The reference (tools/native/reference.py: a blessed build of the
    native, tests/reference/<set>/) as the second machine: a Game of its
    own on its disc, each case run there as on the game's (native_side:
    its native_in, allow, sets, scrub; the registers into the pages at
    their native places, those of a routine's own translation by its own
    symbols), its result taken as two natives' are compared (projection),
    and cached by the case (reference.py Cache in NB's ref_cache: a
    case's 16-byte key, its result's digest, the set it asked, its own
    strays), so that a run after the first runs only the game's.  The
    game's result against it: the projection's digest the same, the set
    asked the same, and none of the game's own stray writes; where it differs, the reference run again for the places
    (detail; a mutant's runs say only that it differs)."""

    def __init__(self, refdir, nb):
        self.ref = reference.Reference(refdir)
        self.game = Game(self.ref.dsk, self.ref.sym, ref=True)
        self.cache = reference.Cache(nb, self.ref, [os.path.join(HERE, f) for f in (
            'logic_diff.py', 'logic_map.py', 'flow_test.py', 'course.py', 'reference.py')])
        self.runs, self.detail = 0, True
        self.covering = None                    # (--cover: the game whose profile the runs here pause)

    def key(self, name, case):
        what_case, ram, regs_in, i, stage, *more = case
        return reference.key(name, what_case, bytes(ram), sorted(regs_in.items()), i, stage, tuple(more))

    @staticmethod
    def table(name):
        """The cache's table of a routine (its name)."""
        return name

    def result(self, rt, case):
        """The case on the reference: (projection, set) or the error's text."""
        self.runs += 1
        g = self.covering                       # (cpcdbg's profile is the process's: off while the
        if g is not None:                       # reference runs, so that only the game's are counted)
            cpcdbg.LIB.cpcdbg_profile(None, None)
        try:
            return self._result(rt, case)
        finally:
            if g is not None:
                cpcdbg.LIB.cpcdbg_profile_banked(g.c._pt, g.c._ps)
                cpcdbg.LIB.cpcdbg_profile_from(-1)

    def _result(self, rt, case):
        try:
            r, places, _, xl, _ = native_side(self.game, rt, case)
            out = projection(rt, r, places, xl, self.game), self.game.set, r[3]
            if rt.disc:
                self.game.home()
            return out
        except RuntimeError as e:
            if rt.disc:
                self.game.reboot()
            return str(e)

    def compare(self, name, rt, case, n, places, xl, game):
        """The game's result (n: native_side's) against the reference's on
        the case: -> the differences."""
        k = self.key(name, case)
        v = self.cache.get(self.table(name), k)
        if v is None:
            got = self.result(rt, case)
            if isinstance(got, str):
                v = b'E' + got.encode()
            else:
                proj, s, strays = got
                v = b'R' + reference.key(proj) + bytes([set_byte(s)]) + '\n'.join(strays).encode()
            self.cache.put(self.table(name), k, v)
        if v[:1] == b'E':
            return [f'the reference: {v[1:].decode()}'] + n[3]
        mine = projection(rt, n, places, xl, game)
        d = []
        if reference.key(mine) != v[1:17]:
            if self.detail:
                got = self.result(rt, case)
                d += [got] if isinstance(got, str) else proj_where(rt, places, mine, got[0]) or [
                    'the reference\'s result run again the native\'s, its cached one not (not repeatable)']
            d = d or ['the native\'s result not the reference\'s']
        more = case[5:]
        if rt.sets and not more and set_byte(game.set) != v[17]:
            d.append(f'the set asked: the native\'s {game.set}, the reference\'s '
                     f'{ {0xFF: None, 0xFE: -1}.get(v[17], v[17]) }')
        if v[18:]:
            d.append('the reference\'s own: ' + v[18:].decode().replace('\n', ', '))
        return d + n[3]


def run_cases(game, ref, name, cases, show=0):
    """A routine's cases, each run on the game (one) and compared with the
    reference's (Ref): -> the cases that differ."""
    rt = ROUTINES[name]
    bad = []
    for case in cases:
        what_case, ram, regs_in, i, stage, *more = case
        if stage == 'auto':
            ram64 = bytearray(0x10000)
            ram64[0xC000:0xE000] = ram
            stage = game.map.stage_of(ram64)
            case = (what_case, ram, regs_in, i, stage, *more)
        try:
            n, places, given, xl, staged = native_side(game, rt, case)
            mine = rt.expect(ram, game) if rt.expect and not more else []
            d_ref = ref.compare(name, rt, case, n, places, xl, game) + mine
            if rt.disc:
                game.home()
        except RuntimeError as e:       # (the game's never back: a difference)
            d_ref = [str(e)]
            if rt.disc:
                game.reboot()
        if d_ref:
            bad.append((what_case, d_ref))
    for what_case, d in bad[:show]:
        print(f'    {what_case} (the reference): {len(d)} differ: ' + ', '.join(d[:8]))
    return bad


def main(dsk, sym_path, *rest):
    quick = '--quick' in rest
    show = next((int(a[7:]) for a in rest if a.startswith('--show=')), 3)
    names = [a for a in rest if not a.startswith('--')] or list(ROUTINES)
    t0 = time.time()
    nb = os.path.dirname(os.path.abspath(sym_path))
    global NB, REC, SET_DIR
    NB = nb
    REC = next((a[6:] for a in rest if a.startswith('--rec=')), None)
    SET_DIR = next((a[6:] for a in rest if a.startswith('--set=')), None)
    if not REC or not SET_DIR:
        raise SystemExit('logic_diff.py: --rec=DIR (the reference\'s recordings of the flows: ref_record.py --where) '
                         'and --set=DIR (the course set: make\'s SET_DIR)')
    missing = [f for f in [os.path.join(REC, 'flow_attract.flow'), os.path.join(nb, 'set.img'),
                           os.path.join(SET_DIR, 'road.txt')] if not os.path.exists(f)]
    if missing:
        raise SystemExit(f'logic_diff.py: {", ".join(missing)}: not there')
    game = Game(dsk, sym_path)
    ref = Ref(next((a[6:] for a in rest if a.startswith('--ref=')), reference.default()), nb)
    print(f'logic_diff.py: against {ref.ref}')
    print(f'logic_diff.py: the flows\' images {REC}\'s (the reference\'s recordings), '
          f'the plans\' tables {os.path.join(nb, "set.img")}\'s, the physics\' and the traffic\'s numbers '
          f'{SET_DIR}\'s texts; compared too, the display\'s bytes, the stage area and depth_buf')
    cover = next((a[8:] for a in rest if a.startswith('--cover=')), None)
    if cover:
        game.c.profile_banked()
        ref.covering = game
    attract = snapshots(os.path.join(nb, 'flow_attract.flow'), lambda ram: ram[0x102] == 5)
    base = attract[len(attract) // 2][1]        # (a demo race's RAM: the pure ones' background)
    print(f'logic_diff.py: R read at {len(game.sites)} places in'
          + f' the native\'s logic (cpcdbg sets R: the case\'s, checked); {len(attract)} '
          f'handshakes of the attract flow\'s race ({time.time() - t0:.1f} s)')
    failed = 0
    plan = {}
    for name in names:
        rng = random.Random(SEEDS[name])
        plan[name] = ROUTINES[name].cases(base, rng, quick, attract)
    for name in names:
        t = time.time()
        bad = run_cases(game, ref, name, plan[name], show)
        failed += bool(bad) or not plan[name]
        print(f'  {name} ({ROUTINES[name].what}): {len(plan[name])} cases, '
              + f'{len(bad)} from the reference ({time.time() - t:.1f} s)'
              + ('' if plan[name] else '  <- no case (the flow\'s race?)'))
        ref.cache.save()
    game.gate_back()                            # (after the last case too)
    if game.gate_fixes:                         # (no mutant in: the native's own code left the gate array
        failed += game.gate_fixes               # otherwise, which the game never does)

        print(f'  the gate array left otherwise by {game.gate_fixes} case{"s" if game.gate_fixes > 1 else ""}, no '
              f'mutant in (the routines\' own code: RAM C0 and the ROMs off at each one\'s end in the game)  <- WRONG')
    if cover:                                   # (the cases' instructions, for logic_cover.py)
        logic_cover.save(cover, game.c._ps, nb)
        game.c.profile(False)
    if '--mutants' in rest and not failed:
        missed = []
        tally = collections.Counter()           # (the catches, the controls' passes)
        ref.detail = False
        def place(label, k):
            at = game.sym[label.split('+')[0]] + int(label.split('+')[1] if '+' in label else 0)
            for _ in range(k):
                at += z80.decode(game.base, at).length
            return at, z80.decode(game.base, at).length
        if 'sat_out' in plan and not layout_mutants():
            print(f'  sat_out {PICTURE_0[1]}+{PICTURE_0[2]} ({PICTURE_0[4]}): no mutant, picture 0\'s layout no sprite '
                  '(the set\'s own: layouts.py)')
        for name, label, k, data, what in MUTANTS + tuple(layout_mutants()) + tuple(traffic_mutants()) + \
                tuple(physics_mutants()):
            if name not in plan:
                continue
            at, n = place(label, k)
            helper = bytes(game.base[STRAY_AT:STRAY_AT + 32])
            if data in (STRAY, STRAY_C6):   # (push af; ld a,(#B000); cpl; ld (#B000),a; pop af; ret)
                code = game.base[at:at + n] + (b'\xF5\x3A\x00\xB0\x2F\x32\x00\xB0\xF1\xC9' if data == STRAY else
                                               bytes.fromhex('F5C501C67FED49' '3A00512F320051' '01C07FED49C1F1C9'))
                game.base[STRAY_AT:STRAY_AT + len(code)] = code     # (C6: push bc; ld bc,#7FC6: out (c),c;
                data = b'\xCD' + STRAY_AT.to_bytes(2, 'little') + bytes(n - 3)   # ...; #7FC0 again)
            # (a list: several patches, each (label, k, bytes or a function of the game giving them), the
            # entry's label and k its first's)
            patches = [(*place(lb, kk), d(game) if callable(d) else d) for lb, kk, d in data] \
                if isinstance(data, list) else [(at, n, data)]
            olds = []
            for pat, pn, pd in patches:
                assert len(pd) <= pn, (name, what)
                olds.append((pat, bytes(game.base[pat:pat + len(pd)])))
                game.base[pat:pat + len(pd)] = pd
            old, data = olds[0][1], b''.join(pd for _, _, pd in patches)
            control = 'a control' in what
            t = time.time()
            mplan = [c[:5] + (min(c[5], MUTANT_CHAIN),) if len(c) > 5 else c for c in plan[name]]
            by = run_cases(game, ref, name, mplan, 0)
            for pat, pold in reversed(olds):
                game.base[pat:pat + len(pold)] = pold
            old = b''.join(pold for _, pold in olds)
            game.base[STRAY_AT:STRAY_AT + 32] = helper
            caught = bool(by)
            tally['control' if control else 'mutant', caught] += 1
            ok = caught != control
            missed += [] if ok else [what]
            print(f'  {name} {label}+{k} &{at:04X} {old.hex()} -> {data.hex()} ({what}): '
                  f'{"caught" if caught else "passed"}, the reference {len(by)} of {len(plan[name])} cases'
                  + f'{"" if ok else "  <- WRONG"} ({time.time() - t:.1f} s)')
            if len(tally) and sum(tally.values()) % 100 == 0:
                ref.cache.save()
        ref.cache.save()
        print(f'  against the reference: '
              f'{tally["mutant", True]} mutants caught, {tally["mutant", False]} not; '
              f'{tally["control", False]} controls passed, {tally["control", True]} not')
        print(f'  the mutants: {len(missed)} wrong (each caught, the controls passed)')
        failed = len(missed)
        if game.gate_fixes:
            print(f'  the gate array put back before {game.gate_fixes} cases (RAM C0, the ROMs off: the case '
                  f'before left it otherwise, its code astray)')
    ref.cache.save()
    print(f'  the reference: {ref.runs} cases run on it, {ref.cache.hits} results from its cache '
          f'({os.path.relpath(ref.cache.dir, nb)})')
    print(f'logic_diff.py: {len(names)} routines, {sum(len(plan[n]) for n in names)} cases'
          + (', mutants' if '--mutants' in rest else '')
          + f', against the reference, {failed} wrong ({time.time() - t0:.0f} s)')
    if failed:
        raise SystemExit(1)


if __name__ == '__main__':
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
