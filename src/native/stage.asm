; The stages and their colours, ours, written to their specs, in base 1 with
; the logic, under the names their callers use: stage_step (a race step, the
; stage's end, the fork, the next stage and its checkpoint: race.asm race_loop
; and course_loop), stage_lists, stage_objects and stage_time (a stage's
; lists, objects and time: the race's start, countdown.asm, the demo's,
; states.asm, the checkpoint's here), ph_step (the band's phase and a stage's
; fading colours: the race loop's jobs #C and #10, jobs.asm job_race_car and
; job_race_sign, and race.asm course_loop, by phases) and stage_road_colours
; (a stage's road colours from its bank 10 record: the demo's, states.asm).
; The native's own it calls: gs_flat_road (the flat road, geometry.asm),
; lists_in and lists_ahead (a stage's lists from the disc, or read ahead),
; hz_stage (its horizon), tile_script (its graphics), peek5 and copy5 (bank
; 5's bytes), lap_time (the lap's time, score.asm)

; ph_step a times (course_loop's phase_n, the traces' harness's: where a
; lagging interrupt stepped it once more; the game's jobs call ph_step
; once)
phases:
        or a
        ret z
ph_more:
        push af
        call ph_step
        pop af
        dec a
        jr nz,ph_more
        ret

; stage_step: by v_fork, the stage's part: 0 the stage, 1 and 2 the fork's
; straight, 3 the fork taken, 4 the next stage's road to its checkpoint, 5
; and up the checkpoint's gate
stage_step:
        ld a,(v_fork)
        or a
        jr nz,sg_on
        ld hl,(v_distance)               ; the stage: at #079C, the car not
        ld a,l                      ; crashing (v_crash 0), the fork's straight
        sub #9C
        ld a,h
        sbc a,#07
        ret c
        ld a,(v_crash)
        or a
        ret nz
        inc a
        ld (v_fork),a
        xor a                       ; its distance from 0, the fork's lists
        ld h,a
        ld l,a
        ld (v_distance_frac),hl
        ld (v_distance_hi),a
        ld hl,FORK_PROFILES
        ld (v_profile_list),hl
        ld hl,FORK_PHYSICS
        ld (v_physics_list),hl
        ld a,(v_level)                ; the route: the level's left mark, at
        ld b,a                      ; v_route_passed + 2 x the level (8 bits, its
        add a,a                     ; place's carry into the high byte)
        add a,v_route_passed&#FF
        ld l,a
        adc a,v_route_passed>>8
        sub l
        ld h,a
        ld (hl),#FF
        ld a,b                      ; the last level (4): the goal's road,
        cp 4                        ; no traffic, the time's total
        jp nz,gs_flat_road
        xor a
        ld (v_slot3),a
        ld (v_slot4),a
        inc a
        ld (v_goal),a
        ld hl,(v_lap_time)
        ld de,(v_total_time)
        add hl,de
        ld (v_total_time),hl
        ld hl,#FFFF
        ld (v_demo_drive),hl
        jp gs_flat_road
sg_on:
        cp 3                        ; 3 and up: the fork taken, the next
        jp nc,fork_next             ; stage's road, the gate (sg_fork's one jump
sg_fork:                            ; to them; else 1, 2: the fork's straight)
        ld hl,(v_distance)               ; 1, 2: at #3F the side x is on, the
        ld a,l                      ; other's car gone, the route's mark
        sub #3F
        ld a,h
        sbc a,0
        ret c
        ld a,(v_car_x_hi)
        add a,a                     ; (x's sign: the right's)
        ld hl,#0003                 ; v_fork 3, v_fork_way 0 and v_slot3 the left's,
        ld de,v_slot3                 ; v_fork_way 1 and v_slot4 the right's
        jr nc,sg_slot
        inc h
        ld e,v_slot4&#FF
sg_slot:
        ld (v_fork),hl
        xor a
        ld (de),a
        ld a,(v_level)                ; the side's mark at v_route_way + 2 x the
        add a,a                     ; level (8 bits)
        add a,v_route_way&#FF
        ld e,a
        adc a,v_route_way>>8
        sub e
        ld d,a
        ld a,#FE                    ; (#FE the left, #FF the right)
        add a,h
        ld (de),a
        ret
        assert v_slot3>>8 == v_slot4>>8 && v_fork_way == v_fork+1
sg_next:                            ; A v_fork, 3 and up
        cp 4
        jr c,sg_side
        jp nz,sg_gate
        ld hl,(v_distance)               ; 4: at #016A the checkpoint, its gate
        ld a,l                      ; (slot 5: #0B, waiting)
        sub #6A
        ld a,h
        sbc a,#01
        ret c
        ld a,#FF
        ld (v_fork_steer),a
        ld hl,#000B
        ld (v_slot5),hl
        ld a,5
        ld (v_fork),a
        ld a,(v_goal)                ; (natively the next stage's lists read
        or a                        ; ahead, but for the goal's: disc_job_x.asm
        ret nz                      ; lists_ahead)
        ld a,(v_stage)
        jp lists_ahead
sg_side:
        ld hl,(v_distance)               ; 3: at #A0 the next stage, or the goal's
        ld a,l                      ; road (v_goal: the last level's, no stage)
        sub #A0
        ld a,h
        sbc a,0
        ret c
        ld a,(v_goal)
        add a,#FF                   ; (its carry: the goal's road, A #FF by it)
        jr nc,sg_pick
        sbc a,a
        ld (v_demo_glide),a
        jr sg_four
sg_pick:
        ld hl,v_stage                 ; the stage by the level, the old stage
        ld a,(v_level)                ; and the side (v_fork_way), its palettes'
        inc a                       ; record by the old stage and the side
        cp 5
        jr nc,sg_past
        add a,(hl)
        ld c,(hl)
        ld l,v_fork_way&#FF
        add a,(hl)
        and #0F
        sla c
        ld b,a
        ld a,c
        add a,(hl)
        add a,a
        ld c,a
        ld a,b
        jr sg_new
sg_past:
        xor a                       ; (the level past 4, never: stage 0, the
        ld c,a                      ; palettes' first)
sg_new:
        ld (v_stage),a
        add a,2                     ; its graphics (registers kept)
        call tile_script
        ld b,0                      ; its palettes in bank 5: their count
        ld hl,stage_fades                 ; (v_fade_count, a step each 8 phases) and the
        add hl,bc                   ; first (v_fade_next)
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        call peek5
        ld (v_fade_count),a
        inc hl
        ld (v_fade_next),hl
        call stage_objects
sg_four:
        ld a,4
        ld (v_fork),a
        ret
sg_gate:
        ld a,(v_slots)                ; 5: the gate gone (slots 0 and 5): the
        and a                       ; new stage's lists, its time, the stages
        ret nz                      ; counted, the lap's time, the level
        ld hl,v_slot5
        or (hl)
        ret nz
        call stage_lists
        call stage_time
        ld hl,(v_lap_time)               ; the lap's time: the last lap's, the
        ld (v_last_lap_time),hl               ; total's, 0 again
        ex de,hl
        ld hl,(v_total_time)
        add hl,de
        ld (v_total_time),hl
        ld a,(v_stage)                ; the stages counted: the new stage's
        ld e,a
        ld d,0
        ld hl,stage_route_codes
        add hl,de
        ld a,(v_route_code)
        add a,(hl)
        ld (v_route_code),a
        xor a
        ld h,a
        ld l,a
        ld (v_lap_time),hl
        ld a,(v_level)
        inc a
        cp 5
        jr c,sg_level
        xor a                       ; (past 4, never: the goal's road first)
sg_level:
        ld (v_level),a
        ld a,1
        ld (v_fork_steer),a
        ld a,#85
        ld (v_sound_cmd),a
        jp lap_time
        ds 4                        ; (room: stage_step's 4 spare bytes;
                                    ; stage_lists stays in place)

; stage_lists: a stage's lists (v_stage's) into the stage area, from the disc or
; read ahead (lists_in: the interrupts on while it waits), its four lists'
; places (the profiles, the physics, the objects, the shapes: the stage
; area, a page's start, plus each offset), the distance 0, the
; background's scroll #00:0007:00, v_fork and v_fork_way 0
        assert (stage_area & #FF) == 0
stage_lists:
        ld a,(v_stage)
        call stage_block
        ld d,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        push hl
        ei
        call lists_in
stage_lists_in:                     ; (tools/native/disc_test.py: in)
        pop hl
        ld a,(hl)
        inc hl
        ld (v_profile_list),a
        ld a,(hl)
        inc hl
        add a,stage_area>>8
        ld (v_profile_list+1),a
        ld a,(hl)
        inc hl
        ld (v_physics_list),a
        ld a,(hl)
        inc hl
        add a,stage_area>>8
        ld (v_physics_list+1),a
        ld a,(hl)
        inc hl
        ld (v_object_list),a
        ld a,(hl)
        inc hl
        add a,stage_area>>8
        ld (v_object_list+1),a
        ld a,(hl)
        inc hl
        ld (v_shape_list),a
        ld a,(hl)
        add a,stage_area>>8
        ld (v_shape_list+1),a
        xor a
        ld h,a
        ld l,a
        ld (v_distance_frac),hl
        ld (v_distance_hi),a
        ld (v_fork),hl
        ld hl,v_bg_scroll_frac
        ld (hl),a
        inc l
        ld (hl),7
        inc l
        ld (hl),a
        ret
; a = a stage: hl its block (12 bytes: stage_blocks, course.py's)
stage_block:
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        ld de,stage_blocks
        add hl,de
        ret

; stage_objects: a stage's (v_stage's) objects: its horizon from the disc (hz_stage),
; $C1FC-$C200 its 5 bytes of stage_panoramas
stage_objects:
        ld a,(v_stage)
        call hz_stage
        ld l,a
        add a,a
        add a,a
        add a,l
        add a,stage_panoramas&#FF             ; (its place by the low byte's carry)
        ld l,a
        adc a,stage_panoramas>>8
        sub l
        ld h,a
        ld de,v_panorama_top
        ldi
        ldi
        ldi
        ldi
        ldi
        ret

; stage_time: the time extension, the stage's (v_stage's) by the difficulty
; (v_difficulty's bits 0-1): the lanes (v_spawn_wait, v_spawn_period) its next byte, then the time
; (v_time, BCD) plus it, #99 at most, v_time_redraw #FF
stage_time:
        ld a,(v_difficulty)
        and 3
        rrca
        rrca
        rrca
        ld e,a
        ld a,(v_stage)
        add a,a
        add a,e
        add a,(stage_time_traffic+1)&#FF         ; (the lanes' place by the low byte's
        ld l,a                      ; carry)
        adc a,(stage_time_traffic+1)>>8
        sub l
        ld h,a
        ld e,(hl)
        ld d,e
        ld (v_spawn_wait),de
        dec hl
        ld a,(v_time)
        add a,(hl)
        daa
        jr nc,st_time
        ld a,#99
st_time:
        ld h,a
        ld l,#FF
        ld (v_time_redraw),hl
        ret

; ph_step: a stage's fading colours (v_fade_count their count: a step each 8th, then
; ph_fade), else the band's phase: v_band_phase plus 3 x the speed (v_speed), its
; high byte 0-5 (ph_add)
ph_step:
        ld a,(v_fade_count)
        or a
        jr z,ph_speed
        dec a
        ld (v_fade_count),a
        and 7
        jr z,ph_fade
ph_speed:
        ld hl,(v_speed)
        ld a,h
        or l
        ret z
ph_add:
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        ld de,(v_band_phase)
        add hl,de
        ld a,h
        sub 6
        jr c,ph_set
        ld h,a
ph_set:
        ld (v_band_phase),hl
        ret
        assert (prof_buf & #FF) <= #FD     ; (ph_fade's inc l)
ph_fade:
        ld hl,(v_fade_next)         ; the next 6 of bank 5 (v_fade_next):
        ld de,prof_buf              ; the sky (stage_sky), the ground's (the
        ld bc,6                     ; display's, natively none), the road's
        call copy5                  ; colours ($C21B-$C21E), then the band
        ld (v_fade_next),hl
        ld hl,prof_buf
        ld a,(hl)
        ld (stage_sky),a
        inc l
        inc l
        ld de,v_road_lit
        ld bc,4
        ldir
        ld hl,(v_speed)
        jr ph_add

; stage_road_colours: hl a stage's record (bank 10's colours, 6 bytes): its road colours
; ($C21B-$C21E) from +2 (+0 and +1 the sky and the ground, the
; display's: natively stage_inks reads the sky itself), hl past it
stage_road_colours:
        inc hl
        inc hl
        ld de,v_road_lit
        ld bc,4
        ldir
        ret

        assert $-phases+STAGE_PAD == 642+136     ; (course.asm's padding)
