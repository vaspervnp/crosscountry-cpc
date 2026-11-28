#!/usr/bin/env python3
"""The step's meter ("a step takes N NOPs"): the native alone, booted and
driven by a flow's input script (flow_script.py's Machine: the reference's,
tests/reference/<set>/flow_*.script).

At each handshake the NOPs from logic_step's entry to hook_done (src/native/
logic.asm: the flow's step, the race loop's course_loop, course_out and
player_out in it, and the interrupts that came between, the frame jobs'
among them), the state (v_state) at the step's start; and the same without
the frame jobs (flow_frame_job to flow_frame_ran: the disc's, the
streamer's), which run in the steps' interrupts.  Printed per kind of step:
the race's (v_state $0B), the demo's (5)
and every step ("a step takes N NOPs (at most M; 1 in 10 over P)"), and the
race's and the demo's five longest with their handshakes.

The game's own step, its interrupts and jobs in it, the flow's states
between the races too (a race's first steps carry the stage's disc loads:
~946,000 NOPs at a race's start).

A script whose jobs ran again refused, as Flow refuses it (the reference's
scripts the autopilot's).

Usage: step_meter.py crosscountry.dsk core.sym flow.script [handshakes]
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import flow_script as fs  # noqa: E402
from course import native  # noqa: E402

STATE = native(0xC102)
DEMO, RACE = 0x05, 0x0B


def line(name, steps, col):
    """"a step takes ..." of steps' column col (1: whole, 2: without the
    frame jobs), or None."""
    ns = sorted(s[col] for s in steps)
    if not ns:
        return None
    return (f'{name}: {len(ns)} steps, a step takes {sum(ns) // len(ns)} NOPs (at most {ns[-1]}; '
            f'1 in 10 over {ns[len(ns) * 9 // 10]})')


def main(dsk, sym_path, script, *rest):
    t0 = time.time()
    upto = int(rest[0]) if rest else None
    head, recs = fs.load(script)
    m = fs.Machine(dsk, sym_path, head)
    f, c, S = m.f, m.f.c, m.f.sym
    marks = [S['logic_step'], S['hook_done'], S['flow_frame_job'], S['flow_frame_ran']]
    for pc in marks:
        c.brk(pc)
    steps = []                              # (handshake, NOPs, NOPs without the frame jobs, state)
    cur = [None]                            # (the step's start: ticks, state)
    job = [None, 0]                         # (a frame job's start, the step's jobs' ticks so far)

    def next_handshake():                   # (Flow.next's, the marks counted on the way)
        f.h += 1
        end = c.ticks() + 240_000_000
        while True:
            us = min(5_000_000, (end - c.ticks()) // 4)
            if us <= 0 or not c.run_until(S['flow_frame'], us):
                raise SystemExit(f'step_meter.py: the flow stopped (pc {c.regs()["pc"]:04X})')
            pc, base = c.trace()[-1], c.ram_config() & 7 == 0
            if base and pc == S['flow_frame']:
                return
            if base and pc == S['flow_frame_ran'] and job[0] is not None:
                job[1] += c.ticks() - job[0]
                job[0] = None
            if base and pc == S['flow_frame_job']:
                job[0] = c.ticks()
            elif base and pc == S['logic_step']:
                cur[0] = (c.ticks(), c.read_ram(STATE, 1)[0])
                job[1] = 0
            elif base and pc == S['hook_done'] and cur[0] is not None:
                t, st = cur[0]
                steps.append((f.h, (c.ticks() - t) // 4, (c.ticks() - t - job[1]) // 4, st))
                cur[0] = None
            c.run_until(None, 1)

    f.next = next_handshake
    for _ in m.handshakes(recs, upto):
        pass
    for pc in marks:
        c.brk(pc, False)
    name = os.path.basename(script)
    race = [s for s in steps if s[3] == RACE]
    demo = [s for s in steps if s[3] == DEMO]
    print(f'step_meter.py: {name}: {len(recs[:upto])} handshakes, {len(steps)} steps '
          f'({time.time() - t0:.0f} s)')
    for kind, ss in (('the race (v_state $0B)', race), ('the demo (v_state 5)', demo), ('every step', steps)):
        whole = line(kind, ss, 1)
        if whole:
            print(f'  {whole}; without the frame jobs {line(kind, ss, 2).split("takes ")[1]}')
    for kind, ss in (('the race', race), ('the demo', demo)):
        if ss:
            top = sorted(ss, key=lambda s: -s[1])[:5]
            print(f'  {kind}\'s longest: ' + ', '.join(f'{n} at handshake {h}' for h, n, _, _ in top))
    if not steps:
        raise SystemExit(f'step_meter.py: {name}: no step measured')


if __name__ == '__main__':
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
