#!/usr/bin/env python3
"""The balance's bar: the racing bot's timed games (tools/native/course_bot.py
--timed: the game's own clock, difficulty 1) on a build, and a build's
games against a base's.

The games: per seed set K (0-5: six, 288 games) the 16 routes
LLLL-RRRR, each with the random numbers' seeds K, 4660+K and 9029+K at the
green light (K 0: 0, the game's own, 4660 and 9029; course_bot.py
--seed), 48 games a set.  A seed's 16 games share their routes' first
stages (one seed's stage 1 is one lap 16 times), so the seeds, not the
games, are the independent draws: 18 in 288 games.

The lap index: per set each
stage's mean lap (the laps as course_bot.py prints them, to 0.1 s)
against the base's same set's, weighted by the base's laps of the stage,
then over the sets the same way: the base 100, a faster run under it.
Its noise: a seed-block bootstrap (the sets' seeds drawn again with
replacement, each seed's games of both runs together, 2,000 times; a run
against itself, the two drawn apart: two independent samples' noise);
measured on the native: two samples of 288 games apart by about 0.46 on
the index and 15 goals at one sd.  So the bar (the user's): the index within 100 +- 3; inside
+-1.0 (two sd) no change told; the goals within +-30 of the base's (two
sd).  A change of timing alone changes no game natively (the native is
deterministic in its handshakes: a game with the disc's reads timed is the
untimed one to the last lap), so a change meant to touch no game must give
the base's games exactly (--same: every game's every stage, its laps,
sections, bumps, crashes, speeds and times).

  run DSK SYM COURSES OUT [--sets=K-K|K,K..] [-jN]
        the sets' games (default 0-5), N at once (default 8), on the
        native (course_bot.py --native=SYM), each game's JSON (course_bot.py
        --json, with its seed set, seed, CPU seconds and the md5 of the disc
        and the bot, its build) and lines in OUT/sK/ROUTE_sSEED.json and
        .log (a game already there of the same build kept, another made
        again), then all of them in OUT/games.json (a base's file)
  compare BASE RUN [--same] [--bar]
        RUN's games against BASE's (each a games.json or a run's OUT): the
        sets both have whole (48 games), per set its index and goals, in
        all the goals, bumps, crashes, the time left at the goal (median),
        the lap index and its bootstrap sd, per stage its laps' means;
        --same: every game the base's, else exit 1; --bar: the bar judged
        (the index outside 100 +- 3: exit 1)

Usage: bot_games.py run DSK SYM COURSES OUT [--sets=K-K] [-jN] | compare BASE RUN [--same] [--bar]
"""
import glob
import hashlib
import json
import os
import random
import statistics as st
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROUTES = [a + b + c + d for a in 'LR' for b in 'LR' for c in 'LR' for d in 'LR']
SETS = range(6)                         # (288 games)
BAR, NOISE, GOALS = 3.0, 1.0, 30        # (the bar, the index's noise and the goals', two sd: the user's)
DRAWS = 2000


def seeds(k):
    return (0, 4660, 9029) if k == 0 else (k, 4660 + k, 9029 + k)


def parse_sets(text):
    out = []
    for part in text.split(','):
        a, _, b = part.partition('-')
        out += list(range(int(a), int(b or a) + 1))
    return out


def run(dsk, sym, setdir, out, *opts):
    t0 = time.time()
    sets = parse_sets(next((o[7:] for o in opts if o.startswith('--sets=')), '0-5'))
    jobs = int(next((o[2:] for o in opts if o.startswith('-j')), 8))
    dsk, sym, setdir, out = (os.path.abspath(p) for p in (dsk, sym, setdir, out))
    bot = os.path.join(HERE, 'course_bot.py')
    build = hashlib.md5(open(dsk, 'rb').read() + open(bot, 'rb').read()).hexdigest()
    todo = []
    for k in sets:
        os.makedirs(os.path.join(out, f's{k}'), exist_ok=True)
        for s in seeds(k):
            for r in ROUTES:
                js = os.path.join(out, f's{k}', f'{r}_s{s}.json')
                if not os.path.exists(js) or json.load(open(js)).get('build') != build:
                    todo.append((k, r, s, js))
    running, failed = {}, []
    while todo or running:
        while todo and len(running) < jobs:
            k, r, s, js = todo.pop(0)
            argv = [sys.executable, bot, dsk, setdir, r, f'--native={sym}']
            argv += ['--timed', f'--seed={s}', f'--json={js}.tmp']
            log = os.open(js[:-5] + '.log', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
            pid = os.posix_spawn(sys.executable, argv, os.environ,
                                 file_actions=[(os.POSIX_SPAWN_DUP2, log, 1), (os.POSIX_SPAWN_DUP2, log, 2)])
            os.close(log)
            running[pid] = (k, r, s, js)
        pid, status, ru = os.wait4(-1, 0)
        k, r, s, js = running.pop(pid)
        if os.waitstatus_to_exitcode(status) != 0 or not os.path.exists(js + '.tmp'):
            failed.append(f'{r} seed {s}')
            continue
        g = json.load(open(js + '.tmp'))
        g.update(seed_set=k, seed=s, cpu=round(ru.ru_utime + ru.ru_stime, 1), build=build)
        json.dump(g, open(js + '.tmp', 'w'), indent=1)
        os.replace(js + '.tmp', js)
    games = [g for g in load_dir(out) if g['seed_set'] in sets and g.get('build') == build]
    head = dict(machine='native', disc=md5(dsk), build=build, sets=sorted(sets))
    json.dump(dict(head, games=games), open(os.path.join(out, 'games.json'), 'w'), indent=0, sort_keys=True)
    cpu = [g['cpu'] for g in games if g.get('cpu')]
    print(f'bot_games.py: {len(games)} games on the {head["machine"]} ({os.path.basename(dsk)} '
          f'{head["disc"][:8]}), sets {",".join(map(str, sorted(sets)))}: {sum(g["ended"] == "goal" for g in games)} '
          f'goals; {round(st.mean(cpu), 1) if cpu else "-"} s of CPU a game ({time.time() - t0:.0f} s)'
          + (f'; FAILED: {", ".join(failed)}' if failed else ''), flush=True)
    if failed:
        raise SystemExit(1)


def md5(path):
    return hashlib.md5(open(path, 'rb').read()).hexdigest()


def load_dir(out):
    """A run's games (OUT/sK/ROUTE_sSEED.json), their seed set, route and seed by
    their paths where a game has none (course_bot.py --json's own)."""
    games = []
    for p in sorted(glob.glob(os.path.join(out, 's*', '*_s*.json'))):
        g = json.load(open(p))
        route, _, seed = os.path.basename(p)[:-5].partition('_s')
        g.setdefault('seed_set', int(os.path.basename(os.path.dirname(p))[1:]))
        g.setdefault('seed', int(seed))
        assert g['route'] == route, p
        games.append(g)
    return games


def load(path):
    """The games of a games.json or a run's directory."""
    if os.path.isdir(path):
        p = os.path.join(path, 'games.json')
        return json.load(open(p))['games'] if os.path.exists(p) else load_dir(path)
    return json.load(open(path))['games']


def laps(g):
    """[(stage, its lap to 0.1 s)]: course_bot.py's lines'."""
    return [(c['name'], float(f"{c.get('lap', 0):.1f}")) for c in g['stages']]


def index(pairs):
    """The lap index of [(run's games, base's games)]."""
    num = den = 0
    for g, T in pairs:
        tl, gl = {}, {}
        for x in T:
            for s, v in laps(x):
                tl.setdefault(s, []).append(v)
        for x in g:
            for s, v in laps(x):
                gl.setdefault(s, []).append(v)
        for s, v in tl.items():
            if s in gl:
                num += len(v) * st.mean(gl[s]) / st.mean(v)
                den += len(v)
    return 100 * num / den if den else None


def by_set(games):
    out = {}
    for g in games:
        out.setdefault(g['seed_set'], {})[(g['seed'], g['route'])] = g
    return out


def same(a, b):
    strip = lambda g: {k: v for k, v in g.items() if k not in ('cpu', 'build')}  # noqa: E731
    return strip(a) == strip(b)


def compare(base, runp, *opts):
    B, R = by_set(load(base)), by_set(load(runp))
    sets = [k for k in sorted(R) if k in B and len(R[k]) == len(B[k]) == 48 and R[k].keys() == B[k].keys()]
    left = sorted(set(R) | set(B)) if not sets else [k for k in sorted(set(R) | set(B)) if k not in sets]
    if not sets:
        raise SystemExit(f'bot_games.py: {runp} and {base}: no set whole in both')
    pairs = [(list(R[k].values()), list(B[k].values())) for k in sets]
    idx = index(pairs)
    allr = [g for k in sets for g in R[k].values()]
    allb = [g for k in sets for g in B[k].values()]
    goal = lambda gs: sum(g['ended'] == 'goal' for g in gs)  # noqa: E731
    bumps = lambda gs: sum(c['bumps'] for g in gs for c in g['stages'])  # noqa: E731
    crashes = lambda gs: sum(c['crashes'] for g in gs for c in g['stages'])  # noqa: E731
    lefts = lambda gs: [g['stages'][-1].get('left_after') for g in gs if g['ended'] == 'goal' and g['stages']]  # noqa: E731
    same_n = sum(same(R[k][x], B[k][x]) for k in sets for x in R[k])
    # the seed-block bootstrap: each set's seeds, their games of both runs together
    blocks = [([R[k][x] for x in R[k] if x[0] == s], [B[k][x] for x in B[k] if x[0] == s])
              for k in sets for s in seeds(k)]
    rnd, alone = random.Random(38), os.path.abspath(base) == os.path.abspath(runp)
    ids, gls = [], []
    for _ in range(DRAWS):
        pick = [rnd.choice(blocks) for _ in blocks]
        pick2 = [rnd.choice(blocks) for _ in blocks] if alone else pick
        g = [x for gb, _ in pick for x in gb]
        T = [x for _, tb in pick2 for x in tb]
        ids.append(index([(g, T)]))
        gls.append(goal(g) - goal(T))
    sd, gsd = st.stdev(ids), st.stdev(gls)
    ids.sort()
    gls.sort()
    lo, hi = ids[int(0.025 * DRAWS)], ids[int(0.975 * DRAWS)]
    print(f'bot_games.py: {runp} against {base}: sets {",".join(map(str, sets))} ({len(allr)} games)'
          + (f' (left out, not whole in both: {",".join(map(str, left))})' if left else ''))
    for k in sets:
        print(f'  set {k}: lap index {index([(list(R[k].values()), list(B[k].values()))]):.2f}, goals {goal(R[k].values())} '
              f'(the base\'s {goal(B[k].values())})')
    print(f'  goals {goal(allr)} (the base\'s {goal(allb)}, {goal(allr) - goal(allb):+d}; the bootstrap sd {gsd:.1f}), '
          f'bumps {bumps(allr)} ({bumps(allb)}), crashes {crashes(allr)} ({crashes(allb)}), the time left at the goal '
          f'(median) {st.median(lefts(allr)) if lefts(allr) else "-"} s ({st.median(lefts(allb)) if lefts(allb) else "-"} s); '
          f'the games the base\'s, every stage: {same_n} of {len(allr)}')
    tl, gl = {}, {}
    for x in allb:
        for s, v in laps(x):
            tl.setdefault(s, []).append(v)
    for x in allr:
        for s, v in laps(x):
            gl.setdefault(s, []).append(v)
    for s, v in sorted(tl.items(), key=lambda sv: (sv[0][0].isalpha(), sv[0])):
        if s in gl:
            print(f'  {s:3s} the base {len(v):3d} laps, mean {st.mean(v):6.2f} s; the run {len(gl[s]):3d}, '
                  f'{st.mean(gl[s]):6.2f} s; {100 * (st.mean(gl[s]) / st.mean(v) - 1):+.2f}%')
    verdict = ('outside the bar' if abs(idx - 100) > BAR else
               'inside the noise: no change told' if abs(idx - 100) <= NOISE else 'inside the bar')
    gv = 'within' if abs(goal(allr) - goal(allb)) <= GOALS else 'OUTSIDE'
    print(f'bot_games.py: the lap index {idx:.2f} (the bootstrap by seeds: sd {sd:.2f}, 95% {lo:.2f}-{hi:.2f}): '
          f'{verdict} (100 +- {BAR:.1f}; the noise +- {NOISE:.1f}); the goals {goal(allr) - goal(allb):+d}, {gv} the noise '
          f'(+- {GOALS})' + (f'; the same games: {same_n} of {len(allr)}' if '--same' in opts else ''), flush=True)
    if '--same' in opts and same_n != len(allr):
        raise SystemExit(1)
    if '--bar' in opts and abs(idx - 100) > BAR:
        raise SystemExit(1)


if __name__ == '__main__':
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == 'run' and len([a for a in args if not a.startswith('-')]) == 4:
        run(*[a for a in args if not a.startswith('-')], *[a for a in args if a.startswith('-')])
    elif cmd == 'compare' and len([a for a in args if not a.startswith('-')]) == 2:
        compare(*[a for a in args if not a.startswith('-')], *[a for a in args if a.startswith('-')])
    else:
        raise SystemExit(__doc__)
