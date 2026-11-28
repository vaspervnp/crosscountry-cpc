; The race's start: its state's start (cd_start), the countdown (cd_step)
; and the race on (cd_race_on), the lights (cd_lights, the frames' job's)
; and the flagman (cd_flagman, object types #0D and #0E), each under the
; names flow.asm's state table, flow_race, frames.asm's job_lights and the
; objects' table call.  The variables are the logic's, in their pages
; (ram_vars.asm).  Of the logic's VRAM loads only the sprite image's are
; kept (vdp_planar, vdp_copy: gfx.py's entries, by the unpack's number,
; gfx.txt's); its palette, its backgrounds' tiles, its VDP's registers and
; the lights' tiles in its name table not at all (texts.asm draws the
; lights from v_lights).  Placed with the flow in the screens' tails
; (tools/native/tails.py: each label a block, its jumps absolute there).

; state 8's start (flow.asm flow_race: the screen closed, the race's song
; in its slot): the interrupts off till the stage's lists are asked
; (clear_race's stack; stage_lists turns them on while it waits for the
; disc); the race's RAM cleared, the sound reset; state 9, 300 frames
; (v_screen_timer: the lights' job counts it); the physics' start (en_init); slot 0
; the flagman (#0E), 1 the car (#01: cr_start makes it), the grid's eight
; (slots 3-10) a row of two at a time, the left's type 9 and the right's
; #0A at the row's depth (+10: cd_rows), +19 #3A; the race's sprites; the
; score 0 and counted ($DE20-$DE24, v_hud_off), the time's bytes 0 ($DE01-
; $DE08; v_second_frames, a second's frames, 60) and the HUD's tiles ($DE09-$DE1E:
; cd_hud, each with its attribute #19); the time the first stage's
; (stage_time: v_time, v_time_redraw #FF; v_stage 0 from clear_race), no road shape,
; the stage's lists and objects; the lights 0, 60 frames to the first
; (v_lights); clear_sprites, then state 9
cd_start:
        di
        call clear_race
        call sound_reset
        ld hl,300
        ld a,9
        call st_go
        call en_init
        ld ix,v_slot3
        ld (ix+v_slots-v_slot3),#0E
        ld (ix+v_car_object-v_slot3),#01
        ld hl,cd_rows
        ld de,#40
        ld b,4
cd_row:
        ld a,(hl)
        inc hl
        ld (ix+10),a
        ld (ix+#20+10),a
        ld a,#3A
        ld (ix+19),a
        ld (ix+#20+19),a
        ld (ix+0),9
        ld (ix+#20),#0A
        add ix,de
        djnz cd_row
        ld de,#6D40
        ld hl,2                       ; (gfx.txt's unpack 2: car frames)
        ld bc,#0280
        call vdp_copy
        ld de,#6000
        ld hl,3                       ; (gfx.txt's unpack 3: stage 1 set)
        call vdp_planar
        ld de,#6640
        ld hl,4                       ; (gfx.txt's unpack 4: scenery palm)
        call vdp_planar
        ld de,#6FC0
        ld hl,5                       ; (gfx.txt's unpack 5: start set)
        call vdp_planar
        assert v_time>>8 == v_hud_off>>8 && v_lap_tiles == v_time+8 && v_score_redraw == v_lap_tiles+23
        ld hl,v_time
        ld b,8
        call cd_zeros
        ld de,cd_hud
        ld b,11
cd_tile:
        ld a,(de)
        inc de
        ld (hl),a
        inc l
        ld (hl),#19
        inc l
        djnz cd_tile
        inc l                       ; (v_lap_shown, the lap's banner, as it is)
        ld b,5
        call cd_zeros
        ld (v_hud_off),a
        ld a,60
        ld (v_second_frames),a
        call stage_time                  ; (stage.asm: ours)
        call gs_flat_road
        call stage_lists
        call stage_objects
        ld hl,60<<8
        ld (v_lights),hl
        ei
        jp clear_sprites
cd_zeros:                           ; B bytes 0 from HL on (one page), A 0
        xor a
cd_zero:
        ld (hl),a
        inc l
        djnz cd_zero
        ret
cd_rows:                            ; the grid's rows' depths, front to back
        db #08,#14,#1D,#24
cd_hud:                             ; the HUD's tiles ($DE09-$DE1E: the lap's
        include "cd_hud.asm"        ; time's as lap_time has them: texts.py's,
                                    ; lights.txt's template's low bytes)

; state 9: the countdown, a step two frames (the lights' job, #0A: the
; lights, cd_lights, the pad, the clock from the green), the car's physics
; (en_step) after the first, the objects (ob_loop: the flagman, the grid) and
; the sprite table (pl_sprites) after the second; at the green (v_lights's lights
; 4) with the car still (v_speed 0) and time left (v_time): state #0A and on
; at once (the steps go on while the car stands, the state #0A); else back,
; the state as it is (9 till the green; #0A after a step that stored it:
; the car moving or the time out, cd_race_on then)
cd_step:
        call cd_frame
        call en_step
        call cd_frame
        call ob_loop
        call pl_sprites
        ld a,(v_lights)
        xor 4
        ret nz
        ld hl,(v_speed)
        or h
        or l
        ret nz
        ld a,(v_time)
        or a
        ret z
        ld a,#0A
        ld (v_state),a
        jr cd_step
cd_frame:                           ; a frame, the lights' job
        ld a,#0A
        jp flow_frame

; state #0A: the race on (the car moving, or the time out, at the green): a
; frame (#0A); the road's colours lit and dark (v_road_lit) and its marks'
; (v_marks_lit) the first stage's, its record's in bank 10's colours (b10_stage_colours:
; the course's; coursec.py writes the same into cd_race_on, RACE_ROAD);
; slot 0 empty (the flagman's), the crowd's picture shown none (v_frame_shown 0),
; slot 2 the traffic's spawner (#03); state #0B, the race
cd_race_on:
        call cd_frame
        ld hl,(b10_stage_colours+2)
        ld (v_road_lit),hl
        ld hl,(b10_stage_colours+4)
        ld (v_marks_lit),hl
        xor a
        ld (v_slots),a
        ld (v_frame_shown),a
        ld a,3
        ld (v_slot2),a
        ld a,#0B
        ld (v_state),a
        ret

; the lights (cd_lights: job_lights's, each frame of state 9): v_lights L the lights
; lit (0-4), H the frames to the next; at 0, 60 again and a light more,
; the first with the race's song (v_sound_cmd #81 + the choice v_music_choice & 3); past
; the fourth (the green) the frames go round, the lights stay
cd_lights:
        assert v_lights>>8 == (v_lights+1)>>8
        ld hl,v_lights+1
        dec (hl)
        ret nz
        ld (hl),60
        dec l
        ld a,(hl)
        cp 4
        ret nc
        inc (hl)
        or a
        ret nz
        ld a,(v_music_choice)
        and 3
        add a,#81
        ld (v_sound_cmd),a
        ret

; the flagman (object types #0D, #0E: cd_flagman; slot 0 from the race's start,
; cd_start, till state #0A empties it): its picture iy+1 (the crowd's: gfx.asm
; gfx_crowd by v_slot0_frame), its parts by iy+18's bits set in turn (0 the flag
; up, 1 waving, 2 a pause, 3 done), each wave's or pause's count iy+26
; (5 waves first, then fl_counts' by iy+20, a pause's and the waves' in
; turn), the frames to its next picture iy+27 (past 0, its bit 7: again
; from 5 waving, 7 in a pause).  A part's step: B its first picture, C its
; last (waving 1-6, a pause 8 and 9), D the next part's first, E its
; frames less one; past its last picture its first again and a count less;
; at 0 the next count, the other part (#FF: done, picture #0A)
cd_flagman:
        ld a,(iy+18)
        rra
        jr nc,fl_down
        rra
        jr nc,fl_up
        ld bc,#0106
        ld de,#0805
        rra
        jr nc,fl_part
        rra
        ret c
        ld bc,#0809
        ld de,#0107
fl_part:
        dec (iy+27)
        ret p
        ld (iy+27),e
        ld a,(iy+1)
        cp c
        jr nc,fl_round
        inc a
        ld (iy+1),a
        ret
fl_round:
        ld (iy+1),b
        dec (iy+26)
        ret nz
        ld c,(iy+20)
        inc (iy+20)
        ld b,0
        ld hl,fl_counts
        add hl,bc
        ld a,(hl)
        ld (iy+26),a
        inc a
        jr z,fl_done
        ld (iy+1),d
        ld a,(iy+18)
        xor 4
        ld (iy+18),a
        ret
fl_done:
        ld (iy+1),#0A
        set 3,(iy+18)
        ret
fl_down:                            ; the flag down: up (7) at the second light
        ld a,(v_lights)
        cp 2
        ret c
        set 0,(iy+18)
        ld (iy+1),7
        ret
fl_up:                              ; up: waving (1, 5 waves) at the green
        ld a,(v_lights)
        cp 4
        ret nz
        set 1,(iy+18)
        ld (iy+26),5
        ld (iy+1),1
        ret
fl_counts:                          ; after the 5 waves: a pause's, the waves',
        db 2,3,2,2,3,#FF            ; ...; #FF the end
