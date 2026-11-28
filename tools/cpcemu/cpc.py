"""
Headless Amstrad CPC 6128 emulator for Python.

Backed by libcpcheadless.so (floooh/chips CPC system: Z80 + AM40010 gate array
+ MC6845 CRTC + i8255 PPI + uPD765 FDC with .DSK support).

No GUI, no X display, no audio. Renders into an in-memory framebuffer that can
be dumped to PNG with PIL.

Quick start:
    from cpc import CPC
    c = CPC()                       # boots CPC 6128
    c.run_frames(150)               # ~3s, gets to the BASIC prompt
    c.screenshot("boot.png")

    c.insert_disc("game.dsk")
    c.type_text('RUN"DISC\\n')
    c.run_frames(500)
    c.screenshot("game.png")
"""

import ctypes
import os
from ctypes import c_void_p, c_char_p, c_int, c_uint8, c_uint16, c_uint32, c_bool, c_size_t, POINTER

_HERE = os.path.dirname(os.path.abspath(__file__))
_LIB = os.path.join(_HERE, "libcpcheadless.so")
_ROMS = os.path.join(_HERE, "roms")

FB_WIDTH = 1024
FB_HEIGHT = 312
SCREEN_WIDTH = 768
SCREEN_HEIGHT = 272

TYPE_6128 = 0
TYPE_464 = 1
TYPE_KCC = 2

# Key codes accepted by key_down/key_up. Printable ASCII works directly.
KEY_LEFT = 0x08
KEY_RIGHT = 0x09
KEY_DOWN = 0x0A
KEY_UP = 0x0B
KEY_CLR = 0x0C
KEY_ENTER = 0x0D
KEY_RETURN = 0x0D
KEY_ESC = 0x03
KEY_DELETE = 0x01
KEY_SPACE = 0x20
KEY_F0 = 0xFA
KEY_F1 = 0xF1
KEY_F2 = 0xF2
KEY_F3 = 0xF3
KEY_F4 = 0xF4
KEY_F5 = 0xF5
KEY_F6 = 0xF6
KEY_F7 = 0xF7
KEY_F8 = 0xF8
KEY_F9 = 0xF9

JOY_UP = 1 << 0
JOY_DOWN = 1 << 1
JOY_LEFT = 1 << 2
JOY_RIGHT = 1 << 3
JOY_FIRE = 1 << 4


def _bind(lib):
    sigs = [
        ("cpcemu_new", [c_char_p, c_char_p, c_char_p, c_int], c_void_p),
        ("cpcemu_free", [c_void_p], None),
        ("cpcemu_reset", [c_void_p], None),
        ("cpcemu_exec_us", [c_void_p, c_uint32], c_uint32),
        ("cpcemu_run_frames", [c_void_p, c_int], None),
        ("cpcemu_key_down", [c_void_p, c_int], None),
        ("cpcemu_key_up", [c_void_p, c_int], None),
        ("cpcemu_tap_key", [c_void_p, c_int, c_int, c_int], None),
        ("cpcemu_joystick", [c_void_p, c_uint8], None),
        ("cpcemu_set_joystick_type", [c_void_p, c_int], None),
        ("cpcemu_insert_disc", [c_void_p, c_char_p, c_size_t], c_bool),
        ("cpcemu_disc_inserted", [c_void_p], c_bool),
        ("cpcemu_remove_disc", [c_void_p], None),
        ("cpcemu_quickload", [c_void_p, c_char_p, c_size_t, c_bool], c_bool),
        ("cpcemu_ram_ptr", [c_void_p, c_int], POINTER(c_uint8)),
        ("cpcemu_mem_rd", [c_void_p, c_uint16], c_uint8),
        ("cpcemu_mem_wr", [c_void_p, c_uint16, c_uint8], None),
        ("cpcemu_write_ram", [c_void_p, c_uint16, c_char_p, c_size_t], None),
        ("cpcemu_read_ram", [c_void_p, c_uint16, c_char_p, c_size_t], None),
        ("cpcemu_get_pc", [c_void_p], c_uint16),
        ("cpcemu_set_pc", [c_void_p, c_uint16], None),
        ("cpcemu_fb_ptr", [c_void_p], POINTER(c_uint8)),
        ("cpcemu_palette_ptr", [c_void_p], POINTER(c_uint32)),
        ("cpcemu_palette_size", [c_void_p], c_int),
        ("cpcemu_screen_width", [c_void_p], c_int),
        ("cpcemu_screen_height", [c_void_p], c_int),
        ("cpcemu_crtc_screen_addr", [c_void_p], c_uint16),
        ("cpcemu_set_crtc_type", [c_void_p, c_int], None),
        ("cpcemu_crtc_type", [c_void_p], c_int),
        ("cpcemu_disc_image", [c_void_p, c_char_p, c_int], c_int),
        ("cpcemu_disc_sector", [c_void_p, c_int, c_int, c_char_p, c_int], c_int),
        ("cpcemu_ga_mode", [c_void_p], c_uint8),
        ("cpcemu_psg_reg", [c_void_p, c_int], c_uint8),
        ("cpcemu_psg_addr", [c_void_p], c_uint8),
    ]
    for name, argtypes, restype in sigs:
        fn = getattr(lib, name)
        fn.argtypes = argtypes
        fn.restype = restype
    return lib


_lib = _bind(ctypes.CDLL(_LIB))


class CPC:
    def __init__(self, model=TYPE_6128, roms_dir=_ROMS):
        if model == TYPE_464:
            os_rom, basic_rom, amsdos = "cpc464_os.bin", "cpc464_basic.bin", ""
        else:
            os_rom, basic_rom, amsdos = "cpc6128_os.bin", "cpc6128_basic.bin", "cpc6128_amsdos.bin"
        p = lambda f: os.path.join(roms_dir, f).encode() if f else b""
        self._h = _lib.cpcemu_new(p(os_rom), p(basic_rom), p(amsdos), model)
        if not self._h:
            raise RuntimeError("cpcemu_new failed (missing ROMs in %s?)" % roms_dir)

    def __del__(self):
        h = getattr(self, "_h", None)
        if h:
            _lib.cpcemu_free(h)
            self._h = None

    # -- running ----------------------------------------------------------
    def run_frames(self, n=1):
        """Run n PAL frames (50Hz, 20ms each)."""
        _lib.cpcemu_run_frames(self._h, int(n))

    def run_us(self, micro_seconds):
        return _lib.cpcemu_exec_us(self._h, int(micro_seconds))

    def reset(self):
        _lib.cpcemu_reset(self._h)

    # -- keyboard ---------------------------------------------------------
    def key_down(self, key):
        _lib.cpcemu_key_down(self._h, _keycode(key))

    def key_up(self, key):
        _lib.cpcemu_key_up(self._h, _keycode(key))

    def tap_key(self, key, hold_frames=3, gap_frames=4):
        """Press, hold, release, pause -- while running the emulator."""
        _lib.cpcemu_tap_key(self._h, _keycode(key), hold_frames, gap_frames)

    def type_text(self, text, hold_frames=3, gap_frames=4):
        r"""Type a string; '\n' becomes RETURN.

        The defaults (hold 3 frames, gap 4) are the minimum that reliably
        survives the firmware's key-repeat debounce -- with shorter timings
        repeated characters get swallowed (HELLO -> HELO).
        """
        for ch in text:
            self.tap_key(KEY_ENTER if ch == "\n" else ch, hold_frames, gap_frames)

    def joystick(self, mask):
        """Set the digital joystick bitmask (JOY_UP | JOY_FIRE | ...)."""
        _lib.cpcemu_joystick(self._h, mask)

    def set_joystick_type(self, type_):
        """0=none (default), 1=digital, 2=analog.

        WARNING: with digital joystick emulation enabled, key_down/key_up
        divert SPACE and the four cursor keys to the joystick, so they no
        longer reach the key matrix. Leave this at 0 while typing text.
        """
        _lib.cpcemu_set_joystick_type(self._h, int(type_))

    # -- media ------------------------------------------------------------
    def insert_disc(self, path_or_bytes):
        data = _as_bytes(path_or_bytes)
        return _lib.cpcemu_insert_disc(self._h, data, len(data))

    def remove_disc(self):
        _lib.cpcemu_remove_disc(self._h)

    @property
    def disc_inserted(self):
        return _lib.cpcemu_disc_inserted(self._h)

    def quickload(self, path_or_bytes, start=True):
        """Load a .sna snapshot or AMSDOS .bin (skips disc emulation entirely)."""
        data = _as_bytes(path_or_bytes)
        return _lib.cpcemu_quickload(self._h, data, len(data), start)

    # -- memory -----------------------------------------------------------
    def write_ram(self, addr, data):
        """Write into base 64K RAM (banks 0-3), ignoring ROM paging."""
        data = bytes(data)
        _lib.cpcemu_write_ram(self._h, addr, data, len(data))

    def read_ram(self, addr, size):
        buf = ctypes.create_string_buffer(size)
        _lib.cpcemu_read_ram(self._h, addr, buf, size)
        return buf.raw[:size]

    def peek(self, addr):
        """CPU-visible read (ROM may shadow RAM)."""
        return _lib.cpcemu_mem_rd(self._h, addr)

    def poke(self, addr, value):
        _lib.cpcemu_mem_wr(self._h, addr, value)

    # -- CPU --------------------------------------------------------------
    @property
    def pc(self):
        return _lib.cpcemu_get_pc(self._h)

    def set_pc(self, pc):
        _lib.cpcemu_set_pc(self._h, pc)

    def run_code(self, addr, code, frames=1):
        """Poke a Z80 blob at addr, jump to it, run for `frames` frames."""
        self.write_ram(addr, code)
        self.set_pc(addr)
        self.run_frames(frames)

    # -- sound ------------------------------------------------------------
    def psg_reg(self, reg):
        """One AY-3-8912 register, as the sound chip currently holds it."""
        return _lib.cpcemu_psg_reg(self._h, reg)

    def psg_regs(self):
        """All 16 AY registers."""
        return [_lib.cpcemu_psg_reg(self._h, r) for r in range(16)]

    def psg_addr(self):
        """The AY's address latch — which register the next write would hit."""
        return _lib.cpcemu_psg_addr(self._h)

    # -- video ------------------------------------------------------------
    @property
    def mode(self):
        """Current gate array screen mode (0-3)."""
        return _lib.cpcemu_ga_mode(self._h)

    def disc_image(self):
        """The inserted disc as .dsk bytes, with what the machine wrote."""
        buf = ctypes.create_string_buffer(1 << 20)
        size = _lib.cpcemu_disc_image(self._h, buf, len(buf))
        return buf.raw[:size]

    def disc_sector(self, track, sector_id):
        """Data of sector `sector_id` (e.g. 0xC1) of track `track`, side 0."""
        buf = ctypes.create_string_buffer(1024)
        size = _lib.cpcemu_disc_sector(self._h, track, sector_id, buf, len(buf))
        return None if size < 0 else buf.raw[:size]

    @property
    def crtc_type(self):
        """CRTC type: 0 (UM6845), 1 (UM6845R, default), 2 (MC6845)."""
        return _lib.cpcemu_crtc_type(self._h)

    @crtc_type.setter
    def crtc_type(self, value):
        _lib.cpcemu_set_crtc_type(self._h, int(value))

    @property
    def crtc_screen_addr(self):
        """Raw CRTC R12/R13 start address value."""
        return _lib.cpcemu_crtc_screen_addr(self._h)

    def palette(self):
        """The 64 hardware colours as a list of (r,g,b)."""
        n = _lib.cpcemu_palette_size(self._h)
        ptr = _lib.cpcemu_palette_ptr(self._h)
        out = []
        for i in range(n):
            v = ptr[i]
            out.append((v & 0xFF, (v >> 8) & 0xFF, (v >> 16) & 0xFF))
        return out

    def framebuffer(self):
        """Raw 8bpp palette-indexed framebuffer as bytes (1024*312)."""
        ptr = _lib.cpcemu_fb_ptr(self._h)
        return ctypes.string_at(ptr, FB_WIDTH * FB_HEIGHT)

    def image(self, full_framebuffer=False, aspect=False):
        """Render the current display to a PIL RGB Image.

        768x272 by default; aspect=True doubles the height to 768x544 so the
        picture has the proportions a real CPC monitor shows.
        """
        from PIL import Image
        fb = self.framebuffer()
        img = Image.frombytes("P", (FB_WIDTH, FB_HEIGHT), fb)
        pal = []
        for (r, g, b) in self.palette():
            pal += [r, g, b]
        pal += [0] * (768 - len(pal))
        img.putpalette(pal)
        img = img.convert("RGB")
        if not full_framebuffer:
            w = _lib.cpcemu_screen_width(self._h)
            h = _lib.cpcemu_screen_height(self._h)
            img = img.crop((0, 0, w, h))
        if aspect:
            # The framebuffer stores one row per scanline, so the native
            # 768x272 image is vertically squashed. Doubling the height gives
            # the ~4:3 picture a real CPC shows.
            img = img.resize((img.width, img.height * 2), Image.NEAREST)
        return img

    def screenshot(self, path, full_framebuffer=False, scale=1, aspect=False):
        """Save the current display to `path` (PNG inferred from extension)."""
        from PIL import Image
        img = self.image(full_framebuffer, aspect=aspect)
        if scale != 1:
            img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
        img.save(path)
        return path

    # -- direct screen-RAM decode (independent of the gate array) ---------
    def decode_screen_ram(self, base=0xC000, mode=None, width_bytes=80, rows=25, lines=8):
        """
        Decode CPC screen RAM directly into a list of rows of pen indices (0-15).

        Uses the standard interleaved layout: line L of char row R lives at
        base + L*0x800 + R*width_bytes.  Returns pen numbers, NOT hw colours.
        """
        if mode is None:
            mode = self.mode
        ram = self.read_ram(base, 0x4000) if base + 0x4000 <= 0x10000 else None
        if ram is None:
            raise ValueError("base too high")
        out = []
        for r in range(rows):
            for l in range(lines):
                off = l * 0x800 + r * width_bytes
                row = []
                for b in range(width_bytes):
                    byte = ram[off + b]
                    row.extend(_decode_byte(byte, mode))
                out.append(row)
        return out


def _decode_byte(b, mode):
    if mode == 0:
        p0 = ((b >> 7) & 1) | (((b >> 3) & 1) << 1) | (((b >> 5) & 1) << 2) | (((b >> 1) & 1) << 3)
        p1 = ((b >> 6) & 1) | (((b >> 2) & 1) << 1) | (((b >> 4) & 1) << 2) | (((b >> 0) & 1) << 3)
        return [p0, p1]
    if mode == 1:
        return [(((b >> (7 - i)) & 1) | (((b >> (3 - i)) & 1) << 1)) for i in range(4)]
    if mode == 2:
        return [(b >> (7 - i)) & 1 for i in range(8)]
    return _decode_byte(b, 0)


def _keycode(key):
    if isinstance(key, str):
        if len(key) != 1:
            raise ValueError("key must be a single char or an int code")
        return ord(key)
    return int(key)


def _as_bytes(path_or_bytes):
    if isinstance(path_or_bytes, (bytes, bytearray)):
        return bytes(path_or_bytes)
    with open(path_or_bytes, "rb") as f:
        return f.read()
