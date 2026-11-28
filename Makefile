# Cross Country for the Amstrad CPC.
#
#   make            the game's disc: build/crosscountry.dsk
#                   (its sound our own driver, src/native/sound.asm, with our
#                   table set: tools/native/music/COMPOSING.md; its music
#                   Cross Country's own, tools/native/music/, SONG_81=file
#                   ... SONG_84=file another; its effects Cross Country's,
#                   arcade.sfx, EFFECTS=set.sfx another set; its courses
#                   Cross Country's own, High Passes in our own vocabulary
#                   (smooth bends, swells with a view, a day's journey's
#                   colours), tools/native/courses/cross, written by
#                   coursegen.py with design_b.py and vocab.py
#                   (tools/native/courses/COURSES.md), COURSES=dir another
#                   set (an empty COURSES cross/'s too); its road the set's
#                   road.txt, tools/native/roadc.py: cross/'s our own, true
#                   land, roadvocab.py)
#   make native-test its tests (the renderer, the logic, its interface and
#                   its routines alone: tools/native/data/iface.md, the
#                   flow, the traffic's loads and flags, the courses, the
#                   sound, the arches; the release's files,
#                   tools/native/release_check.py) against the set's
#                   reference alone (tests/reference/<set>, a blessed
#                   build of the game);
#                   a set without a reference refused (bless it first: make
#                   native-bless; another set's numbers given: DISC_MIN_*,
#                   PUTBACK, ARCH_*)
#   make native-arch-test the arches on the finished pictures (~5 min;
#                   native-test's too)
#   make native-sound-test the sound on the build's disc, its songs and
#                   effects (~11 min; native-sound-test-<set>, each other
#                   effect set's: native-test's too, side by side under -j)
#   make native-sound-mutants our own driver's mutants, each caught by the
#                   sound's fast tests (~2 min)
#   make native-bless REASON=... this build and the autopilot's scripts of
#                   its flows as its set's reference (the commit that takes
#                   it says why; a $ in REASON written $$, as $$82, or make
#                   reads it as a variable)
#   make native-logic-cover what the tests run of the logic, per
#                   instruction and per step (tools/native/data/iface.md):
#                   $(B)/native/logic_cover.txt (~15 min)
#   make native-perline-test the sprites' per-line lists past their room
#                   (a disc whose lines hold 4: after a change to spr_build*,
#                   spr_on_line)
#
# Needs rasm, iDSK and Python 3 with Pillow; the tests also gcc, floooh/chips
# (CHIPS_DIR) and the CPC 6128's firmware ROMs (CPC_ROMS) for the headless
# CPC emulator (tools/cpcemu, tools/cpcdbg).

PYTHON   ?= python3
RASM     ?= rasm
IDSK     ?= iDSK
DECRUNCH ?= $(HOME)/rasm/decrunch
# the sprites' art (tools/sprites/art.py: drawn in Aseprite, art/*.aseprite;
# the crowd's frames' table art/crowd.json; the start's banner apart,
# tools/native/banner.py; the player car's rear views apart, tools/road/car.py;
# the start's spectators apart, tools/native/start.py)
ART := $(filter-out art/banner.aseprite art/car.aseprite art/start.aseprite,$(wildcard art/*.aseprite)) art/manifest.json art/crowd.json tools/sprites/art.py
BANNER := art/banner.aseprite tools/native/banner.py tools/sprites/art.py
CAR_ART := $(wildcard art/car.aseprite) tools/sprites/art.py
START_ART := art/start.aseprite tools/sprites/art.py
# the tests' headless CPC emulator (tools/cpcemu: cpc.py and cpcheadless.c,
# ours) built in EMU: against floooh/chips (CHIPS_DIR, a checkout at
# CHIPS_COMMIT: its headers copied into EMU and patched there with
# tools/cpcemu/chips_fdc_timing.patch, the floppy controller's timing; a
# checkout already patched taken as it is), libcpcheadless.so, cpc.py beside
# it and the firmware ROMs (CPC_ROMS: cpc6128_os.bin, cpc6128_basic.bin,
# cpc6128_amsdos.bin, Amstrad's, not in the tree) linked as EMU/roms. The
# tests' Python takes the emulator from CPCEMU_DIR: EMU's, or another
# directory with a cpc.py, its library and roms/ (CPCEMU_DIR=~/cpcemu)
CHIPS_DIR ?= $(HOME)/cpcemu/chips
CHIPS_COMMIT := ca7d7ddd3ba77b48685d24120cf413ea53786767
CPC_ROMS ?= $(HOME)/cpcemu/roms
EMU := build/cpcemu
CPCEMU_DIR ?= $(abspath $(EMU))
export CPCEMU_DIR
B        := build
# The course set: COURSES, a set's directory (compiled by
# tools/native/coursec.py, with its road, tools/native/roadc.py: Cross
# Country's own by default, an empty COURSES too), each stage's time
# TIME_PLUS seconds more (cross/'s times were tuned with it:
# tools/native/courses/COURSES.md, "The times"). The course set's own data
# in its image (tools/native/setimage.py: the courses, the times, the high
# scores, the sizes and the layouts at their places, every other byte 0),
# the logic's other numbers frozen in texts of ours (tools/native/data/).
# A set without its texts takes ours: the sizes tools/native/data/sizes.txt,
# the layouts cross/'s (layouts.py bank3), the high scores, the traffic
# and the physics cross/'s (DEFAULT_TEXTS: the rules that read them take
# them too).
TIME_PLUS ?= 10
COURSES ?= tools/native/courses/cross
SET_DIR  := $(or $(COURSES),tools/native/courses/cross)
SET_IMG  := $(B)/native/set.img
DEFAULT_TEXTS := tools/native/data/sizes.txt $(addprefix tools/native/courses/cross/,hiscores.txt traffic.txt physics.txt)
# cross/ not there (its texts the defaults): a refusal said, not make's "no
# rule to make target"
CROSS_MISSING := $(filter-out $(wildcard $(DEFAULT_TEXTS)),$(DEFAULT_TEXTS))
ifneq ($(CROSS_MISSING),)
ifneq ($(MAKECMDGOALS),clean)
$(error $(CROSS_MISSING): not there. A set without its texts, or one that leaves a kind out, takes these: put tools/native/courses/cross back, the game's own set (tools/native/courses/COURSES.md, A set's texts))
endif
endif

.PHONY: all native native-test native-test-bare test-numbers native-arch-test native-sound-mutants native-bless native-logic-cover native-perline-test clean FORCE

all: $(B)/crosscountry.dsk

$(B):
	mkdir -p $@

# the course set's image (run every time, written only when its bytes
# change: a TIME_PLUS counts, a course edited; its check's room in base 1 by the set's own build's
# core.sym, $(NB)'s, where one is: not a prerequisite, being made from the
# image; each rule of the build's lists its script's inputs and the
# modules it imports; the build loads no library: the tests that load
# tools/cpcdbg list it)
$(SET_IMG): tools/native/setimage.py tools/native/coursec.py tools/native/coursevocab.py tools/native/roadc.py tools/native/hiscores.py tools/native/sizes.py tools/native/layouts.py tools/native/frozen.py tools/native/data/gfx.txt tools/native/courses/cross/layouts.txt tools/sprites/scenery.py tools/sprites/roadsigns.py tools/sprites/bends.py tools/sprites/people.py tools/native/texts.py tools/native/atlas.py tools/native/honours.py tools/native/screens.py tools/native/rally.py tools/native/skyline.py tools/road/build.py tools/road/cpcref.py tools/road/tables.py tools/sprites/art.py tools/sprites/convert.py tools/sprites/sets.py $(ART) $(wildcard $(SET_DIR)/*) $(DEFAULT_TEXTS) FORCE
	@mkdir -p $(@D)
	@$(PYTHON) tools/native/setimage.py $(SET_DIR) $(TIME_PLUS) $@

# --- the road ------------------------------------------------------------------
# The road data, the course set's road's (set.course's `road`: its text,
# compiled by tools/native/roadc.py with tools/road/build.py's encoder; a
# set naming none refused; run every time, written only when its bytes
# change, as the set's image), and the renderer's constant tables.
$(B)/road/road.bin: tools/native/roadc.py tools/road/build.py FORCE
	@mkdir -p $(@D)
	@$(PYTHON) tools/native/roadc.py bin $(SET_DIR) $@

$(B)/road/car.bin $(B)/cpc/car_opq.asm $(B)/cpc/car_cover.asm &: tools/road/car.py tools/road/cpcref.py $(CAR_ART)
	mkdir -p $(B)/road $(B)/cpc
	$(PYTHON) tools/road/car.py $(B)/road/car.bin $(B)/cpc/car_opq.asm $(B)/cpc/car_cover.asm

# the rear wheels' tread (src/native/wheels.asm: tools/road/wheels.py's
# style, STYLE there)
$(B)/cpc/wheels_data.asm: tools/road/wheels.py tools/road/cpcref.py $(B)/road/car.bin
	$(PYTHON) tools/road/wheels.py $(B)/road/car.bin $@

$(B)/cpc/road_tables.asm $(B)/cpc/car_tables.asm &: tools/road/tables.py tools/road/cpcref.py tools/sprites/convert.py tools/sprites/sets.py $(SET_IMG)
	mkdir -p $(B)/cpc
	$(PYTHON) tools/road/tables.py $(SET_IMG) $(B)/cpc/road_tables.asm $(B)/cpc/car_tables.asm

# the headless CPC emulator (tools/cpcemu, in EMU: above) and its build with
# debugging (tools/cpcdbg), for the comparison (order-only for the tools that
# load it: built if stale, their outputs not). EMU/chips_dir.txt records
# CHIPS_DIR (rewritten only when it changes), so that another CHIPS_DIR builds
# the emulator again. The commit is checked only where CHIPS_DIR is a git
# checkout's top itself (a copy without a .git of its own inside another
# repository is not that repository's HEAD)
EMU_PATCH := tools/cpcemu/chips_fdc_timing.patch
$(EMU)/chips_dir.txt: FORCE
	@mkdir -p $(@D)
	@echo '$(abspath $(CHIPS_DIR))' | cmp -s - $@ || echo '$(abspath $(CHIPS_DIR))' > $@
$(EMU)/chips/.patched: $(EMU_PATCH) $(EMU)/chips_dir.txt
	@test -f $(CHIPS_DIR)/systems/cpc.h -a -f $(CHIPS_DIR)/chips/upd765.h || { echo "$(CHIPS_DIR): no floooh/chips checkout (CHIPS_DIR=dir: a checkout at $(CHIPS_COMMIT))" >&2; exit 1; }
	@t=$$(git -C $(CHIPS_DIR) rev-parse --show-toplevel 2>/dev/null); c=; \
	if test -n "$$t" && test "$$(realpath "$$t")" = "$$(realpath $(CHIPS_DIR))"; then c=$$(git -C $(CHIPS_DIR) rev-parse HEAD); fi; \
	test -z "$$c" -o "$$c" = $(CHIPS_COMMIT) || { echo "$(CHIPS_DIR): chips at $$c, not $(CHIPS_COMMIT)" >&2; exit 1; }
	rm -rf build/cpcemu/chips
	mkdir -p $(EMU)/chips
	cp -R $(CHIPS_DIR)/chips $(CHIPS_DIR)/systems $(EMU)/chips/
	if patch -d $(EMU) -p1 -R -s -f --dry-run < $(EMU_PATCH) >/dev/null 2>&1; then \
	    echo "$(CHIPS_DIR): the patch in already"; \
	else \
	    patch -d $(EMU) -p1 -s -f --no-backup-if-mismatch < $(EMU_PATCH); \
	fi
	touch $@
$(EMU)/libcpcheadless.so: tools/cpcemu/cpcheadless.c $(EMU)/chips/.patched
	gcc -O2 -shared -fPIC -I $(EMU) -o $@ $<
$(EMU)/cpc.py: tools/cpcemu/cpc.py
	mkdir -p $(@D)
	cp $< $@
$(EMU)/roms:
	@for f in cpc6128_os.bin cpc6128_basic.bin cpc6128_amsdos.bin; do test -f $(CPC_ROMS)/$$f || { echo "$(CPC_ROMS)/$$f: not there (the CPC 6128's firmware ROMs: CPC_ROMS=dir)" >&2; exit 1; }; done
	mkdir -p $(@D)
	ln -sfn $(abspath $(CPC_ROMS)) $@
tools/cpcdbg/libcpcdbg.so: tools/cpcdbg/cpcdbg.c tools/cpcemu/cpcheadless.c $(EMU)/chips/.patched | $(EMU)/libcpcheadless.so $(EMU)/cpc.py $(EMU)/roms
	gcc -O2 -shared -fPIC -I tools/cpcemu -I $(EMU) -o $@ $<

# --- native --------------------------------------------------------------------
# The native game: its own loader and core, two screens.
NB := $(B)/native
FLOWS := attract timeup goal

NATIVE_SRC := $(wildcard src/native/*.asm)

# the course's data and the logic's variables (tools/native/course.py),
# then the logic's code, data and tables (tools/native/rehost.py)
$(NB)/course_data.asm $(NB)/ram_vars.asm $(NB)/course_map.json $(NB)/stages.bin $(NB)/stages.trk $(NB)/depth_c5.bin &: tools/native/course.py tools/native/frozen.py tools/native/data/ram.txt $(SET_IMG)
	$(PYTHON) tools/native/course.py $(SET_IMG) $(NB)

$(NB)/logic_code.asm $(NB)/flow_code.asm $(NB)/logic_data.asm $(NB)/layouts_c6.bin $(NB)/sizes_ro.asm $(NB)/sizes_tc.asm $(NB)/traffic_data.asm $(NB)/physics_data.asm $(NB)/physics_tables.asm $(NB)/logic_writes.txt &: tools/native/rehost.py tools/native/frozen.py tools/native/data/obj_types.txt tools/native/data/points.txt tools/native/sizes.py tools/native/traffic.py tools/native/physics.py $(SET_IMG) $(wildcard $(SET_DIR)/*) $(DEFAULT_TEXTS) src/native/traffic.asm src/native/roadside.asm src/native/project.asm src/native/engine.asm src/native/steer.asm src/native/carobj.asm src/native/objloop.asm
	$(PYTHON) tools/native/rehost.py $(SET_IMG) $(SET_DIR) $(NB) >/dev/null

# the sound, for bank C6; the big songs, one at a time in its slot.
# Our own driver (src/native/sound.asm), our songs and effects compiled
# for it (tools/native/music.py through sound.py) with our table set
# (music.py OURS, tools/native/music/instruments.inc). A song file for
# $81-$84, a set of effects ($85-$8D, a .sfx file: arcade.sfx;
# tools/native/music/COMPOSING.md tells them), each a file; which ones in
# $(NB)/music.txt (written when they change: their data made again). If C6
# can't hold them (the driver's asserts), music.py room says by how much.
SONGS := 81 82 83
SONG_81 ?= tools/native/music/open_road.song
SONG_82 ?= tools/native/music/sunday_drive.song
SONG_83 ?= tools/native/music/dream_miles.song
SONG_84 ?= tools/native/music/long_shadows.song
EFFECTS ?= tools/native/music/arcade.sfx
ifneq ($(words $(SONG_81) $(SONG_82) $(SONG_83) $(SONG_84) $(EFFECTS)),5)
$(error our own driver plays a song for each of $$81-$$84 and a whole set of effects: SONG_81 ... SONG_84 and EFFECTS each a file)
endif
ifneq ($(origin SOUND)$(origin SOUND_TABLES),undefinedundefined)
$(error SOUND and SOUND_TABLES are gone, wherever set (the command line, the environment): the sound is our own driver with our table set, no other)
endif
MUSIC := $(foreach n,81 82 83 84,$(n)=$(SONG_$(n))) fx=$(EFFECTS)
$(NB)/music.txt: FORCE
	@mkdir -p $(@D)
	@echo '$(MUSIC)' | cmp -s - $@ || echo '$(MUSIC)' > $@
$(NB)/sound_data.asm $(SONGS:%=$(NB)/song_%.asm) &: tools/native/sound.py tools/native/music.py tools/native/ay_model.py tools/native/music/instruments.inc $(NB)/music.txt $(foreach n,81 82 83 84,$(SONG_$(n))) $(EFFECTS)
	$(PYTHON) tools/native/sound.py $(NB) $(MUSIC) >/dev/null

$(NB)/sound.bin: src/native/sound.asm src/native/sound_slot.asm $(NB)/sound_data.asm
	$(RASM) src/native/sound.asm -I src/native -I $(NB) -ob $@ -s -os $(NB)/sound.sym >/dev/null || { $(PYTHON) tools/native/music.py room; exit 1; }

# the tests' other effect sets (tools/native/music/*.sfx but EFFECTS, by
# name: however its path is written) each on a disc of its own, the
# build's with its sound in place (sound_disc.py --over): sound_test.py on
# each
SOUND_SETS := $(filter-out $(basename $(notdir $(EFFECTS))),$(basename $(notdir $(wildcard tools/native/music/*.sfx))))
$(NB)/sets/%/sound_data.asm: tools/native/sound.py tools/native/music.py tools/native/ay_model.py tools/native/music/instruments.inc tools/native/music/%.sfx $(NB)/music.txt $(foreach n,81 82 83 84,$(SONG_$(n)))
	@mkdir -p $(@D)
	$(PYTHON) tools/native/sound.py $(@D) $(filter-out fx=%,$(MUSIC)) fx=tools/native/music/$*.sfx >/dev/null
$(NB)/sets/%/crosscountry.dsk: $(NB)/sets/%/sound_data.asm src/native/sound.asm src/native/sound_slot.asm $(B)/crosscountry.dsk tools/native/sound_disc.py
	$(RASM) src/native/sound.asm -I src/native -I $(@D) -ob $(@D)/sound.bin -s -os $(@D)/sound.sym >/dev/null
	cp $(SONGS:%=$(NB)/song_%.bin) $(@D)/
	$(PYTHON) tools/native/sound_disc.py --over $(B)/crosscountry.dsk $@ $(@D)/sound.bin

$(NB)/song_%.bin: $(NB)/song_%.asm src/native/sound_slot.asm
	$(RASM) $< -I src/native -I $(NB) -ob $@ >/dev/null

# the flow's code, placed in the screens' tails (flow_code.asm's, then our
# own: the states, src/native/states.asm, the race's start,
# src/native/countdown.asm, and the goal and endings, src/native/goal.asm)
FLOW_OURS := src/native/states.asm src/native/countdown.asm src/native/goal.asm
$(NB)/tails.asm $(NB)/flow_rest.asm &: tools/native/tails.py $(NB)/flow_code.asm $(FLOW_OURS) $(NB)/cd_hud.asm $(NB)/rk_your.asm
	$(PYTHON) tools/native/tails.py $(NB)/flow_code.asm $(FLOW_OURS) $(NB)/tails.asm $(NB)/flow_rest.asm >/dev/null

# the sprite graphics (the image's entries, the disc's, C4's), the
# stages' horizons (horizon.py: skyline.py's panoramas) and per stage a
# fork leads to its block, both read ahead at the fork (gfx_ahead.json:
# the blocks on track 28 on, gfx_28.bin)
GFX_AREAS := 16 28
$(NB)/gfx_data.asm $(NB)/gfx_c4.bin $(NB)/gfx_c5.bin $(NB)/rank_c5.bin $(NB)/gfx_hz_c5.bin $(NB)/gfx_res.json $(NB)/gfx_ahead.json $(GFX_AREAS:%=$(NB)/gfx_%.bin) &: tools/native/gfx.py tools/native/banks.py tools/native/course.py tools/native/horizon.py tools/native/skyline.py tools/sprites/scenery.py tools/native/gate.py tools/native/texts.py tools/native/rally.py $(NB)/flow_code.asm $(FLOW_OURS) tools/sprites/convert.py $(ART) $(BANNER) tools/sprites/sets.py tools/native/frozen.py tools/native/data/gfx.txt tools/native/honours.py tools/native/screens.py tools/road/cpcref.py tools/road/tables.py $(SET_IMG)
	$(PYTHON) tools/native/gfx.py $(SET_IMG) $(NB)/flow_code.asm $(FLOW_OURS) $(NB) >/dev/null

# one image: the core (base 0) and the logic (base 1, from &4000); CORE_DEFS
# (rasm -D: native-perline-test's)
$(NB)/core.bin $(NB)/logic.bin $(NB)/tails.bin $(NB)/screen.bin $(NB)/gfx.bin $(NB)/hz.bin $(NB)/carc5.bin $(NB)/start.bin $(NB)/hud.bin $(NB)/hud2.bin $(NB)/arch.bin $(NB)/archt.bin $(NB)/archr.bin $(NB)/wheelc5.bin &: $(NATIVE_SRC) $(B)/cpc/road_tables.asm $(B)/cpc/car_tables.asm $(B)/cpc/car_opq.asm $(B)/cpc/car_cover.asm $(B)/cpc/wheels_data.asm $(NB)/course_data.asm $(NB)/logic_code.asm $(NB)/sizes_ro.asm $(NB)/sizes_tc.asm $(NB)/traffic_data.asm $(NB)/physics_data.asm $(NB)/physics_tables.asm $(NB)/tails.asm $(NB)/flow_rest.asm $(NB)/gfx_data.asm $(NB)/start_data.asm $(NB)/texts_data.asm $(NB)/cd_hud.asm $(NB)/rk_your.asm $(NB)/banner_data.asm $(NB)/arch_data.asm $(NB)/screens_at.asm tools/native/split.py tools/native/tails.py
	$(RASM) src/native/core.asm -I src/native -I $(B)/cpc -I $(NB) -I $(DECRUNCH) $(CORE_DEFS) -ob $(NB)/image.bin -os $(NB)/core.sym -s >/dev/null
	$(PYTHON) tools/native/split.py $(NB)/image.bin $(NB)/core.sym $(NB)

$(NB)/loader.bin: src/native/loader.asm
	mkdir -p $(NB)
	$(RASM) $< -I $(DECRUNCH) -ob $@ >/dev/null

# the extra banks' images: C4, the road data; C5, the car and the HUD's
# glyphs; C7, the logic's bank 5 (the curve profiles, the stages' palettes)
# the start line's picture (src/native/start.asm)
$(NB)/start_data.asm: tools/native/start.py tools/native/skyline.py tools/road/cpcref.py $(START_ART)
	$(PYTHON) tools/native/start.py $@ >/dev/null

# the start's banner (src/native/banner.asm: its first rows; the second
# with stage 0's horizon, gfx.py's)
$(NB)/banner_data.asm: $(BANNER)
	$(PYTHON) tools/native/banner.py $@ >/dev/null

# the arches (src/native/arch.asm) on stages 2a and C
$(NB)/arch_data.asm: tools/native/arches.py tools/sprites/scenery.py
	$(PYTHON) tools/native/arches.py asm $@

$(NB)/texts_data.asm $(NB)/texts_c5.bin $(NB)/cd_hud.asm $(NB)/rk_your.asm &: tools/native/texts.py tools/native/frozen.py tools/native/hiscores.py tools/native/data/lights.txt tools/native/rally.py tools/sprites/convert.py tools/sprites/sets.py tools/road/cpcref.py $(ART)
	$(PYTHON) tools/native/texts.py $(NB)/texts_data.asm $(NB)/texts_c5.bin

$(NB)/bank4.bin $(NB)/bank5.bin $(NB)/bank6.bin $(NB)/bank7.bin &: $(NB)/hud.bin $(NB)/hud2.bin $(NB)/carc5.bin $(NB)/wheelc5.bin $(NB)/arch.bin $(NB)/archt.bin $(NB)/archr.bin $(NB)/texts_c5.bin $(NB)/tails.bin $(NB)/gfx.bin $(NB)/hz.bin $(NB)/start.bin $(NB)/gfx_c4.bin $(NB)/gfx_c5.bin $(NB)/rank_c5.bin $(NB)/gfx_hz_c5.bin $(NB)/layouts_c6.bin $(NB)/depth_c5.bin $(B)/road/road.bin $(B)/road/car.bin tools/native/banks.py tools/native/rally.py tools/sprites/convert.py tools/road/cpcref.py $(ART) $(SET_IMG)
	mkdir -p $(NB)
	$(PYTHON) tools/native/banks.py $(SET_IMG) $(B)/road/road.bin $(B)/road/car.bin $(NB)

# the static screens' packs (their pictures drawn for the CPC:
# dashboard.py, atlas.py, honours.py; the title's card the loading
# screen's: splash.py, its words rally.py's; the ranking's image and letters
# honours.py's, the route icons' layouts the set's image's)
SCREENS := music map rank title
ENDINGS := 0 1 2 3 4
PACKS := $(SCREENS:%=$(NB)/screens/screen_%.bin) $(ENDINGS:%=$(NB)/screens/screen_end%.bin)
$(SCREENS:%=$(NB)/screens/screen_%.bin) &: tools/native/screens.py tools/native/dashboard.py tools/native/atlas.py tools/native/honours.py tools/native/rally.py tools/native/splash.py tools/road/cpcref.py tools/road/tables.py $(B)/road/car.bin $(ART) $(SET_IMG)
	mkdir -p $(NB)/screens
	$(PYTHON) tools/native/screens.py $(SET_IMG) $(B)/road/car.bin $(NB)/screens

# the endings' packs (endings.py: the pictures sunset.py's); where the
# screens go on the disc (before the core)
$(ENDINGS:%=$(NB)/screens/screen_end%.bin) &: tools/native/endings.py tools/native/frozen.py tools/native/data/endings.txt tools/native/sunset.py tools/native/rally.py tools/sprites/people.py tools/sprites/scenery.py tools/native/screens.py tools/sprites/convert.py $(ART) src/native/ending.asm src/native/screen_pack.asm tools/road/cpcref.py tools/road/tables.py tools/sprites/sets.py $(NB)/ram_vars.asm
	mkdir -p $(NB)/screens
	$(PYTHON) tools/native/endings.py $(NB)/ram_vars.asm $(NB)/screens
$(NB)/screens_at.asm: tools/native/screens_disc.py $(GFX_AREAS:%=$(NB)/gfx_%.bin) $(PACKS)
	$(PYTHON) tools/native/screens_disc.py layout $@ $(NB)/gfx_16.bin $(PACKS)

# the loading screen (src/native/loader.asm): a sunset, the road, the car
$(NB)/loading.bin: tools/native/splash.py tools/native/screens.py tools/road/cpcref.py tools/road/tables.py $(B)/road/car.bin
	$(PYTHON) tools/native/splash.py $(B)/road/car.bin $@

$(B)/crosscountry.dsk: $(NB)/loader.bin $(NB)/loading.bin $(NB)/core.zx0 $(NB)/logic.zx0 $(NB)/bank4.zx0 $(NB)/bank5.zx0 $(NB)/bank6.zx0 $(NB)/bank7.zx0 $(NB)/screen.bin $(PACKS) tools/native/screens_disc.py $(NB)/sound.bin $(SONGS:%=$(NB)/song_%.bin) tools/native/sound_disc.py $(NB)/stages.bin $(NB)/stages.trk $(GFX_AREAS:%=$(NB)/gfx_%.bin) tools/native/disc_put.py
	rm -rf $@ $(NB)/disc
	mkdir -p $(NB)/disc
	cp $(NB)/loader.bin $(NB)/disc/CROSS.BIN
	cp $(NB)/loading.bin $(NB)/disc/LOADING.BIN
	cp $(NB)/core.zx0 $(NB)/disc/CORE.BIN
	cp $(NB)/bank4.zx0 $(NB)/disc/BANK4.BIN
	cp $(NB)/bank5.zx0 $(NB)/disc/BANK5.BIN
	cp $(NB)/bank6.zx0 $(NB)/disc/BANK6.BIN
	cp $(NB)/bank7.zx0 $(NB)/disc/BANK7.BIN
	cp $(NB)/logic.zx0 $(NB)/disc/LOGIC.BIN
	$(IDSK) $@ -n >/dev/null
	$(IDSK) $@ -i $(NB)/disc/CROSS.BIN -t 1 -c 9000 -e 9000 >/dev/null
	$(IDSK) $@ -i $(NB)/disc/LOADING.BIN -t 1 >/dev/null
	$(IDSK) $@ -i $(NB)/disc/CORE.BIN -t 1 >/dev/null
	$(IDSK) $@ -i $(NB)/disc/BANK4.BIN -t 1 >/dev/null
	$(IDSK) $@ -i $(NB)/disc/BANK5.BIN -t 1 >/dev/null
	$(IDSK) $@ -i $(NB)/disc/BANK6.BIN -t 1 >/dev/null
	$(IDSK) $@ -i $(NB)/disc/BANK7.BIN -t 1 >/dev/null
	$(IDSK) $@ -i $(NB)/disc/LOGIC.BIN -t 1 >/dev/null
	$(PYTHON) tools/native/screens_disc.py write $@ $(NB)/screen.bin $(NB)/gfx_16.bin $(PACKS)
	$(PYTHON) tools/native/sound_disc.py $@ $(NB)/sound.bin $(SONGS:%=$(NB)/song_%.bin)
	$(PYTHON) tools/native/disc_put.py $@ $$(cat $(NB)/stages.trk) $(NB)/stages.bin $(foreach t,$(GFX_AREAS),$(t) $(NB)/gfx_$(t).bin)
	@echo "built $@"

$(NB)/%.zx0: $(NB)/%.bin
	printf '        org 0\n        LZX0\n        incbin "%s"\n        LZCLOSE\n' $(notdir $<) > $(NB)/_pack_$*.asm
	cd $(NB) && $(RASM) _pack_$*.asm -ob $(notdir $@) >/dev/null
	rm -f $(NB)/_pack_$*.asm

native: $(B)/crosscountry.dsk

# the goal flows (the goal flow's, goal's, route LRRL is C's): each goal's
# run-out has objects of its own (A's types $21-$28, B's $29-$2C, C's
# $2D-$30, D's and E's $32-$35, C's, D's and E's $31, B-E's car $1F/$20),
# and with LRRL the routes drive every stage; RLLR, LLRR and RRRL too, C's,
# C's and D's, so that the flows race all 20 forks (00-01 and 00-02, 01-03
# to 02-05, 03-06 to 05-09, 06-0A to 09-0E: RLLR 02-04 and 07-0C, LLRR
# 03-07, RRRL 09-0D). Their scripts the reference's (REF_FLOWS below), the
# autopilot's (AUTO_SCRIPTS)
GOAL_ROUTES := LLLL LRLL RRLR RRRR RLLR LLRR RRRL

# disc_test.py's checks, each at least so many times a flow (DISC_MIN_*:
# else one that never ran; the counts as the flows have them, timed and
# not), its put backs (PUTBACK: cases/handshakes/mins[/flow], a run each,
# each case where the flow's main loop (the timeup flow's, or the flow
# named) first finds the reader at it: x an X a sector in, xl a stage's
# lists' X, xg a stage's graphics' X (its block, read ahead at its fork)
# (which X comes first goes with the disc's phase: each kept); xs the
# race's song's X a sector in at the first interrupt's return after (not
# the main loop's: whatever its phase); x3 x at the ticks phase alone;
# each case's handshakes past where it is found with none put back: hid 5
# and park 157 in one run on the timeup flow, hticks 17 and hseek 117 on
# every flow but the attract flow's (its hseek 4258; hticks put back in a
# run of its own on goal RRRR's flow, within 5500), x alone at 5221 on
# the timeup flow (with xl there; goal RRLR's, RRRL's and RRRR's 10141, the
# goal flow's 22269), xg 15553 on the timeup flow (the goal flow's 22269,
# the other goal flows none), xl 5221 on the timeup flow, xs 157; a change to the game's timing or
# the disc's layout can move them: "never at it" says so, and disc_test.py
# --putback=x (or the others) with no --hmax prints where they are now),
# and the arches' runs (native-arch-test): numbers of the courses' own, by
# the set's directory: cross/'s (an empty COURSES its too); another set has
# none, and the tests ask for them (test-numbers; building and previewing
# it need none)
COURSE_SET := $(notdir $(patsubst %/,%,$(SET_DIR)))
ifeq ($(COURSE_SET),cross)
DISC_MIN_attract := H:5,S:3,Lin:1
DISC_MIN_timeup := H:20,S:26,R:4,Xl:2,Xs:1,L:2,Lin:6,Ha:10,Sa:6,Xg:3
DISC_MIN_goal := H:25,S:20,R:5,Xl:4,Xs:1,L:4,Lin:6,E:1000,Ha:10,Sa:7,Xg:3
PUTBACK := hid,park/600/PB:2,PBs:1,Xs:1 hticks/5500/PB:1/goal_RRRR hseek/10400/PB:1 x/5300/PB:1,Xs:1 xg/15700/PB:1,Xg:1 xl/5300/PB:1,Xl:1 xs/600/PB:1,Xs:1
ARCH_MIN := 25 110
ARCH_2A := 8510 370 5290 160
ARCH_C := 26784 23960 710 200 2480
ARCH_TIMEUP := 10960 8209 50
endif
TEST_NUMBERS := DISC_MIN_attract DISC_MIN_timeup DISC_MIN_goal PUTBACK ARCH_MIN ARCH_2A ARCH_C ARCH_TIMEUP
TEST_MISSING = $(strip $(foreach v,$(TEST_NUMBERS),$(if $($(v)),,$(v))))

test-numbers:
	@$(if $(TEST_MISSING),echo "the tests have no numbers for the courses $(SET_DIR): give $(TEST_MISSING) (make native-test VAR=..., from the set's flows: tools/native/courses/COURSES.md, The tests' numbers)" >&2; exit 1,:)

# the arches (src/native/arch.asm) on the finished pictures as the game's
# state has them (sizes, shifts, design), the bytes they left behind the
# road or the horizon again, the sprites and the car over them
# (tools/native/arch_test.py): the demo's and the goal flow's (2a's, C's)
# as the reference's scripts drive them (the goal flow's zones by the
# reference's recording of it; ARCH_MIN: at least so many pictures
# checked); the player held off the road beside their pillars, by 2a's
# arches (ARCH_2A: to a handshake past its last zone; at x 150, or its
# fourth word's) and from C's first on (ARCH_C: to past its last, from
# before its first, at the x its fourth word gives; the car's window over
# them), each at least so many of the arches' bytes checked in the car's
# window (ARCH_2A's third word, ARCH_C's fifth: about 3/4 of a run's;
# none, 0); the time up in 2a's last zone, then the demo (ARCH_TIMEUP: to
# the demo, the time up's handshake; no arches left over). On cross/'s goal
# flow 2a's zones 6599-6798 and 8131-8330, C's 24171-24370 and
# 26355-26558, the time up 78 handshakes into 2a's second (8209), the demo
# 2750 after; the demo's (the attract flow's) at its end, 5388-5523;
# checked 39, 154, 494 (7,056 of the arches' bytes in the car's window),
# 946 (3,308: about half of the 6,264 the fork's drives gave before their
# tune, the play's at the sweep's best x, the rule as it was) and 70 pictures, the --min and --min-window about 3/4 of
# them; C's arches held at x 200, 2a's at x 160 (ARCH_2A's fourth word),
# where the car's window shows the most of them (a sweep of x 150-230 by
# tens: 2a's the same from 150 to 170); native-test's last runs
# (ARCH_TESTS)
define ARCH_TESTS
$(PYTHON) tools/native/arch_test.py $(B)/crosscountry.dsk $(NB)/core.sym $(REF)/flow_attract.script --min=$(word 1,$(ARCH_MIN))
$(PYTHON) tools/native/arch_test.py $(B)/crosscountry.dsk $(NB)/core.sym $(REF)/flow_goal.script --zones=$(REC_DIR)/flow_goal.flow --min=$(word 2,$(ARCH_MIN))
$(PYTHON) tools/native/arch_test.py $(B)/crosscountry.dsk $(NB)/core.sym $(REF)/flow_goal.script --zones=$(REC_DIR)/flow_goal.flow $(word 1,$(ARCH_2A)) --steer=$(or $(word 4,$(ARCH_2A)),150) --min=$(word 2,$(ARCH_2A)) --min-window=$(or $(word 3,$(ARCH_2A)),0)
$(PYTHON) tools/native/arch_test.py $(B)/crosscountry.dsk $(NB)/core.sym $(REF)/flow_goal.script --zones=$(REC_DIR)/flow_goal.flow $(word 1,$(ARCH_C)) --steer=$(word 4,$(ARCH_C)) --from=$(word 2,$(ARCH_C)) --min=$(word 3,$(ARCH_C)) --min-window=$(word 5,$(ARCH_C))
$(PYTHON) tools/native/arch_test.py $(B)/crosscountry.dsk $(NB)/core.sym $(REF)/flow_goal.script --zones=$(REC_DIR)/flow_goal.flow $(word 1,$(ARCH_TIMEUP)) --timeup=$(word 2,$(ARCH_TIMEUP)) --min=$(word 3,$(ARCH_TIMEUP))
endef
native-arch-test: test-numbers $(B)/crosscountry.dsk native-ref-rec-goal tools/cpcdbg/libcpcdbg.so
	$(ARCH_TESTS)

# the reference (tools/native/reference.py): a blessed build of the game,
# kept in tests/reference/<course set>/ (its disc, core.sym, sound.sym,
# course_map.json, and the flows' input scripts, the autopilot's), the
# tests' second machine. native-bless REASON=... (below the autopilot: its
# scripts) this build as its set's reference (any set's), the autopilot's
# scripts of its flows the reference's, the texts it was made from pinned
# in its manifest (the frozen texts, tools/native/data/'s, and every file
# of SET_DIR; not in its key)
REF := tests/reference/$(COURSE_SET)
REF_FLOWS := $(FLOWS) $(GOAL_ROUTES:%=goal_%)

# the flows' autopilot (tools/native/autopilot.py): each flow's input
# script made by driving this build alone (its rules a handshake at a time
# on the game's own state, its scenario's waits in handshakes):
# $(NB)/auto/flow_<flow>.script and its run (.run), a target a flow (make
# -j runs them side by side; ~1,800 s of CPU the ten, loaded); native-bless
# takes them as the reference's. native-autopilot-test (native-test's):
# each script replayed on the build as the tests replay one (flow_script.py
# Machine) to its own run at every handshake (autopilot.py replay: what the
# bless takes plays what the autopilot saw), and the reference's byte for
# byte (on a build that plays as the reference does, the autopilot makes
# the reference's scripts again; autopilot.py compare to look at a script
# that differs)
AUTO_SCRIPTS := $(REF_FLOWS:%=$(NB)/auto/flow_%.script)
AUTO_TESTS := $(REF_FLOWS:%=native-auto-%)
.PHONY: native-autopilot-test $(AUTO_TESTS)
$(AUTO_SCRIPTS): $(NB)/auto/flow_%.script: $(B)/crosscountry.dsk tools/native/autopilot.py tools/native/flow_test.py tools/native/course.py | tools/cpcdbg/libcpcdbg.so
	@mkdir -p $(@D)
	$(PYTHON) tools/native/autopilot.py make $(B)/crosscountry.dsk $(NB)/core.sym $* $@
native-autopilot-test: $(AUTO_TESTS)
$(AUTO_TESTS): native-auto-%: $(NB)/auto/flow_%.script native-pins tools/cpcdbg/libcpcdbg.so
	$(PYTHON) tools/native/autopilot.py replay $(B)/crosscountry.dsk $(NB)/core.sym $<
	cmp $< $(REF)/flow_$*.script && echo "native-auto-$*: the autopilot's script of the flow the reference's, byte for byte"
native-bless: $(B)/crosscountry.dsk $(AUTO_SCRIPTS)
	@$(if $(REASON),:,echo "make native-bless REASON='what the new reference is, and why'" >&2; exit 1)
	$(PYTHON) tools/native/reference.py bless $(NB) $(B)/crosscountry.dsk $(REF) --set=$(SET_DIR) "--reason=$(REASON)" "--flows=$(REF_FLOWS)" --scripts=$(NB)/auto

# the racing bot (tools/native/course_bot.py --native=,
# tools/native/bot_games.py), the balance's bar: native-bot the timed games
# of the seed sets (BOT_SETS, 0-5: 288 games, the 16 routes by the seeds K,
# 4660+K and 9029+K; BOT_J at once: ~105 s of CPU a game unloaded, the 288
# ~8.4 CPU-hours, ~34 minutes on 15) into BOT_OUT (each game's JSON, a game
# of the same build kept, and games.json, all of them: a base's file);
# native-bot-compare [BOT_BASE=<a base's games.json>]: the lap index
# against it judged by the bar (100 +- 3, inside +- 1.0 no change told;
# the goals within +- 30), with BOT_SAME=1 every game the base's too,
# every stage (a change of timing alone); the base by default the
# reference's ($(REF)/bot_base.json, the reference's build's 288 games,
# beside it and not in its key: reference.py extra; a bless drops it, so a
# bless's base is made again, make native-bot on the blessed build, and
# kept with reference.py extra)
BOT_SETS ?= 0-5
BOT_J ?= 8
BOT_OUT ?= $(NB)/bot
BOT_BASE ?= $(REF)/bot_base.json
.PHONY: native-bot native-bot-compare
native-bot: $(B)/crosscountry.dsk tools/cpcdbg/libcpcdbg.so
	$(PYTHON) tools/native/bot_games.py run $(B)/crosscountry.dsk $(NB)/core.sym $(SET_DIR) $(BOT_OUT) --sets=$(BOT_SETS) -j$(BOT_J)
native-bot-compare: native-bot
	@$(if $(BOT_BASE),:,echo "make native-bot-compare BOT_BASE=<a base's games.json> (tools/native/bot_games.py)" >&2; exit 1)
	$(PYTHON) tools/native/bot_games.py compare $(BOT_BASE) $(BOT_OUT) --bar $(if $(BOT_SAME),--same)

# native-test: the set's reference (tests/reference/<set>) the second
# machine and the inputs' source; logic_iface.py first (the logic's
# interface: tools/native/data/iface.md). The reference's recordings
# (tools/native/ref_record.py, a target a flow, REC_TARGETS: the reference
# replayed from its own script of the flow, kept in
# $(NB)/ref_cache/<the reference's key>-<the recorder's>/, REC_DIR: its
# pages at each handshake, logic_diff.py's and flow_diff.py's images and
# arch_test.py's zones; its render records with its sprite image and odd
# rows, n1's) made once for a reference and a recorder; n1 on the attract
# and goal flows' records and the six lanes made from the goal flow's; the
# ten flows against the reference (flow_script.py ref, a target a flow,
# FLOW_TESTS: the view between two builds with the ranking's page lifted,
# and the art check: every write into the sprite image held to our art and
# the whole image the model's at each handshake; the screens too: the
# endings' screen, its inks and screen A, at each handshake once open, and
# the start's lights as the screen shown showed them through the states
# 9-$0B, in turn, the green among them, compared past $0B: flow_script.py
# END_STATES, LIT_STATES; the sound's commands written before each
# handshake in v_sound_cmd's value's place, so that a change of timing
# alone is the same at every handshake); the autopilot's scripts of the
# ten made, replayed and held to the reference's (AUTO_TESTS);
# disc_test.py and arch_test.py driven by the reference's scripts; the
# screens' sprites and the ranking's cells and words in the recordings,
# each with an image in the packs from the set's image (screens.py check);
# logic_diff.py against the reference with the plans' tables from the
# set's image and texts and the display, the stage area and depth_buf
# compared; logic_spec.py with the reference's callees, the harness's stray
# writes compared too and the 4 slices held to the build's routines;
# flow_diff.py's cases ours (tools/native/data/flow_diff_cases.txt: their
# inputs in handshakes, the images the reference's recordings); hr_test.py
# and course_test.py on the set's image (course_test.py's cases on cross/
# decompiled); road_test.py (the set's road). reference.py check (the
# build the reference's or not, said, and the texts the reference pinned
# at its bless, the frozen texts and SET_DIR's files, each other refused,
# the endings' and the start's lights among them, which only the screens
# show); the texts before all else (native-pins, reference.py pins, the
# texts alone, a prerequisite of the recordings, the replays, the meters
# and the autopilot's, so that make -j starts none of them before a text
# other is refused). A set without a reference refused: bless it first
# (make native-bless).
REC_TARGETS := $(REF_FLOWS:%=native-ref-rec-%)
FLOW_TESTS := $(REF_FLOWS:%=native-flow-%)
REC_DIR = $$($(PYTHON) tools/native/ref_record.py --where $(REF) $(NB))
# the step's meter (tools/native/step_meter.py): the NOPs of the game's
# step, the race's and the demo's apart, the game driven by the
# reference's scripts of STEP_FLOWS (a target each: make -j runs them side
# by side); a report, nothing compared (and the sprites' per-line lists
# past their room, native-perline-test below: native-test's)
STEP_FLOWS := attract goal timeup
STEP_TESTS := $(STEP_FLOWS:%=native-step-%)
# the sound's runs (sound_test.py: the build's disc, its songs and effects,
# and each other effect set's disc, --quick): a target each, SOUND_TESTS
# (make -j runs them beside the recordings and the replays)
SOUND_TESTS := native-sound-test $(SOUND_SETS:%=native-sound-test-%)
.PHONY: $(REC_TARGETS) $(FLOW_TESTS) $(STEP_TESTS) $(SOUND_TESTS) native-pins
ifneq ($(wildcard $(REF)/ref.json),)
native-test: native-pins test-numbers $(B)/crosscountry.dsk $(B)/road/road.bin $(SOUND_SETS:%=$(NB)/sets/%/crosscountry.dsk) tools/cpcdbg/libcpcdbg.so $(SOUND_TESTS) $(REC_TARGETS) $(FLOW_TESTS) $(STEP_TESTS) native-autopilot-test native-perline-test
	$(PYTHON) tools/native/release_check.py --self-test
	$(PYTHON) tools/native/release_check.py
	$(PYTHON) tools/native/logic_iface.py
	$(PYTHON) tools/native/reference.py check $(REF) $(NB) $(B)/crosscountry.dsk --set=$(SET_DIR)
	d=$(REC_DIR); \
	$(PYTHON) tools/native/six_trace.py $(B)/road/road.bin $$d/rec_goal.bin $(NB)/six_lanes_ref.bin && \
	for t in $$d/rec_attract.bin $$d/rec_goal.bin $(NB)/six_lanes_ref.bin; do \
	    $(PYTHON) tools/native/n1_test.py $(B)/crosscountry.dsk $(NB)/core.sym $(B)/road/road.bin $$t || exit 1; \
	done
	$(PYTHON) tools/native/screens.py check $(SET_IMG) $(REC_DIR) $(REF_FLOWS)
	for u in "" --untimed; do \
	    $(PYTHON) tools/native/disc_test.py $(B)/crosscountry.dsk $(NB)/core.sym $(REF)/flow_attract.script $$u --min=$(DISC_MIN_attract) || exit 1; \
	    $(PYTHON) tools/native/disc_test.py $(B)/crosscountry.dsk $(NB)/core.sym $(REF)/flow_timeup.script $$u --min=$(DISC_MIN_timeup) || exit 1; \
	    $(PYTHON) tools/native/disc_test.py $(B)/crosscountry.dsk $(NB)/core.sym $(REF)/flow_goal.script $$u --min=$(DISC_MIN_goal) || exit 1; \
	done
	$(PYTHON) tools/native/disc_test.py $(B)/crosscountry.dsk $(NB)/core.sym $(REF)/flow_timeup.script --inject --hmax=600 --min=Xl:1,song:1
	for p in $(PUTBACK); do \
	    k=$${p%%/*}; r=$${p#*/}; n=$${r%%/*}; m=$${r#*/}; i=$$(echo $$k | tr , '\n' | wc -l); \
	    t=timeup; case $$m in */*) t=$${m#*/}; m=$${m%%/*};; esac; \
	    $(PYTHON) tools/native/disc_test.py $(B)/crosscountry.dsk $(NB)/core.sym $(REF)/flow_$$t.script --putback=$$k --hmax=$$n --min=$$m || exit 1; \
	    $(PYTHON) tools/native/disc_test.py $(B)/crosscountry.dsk $(NB)/core.sym $(REF)/flow_$$t.script --putback=$$k --stub-di --hmax=$$n --min=$$m,IFF:$$i || exit 1; \
	done
	$(PYTHON) tools/native/hr_test.py $(B)/crosscountry.dsk $(NB)/core.sym --ours
	$(PYTHON) tools/native/logic_diff.py $(B)/crosscountry.dsk $(NB)/core.sym --quick --mutants --ref=$(REF) --rec=$(REC_DIR) --set=$(SET_DIR)
	$(PYTHON) tools/native/logic_spec.py $(NB) --rec=$(REC_DIR) --set=$(SET_DIR) --ref=$(REF)
	$(PYTHON) tools/native/flow_diff.py $(B)/crosscountry.dsk $(NB)/core.sym --quick --mutants --ref=$(REF) --rec=$(REC_DIR)
	$(PYTHON) tools/native/course_test.py --ours $(SET_DIR)
	$(PYTHON) tools/native/road_test.py $(SET_DIR)
	$(MAKE) --no-print-directory native-test-bare
	$(PYTHON) tools/native/music_test.py
	$(PYTHON) tools/native/music.py check $(EFFECTS)
	$(PYTHON) tools/native/sound_equiv.py
	$(ARCH_TESTS)
native-pins:
	$(PYTHON) tools/native/reference.py pins $(REF) --set=$(SET_DIR)
$(REC_TARGETS): native-ref-rec-%: native-pins $(B)/crosscountry.dsk tools/cpcdbg/libcpcdbg.so
	$(PYTHON) tools/native/ref_record.py $(REF) $(NB) $*
$(FLOW_TESTS): native-flow-%: native-pins $(B)/crosscountry.dsk tools/cpcdbg/libcpcdbg.so
	$(PYTHON) tools/native/flow_script.py ref $(B)/crosscountry.dsk $(NB)/core.sym $* $(REF)
$(STEP_TESTS): native-step-%: native-pins $(B)/crosscountry.dsk tools/cpcdbg/libcpcdbg.so
	$(PYTHON) tools/native/step_meter.py $(B)/crosscountry.dsk $(NB)/core.sym $(REF)/flow_$*.script
native-sound-test: native-pins $(B)/crosscountry.dsk tools/cpcdbg/libcpcdbg.so
	$(PYTHON) tools/native/sound_test.py $(B)/crosscountry.dsk $(NB)/core.sym $(NB)/sound.sym 600 $(MUSIC:%=--song=%)
$(SOUND_SETS:%=native-sound-test-%): native-sound-test-%: native-pins $(NB)/sets/%/crosscountry.dsk tools/cpcdbg/libcpcdbg.so
	$(PYTHON) tools/native/sound_test.py $(NB)/sets/$*/crosscountry.dsk $(NB)/core.sym $(NB)/sets/$*/sound.sym 600 $(filter-out --song=fx=%,$(MUSIC:%=--song=%)) --song=fx=tools/native/music/$*.sfx --quick
else
native-test:
	@echo "make native-test: the courses $(SET_DIR) have no reference ($(REF)): bless it first: make native-bless" >&2; exit 1
endif

# native-test-bare (native-test's; a set with a reference, its reference's
# recordings the cases' images): SET_DIR's set with its traffic's models
# `models random` (BARE_SET), so that the code only that assembles
# (traffic.asm's TC_BY_SPEED 0, a car's model by a random number) is built
# and tested, apart in $(BARE): the set's disc made and its routines held
# to logic_spec.py's models, their callees its own (--callees=own: the
# traffic's starts on the random branch among them; the harness's stray
# writes and the 4 slices too), and the random branch's mutant (tc_make's
# `and 6` an `and 4`, a model 1 or 3 alone) caught by tc3_start's and
# tc4_start's (--mutants). The set's other texts SET_DIR's, or ours where
# it has none (DEFAULT_TEXTS), so that set is SET_DIR's own build byte for
# byte but the traffic's models
BARE := $(B)/bare
BARE_SET := $(BARE)/set
BARE_MAKE = $(MAKE) --no-print-directory B=$(BARE) COURSES=$(BARE_SET) $(BARE)/crosscountry.dsk
.PHONY: native-test-bare
$(BARE_SET)/set.course: $(wildcard $(SET_DIR)/*) $(DEFAULT_TEXTS)
	rm -rf $(BARE_SET)
	mkdir -p $(BARE_SET)
	cp $(filter-out $(SET_DIR)/traffic.txt,$(wildcard $(SET_DIR)/*)) $(BARE_SET)/
	{ grep -v '^models' $(or $(wildcard $(SET_DIR)/traffic.txt),tools/native/courses/cross/traffic.txt); echo 'models  random'; } > $(BARE_SET)/traffic.txt
ifneq ($(wildcard $(REF)/ref.json),)
native-test-bare: $(BARE_SET)/set.course $(REC_TARGETS) tools/cpcdbg/libcpcdbg.so
	$(BARE_MAKE)
	$(PYTHON) tools/native/logic_spec.py $(BARE)/native --rec=$(REC_DIR) --set=$(BARE_SET) --ref=$(REF) --callees=own --mutants
else
native-test-bare:
	@echo "make native-test-bare: the courses $(SET_DIR) have no reference ($(REF), its recordings): bless it first: make native-bless" >&2; exit 1
endif

# our own driver's mutants (tools/native/sound_mutants.py; make's disc):
# each a change to sound.asm, ay_model.py or music.py that the fast tests
# (sound_test.py --fast, sound_equiv.py --fast against the golden data,
# music_test.py --fast) must catch
native-sound-mutants: $(B)/crosscountry.dsk tools/cpcdbg/libcpcdbg.so
	$(PYTHON) tools/native/sound_mutants.py

# what the tests run of the logic: the ten flows replayed from the
# reference's scripts (flow_script.py record: as native-test's
# flow_script.py ref drives the game), each profiled in tools/cpcdbg from
# the game's entry on (logic_cover.py run: COVER_J side by side), and
# logic_diff.py's and flow_diff.py's cases against the reference (its
# recordings their images); per instruction of the logic in the game and
# per step (tools/native/data/iface.md's tables), the instructions run,
# never run (and which of those the cases reach), run by one run alone:
# $(NB)/logic_cover.txt (~15 min with -j15: the cases ~10)
COVER_J ?= 15
native-logic-cover: $(B)/crosscountry.dsk $(REC_TARGETS) tools/cpcdbg/libcpcdbg.so
	rm -rf $(NB)/cover
	$(PYTHON) tools/native/logic_cover.py run $(NB)/cover "--flows=$(REF_FLOWS)" --ref=$(REF) -j$(COVER_J) --b=$(B)
	$(PYTHON) tools/native/logic_diff.py $(B)/crosscountry.dsk $(NB)/core.sym --ref=$(REF) --rec=$(REC_DIR) --set=$(SET_DIR) --cover=$(NB)/cover/logic_diff.cov >/dev/null
	$(PYTHON) tools/native/flow_diff.py $(B)/crosscountry.dsk $(NB)/core.sym --ref=$(REF) --rec=$(REC_DIR) --cover=$(NB)/cover/flow_diff.cov >/dev/null
	$(PYTHON) tools/native/logic_cover.py report $(NB)/cover $(NB)/logic_cover.txt --with=$(NB)/cover/logic_diff.cov,$(NB)/cover/flow_diff.cov --b=$(B)

# the sprites' per-line lists past their room (src/native/sprites.asm
# SPR_LINE_SH): no line the tests draw holds more than 16, so the tests
# above never take that path. A disc whose lines hold 4 (in $(B)/perline: a
# copy of the build but the tests' files, the core assembled again with
# CORE_DEFS; the lists' room kept, so that what follows them is where the
# game's is), n1 on the reference's recording of the time up flow
# (PERLINE_REC: 895 lines with more than 4, 5 shown with those left out;
# the goal flow's 513 and 3): each step's lists, the index's writes and the
# lines shown checked (n1_test.py N1_PER_LINE)
PERLINE_SH := 2
PERLINE_REC := timeup
native-perline-test: $(B)/crosscountry.dsk native-ref-rec-$(PERLINE_REC) tools/cpcdbg/libcpcdbg.so
	rm -rf $(B)/perline
	mkdir -p $(B)/perline/native
	cp -a $(B)/cpc $(B)/road $(B)/perline/
	cp -a $(filter-out $(NB)/ref_cache $(NB)/cover $(NB)/auto $(NB)/bot $(NB)/six_lanes%,$(wildcard $(NB)/*)) $(B)/perline/native/
	rm $(B)/perline/native/core.bin
	$(MAKE) --no-print-directory B=$(B)/perline CORE_DEFS=-DSPR_LINE_SH=$(PERLINE_SH) $(B)/perline/crosscountry.dsk
	N1_PER_LINE=$$((1 << $(PERLINE_SH))) $(PYTHON) tools/native/n1_test.py $(B)/perline/crosscountry.dsk $(B)/perline/native/core.sym $(B)/road/road.bin $(REC_DIR)/rec_$(PERLINE_REC).bin

clean:
	rm -rf $(B)
