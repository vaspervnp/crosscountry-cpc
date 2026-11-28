"""The headless CPC emulator (tools/cpcemu's cpc.py, as make builds it into
build/cpcemu, or CPCEMU_DIR's: another directory with a cpc.py, its library
and roms/) on the debugging build of its library (cpcdbg.c, make
tools/cpcdbg/libcpcdbg.so).

    from cpcdbg import CPC
    c = CPC()
    c.run_until(0x0038, 20000)      # True if an instruction at &0038 started
    c.trace()                       # the last 256 instruction starts

Two machines in one process each keep their own tick state (cpcdbg.c
tick_switch: saved when another machine ticks, put back when this one
ticks again), but what the readers read is the process's: trace() and
the write log's pc hold the machine that ticked last, so a machine's are
read right after its own run (as every tool does); count() and ticks() are
sums over every machine's ticks, a difference across one machine's own run
that machine's (as Flow.next's budget takes ticks()).
"""
import ctypes
import os
import sys

sys.path.insert(0, os.environ.get('CPCEMU_DIR', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..',
                                                             'build', 'cpcemu')))
import cpc  # noqa: E402

LIB = ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'libcpcdbg.so'))
cpc._lib = cpc._bind(LIB)           # every CPC method now runs on this build
LIB.cpcdbg_run_until.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_uint32]
LIB.cpcdbg_run_until.restype = ctypes.c_int
LIB.cpcdbg_run_until2.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_uint32]
LIB.cpcdbg_run_until2.restype = ctypes.c_int
LIB.cpcdbg_trace.argtypes = [ctypes.POINTER(ctypes.c_uint16)]
LIB.cpcdbg_count.restype = ctypes.c_uint64
LIB.cpcdbg_ticks.restype = ctypes.c_uint64
LIB.cpcdbg_regs.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint16)]
LIB.cpcdbg_ram_config.argtypes = [ctypes.c_void_p]
LIB.cpcdbg_fixed_r.argtypes = [ctypes.c_int]
LIB.cpcdbg_r_read.argtypes = [ctypes.c_int]
LIB.cpcdbg_profile_from.argtypes = [ctypes.c_int]
LIB.cpcdbg_watch.argtypes = [ctypes.c_int, ctypes.c_int]
LIB.cpcdbg_hits.argtypes = [ctypes.c_int]
LIB.cpcdbg_hits.restype = ctypes.c_uint32
LIB.cpcdbg_ei_hits.argtypes = [ctypes.c_int]
LIB.cpcdbg_ei_hits.restype = ctypes.c_uint32
LIB.cpcdbg_profile.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
LIB.cpcdbg_write_watch.argtypes = [ctypes.c_int, ctypes.c_int]
LIB.cpcdbg_di_stats.argtypes = [ctypes.POINTER(ctypes.c_uint64)]
LIB.cpcdbg_iff1.argtypes = [ctypes.c_void_p]
LIB.cpcdbg_sp_min.restype = ctypes.c_uint16
LIB.cpcemu_fdc_timed.argtypes = [ctypes.c_void_p, ctypes.c_int]
LIB.cpcdbg_break.argtypes = [ctypes.c_int, ctypes.c_int]
LIB.cpcdbg_forget.argtypes = [ctypes.c_void_p]


class CPC(cpc.CPC):
    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        if os.environ.get('CPC_FDC_TIMED'):     # (any test with the disc's
            self.fdc_timed(True)                # timing: fdc_timed)
        if os.environ.get('CPC_CRTC_TYPE'):     # (any test on another CRTC:
            self.crtc_type = int(os.environ['CPC_CRTC_TYPE'])   # 0, 1, 2)

    def __del__(self):
        """The machine's own tick state forgotten (cpcdbg.c tick_switch:
        a machine freed, another may come at its address), then freed."""
        if getattr(self, '_h', None):
            LIB.cpcdbg_forget(self._h)
        super().__del__()

    def run_until(self, pc, us):
        """Run at most us microseconds, until an instruction at pc (None:
        never; or a pair: at either, trace()[-1] says which) starts."""
        if isinstance(pc, tuple):
            return bool(LIB.cpcdbg_run_until2(self._h, pc[0], pc[1], us))
        return bool(LIB.cpcdbg_run_until(self._h, -1 if pc is None else pc, us))

    def brk(self, pc, on=True):
        """A break mark at pc: run_until stops there too (trace()[-1])."""
        LIB.cpcdbg_break(pc, int(on))

    def trace(self):
        buf = (ctypes.c_uint16 * 256)()
        LIB.cpcdbg_trace(buf)
        return list(buf)

    def count(self):
        return LIB.cpcdbg_count()

    def ticks(self):
        """CPU clock ticks so far (4 MHz: 4 a NOP)."""
        return LIB.cpcdbg_ticks()

    def regs(self):
        buf = (ctypes.c_uint16 * 8)()
        LIB.cpcdbg_regs(self._h, buf)
        return dict(zip(('af', 'bc', 'de', 'hl', 'ix', 'iy', 'sp', 'pc'), buf))

    def fixed_r(self, on=True, r=2):
        """Clear R at every ld a,r (deterministic random numbers): it reads
        2, or r."""
        LIB.cpcdbg_fixed_r(int(on))
        LIB.cpcdbg_r_read(r)

    def watch(self, i, pc):
        """Count the instructions started at pc (in slot i, 0-3)."""
        LIB.cpcdbg_watch(i, -1 if pc is None else pc)

    def hits(self, i):
        return LIB.cpcdbg_hits(i)

    def ei_hits(self, i):
        """Of hits(i), those started with the interrupts on (IFF1)."""
        return LIB.cpcdbg_ei_hits(i)

    def write_watch(self, lo, hi=None):
        """Log the writes to lo-hi (lo None: off)."""
        LIB.cpcdbg_write_watch(-1 if lo is None else lo, -1 if lo is None else lo if hi is None else hi)

    def writes(self):
        """The last 64 writes logged, oldest first: (pc, address, value)."""
        out = (ctypes.c_uint32 * 64)()
        val = (ctypes.c_uint8 * 64)()
        n = LIB.cpcdbg_writes(out, val)
        return [(out[i] >> 16, out[i] & 0xFFFF, val[i]) for i in range(n)]

    def fdc_timed(self, on=True):
        """The floppy controller's timing on (a turn 200 ms, a byte 32 us,
        overruns, seeks) or off (everything at once: the default)."""
        LIB.cpcemu_fdc_timed(self._h, int(on))

    def di_stats(self):
        """Since the last call: the longest stretch with interrupts off, and
        those longer than an interrupt's period (3.3 ms): their number and
        ticks."""
        out = (ctypes.c_uint64 * 3)()
        LIB.cpcdbg_di_stats(out)
        return tuple(out)

    def iff1(self):
        """The interrupts on (IFF1) now."""
        return LIB.cpcdbg_iff1(self._h)

    def sp_min(self):
        """The lowest stack pointer (above &3000) since the last call."""
        return LIB.cpcdbg_sp_min()

    def profile(self, on=True):
        """Cost profile on (from zero) or off: per address the ticks of the
        instructions started there and how often one did (profile_take)."""
        if on:
            self._pt = (ctypes.c_uint32 * 65536)()
            self._ps = (ctypes.c_uint32 * 65536)()
            LIB.cpcdbg_profile(self._pt, self._ps)
        else:
            LIB.cpcdbg_profile(None, None)

    def profile_banked(self, start=None):
        """As profile, &4000-&7FFF's apart by the bank there: index
        bank * 64K + address (0: base 1, 1-4: C4-C7); start: nothing
        counted until an instruction starts there in RAM (a game's entry,
        the boot's ROMs and loader not counted)."""
        self._pt = (ctypes.c_uint32 * (5 * 65536))()
        self._ps = (ctypes.c_uint32 * (5 * 65536))()
        LIB.cpcdbg_profile_banked(self._pt, self._ps)
        LIB.cpcdbg_profile_from(-1 if start is None else start)

    def profile_take(self):
        return list(self._pt), list(self._ps)

    def keep_shadow(self, enter, leave):
        """Keep the shadow registers across the code from enter to leave
        (enter None: off), as if it saved them."""
        LIB.cpcdbg_keep_shadow(-1 if enter is None else enter, -1 if leave is None else leave)

    def ram_config(self):
        return LIB.cpcdbg_ram_config(self._h)

    def extra_bank(self, k):
        return ctypes.string_at(cpc._lib.cpcemu_ram_ptr(self._h, 4 + k), 0x4000)

    def write_extra_bank(self, k, data):
        assert len(data) == 0x4000
        ctypes.memmove(cpc._lib.cpcemu_ram_ptr(self._h, 4 + k), bytes(data), 0x4000)
