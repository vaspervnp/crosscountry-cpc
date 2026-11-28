#!/usr/bin/env python3
"""The tests' inputs recorded from the reference: the reference (tests/reference/cross: a blessed build of the native,
reference.py) driven by its own input script of a flow (flow_script.py's
Machine), once, and at each handshake two recordings taken of it:

  flow_F.flow   the logic's RAM as the logic lays it out (the .flow
                format: a JSON line, then zlib'd
                records, per handshake a 4-byte frame, here the handshake,
                and the 8 KB of $C000-$DFFF XOR'ed with the one before;
                flow_test.py load_flow and logic_diff.py snapshots() read
                it): the pages (course.py PAGES and FLOW_PAGES) at the
                logic's places, the build's own pointers taken back by its own
                symbols and map (logic_map.py translate: the course's lists by the stage the stage area
                holds, the last stage's where it holds none, as the logic's
                pointers stay; the depth lists' slots; the sprite table's
                ends), the music select's codes and the name entry's
                pointers as flow_script.py pages() takes them, the sprite
                table its v_sat ($C600-$C6FF); the display's bytes as the
                native has them; every other byte 0 (the logic's RAM with
                no native place)
  rec_F.bin     the render state (rs, 283 bytes: the native's own layout)
                where the game's
                state is one of the records' states (5, 9, $0A, $0B) and the state differs
                from the last one kept (the logic writes it every handshake,
                it changes once a race loop), v_state in its byte 0 (the native
                logic leaves rs_state 0): n1_test.py's records
  rec_F.nimg    per record the sprite image (C6 at SPR_IMAGE, 2,720 CPC
                bytes: the art as the game's streams put it there) and the
                traffic's odd rows (hr_odd, 384), each kept once: zlib'd, a
                JSON line {n, images, odds, index: per record [image, odd],
                flow, ref: the reference's key, records: the md5 of
                rec_F.bin}, then the images, then the odd rows (n1_test.py
                and six_trace.py read it; n1_test.py refuses one whose records are not its
                .bin's)

Where (DIR): NB/ref_cache/<the reference's key, 16 hex>-<the recorder's
key, 16 hex>/, beside reference.py Cache's tables: the recorder's key the
md5 of its sources (this file, flow_script.py TOOLS and n1_test.py, whose
symbols() reads the reference's core.sym for flow_test.py's Flow: those
that make a recording), so that a change to one records afresh; the
emulator (tools/cpcdbg, tools/cpcemu) not among them (rm -rf NB/ref_cache after
a change there, as reference.py's).  A flow whose three files are there is
not recorded again ("cached"); each file written whole, a temporary
renamed, the .flow last.

Usage: ref_record.py REFDIR NB FLOW...      record (or find) each FLOW's
                                            (its name: attract, goal_LLLL ...)
       ref_record.py --where REFDIR NB      print DIR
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
import reference  # noqa: E402
import flow_script as fs  # noqa: E402
from flow_test import FLOW_PTRS, SPR_IMAGE  # noqa: E402
from course import PAGES, FLOW_PAGES, native  # noqa: E402
from logic_map import translate, word  # noqa: E402

RECORD = 283                            # (trace.py's record; the native's rs)
STATES = (0x05, 0x09, 0x0A, 0x0B)       # (trace.py's records' states: the race's and its starts')
IMAGE, ODD = 0xAA0, 0x180               # (C6's sprite image from SPR_IMAGE; hr_odd: 2 * HR_OBJ)
SOURCES = [os.path.abspath(__file__)] + fs.TOOLS + [os.path.join(HERE, 'n1_test.py')]  # (Flow's symbols())


def where(refdir, nb):
    """DIR for the reference at refdir and this recorder."""
    ref = reference.Reference(refdir)
    h = hashlib.md5(b''.join(open(p, 'rb').read() for p in sorted(SOURCES))).hexdigest()
    return os.path.join(nb, 'ref_cache', f'{ref.key[:16]}-{h[:16]}')


def ram_view(m, last):
    """The machine m's RAM as the logic lays it out: 8 KB, $C000-$DFFF (the
    module's docstring); last a one-element list, the stage last found."""
    got = bytearray(0x10000)
    for lo, data in m.f.ram().items():
        got[lo:lo + len(data)] = data
    zero = [a for a in (0xC117, 0xC119) if got[a] == got[a + 1] == 0]
    st = fs.staged(m.map, got, m)
    if st is None:                      # (no stage's lists in the area: the course's pointers the last
        st = last[0]                    # stage's, as the logic's stay)
    last[0] = st
    got = translate(got, m.map, False, st)
    for d in range(0x30):               # (the depth lists' slots: the logic's places, as its lists hold them)
        for k in range(1, 8):
            a = 0xCE00 + 16 * d + 2 * k
            w = word(got, a)
            if 0x4300 <= w < 0x4500:
                got[a], got[a + 1] = w & 0xFF, (w >> 8) + 0x80
    for a in zero:
        got[a] = got[a + 1] = 0
    p = word(got, 0xC264)
    if p in m.codes:
        got[0xC264], got[0xC265] = m.codes[p] & 0xFF, m.codes[p] >> 8
    for a in FLOW_PTRS:
        p = word(got, a)
        for lo, hi, at in PAGES + FLOW_PAGES:
            if at <= p < at + hi - lo:
                p += lo - at
                got[a], got[a + 1] = p & 0xFF, p >> 8
                break
    got[0xC600:0xC700] = m.f.c.read_ram(m.sym['v_sat'], 0x100)
    return bytes(got[0xC000:0xE000])


def put(path, data):
    """data written whole at path: a temporary renamed."""
    tmp = f'{path}.{os.getpid()}.tmp'
    with open(tmp, 'wb') as f:
        f.write(data)
    os.replace(tmp, path)


def record(ref, flow, out, script=None, dsk=None, sym=None):
    """FLOW's three files into out (the reference's script, or script; its
    disc and core.sym, or dsk and sym): -> the summary's numbers."""
    head, recs = fs.load(script or ref.scripts[flow])
    m = fs.Machine(dsk or ref.dsk, sym or ref.sym, head)
    c, sym_ = m.f.c, m.sym
    state_at, rs_at, odd_at = native(0xC102), sym_['rs'], sym_['hr_odd']
    z = zlib.compressobj(6)
    parts, prev, last = [], 0, [None]
    kept, index, imgs, odds, iid, oid, prev_rs = [], [], [], [], {}, {}, None
    for h in m.handshakes(recs):
        v = int.from_bytes(ram_view(m, last), 'little')
        parts.append(z.compress(h.to_bytes(4, 'little') + (v ^ prev).to_bytes(0x2000, 'little')))
        prev = v
        st = c.read_ram(state_at, 1)[0]
        if st not in STATES:
            continue
        rs = bytearray(c.read_ram(rs_at, RECORD))
        rs[0] = st
        rs = bytes(rs)
        if rs == prev_rs:
            continue
        prev_rs = rs
        img = ctypes.string_at(m.c6 + SPR_IMAGE, IMAGE)
        odd = c.read_ram(odd_at, ODD)
        if img not in iid:
            iid[img] = len(imgs)
            imgs.append(img)
        if odd not in oid:
            oid[odd] = len(odds)
            odds.append(odd)
        kept.append(rs)
        index.append([iid[img], oid[odd]])
    parts.append(z.flush())
    bin_ = b''.join(kept)
    line = json.dumps({'n': len(kept), 'images': len(imgs), 'odds': len(odds), 'index': index, 'flow': flow,
                       'ref': ref.key, 'records': hashlib.md5(bin_).hexdigest()}, sort_keys=True).encode()
    nimg = zlib.compress(line + b'\n' + b''.join(imgs) + b''.join(odds), 9)
    fhead = json.dumps({'handshakes': len(recs), 'reentered': head.get('reentered', []), 'pokes': [],
                        'recorded': f'ref_record.py: the reference {ref.key[:16]} replayed from its script of '
                                    f'{flow}'}).encode()
    put(os.path.join(out, f'rec_{flow}.bin'), bin_)
    put(os.path.join(out, f'rec_{flow}.nimg'), nimg)
    put(os.path.join(out, f'flow_{flow}.flow'), fhead + b'\n' + b''.join(parts))
    return len(recs), len(kept), len(imgs), len(odds)


def main(refdir, nb, flows):
    ref = reference.Reference(refdir)
    out = where(refdir, nb)
    for flow in flows:
        if flow not in ref.scripts:
            raise SystemExit(f'ref_record.py: {flow}: the reference has no script of it (its flows: '
                             f'{", ".join(sorted(ref.scripts))})')
    os.makedirs(out, exist_ok=True)
    for flow in flows:
        names = [f'flow_{flow}.flow', f'rec_{flow}.bin', f'rec_{flow}.nimg']
        if all(os.path.exists(os.path.join(out, n)) for n in names):
            print(f'ref_record.py: {flow}: cached ({out})', flush=True)
            continue
        t = time.time()
        n, k, ni, no = record(ref, flow, out)
        sizes = ', '.join(f'{nm} {os.path.getsize(os.path.join(out, nm)):,}' for nm in names)
        print(f'ref_record.py: {flow}: {n} handshakes, {k} records ({ni} images, {no} odd rows); {sizes} bytes '
              f'({time.time() - t:.0f} s)', flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == '--where':
        print(where(a[1], a[2]))
    elif len(a) >= 3 and not a[0].startswith('-'):
        main(a[0], a[1], a[2:])
    else:
        raise SystemExit(__doc__)
