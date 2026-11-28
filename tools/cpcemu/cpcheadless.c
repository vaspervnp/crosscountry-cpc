// Headless Amstrad CPC 6128 emulator shared library, built on floooh/chips.
// Exposes a flat C API suitable for driving from Python via ctypes.
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdalign.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>

#define CHIPS_IMPL
#include "chips/chips/chips_common.h"
#include "chips/chips/z80.h"
#include "chips/chips/ay38910.h"
#include "chips/chips/i8255.h"
#include "chips/chips/mc6845.h"
#include "chips/chips/am40010.h"
#include "chips/chips/upd765.h"
#include "chips/chips/mem.h"
#include "chips/chips/kbd.h"
#include "chips/chips/clk.h"
#include "chips/chips/fdd.h"
#include "chips/chips/fdd_cpc.h"
#include "chips/systems/cpc.h"

typedef struct {
    cpc_t cpc;
    uint8_t rom_os[0x4000];
    uint8_t rom_basic[0x4000];
    uint8_t rom_amsdos[0x4000];
    uint8_t* disc_data;   // must stay alive: fdd keeps a copy internally, but be safe
    size_t disc_size;
} emu_t;

static bool load_file(const char* path, uint8_t* dst, size_t expect) {
    FILE* f = fopen(path, "rb");
    if (!f) { fprintf(stderr, "cpcheadless: cannot open ROM %s\n", path); return false; }
    size_t n = fread(dst, 1, expect, f);
    fclose(f);
    if (n != expect) { fprintf(stderr, "cpcheadless: short read %s (%zu != %zu)\n", path, n, expect); return false; }
    return true;
}

// ---- lifecycle ----------------------------------------------------------

// type: 0 = CPC6128, 1 = CPC464, 2 = KC Compact
void* cpcemu_new(const char* os_rom, const char* basic_rom, const char* amsdos_rom, int type) {
    emu_t* e = (emu_t*)calloc(1, sizeof(emu_t));
    if (!e) return NULL;
    if (!load_file(os_rom, e->rom_os, 0x4000)) { free(e); return NULL; }
    if (!load_file(basic_rom, e->rom_basic, 0x4000)) { free(e); return NULL; }
    if (amsdos_rom && amsdos_rom[0]) {
        if (!load_file(amsdos_rom, e->rom_amsdos, 0x4000)) { free(e); return NULL; }
    }
    cpc_desc_t desc;
    memset(&desc, 0, sizeof(desc));
    desc.type = (cpc_type_t)type;
    // NOTE: must default to NONE. With CPC_JOYSTICK_DIGITAL, cpc_key_down()
    // diverts space and the cursor keys to the joystick, so they never reach
    // the key matrix (space then decodes as 'X'). Callers that want joystick
    // emulation enable it explicitly via cpcemu_set_joystick_type().
    desc.joystick_type = CPC_JOYSTICK_NONE;
    desc.audio.num_samples = CPC_DEFAULT_AUDIO_SAMPLES;
    desc.audio.sample_rate = 44100;
    desc.audio.volume = 0.0f;   // no audio wanted
    desc.roms.cpc6128.os     = (chips_range_t){ .ptr = e->rom_os,     .size = 0x4000 };
    desc.roms.cpc6128.basic  = (chips_range_t){ .ptr = e->rom_basic,  .size = 0x4000 };
    desc.roms.cpc6128.amsdos = (chips_range_t){ .ptr = e->rom_amsdos, .size = 0x4000 };
    desc.roms.cpc464.os      = (chips_range_t){ .ptr = e->rom_os,     .size = 0x4000 };
    desc.roms.cpc464.basic   = (chips_range_t){ .ptr = e->rom_basic,  .size = 0x4000 };
    desc.roms.kcc.os         = (chips_range_t){ .ptr = e->rom_os,     .size = 0x4000 };
    desc.roms.kcc.basic      = (chips_range_t){ .ptr = e->rom_basic,  .size = 0x4000 };
    cpc_init(&e->cpc, &desc);
    return e;
}

void cpcemu_free(void* h) {
    emu_t* e = (emu_t*)h;
    if (!e) return;
    cpc_discard(&e->cpc);
    if (e->disc_data) free(e->disc_data);
    free(e);
}

void cpcemu_reset(void* h) { cpc_reset(&((emu_t*)h)->cpc); }

// ---- running ------------------------------------------------------------

uint32_t cpcemu_exec_us(void* h, uint32_t micro_seconds) {
    return cpc_exec(&((emu_t*)h)->cpc, micro_seconds);
}

// run n full PAL frames (1 frame = 20000us @ 50Hz)
void cpcemu_run_frames(void* h, int frames) {
    emu_t* e = (emu_t*)h;
    for (int i = 0; i < frames; i++) cpc_exec(&e->cpc, 20000);
}

// ---- keyboard -----------------------------------------------------------

void cpcemu_key_down(void* h, int key) { cpc_key_down(&((emu_t*)h)->cpc, key); }
void cpcemu_key_up(void* h, int key)   { cpc_key_up(&((emu_t*)h)->cpc, key); }

// press key, hold for hold_frames, release, then wait gap_frames
void cpcemu_tap_key(void* h, int key, int hold_frames, int gap_frames) {
    emu_t* e = (emu_t*)h;
    cpc_key_down(&e->cpc, key);
    for (int i = 0; i < hold_frames; i++) cpc_exec(&e->cpc, 20000);
    cpc_key_up(&e->cpc, key);
    for (int i = 0; i < gap_frames; i++) cpc_exec(&e->cpc, 20000);
}

// ---- joystick -----------------------------------------------------------

void cpcemu_joystick(void* h, uint8_t mask) { cpc_joystick(&((emu_t*)h)->cpc, mask); }

// 0 = none, 1 = digital, 2 = analog. Digital steals space/cursor keys from
// the keyboard, so only enable it while actually driving a game.
void cpcemu_set_joystick_type(void* h, int type) {
    cpc_set_joystick_type(&((emu_t*)h)->cpc, (cpc_joystick_type_t)type);
}

// ---- media --------------------------------------------------------------

bool cpcemu_insert_disc(void* h, const uint8_t* data, size_t size) {
    emu_t* e = (emu_t*)h;
    if (e->disc_data) { free(e->disc_data); e->disc_data = NULL; }
    e->disc_data = (uint8_t*)malloc(size);
    if (!e->disc_data) return false;
    memcpy(e->disc_data, data, size);
    e->disc_size = size;
    return cpc_insert_disc(&e->cpc, (chips_range_t){ .ptr = e->disc_data, .size = size });
}

bool cpcemu_disc_inserted(void* h) { return cpc_disc_inserted(&((emu_t*)h)->cpc); }
void cpcemu_remove_disc(void* h)   { cpc_remove_disc(&((emu_t*)h)->cpc); }

// load a .sna or AMSDOS .bin
bool cpcemu_quickload(void* h, const uint8_t* data, size_t size, bool start) {
    return cpc_quickload(&((emu_t*)h)->cpc, (chips_range_t){ .ptr = (void*)data, .size = size }, start);
}

// ---- memory -------------------------------------------------------------

// direct access to one of the 8 16K RAM banks (video always reads banks 0..3)
uint8_t* cpcemu_ram_ptr(void* h, int bank) {
    emu_t* e = (emu_t*)h;
    if (bank < 0 || bank > 7) return NULL;
    return e->cpc.ram[bank];
}

// CPU-visible read/write (respects ROM/RAM banking)
uint8_t cpcemu_mem_rd(void* h, uint16_t addr) { return mem_rd(&((emu_t*)h)->cpc.mem, addr); }
void cpcemu_mem_wr(void* h, uint16_t addr, uint8_t v) { mem_wr(&((emu_t*)h)->cpc.mem, addr, v); }

// write a blob straight into the base 64K RAM (banks 0..3), ignoring ROM paging
void cpcemu_write_ram(void* h, uint16_t addr, const uint8_t* data, size_t size) {
    emu_t* e = (emu_t*)h;
    for (size_t i = 0; i < size; i++) {
        uint16_t a = (uint16_t)(addr + i);
        e->cpc.ram[a >> 14][a & 0x3FFF] = data[i];
    }
}

void cpcemu_read_ram(void* h, uint16_t addr, uint8_t* out, size_t size) {
    emu_t* e = (emu_t*)h;
    for (size_t i = 0; i < size; i++) {
        uint16_t a = (uint16_t)(addr + i);
        out[i] = e->cpc.ram[a >> 14][a & 0x3FFF];
    }
}

// ---- CPU state ----------------------------------------------------------

uint16_t cpcemu_get_pc(void* h) { return ((emu_t*)h)->cpc.cpu.pc - 1; } // chips keeps pc one ahead
void cpcemu_set_pc(void* h, uint16_t pc) {
    emu_t* e = (emu_t*)h;
    z80_prefetch(&e->cpc.cpu, pc);
}

// ---- video --------------------------------------------------------------

int cpcemu_fb_width(void* h)  { (void)h; return AM40010_FRAMEBUFFER_WIDTH; }
int cpcemu_fb_height(void* h) { (void)h; return AM40010_FRAMEBUFFER_HEIGHT; }
int cpcemu_screen_width(void* h)  { return cpc_display_info(&((emu_t*)h)->cpc).screen.width; }
int cpcemu_screen_height(void* h) { return cpc_display_info(&((emu_t*)h)->cpc).screen.height; }

// 8bpp palette-indexed framebuffer, FB_WIDTH*FB_HEIGHT bytes
uint8_t* cpcemu_fb_ptr(void* h) { return ((emu_t*)h)->cpc.fb; }

// 64 RGBA8 entries (uint32, little-endian 0xAABBGGRR)
uint32_t* cpcemu_palette_ptr(void* h) { return ((emu_t*)h)->cpc.ga.hw_colors; }
int cpcemu_palette_size(void* h) { (void)h; return AM40010_NUM_HWCOLORS; }

// current CRTC screen base/offset, so callers can find screen RAM
uint16_t cpcemu_crtc_screen_addr(void* h) {
    emu_t* e = (emu_t*)h;
    // R12/R13 -> start address
    return (uint16_t)(((e->cpc.crtc.start_addr_hi & 0x3F) << 8) | e->cpc.crtc.start_addr_lo);
}
uint8_t cpcemu_ga_mode(void* h) { return ((emu_t*)h)->cpc.ga.video.mode; }

// --- PSG (AY-3-8912) ------------------------------------------------------
// The 16 registers as the chip sees them, so tests can check what actually
// reached the sound chip through the PPI rather than what the code meant.
uint8_t cpcemu_psg_reg(void* h, int reg) {
    emu_t* e = (emu_t*)h;
    if (!e || reg < 0 || reg >= AY38910_NUM_REGISTERS) return 0;
    return e->cpc.psg.reg[reg];
}
uint8_t cpcemu_psg_addr(void* h) { return ((emu_t*)h)->cpc.psg.addr; }

// CRTC type: 0 (UM6845/HD6845S), 1 (UM6845R, the default), 2 (MC6845).
void cpcemu_set_crtc_type(void* h, int type) {
    emu_t* e = (emu_t*)h;
    if (type >= 0 && type < MC6845_NUM_TYPES) {
        e->cpc.crtc.type = (mc6845_type_t)type;
    }
}

int cpcemu_crtc_type(void* h) {
    return (int)((emu_t*)h)->cpc.crtc.type;
}

// The inserted disc as a .dsk image (with what the machine wrote to it).
// Copies at most max bytes to out, returns the image size.
int cpcemu_disc_image(void* h, uint8_t* out, int max) {
    fdd_t* fdd = &((emu_t*)h)->cpc.fdd;
    if (!fdd->has_disc) return 0;
    int n = fdd->data_size < max ? fdd->data_size : max;
    memcpy(out, fdd->data, n);
    return fdd->data_size;
}

// Sector with id r on side 0, track t: copies its data (at most max bytes),
// returns its size, -1 if there is no such sector.
int cpcemu_disc_sector(void* h, int t, int r, uint8_t* out, int max) {
    fdd_t* fdd = &((emu_t*)h)->cpc.fdd;
    if (!fdd->has_disc || t >= fdd->disc.num_tracks) return -1;
    const fdd_track_t* track = &fdd->disc.tracks[0][t];
    for (int i = 0; i < track->num_sectors; i++) {
        const fdd_sector_t* s = &track->sectors[i];
        if (s->info.upd765.r == r) {
            int n = s->data_size < max ? s->data_size : max;
            memcpy(out, &fdd->data[s->data_offset], n);
            return s->data_size;
        }
    }
    return -1;
}

// The floppy controller's timing (rotation, the bytes' rate, overruns, seeks)
// on or off (off, the default: everything at once).
void cpcemu_fdc_timed(void* h, int on) { ((emu_t*)h)->cpc.fdc.timed = on != 0; }
// (debugging) the controller's phase, command, and times: now, ready_at,
// seek_end, data_at
void cpcemu_fdc_state(void* h, uint64_t* out) {
    upd765_t* u = &((emu_t*)h)->cpc.fdc;
    out[0] = u->phase; out[1] = u->cmd; out[2] = u->now; out[3] = u->ready_at;
    out[4] = u->seek_end; out[5] = u->data_at; out[6] = u->sector_info.physical_track;
}
