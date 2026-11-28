#!/usr/bin/env python3
"""The reference: a blessed build of the native, kept in the tree
(tests/reference/<course set>/), run as the tests' second machine: the
native against the build it was blessed from, each given the same case (tools/native/
logic_diff.py and flow_diff.py --ref) or the same flow (flow_script.py
ref).

What a reference holds (ref.json, its manifest, names each file's md5):
  crosscountry.dsk   the disc, as make built it
  core.sym           its symbols (the native's places: a pointer of its own
  sound.sym          is compared by its symbol, not its value), the sound's,
  course_map.json    and the course's map (logic_map.py Map: the stages'
                     lists, the depth tables)
  flow_*.script      the flows' input scripts (flow_script.py: what the
                     native is given at each handshake; the autopilot's,
                     autopilot.py make's; the flows replayed from them on
                     any build)
and the layout the tools take for granted (course.py's PAGES and FLOW_PAGES:
the logic's pages at their native places; flow_test.py's sprite image), which
a tool checks against its own before it runs the reference (Reference).

The manifest pins the texts the build was blessed from (pins: the md5
of each): the frozen texts, every file under tools/native/data/
(frozen.py's; but flow_diff.py's cases and logic_iface.py's tables, the
tests' inputs, TEST_INPUTS), and every file under the set's directory
(its courses, its road and its own texts, wherever the set is: by its
path in it; the files of a subdirectory and a data file not a .txt
pinned too, none there today). check
refuses a build whose texts are not the blessed ones, each named, where
the build itself other is said and no more (a build in progress is not
its reference; the views say what of it matters): a text the screens
alone show (endings.txt, lights.txt) is held so too. An intended change
blessed with the build it makes. And files beside the reference that are not of the build (extra:
their md5s checked as the files' are, but not in the key, so that adding
one leaves the cached results as they are; a bless drops them, a
measurement of the build blessed before): reference.py extra.

Its results are cached in the build's directory by the reference's key
(the md5 of its manifest's files) and the tool's (the md5 of the sources
that make and take a result: a change to one, a cache afresh):
NB/ref_cache/<key>-<tool's>/, a file a routine (logic_diff.py) or a flow
(flow_script.py, flow_diff.py), each a table of 16-byte keys (a case's
inputs) to the reference's result, so that after the first run only the
native runs (Cache).  The tool's key leaves out the emulator (tools/cpcdbg,
tools/cpcemu) and the other modules imported: after a change there, rm -rf
NB/ref_cache (the native is never cached: a result kept from before can
only make a fresh native differ from it, never agree where a fresh run of
both would not).

  bless NB DSK OUT --set=DIR --reason=TEXT [--flows=F ... --scripts=SDIR]
        the build (DSK, its NB: build/native) written as the reference at
        OUT, with its manifest, and each flow's script SDIR's flow_<F>.script
        (make native-bless: the autopilot's, NB/auto); the texts pinned, the
        set's DIR's; what the old reference there was, said
  check REFDIR NB DSK --set=DIR
        the reference against the build: its files the build's own, byte
        for byte, or which are not, said; the texts the pinned ones
        (the set's DIR's), or exit 1 naming each that is not
  pins REFDIR --set=DIR
        check's texts alone, no build needed (native-pins: make runs it
        before native-test's long parts)
  pin REFDIR NB DSK --set=DIR --reason=TEXT
        the texts pinned again, the set's DIR's and the frozen ones, where
        the build is the reference's byte for byte (a text changed that
        changes no file of the build: a comment, a field nothing reads);
        refused where the build is other (bless it); the reason kept
  extra REFDIR NAME SRC
        SRC kept beside the reference as NAME, in its manifest's extra
  show REFDIR
        its manifest

Usage: reference.py bless NB DSK OUT --set=DIR --reason=TEXT [--flows=F ... --scripts=SDIR] | check REFDIR NB DSK --set=DIR |
       pins REFDIR --set=DIR | pin REFDIR NB DSK --set=DIR --reason=TEXT | extra REFDIR NAME SRC | show REFDIR
"""
import hashlib
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from course import PAGES, FLOW_PAGES  # noqa: E402

ROOT = os.path.join(REPO, 'tests', 'reference')
DISC = 'crosscountry.dsk'
SYMS = ('core.sym', 'sound.sym', 'course_map.json')
MANIFEST = 'ref.json'
DATA = os.path.join(HERE, 'data')       # (the frozen texts: frozen.py's)
TEST_INPUTS = ('flow_diff_cases.txt', 'iface.md')   # (in DATA, the tests' inputs: not the build's, not pinned)
SPR_IMAGE = (0x1000, 0xAA0)             # (flow_test.py's: the sprite image in C6, its size)


def md5(path):
    return hashlib.md5(open(path, 'rb').read()).hexdigest()


def layout():
    """What the tools take for granted of a build's layout (a reference
    blessed under another can't be run as it is)."""
    return {'pages': ' '.join(f'{lo:04X}-{hi:04X}@{at:04X}' for lo, hi, at in PAGES + FLOW_PAGES),
            'spr_image': f'C6 {SPR_IMAGE[0]:04X}+{SPR_IMAGE[1]:04X}'}


def default(course_set='cross'):
    return os.path.join(ROOT, course_set)


def files_under(top):
    """Every file under top, by its path from it ('/'), sorted (a
    subdirectory's files too)."""
    out = []
    for d, subs, names in os.walk(top):
        subs.sort()
        out += [os.path.relpath(os.path.join(d, n), top).replace(os.sep, '/') for n in names]
    return sorted(out)


def pins(set_dir):
    """The texts a build is made from, {group: {path: md5}}: 'data' the
    frozen texts (every file under DATA but TEST_INPUTS), 'set' every file
    under the set's directory."""
    if not os.path.isdir(set_dir):
        raise SystemExit(f'reference.py: {set_dir}: no set\'s directory')
    data = [n for n in files_under(DATA) if n not in TEST_INPUTS]
    return {'data': {n: md5(os.path.join(DATA, n)) for n in data},
            'set': {n: md5(os.path.join(set_dir, n)) for n in files_under(set_dir)}}


def option(rest, name, need=None):
    """--name=VALUE's value in rest (None without; refused, need saying
    what it is, when need)."""
    v = next((a[len(name) + 3:] for a in rest if a.startswith(f'--{name}=')), None)
    if need and not v:
        raise SystemExit(f'reference.py: --{name}={need}')
    return v


class Reference:
    """A reference's directory: its files checked against its manifest (their
    md5s) and its layout against the tools'; dsk, sym (its core.sym: its
    directory holds sound.sym and course_map.json, as a build's native/
    does), key (the cache's name), scripts {flow: path}.  Refused (bless
    again): a file the tools read (the disc, the syms, the map) not in the
    manifest, a file it lists missing or not its md5, a file in the
    directory it doesn't list; its
    extra files checked so too, not in the key."""

    def __init__(self, path):
        self.dir = os.path.abspath(path)
        man = os.path.join(self.dir, MANIFEST)
        if not os.path.exists(man):
            raise SystemExit(f'reference.py: no reference at {self.dir} (reference.py bless)')
        self.manifest = json.load(open(man))
        files = self.manifest['files']
        unlisted = [name for name in (DISC,) + SYMS if name not in files]
        if unlisted:
            raise SystemExit(f'reference.py: {self.dir}: its manifest lists no {", ".join(unlisted)}: bless again')
        self.extra = self.manifest.get('extra', {})
        for name, want in list(files.items()) + list(self.extra.items()):
            at = os.path.join(self.dir, name)
            if not os.path.isfile(at):
                raise SystemExit(f'reference.py: {self.dir}/{name}: in its manifest, not there: bless again')
            got = md5(at)
            if got != want:
                raise SystemExit(f'reference.py: {self.dir}/{name}: md5 {got}, its manifest\'s {want}')
        extra = sorted(set(os.listdir(self.dir)) - set(files) - set(self.extra) - {MANIFEST})
        if extra:
            raise SystemExit(f'reference.py: {self.dir}: {", ".join(extra)} not in its manifest: bless again')
        if self.manifest['layout'] != layout():
            raise SystemExit(f'reference.py: {self.dir}: blessed with another layout (its PAGES, FLOW_PAGES or '
                             f'sprite image not the tools\' now): bless again')
        self.dsk = os.path.join(self.dir, DISC)
        self.sym = os.path.join(self.dir, 'core.sym')
        self.key = hashlib.md5(''.join(f'{k}={files[k]};' for k in sorted(files)).encode()).hexdigest()
        self.scripts = {name[5:-7]: os.path.join(self.dir, name) for name in files
                        if name.startswith('flow_') and name.endswith('.script')}

    def __repr__(self):
        at = os.path.relpath(self.dir, REPO)
        at = self.dir if at.startswith('..') else at    # (one outside the tree by its own path)
        return f'the reference {at} ({self.manifest["files"][DISC][:8]}, key {self.key[:8]})'


class Cache:
    """The reference's results, in the build's directory (nb): per name a
    table {16-byte key: bytes}, read at first use, written by save (each
    file whole, a temporary renamed: a run cut short leaves the last
    whole one); tools, the sources (paths) whose md5 names it with the
    reference's key."""

    def __init__(self, nb, ref, tools):
        h = hashlib.md5(b''.join(open(p, 'rb').read() for p in sorted(tools))).hexdigest()
        self.dir = os.path.join(nb, 'ref_cache', f'{ref.key[:16]}-{h[:16]}')
        os.makedirs(self.dir, exist_ok=True)
        self.tables, self.dirty, self.hits, self.misses = {}, set(), 0, 0

    def table(self, name):
        if name not in self.tables:
            t, path = {}, os.path.join(self.dir, name)
            if os.path.exists(path):
                data, at = open(path, 'rb').read(), 0
                while at < len(data):
                    n = int.from_bytes(data[at + 16:at + 20], 'little')
                    t[data[at:at + 16]] = data[at + 20:at + 20 + n]
                    at += 20 + n
            self.tables[name] = t
        return self.tables[name]

    def get(self, name, key):
        v = self.table(name).get(key)
        if v is None:
            self.misses += 1
        else:
            self.hits += 1
        return v

    def put(self, name, key, value):
        self.table(name)[key] = value
        self.dirty.add(name)

    def save(self):
        for name in sorted(self.dirty):
            path = os.path.join(self.dir, name)
            with open(path + '.tmp', 'wb') as out:
                for k, v in self.table(name).items():
                    out.write(k + len(v).to_bytes(4, 'little') + v)
            os.replace(path + '.tmp', path)
        self.dirty = set()


def key(*parts):
    """16 bytes of the parts (bytes as they are, the rest by repr)."""
    h = hashlib.blake2b(digest_size=16)
    for p in parts:
        b = p if isinstance(p, (bytes, bytearray)) else repr(p).encode()
        h.update(len(b).to_bytes(4, 'little') + b)
    return h.digest()


def bless(nb, dsk, out, *rest):
    reason = option(rest, 'reason', 'TEXT (what the new reference is, and why)')
    pinned = pins(option(rest, 'set', 'DIR (the set\'s directory: its texts pinned)'))
    flows = [w for a in rest if a.startswith('--flows=') for w in a[8:].split()]
    sdir = next((a[10:] for a in rest if a.startswith('--scripts=')), None)
    if flows and not sdir:
        raise SystemExit("reference.py bless: --flows= with --scripts=SDIR (the flows' scripts: the autopilot's)")
    for fl in flows:
        if not os.path.exists(os.path.join(sdir, f'flow_{fl}.script')):
            raise SystemExit(f'reference.py bless: no {os.path.join(sdir, f"flow_{fl}.script")}')
    old = None
    if os.path.exists(os.path.join(out, MANIFEST)):
        old = json.load(open(os.path.join(out, MANIFEST)))
    os.makedirs(out, exist_ok=True)
    files = {}
    for src, name in [(dsk, DISC)] + [(os.path.join(nb, s), s) for s in SYMS]:
        shutil.copyfile(src, os.path.join(out, name))
        files[name] = md5(os.path.join(out, name))
    for fl in flows:
        name = f'flow_{fl}.script'
        shutil.copyfile(os.path.join(sdir, name), os.path.join(out, name))
        files[name] = md5(os.path.join(out, name))
    for name in os.listdir(out):            # (an old reference's files no longer its, and its extra)
        if name != MANIFEST and name not in files:
            os.remove(os.path.join(out, name))
    man = {'reason': reason, 'files': files, 'layout': layout(), 'pins': pinned, 'extra': {}}
    with open(os.path.join(out, MANIFEST), 'w') as f:
        json.dump(man, f, indent=1, sort_keys=True)
        f.write('\n')
    print(f'reference.py: blessed {out}: ' + ', '.join(f'{k} {v[:8]}' for k, v in sorted(files.items())))
    print(f'reference.py: the texts pinned: ' + ', '.join(f'{g} {len(v)}' for g, v in sorted(pinned.items())))
    if old:
        for k in sorted(set(old['files']) | set(files)):
            a, b = old['files'].get(k), files.get(k)
            if a != b:
                print(f'  {k}: {a and a[:8]} -> {b and b[:8]}')
        for g in sorted(pinned):
            was = old.get('pins', {}).get(g, {})
            for k in sorted(set(was) | set(pinned[g])):
                a, b = was.get(k), pinned[g].get(k)
                if a != b:
                    print(f'  {g}/{k}: {a and a[:8]} -> {b and b[:8]}')
        for k in sorted(old.get('extra', {})):
            print(f'  extra {k}: dropped (the old reference\'s)')


def unpinned(ref, set_dir):
    """The texts not the reference's pinned ones, [(group/name, what)]."""
    if 'pins' not in ref.manifest:
        raise SystemExit(f'reference.py: {ref}: blessed without its texts pinned: bless again')
    now, bad = pins(set_dir), []
    for g in sorted(set(ref.manifest['pins']) | set(now)):
        want, got = ref.manifest['pins'].get(g, {}), now.get(g, {})
        for k in sorted(set(want) | set(got)):
            if k not in got:
                bad.append((f'{g}/{k}', 'pinned, not there'))
            elif k not in want:
                bad.append((f'{g}/{k}', f'{got[k][:8]}, not pinned'))
            elif got[k] != want[k]:
                bad.append((f'{g}/{k}', f'{got[k][:8]}, pinned {want[k][:8]}'))
    return bad


def other(ref, nb, dsk):
    """The reference's files (but the scripts) the build's own or not,
    [(name, the reference's md5, the build's)]."""
    return [(name, want, md5(dsk if name == DISC else os.path.join(nb, name)))
            for name, want in sorted(ref.manifest['files'].items()) if not name.endswith('.script')]


def check(refdir, nb, dsk, *rest):
    set_dir = option(rest, 'set', 'DIR (the set\'s directory: its texts against the pinned)')
    ref = Reference(refdir)
    texts = unpinned(ref, set_dir)
    bad = []
    for name, want, mine in other(ref, nb, dsk):
        print(f'  {name}: the reference\'s {want[:8]}, the build\'s {mine[:8]}' + ('' if mine == want else '  (other)'))
        bad += [] if mine == want else [name]
    print(f'reference.py: {ref}: ' + ('this build\'s, byte for byte' if not bad else
                                       f'not this build ({", ".join(bad)} other)') +
          f'; {len(ref.scripts)} flows\' scripts ({" ".join(sorted(ref.scripts))})')
    texts_said(ref, texts)


def texts_said(ref, texts):
    """check's and pins' last lines: the texts the reference's, or exit 1
    (their counts each its own)."""
    n = sum(len(v) for v in ref.manifest['pins'].values())
    for name, what in texts:
        print(f'  {name}: {what}')
    if texts:
        other_ = sum(', pinned ' in w for _, w in texts)
        gone = sum(w == 'pinned, not there' for _, w in texts)
        new = sum(w.endswith(', not pinned') for _, w in texts)
        raise SystemExit(f'reference.py: the texts not the reference\'s ({other_} of its {n} pinned other, '
                         f'{gone} pinned not there, {new} there not pinned: '
                         f'{", ".join(k for k, _ in texts)}): put them back, or bless the build they make '
                         f'(reference.py pin where it is this build)')
    print(f'reference.py: the texts the reference\'s, its {n} pinned ('
          + ', '.join(f'{g} {len(v)}' for g, v in sorted(ref.manifest['pins'].items())) + ')')


def pins_check(refdir, *rest):
    """pins: check's texts alone (no build)."""
    set_dir = option(rest, 'set', 'DIR (the set\'s directory: its texts against the pinned)')
    ref = Reference(refdir)
    texts_said(ref, unpinned(ref, set_dir))


def pin(refdir, nb, dsk, *rest):
    set_dir = option(rest, 'set', 'DIR (the set\'s directory: its texts pinned)')
    reason = option(rest, 'reason', 'TEXT (which texts changed, and why the build is the same)')
    ref = Reference(refdir)
    bad = [name for name, want, mine in other(ref, nb, dsk) if mine != want]
    if bad:
        raise SystemExit(f'reference.py pin: {ref}: not this build ({", ".join(bad)} other): bless the build')
    was, now = ref.manifest.get('pins', {}), pins(set_dir)
    for g in sorted(now):
        for k in sorted(set(was.get(g, {})) | set(now[g])):
            a, b = was.get(g, {}).get(k), now[g].get(k)
            if a != b:
                print(f'  {g}/{k}: {a and a[:8]} -> {b and b[:8]}')
    ref.manifest['pins'] = now
    ref.manifest['pinned'] = reason
    with open(os.path.join(ref.dir, MANIFEST), 'w') as f:
        json.dump(ref.manifest, f, indent=1, sort_keys=True)
        f.write('\n')
    print(f'reference.py: {ref}: this build\'s, its texts pinned again')


def keep(refdir, name, src):
    """src kept beside the reference as name, in its manifest's extra (not
    in the key)."""
    ref = Reference(refdir)
    if name == MANIFEST or name in ref.manifest['files'] or os.sep in name:
        raise SystemExit(f'reference.py extra: {name}: a file of the reference\'s own or not a name')
    shutil.copyfile(src, os.path.join(ref.dir, name))
    ref.manifest.setdefault('extra', {})[name] = md5(os.path.join(ref.dir, name))
    with open(os.path.join(ref.dir, MANIFEST), 'w') as f:
        json.dump(ref.manifest, f, indent=1, sort_keys=True)
        f.write('\n')
    print(f'reference.py: {ref}: {name} {ref.manifest["extra"][name][:8]} kept beside it (extra)')


if __name__ == '__main__':
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == 'bless':
        bless(*args)
    elif cmd == 'check':
        check(*args)
    elif cmd == 'pins':
        pins_check(*args)
    elif cmd == 'pin':
        pin(*args)
    elif cmd == 'extra' and len(args) == 3:
        keep(*args)
    elif cmd == 'show':
        print(json.dumps(Reference(args[0]).manifest, indent=1, sort_keys=True))
    else:
        raise SystemExit(__doc__)
