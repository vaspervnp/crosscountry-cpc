; The pause's key and the other states' frames' jobs: the pause's key
; (nmi_pause: flow.asm's flow_frame asks it at every frame), the jobs'
; table (flow_jobs) and each job a state hands its frames (flow_frame runs
; it), what each does that the game sees, the steps it calls in their
; order (the only way).  Left out (the display
; and the sound are the CPC's own): the display's registers and the
; line's waits, the sprite table's upload and the HUD's (the display's
; own, elsewhere), the display on (job #1E), a palette (job 2's: state 0
; goes straight on), the sound's tick (the interrupt's), the idle job of a frame the
; main loop lags (job_none, job 0: never here) and the interrupt's end (a
; job returns to flow_frame).  Flow.asm includes it (padded to 218 bytes,
; so that the race's jobs, jobs.asm, and the flow after them keep their
; addresses).

; nmi_pause: P newly pressed (the pad's bit 6 low now, high at the call
; before: flow_pad_old) in the lights (9), the race's start (#0A), the
; race (#0B) or the ending (#13): the pause turned (v_paused complemented)
nmi_pause:
        ld a,(pad)
        ld hl,flow_pad_old
        ld b,a
        cpl
        and (hl)                    ; (low now and high before)
        ld (hl),b
        add a,a                     ; (bit 6 to the sign: not pressed, ret p)
        ret p
        ld a,(v_state)
        sub 9                       ; (9 to #0B: 0 to 2)
        cp 3
        jr nc,nmi_end
nmi_on:
        ld hl,v_paused
        ld a,(hl)
        cpl
        ld (hl),a
        ret
nmi_end:
        cp #13-9
        jr z,nmi_on
job_none:                              ; (job 0: a lagging frame's, never here;
        ret                         ; job #1E: the display's)

; the jobs by their number's bits 1-4 (flow_frame's)
flow_jobs:
        dw job_none, job_pad_timer, job_title, job_pad_timer                       ; 0, 2, 4, 6
        dw job_music, job_lights, job_race_car, job_race_pad                       ; 8, A, C, E
        dw job_race_sign, job_race_scroll, job_timeup, job_map_entry                       ; #10, #12, #14, #16
        dw job_map_entry, job_timer, job_ending, job_none                       ; #18, #1A, #1C, #1E

; job_title (job 4, the title card's): the tiles of the player car's frame and
; the traffic's models (img_player, img_models: core.asm img_traffic), the step
; of the demo's picture's capture (v_capture_step: 0 none; 1 to #20 a step of 4
; tiles, v_capture_tiles #80 on, v_capture_nametable 8 on or, after each 4th step (v_capture_step - 1 a
; multiple of 4 before it), #28; then past #20 0: the logo's
; place and the picture shown), the screen's timer, the joypad (job_pad)
job_title:
        call img_traffic
        ld hl,v_capture_step
        ld a,(hl)
        or a
        jr z,cap_done
        cp #21
        jr nc,cap_end
        inc (hl)
        and 3
        ld de,#0028
        jr z,cap_row
        ld e,8
cap_row:
        ld hl,(v_capture_nametable)
        add hl,de
        ld (v_capture_nametable),hl
        ld e,#80                    ; (D 0)
        ld hl,(v_capture_tiles)
        add hl,de
        ld (v_capture_tiles),hl
cap_done:
        ld hl,(v_screen_timer)
        ld a,h
        or l
        jr z,job_pad
        dec hl
        ld (v_screen_timer),hl
        ; fall through
; job_pad: the joypad, v_pad the buttons held (the pad's bits 0-5 low:
; held), v_pad_new those held now and not at the call before
job_pad:
        ld hl,v_pad
        ld a,(pad)
        cpl
        and #3F
        ld b,a
        xor (hl)
        ld (hl),b
        inc l                       ; (v_pad_new: v_pad's page)
        and b
        ld (hl),a
        ret
cap_end:
        ld (hl),0
        jr cap_done

; job_timeup (job #14, the time up's): the player car's frame's and the
; traffic's models' tiles (img_traffic), then as job_pad_timer's
job_timeup:
        call img_traffic
        ; fall through
; job_pad_timer (jobs 2 and 6) and job_map_entry (#16 and #18: the map's, the name
; entry's) as one: the joypad (job_pad's, in line), then job_timer's
job_map_entry           equ job_pad_timer
job_pad_timer:
        ld hl,v_pad
        ld a,(pad)
        cpl
        and #3F
        ld b,a
        xor (hl)
        ld (hl),b
        inc l
        and b
        ld (hl),a
        jr job_timer

; job_music (job 8, the music select's): the choice as drawn (v_music_drawn,
; v_music_choice+1, v_music_choice where it isn't), the joypad, the timer
job_music:
        ld hl,(v_music_choice)
        ld a,l
        cp h
        jr z,job_pad_timer
        ld (v_music_choice+1),a
        jr job_pad_timer

; job_lights (job A, the lights'): the crowd's tiles (img_crowd), the
; lights (cd_lights), the joypad, the clock (clock_tick) at v_lights 4, the timer (in
; line)
job_lights:
        call img_crowd
        call cd_lights
        call job_pad
        ld a,(v_lights)
        cp 4
        call z,clock_tick
        ld hl,(v_screen_timer)
        ld a,h
        or l
        ret z
        dec hl
        ld (v_screen_timer),hl
        ret

; job_ending (job #1C, the ending's): the ending car's frames' tiles
; (img_ending), the tiles' stream (img_stream), then job_timer's
job_ending:
        call img_ending
        call img_stream
        ; fall through
; job_timer (job #1A, the ranking's): the screen's timer v_screen_timer one less, down
; to 0
job_timer:
        ld hl,(v_screen_timer)
        ld a,h
        or l
        ret z
        dec hl
        ld (v_screen_timer),hl
        ret
