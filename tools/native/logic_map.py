#!/usr/bin/env python3
"""The course's pointers between the logic's RAM addresses, the tests' views'
coordinates (tools/native/course.py PAGES and FLOW_PAGES: the logic's pages
at their native places), and the native's (course_map.json): the stage's
lists in the stage area while it is loaded, the scroll tables' page, the
sprite table's ends, the depth table (Map, translate, page_ptr, word).
flow_script.py, ref_record.py, logic_diff.py and flow_diff.py read the
views through it.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from course import PAGES  # noqa: E402  (the logic's pages in base 1)


# the course's pointers among the logic's variables, and where they point:
# the course's lists (the stage's: profiles, physics, objects, shapes), the
# shape sequence, the depth table
PTR_COURSE = (0xC1A6, 0xC1E3, 0xC202, 0xC20D, 0xC214)
PTR_DEPTH = 0xC1B5                          # bank 2's depth table: the native's copy
PTR_PAGE = (0xC197, 0xC199)                 # into the scroll table's page
PTR_SAT = (0xC117, 0xC119)                  # the sprite table's ends


def native(a):
    for lo, hi, at in PAGES:
        if lo <= a < hi:
            return a - lo + at
    raise ValueError(hex(a))


class Map:
    """The logic's course pointers to native ones and back (course_map.json): a
    stage's lists are in the stage area while it is loaded."""

    def __init__(self, path, sym):
        m = json.load(open(path))
        self.sym = sym
        self.stages = m['stages']
        self.blocks = [bytes.fromhex(b) for b in m['blocks']]
        self.resident = [(p, n, sym[label]) for p, n, label in m['resident']]
        self.seq = (m['seq'][0], m['seq'][1], sym['shape_seq'])
        self.depth = bytes.fromhex(m['depth'][1])
        self.depth_at = m['depth'][0]
        self.area = sym['stage_area']

    def stage_of(self, ram):
        """The stage whose lists are loaded: the one v_object_list (objects) is in."""
        p = word(ram, 0xC202)
        for st, lists in enumerate(self.stages):
            lo, n, _ = lists[2]
            if lo <= p <= lo + n:
                return st
        return None

    def places(self, stage):
        """(logic's address, length, native address) of the course's data."""
        out = [(lo, n, self.area + off) for lo, n, off in self.stages[stage]] if stage is not None else []
        return out + self.resident + [self.seq]

    def to_native(self, p, stage):
        if p == 0:                          # (none yet)
            return 0
        for end in (0, 1):                  # (a list's end: past its last record)
            for lo, n, at in self.places(stage):
                if lo <= p < lo + n + end:
                    return at + p - lo
        raise ValueError(f'no native place for {p:04X}')

    def to_ram(self, p, stage):
        for end in (0, 1):
            for lo, n, at in self.places(stage):
                if at <= p < at + n + end:
                    return lo + p - at
        return p


def page_ptr(p, to_native):
    """$CBxx/$CCxx <-> their native page."""
    if to_native:
        return native(p) if 0xCA00 <= p < 0xCD00 else p
    return p - native(0xCA00) + 0xCA00 if native(0xCA00) <= p < native(0xCCFF) + 1 else p


def word(ram, a):
    return ram[a] | ram[a + 1] << 8


def translate(ram, m, to_native, stage):
    """The owned pointers in ram (logic-addressed) to native values, or back."""
    out = bytearray(ram)

    def put(a, v):                      # (16 bits: a shape past the tables', a mutant's, wraps)
        out[a], out[a + 1] = v & 0xFF, v >> 8 & 0xFF
    for a in PTR_COURSE:
        p = word(ram, a)
        put(a, m.to_native(p, stage) if to_native else m.to_ram(p, stage))
    for a in PTR_PAGE:
        put(a, page_ptr(word(ram, a), to_native))
    sat = m.sym['v_sat']
    for a in PTR_SAT:
        p = word(ram, a)
        put(a, p - 0xC600 + sat if to_native else p - sat + 0xC600)
    buf = m.sym['depth_buf']
    put(PTR_DEPTH, buf if to_native else m.depth_at + 96 * ram[0xC1B4])
    return out
