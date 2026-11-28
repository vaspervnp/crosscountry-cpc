#!/usr/bin/env python3
"""The racing bot: a good driver on a course set, on the native (its disc
built with COURSES), for the times a stage (tools/native/courses/COURSES.md,
"The times") and the balance's bar (tools/native/bot_games.py).

It drives a whole game on ROUTE to the goal as the autopilot's goal flows
do (the title, the music select, the forks taken as ROUTE says), but
as a player would: high gear once moving (the joypad's DOWN: v_gear), the
car's x on the road (v_car_x) kept at the centre, and it knows the road:
from the course's own lists (coursec.py) it brakes before each bend to the
speed at which the car holds the line at its radius (the push, st_bend_pull,
against the full steering less its understeer, st_understeer: `hold`), lifting
past it, braking well past it; it steers round the traffic ahead (the
slots $C360/$C380: tc_touch's touch, their x within 36 pixels of the car's
at its line), slower in a bend while it does, behind a car where the road
ends on its side. It never crashes on cross/ (0 in 110 games). The bot
knows the physics (the course set's physics.txt, tools/native/physics.py):
its hold by the bend's push's divisor, its braking (BRAKE_A) by the
brakes' (the steps from 260 to 170, the engine's model: cross/'s 10).

Per stage it prints its lap (from its start to its fork: the green light
on stage 1, the gate's distance 0 after), the stage with its fork section
(its start to the next stage's: the time a checkpoint gives covers that;
a goal's to 1948, where the timer stops), its crashes (v_crash #FF), its
bumps (a car touched: the speed halved), its mean speed, in game seconds
(the timer's: 60 handshakes, flow_frame, not 60 frames: where the game lags
its time runs slow too); with --timed the time is the game's own
(difficulty 1, $DE27, the native's) and the time at each
stage's start and end (after the checkpoint's add; a goal's the time
left); else the time is kept up (v_time poked, as the goal flow).
--seed=N: the random numbers' state (v_random) at the green light, other
traffic; --no-traffic: the traffic taken off the road (the course's own
time); --trace=out.json: a line a frame.

The machine (--native=core.sym, its disc crosscountry.dsk) is the native: its pages (course.py
PAGES and FLOW_PAGES) as the logic's RAM, $C000-$DFFF (0 where no page
holds it), read at each handshake; a poke a page's byte; a run a handshake
(flow_test.py Flow: the pad the buttons held, flow.asm's), the game's clock
one a run; the set's physics from the set (physics.of_set; cross/'s
where it has no physics.txt).  The bot decides once a handshake.

Usage: course_bot.py crosscountry.dsk COURSES ROUTE --native=core.sym [--json=out.json] [--timed] [--seed=N]
       [--no-traffic] [--margin=F] [--brake=A] [--trace=out.json]
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import coursec  # noqa: E402
import physics  # noqa: E402

UP, DOWN, LEFT, RIGHT, B1, B2 = 1, 2, 4, 8, 16, 32      # (the pad's bits: flow.asm's pad)
LEVEL_A, FORK_A, CHOICE_A = 0xC11D, 0xC1F8, 0xC1F9      # (coverage.py's: the next fork, passing one, the branch)

NAMES = coursec.NAMES
STATE, STAGE, FORK, DIST = 0x102, 0x1F6, 0x1F8, 0x1A9      # (RAM from $C000)
SPEED, GEAR, X, CRASH, FRAME = 0x14A, 0x1C0, 0x1E5, 0x1D7, 0x321
TIME = 0xDE01
TRAFFIC = (0x360, 0x380)                # the traffic's slots: +0 type, +2 x on the screen, +10 z, +29 speed
EDGE = 96                               # the car's x (v_car_x, + left) kept within this
BRAKE_CROSS = 2600.0                    # speed^2 a unit of braking at cross/'s brakes (physics.py DEFAULT: 10
BRAKE_A = BRAKE_CROSS                   # steps from 260 to 170); the set's: x cross/'s steps over its (main)
PUSH_DIV = 0xDC                         # the bend's push's divisor (the set's: main)
LEAD = 4                                # units before a bend's drive: at its speed by then
DODGE_SLOW = 0.85                       # a bend's speed while steering round a car
PX = 0.55                               # a traffic car's pixels at the car's line a unit of v_car_x


def hold(R, margin=1.0):
    """The fastest speed at which full steering holds the line at radius R:
    the push (st_bend_pull: ($443 / min(R, 127) - 1) x speed / PUSH_DIV, the
    set's divisor) no more than the steering's (st_across:
    c / 8 + c / 32 of c = 127, less the understeer st_understeer: R under 64 and
    speed over 147). x margin."""
    k = 0x443 // min(R, 127) - 1
    best = 0
    for v in range(60, 300):
        c = 127
        if R < 64 and v > 147:
            c = 127 * (0x24C0 - (v - 147) * (64 - R)) // 0x24C0
        if k * v // PUSH_DIV <= (c >> 3) + (c >> 5):
            best = v
    return min(300, best * margin)


class Bot:
    def __init__(self, cs, route, margin=1.0, traffic=True):
        self.route, self.margin, self.traffic = route, margin, traffic
        bends = lambda st: [(d, w, R) for d, w, R, _ in st.drives if w != 0xFF]
        self.drives = [bends(st) for st in cs.stages]
        self.fork = bends(cs.fork)
        self.lim = {}
        self.dodge = {}                 # slot -> [its way, the x held] till it has passed
        self.z = {}
        self.dodging = False
        self.x_last, self.vx = 0, 0

    def limit(self, R):
        if R not in self.lim:
            self.lim[R] = hold(R, self.margin) if R else 300
        return self.lim[R]

    def allowed(self, drives, dist):
        """The speed allowed at `dist`: the bend it is in, the bends ahead
        braked for; and whether it is in a bend."""
        v, inside = 300.0, False
        for i, (d, w, R) in enumerate(drives):
            end = drives[i + 1][0] if i + 1 < len(drives) else d + 1000
            if w == 0 or end <= dist:
                continue
            lim = self.limit(R)
            if d <= dist:
                v, inside = min(v, lim), True
            elif d - dist < 120:
                v = min(v, math.sqrt(lim * lim + BRAKE_A * max(0.0, d - dist - LEAD)))
        return v, inside

    def aim(self, ram, x, bend):
        """The x aimed at (v_car_x) and the speed to follow at (None: free):
        away from each traffic car the car would touch (tc_touch: their x at
        the car's line within 36 pixels of the car's; here its sprite's x
        within 44, from z #0C, iy+10, on), the side away from it unless
        the road ends there (then across while it is far, else behind it),
        until it is clear, then that x held till it passes (z #30)."""
        lim = 64 if bend else 88
        aims, follow = [], None
        for s in TRAFFIC:
            t, z = ram[s], ram[s + 10]
            if t & 0x7F < 0x0F or t == 0x1E or z >= 0x30 or z < self.z.get(s, 0):
                self.dodge.pop(s, None)         # (passed, gone, or another car in its slot)
            self.z[s] = z
            if t & 0x7F < 0x0F or t == 0x1E or z >= 0x30:
                continue
            rel = ram[s + 2] - 0x80             # (its x on the screen against the car's)
            near = z >= 0x08 and abs(rel) < 44
            if near and s not in self.dodge:
                way = 1 if rel >= 0 else -1     # (+1: left, v_car_x up: the road, the car, right)
                if way * x > lim - 24:
                    way = -way if z < 0x1C else 0
                self.dodge[s] = [way, None]
            if s not in self.dodge:
                continue
            way, held = self.dodge[s]
            if way == 0:
                follow = ram[s + 29] if follow is None else min(follow, ram[s + 29])
            elif near and way * x >= lim - 4 and z >= 0x14:
                # (the road ends that way, and it is near: behind it)
                follow = ram[s + 29] - 8 if follow is None else min(follow, ram[s + 29] - 8)
                aims.append(x)
            elif near:
                self.dodge[s][1] = None
                aims.append(max(-lim, min(lim, x + 40 * way)))
            else:
                if held is None:
                    self.dodge[s][1] = held = x
                aims.append(held)
        if len(aims) == 2 and (aims[0] - x) * (aims[1] - x) < 0:
            return x, min(follow or 300, 200)
        self.dodging = bool(aims)
        return (aims[0] if aims else 0), follow

    def frame(self, m, timed):
        ram = m.ram
        if ram[FORK_A & 0x1FFF] == 3:
            level = min(ram[LEVEL_A & 0x1FFF], len(self.route) - 1)
            m.poke(CHOICE_A, 0 if self.route[level] == 'L' else 1)
        speed = ram[SPEED] | ram[SPEED + 1] << 8
        x = ram[X] | ram[X + 1] << 8
        x -= 0x10000 if x & 0x8000 else 0
        dist = ram[DIST] | ram[DIST + 1] << 8
        st, fork = ram[STAGE], ram[FORK]
        drives = self.fork if fork else self.drives[st] if st < len(self.drives) else []
        v, bend = self.allowed(drives, dist)
        target, follow = self.aim(ram, x, bend) if self.traffic else (0, None)
        if x != self.x_last:
            self.vx, self.x_last = x - self.x_last, x
        b = B2
        # the car's x on the road toward the aim, its way of moving ahead
        # (the steering ramps over ~4 loops, st_lean)
        e = target - (x + 2 * self.vx)
        steer = LEFT if e > 6 else RIGHT if e < -6 else 0
        if x > EDGE:                        # (v_car_x: positive is left of the centre)
            steer = RIGHT
        elif x < -EDGE:
            steer = LEFT
        b |= steer
        if speed >= 170 or ram[GEAR] and speed >= 90:
            b |= DOWN
        if follow is not None:
            v = min(v, follow)
        if bend and self.dodging:
            v *= DODGE_SLOW                 # (in a bend at its speed the steering has no more to give)
        if speed > v + 8:
            b = (b & ~B2) | B1
        elif speed > v:
            b &= ~B2
        if not timed:
            m.poke(TIME, 0x60)
        m.set_buttons(b)
        m.run(1)


def bcd(v):
    return (v >> 4) * 10 + (v & 15)


class Native:
    """The machine the bot drives, the native (--native): ram the logic's
    $C000-$DFFF as the native's pages hold it, read at each handshake; poke
    a page's byte; run(n) n handshakes, the pad the buttons held; press."""

    def __init__(self, dsk, sym):
        from flow_test import Flow
        from course import native
        self.f, self.native = Flow(dsk, sym), native
        self.held = 0
        self.ram = self.pages()

    def pages(self):
        out = bytearray(0x2000)
        for lo, data in self.f.ram().items():
            out[lo - 0xC000:lo - 0xC000 + len(data)] = data
        return bytes(out)

    def poke(self, addr, value):
        self.f.c.write_ram(self.native(addr), bytes([value]))
        r = bytearray(self.ram)
        r[addr & 0x1FFF] = value
        self.ram = bytes(r)

    def set_buttons(self, held):
        self.held = held

    def run(self, n=1):
        for _ in range(n):
            self.f.c.write_ram(self.f.sym['pad'], bytes([~self.held & 0xBF | 0x40]))
            self.f.next()
        self.ram = self.pages()

    def press(self, buttons, frames=6):
        old = self.held
        self.set_buttons(old | buttons)
        self.run(frames)
        self.set_buttons(old)
        self.run(frames)


def main(dsk, setdir, route, *opts):
    js = next((o[7:] for o in opts if o.startswith('--json=')), None)
    margin = float(next((o[9:] for o in opts if o.startswith('--margin=')), 1.0))
    global BRAKE_A, PUSH_DIV
    sym = next((o[9:] for o in opts if o.startswith('--native=')), None)
    if not sym or any(o.startswith(('--flow=', '--gfx=', '--steer=')) for o in opts):
        raise SystemExit(__doc__)               # (--flow=, --gfx= and --steer= refused)
    phys = physics.of_set(setdir)                   # (the set's physics, its grip and its brakes; cross/'s
    PUSH_DIV = phys['push_div']                     # where it has none)
    BRAKE_A = float(next((o[8:] for o in opts if o.startswith('--brake=')),
                         BRAKE_CROSS * (physics.braking(physics.defaults()) / physics.braking(phys))))
    timed = '--timed' in opts
    seed = int(next((o[7:] for o in opts if o.startswith('--seed=')), 0))
    trace = [] if any(o.startswith('--trace=') for o in opts) else None
    cs = coursec.read_set(setdir)
    clear = '--no-traffic' in opts
    bot = Bot(cs, route, margin, not clear)
    # the game's clock: its handshakes (flow_frame: the timer counts 60 of them a
    # second)
    hs = [0]
    m = Native(dsk, sym)                        # (the native: a run a handshake)
    step = m.run

    def run1(n=1):
        for _ in range(n):
            step(1)
            hs[0] += 1

    m.run = run1

    def until(states, limit, drive=None):
        for _ in range(limit):
            if m.ram[STATE] in states:
                return
            drive() if drive else m.run(1)
        raise SystemExit(f'state {m.ram[STATE]:02X} after {limit} frames, waiting for {states}')

    until((0x03, 0x05), 2000)
    m.run(60)
    m.press(B2)                                 # the game
    until((0x07,), 600)
    m.run(30)
    m.set_buttons(RIGHT)                        # the third song
    m.run(10)
    m.press(RIGHT | B2)
    m.set_buttons(0)
    until((0x09,), 600)
    m.run(120)
    m.set_buttons(B2)
    until((0x0B,), 1200)
    if seed:
        m.poke(0xC10C, seed & 0xFF)             # (the random numbers' state, math_random: other traffic)
        m.poke(0xC10D, seed >> 8)
    m.poke(0xDE22, 0x25)                        # (a score the table takes: the name entry)
    # the race, a frame at a time, with its stages' spans
    stats, cur, prev = [], None, None
    ended = None
    for _ in range(60 * 60 * 20):
        ram = m.ram
        s = ram[STATE]
        if s in (0x0C, 0x0D, 0x12, 0x13):
            ended = s
            break
        st, fork = ram[STAGE], ram[FORK]
        dist = ram[DIST] | ram[DIST + 1] << 8
        speed = ram[SPEED] | ram[SPEED + 1] << 8
        if s in (0x0B,) and fork == 0 and (cur is None or cur['k'] != st) and dist < 40:
            if cur:
                cur['section'] = (hs[0] - cur['f0']) / 60
                cur['left_after'] = bcd(ram[TIME & 0x1FFF])
            cur = dict(k=st, name=NAMES[st], f0=hs[0], crashes=0, bumps=0, speeds=0, n=0,
                       time_at_start=bcd(ram[TIME & 0x1FFF]))
            stats.append(cur)
        if cur:
            if fork and 'lap' not in cur:
                cur['lap'] = (hs[0] - cur['f0']) / 60
                cur['left_at_fork'] = bcd(ram[TIME & 0x1FFF])
            if prev is not None:
                if ram[CRASH] == 0xFF and prev[CRASH] != 0xFF:
                    cur['crashes'] += 1
                was = prev[SPEED] | prev[SPEED + 1] << 8
                if was - speed > 40 and ram[CRASH] != 0xFF:
                    cur['bumps'] += 1           # (a car touched: the speed halved)
            cur['speeds'] += speed
            cur['n'] += 1
        prev = ram
        if clear:
            for t in TRAFFIC:                   # (the traffic taken off the road: the course's own time)
                if ram[t]:
                    m.poke(0xC000 + t, 0)
        if trace is not None:
            x = ram[X] | ram[X + 1] << 8
            trace.append((hs[0], st, fork, dist, speed, x - (0x10000 if x & 0x8000 else 0), ram[CRASH], ram[FRAME],
                          m.held, ram[0x360], ram[0x362], ram[0x36A], ram[0x380], ram[0x382], ram[0x38A],
                          ram[TIME & 0x1FFF]))
        bot.frame(m, timed)
    if cur:
        cur['section'] = (hs[0] - cur['f0']) / 60
        cur['left_after'] = bcd(m.ram[TIME & 0x1FFF])
        cur.setdefault('lap', cur['section'])
        if ended in (0x12, 0x13):
            cur['section'] = cur['lap']         # (a goal's: the timer stops at its line, 1948)
    for c in stats:
        c['mean_speed'] = round(c.pop('speeds') / max(1, c.pop('n')))
        c.pop('f0')
    out = dict(route=route, set=os.path.basename(os.path.normpath(setdir)), timed=timed, margin=margin,
               ended={0x0C: 'time up', 0x0D: 'time up', 0x12: 'goal', 0x13: 'goal'}.get(ended, ended),
               stages=stats)
    for c in stats:
        print(f"{c['name']:3s} lap {c.get('lap', 0):6.1f} s, with its section {c.get('section', 0):6.1f} s, "
              f"crashes {c['crashes']}, bumps {c['bumps']}, mean speed {c['mean_speed']}"
              + (f", time {c['time_at_start']} at its start, {c.get('left_after')} at its end" if timed else ''),
              flush=True)
    print(f'{route}: {out["ended"]}')
    if js:
        json.dump(out, open(js, 'w'), indent=1)
    if trace is not None:
        json.dump(trace, open(next(o[8:] for o in opts if o.startswith('--trace=')), 'w'))


if __name__ == '__main__':
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
