#!/usr/bin/env python3
"""Cross Country's own sound driver in Python (src/native/sound.asm,
tools/native/music.py's back end): its bytecode played tick for tick over
a 64 KB image, the AY's registers after each tick as the Z80 driver leaves
them (tools/native/sound_test.py: the emulator against this, R0-R10
every tick; tools/native/sound_equiv.py: this against the golden data,
data/sound_golden.json); and the AY's registers made a sound (synth: the
WAVs music.py writes).

Pitch is a fine period (3,579,545 / 32 / f: 1.79 of them an AY step),
made the AY's when it changes (ay_period: the AY's nearest); volumes are
attenuations (0 the loudest, 15 silent).

The bytecode (music.py compiles it; COMPOSING.md tells it):

  a channel   $01-$7F  a length in steps (x the tempo: ticks); right after
                       a note, rest or hit its length (left out: the
                       last); on its own the last one again, its envelope
                       and vibrato from the start
              $80      a rest
              $81-$DF  a note 1-95 (the period table's, + the channel's
                       transposition); on the drums a hit (the song's
                       drum 1-95: its envelope and volume, and its noise's
                       period unless the channel's muted or an effect's
                       noise plays; a length alone the hit again); an
                       effect's noise a fine period 1-95
              $E0-$EF  instrument 0-15 (its envelope, vibrato, volume)
              $F0 v    the volume
              $F1      the end (a song's channel): silent and off
              $F2 m    the end, the music's channels in m given back
                       (unmuted, silenced: A 1, B 2, C 4, N 8, the noise's
                       period 9 too); $80: all four, this one silenced
              $F3 p    the noise's period (1-31), 0: tone C's (an effect's
                       noise notes', which are tone C's period; unless muted)
              $F4 a    a jump
              $F5 n    a repeat's start, $F6 its end: n times (its count
                       taken at its first end: a restarted effect goes on
                       with the count it left)
              $F7 a    a call; $F8 t a transposed by t; $F9 the return (a
                       phrase's first byte: the depth its repeats count
                       from, its deepest call's: an effect again meets the
                       counts it left)
              $FA to   the next note glides to note to over its length
              $FB      the countdown ($86; a race song's channel A first)
              $FC      the countdown's end: the music on from the next tick
  a song      tempo, its instruments' table, its drums', per channel A, B,
              C, N its data (0: none), then their transpositions
  an effect   its first slot, its channels; the music's channels muted,
              unmuted, silenced (A 1, B 2, C 4, N 8); bit 0 the noise's
              period 9; its tempo; the set's instruments; per channel its
              output (0-2 tone A-C, 3 the noise), data, transposition,
              instrument ($FF none), volume
  instrument  envelope, vibrato (0: none), volume: 5 bytes; a drum its
              envelope, volume, the noise's period (1-31; 0 is no drum's:
              it would set the noise to tone C's, as $F3 0): 4 bytes
  envelope    (n - 1) << 4 | a: attenuation a for n ticks (1-15); $F0
              then silent, $F1 the last held, $F2 k on from byte k
  vibrato     a byte a tick, signed, added to the fine period; $80 the
              last held, $81 k on from byte k

Usage: (a module: music.py, sound_test.py and sound_equiv.py take it)
"""
import struct
import wave

SLOTS = 7                       # 0-3 the music's A, B, C, N; 4-6 the effects'
SONG_CMDS = (0x81, 0x82, 0x83, 0x84, 0x8E, 0x8F, 0x90)
TITLE_CMDS = (0x8E, 0x8F, 0x90)
COUNTDOWN = 0x86
READ_MAX = 32                   # commands a read takes at most (past it: the slot stops)
RSTK, CSTK = 4, 4               # repeats and calls a slot keeps, nested
NONE = 0xFF                     # (an effect's channel without an instrument)
TONE, DRUMS, NOISE = 0, 1, 2    # a slot's kind
OUT_N = 3                       # (an effect's channel's output: the noise)
FOLLOW = 0                      # (the noise's period: the noise notes')

# the opcodes
REST, END, GIVE, NOISEP, JUMP, REP, REP_END, CALL, CALLT, RET, GLIDE, CDOWN, GO = (
    0x80, 0xF1, 0xF2, 0xF3, 0xF4, 0xF5, 0xF6, 0xF7, 0xF8, 0xF9, 0xFA, 0xFB, 0xFC)
INST, VOL = 0xE0, 0xF0
ENV_STOP, ENV_HOLD, ENV_LOOP = 0xF0, 0xF1, 0xF2
VIB_HOLD, VIB_LOOP = 0x80, 0x81
M_A, M_B, M_C, M_N, M_ALL = 1, 2, 4, 8, 0x80


def ay_period(n):
    """sound.asm ay_period: a fine period (3.58 MHz / 32) -> the AY's (1 MHz /
    16), the nearest: (9n - n/16) / 16 rounded (its 16 bits as the Z80's:
    the half the last bit shifted out); 1 at least."""
    q = (9 * n - (n >> 4)) & 0xFFFF
    return (q >> 4) + (q >> 3 & 1) or 1


class Slot:
    def __init__(self):
        self.on = self.paused = self.muted = False
        self.kind = TONE
        self.out = 0
        self.tempo = 1
        self.ptr = 0
        self.tr = 0
        self.count = 1
        self.length = 1
        self.insts = 0
        self.drums = 0
        self.env = self.env_at = self.env_run = 0
        self.env_att = 0
        self.vib = self.vib_at = 0
        self.vib_val = 0
        self.vol = 15
        self.fine = 0               # the note's (0: a rest), or a hit's (drums: its drum)
        self.last = None            # the event a length alone plays again: ('n', fine) / ('r',) / ('d', k)
        self.glide = None           # [value, q, r, acc, den, sign] while gliding
        self.glide_to = None        # ($FA: the next note's)
        self.cache_fine = -1
        self.cache_ay = 1
        self.att = 15
        self.rstk = [[0, 0] for _ in range(RSTK)]   # (count, start)
        self.rsp = 0
        self.cstk = [[0, 0, 0] for _ in range(CSTK)]    # (return, transposition, repeats)
        self.csp = 0


class Driver:
    """The driver over mem (64 KB: the bytecode, the tables): cmds {command:
    its header's address (0: none)}, periods where its period table is (the
    fine periods by note, a word each; read as the Z80 does, past its end
    too)."""

    def __init__(self, mem, cmds, periods):
        self.m, self.cmds, self.per_at = mem, cmds, periods
        self.conv = ay_period
        self.s = [Slot() for _ in range(SLOTS)]
        self.per = [1, 1, 1]        # the AY's tone periods (as written)
        self.att = [15, 15, 15, 15]     # A, B, C, the noise
        self.noise = 9              # the noise's period (FOLLOW: tone C's, the noise notes')
        self.ay = [1, 0, 1, 0, 1, 0, 9, 0x38, 0, 0, 0]
        self.now = 0
        self.events = []            # (tick, slot, what) at each read: music.py ay_score_check's

    def b(self, a):
        return self.m[a & 0xFFFF]

    def period(self, i):
        return self.w(self.per_at + 2 * i)

    def w(self, a):
        return self.m[a & 0xFFFF] | self.m[(a + 1) & 0xFFFF] << 8

    # --- the tick -------------------------------------------------------------------------
    def tick(self, cmd=0, reset=False):
        """sound.asm snd_tick: the reset first (d = 1), the command, the
        slots in order, the AY."""
        if reset:
            self.reset()
        if cmd & 0x80:
            self.command(cmd)
        for k in range(SLOTS):
            s = self.s[k]
            if s.on and not s.paused:
                self.slot_tick(k, s)
        self.flush()
        self.now += 1

    def quiet(self):
        """sound.asm snd_quiet: all four silent, the slots as they are."""
        self.att = [15, 15, 15, 15]
        self.flush()

    def reset(self):
        self.s = [Slot() for _ in range(SLOTS)]
        self.att = [15, 15, 15, 15]

    def command(self, cmd):
        if cmd >= 0x91:
            return self.reset()
        if cmd == 0x80:
            return
        head = self.cmds.get(cmd, 0)
        if not head:
            return
        if cmd in SONG_CMDS:
            self.reset()
            self.load_song(head, cmd in TITLE_CMDS)
        else:
            self.load_effect(head)

    def load_song(self, h, title):
        m = self.m
        tempo, insts, drums = m[h], self.w(h + 1), self.w(h + 3)
        for k in range(4):
            data = self.w(h + 5 + 2 * k)
            if not data:
                continue
            s = self.s[k]
            s.on, s.kind, s.out = True, DRUMS if k == 3 else TONE, k
            s.tempo, s.ptr, s.tr = tempo, data, m[h + 13 + k]
            s.insts, s.drums = insts, drums
            s.count = 1
            if title and k == 0:
                s.ptr += 1          # (past its countdown)

    def load_effect(self, h):
        m = self.m
        first, n, mute, unmute, silence, flags, tempo = m[h:h + 7]
        insts = self.w(h + 7)
        for k in range(4):
            if mute & 1 << k:
                self.s[k].muted = True
        for k in range(4):
            if unmute & 1 << k:
                self.s[k].muted = False
        if flags & 1:
            self.noise = 9
        for k in range(4):
            if silence & 1 << k:
                self.att[k] = 15
        at = h + 9
        for j in range(n):
            s = self.s[first + j]
            out, data, tr, inst, vol = m[at], self.w(at + 1), m[at + 3], m[at + 4], m[at + 5]
            at += 6
            s.on, s.paused, s.muted = True, False, False
            s.kind, s.out = (NOISE, OUT_N) if out == OUT_N else (TONE, out)
            s.tempo, s.ptr, s.tr, s.insts = tempo, data, tr, insts
            s.env, s.vib = (0, 0) if inst == NONE else (self.w(insts + 5 * inst), self.w(insts + 5 * inst + 2))
            s.vol = vol
            s.count = 1
            s.rsp = s.csp = 0       # (the repeats' counts kept: a restarted effect's)
            s.glide_to = None

    # --- a slot's tick ----------------------------------------------------------------------
    def slot_tick(self, k, s):
        s.count -= 1
        if s.count == 0:
            if self.read(k, s) == 'stop':
                return
        else:
            self.env_step(s)
            self.vib_step(s)
            self.glide_step(s)
        if s.kind == DRUMS:
            att = 15 if s.fine == 0 else self.env_att(s)
            if not s.muted:
                self.att[3] = att
            return
        if s.fine == 0:
            if not s.muted:
                self.att[s.out] = 15
            return
        f = (s.glide[0] if s.glide else s.fine) + s.vib_val
        if f != s.cache_fine:
            s.cache_fine, s.cache_ay = f, self.conv(f & 0xFFFF)
        att = self.env_att(s)
        if s.muted:
            return
        if s.kind == NOISE:             # (its period tone C's: heard there if C
            self.per[2] = s.cache_ay    # plays, unmuted by another's end)
            self.att[3] = att
        else:
            self.per[s.out] = s.cache_ay
            self.att[s.out] = att

    def env_att(self, s):
        return s.vol if not s.env else min(15, s.env_att + s.vol)

    def env_start(self, s):
        s.env_run = 0
        if s.env:
            s.env_at = s.env
            self.env_load(s)

    def env_load(self, s):
        x = self.b(s.env_at)
        if x == ENV_LOOP:
            s.env_at = s.env + self.b(s.env_at + 1)
            x = self.b(s.env_at)
        if x >= ENV_STOP:               # ($F0 silent; held: $F1, any other)
            s.env_run = 0
            if x == ENV_STOP:
                s.env_att = 15
        else:
            s.env_att, s.env_run = x & 15, (x >> 4) + 1

    def env_step(self, s):
        if s.env_run:
            s.env_run -= 1
            if not s.env_run:
                s.env_at += 1
                self.env_load(s)

    def vib_start(self, s):
        s.vib_val = 0
        if s.vib:
            s.vib_at = s.vib
            self.vib_step(s)

    def vib_step(self, s):
        if not s.vib:
            return
        x = self.b(s.vib_at)
        if x == VIB_HOLD:
            return
        if x == VIB_LOOP:
            s.vib_at = s.vib + self.b(s.vib_at + 1)
            x = self.b(s.vib_at)
        s.vib_val = x - 256 if x & 0x80 else x
        s.vib_at += 1

    def glide_step(self, s):
        g = s.glide
        if g:
            g[0] += g[1] * g[5]
            g[3] += g[2]
            if g[3] >= g[4]:
                g[3] -= g[4]
                g[0] += g[5]

    # --- a read: up to the next note, rest or hit ------------------------------------------------
    def read(self, k, s):
        m = self.m
        for _ in range(READ_MAX):
            a = m[s.ptr]
            s.ptr += 1
            if a < 0x80:
                if a == 0:
                    break
                return self.event(k, s, s.last or ('r',), a)
            if a < 0xE0:
                x = a - 0x80
                if a == REST:
                    ev = ('r',)
                elif s.kind == DRUMS:
                    ev = ('d', x)
                elif s.kind == NOISE:
                    ev = ('n', x)
                else:
                    ev = ('n', self.period((x + s.tr) & 0xFF))
                n = m[s.ptr]
                if 0 < n < 0x80:
                    s.ptr += 1
                    return self.event(k, s, ev, n)
                return self.event(k, s, ev, None)
            if a < 0xF0:
                i = a - INST
                s.env, s.vib, s.vol = self.w(s.insts + 5 * i), self.w(s.insts + 5 * i + 2), m[s.insts + 5 * i + 4]
                continue
            x = m[s.ptr]
            if a == VOL:
                s.vol = x
                s.ptr += 1
            elif a == END:
                s.on = False
                self.att[s.out] = 15    # (muted or not)
                return 'stop'
            elif a == GIVE:
                s.on = False
                if x == M_ALL:
                    for j in range(4):
                        self.s[j].muted = False
                    self.att[s.out] = 15
                    return 'stop'
                for j in range(4):
                    if x & 1 << j:
                        self.s[j].muted = False
                        self.att[j] = 15
                if x & M_N:
                    self.noise = 9
                return 'stop'
            elif a == NOISEP:
                s.ptr += 1
                if not s.muted:
                    self.noise = x
            elif a == JUMP:
                s.ptr = self.w(s.ptr)
            elif a == REP:
                s.ptr += 1
                if s.rsp == RSTK:
                    break
                s.rstk[s.rsp][1] = s.ptr
                s.rsp += 1
            elif a == REP_END:
                if not s.rsp:
                    break
                f = s.rstk[s.rsp - 1]
                if f[0] == 0:
                    f[0] = m[f[1] - 1]
                f[0] = (f[0] - 1) & 0xFF
                if f[0]:
                    s.ptr = f[1]
                else:
                    s.rsp -= 1
            elif a in (CALL, CALLT):
                if s.csp == CSTK:
                    break
                t = 0
                if a == CALLT:
                    t = x
                    s.ptr += 1
                s.cstk[s.csp] = [s.ptr + 2, s.tr, s.rsp]
                s.csp += 1
                s.tr = (s.tr + t) & 0xFF
                s.ptr = self.w(s.ptr)
                s.rsp = m[s.ptr]
                s.ptr += 1
                if s.rsp > RSTK:
                    break
            elif a == RET:
                if not s.csp:
                    break
                s.csp -= 1
                s.ptr, s.tr, s.rsp = s.cstk[s.csp]
            elif a == GLIDE:
                s.glide_to = x
                s.ptr += 1
            elif a == CDOWN:
                for j in range(4):
                    if self.s[j].on:
                        self.s[j].paused = True
                s.count = 1
                self.command(COUNTDOWN)
                return 'stop'
            elif a == GO:
                for j in range(4):
                    self.s[j].paused = self.s[j].muted = False
                s.on = False
                self.att[s.out] = 15
                return 'stop'
            else:
                break
        s.on = False                # (garbage, or a read past READ_MAX: the slot stops)
        return 'stop'

    def event(self, k, s, ev, n):
        if n is not None:
            s.length = n * s.tempo
        s.count = s.length
        s.last = ev
        s.glide = None
        if ev[0] == 'r':
            s.fine = 0
        elif ev[0] == 'd':
            s.fine = ev[1]
            d = s.drums + 4 * (ev[1] - 1)
            s.env, s.vol = self.w(d), self.m[d + 2]
            fx = self.s[6]              # (an effect's noise: every effect's N in slot 6)
            if not s.muted and not (fx.on and fx.kind == NOISE):
                self.noise = self.m[d + 3]      # (its noise's period, set at each hit; not
                                                # over an effect's noise)
        to = None
        if ev[0] == 'n':
            s.fine = ev[1]
            if s.glide_to is not None:
                to = s.glide_to if s.kind == NOISE else self.period((s.glide_to + s.tr) & 0xFF)
                d, den = to - s.fine, s.length - 1
                if den > 0:             # (a glide of a tick: none)
                    q, r = divmod(abs(d), den)
                    s.glide = [s.fine, q, r, 0, den, -1 if d < 0 else 1]
        s.glide_to = None
        self.env_start(s)
        self.vib_start(s)
        self.events.append((self.now, k, ev, s.length, s.env, s.vib, s.vol, to, self.noise))
        return None

    # --- the AY ---------------------------------------------------------------------------------
    def flush(self):
        """sound.asm ay_flush: the image of the AY's registers 0-10."""
        ay = self.ay
        for k in range(3):
            ay[2 * k], ay[2 * k + 1] = self.per[k] & 0xFF, self.per[k] >> 8 & 15
        ay[6] = min(self.per[2], 31) if self.noise == FOLLOW else self.noise
        ay[8], ay[9], ay[10] = (a ^ 15 for a in self.att[:3])
        ay[7] = 0x38
        if self.att[3] < 15:
            v = self.att[3] ^ 15
            a, b = ay[8], 0
            if a > ay[9]:
                a, b = ay[9], 1
            if a > ay[10]:
                b = 2
            ay[8 + b] = v
            bit = 1 << b
            ay[7] = (~(bit << 3) & 0x38) | bit


def heard(regs):
    """What the AY's registers sound like (sound_test.py's heard_ay): per
    channel its level, its tone's period and its noise's if on."""
    out = []
    for k in range(3):
        v = regs[8 + k] & 15
        if not v:
            out.append((0,))
            continue
        tone = None if regs[7] & (1 << k) else regs[2 * k] | (regs[2 * k + 1] & 15) << 8
        noise = None if regs[7] & (8 << k) else regs[6] & 31
        out.append((v, tone, noise))
    return tuple(out)


# --- the tables: a table set's ---------------------------------------------------------------
class Tables:
    """A table set (music.py our_tables): the period table (fine periods by
    note, index 1 its lowest note, MIDI lowest), the driver's envelopes and
    vibratos by name, each (prefix, cycle) of its values a tick (the cycle
    repeated for good)."""

    def __init__(self, name, periods, lowest, envelopes, vibratos):
        self.name, self.periods, self.lowest = name, periods, lowest
        self.envelopes, self.vibratos = envelopes, vibratos
        self.ay = ay_period

    def noise_fine(self, k):
        """An effect's noise note nK (the AY's noise period K): the smallest
        fine period whose AY period is K (31: any past it), None if none."""
        return next((p for p in range(1, 128) if min(self.ay(p), 31) == k), None)


def env_bytes(prefix, cycle, pitch=False):
    """An envelope's (a vibrato's) values a tick, prefix then cycle for
    good, as the driver's bytes."""
    if pitch:
        vals = list(prefix) + list(cycle)
        out = bytes(v & 0xFF for v in vals)
        if len(cycle) == 1:
            return bytes(v & 0xFF for v in list(prefix) + list(cycle)) + bytes((VIB_HOLD,))
        return out + bytes((VIB_LOOP, len(prefix)))
    # (runs of a value, at most 15 ticks)
    def runs(vals):
        out = []
        for v in vals:
            if out and out[-1][0] == v and out[-1][1] < 15:
                out[-1][1] += 1
            else:
                out.append([v, 1])
        return out
    if len(cycle) == 1:
        body = runs(list(prefix) + list(cycle))
        tail = (ENV_STOP,) if cycle[0] == 15 else (ENV_HOLD,)
        if cycle[0] == 15 and body and body[-1][0] == 15:
            body[-1][1] -= 1        # (its first silent tick the stop's)
            if not body[-1][1]:
                body.pop()
        return bytes((n - 1) << 4 | v for v, n in body) + bytes(tail)
    head, loop = runs(prefix), runs(cycle)
    return bytes((n - 1) << 4 | v for v, n in head + loop) + bytes((ENV_LOOP, len(head)))


def env_values(data, pitch, n):
    """An envelope's (a vibrato's) first n values a tick from its bytes, as
    the driver steps it (a check of env_bytes)."""
    m = bytearray(0x10000)
    m[0x100:0x100 + len(data)] = data
    d = Driver(m, {}, 0)
    s = Slot()
    out = []
    if pitch:
        s.vib = 0x100
        d.vib_start(s)
        for _ in range(n):
            out.append(s.vib_val)
            d.vib_step(s)
        return out
    s.env, s.vol = 0x100, 0
    d.env_start(s)
    for _ in range(n):
        out.append(d.env_att(s))
        d.env_step(s)
    return out


def pack_tables(periods):
    return b''.join(struct.pack('<H', p) for p in periods)


# --- the AY's sound --------------------------------------------------------------------------
RATE = 44100
AY_VOL = [0, 0.0137, 0.0205, 0.0291, 0.0423, 0.0618, 0.0847, 0.1369,
          0.1691, 0.2647, 0.3527, 0.4499, 0.5704, 0.6873, 0.8482, 1.0]


def synth(frames, period_s=1 / 60):
    """The AY's registers per period -> 16-bit mono samples: its three
    square waves (each averaged over a sample: no aliasing), its noise (a
    17-bit LFSR), the levels its DAC gives, the mix's DC taken out."""
    out = []
    phase = [0.0, 0.0, 0.0]
    lfsr, nacc = 1, 0.0
    t = 0.0
    y = x1 = 0.0
    done = 0
    for regs in frames:
        t += period_s * RATE
        n = int(t) - done
        done += n
        mix = regs[7]
        nf = 62500 / max(regs[6] & 31, 1) / RATE
        chans = []
        for k in range(3):
            v = AY_VOL[regs[8 + k] & 15]
            if not v:
                continue
            tone = not mix & (1 << k)
            noise = not mix & (8 << k)
            p = (regs[2 * k] | (regs[2 * k + 1] & 15) << 8) or 1
            chans.append((k, v, tone, noise, 62500 / p / RATE))
        for _ in range(n):
            nacc += nf
            while nacc >= 1:
                nacc -= 1
                lfsr = (lfsr >> 1) | (((lfsr ^ (lfsr >> 3)) & 1) << 16)
            s = 0.0
            for k, v, tone, noise, d in chans:
                level = 1.0
                if tone:
                    a = phase[k]
                    b = a + d
                    fa, fb = int(a), int(b)
                    hi = (fb - fa) * 0.5 + min(b - fb, 0.5) - min(a - fa, 0.5)
                    level = hi / d if d else 1.0
                    phase[k] = b - fb
                if noise and not lfsr & 1:
                    level = 0.0
                s += v * level
            y = s - x1 + 0.995 * y      # (a DC blocker)
            x1 = s
            out.append(max(-32767, min(32767, int(y * 9000))))
    return struct.pack(f'<{len(out)}h', *out)


def save_wav(path, data):
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data)
