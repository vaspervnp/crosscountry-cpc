# The logic's interface

The tables `tools/native/logic_iface.py` checks the native's sources
against (make native-test) and `logic_cover.py` reads: the logic's
variables and the render state's fields the native's own code names,
course.asm's and flow.asm's routines, the files of ours and the logic's
steps. A table is known by its header's first two cells, so those stay
as they are.

## How the check reads them

`logic_iface.py` reads every statement of `src/native/*.asm` that is not
the logic's (the generated units are not read; the logic is a routine of
course.asm or flow.asm the table below gives as `ours: Lxxxx` and a file
of the table of ours) and finds each name, in any case as rasm reads it,
of a logic's variable or a field of the render state, of a kind:
`r` read by name, `w` written by name, `a` its address taken (what goes
through it, the table says), `d` defined there, `c` in a check (`assert`)
or another's definition (`equ`). The tables below are the list: per
variable or field, its files and kinds exactly. A name the native starts
to use, or uses another way, fails make native-test until it is written
here; so does a row no code uses any more, a field state.asm doesn't
have, a variable the logic owns that native code writes by name, a
routine of course.asm or flow.asm with code or a variable that the
table doesn't classify.

*Owner*: `logic`, only the logic's code writes it (the native reads); `native`,
our code keeps it (the logic reads it, or nothing but the tests);
`both`.

## The render state

| Field | Bytes | Uses | What |
|---|---|---|---|
| `rs_state` | 1 | — | the game's state ($C102): the render harness's record only (n1_test.py); the game's renderer reads v_state's snapshot instead (core.asm snap_state) |
| `rs_shape` | 1 | course.asm w, road.asm r | the road's shape (v_shape; #FF none): course_out |
| `rs_phase` | 1 | course.asm w, sprites.asm r | the band phase 0-5 (v_band_phase's high byte): course_out |
| `rs_scroll` | 50 | arch.asm ac, core.asm a, course.asm ac, road.asm a | per pair of lines its scroll (the scroll table's, v_scroll_table's page; in the fork's split both tables on alternate pairs): course_out |
| `rs_masks` | 26 | course.asm c, horizon.asm a, road_draw.asm a | per row its mask (mask_rows, rm_build's): course_out, by de after rs_scroll |
| `rs_car_frame` | 1 | core.asm rw, road_draw.asm r | the car's frame (v_car_frame, leaning as just steered: car_lean, player_out's; a big frame's tiles one group kept on the screen: spr_lim's, core.asm) |
| `rs_car_top` | 1 | player.asm w, road_draw.asm r | the car's top line (car_top, from its frame's layout: sat_out) |
| `rs_score` | 4 | course.asm a, hud_draw.asm a | the score ($DE21-$DE24, BCD): course_out |
| `rs_time` | 1 | hud_draw.asm a | the time (v_time, BCD): course_out, by de after rs_score |
| `rs_speed` | 2 | course.asm w, hud_draw.asm r, player.asm w, sprites.asm r | the speed (v_speed): course_out, then player_out the same |
| `rs_gear` | 1 | course.asm w, hud_draw.asm r, player.asm w | the gear (v_gear): course_out, then player_out the same |
| `rs_hud` | 1 | core.asm r, course.asm w, horizon.asm r, hud.asm r, hud_draw.asm r, sprites.asm r | the HUD shown (v_hud_off 0; the car's big frames kept below it: spr_lim's, core.asm) |
| `rs_sprites` | 193 | core.asm a, objects.asm wa, sprites.asm a | the sprites: their number, then y, x, tile each (the sprite table's, sprites_out; the car's big frame's least y: spr_lim's, core.asm) |
| `rs_n` | 2 | core.asm r | (the render harness's record's number) |

## The logic's variables the native names

| Variable | Owner | Uses | What |
|---|---|---|---|
| `v_sound_cmd` | both | sprites.asm a | the sound's command ($81-$90): the logic's request, taken by the interrupt (snd_irq_tick: read, then 0) |
| `v_state` | logic | core.asm rac, logic.asm r | the game's state: the step's snapshot for start.asm and texts.asm (snap_state), the car's lean (car_lean: in a race only), the harnesses' race (logic_step: flow off) |
| `v_pad` | logic | core.asm ac | the joypad held (job_pad): the car's lean as just read (car_lean) |
| `v_pad_new` | logic | road_draw.asm r | the joypad's new presses: the music select's dial (music_dial: a press steps it) |
| `v_frame_job` | native | flow.asm w | the frame's job (flow_frame's, 0 after it) |
| `v_screen_timer` | logic | ending.asm r | the screen's timer (job_timer, the jobs'): the ending's script's clock |
| `v_paused` | logic | flow.asm r | paused (nmi_pause): flow_frame holds the job |
| `v_frame_shown` | native | core.asm w, gfx.asm a | the frame the image's car tiles hold (img_player's), the crowd's (gfx_crowd: img_crowd's) |
| `v_level` | logic | disc_job_x.asm r | the level (0-4): the next stage read ahead at the fork as sg_pick will pick it (fork_ahead), none at the goal's (level 4) |
| `v_stream_queue` | native | gfx.asm a, sprites.asm r | the tile streamer's queue (its timing the logic's: gfx.asm), img_stream |
| `v_speed` | logic | course.asm r, player.asm r | the speed: rs_speed |
| `v_band_phase` | logic | course.asm r, sprites.asm r | the band phase (ph_step, ph_add): rs_phase; the sprites' still while it is (the pause) |
| `v_shape_rows` | logic | course.asm r | the shape's record, its first byte (its rows): the horizon's (HZ_192) |
| `v_shape_pitch` | logic | core.asm ac | the shape's pitch (its record's last byte): the car's lean's frame (car_lean) |
| `v_bg_scroll` | logic | course.asm r | the background's scroll (cv_bg_scroll; v_bg_scroll_hi with it): the horizon's (HZ_B1) |
| `v_shape` | logic | course.asm r | the road's shape: rs_shape |
| `v_masks_redo` | both | objects.asm w | the row masks to be taken again (#FF): gate_masks |
| `v_gear` | logic | course.asm r, ending.asm r, player.asm r | the gear: rs_gear, the ending's HUD |
| `v_under_way` | logic | core.asm ac | the car under way (cr_step): its lean (car_lean) |
| `v_crash` | logic | core.asm ac | a crash (#FF): no lean |
| `v_off_road` | logic | core.asm ac | the fork's steering (2, with v_fork_steer: steered): no lean |
| `v_bars` | logic | screen.asm r | the music select's level (0-7): its meter |
| `v_lights` | logic | texts.asm a | the start's lights (cd_lights): the banner's (peek1) |
| `v_stage` | logic | core.asm rc, disc_job_x.asm a, flow.asm r, gate.asm r, objects.asm r, sprites.asm r | the stage: its colours, lists, horizon, gate, the arches' design, the ending's screen; the next stage read ahead at the fork (fork_ahead: through HL in v_fork_way's page, core.asm's assert) |
| `v_fork` | logic | course.asm r | the fork (1 its sign, 2 its split, 3 to the next stage): course_out's tables |
| `v_fork_way` | logic | core.asm c, disc_job_x.asm a | the fork's way (stage_fork's): the next stage read ahead at the fork as sg_pick will pick it (fork_ahead, while v_fork is 3: through HL, v_stage in its page, core.asm's assert) |
| `v_sign_frame` | logic | gfx.asm a, sprites.asm a | the sign's frame ($28-$50): its tiles (gfx_sign, img_sign's) |
| `v_slot3_shown` | native | core.asm wa | the traffic's first model in the image (img_models's) |
| `v_slot4_shown` | native | core.asm wa | its second |
| `v_slot3_model` | logic | core.asm r | the traffic's first car's model (its number 1-4) |
| `v_slot4_model` | logic | core.asm r | its second |
| `v_road_lit` | logic | core.asm r | the road's colours, lit and dark: stage_inks |
| `v_marks_lit` | logic | core.asm r | the road's marks' colour: stage_inks |
| `v_fade_next` | logic | core.asm r | the stage's palettes, where (bank 5; 0: its start's): stage_inks |
| `v_fork_steer` | logic | core.asm r | the fork's steering on: no lean |
| `v_gate_size` | logic | gate.asm ar | the gate's size (8 far .. 1 near; ro_gate_or_arches's) |
| `v_goal` | logic | core.asm r | the goal (goal_step's): no lean, no traffic's models |
| `v_bonus_seconds` | logic | texts.asm a | the goal's bonus, its seconds (txt_vdp_bonus) |
| `v_bonus_tenths` | logic | texts.asm a | its tenths |
| `v_horizon_row` | logic | course.asm r | the horizon's row (the hills: gs_shape_set): HZ_246 |
| `v_arches_on` | logic | objects.asm r | the arches on (arch_tiles) |
| `v_bonus` | logic | core.asm r | the goal's bonus shown: snap_bonus |
| `v_ending_car_shown` | native | ending.asm a, gfx.asm a | the ending's car's frame in the image (gfx_ending: img_ending's) |
| `v_ending_car_on` | both | ending.asm r, gfx.asm a | its frames to come (0 after the last: gfx_ending) |
| `v_objects_still` | both | objects.asm w | v_arch_size1, size 1's arch (#FF, by v_objects_still+1: arch_tiles) |
| `v_slot0_frame` | logic | gfx.asm a | the crowd's frame (img_crowd's) |
| `v_car_object` | logic | core.asm r | the car's object type (v_car_frame its frame): car_lean |
| `v_car_frame` | logic | core.asm r, ending.asm r, gfx.asm a | the car's frame: rs_car_frame, the image's car tiles, the ending's car |
| `v_slot3` | logic | core.asm r | traffic slot 1's type: img_models |
| `v_slot3_frame` | logic | core.asm r | its model |
| `v_slot4` | logic | core.asm r | traffic slot 2's type |
| `v_slot4_frame` | logic | core.asm r | its model |
| `v_slot5` | logic | objects.asm a | the objects from slot 5: the arches' (type $1E, its size) |
| `v_sat` | logic | core.asm acd, objects.asm ac, screen.asm a | the sprite table, y (v_sat_x: x, tile): its place (base 0, 256-aligned), sprites_out's, the static screens' sprites |
| `v_sat_y_rest` | logic | core.asm d | (v_sat + 1: clear_sprites clears them in one go) |
| `v_sat_x` | logic | core.asm d, objects.asm ac | the sprite table's x and tile |
| `v_scroll_table` | logic | course.asm a | the scroll table's page (the fork's second $CC00): course_out's |
| `v_rank_screen` | both | gfx.asm a, screen.asm a | the ranking's screen: bank 13's image unpacked there (gfx_rank), the names written in (the logic), drawn (screen.asm) |
| `v_rank_letters` | native | flow.asm a | the ranking's letters (rank_letters: bank 13's) |
| `v_rank_letters_lower` | native | flow.asm a | their second row |
| `v_time` | logic | course.asm r, ending.asm r | the time (BCD): rs_time |
| `v_lap_tiles` | logic | texts.asm a | the lap's time (lap_time) |
| `v_lap_shown` | logic | core.asm r | the lap's time shown, counting down (lap_shown): snap_lap |
| `v_score` | logic | course.asm a, ending.asm a | the score (4 BCD bytes): rs_score |
| `v_hud_off` | logic | course.asm r | the HUD off (0 shown): rs_hud |
| `v_music_choice` | both | flow.asm r, road_draw.asm a, screen.asm r | the music select's choice (0-2): music_dial steps it, the race's song (flow_race), the screen's |
| `v_demo_stage` | logic | road_draw.asm r | the demo's stage: its song (demo_song) |

## The routines in course.asm and flow.asm

A routine's labels are its own and those named *label*_... after it (a
`*` ends a name's stem); `ours` is native code (the glue); `ours: Lxxxx`
(the value a fixed tag) the logic: read as the logic by logic_iface.py,
counted by logic_cover.py as ours. The step is its step (below). A whole
file of the logic is a row of the table of ours, `| File (ours) | Step |
What |`, under this one.

| Routine (labels) | File | Kind | Step |
|---|---|---|---|
| `lap_shown` | course.asm | ours: $3F7D | 1.3 |
| `course_out` | course.asm | ours | |
| `flow_resume` `flow_first` `flow_frame` `flow_yield` `jp_hl` `flow_sound` | flow.asm | ours | |
| `FRAMES_AT` `JOBS_AT` `MAIN_AT` | flow.asm | ours | |
| `flow_demo` `flow_title` `flow_race` `flow_music` `flow_map` `flow_ending` `flow_rank` | flow.asm | ours | |
| `screen_open` `screen_close` `close_spr` `close_scr` `close_screen` `close_block` `crtc_set` `crtc_static` `crtc_race` | flow.asm | ours | |
| `ZERO_AT` | flow.asm | ours | |
| `rank_image` `rank_letters` | flow.asm | ours | |
| `vdp_off` `vdp_on` `fm_detect` `vdp_clear` `vdp_fill` `vdp_map` `vdp_raw` `vdp_font` `vdp_reg` `title_dissolve` `sound_reset` `sound_mute` | flow.asm | ours | |
| `flow_logo` | flow.asm | ours: $0E78 $0E61 | 1.1 |

| File (ours) | Step | What |
|---|---|---|
| `math.asm` | 1.2 | the arithmetic and the random numbers: math_mul8, math_mul16, math_mul16_signed, math_mul16_by_signed, math_div8, math_div16, math_div16_signed, math_random (the contracts below), the names its callers' |
| `score.asm` | 1.3 | the score's adder score_add, the clock clock_tick, the lap's time lap_time, the goal's bonus bonus_step (the contracts below) |
| `states.asm` | 1.4 | the flow's states but the race: clear_sprites, the title's card title_start title_step, the demo demo_start demo_step, the music select mus_start mus_step (its codes), the time up timeup_start timeup_step, the map map_start map_step and its marker mk_start mk_step, the high scores and the name entry rk_start rk_step (the specs below), the names flow.asm's state table and the objects' table call |
| `countdown.asm` | 1.5 | the race's start: cd_start, the countdown cd_step, the race on cd_race_on, the lights cd_lights, the flagman cd_flagman (the specs below), the names flow.asm's state table, flow_race, job_lights and the objects' table call |
| `goal.asm` | 1.6 | the goal goal_step, the ending's start goal_ending_start and step goal_ending_step, the endings' objects (types `#1F`-`#35`) and their mover en_mover (the specs below), the names race_loop, flow_ending, flow.asm's state table and the objects' table call |
| `traffic.asm` | 1.7 | the traffic's cars (types `#0F`-`#12`: their starts tc3_start tc4_start and steps tc3_step tc4_step, the touch tc_touch), the car's collisions col_check, the spawners spawn_roadside (the roadside objects) and spawn_traffic (the traffic) (the specs below), the names the objects' table, the car's object's calls and course.asm's job12 |
| `roadside.asm` | 1.8 | the roadside objects: the signs ro_sign_left ro_sign_right (types 5-8), the start grid's cars ro_grid_left ro_grid_right (9, `#0A`), the fork's gate's wait ro_gate_wait (`#0B`), the checkpoint's gate ro_checkpoint (`#0C`), the time up's sign ro_timeup_start ro_timeup_step (`#18`, `#19`), the arches' mark ro_arch_mark (`#1C`) and the arches ro_arch_start ro_arch_step (`#1D`, `#1E`), the logo ro_logo_start ro_logo_step (`#36`, `#37`); the gate's flags ro_gate_or_arches ro_masks_again (the specs below), the names the objects' table, gate.asm's gate_step and course.asm's race_part2 |
| `project.asm` | 1.9 | the projection: the traffic's pr_car3 pr_car4, the roadside objects' pr_roadside_left pr_roadside_right; the depth lists pl_add and their sprites pl_sprites (the specs below), the names the objects' steps and the race loop, the start's and the demo's call |
| `sprite_out.asm` | 1.9 | the sprite output sat_out (base 0's, objects_core.asm's) (the specs below), the name pl_sprites and the objects' handlers' `jp sat_out` call |
| `engine.asm` | 1.10a | the engine: the physics' start en_init, a step en_step (the controls, the gears, the revs, the speed: the specs below), the names course.asm's race_part1 and race_part3, the countdown's and the starts' calls |
| `steer.asm` | 1.10b | the steering and the distance: a race step st_steer (the target, the lean, across the road, the distance run, the bends' pulls, the horizon's scroll back, a bump's push, the sand, the road's edges, the squeal, the points, the fork's steering, a crash's end: the specs below) and the demo's drive st_demo_drive, the name course.asm's race_part1 calls |
| `carobj.asm` | 1.10c | the car's objects: the car's start cr_start and race step cr_step (its picture, a hit's outcome, the shake off the road), the smoke's sm_start and sm_step, the bump cr_bump, the second spin cr_second_spin and the crashes cr_crash_flight (the flight), cr_crash_spin (the spin), cr_crash_hop (the hop) (the specs below), the names the objects' table uses |
| `geometry.asm` | 1.11a | the road's geometry: the shapes gs_step (each race step: the shape list, a sequence's pairs, a graphics set) and gs_flat_road (the flat road), the curves and their profiles cv_step, the background's scroll cv_bg_scroll (the specs below), the names course.asm's race_part1 and race_part2, countdown.asm's, states.asm's and stage_step's calls |
| `stage.asm` | 1.11b | the stages and their colours: a race step's stage's part stage_step (the stage's end, the fork, the next stage, its checkpoint and gate), a stage's lists stage_lists, objects stage_objects and time stage_time, the band's phase and a stage's fading colours ph_step (with course_loop's phases, ph_step a times), a stage's road colours stage_road_colours (the specs below), the names course.asm's race_part1, countdown.asm's and states.asm's calls |
| `scroll.asm` | 1.11c | the scroll table and the row masks: a race step's scroll table tb_build (the profile as it is, the other way on the other road, both roads on the fork's straight, tb_fork's) and row masks rm_build (natively mask_rows) (the specs below), the names course.asm's race_part1 and race_part3 call |
| `objloop.asm` | 1.12a | the object loop ob_loop (each slot's step by its type, through the objects' table: ob_type, the jump only it calls, in it) and an object's slot cleared ob_slot_clear (the specs below), the names course.asm's race_part2, countdown.asm's, states.asm's and goal.asm's calls and the objects' starts' |
| `race.asm` | 1.12b | the race loop race_loop (race_step's and the demo's: its four frames each handed its job, the steps between them in the game's order, the sprites' rows' order turned, the lap's time shown, the goal, the spawners, the fork's straight's first loop done), and course_loop, the traces' race loop (the specs below); the name course.asm's race_step and states.asm's demo_step call, logic.asm's course_loop |
| `jobs.asm` | 1.12b | the race loop's frames' jobs: #C job_race_car, #E job_race_pad, #10 job_race_sign, #12 job_race_scroll (the specs below), the names frames.asm's flow_jobs names |
| `frames.asm` | 1.12c | the pause's key nmi_pause (flow.asm's flow_frame asks it at every frame), the jobs' table flow_jobs and the other states' jobs: job_pad_timer (2, 6) and job_map_entry (#16, #18) as one, job_title (4), job_music (8), job_lights (A), job_timeup (#14), job_timer (#1A), job_ending (#1C), job_none (0 and #1E: none natively), the joypad job_pad (the specs below), the names flow.asm's flow_frame and jobs.asm's job_race_pad call |
| `main.asm` | 1.12c | the game's start flow_start (the pages cleared, the high scores, the start's values) and the main loop flow_main with the states' table flow_states (the specs below), the names flow.asm's flow_first and the states' jumps call |

## The logic's steps

The steps the Step columns above name (logic_cover.py counts by them),
each its part of the logic and the files or routines of ours that hold it:

| Step | What | Ours |
|---|---|---|
| 1.1 | the dead code: the logo's state, the music select's paddle | flow_logo |
| 1.2 | the arithmetic and the random numbers | math.asm |
| 1.3 | the score, the clock, the lap's time, the goal's bonus | score.asm, lap_shown |
| 1.4 | the flow's states but the race | states.asm |
| 1.5 | the race's start: the countdown, the lights, the start grid, the flagman | countdown.asm (the music select's codes states.asm's) |
| 1.6 | the goal, the endings' objects | goal.asm |
| 1.7 | the spawners, the traffic | traffic.asm |
| 1.8 | the roadside objects, signs, the gate's flags, the arches' objects, GAME OVER | roadside.asm |
| 1.9 | the projection, the depth sort, the sprite table | sprite_out.asm, project.asm |
| 1.10a | the player's engine: the controls, the gears, the revs, the speed | engine.asm |
| 1.10b | the player's steering and distance | steer.asm |
| 1.10c | the player's car: its picture, the crashes, the spins | carobj.asm |
| 1.11a | the road's geometry: the shapes, the curves, the background's scroll | geometry.asm |
| 1.11b | the course engine: the stages and their colours | stage.asm |
| 1.11c | the course engine: the scroll table and the masks | scroll.asm |
| 1.12a | the object loop: each slot's step by its type, a slot cleared | objloop.asm (the objects' table: rehost.py's obj_types) |
| 1.12b | the race loop and its frame jobs | race.asm, jobs.asm |
| 1.12c | the main loop, the pause, the other states' jobs | frames.asm, main.asm |
