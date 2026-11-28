#!/usr/bin/env python3
"""The release: its manifest and its export.

The manifest is a commit's tracked files but the out-of-release ones
(tools/native/release_check.py's OUT_OF_RELEASE, each with its reason: the
development plan, the logic's notes and four diagnostics no target runs).
Every file of the manifest is checked by release_check.py's patterns.

  manifest [COMMIT]   the manifest, a path a line (COMMIT: HEAD), checked
  export COMMIT OUT   the manifest of COMMIT checked, then exported: git
                      archive of COMMIT's manifest, unpacked into OUT (a
                      directory not there or empty), checked again there as
                      an export (release_check.py --export: an out-of-release
                      file there a finding), and beside OUT (OUT.files.txt,
                      OUT.md5sums.txt) the file list and each file's md5
                      (md5sum's format: md5sum -c OUT.md5sums.txt in OUT)

The commit is the repository's this file is in (or REPO=dir's). Exit 0
when the manifest is clean and, for export, the export is the manifest
byte for byte; else what is wrong, and exit 1.

Usage: release.py manifest [COMMIT]
       release.py export COMMIT OUT
"""
import hashlib
import io
import os
import subprocess
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'native'))
import release_check  # noqa: E402

REPO = os.environ.get('REPO', os.path.normpath(os.path.join(HERE, '..')))


def git(*args):
    return subprocess.run(['git', '-C', REPO] + list(args), capture_output=True, check=True).stdout


def manifest(commit):
    """COMMIT's tracked files but the out-of-release ones, and every out-of-release file it has."""
    tracked = [p.decode() for p in git('ls-tree', '-r', '-z', '--name-only', commit).split(b'\0') if p]
    out = sorted(p for p in tracked if p not in release_check.OUT_OF_RELEASE)
    return out, sorted(p for p in tracked if p in release_check.OUT_OF_RELEASE)


def contents(commit, paths):
    """{path: bytes} of COMMIT's PATHS, by git archive (as the export takes them)."""
    tar = git('archive', '--format=tar', commit, '--', *paths)
    files = {}
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        for m in t.getmembers():
            if m.isfile():
                files[m.name] = t.extractfile(m).read()
    return tar, files


def check(files, what, export=False):
    bad = release_check.findings(files, export)
    for path, line, w in bad:
        print(f'{path}:{line}: {w}')
    if bad:
        raise SystemExit(f'release.py: {what}: {len(bad)} findings')


def main(args):
    if args[:1] == ['manifest'] and len(args) <= 2:
        commit = args[1] if len(args) > 1 else 'HEAD'
        paths, kept = manifest(commit)
        check(contents(commit, paths)[1], f'{commit}\'s manifest')
        sys.stdout.write(''.join(p + '\n' for p in paths))
        print(f'release.py: {len(paths)} files, clean; not exported: {", ".join(kept) or "none"}', file=sys.stderr)
        return
    if args[:1] != ['export'] or len(args) != 3:
        raise SystemExit(__doc__.split('Usage: ')[1])
    commit, out = args[1], os.path.abspath(args[2])
    if os.path.exists(out) and (not os.path.isdir(out) or os.listdir(out)):
        raise SystemExit(f'release.py: {out}: not an empty directory')
    sha = git('rev-parse', '--verify', commit + '^{commit}').decode().strip()
    paths, kept = manifest(sha)
    tar, files = contents(sha, paths)
    if sorted(files) != paths:
        raise SystemExit('release.py: git archive\'s files are not the manifest\'s')
    check(files, f'{commit}\'s manifest')
    os.makedirs(out, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(out, filter='data')
    got = release_check.read_tree(out, [os.path.relpath(os.path.join(d, f), out).replace(os.sep, '/')
                                        for d, _, fs in os.walk(out) for f in fs])
    if got != files:
        raise SystemExit(f'release.py: {out}: not the manifest byte for byte')
    check(got, f'the export {out}', export=True)
    with open(out + '.files.txt', 'w') as f:
        f.write(''.join(p + '\n' for p in paths))
    with open(out + '.md5sums.txt', 'w') as f:
        f.write(''.join(f'{hashlib.md5(files[p]).hexdigest()}  {p}\n' for p in paths))
    print(f'release.py: {sha} exported into {out}: {len(paths)} files, clean (not exported: '
          f'{", ".join(kept) or "none"}); {out}.files.txt, {out}.md5sums.txt')


if __name__ == '__main__':
    main(sys.argv[1:])
