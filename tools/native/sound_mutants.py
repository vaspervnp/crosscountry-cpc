#!/usr/bin/env python3
"""Our own driver's mutants (make native-sound-mutants, on make's disc):
each a small change to the driver (src/native/sound.asm), to its model
(tools/native/ay_model.py) or to the back end (music.py, ay_model.py's
data), which a fast subset of the tests must catch:

  z80       the driver assembled again with the change (in a temporary
            directory, onto a copy of the disc), sound_test.py --fast: the
            emulator against the model, a tick at a time
  model     ay_model.py changed, sound_equiv.py --fast: against the golden
            data (data/sound_golden.json), then sound_test.py --fast: the
            emulator (the driver as it is) against it
  compiler  music.py or ay_model.py's data changed, music_test.py --fast
            (the files' notes on the model), then sound_equiv.py --fast

The tree is never changed: the Python run with the changed module put in
its place (sys.modules, its own path), the Z80 built beside. The tests as
they are first (none changed: each must pass), then each mutant: caught
(the first test that fails, its last words) or SURVIVED.

Usage: sound_mutants.py [--only=word,...] [--list] [-jN]
"""
import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
NB = os.path.join(REPO, 'build', 'native')
DSK = os.path.join(REPO, 'build', 'crosscountry.dsk')
ASM = os.path.join(REPO, 'src', 'native', 'sound.asm')
TIMEOUT = 600                           # (a test that hangs: caught, its words "timed out")

sys.path.insert(0, HERE)
from sound_disc import over  # noqa: E402

# (a module run with another's source in its place, as if it were it)
RUN_AS = r'''
import os, runpy, sys, types
here, name, src, script = sys.argv[1:5]
mod = types.ModuleType(name)
mod.__file__ = os.path.join(here, name + '.py')
sys.path.insert(0, here)
sys.modules[name] = mod
exec(compile(open(src).read(), mod.__file__, 'exec'), mod.__dict__)
sys.argv = [script] + sys.argv[5:]
runpy.run_path(script, run_name='__main__')
'''


def slot_order(text):
    """The slots' order a tick: the effects' (4-6) first, then the music's."""
    a, b = text.index('snd_tick_cmd:'), text.index('ay_flush:')
    turn = {0: 4, 1: 5, 2: 6, 3: 0, 4: 1, 5: 2, 6: 3}
    body = re.sub(r'snd_slots\+(\d)\*S_SIZE', lambda m: f'snd_slots+{turn[int(m[1])]}*S_SIZE', text[a:b])
    return text[:a] + body + text[b:]


# (kind, what, the file, its changes: [(text, in its place)] or a function)
MUTANTS = [
    # --- the driver (sound.asm) ---
    ('z80', 'slot order: the effects first', 'sound.asm', slot_order),
    ('z80', 'a muted slot writing its volume', 'sound.asm',
     [('        and #24\n        jr nz,slot_quiet', '        and #20\n        jr nz,slot_quiet')]),
    ('z80', 'the count down off by one', 'sound.asm',
     [("        ld (ix+S_COUNT),a               ; 1 if the low's 0)",
       '        inc a\n        ld (ix+S_COUNT),a')]),
    ('z80', 'a bare length not restarting the envelope', 'sound.asm',
     [('        dec a                           ; (K_DRUMS, not silent)\n        jr nz,read_go\n',
       '        dec a\n        jr nz,read_len_mut\n'),
      ('        ld c,(ix+S_FINE)\n        call hit_set\n        jr read_go\n',
       '        ld c,(ix+S_FINE)\n        call hit_set\n        jr read_go\nread_len_mut:\n'
       '        ld a,(ix+S_ENVRUN)\n        push af\n        ld a,(ix+S_ENVATT)\n'
       '        push af\n        ld e,(ix+S_ENVAT)\n        ld d,(ix+S_ENVAT+1)\n        push de\n'
       '        call read_go\n        pop de\n        ld (ix+S_ENVAT),e\n        ld (ix+S_ENVAT+1),d\n'
       '        pop af\n        ld (ix+S_ENVATT),a\n        pop af\n        ld (ix+S_ENVRUN),a\n'
       '        call slot_att\n        or a\n        ret\n')]),
    ('z80', 'hold advancing', 'sound.asm',
     [('env_end:                                ; (silent, or the last held: for good,\n'
       '        ld hl,env_held-1',
       'env_end:\n        jr z,env_end_stop\n        ld (ix+S_ENVAT),l\n        ld (ix+S_ENVAT+1),h\n'
       '        ld (ix+S_ENVRUN),1\n        ret\nenv_end_stop:\n        ld hl,env_held-1')]),
    ('z80', 'the vibrato not reset at a note', 'sound.asm',
     [('        set 0,(ix+S_FX)\n        ld (ix+S_VIBAT),l\n        ld (ix+S_VIBAT+1),h\n',
       '        set 0,(ix+S_FX)\n')]),
    ('z80', 'the glide\'s carry at > not >=', 'sound.asm',
     [('        sbc hl,de\n        jr nc,glide_over\n',
       '        sbc hl,de\n        jr z,glide_mut\n        jr nc,glide_over\nglide_mut:\n')]),
    ('z80', 'a downward glide\'s sign', 'sound.asm',
     [('glide_down:\n        or a\n        sbc hl,de', 'glide_down:\n        add hl,de')]),
    ('z80', 'the noise\'s tie to the later channel', 'sound.asm',
     [('        jr z,ay_q1\n', ''), ('        jr z,ay_q2\n', '')]),
    ('z80', 'the noise\'s channel\'s tone left on', 'sound.asm',
     [('        and #38\n        or c\n        ld (ay_new+7),a', '        and #38\n        ld (ay_new+7),a')]),
    ('z80', 'END not silencing', 'sound.asm',
     [('        res 7,(ix+S_FLAGS)              ; not), off\n        ld a,(ix+S_OUT)\n        ld c,15\n'
       '        call slot_att_put\n', '        res 7,(ix+S_FLAGS)\n')]),
    ('z80', 'GO restarting the music in the same tick', 'sound.asm',
     [('        djnz read_go_one\n',
       '        djnz read_go_one\n        push ix\n        ld ix,snd_slots\n        ld b,4\nread_go_mut:\n'
       '        push bc\n        bit 7,(ix+S_FLAGS)\n        jr z,read_go_mut_off\n        push ix\n'
       '        pop hl\n        call slot_tick\nread_go_mut_off:\n        ld de,S_SIZE\n        add ix,de\n'
       '        pop bc\n        djnz read_go_mut\n        pop ix\n')]),
    ('z80', 'the title\'s skip by 2', 'sound.asm',
     [("        inc a\n        ld c,a                          ; (1: the title's)",
       '        inc a\n        add a,a\n        ld c,a')]),
    ('z80', 'the unmute-N flag ignored', 'sound.asm',
     [('        ld a,(hl)                       ; unmuted\n', '        ld a,(hl)\n        and 7\n')]),
    ('z80', 'the noise-9 flag ignored', 'sound.asm',
     [('        ld a,9\n        ld (snd_noise),a\nsnd_effect_nine:', 'snd_effect_nine:')]),
    ('z80', 'a reset leaving an effect slot on', 'sound.asm',
     [('        ld b,7\nsnd_reset_one:', '        ld b,4\nsnd_reset_one:')]),
    ('z80', 'quiet writing nothing', 'sound.asm', [('snd_quiet:\n', 'snd_quiet:\n        ret\n')]),
    ('z80', 'R7 not written when only it changed', 'sound.asm',
     [('        jr z,ay_same_6\n', '        jr z,ay_same_7\n')]),
    ('z80', 'CALLT\'s transposition not restored', 'sound.asm',
     [('        ld d,(hl)\n        inc hl\n        ld a,(hl)\n        ld (ix+S_TR),a\n        inc hl\n',
       '        ld d,(hl)\n        inc hl\n        inc hl\n')]),
    ('z80', 'nested repeats sharing a count', 'sound.asm',
     [('        inc (ix+S_RSP)\n        ld c,S_RSTK+1', '        inc (ix+S_RSP)\n        xor a\n        ld c,S_RSTK+1'),
      ('        dec a\n        ld c,S_RSTK\n', '        dec a\n        xor a\n        ld c,S_RSTK\n')]),
    # (each with its own case in the tests)
    ('z80', 'the noise following tone C\'s period\'s low byte only', 'sound.asm',
     [('        ld hl,(ay_new+4)\n        ld a,h\n        or a\n        ld a,31\n        jr nz,ay_noise_set\n        ld a,l\n',
       '        ld hl,(ay_new+4)\n        ld a,l\n')]),
    ('z80', 'a repeat\'s start clearing its count (none kept at a reload)', 'sound.asm',
     [('        ld c,S_RSTK+1\n        call slot_frame\n        ld a,l\n        ld (de),a\n',
       '        ld c,S_RSTK+1\n        call slot_frame\n        dec de\n        xor a\n        ld (de),a\n'
       '        inc de\n        ld a,l\n        ld (de),a\n')]),
    ('z80', 'a reset leaving the repeats\' counts', 'sound.asm',
     [('        ld (ix+S_RSTK),a\n        ld (ix+S_RSTK+3),a\n        ld (ix+S_RSTK+6),a\n        ld (ix+S_RSTK+9),a\n', '')]),
    ('z80', 'a held envelope read on past env_held every 256 ticks', 'sound.asm',
     [('        ld hl,env_held-1                ; env_held taken again every 256 ticks)', '        ld hl,env_held')]),
    ('z80', 'the period\'s cache comparing its low byte only', 'sound.asm',
     [('        jr nz,slot_period_new\n        ld a,h\n        cp (ix+S_OFINE+1)\n        ret z\n', '        ret z\n')]),
    ('z80', 'a read 31 bytes at most', 'sound.asm', [('READ_MAX        equ 32 ', 'READ_MAX        equ 31 ')]),
    # (the drums' rates, the AY period rounded)
    ('z80', 'an effect\'s load clearing the silent bit (its last a rest: a length alone a pitch)', 'sound.asm',
     [('        xor (ix+S_FLAGS)                ; (on, unmuted, no glide; silent as it\n'
       '        and #DF                         ; was: its last a rest, a length alone\n'
       '        xor (ix+S_FLAGS)                ; first a rest again)\n', '')]),
    ('z80', 'a reset not setting the silent bit', 'sound.asm',
     [('        ld (ix+S_FLAGS),#20\n        xor a\n', '        xor a\n        ld (ix+S_FLAGS),a\n')]),
    ('z80', 'a song\'s tone channel loaded not silent (a length alone first: the last song\'s note)', 'sound.asm',
     [('        ld a,#A0|K_TONE                 ; (on, silent: after the reset)', '        ld a,#80|K_TONE')]),
    ('z80', 'a song\'s drums loaded not silent (a length alone first: the last song\'s hit)', 'sound.asm',
     [('        ld a,#A0|K_DRUMS\n', '        ld a,#80|K_DRUMS\n')]),
    ('z80', 'the slots at power-on not silent', 'sound.asm',
     [('        db #20                          ; (off, silent: as after a reset)', '        db #00')]),
    ('z80', 'a hit setting its rate over an effect\'s noise', 'sound.asm',
     [('        cp #80|K_NOISE\n        jr z,hit_set_end\n        ld a,(hl)\n', '        cp #80|K_NOISE\n        ld a,(hl)\n')]),
    ('z80', 'a hit setting its rate while muted', 'sound.asm',
     [('        bit 2,(ix+S_FLAGS)\n        jr nz,hit_set_end\n', '')]),
    ('z80', 'a hit not setting its rate', 'sound.asm',
     [('        ld (snd_noise),a\nhit_set_end:', 'hit_set_end:')]),
    ('z80', 'a length alone on the drums not the hit again', 'sound.asm',
     [('        ld c,(ix+S_FINE)\n        call hit_set\n        jr read_go\n', '        jr read_go\n')]),
    ('z80', 'the AY period not rounded', 'sound.asm',
     [('        jr nc,ay_period_1               ; (its last bit out: a half, up)\n        inc hl\n', '')]),
    ('z80', 'the AY period without -p/16', 'sound.asm',
     [('        or a\n        sbc hl,de\n        ld b,4\nay_period_r:', '        ld b,4\nay_period_r:')]),
    # (the noise following tone C at its AY period 32)
    ('z80', 'the noise following tone C up to 32 (the AY\'s 0)', 'sound.asm',
     [('        cp 32\n        jr c,ay_noise_set\n', '        cp 33\n        jr c,ay_noise_set\n')]),
    ('z80', 'a rest writing the period', 'sound.asm',
     [('        bit 5,a\n        jr nz,read_go_end\n', ''),
      ('        ld a,15\n        ld (de),a\n        ret\nslot_count:',
       '        ld a,15\n        ld (de),a\n        inc hl\n        inc hl\n        ld e,(hl)\n        inc hl\n'
       '        ld d,(hl)\n        inc hl\n        ldi\n        ldi\n        ret\nslot_count:')]),
    # --- its model (ay_model.py) ---
    ('model', 'slot order: the effects first', 'ay_model.py',
     [('        for k in range(SLOTS):\n            s = self.s[k]', '        for k in (4, 5, 6, 0, 1, 2, 3):\n            s = self.s[k]')]),
    ('model', 'a muted slot writing its volume', 'ay_model.py',
     [('        att = self.env_att(s)\n        if s.muted:\n            return', '        att = self.env_att(s)')]),
    ('model', 'the count down off by one', 'ay_model.py', [('        s.count = s.length\n', '        s.count = s.length + 1\n')]),
    ('model', 'a bare length not restarting the envelope', 'ay_model.py',
     [("                return self.event(k, s, s.last or ('r',), a)",
       "                e = (s.env_at, s.env_run, s.env_att)\n"
       "                self.event(k, s, s.last or ('r',), a)\n"
       "                s.env_at, s.env_run, s.env_att = e\n"
       "                return None")]),
    ('model', 'hold advancing', 'ay_model.py',
     [('            s.env_run = 0\n            if x == ENV_STOP:', '            s.env_run = 0 if x == ENV_STOP else 1\n            if x == ENV_STOP:')]),
    ('model', 'the vibrato not reset at a note', 'ay_model.py',
     [('        if s.vib:\n            s.vib_at = s.vib\n', '        if s.vib:\n            s.vib_at = s.vib_at or s.vib\n')]),
    ('model', 'the glide\'s carry at > not >=', 'ay_model.py', [('            if g[3] >= g[4]:', '            if g[3] > g[4]:')]),
    ('model', 'a downward glide\'s sign', 'ay_model.py', [('-1 if d < 0 else 1]', '1]')]),
    ('model', 'the noise\'s tie to the later channel', 'ay_model.py',
     [('            if a > ay[9]:', '            if a >= ay[9]:'), ('            if a > ay[10]:', '            if a >= ay[10]:')]),
    ('model', 'the noise\'s channel\'s tone left on', 'ay_model.py',
     [('            ay[7] = (~(bit << 3) & 0x38) | bit', '            ay[7] = ~(bit << 3) & 0x38')]),
    ('model', 'END not silencing', 'ay_model.py', [("                self.att[s.out] = 15    # (muted or not)\n", '')]),
    ('model', 'GO restarting the music in the same tick', 'ay_model.py',
     [('                    self.s[j].paused = self.s[j].muted = False\n',
       '                    self.s[j].paused = self.s[j].muted = False\n'
       '                for j in range(4):\n                    if self.s[j].on:\n'
       '                        self.slot_tick(j, self.s[j])\n')]),
    ('model', 'the title\'s skip by 2', 'ay_model.py', [('                s.ptr += 1          # (past its countdown)', '                s.ptr += 2')]),
    ('model', 'the unmute-N flag ignored', 'ay_model.py',
     [('        for k in range(4):\n            if unmute & 1 << k:', '        for k in range(3):\n            if unmute & 1 << k:')]),
    ('model', 'the noise-9 flag ignored', 'ay_model.py', [('        if flags & 1:\n', '        if False:\n')]),
    ('model', 'a reset leaving an effect slot on', 'ay_model.py',
     [('    def reset(self):\n        self.s = [Slot() for _ in range(SLOTS)]',
       '    def reset(self):\n        self.s = [Slot() for _ in range(4)] + self.s[4:]')]),
    ('model', 'quiet writing nothing', 'ay_model.py',
     [('        self.att = [15, 15, 15, 15]\n        self.flush()\n', '        pass\n')]),
    ('model', 'CALLT\'s transposition not restored', 'ay_model.py',
     [('                s.ptr, s.tr, s.rsp = s.cstk[s.csp]', '                s.ptr, _, s.rsp = s.cstk[s.csp]')]),
    ('model', 'nested repeats sharing a count', 'ay_model.py',
     [('                s.rstk[s.rsp][1] = s.ptr', '                s.rstk[0][1] = s.ptr'),
      ('                f = s.rstk[s.rsp - 1]', '                f = s.rstk[0]')]),
    ('model', 'an effect\'s reload clearing its repeats\' counts', 'ay_model.py',
     [('            s.rsp = s.csp = 0       # (the repeats\' counts kept: a restarted effect\'s)\n',
       '            s.rsp = s.csp = 0\n            for f in s.rstk:\n                f[0] = 0\n')]),
    ('model', 'a repeat\'s start taking its count there', 'ay_model.py',
     [('                s.rstk[s.rsp][1] = s.ptr\n', '                s.rstk[s.rsp] = [0, s.ptr]\n')]),
    ('model', 'a call keeping the depth (the phrase\'s depth byte skipped)', 'ay_model.py',
     [('                s.rsp = m[s.ptr]\n                s.ptr += 1\n', '                s.ptr += 1\n')]),
    ('model', 'a hit setting its rate while muted', 'ay_model.py',
     [('            if not s.muted and not (fx.on', '            if not (fx.on')]),
    ('model', 'a hit setting its rate over an effect\'s noise', 'ay_model.py',
     [('            if not s.muted and not (fx.on and fx.kind == NOISE):',
       '            if not s.muted:')]),
    ('model', 'a hit not setting its rate', 'ay_model.py',
     [('            if not s.muted and not (fx.on and fx.kind == NOISE):',
       '            if False:')]),
    ('model', 'the AY period not rounded', 'ay_model.py',
     [('    return (q >> 4) + (q >> 3 & 1) or 1', '    return (q >> 4) or 1')]),
    ('model', 'the noise following tone C up to 32 (the AY\'s 0)', 'ay_model.py',
     [('        ay[6] = min(self.per[2], 31) if self.noise == FOLLOW else self.noise',
       '        ay[6] = (self.per[2] if self.per[2] <= 32 else 31) if self.noise == FOLLOW else self.noise')]),
    ('model', 'a rest writing the period', 'ay_model.py',
     [('        if s.fine == 0:\n            if not s.muted:\n                self.att[s.out] = 15\n',
       '        if s.fine == 0:\n            if not s.muted:\n                self.att[s.out] = 15\n'
       '                self.per[2 if s.kind == NOISE else s.out] = ay_period(s.vib_val & 0xFFFF)\n')]),
    # --- the back end (music.py; ay_model.py's data) ---
    ('compiler', 'the loop\'s instrument not set again', 'music.py',
     [("        if c == 'N' and song.effect is None or at is None:\n            return\n        seen = set()\n"
       "        for n in in_order(song, nodes[at + 1:]):\n            if n[0] == 'note':\n                break\n"
       "            seen.add(n[0])\n        else:\n            return\n        if 'inst' in seen:\n            return\n"
       "        st = {}\n        timeline(song, c, st)\n        (name, vol), now = st['loop'], song.instruments[st['inst']]\n"
       "        inst = song.instruments[name]\n        if self.iv(inst)",
       "        return\n        seen = set()\n"
       "        for n in in_order(song, nodes[at + 1:]):\n            if n[0] == 'note':\n                break\n"
       "            seen.add(n[0])\n        else:\n            return\n        if 'inst' in seen:\n            return\n"
       "        st = {}\n        timeline(song, c, st)\n        (name, vol), now = st['loop'], song.instruments[st['inst']]\n"
       "        inst = song.instruments[name]\n        if self.iv(inst)")]),
    ('compiler', 'a shared channel\'s header instrument', 'music.py',
     [('                inst = song.instruments[name or lead] if name or lead else None\n                data, trans = x,',
       '                inst = song.instruments[lead] if lead else None\n                data, trans = x,')]),
    ('compiler', 'the glide target\'s transposition', 'music.py', [('            o.db(0xFA, t)', '            o.db(0xFA, t + self.song.transpose)')]),
    ('compiler', 'the drum index off by one', 'music.py', [('        return self.drums.index(key) + 1', '        return self.drums.index(key)')]),
    ('compiler', 'a race song without COUNTDOWN', 'music.py',
     [("                o.db(0xFB)              # (the race: the countdown first; the title's $8E-$90 skip it)",
       '                pass')]),
    ('compiler', 'a repeat count off by one', 'music.py', [('                o.db(0xF5, node[2])', '                o.db(0xF5, node[2] + 1)')]),
    ('compiler', 'CALLT\'s sign', 'music.py', [('                    o.db(0xF8, node[2])', '                    o.db(0xF8, -node[2])')]),
    ('compiler', 'the noise-note table off by one', 'music.py',
     [('        b, t = ((self.tables.noise_fine(x - NOISE_BASE) if noise else x) if x is not None else None',
       '        b, t = ((self.tables.noise_fine(x - NOISE_BASE + 1) or self.tables.noise_fine(x - NOISE_BASE) '
       'if noise else x) if x is not None else None')]),
    ('compiler', 'the drums\' rates left out of their entries', 'music.py',
     [("False), d.vol, d.rate)", "False), d.vol, 0)")]),
    ('compiler', 'a ramp rounded down', 'music.py',
     [("            out += [seg_round(a + (b - a) * i / (n - 1)) for i in range(n)]",
       "            out += [int(a + (b - a) * i / (n - 1)) for i in range(n)]")]),
    ('compiler', 'a swing\'s period not moving', 'music.py',
     [("                ph += 1 / (p1 + (p2 - p1) * t)", "                ph += 1 / p1")]),
    ('compiler', 'a centred swing down first', 'music.py',
     [("                    out.append(seg_round(far * tri))", "                    out.append(seg_round(-far * tri))")]),
    ('compiler', 'A4 436.9 Hz', 'music.py', [("OURS_A4 = 440.0\n", "OURS_A4 = 436.9\n")]),
    ('compiler', 'A440\'s periods the nearest fine, not the AY\'s nearest', 'music.py',
     [("    want = 1e6 / 16 / hz                # (the AY's 1 MHz / 16)\n",
       "    want = 1e6 / 16 / hz                # (the AY's 1 MHz / 16)\n    return int(exact + 0.5)\n")]),
    ('compiler', 'an envelope\'s run off by one', 'ay_model.py',
     [('        return bytes((n - 1) << 4 | v for v, n in body) + bytes(tail)',
       '        return bytes(min(n, 14) << 4 | v for v, n in body) + bytes(tail)'),
      ('    return bytes((n - 1) << 4 | v for v, n in head + loop)', '    return bytes(min(n, 14) << 4 | v for v, n in head + loop)')]),
]


def mutate(text, change):
    if callable(change):
        new = change(text)
        assert new != text
        return new
    for old, new in change:
        n = text.count(old)
        if n != 1:
            raise SystemExit(f'sound_mutants.py: {old!r} {n} times, not once')
        text = text.replace(old, new)
    return text


def music_args():
    """make's songs and effects (build/native/music.txt), as sound_test.py
    takes them."""
    return [f'--song={w}' for w in open(os.path.join(NB, 'music.txt')).read().split()]


def run(cmd, cwd=REPO):
    """-> None if it passed, else its last words."""
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return 'timed out'
    if p.returncode == 0:
        return None
    lines = (p.stdout + p.stderr).strip().splitlines() or [f'exit {p.returncode}']
    return lines[-1][:160]


def as_module(src, name, script, *args):
    return [sys.executable, '-c', RUN_AS, HERE, name, src, os.path.join(HERE, script), *args]


def test_z80(tmp, text):
    """The driver assembled from text onto a copy of the disc -> sound_test.py --fast's words."""
    open(os.path.join(tmp, 'sound.asm'), 'w').write(text)
    p = subprocess.run(['rasm', 'sound.asm', '-I', os.path.join(REPO, 'src', 'native'), '-I', NB,
                        '-ob', 'sound.bin', '-s', '-os', 'sound.sym'], cwd=tmp, capture_output=True, text=True)
    if p.returncode or not os.path.exists(os.path.join(tmp, 'sound.bin')):
        raise SystemExit(f'sound_mutants.py: rasm refuses it: {(p.stdout + p.stderr).strip()[-300:]}')
    for c in (0x81, 0x82, 0x83):                # (sound_test.py's: beside sound.sym)
        shutil.copy(os.path.join(NB, f'song_{c:02x}.bin'), tmp)
    dsk = os.path.join(tmp, 'crosscountry.dsk')
    open(dsk, 'wb').write(over(open(DSK, 'rb').read(), open(os.path.join(tmp, 'sound.bin'), 'rb').read()))
    return [('sound_test.py --fast', [sys.executable, os.path.join(HERE, 'sound_test.py'), dsk,
                                      os.path.join(NB, 'core.sym'), os.path.join(tmp, 'sound.sym'), '600',
                                      *music_args(), '--fast'])]


def tests(kind, tmp, fname, text):
    """The fast subset a kind of mutant must fail: [(its name, its command)]."""
    if kind == 'z80':
        return test_z80(tmp, text)
    src = os.path.join(tmp, fname)
    open(src, 'w').write(text)
    name = fname[:-3]
    equiv = ('sound_equiv.py --fast', as_module(src, name, 'sound_equiv.py', '--fast'))
    if kind == 'model':
        return [equiv, ('sound_test.py --fast', as_module(src, name, 'sound_test.py', DSK, os.path.join(NB, 'core.sym'),
                                                          os.path.join(NB, 'sound.sym'), '600', *music_args(),
                                                          '--fast'))]
    return [('music_test.py --fast', as_module(src, name, 'music_test.py', '--fast')), equiv]


def source(fname):
    return ASM if fname == 'sound.asm' else os.path.join(HERE, fname)


def trial(m):
    """A mutant -> (it, None: survived, else (the test that caught it, its words))."""
    kind, what, fname, change = m[:4]
    with tempfile.TemporaryDirectory() as tmp:
        text = open(source(fname)).read()
        if change is not None:
            text = mutate(text, change)
        for name, cmd in tests(kind, tmp, fname, text):
            words = run(cmd)
            if words is not None:
                return m, (name, words)
    return m, None


def main(argv):
    only = next((a[7:].split(',') for a in argv if a.startswith('--only=')), None)
    jobs = next((int(a[2:]) for a in argv if a.startswith('-j')), max(1, (os.cpu_count() or 2) // 2))
    if '--list' in argv:
        for m in MUTANTS:
            print(f'{m[0]:9} {m[1]} ({m[2]})')
        return
    for p in (DSK, os.path.join(NB, 'sound.sym')):
        if not os.path.exists(p):
            raise SystemExit(f'sound_mutants.py: no {p} (make build/crosscountry.dsk first)')
    todo = [m for m in MUTANTS if only is None or any(w in m[1] for w in only)]
    # (each fname's fast subset as it is first: all must pass)
    controls = [(kind, '(none: as it is)', f, None) for kind, f in
                sorted({(m[0], m[2]) for m in todo})]
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        for (kind, _, fname, _), got in pool.map(trial, controls):
            if got is not None:
                raise SystemExit(f'sound_mutants.py: {kind} ({fname}) as it is fails {got[0]}: {got[1]}')
        print(f'as it is: {", ".join(sorted({n for c in controls for n in test_names(c)}))} pass')
        survived = 0
        for m, got in pool.map(trial, todo):
            kind, what, fname = m[:3]
            if got is None:
                survived += 1
                print(f'  SURVIVED  {kind:9} {what}', flush=True)
            else:
                print(f'  caught    {kind:9} {what}: {got[0]}: {got[1]}', flush=True)
    print(f'sound_mutants.py: {len(todo) - survived} of {len(todo)} caught')
    if survived:
        raise SystemExit(1)


def test_names(m):
    kind = m[0]
    return ['sound_test.py --fast'] if kind == 'z80' else \
        ['sound_equiv.py --fast', 'sound_test.py --fast'] if kind == 'model' else \
        ['music_test.py --fast', 'sound_equiv.py --fast']


if __name__ == '__main__':
    main(sys.argv[1:])
