; The game's flow: the logic's main loop and its states (demo, title,
; music select, the race's start and end, the map, the ranking, the
; endings) (rehost.py flow_code.asm, kept in the screens' tails: tails.py),
; run as a coroutine.
;
; The logic's main loop hands the frame interrupt a job and waits for it
; (a 60 Hz frame).  Here that is flow_frame: what the job does that
; the game sees (the joypad, the screen timer, the lights, the clock, the
; goal's bonus, the band phase), then, at a step's end, back to the core:
; a step is 4 frames, or a race loop, which ends at its job #12 (where the
; render state is taken, as by the traces).

FLOW_STACK      equ #3F00           ; (base 0, under the core's: &3F00-&3FFF)
RANK_CFG        equ #C5             ; bank 13's ranking screen (banks.py)
RANK_AT         equ #4000+#3960

; a step of the game (logic_step, flow_on): the flow, to its next yield
flow_resume:
        ld (flow_main_sp),sp
        ld hl,(flow_sp)
        ld a,h
        or l
        jr z,flow_first
        ld sp,hl
        ret                         ; (into the flow, where it yielded)
flow_first:                         ; (the first: the game starts)
        ld sp,FLOW_STACK
        jp flow_start

; flow_frame: a = the frame's job
flow_frame:
        ld (v_frame_job),a
        ld (flow_job),a
        call nmi_pause
        ld a,(v_paused)                ; paused: the frame goes, the job waits
        or a
        jr z,flow_frame_job
        call flow_yield
        ld a,(flow_job)
        jr flow_frame
flow_frame_job:
        ld a,(flow_job)
        and #1E
        ld e,a
        ld d,0
        ld hl,flow_jobs
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        call jp_hl
flow_frame_ran:                     ; (the job's end: flow_test.py's Flow
        call flow_sound             ; runs a job again from
        xor a                       ; flow_frame_job)
        ld (v_frame_job),a
        ld hl,flow_n                ; a step's end: 4 frames, or a race
        inc (hl)                    ; loop's (its job #12)
        ld a,(flow_job)
        cp #12
        jr z,flow_yield
        cp #0C
        ret z
        cp #0E
        ret z
        cp #10
        ret z
        ld a,(hl)
        cp 4
        ret c
        ; fall through

; back to the core until the next step
flow_yield:
        xor a
        ld (flow_n),a
        ld (flow_sp),sp
        ld sp,(flow_main_sp)
        ret

jp_hl:
        jp (hl)

; the sound ticks in the interrupt, 60 a second whatever the game does
; (core.asm snd_irq); the race loop takes a frame more about one loop
; in five (its music there: ~48 ticks a second): while the race loops
; (its job #12) the interrupt leaves one tick in five out
flow_sound:
        ld a,(flow_job)
        cp #12
        ret nz
        ld a,20
        di                          ; (both seen by the interrupt at once)
        ld (snd_race),a
        ld a,5                      ; (the clock's step every 5 meanwhile:
        ld (irq_lim),a              ; core.asm irq_sound)
        ei
        ret

; the pause's key (nmi_pause) and the jobs (job_pad): frames.asm; no
; pause's wait (flow_frame waits a pause out itself).  Padded to 218
; bytes, so that the race's jobs (jobs.asm) and the flow after them keep
; their addresses
FRAMES_AT:
        include "frames.asm"
FRAMES_PAD      equ 218-($-FRAMES_AT)
        ds FRAMES_PAD
        assert $-FRAMES_AT == 218

; the race's four (job_race_car, job_race_pad, job_race_sign,
; job_race_scroll): jobs.asm; the race (race_loop, race_step its alias):
; course.asm's (race.asm's).  Padded to 158 bytes, so that the start
; (flow_start) and the flow after it keep their addresses
JOBS_AT:
        include "jobs.asm"
JOBS_PAD        equ 158-($-JOBS_AT)
        ds JOBS_PAD
        assert $-JOBS_AT == 158

; --- the start and the main loop (flow_main) ---------------------------------
; main.asm, padded to 131 bytes, so that the flow after it keeps its
; addresses
MAIN_AT:
        include "main.asm"
MAIN_PAD        equ 131-($-MAIN_AT)
        ds MAIN_PAD
        assert $-MAIN_AT == 131

; states 0 and 1: state 0 straight on to the title's (4), at the start
; and after the ranking; state 1 never
flow_logo:
        ld a,4
        ld (v_state),a
        ret

; the states' starts that change the view: the race's (the title, the
; race) or a static screen (the title's card, the music select, the map,
; the ranking, the ending)
flow_demo:                          ; (the demo's last picture taken: the
        call title_start                  ; card, its logo there at once)
        ld a,SCR_TITLE
        jr screen_open
flow_title:
        call screen_close
        call demo_song              ; (its song now: road_draw.asm)
        jp demo_start
flow_race:
        call screen_close
        ld a,(v_music_choice)                ; (the race's song into the slot after its
        ld (song_want),a            ; horizon, by the interrupt: disc_job_x.asm)
        jp cd_start
flow_music:
        call mus_start
        ld a,SCR_MUSIC
        jr screen_open
flow_map:
        call map_start
        ld a,SCR_MAP
        jr screen_open
flow_ending:                        ; (the goal's scene)
        call goal_ending_start
        ld a,(v_stage)
        add a,SCR_END0-10
        jr screen_open
flow_rank:
        call rk_start
        ld a,SCR_RANK
        ; fall through

; --- the static screens (src/native/screen.asm) ---------------------------------
; screen a (SCR_*): no more frames of the race; the screens' code and its
; pack from the disc (screens_at: tools/native/screens_disc.py) to screen
; B, it drawn on screen A, shown (80-byte lines, 24 rows)
screen_open:
        call gfx_flush              ; (a sprite job's parts all in first: gfx.asm)
        push af
        ld a,1
        ld (view),a
screen_open_wait:
        ld a,(flip)                 ; (the last frame shown first)
        or a
        jr nz,screen_open_wait
        ld hl,inks_n0               ; (black)
        call inks
        ld hl,crtc_static
        call crtc_set
        ld a,CRTC_A
        ld (shown),a
        ld de,SCREEN_MOD            ; the screens' code
        ld hl,#C000
        ld b,3
        call disc_chunks            ; (the interrupts on: fdc.asm)
        pop af                      ; the screen's pack
        ld l,a
        ld h,0
        ld e,l
        ld d,h
        add hl,hl
        add hl,de
        ld de,screens_at
        add hl,de
        ld d,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld b,(hl)
        ld hl,#C800
        call disc_chunks
        call screen_show
        xor a                       ; (the steps its drawing held up: gone;
        ld (steps_due),a            ; the disc's none, core.asm irq_sound)
        ret

; the race's view again: both screens as at the start, nothing of the race
; drawn on them
screen_close:
        ld a,(view)
        or a
        ret z
        ld hl,inks_n0
        call inks
        ld hl,crtc_race
        call crtc_set
        ld hl,SCREEN_A
        call close_screen
        ld hl,SCREEN_B
        call close_screen
        ld hl,road_save_a
        call frame_stale
        ld hl,road_save_b
        call frame_stale
        ld ix,scr_a
        call close_scr
        ld ix,scr_b
        call close_scr
        ld hl,spr_lo
        ld b,LINES
close_spr:
        ld (hl),SCR_W
        inc l
        djnz close_spr
        xor a                       ; (the steps the screen and this held
        ld (steps_due),a            ; up: gone, the race's view seen from
        ld (view),a                 ; its first step: the countdown whole)
        ld (arch_on),a              ; (no arches: else the last race's till
        ret                         ; the race loop's first arch_tiles; the
                                    ; screens' records, arch.asm's, emptied
                                    ; by their first pictures)
close_scr:                          ; (core.asm scr_a)
        ld (ix+10),0                ; no car (its top: car_frame, car_prep)
        ld (ix+11),0                ; no HUD
        ld l,(ix+14)                ; no sprites
        ld h,(ix+15)
        ld (hl),0
        ld (ix+16),#FF
        ret
; screen hl's 8 blocks, the 1600 bytes shown: blank
close_screen:
        ld b,8
close_block:
        push bc
        push hl
        ld (hl),0
        ld d,h
        ld e,l
        inc de
        ld bc,1600-1
        ldir
        pop hl
        ld a,h
        add a,8
        ld h,a
        pop bc
        djnz close_block
        ret

; the CRTC's registers from hl: (register, value) pairs, #FF
crtc_set:
        ld a,(hl)
        inc hl
        cp #FF
        ret z
        ld bc,#BC00
        out (c),a
        ld a,(hl)
        inc hl
        inc b
        out (c),a
        jr crtc_set
crtc_static:
        db 1,40, 2,46, 6,24, 12,CRTC_A, 13,0, #FF
crtc_race:
        db 1,SCR_W/2, 2,42, 6,25, #FF

SCR_MUSIC       equ 0
SCR_MAP         equ 1
SCR_RANK        equ 2
SCR_TITLE       equ 3
SCR_END0        equ 4               ; the endings' (stages 10-14: endings.py)
        include "screens_at.asm"    ; (tools/native/screens_disc.py)

; (flow_start clears the pages by one ldir; 9 bytes room, so that the
; flow after it keeps its addresses: the tails call into it)
ZERO_AT:
        ds 9
        assert $-ZERO_AT == 9

; the ranking's image and its letters (bank 13's, in C5: banks.py; the
; image ZX0: gfx.asm gfx_rank)
rank_image:
        call gfx_call
        dw gfx_rank
rank_letters:
        ld a,RANK_CFG
        ld hl,RANK_AT
        ld de,v_rank_letters
        ld bc,#003A
        call stage_load
        ld a,RANK_CFG
        ld hl,RANK_AT+#003A
        ld de,v_rank_letters_lower
        ld bc,#003A
        jp stage_load

; the display's calls with nothing to do here
; (the sprite area's: core.asm vdp_planar, vdp_copy, tile_script, stage_gfx)
vdp_off:
vdp_on:
fm_detect:
vdp_clear:
vdp_fill:
vdp_map:
vdp_raw:
vdp_font:
vdp_reg:
title_dissolve:
        ret
; the sound reset, all quiet (the interrupt does it: core.asm snd_irq)
sound_reset:
sound_mute:
        ld a,1
        ld (snd_reset),a
        ret

        include "flow_rest.asm"     ; (what the tails could not hold)

flow_sp:        dw 0                ; (0: not started)
flow_main_sp:   dw 0
flow_job:       db 0
flow_n:         db 0                ; frames in this step
flow_bank:      db 0                ; (a graphics script's bank: the screens')
flow_pad_old:   db #FF
