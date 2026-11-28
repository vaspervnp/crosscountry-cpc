#!/usr/bin/env python3
"""The test of the disc's reads behind the game (src/native/disc_job.asm,
its lanes S, H, X): a flow driven by its input script, flow_script.py's
.script, the reference's (its writes and its pad), the disc
timed (CPC_FDC_TIMED) unless --untimed, and
  - every buffer the reader filled checked against the disc's bytes where
    the game takes it (each at its label):
      S    gfx.asm s_take_go: a sprite part about to be unpacked: gfx_buf
           from its sector's start = the disc's, s_hdr = its entry's part
      H    disc_job_vec.asm job_part_h: a horizon's part about to be
           unpacked: gfx_buf = the disc's (its GFX_HZ_C5 header)
      R    gfx.asm s_ask_got: a part of the sets kept in RAM (gfx.py
           RESIDENT: build/native/gfx_res.json) fetched from C4: SECTOR_BUF's
           bytes and C4's = the disc's (its part there, as the disc holds it)
      Sa   disc_job_x.asm s_ask_ahead_got: a part of a stage's set read
           ahead at its fork (its block, gfx.py AHEAD) fetched from C4's
           LISTS_C4 into gfx_buf: its bytes and C4's = the disc's part (then
           S at its unpack: gfx_buf = the disc's part, none before it)
      Ha   disc_job_hz.asm hz_ahead_part: a horizon's part from a block in
           LISTS_C4 about to be fetched and unpacked (a part a picture after
           the pick's): C4's = the disc's (the stage's GFX_HZ_C5 header, as
           H reads it)
      Xl   job_done_x, a record as rec_b_ask asked it (rec_b_asked), maybe
      Xs   put back and taken up again: its place in its bank = the disc's;
      Xg   lists (Xl) the stage's block (course_map.json), a song (Xs) its
           file's, a stage's graphics read ahead at its fork (Xg: what its
           end leaves its set | #80) its block (gfx_ahead.json: where)
      L    road_draw.asm lists_from4: lists read ahead about to be copied:
           LISTS_C4 = the stage's block = the disc's
      Lin  stage.asm stage_lists_in: the stage area = the stage's block,
           from C4 or the disc
      E    gfx_ending: the ending's car's frames in C4 = gfx_c4.bin's
  - no read by the game itself (fdc.asm disc_read) in the race's view (a
    picture shown since screen_close) in the demo, the countdown, the race
    (states 05, 09, 0A, 0B): its reads in their black starts only
  - the race's view (view 0) with neither the horizon nor the gate in
    (horizon.asm HZ_MAGIC, gate.asm GATE_MAGIC) no longer than --hz=r,b
    milliseconds at a time: r once the horizon was in since the view
    opened (the race, the demo: a new stage's), b from screen_close on
    till the first horizon (a black start: its reads, its first pictures);
    each stretch from when it begins to when it ends, not the handshakes
    around it (hz_stage_out: the horizon given up; job_h_end, or
    disc_job_hz.asm hz_ahead_in for a block's: one in;
    screen_open_wait: the view gone; and at each handshake); 1500,3000.
    These guard against disasters (the horizon left off 10-40 s), not
    regressions: over the 7 flows timed with 0-32 T-states more a game read
    the race's longest is 1.15 s, a stretch's own spread 0.20 at most, too
    close for a tighter bound; the reader's policy is judged
    by the measured stretches, not by these.  The black starts 2.00-2.66 s:
    the timeup's 2.66, its short demo (13 steps, two pictures) ending
    without its horizon, is capped by that demo's own length (it cannot
    show a regression; the attract demos, 2.22, can); the boot's has no
    screen_close, its clock from the first handshake on (late)
  - the longest stretch with the interrupts off no longer than --di=ms
    (60: a horizon part's last sector and its unpack in one interrupt,
    50-55.3 ms over the flows and timings)
  - --min=k:n,...  at least n of check k (S H R Sa Ha Xl Xs Xg L Lin E; D the
    game's reads outside the race's view, PB the put backs, PBs those in a
    seek, IFF the holds --stub-di checked, song the race's song after
    --inject), else it fails (a check
    that never ran)
  - --putback=c,...  each case once (a stub at &3D80, in SECTOR_BUF:
    disc_hold, job_phase 0, disc_free; the bytes it covers kept and put
    back at its jp, before the main code goes on: gfx_crowd's tiles are
    there), at the main loop's step when the reader is at it: x an X a
    sector in, the race's song's or the next stage's lists', whichever
    comes first (taken up from where it is; the song's on cross/'s disc;
    where stage 1's horizon leaves the head on the song's track, the song
    is read in one go and it is the
    lists'), xl the next stage's lists' X a sector in (the song's passed
    by), xg a stage's graphics' X (its block, read ahead at its fork) a
    sector in, x3 an X a sector in as x's, but at its ticks phase alone (lane 2,
    J_TICKS: on a disc where every flow's first x is at its READ ID), hseek,
    hid, hticks a horizon's part in its seek, READ ID, ticks (read again);
    park the head's park's seek, at once: back from the interrupt that
    asked it (job_park, then irq_out: the main code's next instruction
    after the stub's); xs the race's song's X a sector in (song_in, as
    --inject's), at the first interrupt's return after (irq_out, as park's:
    whatever the main loop's phase, which can leave no step between the
    song's sectors), the song then taken up from where it is (its Xs check:
    the slot = its file), in a run with neither park nor --inject (their
    irq_out); after a seek's disc_hold disc_track = where it went (PARK_TRK,
    the part's track)
  - --stub-di: the put backs' stub with the interrupts off (di first, ei
    last: an S asked after the logic's di, s_ask_back), against --di; when
    its disc_hold returns the interrupts off still (IFF: disc_hold's
    restore, after its ei for a seek's wait)
  - --inject[=st]: once the race's song is under way into the sound's slot,
    a sector in (X: song_in), stage st's lists (7) asked into LISTS_C4 by a
    stub the interrupt returns to (as the park's put back; the main code's
    registers kept), at the first interrupt after (cross/'s song is read
    in one go in a long stretch of the main code, no handshake between),
    the song's X replaced: the lists' checked as any X; the race's song
    read by sound_load when the game asks for it (a read in the race's
    view, then allowed), the slot then = its file (checked at the end)
  --hmax=n: up to handshake n
  --spans: each stretch without the horizon printed
Prints the counts, the horizon's longest gaps, the longest stretch with the
interrupts off; exits non-zero if any check fails.

Usage: disc_test.py dsk core.sym flow.script [--untimed] [--hz=r,o] [--di=ms] [--min=k:n,...]
                    [--putback=c,...] [--stub-di] [--inject[=st]] [--hmax=n] [--spans]
"""
import collections
import ctypes
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith('--')]
opts = dict((a[2:].split('=', 1) + [''])[:2] for a in sys.argv[1:] if a.startswith('--'))
if 'untimed' not in opts:
    os.environ['CPC_FDC_TIMED'] = '1'
sys.path.insert(0, HERE)
from flow_test import Flow, native  # noqa: E402
import flow_script  # noqa: E402
import cpc  # noqa: E402  (tools/cpcemu: the banks' memory)

if len(args) != 3:
    raise SystemExit(__doc__)
dsk_path, sym_path, trace = args
NB = os.path.dirname(os.path.abspath(sym_path))
SRC = os.path.join(HERE, '..', '..', 'src', 'native')
HZ_RACE, HZ_START = (float(x) / 1000 for x in (opts.get('hz') or '1500,3000').split(','))
DI_MAX = float(opts.get('di') or 60) / 1000
STUB_DI = 'stub-di' in opts
HMAX = int(opts['hmax']) if opts.get('hmax') else None
INJECT = int(opts['inject'] or 7) if 'inject' in opts else None
MINS = {k: int(n) for k, n in (x.split(':') for x in opts['min'].split(','))} if opts.get('min') else {}
PUTBACK = [x for x in opts.get('putback', '').split(',') if x]
assert all(x in ('x', 'xl', 'xg', 'x3', 'xs', 'park', 'hseek', 'hid', 'hticks') for x in PUTBACK), PUTBACK
DSK = open(dsk_path, 'rb').read()
SECTORS = [0xC1 + i for i in range(9)]
T = 4e6                                         # (ticks a second)
STUB = 0x3D80                                   # (SECTOR_BUF + #180: the injections')
SECTOR_BUF = 0x3C00
RACE_STATES = (0x05, 0x09, 0x0A, 0x0B)
J_ID, J_TICKS, J_SEEK = 2, 3, 5


def equ(path, name):
    """A name's value in a source's equs (rasm's symbols have none)."""
    for line in open(path):
        m = re.match(rf'{name}\s+equ\s+(\S+)', line)
        if m:
            v = m.group(1)
            if '+' in v:
                a, b = v.split('+')
                return equ(path, a) + int(b, 0)
            return int(v.replace('#', '0x'), 0)
    raise KeyError(name)


HZ_MAGIC, HZ_MAGIC_V = equ(SRC + '/horizon.asm', 'HZ_MAGIC'), equ(SRC + '/horizon.asm', 'HZ_MAGIC_V')
GATE_OFF = int(re.search(r'GATE_MAGIC\s+equ\s+HZ_T\+(\d+)', open(SRC + '/gate.asm').read()).group(1))
GATE_MAGIC, GATE_MAGIC_V = equ(SRC + '/horizon.asm', 'HZ_T') + GATE_OFF, equ(SRC + '/gate.asm', 'GATE_MAGIC_V')
SND_SLOT = equ(SRC + '/sound_slot.asm', 'SND_SLOT')


def disc(track, sector, n):
    """n bytes from track, sector on (sectors in turn)."""
    ts = DSK[0x32] | DSK[0x33] << 8
    out = bytearray()
    t, s = track, SECTORS.index(sector)
    while len(out) < n:
        base = 0x100 + t * ts
        info = DSK[base:base + 0x100]
        ids = [info[0x18 + 8 * k + 2] for k in range(info[0x15])]
        at = base + 0x100 + ids.index(SECTORS[s]) * 512
        out += DSK[at:at + 512]
        s += 1
        if s == 9:
            t, s = t + 1, 0
    return bytes(out[:n])


if not trace.endswith('.script'):              # (a flow's input script, flow_script.py's)
    raise SystemExit(f'disc_test.py: {trace}: not a flow\'s input script (.script)')
head, srecs = flow_script.load(trace)
recs = srecs
f = Flow(dsk_path, sym_path, head)
c = f.c
S = f.sym
gfx_c4 = open(NB + '/gfx_c4.bin', 'rb').read()
blocks = [bytes.fromhex(b) for b in json.load(open(NB + '/course_map.json'))['blocks']]
eq = {}
for line in open(NB + '/gfx_data.asm'):
    p = line.split()
    if len(p) >= 3 and p[1].lower() == 'equ':
        eq[p[0].upper()] = p[2]


def c4off(name):
    return int(eq[name].split('#')[1], 16)     # (GFX_C4+#xxxx)


GFX_C4 = int(eq['GFX_C4'].replace('#', '0x'), 0)
PARK_TRK = int(eq['PARK_TRK'])
ENDING = gfx_c4[c4off('ENDING_C4'):c4off('RES_C4')]
LISTS_C4 = GFX_C4 + c4off('LISTS_C4')
RES = {r['c4']: r for r in json.load(open(NB + '/gfx_res.json'))}
AHEAD = {(r['track'], r['sector']): r for r in json.load(open(NB + '/gfx_ahead.json'))}
GFX_HZ_C5 = int(eq['GFX_HZ_C5'].replace('#', '0x'), 0)
songs = {k: open(NB + f'/song_8{k + 1}.bin', 'rb').read() for k in range(3)
         if os.path.exists(NB + f'/song_8{k + 1}.bin')}


def bank(k, a, n):
    """n bytes at a (&4000-&7FFF) of bank C4 + k."""
    p = cpc._lib.cpcemu_ram_ptr(c._h, 4 + k)
    return bytes(ctypes.string_at(ctypes.cast(p, ctypes.c_void_p).value + a - 0x4000, n))


def rd(a, n=1):
    return c.read_ram(a, n)


def w(a):
    b = rd(a, 2)
    return b[0] | b[1] << 8


BR = {}                 # address -> (check, the RAM's config wanted, None any)
for name, label, cfg in (('S', 's_take_go', 6), ('H', 'job_part_h', None), ('X', 'job_done_x', None),
                         ('A', 'rec_b_asked', None), ('L', 'lists_from4', None),
                         ('Lin', 'stage_lists_in', 0), ('E', 'gfx_ending', 6), ('R', 's_ask_got', 6),
                         ('Sa', 's_ask_ahead_got', 6), ('Ha', 'hz_ahead_part', 6),
                         ('D', 'disc_read', None), ('C', 'screen_close', 0), ('P', 'irq_pens_done', None),
                         ('Z', 'hz_stage_out', None), ('J', 'job_h_end', None), ('J', 'hz_ahead_in', 6),
                         ('O', 'screen_open_wait', 0)):
    at = S[label]
    assert at not in BR, label
    BR[at] = (name, cfg)
    c.brk(at)
cnt = collections.Counter()
bad = []
asked = {}                                      # (the X asked: rec_b as rec_b_ask left it)
ahead_part = [None]                             # (Sa's part: s_ptr, till its S)
shown = [False]                                 # (a picture since screen_close)
opened = [None, False]                          # (screen_close's time; the horizon in since)
inj = {'at': None}
pb_todo = list(PUTBACK)
pb_seek = [None]                                # (a seek put back: the track disc_hold leaves)
pb_park = [False]                               # (job_park reached: the stub when its interrupt ends)
hz_run = [None]                                 # (a stretch without the horizon: from, its start, kind)
hz_spans = []                                   # (from, to, seconds, the race's or a black start's)


def hz_eval(h):
    """The horizon or the gate in while the race's view shows?  A stretch
    without begins or ends now."""
    t = c.ticks()
    view0 = rd(S['view'])[0] == 0
    gone = view0 and w(HZ_MAGIC) != HZ_MAGIC_V and w(GATE_MAGIC) != GATE_MAGIC_V
    if view0 and not gone:
        opened[1] = True
    run = hz_run[0]
    if gone and run is None:
        hz_run[0] = (h, t, 'race') if opened[1] else (h, t if opened[0] is None else opened[0], 'start')
    elif not gone and run is not None:
        hz_spans.append((run[0], h, (t - run[1]) / T, run[2]))
        hz_run[0] = None


def wrong(h, what):
    bad.append((h, what))
    print(f'handshake {h}: wrong: {what}', flush=True)


def check(name, h):
    if name == 'A':
        asked['x'] = rd(S['rec_b'], 10)
        return
    if name == 'C':
        if rd(S['view'])[0]:                    # (else the race's view kept: screen_close's ret z)
            shown[0] = False
            opened[:] = [c.ticks(), False]
        return
    if name == 'P':
        shown[0] = True
        return
    if name in ('Z', 'J', 'O'):
        hz_eval(h)
        return
    if name == 'D':
        st = rd(native(0xC102))[0]
        if shown[0] and rd(S['view'])[0] == 0 and st in RACE_STATES and not (INJECT is not None and inj['at']):
            regs = c.regs()
            wrong(h, f'the game\'s own read in the race\'s view (state {st:02X}, '
                     f'{regs["de"] >> 8}:{regs["de"] & 255:02X}, {regs["bc"]} bytes to {regs["hl"]:04X})')
        else:
            cnt['D'] += 1
        return
    sptr = int.from_bytes(bank(2, S['s_ptr'], 2), 'little')
    if name == 'R':
        part = bank(2, sptr, 6)
        if part[0]:
            return                              # (read ahead: A)
        at = part[4] | part[5] << 8
        r = RES.get(at)
        if r is None:
            return wrong(h, f'a part kept in C4 at {at:04X}: none there (gfx_res.json)')
        want = disc(r['track'], r['sector'], r['skip'] + r['n'])[r['skip']:]
        ok = (part[0] == 0 and rd(SECTOR_BUF, r['n']) == want and bank(0, at, r['n']) == want
              and (part[2] | part[3] << 8) == r['off'])
        what = f"entry {r['entry']}'s part from C4 {at:04X} ({r['n']} bytes, the disc's at {r['track']}:{r['sector']:02X}+{r['skip']})"
    elif name == 'Sa':
        part = bank(2, sptr, 6)
        trk, sec = part[0], part[1]
        n = (part[4] | part[5] << 8) & 0x3FF
        sk = ((part[5] >> 2) & 0x3F) * 16
        at = w(S['s_ask_go'] + 1) - n           # (s_ahead: past it)
        want = disc(trk, sec, sk + n)[sk:]
        ok = trk != 0 and bank(2, S['gfx_buf'], n) == want and bank(0, at, n) == want and LISTS_C4 <= at \
            and w(S['s_hdr'] + 4) == 0
        what = f'a part read ahead at {trk}:{sec:02X}+{sk}, {n} bytes, from C4 {at:04X}'
        ahead_part[0] = sptr
    elif name == 'Ha':
        st = rd(native(0xC1F6))[0]
        regs = c.regs()
        k, at = regs['af'] >> 8, regs['hl']
        hdr = bank(1, GFX_HZ_C5 + 18 * st + 6 * k, 6)
        sec, trk, n, sk = hdr[0], hdr[1], hdr[2] | hdr[3] << 8, hdr[4] | hdr[5] << 8
        want = disc(trk, sec, n)[sk:]
        ok = k < 3 and bank(0, at, n - sk) == want and LISTS_C4 <= at
        what = f'stage {st}\'s horizon part {k} read ahead, from C4 {at:04X} (the disc\'s at {trk}:{sec:02X}+{sk})'
    elif name == 'S':
        part = bank(2, sptr, 6)
        sec, trk = rd(S['s_hdr'], 2)
        left, skip = w(S['s_hdr'] + 2), w(S['s_hdr'] + 4)
        if part[0] == 0 or skip == (SECTOR_BUF - S['gfx_buf']) & 0xFFFF:
            return                              # (kept in C4: R)
        n = (part[4] | part[5] << 8) & 0x3FF
        sk = ((part[5] >> 2) & 0x3F) * 16
        if ahead_part[0] == sptr:               # (read ahead: Sa's, none before it in gfx_buf)
            ahead_part[0] = None
            ok = (part[0], part[1], 0) == (trk, sec, skip) and bank(2, S['gfx_buf'], n) == disc(trk, sec, sk + n)[sk:]
            what = f'a sprite part read ahead, at {trk}:{sec:02X}+{sk}, {n} bytes'
        else:
            ok = (part[0], part[1], n + sk, sk) == (trk, sec, left, skip) and bank(2, S['gfx_buf'], left) == disc(trk, sec, left)
            what = f'a sprite part at {trk}:{sec:02X}, {left} bytes'
    elif name == 'H':
        part = rd(S['job_part'])[0]
        hdr = bank(1, w(S['job_ptr']) + 6 * part, 6)
        sec, trk, n = hdr[0], hdr[1], hdr[2] | hdr[3] << 8
        ok = bank(2, S['gfx_buf'], n) == disc(trk, sec, n)
        what = f'a horizon part {part} at {trk}:{sec:02X}, {n} bytes'
    elif name == 'X':
        r = asked.get('x')
        if r is None:
            return wrong(h, 'a record read none asked')
        sec, trk, n, dst, cfg, val = r[0], r[1], r[2] | r[3] << 8, r[6] | r[7] << 8, r[8], r[9]
        got = bank(cfg - 0xC4, dst, n)
        ok = got == disc(trk, sec, n) and rd(S['rec_b'], 10)[8:] == r[8:]
        what = f'a record at {trk}:{sec:02X}, {n} bytes to C{cfg - 0xC0:X} {dst:04X}'
        if cfg == 0xC4 and val >= 0x80:
            a = AHEAD.get((trk, sec))
            ok = ok and a is not None and a['n'] == n and (a['stage'] + 2) | 0x80 == val and dst == LISTS_C4 \
                and got == bytes.fromhex(a['block'])
            what += f" (stage {(val & 0x7F) - 2}'s graphics read ahead)"
            name = 'Xg'
        elif cfg == 0xC4:
            ok = ok and got == blocks[val] and dst == LISTS_C4
            what += f" (stage {val}'s lists)"
            name = 'Xl'
        else:
            ok = ok and dst == SND_SLOT and (val not in songs or got[:len(songs[val])] == songs[val])
            what += f' (song {val})'
            name = 'Xs'
    elif name == 'L':
        st = rd(native(0xC1F6))[0]
        got = bank(0, LISTS_C4, len(blocks[st]))
        blk = rd(S['stage_blocks'] + 12 * st, 4)
        ok = got == blocks[st] and got == disc(blk[0], blk[1], len(got)) and rd(S['ahead_st'])[0] == st
        what = f"stage {st}'s lists read ahead, in C4"
    elif name == 'Lin':
        st = rd(native(0xC1F6))[0]
        ok = rd(S['stage_area'], len(blocks[st])) == blocks[st]
        what = f"stage {st}'s lists in the stage area"
    elif name == 'E':
        ok = bank(0, GFX_C4 + c4off('ENDING_C4'), len(ENDING)) == ENDING
        what = "the ending's car's frames in C4"
    cnt[name] += 1
    if not ok:
        wrong(h, what)


def reader():
    return rd(S['job_lane'])[0], rd(S['job_phase'])[0], rd(S['job_on'])[0]


def pb_case():
    """The put back case the reader is at now, if one to do."""
    lane, ph, on = reader()
    if not on or not ph:
        return None
    for k in pb_todo:
        if k in ('x', 'xl', 'xg', 'x3') and lane == 2:
            if k == 'x3' and ph != J_TICKS:             # (x3: x's, at the ticks phase alone)
                continue
            r, a = rd(S['rec_b'], 10), asked.get('x')
            if r[0] and r[8] in (0xC4, 0xC6) and a is not None and w(S['job_dst']) >= (a[6] | a[7] << 8) + 512 \
                    and (k != 'xl' or r[8] == 0xC4 and r[9] < 0x80) \
                    and (k != 'xg' or r[8] == 0xC4 and r[9] >= 0x80):  # (xl: the lists', xg: a block's)
                return k
        elif lane == 0 and rd(S['h_on'])[0] and ph == {'hseek': J_SEEK, 'hid': J_ID, 'hticks': J_TICKS}.get(k):
            return k
    return None


HOLD_BACK = STUB + 4 + STUB_DI                   # (the stub's disc_hold returns there)
stub_on = [None]                                # (its jp's address, the bytes it covers, where it goes on)


def stub_putback():
    """disc_hold, job_phase 0, disc_free (the registers kept; --stub-di:
    the interrupts off meanwhile)."""
    dh, df, jp_ = S['disc_hold'], S['disc_free'], S['job_phase']
    return (bytes([0xF3] * STUB_DI) + bytes([0xF5, 0xCD, dh & 255, dh >> 8, 0xAF, 0x32, jp_ & 255, jp_ >> 8,
                                             0xCD, df & 255, df >> 8, 0xF1]) + bytes([0xFB] * STUB_DI))


def song_in():
    """The race's song under way into the sound's slot, a sector in (its X:
    rec_b's to C6, the reader's lane 2 at a phase, past SND_SLOT)."""
    r = rd(S['rec_b'], 10)
    return bool(r[0] and r[8] == 0xC6 and rd(S['job_lane'])[0] == 2 and rd(S['job_phase'])[0]
                and w(S['job_dst']) > SND_SLOT)


def stub_inject():
    """rec_b_ask: INJECT's lists into LISTS_C4."""
    rn, ra = S['rec_new'], S['rec_b_ask']
    blk = rd(S['stage_blocks'] + 12 * INJECT, 4)
    n = blk[2] | blk[3] << 8
    return bytes([0x3E, 0xC4, 0x32, rn & 255, rn >> 8, 0x3E, INJECT, 0x32, (rn + 1) & 255, (rn + 1) >> 8,
                  0x21, LISTS_C4 & 255, LISTS_C4 >> 8, 0x11, blk[1], blk[0], 0x01, n & 255, n >> 8,
                  0xCD, ra & 255, ra >> 8])


def stub_put(code, back):
    """code, then jp back, at STUB; the bytes there kept, put back when the
    jp comes (stub_end), before the main code goes on."""
    full = code + bytes([0xC3, back & 255, back >> 8])
    assert stub_on[0] is None, 'a stub while one runs'
    stub_on[0] = (STUB + len(code), rd(STUB, len(full)), back)
    c.write_ram(STUB, full)
    c.brk(STUB + len(code))


def stub_end():
    """(at the stub's jp) SECTOR_BUF as it was, on at where it goes."""
    at, saved, back = stub_on[0]
    stub_on[0] = None
    c.brk(at, False)
    c.write_ram(STUB, saved)
    c.set_pc(back)


n = min(len(recs), HMAX) if HMAX else len(recs)
ff, ms = S['flow_frame'], S['main_step']
JPARK, IRQ_OUT = S['job_park'], S['irq_out']
c.di_stats()
if pb_todo:
    c.brk(ms)
if INJECT is not None:
    assert 'park' not in pb_todo, '--inject with the park put back (both at irq_out)'
    c.brk(IRQ_OUT)
if pb_todo:
    c.brk(HOLD_BACK)
if 'park' in pb_todo:
    c.brk(JPARK)
if 'xs' in pb_todo:                             # (the song's X a sector in: at the first interrupt's
    assert INJECT is None and 'park' not in pb_todo, 'xs with --inject or park (all at irq_out)'
    c.brk(IRQ_OUT)                              # return after, the stub it returns to)
for h in range(n):
    if h:
        while True:
            if not c.run_until(ff, 5_000_000):
                raise SystemExit(f'the flow stopped (pc {c.regs()["pc"]:04X})')
            pc = c.trace()[-1]
            cfg = c.ram_config() & 7
            if pc == ff and cfg == 0:
                break
            if stub_on[0] is not None and pc == stub_on[0][0]:
                stub_end()
                continue
            if pc == IRQ_OUT and INJECT is not None and inj['at'] is None and song_in():
                sp = c.regs()['sp']                 # (the interrupt returns to the stub, the main
                stub_put(bytes([0xF5, 0xC5, 0xD5, 0xE5]) + stub_inject() + bytes([0xE1, 0xD1, 0xC1, 0xF1]),
                         w(sp))                     # code's registers kept, then on where it was)
                c.write_ram(sp, bytes([STUB & 255, STUB >> 8]))
                c.brk(IRQ_OUT, False)
                inj['at'] = h
                print(f'handshake {h}: the song\'s X replaced by stage {INJECT}\'s lists\'', flush=True)
                continue
            if pc == IRQ_OUT and 'xs' in pb_todo and song_in():
                sp = c.regs()['sp']                 # (the interrupt returns to the stub, then to
                back = w(sp)                        # the main code where it was)
                lane, ph, _ = reader()
                c.brk(IRQ_OUT, False)
                stub_put(stub_putback(), back)
                c.write_ram(sp, bytes([STUB & 255, STUB >> 8]))
                pb_todo.remove('xs')
                cnt['PB'] += 1
                print(f'handshake {h}: put back xs (lane {lane}, phase {ph}, the main code at {back:04X}, '
                      f'job_dst {w(S["job_dst"]):04X})', flush=True)
                continue
            if pc == ms:
                k = pb_case()
                if k is not None:
                    lane, ph, _ = reader()
                    stub_put(stub_putback(), ms)
                    c.set_pc(STUB)
                    pb_todo.remove(k)
                    cnt['PB'] += 1
                    print(f'handshake {h}: put back {k} (lane {lane}, phase {ph})', flush=True)
                    if ph == J_SEEK:
                        pb_seek[0] = (k, PARK_TRK if k == 'park' else rd(S['job_trk'])[0])
                    continue
            if pc == JPARK and 'park' in pb_todo and not pb_park[0]:
                pb_park[0] = True                   # (the park's seek asked: when its
                c.brk(IRQ_OUT)                      # interrupt ends, the stub)
            if pc == IRQ_OUT and pb_park[0]:        # (its ret: to the stub, then back)
                sp = c.regs()['sp']
                back = w(sp)
                lane, ph, _ = reader()
                c.brk(IRQ_OUT, False)
                pb_park[0] = False
                if (lane, ph) != (3, J_SEEK):
                    wrong(h, f'the park asked, then lane {lane}, phase {ph}: not its seek')
                else:
                    stub_put(stub_putback(), back)
                    c.write_ram(sp, bytes([STUB & 255, STUB >> 8]))
                    pb_todo.remove('park')
                    cnt['PB'] += 1
                    print(f'handshake {h}: put back park (lane {lane}, phase {ph}, the main code at {back:04X})', flush=True)
                    pb_seek[0] = ('park', PARK_TRK)
            if STUB_DI and pc == HOLD_BACK and stub_on[0] is not None:
                cnt['IFF'] += 1
                if c.iff1():
                    wrong(h, 'the interrupts on after a hold asked with them off')
            if pc == HOLD_BACK and pb_seek[0] is not None:  # (disc_hold's done)
                k, t = pb_seek[0]
                pb_seek[0] = None
                cnt['PBs'] += 1
                if rd(S['disc_track'])[0] != t:
                    wrong(h, f'disc_track {rd(S["disc_track"])[0]} after {k}\'s seek put back, not {t}')
            if pc in BR and BR[pc][1] in (None, cfg):
                check(BR[pc][0], h)
            c.run_until(None, 1)
    hz_eval(h)                                  # (the horizon or the gate in while the race's view shows)
    pad, pre, _ = srecs[h]                      # (the script's writes and its pad; none after the look)
    for a, b in pre:
        c.write_ram(native(a), b)
    if pad is not None:
        c.write_ram(S['pad'], bytes([pad]))
if hz_run[0] is not None:
    hz_spans.append((hz_run[0][0], n, (c.ticks() - hz_run[0][1]) / T, hz_run[0][2]))
di_max = c.di_stats()[0] / T
if di_max > DI_MAX:
    wrong(n, f'the interrupts off {di_max * 1000:.1f} ms at once, more than {DI_MAX * 1000:.0f}')
if stub_on[0] is not None:
    wrong(n, 'the stub not ended (SECTOR_BUF not put back)')
race = [s for s in hz_spans if s[3] == 'race']
start = [s for s in hz_spans if s[3] == 'start']
for a, b, s, k in hz_spans:
    if 'spans' in opts:
        print(f'without the horizon: handshakes {a}-{b}, {s:.2f} s, the {k}\'s')
    if s > (HZ_RACE if k == 'race' else HZ_START):
        wrong(a, f'the race\'s view without its horizon or the gate {s:.2f} s (the {k}\'s, to handshake {b})')
for k in pb_todo:
    wrong(n, f'put back {k}: never at it')
if INJECT is not None:
    if inj['at'] is None:
        wrong(n, 'no song read to replace')
    else:
        k = rd(S['snd_loaded'])[0]
        if k not in songs or bank(2, SND_SLOT, len(songs[k])) != songs[k] or rd(S['snd_want'])[0] != k:
            wrong(n, f'the race\'s song not in the slot after its X was replaced (snd_loaded {k:02X})')
        else:
            cnt['song'] += 1
for k, m in MINS.items():
    if cnt[k] < m:
        wrong(n, f'{cnt[k]} {k} checked, fewer than {m}')


def longest(spans):
    s = max(spans, key=lambda x: x[2]) if spans else (0, 0, 0, 0)
    return f'{s[2]:.2f} s (handshake {s[0]})'


print(f'{n} handshakes: checked ' + ', '.join(f'{k} {v}' for k, v in sorted(cnt.items()))
      + f'; the race\'s view without its horizon {len(hz_spans)} times, {sum(s[2] for s in hz_spans):.1f} s in all, '
      f'the longest in the race {longest(race)} (at most {HZ_RACE:.1f}), from a black start {longest(start)} '
      f'(at most {HZ_START:.1f}); the interrupts off {di_max * 1000:.1f} ms at most (at most {DI_MAX * 1000:.0f}); {len(bad)} wrong')
if bad:
    raise SystemExit('the disc\'s reads differ')
