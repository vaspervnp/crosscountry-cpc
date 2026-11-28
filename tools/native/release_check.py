#!/usr/bin/env python3
"""The release's check (make native-test's; no build needed, ~1 s): every
file that ships, its path and its bytes (text or not: the art's files,
the reference's disc and symbols too), against the names that must not be
in the release:

  - the original arcade game's title (its plural too), its maker's name
    and the console its port ran on, by its short name, its full one or
    its first name, and its handheld sibling (as a word or inside a
    name: FOO_X, x_foo, foo.bin, FooCPC, the development repository's own
    name too; the console's short name also as a lower-case name's start
    before the joins a name of its has, fooemu, foorom: not any longer
    word's start);
  - the original's four song titles and our own two old ones (as titles,
    in capitals or as names: not the same words in lower-case text);
  - the private documents, in any case: the development plan, the
    logic's notes, the research and calls of a step, its reviews;
  - the private store's paths (a D/ path to a step's, a review's or a
    phase's files, or any D/ path into a directory, and the store
    directory's name: not a register pair's two letters with a slash).

The patterns are built from pieces (PIECES), so that this file does not
hold them itself and is checked like any other.

What ships: the tree's files as git lists them (tracked, or new and not
ignored: what an export of the working tree carries), or, outside a git
checkout, every file but .gitignore's (build/, __pycache__/). Only the
files of OUT_OF_RELEASE are not checked: they stay in the development
repository and are not exported (each with its reason; tools/release.py
exports the tracked files but them). A listed file that is not there is
no error: the release's tree has none of them. --export: ROOT is an
export (tools/release.py's), and each listed file in it a finding.

--self-test: each pattern against a made-up file that has it (each must
fail, and the same file at an out-of-release path must pass), and a
mutant of the tree's README.md (a line with the maker's name added) that
must fail. Run before the check itself by native-test.

Exit 0 when clean; else each finding (file:line: what) and exit 1.

Usage: release_check.py [--self-test] [--export] [ROOT]   (ROOT: the
       tree, default this file's ../..)
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))

# Not exported (the development repository keeps them), so not checked
OUT_OF_RELEASE = {
    'docs/cpc-native-' + 'plan.md': 'the development plan: the history and the plans, private',
    'tools/native/' + 'LOGIC' + '.md': 'the logic\'s notes: its history and research, private (its tables ship '
                             'as tools/native/data/iface.md)',
    'tools/native/course_preview.py': 'a diagnostic no target runs (a course\'s video)',
    'tools/native/n0_disc.py': 'a diagnostic no target runs (the first disc test\'s block)',
    'tools/native/race_profile.py': 'a diagnostic no target runs (a race\'s profile)',
    'tools/native/sound_wav.py': 'a diagnostic no target runs (a sound command as a WAV)',
}

# The patterns' pieces, joined at run time (this file holds none whole)
PIECES = {
    'maker': ('se', 'ga'),
    'title': ('out', '[ _-]?', 'run', 's?'),
    'console': ('s', 'ms'),
    'console names': ('mas', 'ter[ _-]?sys', 'tem|game[ _-]?', 'gear|mark[ _-]?', 'iii'),
    'console joins': ('emu|rom|ram|vdp',),
    'docs': ('native-', 'plan|', 'logic', r'\.md|', 'research', r'\.md|', 'calls',
             r'\.md|', 'review', r'3_|\breview\d'),
    'store': ('logic-', 'durable|', r'(?<![\w./~-])', 'D/', r'(?:step|review|phase)|(?<![\w./~-])', 'D/',
              r'[a-z][\w.-]*/'),
}
# the song titles, the original's and our own old ones (two words each, in pieces)
TITLES = ((('spl', 'ash'), ('wa', 've')), (('mag', 'ical'), ('sou', 'nd')), (('pass', 'ing'), ('bre', 'eze')),
          (('la', 'st'), ('wa', 've')), (('coun', 'try'), ('wa', 've')), (('mag', 'ic'), ('mi', 'les')))


def titles_pattern():
    """Each title as a title (Foo Bar), in capitals (FOO BAR) or as a name (foo_bar, foobar, FooBar):
    case-sensitive, so that the same words in ordinary lower-case text are not one."""
    forms = []
    for a, b in TITLES:
        a, b = ''.join(a), ''.join(b)
        forms += [a.capitalize() + '[ _-]?' + b.capitalize(), a.upper() + '[ _-]?' + b.upper(), a + '[_-]?' + b]
    return r'(?<![A-Za-z])(?:{})(?![a-z])'.format('|'.join(forms))


# a word, or inside a name: not inside a longer word of letters before it (a digit, _ . / - is no letter);
# after it no lower-case letter (case-sensitive: so a CamelCase join, FooBar, ends a word)
WORDLIKE = r'(?<![A-Za-z])(?:{})(?-i:(?![a-z]))'
PATTERNS = [
    ('the original\'s maker', re.compile(WORDLIKE.format(''.join(PIECES['maker'])).encode(), re.I)),
    ('the original\'s title', re.compile(WORDLIKE.format(''.join(PIECES['title'])).encode(), re.I)),
    # the console: its short name as a word or inside a name, or as a lower-case name's start before one of
    # the joins a name of its would have (x_emu, xemu, xrom), so not as any longer word's start (xg, Xc); its
    # other names as words or inside names (so not inside a longer word, as the self-test's clean lines)
    ('the original\'s console', re.compile(
        (WORDLIKE.format(''.join(PIECES['console'])) + '|' +
         r'(?<![A-Za-z]){}(?={})'.format(''.join(PIECES['console']), ''.join(PIECES['console joins'])) + '|' +
         WORDLIKE.format(''.join(PIECES['console names']))).encode(), re.I)),
    ('the songs\' old titles', re.compile(titles_pattern().encode())),
    ('a private document', re.compile(''.join(PIECES['docs']).encode(), re.I)),
    ('the private store', re.compile(''.join(PIECES['store']).encode())),
]
IGNORED_DIRS = {'.git', 'build', '__pycache__'}


def shipped(root):
    """The files an export of ROOT carries (paths relative, with /)."""
    if os.path.exists(os.path.join(root, '.git')):
        r = subprocess.run(['git', '-C', root, 'ls-files', '-z', '--cached', '--others', '--exclude-standard'],
                           capture_output=True, check=True)
        return sorted(set(p.decode() for p in r.stdout.split(b'\0') if p))
    out = []
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in IGNORED_DIRS)
        for f in files:
            if f.endswith(':Zone.Identifier') or f == 'libcpcdbg.so':
                continue
            out.append(os.path.relpath(os.path.join(d, f), root).replace(os.sep, '/'))
    return sorted(out)


def findings(files, export=False):
    """files: {path: bytes}. The findings, (path, line, what), the out-of-release files not read (in an
    export, export=True, each of them there a finding)."""
    out = []
    for path in sorted(files):
        if path in OUT_OF_RELEASE:
            if export:
                out.append((path, 0, f'not to be exported ({OUT_OF_RELEASE[path]})'))
            continue
        for what, rx in PATTERNS:
            if rx.search(path.encode()):
                out.append((path, 0, f'{what} in the file\'s name'))
        data = files[path]
        for what, rx in PATTERNS:
            for m in rx.finditer(data):
                out.append((path, data.count(b'\n', 0, m.start()) + 1,
                            f'{what}: {m.group().decode("latin-1")!r}'))
    return out


def read_tree(root, paths=None):
    """{path: bytes} of ROOT's shipped files (or of PATHS, ROOT-relative)."""
    files = {}
    for p in (shipped(root) if paths is None else paths):
        full = os.path.join(root, p)
        if os.path.isfile(full):
            with open(full, 'rb') as f:
                files[p] = f.read()
    return files


def self_test(root):
    bad = 0
    samples = {
        'the original\'s maker': ['a line by ' + 'SE' + 'GA here', 'ld hl,' + 'se' + 'ga_table',
                                  'Se' + 'gaCPC'],
        'the original\'s title': ['an ' + 'Out' + ' Run' + ' clone', 'OUT' + 'RUN' + '.BIN',
                                  'repos/' + 'Out' + 'run' + 'Out' + 'run' + 'CPC', 'Out' + 'Run' + 'CPC',
                                  'two ' + 'Out' + ' Runs'],
        'the original\'s console': ['the ' + 'S' + 'MS' + '\'s RAM', 'v_' + 's' + 'ms' + '_frame',
                                    'S' + 'MS' + 'Rom/x.bin', 's' + 'ms' + 'emu.py', 'the ' + 'Master' + ' System',
                                    'a ' + 'Game' + ' Gear' + ' port', 'the ' + 'Mark' + ' III',
                                    'S' + 'MS' + 'EMU'],
        'the songs\' old titles': ['song 1: ' + 'Passing' + ' Breeze', 'COUN' + 'TRY' + ' WAVE',
                                   'Mag' + 'ic' + ' Miles', 'mag' + 'ic' + '_miles.song'],
        'a private document': ['see ' + 'LOGIC' + '.md', 'docs/cpc-native-' + 'plan' + '.md',
                               'see ' + 'logic' + '.md', 'D: ' + 'Research' + '.md'],
        'the private store': ['(' + 'D/' + 'step3_10/x.txt)', 'logic-' + 'durable' + '/cartoon',
                              'D/' + 'hiscores/x.md'],
    }
    for what, lines in samples.items():
        for line in lines:
            f = findings({'tools/native/x.py': (line + '\n').encode()})
            if not any(w.startswith(what) for _, _, w in f):
                print(f'release_check.py --self-test: {line!r}: not found as {what}')
                bad += 1
            if findings({next(iter(OUT_OF_RELEASE)): (line + '\n').encode()}):
                print(f'release_check.py --self-test: {line!r} in an out-of-release file: found')
                bad += 1
    name = 'art/' + 's' + 'ms' + '_car.png'
    if not findings({name: b''}):
        print(f'release_check.py --self-test: a file named {name}: not found')
        bad += 1
    if not findings({next(iter(OUT_OF_RELEASE)): b''}, export=True):
        print('release_check.py --self-test: an out-of-release file in an export: not found')
        bad += 1
    # (the clean lines from pieces too: they hold the names' letters, so this file holds none whole)
    cleans = ('ld a,(ix+d) ; DD/FD prefixed', 'the seg' + 'ment\'s own', 'smooth bends, sums', 'outer runs',
              'ld (hl),e ; (' + 'D/' + 'E) the pair', 'the la' + 'st wa' + 've of traffic', 'a mag' + 'ic mile',
              'is' + 'ms, pris' + 'ms', 's' + 'msg', 'S' + 'msc', 'the game ' + 'gear' + 'box',
              'Mark ' + 'III' + 'rd', 'out' + 'running')
    for clean in cleans:
        if findings({'src/native/x.asm': clean.encode()}):
            print(f'release_check.py --self-test: {clean!r}: found (a false finding)')
            bad += 1
    files = read_tree(root)
    readme = files.get('README.md')
    if readme is None:
        print('release_check.py --self-test: no README.md to make the mutant of')
        bad += 1
    else:
        mutant = dict(files, **{'README.md': readme + b'\nThanks to ' + b'Se' + b'ga.\n'})
        got = [x for x in findings(mutant) if x[0] == 'README.md']
        if not got:
            print('release_check.py --self-test: the README.md mutant: not found')
            bad += 1
        else:
            print(f'release_check.py --self-test: the README.md mutant caught: README.md:{got[0][1]}: {got[0][2]}')
    if bad:
        sys.exit(1)
    print(f'release_check.py --self-test: {sum(map(len, samples.values()))} samples, a name, an exported file, '
          f'{len(cleans)} clean lines and the mutant: as they should be')


def main(args):
    test = '--self-test' in args
    export = '--export' in args
    args = [a for a in args if a not in ('--self-test', '--export')]
    root = os.path.abspath(args[0]) if args else ROOT
    if test:
        self_test(root)
        return
    files = read_tree(root)
    out = findings(files, export)
    for path, line, what in out:
        print(f'{path}:{line}: {what}')
    if out:
        print(f'release_check.py: {len(out)} findings in {len({p for p, _, _ in out})} files', file=sys.stderr)
        sys.exit(1)
    kept = sorted(p for p in files if p in OUT_OF_RELEASE)
    print(f'release_check.py: {len(files) - len(kept)} files clean; not exported, not checked: '
          f'{", ".join(kept) or "none"}')


if __name__ == '__main__':
    main(sys.argv[1:])
