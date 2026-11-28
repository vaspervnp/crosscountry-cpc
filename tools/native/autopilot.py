#!/usr/bin/env python3
"""The flows' autopilot on the native: a flow's input script
(flow_script.py's) made by driving the native alone, so that a
reference's scripts need nothing else: make native-bless takes them.

The scenario, its waits in handshakes: attract (the flow ATTRACT handshakes long, no input), timeup
(a game raced to its time up, no route poked, the buttons held on through
its map, name entry and demo into a second game raced to its time up, then
the name entry and the demo) and goal ROUTE (goal:
LRRL; goal_<ROUTE>: the
goal flows' routes, make's GOAL_ROUTES: the time kept up, v_time #60, the
forks taken as ROUTE says, to the goal, its ending, the name entry and the
demo).  In a race, drive()'s rules a handshake at a time on the
native's own state (its pages by their addresses in the logic's RAM,
course.py native): the road kept, the scroll at line 160 (the render
state's line table
rs_scroll at pair 34: cpcref FIRST_LINE 92) LEFT or RIGHT where it is more
than 3 off, B2 held; the route's branch poked into v_fork_way while v_fork is 3;
B1 where the "gear byte" v_slot9_x_hi is 0, 5 handshakes of each 20
of a call (30 handshakes), out of a race (state #0B) only; the title, the music
select's third song, the race's start, the map's three letters and END
by the scenario.  The name entry's buttons
only while its state is #11 (the native's entry takes its own handshakes:
a press past it, in the demo, would begin a game).  The pad a handshake
is decided at it, on what the handshake's job left; a pad read a
handshake behind (before the job) the race, a step every second
handshake, doesn't feel (delay 0 and 1 the same race over 30,367
handshakes).

The script holds the pad a handshake and the pokes before its look, no
writes after it and no jobs run again: no other pacing (no lag frames,
no wait for VRAM, no job run twice).  Beside it, SCRIPT's run (SCRIPT less .script,
.run: a JSON line, then zlib'd 20 bytes a handshake: its state v_state,
v_stage, v_level, v_fork and 16 bytes of its look: the pages raw, C6's sprite
image but its slots 106-149, mdl_1's 6 bytes and hr_odd, flow_script.py
view's parts as the native holds them), for replay and compare.

  make DSK SYM FLOW OUT.script
        FLOW (attract, timeup, goal, goal_<ROUTE>) driven on the build (DSK,
        SYM), its script and run written; a line said: its handshakes,
        pokes, states' runs and the stages raced
  replay DSK SYM SCRIPT
        the script replayed on the build as every test replays one
        (flow_script.py Machine) against its run, each handshake's state
        and look: 0 different, or exit 1
  compare SCRIPT REFSCRIPT RECFLOW [--json=OUT]
        the script and its run against a reference's script of the flow
        (REFSCRIPT) and the reference's run of it (RECFLOW: ref_record.py's
        flow_F.flow, the reference replayed from REFSCRIPT): each's
        handshakes and pokes, its writes after the look and jobs run again;
        the states' runs matched in turn while their states agree, per run
        the pads the same (the autopilot's a handshake before the
        reference's, a reference's pad read a handshake behind) and the
        pokes; the races' sum (state #0B); the forks raced (v_stage's changes
        in a race); exit 1 if the forks raced or the last state are not the
        reference's

Usage: autopilot.py make DSK SYM FLOW OUT.script | replay DSK SYM SCRIPT
       | compare SCRIPT REFSCRIPT RECFLOW [--json=OUT]
"""
import ctypes
import hashlib
import json
import os
import sys
import time
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from flow_test import Flow, places  # noqa: E402
from course import native  # noqa: E402

UP, DOWN, LEFT, RIGHT, B1, B2 = 1, 2, 4, 8, 16, 32      # (the pad's bits: flow.asm's pad)
TIME, STATE, LEVEL, FORK, CHOICE, STAGE, GEAR = 0xDE01, 0xC102, 0xC11D, 0xC1F8, 0xC1F9, 0xC1F6, 0xC423
PAIR = (160 - 92) // 2                  # (line 160 in the render state's pairs: cpcref FIRST_LINE)
ATTRACT = 5816                          # (the attract flow's handshakes: the reference's script's at
#                                          its bless)
GOAL = 'LRRL'                           # (the goal flow's route: make's flow_goal, C's)
SPR_IMAGE, SPR_SIZE = 0x1000, 0xAA0     # (flow_test.py's: the sprite image in C6)
PICTURE_SLOTS = ((0x2D40 - 0x2000) // 2 // 16, ((0x2FC0 - 0x2000) // 2 + 2 * 12 * 16) // 16)
HR_OBJ = 12 * 16                        # (flow_test.py's: per object its tiles' rows)
REC = 20                                # (a run's record: state, v_stage, v_level, v_fork, the look's 16)


class Native:
    """The native at its first handshake (flow_test.py Flow), its pages by
    their addresses in the logic's RAM, and its look (16 bytes)."""

    def __init__(self, dsk, sym):
        self.f = Flow(dsk, sym)
        self.c, self.sym = self.f.c, self.f.sym
        self.c6 = ctypes.cast(__import__('cpc')._lib.cpcemu_ram_ptr(self.c._h, 4 + 2), ctypes.c_void_p).value

    def r(self, a):
        return self.c.read_ram(native(a), 1)[0]

    def w(self, a, b):
        self.c.write_ram(native(a), b)

    def next(self):
        self.f.next()


def look(f, c6):
    """16 bytes of what flow_script.py's view holds, as the native (f: a
    Flow) holds it: the pages raw, C6's sprite image but its slots 106-149,
    mdl_1's 6 bytes (the models' cars and parts), hr_odd."""
    h = hashlib.blake2b(digest_size=16)
    for lo, data in sorted(f.ram().items()):
        h.update(data)
    img = ctypes.string_at(c6 + SPR_IMAGE, SPR_SIZE)
    lo, hi = (16 * k for k in PICTURE_SLOTS)
    h.update(img[:lo] + bytes(hi - lo) + img[hi:])
    h.update(f.c.read_ram(f.sym['mdl_1'], 6))
    h.update(f.c.read_ram(f.sym['hr_odd'], 2 * HR_OBJ))
    return h.digest()


class Pilot:
    """A flow driven a handshake at a time (step), its script's records
    (recs: pad, pokes before, none after) and its run (run: REC bytes a
    handshake)."""

    def __init__(self, dsk, sym, route=None, endless=False):
        self.n = Native(dsk, sym)
        self.route, self.endless = route, endless
        self.recs, self.pre, self.held = [], [], 0
        self.run_ = bytearray()
        self.seen = set()
        self.t = 0
        self.entry = False

    def r(self, a):
        return self.n.r(a)

    def poke(self, a, v):
        if self.r(a) != v:
            self.n.w(a, bytes([v]))
            self.pre.append((a, bytes([v])))

    def step(self, drive=False):
        if drive:
            self.drive()
        r = self.r
        self.run_ += bytes([r(STATE), r(STAGE), r(LEVEL), r(FORK)]) + look(self.n.f, self.n.c6)
        if self.entry and r(STATE) != 0x11:
            self.held = 0
        pad = ~self.held & 0xBF | 0x40
        self.n.c.write_ram(self.n.sym['pad'], bytes([pad]))
        self.recs.append((pad, self.pre, []))
        self.pre = []
        self.n.next()
        self.seen.add(r(STATE))

    def drive(self):
        """The autopilot's frame, a handshake (t: its place in the call)."""
        t, r = self.t, self.r
        self.t += 1
        if self.route and r(FORK) == 3:
            level = min(r(LEVEL), len(self.route) - 1)
            self.poke(CHOICE, 0 if self.route[level] == 'L' else 1)
        hs = self.n.c.read_ram(self.n.sym['rs_scroll'] + PAIR, 1)[0]
        d = ((hs + 128) & 255) - 128
        b = B2
        if d > 3:
            b |= RIGHT
        elif d < -3:
            b |= LEFT
        if r(GEAR) == 0 and t % 20 < 5 and r(STATE) != 0x0B:
            b |= B1
        if self.endless:
            self.poke(TIME, 0x60)
        self.held = b

    def call(self, n=30):
        self.t = 0
        for _ in range(n):
            self.step(True)

    def run(self, n):
        for _ in range(n):
            self.step()

    def until(self, states, limit, drive=False):
        self.seen.clear()
        for _ in range(limit):
            if self.r(STATE) in states or drive and self.seen & set(states):
                return
            self.call() if drive else self.step()
        raise SystemExit(f'autopilot.py: state {self.r(STATE):02X} after {limit} handshakes, waiting for '
                         + ' '.join(f'{s:02X}' for s in states))

    def press(self, b, n=6):
        old = self.held
        self.held = old | b
        self.run(n)
        self.held = old
        self.run(n)

    def name_entry(self):
        """The name entry's three letters and END, its buttons only
        while the state is the name entry's (#11)."""
        self.entry = True
        for steps in (2, -1, -1):
            self.held = RIGHT if steps > 0 else LEFT
            self.run(4 * abs(steps) + 1)
            self.held = 0
            self.run(4)
            self.press(B2, 4)
        self.entry = False

    def game(self):
        """A game: the title, the music select's third song, the
        race (to its time up, a second race after the map's on the timeup
        flow; to the goal with the time kept up), the name entry, the demo."""
        self.until((0x03, 0x05), 2000)
        self.run(60)
        self.press(B2)
        self.until((0x07,), 600)
        self.run(30)
        self.held = RIGHT
        self.run(10)
        self.press(RIGHT | B2)
        self.held = 0
        self.until((0x09,), 600)
        self.run(120)
        self.held = B2
        self.until((0x0B,), 1200)
        self.poke(0xDE22, 0x25)             # (a score the table takes: the name entry)
        if not self.endless:
            self.until((0x0C, 0x0D), 60 * 60, True)
            self.until((0x0B,), 60 * 60, True)
        self.until((0x0C, 0x0D, 0x12, 0x13), 60 * 60, True)
        self.held = 0
        self.until((0x11,), 60 * 300)
        self.run(30)
        self.name_entry()
        self.until((0x00, 0x04, 0x05), 60 * 60)
        self.run(120)


def save(recs, out):
    """recs [(pad or None, [(address, bytes)] before, after)] as
    flow_script.py's script (its load's format), no jobs run again."""
    body = bytearray()
    for pad, pre, post in recs:
        body += bytes([pad is not None, pad or 0])
        for ws in (pre, post):
            body.append(len(ws))
            for a, b in ws:
                body += a.to_bytes(2, 'little') + bytes([len(b)]) + b
    line = json.dumps({'handshakes': len(recs), 'reentered': []}, sort_keys=True).encode()
    with open(out, 'wb') as f:
        f.write(line + b'\n' + zlib.compress(bytes(body), 9))


def run_path(script):
    return (script[:-7] if script.endswith('.script') else script) + '.run'


def save_run(run, flow, out):
    line = json.dumps({'handshakes': len(run) // REC, 'flow': flow}, sort_keys=True).encode()
    with open(out, 'wb') as f:
        f.write(line + b'\n' + zlib.compress(bytes(run), 9))


def load_run(path):
    """[(state, v_stage, v_level, v_fork, look)] a handshake."""
    blob = open(path, 'rb').read()
    line, rest = blob.split(b'\n', 1)
    head, data = json.loads(line), zlib.decompress(rest)
    assert len(data) == REC * head['handshakes'], path
    return [(data[i], data[i + 1], data[i + 2], data[i + 3], data[i + 4:i + REC]) for i in range(0, len(data), REC)]


def runs(seq):
    out = []                                # [state, start, length]
    for i, s in enumerate(seq):
        if not out or out[-1][0] != s:
            out.append([s, i, 0])
        out[-1][2] += 1
    return out


def make(dsk, sym, flow, out, *opts):
    t0 = time.time()
    if flow == 'attract':
        p = Pilot(dsk, sym)
        p.run(ATTRACT)
    elif flow in ('timeup', 'goal') or flow.startswith('goal_'):
        route = None if flow == 'timeup' else flow[5:] if flow.startswith('goal_') else GOAL
        if route is not None and (len(route) != 4 or set(route) - set('LR')):
            raise SystemExit(f'autopilot.py: {flow}: a route is four of L and R')
        p = Pilot(dsk, sym, route, endless=route is not None)
        p.game()
        p.step()
    else:
        raise SystemExit(__doc__)
    p.recs[-1] = (None, p.recs[-1][1], p.recs[-1][2])     # (the last: no handshake after it)
    save(p.recs, out)
    save_run(p.run_, flow, run_path(out))
    st = runs(p.run_[0::REC])
    stages = [ls for ls, _, _ in runs([(p.run_[i + 2], p.run_[i + 1]) for i in range(0, len(p.run_), REC)
                                          if p.run_[i] in (0x0A, 0x0B)])]
    print(f'autopilot.py: {flow}: {len(p.recs)} handshakes ({os.path.getsize(out)} bytes of script, '
          f'{sum(len(pre) for _, pre, _ in p.recs)} pokes); the states: '
          + ' '.join(f'{s:02X}x{n}' for s, _, n in st) + '; (fork level, stage) in a race: '
          + ' '.join(f'{a}:{b:X}' for a, b in stages) + f' ({time.time() - t0:.0f} s)', flush=True)


def replay(dsk, sym, script):
    import flow_script
    t0 = time.time()
    want = load_run(run_path(script))
    head, recs = flow_script.load(script)
    if len(recs) != len(want):
        raise SystemExit(f'autopilot.py: {script}: {len(recs)} handshakes, its run {len(want)}')
    mach = flow_script.Machine(dsk, sym, head)
    bad, first = 0, None
    for h in mach.handshakes(recs):
        f = mach.f
        got = (f.c.read_ram(native(STATE), 1)[0], f.c.read_ram(native(STAGE), 1)[0],
               f.c.read_ram(native(LEVEL), 1)[0], f.c.read_ram(native(FORK), 1)[0], look(f, mach.c6))
        if got != want[h]:
            bad += 1
            first = h if first is None else first
    print(f'autopilot.py: {script} replayed: {len(recs)} handshakes, {len(recs) - bad} its run\'s, {bad} different'
          + (f' (the first at {first})' if bad else '') + f' ({time.time() - t0:.0f} s)', flush=True)
    if bad:
        raise SystemExit(1)


def rec_states(path, at=(STATE, STAGE, LEVEL, FORK)):
    """Per handshake the bytes at `at` of a .flow (ref_record.py's: a JSON line, then zlib'd records, a 4-byte frame and
    $C000-$DFFF XOR'ed with the record before), read as it streams."""
    size, offs = 4 + 0x2000, [4 + a - 0xC000 for a in at]
    out, prev, buf = [], [0] * len(at), b''
    with open(path, 'rb') as f:
        head = json.loads(f.readline())
        z, tail = zlib.decompressobj(), b''
        while len(out) < head['handshakes']:
            if not tail:
                tail = f.read(1 << 16)
                if not tail:
                    break
            data = z.decompress(tail, 256 * size)
            tail = z.unconsumed_tail
            buf += data
            k = len(buf) // size
            for i in range(k):
                prev = [p ^ buf[i * size + o] for p, o in zip(prev, offs)]
                out.append(tuple(prev))
            buf = buf[k * size:]
    assert len(out) == head['handshakes'] and not buf, path
    return out


def forks(states):
    out, last = [], None
    for st, stage, _, _ in states:
        if st not in (0x0A, 0x0B):
            continue
        if last is not None and stage != last:
            out.append(f'{last:02X}-{stage:02X}')
        last = stage
    return out


def compare(script, refscript, recflow, *opts):
    import flow_script
    js = next((o[7:] for o in opts if o.startswith('--json=')), None)
    name = os.path.basename(script)[5:-7] if os.path.basename(script).startswith('flow_') else script
    rh, rr = flow_script.load(refscript)
    nh, nr = flow_script.load(script)
    rt = rec_states(recflow)
    nt = [x[:4] for x in load_run(run_path(script))]
    if len(rt) != len(rr) or len(nt) != len(nr):
        raise SystemExit(f'autopilot.py: {name}: the scripts\' handshakes not their runs\' '
                         f'({len(rr)}/{len(rt)}, {len(nr)}/{len(nt)})')
    res = dict(name=name)
    for k, h, recs in (('ref', rh, rr), ('auto', nh, nr)):
        res[k] = dict(handshakes=len(recs), pokes=sum(len(p) for _, p, _ in recs),
                      posts=sum(len(q) for _, _, q in recs), post_handshakes=sum(1 for _, _, q in recs if q),
                      reentered=len(h.get('reentered', [])))
    a, b = runs([t[0] for t in rt]), runs([t[0] for t in nt])
    matched = 0
    while matched < min(len(a), len(b)) and a[matched][0] == b[matched][0]:
        matched += 1
    race = dict(handshakes=0, pads=0, pokes_ref=0, pokes_auto=0, pokes_same=0)
    rows = []
    for i in range(matched):
        (s, r0, rn), (_, n0, nn) = a[i], b[i]
        m = min(rn, nn)
        pads = sum(1 for j in range(m) if n0 + j >= 1 and rr[r0 + j][0] == nr[n0 + j - 1][0])
        pk_r = {(j, ad, bytes(v)) for j in range(rn) for ad, v in rr[r0 + j][1]}
        pk_n = {(j, ad, bytes(v)) for j in range(nn) for ad, v in nr[n0 + j][1]}
        rows.append(dict(state=s, ref=[r0, rn], auto=[n0, nn], pads=pads, pokes=[len(pk_r), len(pk_n), len(pk_r & pk_n)]))
        if s == 0x0B:
            race['handshakes'] += m
            race['pads'] += pads
            race['pokes_ref'] += len(pk_r)
            race['pokes_auto'] += len(pk_n)
            race['pokes_same'] += len(pk_r & pk_n)
    fr, fn = forks(rt), forks(nt)
    res.update(runs_ref=len(a), runs_auto=len(b), runs_matched=matched, rows=rows, race=race, forks_ref=fr,
               forks_auto=fn, last=[rt[-1][0], nt[-1][0]])
    ok = fr == fn and rt[-1][0] == nt[-1][0]
    print(f'autopilot.py: {name}: the reference\'s script {res["ref"]["handshakes"]} handshakes '
          f'({res["ref"]["pokes"]} pokes, {res["ref"]["posts"]} writes after the look at {res["ref"]["post_handshakes"]}, '
          f'{res["ref"]["reentered"]} jobs run again), the autopilot\'s {res["auto"]["handshakes"]} '
          f'({res["auto"]["pokes"]} pokes, {res["auto"]["posts"]}, {res["auto"]["reentered"]}); the states\' runs '
          f'{len(a)} and {len(b)}, {matched} matched; the races (#0B) {race["handshakes"]} handshakes, the pads the same '
          f'at {race["pads"]}, the pokes {race["pokes_ref"]} / {race["pokes_auto"]}, {race["pokes_same"]} the same; '
          f'the forks raced ' + (' '.join(fn) if fr == fn else f'OTHER: the reference {" ".join(fr)}, the autopilot '
                                 f'{" ".join(fn)}') + f'; the last state {rt[-1][0]:02X}'
          + ('' if rt[-1][0] == nt[-1][0] else f', the autopilot\'s {nt[-1][0]:02X}: OTHER'), flush=True)
    for row in rows:
        if row['ref'][1] != row['auto'][1]:
            print(f'  state {row["state"]:02X}: the reference {row["ref"][0]}+{row["ref"][1]}, the autopilot '
                  f'{row["auto"][0]}+{row["auto"][1]}')
    if js:
        json.dump(res, open(js, 'w'), indent=1)
    if not ok:
        raise SystemExit(1)


if __name__ == '__main__':
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == 'make' and len(args) >= 4:
        make(*args)
    elif cmd == 'replay' and len(args) == 3:
        replay(*args)
    elif cmd == 'compare' and len(args) >= 3:
        compare(*args)
    else:
        raise SystemExit(__doc__)
