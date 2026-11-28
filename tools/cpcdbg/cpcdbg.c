// The headless CPC emulator (tools/cpcemu/cpcheadless.c, on chips with
// tools/cpcemu/chips_fdc_timing.patch: the floppy controller's timing,
// cpcemu_fdc_timed, off by default) with debugging added:
// run until an instruction at a given address starts, and a trace of the
// last 256 instruction starts.  Python: tools/cpcdbg/cpcdbg.py.
#include "cpcheadless.c"

typedef struct {
    int stop_pc, stop_pc2;      // -1: no breakpoint
    bool stopped;
    bool after_prefix;
    uint16_t trace[256];
    uint8_t ti;
    uint64_t count;             // instructions started
    uint64_t ticks;             // CPU clock ticks (4 MHz: 4 a NOP)
    bool in_fetch;              // the last tick was an opcode fetch (wait states
                                // stretch one over several ticks)
    bool fixed_r;               // set R at every ld a,r (comparisons) ...
    uint8_t r_at;               // ... to this at its ED's fetch (0: it reads 2)
    int watch[4];               // addresses counted (-1: none) ...
    uint32_t hits[4];           // ... how often an instruction there started
    uint32_t ei_hits[4];        // ... of them with the interrupts on (IFF1)
    int wlo, whi;               // writes logged to wlo-whi (-1: none) ...
    uint32_t wlog[64];          // ... pc << 16 | address, value in wval
    uint8_t wval[64];
    uint8_t wi;
    uint16_t pc;                // the instruction started last
} dbg_t;
static dbg_t dbg = { .stop_pc = -1, .stop_pc2 = -1, .watch = { -1, -1, -1, -1 }, .wlo = -1, .whi = -1 };

// comparisons: the shadow registers kept across the code from shadow_in to
// shadow_out (the frame interrupt handler; -1: off), as if it saved them
static int shadow_in = -1, shadow_out = -1;
static uint16_t shadow[8][4];
static int shadow_n;

static void shadow_at(z80_t* c, uint16_t a) {
    if (a == shadow_in && shadow_n < 8) {
        uint16_t* r = shadow[shadow_n++];
        r[0] = c->af2; r[1] = c->bc2; r[2] = c->de2; r[3] = c->hl2;
    } else if (a == shadow_out && shadow_n > 0) {
        uint16_t* r = shadow[--shadow_n];
        c->af2 = r[0]; c->bc2 = r[1]; c->de2 = r[2]; c->hl2 = r[3];
    }
}

void cpcdbg_keep_shadow(int in, int out) { shadow_in = in; shadow_out = out; shadow_n = 0; }

// a cost profile (off: NULL): per address, the ticks of the instructions
// started there, and how often one did
// (banked: the arrays 5 x 64K, &4000-&7FFF's by the bank there: base 1,
// then C4-C7)
static uint32_t* prof_ticks;
static uint32_t* prof_starts;
static int prof_banked;
static uint32_t prof_at;            // the instruction started last's index (an
                                    // interrupt's response: its handler's)
static int resume_pc = -1;          // an interrupt's return (-1: none), its stack,
static uint16_t resume_sp;          // the fetch's waits as the interrupted one left
static int resume_waits;            // them, the resumed one's waits the interrupt's
static int resume_extra;
static uint32_t seq_prev, seq_back[2];  // the gate array's sequencer after the last ticks
static int prof_from = -1;          // >= 0: nothing counted until an instruction
                                    // starts there in RAM (not a ROM paged in)

void cpcdbg_profile(uint32_t* ticks, uint32_t* starts) { prof_ticks = ticks; prof_starts = starts; prof_banked = 0; prof_from = -1; }
void cpcdbg_profile_banked(uint32_t* ticks, uint32_t* starts) { prof_ticks = ticks; prof_starts = starts; prof_banked = 1; prof_from = -1; }
// the profile counting from the first instruction started at pc in RAM on
// (a game's entry: not the firmware's, BASIC's or AMSDOS's code that ran at
// its addresses before, in a ROM)
void cpcdbg_profile_from(int pc) { prof_from = pc; }

static bool rom_at(emu_t* e, uint16_t a) {
    uint8_t cfg = e->cpc.ga.regs.config;
    return (a < 0x4000 && !(cfg & AM40010_CONFIG_LROMEN)) || (a >= 0xC000 && !(cfg & AM40010_CONFIG_HROMEN));
}

// the stretches with interrupts off: the longest, and those longer than an
// interrupt's period (3.3 ms: one lost at least), their number and ticks
static uint64_t di_run, di_max, di_long_n, di_long_ticks;
#define DI_LONG (4000000 / 300)

// the lowest stack pointer seen at an instruction's start (above lo)
static uint16_t sp_min = 0xFFFF, sp_lo = 0x3000;
uint16_t cpcdbg_sp_min(void) { uint16_t v = sp_min; sp_min = 0xFFFF; return v; }

// break marks: an instruction starting at a marked address stops the run
// as run_until's pc does (trace()'s last says where: tools/native/disc_test.py)
static uint8_t brk_mark[65536];
void cpcdbg_break(int pc, int on) { brk_mark[pc & 0xFFFF] = (uint8_t)(on != 0); }

void cpcdbg_di_stats(uint64_t* out) {
    out[0] = di_max; out[1] = di_long_n; out[2] = di_long_ticks;
    di_max = di_long_n = di_long_ticks = 0;
}
int cpcdbg_iff1(void* h) { return ((emu_t*)h)->cpc.cpu.iff1; }

// each machine's own state between its ticks (a process may drive two:
// the game's and the reference's, tools/native/reference.py):
// what the last tick left (an opcode fetch's wait states, a prefix), the
// instruction it is in, the trace, the profile's resume and the sequencer's
// ticks, an interrupts-off stretch, the shadow registers kept; saved when
// another machine ticks, put back when this one ticks again.  A machine
// not saved goes on with the state as it is, as when it is the
// process's only one (a tool that drives one at a time boots the next
// while the last is dropped), and is forgotten when freed (cpcdbg_forget,
// cpcdbg.py's CPC): so a run on one machine alone is unchanged by the
// saving.  The stop, R's fix, the watches and the write log stay the
// process's: each run sets those it uses before it starts.
typedef struct {
    void* h;                            // NULL: a free slot
    bool after_prefix, in_fetch;
    uint16_t pc, trace[256];
    uint8_t ti;
    uint32_t prof_at, seq_prev, seq_back[2];
    int resume_pc, resume_waits, resume_extra;
    uint16_t resume_sp;
    uint64_t di_run;
    uint16_t shadow[8][4];
    int shadow_n;
} tick_state_t;
#define MACHINES 8
static tick_state_t saved[MACHINES];
static void* ticking;                   // the machine whose state the globals hold

static tick_state_t* slot_of(void* h) {
    for (int i = 0; i < MACHINES; i++)
        if (saved[i].h == h) return &saved[i];
    return NULL;
}

static void tick_switch(void* h) {
    if (ticking) {
        tick_state_t* s = slot_of(ticking);
        if (!s) s = slot_of(NULL);      // (none free: not saved)
        if (s) {
            s->h = ticking;
            s->after_prefix = dbg.after_prefix; s->in_fetch = dbg.in_fetch;
            s->pc = dbg.pc; memcpy(s->trace, dbg.trace, sizeof dbg.trace); s->ti = dbg.ti;
            s->prof_at = prof_at; s->seq_prev = seq_prev; s->seq_back[0] = seq_back[0]; s->seq_back[1] = seq_back[1];
            s->resume_pc = resume_pc; s->resume_waits = resume_waits; s->resume_extra = resume_extra;
            s->resume_sp = resume_sp;
            s->di_run = di_run;
            memcpy(s->shadow, shadow, sizeof shadow); s->shadow_n = shadow_n;
        }
    }
    tick_state_t* s = slot_of(h);
    if (s) {
        dbg.after_prefix = s->after_prefix; dbg.in_fetch = s->in_fetch;
        dbg.pc = s->pc; memcpy(dbg.trace, s->trace, sizeof dbg.trace); dbg.ti = s->ti;
        prof_at = s->prof_at; seq_prev = s->seq_prev; seq_back[0] = s->seq_back[0]; seq_back[1] = s->seq_back[1];
        resume_pc = s->resume_pc; resume_waits = s->resume_waits; resume_extra = s->resume_extra;
        resume_sp = s->resume_sp;
        di_run = s->di_run;
        memcpy(shadow, s->shadow, sizeof shadow); shadow_n = s->shadow_n;
        s->h = NULL;
    }
    ticking = h;
}

void cpcdbg_forget(void* h) {
    tick_state_t* s = slot_of(h);
    if (s) s->h = NULL;
    if (ticking == h) ticking = NULL;
}

static void dbg_tick(void* user_data, uint64_t pins) {
    emu_t* e = (emu_t*)user_data;
    if (user_data != ticking) tick_switch(user_data);
    dbg.ticks++;
    if (!e->cpc.cpu.iff1) {
        di_run++;
    } else if (di_run) {
        if (di_run > di_max) di_max = di_run;
        if (di_run > DI_LONG) { di_long_n++; di_long_ticks += di_run; }
        di_run = 0;
    }
    // an interrupt's cost charged to its handler (IM 1's #0038, the game's
    // and the firmware's), none to the instructions around it, each of
    // which is charged as when no interrupt comes: its response, from its
    // first tick (the one before the acknowledge, M1 with IORQ) through the
    // return's push to the handler's first fetch, not the instruction it
    // came after's (whose last tick is the next fetch's first, as ever);
    // and the instruction it returns to, whose fetch waits for the gate
    // array's free tick (its sequencer reset at the acknowledge) as many
    // ticks as the handler's last left it, not the interrupted one: the
    // difference the handler's too (IM 2's vector isn't known till later:
    // its response stays the instruction's)
    uint32_t seq = e->cpc.ga.seq_tick_count;
    bool counting = prof_ticks && prof_from < 0;
    seq_back[1] = seq_back[0];              // (the sequencer after the last two ticks before this)
    seq_back[0] = seq_prev;
    seq_prev = seq;
    if ((pins & (Z80_M1 | Z80_IORQ)) == (Z80_M1 | Z80_IORQ) && e->cpc.cpu.im != 2) {
        if (counting && prof_ticks[prof_at]) {
            prof_ticks[prof_at]--;          // (the response's first tick)
            prof_ticks[0x0038]++;
        }
        prof_at = 0x0038;
        resume_pc = e->cpc.cpu.pc;          // (the return: where and with what stack)
        resume_sp = e->cpc.cpu.sp;
        resume_waits = (4 - (int)(seq_back[1] & 3)) & 3;    // (after the interrupted one's last tick)
    }
    uint32_t at = prof_at;
    if (resume_extra > 0 && e->cpc.cpu.step == Z80_M1_T2) {
        at = 0x0038;                        // (a wait the interrupt caused)
        resume_extra--;
    } else {
        resume_extra = 0;
    }
    if (counting) prof_ticks[at]++;
    if ((pins & (Z80_MREQ | Z80_WR)) == (Z80_MREQ | Z80_WR)) {
        int wa = Z80_GET_ADDR(pins);
        if (wa >= dbg.wlo && wa <= dbg.whi) {
            dbg.wlog[dbg.wi & 63] = (uint32_t)dbg.pc << 16 | (uint32_t)wa;
            dbg.wval[dbg.wi & 63] = Z80_GET_DATA(pins);
            dbg.wi++;
        }
    }
    bool fetch = (pins & (Z80_M1 | Z80_MREQ | Z80_RD)) == (Z80_M1 | Z80_MREQ | Z80_RD);
    bool first = fetch && !dbg.in_fetch;
    dbg.in_fetch = fetch;
    if (!first) return;
    uint16_t a = Z80_GET_ADDR(pins);
    uint8_t v = Z80_GET_DATA(pins);
    if (!dbg.after_prefix) {
        if (dbg.fixed_r && v == 0xED && mem_rd(&e->cpc.mem, (uint16_t)(a + 1)) == 0x5F)
            e->cpc.cpu.r = dbg.r_at;
        dbg.trace[dbg.ti++] = a;
        if (e->cpc.cpu.sp < sp_min && e->cpc.cpu.sp > sp_lo) sp_min = e->cpc.cpu.sp;
        dbg.pc = a;
        prof_at = a;
        if (prof_banked && a >= 0x4000 && a < 0x8000) {
            int rc = e->cpc.ga.ram_config & 7;
            prof_at += 0x10000u * (rc >= 4 ? rc - 3 : 0);
        }
        if (prof_from == a && !rom_at(e, a)) prof_from = -1;
        if (prof_starts && prof_from < 0) prof_starts[prof_at]++;
        // (the return known by its place and stack alone: a handler that
        // returns elsewhere, as disc_test.py's stubs do, leaves it armed till
        // a later fetch there with that stack, which then moves up to 3 of
        // the interrupt's ticks to it or back; no profiled run has a stub)
        if (a == resume_pc && e->cpc.cpu.sp == resume_sp) {
            int d = ((4 - (int)(seq & 3)) & 3) - resume_waits;  // (its fetch's waits, less its usual)
            if (d > 0) {
                resume_extra = d;
            } else if (d < 0 && counting && prof_ticks[0x0038] >= (uint32_t)-d) {
                prof_ticks[0x0038] -= (uint32_t)-d;
                prof_ticks[prof_at] += (uint32_t)-d;
            }
            resume_pc = -1;
        }
        if (shadow_in >= 0) shadow_at(&e->cpc.cpu, a);
        dbg.count++;
        if (a == dbg.stop_pc || a == dbg.stop_pc2 || brk_mark[a]) dbg.stopped = true;
        for (int i = 0; i < 4; i++)
            if (a == dbg.watch[i]) {
                dbg.hits[i]++;
                if (e->cpc.cpu.iff1) dbg.ei_hits[i]++;
            }
    }
    dbg.after_prefix = !dbg.after_prefix && (v == 0xCB || v == 0xDD || v == 0xED || v == 0xFD);
}

// run at most us microseconds; stop when an instruction at pc or pc2
// starts (< 0: never).  Returns 1 if it stopped there (the trace's last).
int cpcdbg_run_until2(void* h, int pc, int pc2, uint32_t us) {
    emu_t* e = (emu_t*)h;
    dbg.stop_pc = pc;
    dbg.stop_pc2 = pc2;
    dbg.stopped = false;
    e->cpc.debug.callback.func = dbg_tick;
    e->cpc.debug.callback.user_data = e;
    e->cpc.debug.stopped = &dbg.stopped;
    cpc_exec(&e->cpc, us);
    return dbg.stopped;
}

int cpcdbg_run_until(void* h, int pc, uint32_t us) { return cpcdbg_run_until2(h, pc, -1, us); }

// the last 256 instruction starts, oldest first
void cpcdbg_trace(uint16_t* out) {
    for (int i = 0; i < 256; i++) out[i] = dbg.trace[(uint8_t)(dbg.ti + i)];
}

uint64_t cpcdbg_count(void) { return dbg.count; }
uint64_t cpcdbg_ticks(void) { return dbg.ticks; }

// clear R at the start of every ld a,r, so that the game's random numbers
// don't depend on timing (for runs compared with one another); it reads 2
// (two refreshes, the ED's and its own), or v after cpcdbg_r_read(v) (R's
// bit 7 kept by the refreshes)
void cpcdbg_fixed_r(int on) { dbg.fixed_r = on; }
void cpcdbg_r_read(int v) { dbg.r_at = (uint8_t)((v & 0x80) | ((v - 2) & 0x7F)); }

// count the instructions started at pc in slot i (pc < 0: off), and those
// of them started with the interrupts on (IFF1)
void cpcdbg_watch(int i, int pc) { dbg.watch[i & 3] = pc; dbg.hits[i & 3] = 0; dbg.ei_hits[i & 3] = 0; }
uint32_t cpcdbg_hits(int i) { return dbg.hits[i & 3]; }
uint32_t cpcdbg_ei_hits(int i) { return dbg.ei_hits[i & 3]; }

// log the writes to lo-hi (lo < 0: none): the last 64, oldest first, as
// pc << 16 | address and the value
void cpcdbg_write_watch(int lo, int hi) { dbg.wlo = lo; dbg.whi = hi; dbg.wi = 0; }
int cpcdbg_writes(uint32_t* out, uint8_t* val) {
    int n = dbg.wi < 64 ? dbg.wi : 64;
    for (int i = 0; i < n; i++) {
        int k = (uint8_t)(dbg.wi - n + i) & 63;
        out[i] = dbg.wlog[k];
        val[i] = dbg.wval[k];
    }
    return n;
}

// CPU registers: af bc de hl ix iy sp pc
void cpcdbg_regs(void* h, uint16_t* out) {
    z80_t* c = &((emu_t*)h)->cpc.cpu;
    out[0] = c->af; out[1] = c->bc; out[2] = c->de; out[3] = c->hl;
    out[4] = c->ix; out[5] = c->iy; out[6] = c->sp; out[7] = c->pc;
}

// the gate array's RAM configuration
int cpcdbg_ram_config(void* h) { return ((emu_t*)h)->cpc.ga.ram_config; }
