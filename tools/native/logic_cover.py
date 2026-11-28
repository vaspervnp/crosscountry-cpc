#!/usr/bin/env python3
"""What the tests run of the logic in the game: per instruction of the
logic (the generated units: logic_code, the flow's tails and flow_rest;
ours: the files of iface.md's table of ours, as math.asm, and the
routines of course.asm and flow.asm iface.md's routines' table gives as
`ours: Lxxxx`) how often the native ran it in tools/cpcdbg over the flows
the tests replay:
the ten flows (attract, timeup, goal and the other goals': make
native-test's, the lists make's) replayed from the reference's input
scripts (flow_script.py record: the native driven by the script, its
view taken at each handshake, as flow_script.py ref drives it).
Counted from the game's entry on (init,
the first time it starts in RAM): not the boot's (the firmware, BASIC and
AMSDOS run at the addresses of base 0 and the screens' tails in their
ROMs, the loader in RAM).

Each instruction's address: the core assembled again (rasm, in a temporary
directory) with a label before every statement of code of those files,
its image make's byte for byte (else no report).  Its step:
course.asm's and flow.asm's by the routines' table, ours by the table of
ours (tools/native/data/iface.md; the steps' names its steps' table).  Every
ld a,r reads 2 in these runs (both harnesses clear R at its ED's fetch,
two refreshes before the read): the branches on it go one way only, and
show as code never run (logic_diff.py takes R as an input).

  run DIR --flows=F,.. --ref=REFDIR [-jN] [--b=B]
                         the runs (flow_script.py record on REFDIR's
                         flow_F.script), N at a time (8), each with
                         cpcdbg's profile on (DIR/<run>.cnt, its starts by
                         address); make's disc (in B: make's B, build)
  report DIR [out.txt] [--with=F[,F2]] [--b=B]
                         per step: the instructions, those run, those
                         never (by routine, in runs), those run by
                         one run alone; out (default build/native/
                         logic_cover.txt): that and every instruction
                         with its count, runs, file and line; F
                         (logic_diff.py --cover=F, flow_diff.py
                         --cover=F2): which of those never run their
                         cases reach; every count file refused unless
                         counted on B's image (each holds the CRC of the
                         image.bin it ran: save, load)
  one OUT script args    (run's: a test run in this process, profiled)

Usage: logic_cover.py run|report DIR ...
"""
import array
import collections
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import time
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'cpcdbg'))
sys.path.insert(0, HERE)
import logic_iface as iface  # noqa: E402

B = os.path.join(ROOT, 'build')
NB = os.path.join(B, 'native')
DECRUNCH = os.environ.get('DECRUNCH', os.path.expanduser('~/rasm/decrunch'))
RASM = os.environ.get('RASM', 'rasm')
# the logic's generated files (build/native); by hand: src/native's (the
# routines' table's)
UNITS = (('logic_code.asm', 'logic'), ('tails.asm', 'flow'), ('flow_rest.asm', 'flow'))
HAND = iface.MIXED
VIA_TAILS = ('states.asm', 'countdown.asm', 'goal.asm')  # (ours that tails.py places with the flow's
                                            # code, in tails.asm and flow_rest.asm: its
                                            # blocks there by their labels, each line its
                                            # source's)
SRC = os.path.join(ROOT, 'src', 'native')
BANKED = 5 * 0x10000                        # (profile_banked's: &4000-&7FFF by bank)


def image_crc(nb):
    """The CRC of the core's image (make's NB/image.bin) the counts are of."""
    return zlib.crc32(open(os.path.join(nb, 'image.bin'), 'rb').read())


def save(path, starts, nb):
    """A run's counts (its instruction starts by address, profile_banked's
    BANKED words), zlib'ed after the CRC of the image they were counted on
    (NB's: core.sym's directory)."""
    open(path, 'wb').write(zlib.compress(image_crc(nb).to_bytes(4, 'little') + bytes(starts)))


def load(path, nb):
    """save's counts, refused unless of NB's image (an older or another
    build's: run again)."""
    data = zlib.decompress(open(path, 'rb').read())
    if len(data) != 4 + BANKED * 4 or int.from_bytes(data[:4], 'little') != image_crc(nb):
        raise SystemExit(f'logic_cover.py: {path}: counts of another image than {nb}/image.bin\'s '
                         f'(make\'s since: run again)')
    return array.array('I', data[4:])


def build(opts):
    """The build directory (--b=DIR: make's B; build)."""
    return next((o[4:] for o in opts if o.startswith('--b=')), B)


def listed(opts, name):
    """--name=a,b,..: [a, b, ..] (make's lists)."""
    got = next((o.split('=', 1)[1] for o in opts if o.startswith(f'--{name}=')), None)
    if got is None:
        raise SystemExit(f'logic_cover.py: --{name}= missing (make native-logic-cover gives make\'s)')
    return got.replace(',', ' ').split()


def runs(b, flows, refdir, d):
    nb = os.path.join(b, 'native')
    dsk, sym = os.path.join(b, 'crosscountry.dsk'), os.path.join(nb, 'core.sym')
    return [(f'flow_{f}', 'flow_script.py', 'record', dsk, sym, os.path.join(refdir, f'flow_{f}.script'),
             os.path.join(d, f'flow_{f}.dig')) for f in flows]


def entry(sym_path):
    """The game's entry (core.sym's init)."""
    for line in open(sym_path):
        w = line.split()
        if len(w) > 1 and w[0].lower() == 'init':
            return int(w[1][1:], 16)
    raise SystemExit(f'logic_cover.py: no init in {sym_path}')


class Instr:
    __slots__ = ('addr', 'file', 'line', 'text', 'role', 'step', 'ours', 'count', 'runs', 'k', 'nth')

    def __init__(self, addr, file, line, text, role, step, ours):
        self.addr, self.file, self.line, self.text, self.role, self.step = addr, file, line, text, role, step
        self.ours, self.count = ours, 0


def instructions(nb=NB):
    """Every instruction of the logic in the game (the units', ours:
    Instr.ours): [Instr], its address make's (the core assembled
    again with a label before each)."""
    nb = os.path.abspath(nb)
    table = iface.routines()
    mine = iface.ours()
    tmp = tempfile.mkdtemp(prefix='logic_cover_')
    try:
        for f in os.listdir(SRC):
            if f.endswith('.asm'):
                shutil.copy(os.path.join(SRC, f), tmp)
        meta = {}                           # label -> (file, line, text, role, step, ours)
        via = {}                            # (VIA_TAILS' labels: -> their file, line)
        for f in sorted(mine):
            if f in VIA_TAILS:
                for n, label, rest, lkind in iface.statements(os.path.join(SRC, f)):
                    if label and lkind != 'equ':
                        via[label.lower()] = (f, n)
        units = (list(UNITS) + [(h, 'hand') for h in HAND]
                 + [(f, 'ours') for f in sorted(mine) if f not in VIA_TAILS])
        repeated = set()                    # (labels in a repeat: one a time, by its counter)
        conditional = set()                 # (labels in an if's branch: the one not assembled none)
        for k, (f, unit) in enumerate(units):
            src = os.path.join(SRC if unit in ('hand', 'ours') else nb, f)
            per_line, region, origin = collections.defaultdict(list), None, None
            raw = open(src, errors='replace').read().split('\n')
            counters, changed = [], {}      # (the repeats' counters, open; the lines given one)
            depth = 0                       # (the ifs open: traffic.asm's TC_BY_SPEED)
            for n, label, rest, lkind in iface.statements(src):
                if re.match(r'(if|ifdef|ifndef|ifnot)\b', rest, re.I):
                    depth += 1
                elif re.match(r'endif\b', rest, re.I):
                    depth -= 1
                m = re.match(r'repeat\s+([^,]+?)\s*(?:,\s*(\w+).*)?$', rest, re.I)
                if m:
                    counters.append(m.group(2) or f'CVR{k}_{n}')
                    if not m.group(2):
                        changed[n] = f'\trepeat {m.group(1)},{counters[-1]}'
                elif re.match(r'(rend|endrepeat)\b', rest, re.I):
                    counters.pop()
                if label and lkind != 'equ':
                    origin = None
                    if unit == 'hand':
                        r = iface.classify(f, label, table)
                        region = (table[f][r][0], table[f][r][1]) if r else None
                    elif unit == 'ours':
                        region = ('ours: ' + label, mine[f])
                    elif re.match(r'tail_\d+$', label):     # (a tail's start: tails.py's; a jump
                        region = None                       # alone there, dead, none of the logic's)
                    elif label.lower() in via:  # (a block of ours in the tails: its source's lines)
                        origin = via[label.lower()] + (n,)
                        region = ('ours: ' + label, mine[origin[0]])
                cv = None
                if iface.is_code(rest) and region and region[0] != 'ours':
                    cv = f'CV{k}_{n}_{len(per_line[n])}'
                    ours = region[0].startswith('ours:')
                    glue = '(on, in the next tail)' in raw[n - 1]    # (tails.py's jump on: its own line)
                    at = (origin[0], origin[1] + n - origin[2]) if origin and not glue else (f, n)
                    meta[cv.lower()] = (*at, rest.strip(), region[0][6:] if ours else region[0], region[1], ours)
                    if depth:
                        conditional.add(cv.lower())
                    if counters:
                        repeated.add(cv.lower())
                        cv += ''.join(f'_{{{c}}}' for c in counters)
                per_line[n].append((label, rest, cv))
            text = []
            for n, line in enumerate(open(src, errors='replace').read().split('\n'), 1):
                st = per_line.get(n, [])
                if n in changed:
                    text.append(changed[n])
                elif not any(cv for _, _, cv in st):
                    text.append(line)
                elif len(st) == 1:
                    text += [st[0][2] + ':', line]
                else:                       # (statements apart: a label each)
                    text += [st[0][0] + ':'] if st[0][0] else []
                    for _, rest, cv in st:
                        text += ([cv + ':'] if cv else []) + ['\t' + rest]
            open(os.path.join(tmp, f), 'w').write('\n'.join(text))
        cpc = os.path.join(os.path.dirname(nb), 'cpc')
        r = subprocess.run([RASM, 'core.asm', '-I', tmp, '-I', cpc, '-I', nb, '-I', DECRUNCH,
                            '-ob', 'image.bin', '-os', 'core.sym', '-s'], cwd=tmp, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'logic_cover.py: the core with its labels did not assemble:\n{r.stdout[-2000:]}')
        if open(os.path.join(tmp, 'image.bin'), 'rb').read() != open(os.path.join(nb, 'image.bin'), 'rb').read():
            raise SystemExit('logic_cover.py: the core with its labels is not make\'s (make first)')
        addr = collections.defaultdict(list)
        for line in open(os.path.join(tmp, 'core.sym')):
            w = line.split()
            if len(w) >= 2:
                name = w[0].lower()
                while name not in meta and re.search(r'_\d+$', name):     # (a repeat's: its counters)
                    name = re.sub(r'_\d+$', '', name)
                    if name in repeated:
                        break
                if name in meta:
                    addr[name].append(int(w[1][1:], 16))
    finally:
        shutil.rmtree(tmp)
    for cv in conditional - set(addr):     # (an if's branch not assembled: no instruction)
        del meta[cv]
    missing = set(meta) - set(addr)
    if missing:
        raise SystemExit(f'logic_cover.py: {len(missing)} labels not assembled (e.g. {sorted(missing)[:3]})')
    return sorted((Instr(a, *meta[cv]) for cv in meta for a in addr[cv]), key=lambda i: (i.addr, i.file, i.line))


def one(out, script, *args):
    """A test run here (args: its own, core.sym among them), cpcdbg's profile on
    from the game's entry on; its instruction starts by address
    (profile_banked's) to out, zlib'ed."""
    import cpcdbg
    made = []
    init = cpcdbg.CPC.__init__
    sym = next(a for a in args if a.endswith('.sym'))  # (core.sym: its init, its directory NB)
    start = entry(sym)

    def profiled(self, *a, **kw):
        init(self, *a, **kw)
        self.profile_banked(start)
        made.append(self)
    cpcdbg.CPC.__init__ = profiled
    sys.argv = [script] + list(args)
    code = 0
    try:
        runpy.run_path(os.path.join(HERE, script), run_name='__main__')
    except SystemExit as e:
        code = e.code
    starts = array.array('I', bytes(BANKED * 4))
    for c in made:
        got = array.array('I', bytes(c._ps))
        for i in range(BANKED):
            if got[i]:
                starts[i] += got[i]
    save(out, starts.tobytes(), os.path.dirname(os.path.abspath(sym)))
    if code not in (0, None):
        print(f'{script}: exit {code}')
        raise SystemExit(1)


def run(d, *opts):
    jobs = next((int(o[2:]) for o in opts if o.startswith('-j')), 8)
    os.makedirs(d, exist_ok=True)
    refdir = next((o[6:] for o in opts if o.startswith('--ref=')), None)
    if not refdir:
        raise SystemExit("logic_cover.py run: --ref=REFDIR missing (the reference: its flows' scripts)")
    todo = runs(build(opts), listed(opts, 'flows'), refdir, d)
    n = len(todo)
    live, failed = [], []
    t0 = time.time()
    while todo or live:
        while todo and len(live) < jobs:
            name, *cmd = todo.pop(0)
            log = open(os.path.join(d, name + '.log'), 'w')
            p = subprocess.Popen([sys.executable, os.path.abspath(__file__), 'one',
                                  os.path.join(d, name + '.cnt')] + cmd, stdout=log, stderr=subprocess.STDOUT)
            live.append((name, p, time.time()))
        for x in list(live):
            name, p, t = x
            if p.poll() is not None:
                live.remove(x)
                print(f'{name}: {"ok" if p.returncode == 0 else "FAILED"} ({time.time() - t:.0f} s)')
                if p.returncode:
                    failed.append(name)
        time.sleep(0.5)
    print(f'{n} runs in {time.time() - t0:.0f} s' + (f', failed: {" ".join(failed)}' if failed else ''))
    if failed:
        raise SystemExit(1)


def counts(d, nb):
    """{run: its starts} of DIR's runs (its .cnt files), each of NB's image."""
    out = {}
    for f in sorted(os.listdir(d)):
        if f.endswith('.cnt'):
            out[f[:-4]] = load(os.path.join(d, f), nb)
    return out


def groups(ins):
    """The runs of instructions never run, each in one routine (and
    file): [[first, last, n]]."""
    out, cur = [], None
    for i in ins:
        if i.count:
            cur = None
        elif cur and cur[1].role == i.role and cur[1].file == i.file and cur[1].k + 1 == i.k:
            cur[1:] = [i, cur[2] + 1]
        else:
            cur = [i, i, 1]
            out.append(cur)
    return out


def report(d, *rest):
    out_path = next((a for a in rest if not a.startswith('--')), None)
    extra = next((a[7:] for a in rest if a.startswith('--with=')), None)
    nb = os.path.join(build(rest), 'native')
    ins = instructions(nb)
    got = counts(d, nb)
    if not got:
        raise SystemExit(f'logic_cover.py: no runs in {d} (logic_cover.py run {d})')
    nth = collections.Counter()
    for k, i in enumerate(ins):
        i.count = sum(c[i.addr] for c in got.values())
        i.runs = sum(1 for c in got.values() if c[i.addr])
        i.k, i.nth = k, nth[i.file, i.role]
        nth[i.file, i.role] += 1
    diff = None
    for f in extra.split(',') if extra else ():
        got_f = load(f, nb)
        diff = got_f if diff is None else array.array('I', (x + y for x, y in zip(diff, got_f)))
    names = {c[0]: c[1] for c in iface.doc_tables()[iface.T_STEPS]}
    # (a step's parts by their letters: 1.10a, 1.10b, ...)
    order = sorted(names, key=lambda s: tuple((int(n), x) for n, x in re.findall(r'(\d+)([a-z]?)', s))) + [None]
    by = collections.defaultdict(list)
    for i in ins:
        by[i.step].append(i)
    lines = [f'The logic in the game, its generated units and the files of ours, run by the tests from the game\'s entry on '
             f'(tools/native/logic_cover.py; {len(got)} runs: ' + ' '.join(sorted(got)) + ')', '',
             f'{"step":6} {"units":>7} {"run":>6} {"never":>6} {"ours":>6} {"run":>6} {"never":>6} '
             f'{"by one":>7}   what']

    def row(s, ii):
        units, mine = [i for i in ii if not i.ours], [i for i in ii if i.ours]
        return (f'{s or "?":6} {len(units):7} {sum(1 for i in units if i.count):6} '
                f'{sum(1 for i in units if not i.count):6} {len(mine):6} {sum(1 for i in mine if i.count):6} '
                f'{sum(1 for i in mine if not i.count):6} {sum(1 for i in ii if i.runs == 1):7}')
    for s in order:
        if by.get(s):
            lines.append(row(s, by[s]) + f'   {names.get(s, "(no step: iface.md)")}')
    r = sum(1 for i in ins if i.count)
    lines += [row('all', ins) + f'   ({100 * r / len(ins):.1f}% run; by one: run by one run alone)', '']
    rsites = [i for i in ins if re.match(r'ld\s+a,r\b', i.text)]
    lines += [f'ld a,r: {len(rsites)} places, each read as 2 in every run (both harnesses clear R at its fetch): '
              + ', '.join(f'{i.role} &{i.addr:04X} ({i.count})' for i in rsites), '',
              'Never run, by step (routine, or ours, +k: its k-th instruction there; file:lines; how many; '
              'the first):']
    for s in order:
        gs = groups(by.get(s, []))
        if gs:
            lines.append(f'  {s or "?"} {names.get(s, "")}:')
            for a, b, n in gs:
                x = ''
                if diff:
                    m = sum(1 for i in ins[a.k:b.k + 1] if diff[i.addr])
                    x = f'  (logic_diff.py, flow_diff.py: {m} run)' if m else ''
                lines.append(f'    {a.role}+{a.nth}: {a.file}:{a.line}-{b.line}, {n}: {a.text}{x}')
    if diff:
        never = [i for i in ins if not i.count]
        lines += ['', f'logic_diff.py\'s and flow_diff.py\'s cases ({extra}): '
                  f'{sum(1 for i in ins if diff[i.addr])} instructions run, '
                  f'{sum(1 for i in never if diff[i.addr])} of the {len(never)} the tests never run']
    head = len(lines)
    lines += ['', 'Every instruction: address, count, runs, step, routine (ours: its label, *), file:line, text']
    lines += [f'&{i.addr:04X} {i.count:10} {i.runs:2} {i.step or "?":5} {i.role + "*" * i.ours:12} '
              f'{i.file}:{i.line}  {i.text}' for i in ins]
    out_path = out_path or os.path.join(nb, 'logic_cover.txt')
    open(out_path, 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines[:head]))
    print(f'(every instruction with its count: {out_path})')


def main(mode=None, *rest):
    if mode == 'run' and rest:
        run(*rest)
    elif mode == 'report' and rest:
        report(*rest)
    elif mode == 'one' and len(rest) >= 2:
        one(*rest)
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main(*sys.argv[1:])
