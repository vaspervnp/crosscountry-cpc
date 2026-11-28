; The flow's states, our own: the title's card, the demo, the music select,
; the time up, the map and its marker, the high scores and the name entry,
; each written to its spec, under the names flow.asm's state table and the
; objects' table call (title_start, title_step, demo_start, demo_step,
; mus_start, mus_step, timeup_start, timeup_step, map_start, map_step,
; rk_start, rk_step; the marker's mk_start, mk_step; clear_sprites, the
; sprites hidden, every start's last; clear_race, the race's RAM, the demo's
; and the race's start). The variables are the logic's, in their pages
; (ram_vars.asm). The native draws its own screens: of the logic's VRAM loads
; only the sprite image's are the native's (vdp_planar: gfx.py's entries, by
; the unpack's number, gfx.txt's), the stage's (stage_gfx) and the ranking's
; image and letters (rank_image, rank_letters); the display (its VDP's
; registers, its palette, its name table) not at all.  Placed with the flow in
; the screens' tails (tools/native/tails.py: each label a block, its jumps
; absolute there).

; --- a state's start, its end ----------------------------------------------
; Every step a frame (a handshake, flow_frame: A the job). A state's end, in
; each step: a button (v_pad_new's #30) or the screen's timer (v_screen_timer) out.

; the state A from the next frame on, the screen's timer HL frames
st_go:
        ld (v_state),a
        ld (v_screen_timer),hl
        ret

; B blocks of 16 bytes below DE filled with HL, by the stack (the
; interrupts off: every caller's)
fill16:
        ld (fill_sp+1),sp
        ex de,hl
        ld sp,hl
        ex de,hl
fill16_k:
        push hl
        push hl
        push hl
        push hl
        push hl
        push hl
        push hl
        push hl
        djnz fill16_k
fill_sp:
        ld sp,0
        ret

; the objects' slots ($C300-$C4FF) empty, the interrupts off meanwhile (the
; map's start, map_start, and the ending's, goal_ending_start: goal.asm)
slots_clear:
        di
        ld hl,0
        ld de,v_slots+#200
        ld b,#200/16
        call fill16
        ei
        ret

; clear_sprites: the sprite table hidden ($C600-$C63F, the 64 y's, #E0; $C640-$C6FF,
; their x's and tiles, 0), then a frame of job #1E
clear_sprites:
        di
        ld hl,0
        ld de,v_sat+#100
        ld b,12
        call fill16
        ld hl,#E0E0
        ld de,v_sat+#40
        ld b,4
        call fill16
        ei
        ld a,#1E
        jp flow_frame

; clear_race (demo_start's, cd_start's): the race's RAM, $C11B-$DA1A, 0 where the
; native keeps it: $C11B-$C4FF, $CA00-$CCFF, $CE00-$D0FF one run here,
; $D400-$D9FF another (the rest isn't the native's); from each run's top
; down by the stack, 16 bytes a loop (the interrupts off: both callers')
        assert v_profile == v_sound_cmd+#500 && v_depth_lists == v_profile+#300
clear_race:
        ld (clear_sp+1),sp
        ld hl,v_frame_shown
        xor a
        ld b,5
clear_c11b:
        ld (hl),a
        inc l
        djnz clear_c11b             ; ($C11B-$C11F; then from $C120)
        ld h,a
        ld l,a
        ld sp,v_depth_lists+#300
        ld b,(v_depth_lists+#300-v_frame_shown-5)/16
clear_c120:
        push hl
        push hl
        push hl
        push hl
        push hl
        push hl
        push hl
        push hl
        djnz clear_c120
        ld sp,v_rank_screen+#600
        ld b,#600/16
clear_d400:
        push hl
        push hl
        push hl
        push hl
        push hl
        push hl
        push hl
        push hl
        djnz clear_d400
clear_sp:
        ld sp,0
        ret

; --- the title's card (states 2, 3) -----------------------------------------
; state 2's start (flow.asm flow_demo, the demo's last picture its card):
; the logo's next picture of 8 (v_logo_picture), its pace (v_logo_pace: 32 x tit_pace's),
; its steps from nothing ($DE32-$DE35 1, 0, 0, 0; job_title's from v_capture_nametable
; #3A90, v_capture_tiles #5000); slot 0's object #88 (v_slot0_y), the score not counted
; (v_hud_off), the start's flags off (v_objects_still); 600 frames (v_screen_timer). Then the card
; (job #04, which counts the timer down) till 34 frames are gone, state 3
title_start:
        ld hl,v_logo_picture
        ld a,(hl)
        inc a
        and 7
        ld (hl),a
        ld e,a
        ld d,0
        ld hl,tit_pace
        add hl,de
        ld l,(hl)
        ld h,d
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld (v_logo_pace),hl
        ld hl,#3A90
        ld (v_capture_nametable),hl
        ld h,#50
        ld l,d
        ld (v_capture_tiles),hl
        ld e,d
        ld (v_logo_step),de
        inc e
        ld (v_capture_step),de
        ld a,#88
        ld (v_slot0_y),a
        ld a,#FF
        ld (v_hud_off),a
        ld (v_objects_still),a
        ld hl,600
        ld (v_screen_timer),hl
tit_card:
        ld a,#04
        call flow_frame
        call ob_loop
        call pl_sprites
        ld hl,v_sprite_order
        ld a,(hl)
        cpl
        ld (hl),a
        ld a,(v_screen_timer)
        cp (600-34)&#FF
        jr nz,tit_card
        ld a,3
        ld (v_state),a
        ret
tit_pace:                           ; (the pace / 32: #60 #A0 #C0 #120 #160 #180 #1A0 #200)
        db 3,5,6,9,11,12,13,16

; state 3: a frame of the card; while the logo dissolves in (v_logo_in 0), every
; 4th frame (v_logo_tick, from 3 down past 0) its step v_logo_step #20 on: from the pace
; (v_logo_pace) on, what is over + 1, and that in v_logo_in when 4 or more (the logo
; in); a button the music select (6), the timer out the high scores (#10)
title_step:
        ld a,#04
        call flow_frame
        call ob_loop
        call pl_sprites
        ld hl,v_sprite_order
        ld a,(hl)
        cpl
        ld (hl),a
        ld a,(v_logo_in)
        or a
        jr nz,tit_ends
        ld hl,v_logo_tick
        dec (hl)
        jp p,tit_ends
        ld (hl),3
        ld hl,(v_logo_step)
        ld bc,#20
        add hl,bc                   ; (no carry: the step under #200)
        ld de,(v_logo_pace)
        sbc hl,de
        jr nc,tit_over
        add hl,de                   ; (under the pace: the step as it is)
        ld (v_logo_step),hl
        jr tit_ends
tit_over:
        inc hl
        ld (v_logo_step),hl
        ld a,3
        cp l
        jr nc,tit_ends
        ld a,l
        ld (v_logo_in),a
tit_ends:
        ld hl,(v_screen_timer)
        ld a,h
        or l
        ld a,(v_pad_new)
        jr z,tit_out
        and #30
        ret z
tit_music:
        ld a,6
        ld (v_state),a
        ret
tit_out:                            ; (the timer out: a button still the music select)
        and #30
        jr nz,tit_music
        ld a,#10
        ld (v_state),a
        ret

; --- the demo (states 4, 5) -------------------------------------------------
; state 4's start (flow.asm flow_title: the race's view, the demo's song
; read): a race the autopilot drives for 455 steps (v_screen_timer) on the stage
; v_demo_stage (v_stage; the next demo's v_demo_stage, 0 again at 15), the score not
; counted (v_hud_off), no press (v_pad_new), its song (v_sound_cmd: demo_songs, #8E + the
; stage mod 3); the race's RAM cleared (clear_race); the stage's road
; colours (stage_road_colours: b10_stage_colours, its record 6 bytes a stage), objects, lists
; and backdrop (as a race's); slot 0 the logo (#36: ro_logo_start), 1 the car
; (#01: cr_start makes it), 2 the traffic's spawner (#03); en_init, no road shape (shape_none), the lanes
; (v_spawn_wait #3F3F), v_demo_drive #FFFF, the time (v_time #63); clear_sprites, then state 5
demo_start:
        di
        call sound_reset
        call clear_race
        xor a
        ld (v_pad_new),a
        dec a
        ld (v_hud_off),a
        ld hl,455
        ld a,5
        call st_go
        ld hl,v_demo_stage
        ld a,(hl)
        ld (v_stage),a
        ld c,a
        inc a
        cp 15
        jr c,demo_next
        xor a
demo_next:
        ld (hl),a
        ld b,0
        ld hl,demo_songs
        add hl,bc
        ld a,(hl)
        ld (v_sound_cmd),a
        inc c
        ld hl,b10_stage_colours-6
        ld de,6
demo_record:
        add hl,de
        dec c
        jr nz,demo_record
        call stage_road_colours
        call stage_objects                  ; (stage.asm: ours)
        call stage_lists
        call stage_gfx
        ld hl,v_slots
        ld (hl),#36
        ld l,v_car_object&#FF
        ld (hl),#01
        ld l,v_slot2&#FF
        ld (hl),#03
        call en_init
        call gs_flat_road
        ld hl,#3F3F
        ld (v_spawn_wait),hl
        ld hl,#FFFF
        ld (v_demo_drive),hl
        ld a,#63
        ld (v_time),a
        ei
        jp clear_sprites
demo_songs:                         ; (by the stage: #8E + its mod 3)
        db #8E,#8F,#90,#8E,#8F,#90,#8E,#8F,#90,#8E,#8F,#90,#8E,#8F,#90

; state 5: while the demo's time lasts (v_screen_timer: one less a step) a race
; step (race_loop); a button the music select (6); its time out, on while
; on a road's shape (v_shape) but none and #15 (the six lanes' last) or the
; car crashes (v_fork_steer), else the title's card (2)
demo_step:
        ld hl,(v_screen_timer)
        ld a,h
        or l
        jr z,demo_out
        ld a,(v_pad_new)
        and #30
        jr nz,demo_music
        dec hl
        ld (v_screen_timer),hl
        jp race_loop
demo_out:
        ld a,(v_pad_new)
        and #30
        jr nz,demo_music
        ld a,(v_shape)
        or a
        jr z,demo_crash
        xor #15
        jp nz,race_loop
demo_crash:
        ld a,(v_fork_steer)
        or a
        jp nz,race_loop
        ld a,2
        ld (v_state),a
        ret
demo_music:
        ld a,6
        ld (v_state),a
        ret

; --- the music select (states 6, 7) -----------------------------------------
; state 6's start (flow.asm flow_music, then its screen): the sound reset;
; the FM's setting put aside (v_fm_saved) and off (v_fm_on); the score counted
; (v_hud_off 0), no code yet (v_sound_test_code 0), the first code from its first press
; (v_code_due mus_code1_presses), the choice and its drawn copy the middle song's (v_music_choice,
; v_music_drawn 1); the screen's song (v_sound_cmd #8C); 1,800 frames (v_screen_timer); its
; sprites (the bars); clear_sprites, then 7
mus_start:
        di
        call sound_reset
        ld hl,v_fm_on
        ld a,(hl)
        ld (v_fm_saved),a
        xor a
        ld (hl),a
        ld (v_hud_off),a
        ld (v_sound_test_code),a
        ld hl,mus_code1_presses
        ld (v_code_due),hl
        ld hl,#0101
        ld (v_music_choice),hl
        ld a,#8C
        ld (v_sound_cmd),a
        ld hl,1800
        ld a,7
        call st_go
        ld de,#6000
        ld hl,1                       ; (gfx.txt's unpack 1: music select sprites)
        call vdp_planar
        ei
        jp clear_sprites

; state 7: a frame of the music select (job #08). The bars (v_bars the
; target, v_bars_level the level) every 4th frame (v_bars_tick, from 3 down past 0): a
; level not at its target a target R & 7; at it, it falls 1 + R's bit 0
; only if under that (to below 0, wrapping). Then in the sound test (v_sound_test_code
; 1) mus_test; else the choice (music_dial: v_music_choice), the first code by the
; presses (v_sound_test_code #FF at its end), and a button or the timer out: the FM's
; setting back (v_fm_on), the race (8), or after the first code the sound
; test (v_sound_test_code 1, the second code from its first press: v_code_due mus_code2_presses; its
; sound v_sound_cmd: #84 with DOWN held alone, else the song chosen, #8E + v_music_choice
; & 3)
mus_step:
        ld a,#08
        call flow_frame
        ld hl,v_bars_tick
        dec (hl)
        jp p,mus_codes
        ld (hl),3
        ld hl,(v_bars)               ; (L the target, H the level)
        ld a,r
        ld c,a
        ld a,h
        cp l
        jr z,mus_fall
        ld a,c
        and 7
        ld (v_bars),a
        jr mus_codes
mus_fall:
        ld a,c
        and 1
        cpl                         ; (-1 - R's bit 0: the fall's negative)
        add a,h
        jr c,mus_codes              ; (not under it: the level stays)
        ld (v_bars+1),a              ; (v_bars_level)
mus_codes:
        ld a,(v_sound_test_code)
        dec a
        jr z,mus_test
        call music_dial
        ld a,b
        ld (v_music_choice),a
        ld a,(v_pad_new)
        or a
        call nz,mus_code1
        ld hl,(v_screen_timer)
        ld a,h
        or l
        ld a,(v_pad_new)
        jr z,mus_end
        and #30
        ret z
mus_end:
        ld a,(v_fm_saved)
        ld (v_fm_on),a
        ld hl,v_sound_test_code
        ld a,(hl)
        or a
        jr z,mus_race
        ld (hl),1
        ld hl,mus_code2_presses
        ld (v_code_due),hl
        ld a,(v_music_choice)
        and 3
        add a,#8E
        ld c,a
        ld a,(v_pad)
        and #0F
        xor 2
        ld a,c
        jr nz,mus_sound
        ld a,#84                    ; (DOWN held alone)
mus_sound:
        ld (v_sound_cmd),a
        ret
mus_race:
        ld a,8
        ld (v_state),a
        ret

; the sound test: the second code by the presses; a button: the race (8),
; after the second code (v_difficulty_code not 0) at the difficulty held (v_difficulty: v_pad
; & 3, UP 1, DOWN 2)
mus_test:
        ld a,(v_pad_new)
        or a
        call nz,mus_code2
        ld a,(v_difficulty_code)
        or a
        ld a,(v_pad_new)
        jr z,mus_test_off
        and #30
        ret z
        ld a,(v_pad)
        and 3
        ld (v_difficulty),a
        jr mus_race
mus_test_off:
        and #30
        ret z
        jr mus_race

; a press (A, v_pad_new's, not 0) on a code (v_code_due its press due; DE its first;
; HL its flag): the next due, or after a wrong one the first (the press
; not tried on it); at the code's end (its #FF) the flag #FF
mus_code1:
        ld de,mus_code1_presses
        ld hl,v_sound_test_code
        jr mus_code
mus_code2:
        ld de,mus_code2_presses
        ld hl,v_difficulty_code
mus_code:
        push hl
        ld hl,(v_code_due)
        cp (hl)
        inc hl
        jr z,mus_due
        ex de,hl
mus_due:
        ld (v_code_due),hl
        ld a,(hl)
        pop hl
        inc a
        ret nz
        dec a
        ld (hl),a
        ret
; the codes, the presses in turn to the #FF
; (v_pad_new's bits: UP 1, DOWN 2, LEFT 4, RIGHT 8): the first, to the sound
; test (mus_code1_presses: U L D R), the second, to the difficulty (mus_code2_presses: D R U L,
; then the first's)
mus_code2_presses:
        db #02,#08,#01,#04
mus_code1_presses:
        db #01,#04,#02,#08,#FF
        assert mus_code1_presses == mus_code2_presses+4     ; (the second code walks on into the first:
                                    ; tails.py's two blocks, side by side)

; --- the time up (states #C, #D) --------------------------------------------
; state #C's start (from the race: its time up): the start's flags off
; (v_objects_still), 300 frames, then #D
timeup_start:
        ld a,#FF
        ld (v_objects_still),a
        ld hl,300
        ld a,#0D
        jp st_go

; state #D: a frame (job #14: the traffic's models too) of the race's view
; (the objects, the sprite table, the blink); a button or the timer out:
; the map (#E)
timeup_step:
        ld a,#14
        call flow_frame
        call ob_loop
        call pl_sprites
        ld hl,v_sprite_order
        ld a,(hl)
        cpl
        ld (hl),a
        ld hl,(v_screen_timer)
        ld a,h
        or l
        ld a,(v_pad_new)
        jr z,tu_out
        and #30
        ret z
tu_out:
        ld a,#0E
        ld (v_state),a
        ret

; --- the map (states #E, #F; its marker, object #1A) ------------------------
; state #E's start (flow.asm flow_map, then its screen): the objects' slots
; ($C300-$C4FF) empty but slot 0, the marker (#1A); its sprites; 300 frames;
; clear_sprites, then #F
map_start:
        call slots_clear
        ld a,#1A
        ld (v_slots),a
        ld hl,300
        ld a,#0F
        call st_go
        ld de,#6000
        ld hl,6                       ; (gfx.txt's unpack 6: map sprites)
        call vdp_planar
        jp clear_sprites

; state #F: a frame (job #16), the objects (the marker); a button or the
; timer out: the high scores (#10)
map_step:
        ld a,#16
        call flow_frame
        call ob_loop
        ld hl,(v_screen_timer)
        ld a,h
        or l
        ld a,(v_pad_new)
        jr z,map_out
        and #30
        ret z
map_out:
        ld a,#10
        ld (v_state),a
        ret

; the marker (IY its slot, ob_loop's), the route driven along the map, a part
; at a time: a stage's straight (frame #9D: #23 steps past its fork, v_route_passed
; not 0, else the stage's distance v_distance / 55), a fork's diagonal (iy+18's
; bit 0; frame #9B up, v_route_way's bit 0, #9C down: #13 steps after the fork,
; v_route_way not 0, else v_distance / 23); no steps: stopped (iy+18's bit 7). Its
; start, mk_start: the slot cleared (ob_slot_clear), its type #1B from the next frame,
; x #56, y #1D, v_route_last_way 1, the first stage's straight
mk_start:
        call ob_slot_clear
        ld (iy+0),#1B
        ld (iy+2),#1D
        ld (iy+4),#56
        ld a,1
        ld (v_route_last_way),a
mk_straight:
        ld a,#9D
        ld de,v_route_passed
        ld bc,55*256+#23
; a part's start: its frame A; its steps (iy+22) C if (DE) isn't 0, else
; v_distance / B (math_div8, its low byte)
mk_part:
        ld (iy+1),a
        ld a,(de)
        or a
        ld a,c
        jr nz,mk_count
        ld e,b
        ld hl,(v_distance)
        call math_div8
        ld a,l
mk_count:
        ld (iy+22),a
        or a
        ret nz
        set 7,(iy+18)
        ret

; its step, mk_step (object #1B), till stopped; then its sprites (sat_out).
; A straight: a line down; its last: stopped in the stage (v_route_passed 0) or at
; the goal's (v_route_way 1), else the fork's diagonal. A diagonal: up (v_route_way
; #FF) x one more and y (with its fraction, iy+2, iy+3) #39/256 less, down
; x one less and y #39/256 more; its last: stopped before a fork (v_route_way 0)
; or, the diagonal over, with no stage left (v_level, one less a stage), else
; the route a stage on ($C228-$C22F to v_route_passed) and its straight
mk_step:
        ld a,(iy+18)
        or a
        jp m,sat_out
        rra
        jr c,mk_diag
        inc (iy+2)
        dec (iy+22)
        jp nz,sat_out
        ld a,(v_route_passed)
        or a
        jr z,mk_stop
        ld a,(v_route_way)
        cp 1
        jr z,mk_stop
        set 0,(iy+18)
        rrca
        ld a,#9B
        jr c,mk_fork
        inc a
mk_fork:
        ld de,v_route_way
        ld bc,23*256+#13
        call mk_part
        jp sat_out
mk_stop:
        set 7,(iy+18)
        jp sat_out
mk_diag:
        ld bc,#0039
        ld h,(iy+2)
        ld l,(iy+3)
        ld a,(v_route_way)
        cp #FF
        jr nz,mk_down
        inc (iy+4)
        sbc hl,bc                   ; (no carry: cp's equal)
        jr mk_line
mk_down:
        dec (iy+4)
        add hl,bc
mk_line:
        ld (iy+3),l
        ld (iy+2),h
        dec (iy+22)
        jp nz,sat_out
        ld a,(v_route_way)
        or a
        jr z,mk_stop
        res 0,(iy+18)
        ld hl,v_level
        ld a,(hl)
        or a
        jr z,mk_stop
        dec (hl)
        ld hl,(v_route_next)        ; (two bytes on: $C228-$C22F to v_route_passed)
        ld (v_route_passed),hl
        ld hl,(v_route_next+2)
        ld (v_route_next),hl
        ld hl,(v_route_next+4)
        ld (v_route_next+2),hl
        ld hl,(v_route_next+6)
        ld (v_route_next+4),hl
        call mk_straight
        jp sat_out

; --- the high scores and the name entry (states #10, #11) -------------------
; state #10's start (flow.asm flow_rank, then its screen): the sound reset;
; the ranking's image (rank_image: the page at $D400, before its sprites,
; which pass through its place), its song (v_sound_cmd #84); 1,800 frames; its
; sprites (the route letters). After a game (v_hud_off 0), at the next frame
; (#1A), the score's place in the table (rk_place, v_score_place: 0-6, 7 none): in
; it the new entry (rk_new) and a name to enter (v_hud_off 0); none, YOUR SCORE
; and the score under the table (v_hud_off #FF). Then the cursor ($C235-$C236 0:
; A; v_cursor_mark its place), no letters (v_name_letters), the letters' image with a name
; to enter (rank_letters), the entries (rk_entries); a frame (#1A); #11
rk_start:
        di
        call sound_reset
        call rank_image
        ld a,#84
        ld (v_sound_cmd),a
        ld hl,1800
        ld a,#11
        call st_go
        ei
        ld de,#6000
        ld hl,7                       ; (gfx.txt's unpack 7: ranking sprites)
        call vdp_planar
        ld hl,v_hud_off                 ; (no game, v_hud_off not 0: the table as it is)
        ld a,(hl)
        or a
        jr nz,rk_table
        ld a,#1A
        call flow_frame
        call rk_place
        ld a,b
        ld (v_score_place),a
        cp 7
        jr nc,rk_none
        call rk_new
        xor a
        jr rk_table
rk_none:                            ; (YOUR SCORE and its digits, v_score_digits's, under the table)
        ld de,v_score_digits
        ld hl,v_score
        call rk_digits
        ld b,10
        ld de,v_rank_your_score
        ld hl,rk_your
        call rk_put
        ld b,8
        ld de,v_rank_your_digits
        ld hl,v_score_digits
        call rk_put
        ld a,#FF
rk_table:
        ld (v_hud_off),a
        or a
        call z,rank_letters
        ld hl,v_rank_marks
        ld (v_cursor_mark),hl
        ld hl,0
        ld (v_cursor),hl
        ld a,l
        ld (v_name_letters),a
        call rk_entries
        ld a,#1A
        jp flow_frame
rk_your:                            ; (YOUR SCORE: texts.py's, in the high
        include "rk_your.asm"       ; scores' coding, hiscores.py TILES)

; the score's place (B: 0-6, 7 none): the first entry of the table
; (v_hiscores + 32 k, its score's 4 BCD bytes first, the highest first: the
; table as the game keeps it, sorted) it isn't under
rk_place:
        ld hl,v_hiscores
        ld b,0
rk_place_k:
        push hl
        ld de,v_score
        ld c,4
rk_place_byte:
        ld a,(de)
        cp (hl)
        jr nz,rk_place_cmp
        inc de
        inc hl
        dec c
        jr nz,rk_place_byte
rk_place_cmp:
        pop hl
        ret nc
        ld de,#20
        add hl,de
        inc b
        ld a,b
        cp 7
        jr nz,rk_place_k
        ret

; the new entry at place B (0-6): the entries from it down one (the last
; one out), at it the score, its route's letter (v_route_code + #9E) and 0's; the
; name's places (v_name_entry: the entry's +#0F; v_name_image: its row in the image,
; v_rank_names + 128 B); at the goal (v_goal) its time (rk_time at the entry's +#19)
rk_new:
        ld h,b
        ld l,0
        srl h
        rr l                        ; (128 B)
        ld de,v_rank_names
        add hl,de
        ld (v_name_image),hl
        ld a,b
        rrca
        rrca
        rrca
        ld l,a
        ld h,0                      ; (32 B)
        ld de,v_hiscores
        add hl,de
        push hl
        ld de,#0F
        add hl,de
        ld (v_name_entry),hl
        ld a,6
        sub b
        jr z,rk_new_at              ; (the last: none moved)
        rrca
        rrca
        rrca
        ld c,a
        ld b,0                      ; (32 x those below)
        ld hl,v_hiscores+6*#20-1
        ld de,v_hiscores+7*#20-1
        lddr
rk_new_at:
        pop de
        ld hl,v_score
        ld bc,4
        ldir
        ld a,(v_route_code)
        add a,#9E
        ld (de),a
        inc de
        xor a
        ld b,27
rk_new_0:
        ld (de),a
        inc de
        djnz rk_new_0
        ld a,(v_goal)
        or a
        ret z
        ld ix,-7
        add ix,de
; the goal's time into the new entry (IX its 7 bytes) as tiles (digit + 1):
; v_total_time's frames' minutes, ', the seconds' two, ", the tenths, then the
; hundredths' (the frames left over 0-5: 1, 3, 5, 7, 9, 9) + R's bit 0
rk_time:
        ld hl,(v_total_time)
        ld de,-3600
        xor a
rk_time_m:
        inc a
        add hl,de
        jr c,rk_time_m
        ld (ix+0),a
        ld (ix+1),#28
        ld (ix+4),#29
        ld de,3600
        add hl,de
        ld e,60
        call math_div8                  ; (HL the seconds, A the frames)
        ld d,a
        ld a,l
        ld h,0
rk_time_s:
        inc h
        sub 10
        jr nc,rk_time_s
        add a,11
        ld (ix+3),a
        ld (ix+2),h
        ld a,d
        ld h,0
rk_time_t:
        inc h
        sub 6
        jr nc,rk_time_t
        ld (ix+5),h
        add a,a
        add a,13                    ; (2 x the frames over + 1)
        cp 10
        jr c,rk_time_h
        ld a,9
rk_time_h:
        ld d,a
        ld a,r
        and 1
        add a,d
        ld (ix+6),a
        ret

; a score's digits (HL its 4 BCD bytes, high first; DE 8 bytes): the seven
; from the top byte's low one (its high one never shown), each its tile
; (the digit + 1) but the zeros before the first other (0: blank); then
; #01 (a 0: the scores are tens).  B counts them down: odd, a byte's low
; digit; even, the next byte's high one
rk_digits:
        ld bc,#0700                 ; (C: what a 0 shows, 0 till a digit isn't)
        jr rk_digit_lo
rk_digit_hi:
        inc hl
        ld a,(hl)
        rrca
        rrca
        rrca
        rrca
        jr rk_digit
rk_digit_lo:
        ld a,(hl)
rk_digit:
        and #0F
        jr z,rk_digit_0
        ld c,1
rk_digit_0:
        add a,c
        ld (de),a
        inc de
        dec b
        jr z,rk_digit_end
        bit 0,b
        jr z,rk_digit_hi
        jr rk_digit_lo
rk_digit_end:
        ld a,#01
        ld (de),a
        ret

; B tiles from HL into the image at DE, each not 0 with its attribute (#01)
; after it; a 0 leaves both as they were (C the attribute)
rk_put:
        ld c,1
rk_put_k:
        ld a,(hl)
        inc hl
        or a
        jr z,rk_put_0
        ld (de),a
        inc de
        ld a,c
        ld (de),a
        inc de
        djnz rk_put_k
        ret
rk_put_0:
        inc de
        inc de
        djnz rk_put_k
        ret

; the table's 7 entries (v_hiscores + 32 k), each: its score's digits (rk_digits,
; at its +5), its 27 tiles from there in the image (rk_put, a row each
; from v_rank_rows, a row between), its route's letter (+4) a sprite (slot 0's
; object at x #90, y #27 + 16 k: sat_out, the sprite table from v_sat; its
; end #D0)
        assert (v_hiscores&#FF) == 0
rk_entries:
        ld hl,v_sat
        ld (v_sat_y_next),hl
        ld l,#80
        ld (v_sat_x_next),hl
        ld iy,v_slots
        ld (iy+2),#90
        ld (iy+4),#27-#10
        ld hl,v_hiscores
        ld de,v_rank_rows
rk_entry:                           ; (HL the entry, DE its row)
        push de
        ld a,l
        add a,5
        ld e,a
        ld d,h
        call rk_digits              ; (HL + 3)
        inc hl
        inc hl
        pop de
        ld b,27
        call rk_put                 ; (HL the next entry, DE + 54)
        push hl
        push de
        ld de,-28
        add hl,de
        ld a,(iy+4)
        add a,#10
        ld (iy+4),a
        ld a,(hl)
        ld (iy+1),a
        or a
        call nz,sat_out
        pop hl
        ld de,#80-54
        add hl,de
        ex de,hl
        pop hl
        ld a,l
        cp (v_hiscores+7*#20)&#FF
        jr nz,rk_entry
        ld hl,(v_sat_y_next)
        ld (hl),#D0
        ret

; state #11: the high scores shown; after a game (v_hud_off 0) first the name's
; entry, a step a frame pair (#18, then #1A): the cursor (v_cursor: v_cursor_letter its
; letter, its fraction) a quarter of a letter on as held, right over left,
; past END (#1C) the first and before the first END; its last place
; (v_cursor_mark) unmarked (#09, with the row under it) and its new one marked
; (#01); its letter + #0B at the name's place (v_name_entry in the entry, v_name_image in
; the image with #01). A button: a letter (v_name_letters one more, the next place;
; the third ends it), rub-out (#1B, with letters: the last back, its place
; in the image the next's) or END (#1C: ends it). The timer out ends it.
; Then frames (#18) till a button or the timer out: the name's place 0 on
; rub-out or END; state 0 (straight on to the title's, 4)
rk_step:
        ld a,(v_hud_off)
        or a
        jr nz,ne_wait
ne_step:
        ld a,#18
        call flow_frame
        ld hl,(v_cursor)
        ld a,(v_pad)
        bit 3,a
        jr nz,ne_right
        bit 2,a
        jr z,ne_cursor
        ld de,-#40
        add hl,de
        ld a,h
        inc a
        jr nz,ne_cursor
        ld h,#1C                    ; (before the first: END)
        jr ne_cursor
ne_right:
        ld de,#40
        add hl,de
        ld a,h
        cp #1D
        jr c,ne_cursor
        ld h,0                      ; (past END: the first)
        assert ((v_rank_marks+2*#1C)&#FF)+#40 < #100   ; (the cursor's row and the one under: one page)
ne_cursor:
        ld (v_cursor),hl
        ld a,h
        add a,a
        ld e,a
        ld d,0
        ld hl,v_rank_marks
        add hl,de
        ex de,hl
        ld hl,(v_cursor_mark)
        ld (hl),#09
        ld a,l
        add a,#40
        ld l,a
        ld (hl),#09
        ex de,hl
        ld (v_cursor_mark),hl
        ld (hl),#01
        ld a,l
        add a,#40
        ld l,a
        ld (hl),#01
        ld a,(v_cursor_letter)
        add a,#0B
        ld hl,(v_name_image)
        ld (hl),a
        inc hl
        ld (hl),#01
        ld hl,(v_name_entry)
        ld (hl),a
        ld a,(v_pad_new)
        and #30
        jr z,ne_shown
        ld a,(v_cursor_letter)
        sub #1B
        jr z,ne_rub
        jr nc,ne_wait               ; (END)
        ld hl,v_name_letters
        inc (hl)
        ld a,2
        cp (hl)
        jr c,ne_wait                ; (the third)
        ld hl,(v_name_image)
        inc hl
        inc hl
        ld (v_name_image),hl
        ld hl,(v_name_entry)
        inc hl
        ld (v_name_entry),hl
        jr ne_shown
ne_rub:
        ld hl,v_name_letters
        or (hl)
        jr z,ne_shown
        dec (hl)
        ld hl,(v_name_entry)
        ld (hl),0
        dec hl
        ld (v_name_entry),hl
        ld de,(v_name_image)
        ld hl,2
        add hl,de
        ldi                         ; (its place the next's, tile and attribute)
        ldi
        ld hl,-4
        add hl,de
        ld (v_name_image),hl
ne_shown:
        ld a,#1A
        call flow_frame
        ld hl,(v_screen_timer)
        ld a,h
        or l
        jr nz,ne_step
ne_wait:
        ld a,#18
        call flow_frame
        ld hl,(v_screen_timer)
        ld a,h
        or l
        ld a,(v_pad_new)
        jr z,ne_out
        and #30
        jr z,ne_wait
ne_out:
        ld a,(v_cursor_letter)
        cp #1B
        jr c,ne_logo
        ld hl,(v_name_entry)
        ld (hl),0
ne_logo:
        xor a
        ld (v_state),a
        ret
