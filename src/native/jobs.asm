; The race loop's frames' jobs, ours: what each of the four jobs the race
; loop hands its frames (job_race_car, job_race_pad, job_race_sign,
; job_race_scroll: the logic's interrupt's; natively flow.asm's flow_frame
; runs it, by flow_jobs) does that the game sees, the steps it calls in
; their fixed order.  Not here (the display's and the sound's, native
; elsewhere): the VDP's registers' outs (v_line_irq's, v_fine_scroll's) and
; the line's waits, the sprite table's upload and the HUD's (the
; display's own, elsewhere), the road's name table and the scroll table's copy for
; the line interrupt ($C800), the sound's tick (the native's interrupt's)
; and the interrupt's end; $DE88 (the line interrupt's table page: a byte
; of its routine's copy at $DE80, the display's; natively course_out's page
; by v_fork).  Flow.asm includes it, in the jobs' place (padded to their
; 158 bytes, so that the start, flow_start, main.asm's, and the flow after
; it stay in place).

; job #C: the band's phase and a stage's fading colours (ph_step), the
; player car's frame's tiles (img_player; its img_models at the loop's
; end, with the sprite table: core.asm img_step), the goal's bonus
; (bonus_step), the clock (clock_tick)
job_race_car:
        call ph_step
        call img_player
        call bonus_step
        jp clock_tick

; job #E: the goal's bonus, the tiles' stream (img_stream), the
; joypad (job_pad: frames.asm), the clock
job_race_pad:
        call bonus_step
        call img_stream
        call job_pad
        jp clock_tick

; job #10: the band's phase, the goal's bonus, the sign's tiles
; (img_sign), the tiles' stream, the clock
job_race_sign:
        call ph_step
        call bonus_step
        call img_sign
        call img_stream
        jp clock_tick

; job #12: the goal's bonus while v_bonus isn't 0 (before the
; registers or after: they share nothing); the VDP's register 10 for the frames to
; come, the line interrupt's count, v_line_irq, the shape's (v_shape_line_irq); its
; register 8, the background's fine scroll, v_fine_scroll: the complement's low 3
; bits of the arches' v_arches_on while it isn't 0 (#FF: 0), else of the
; background's scroll's v_bg_scroll; the clock
job_race_scroll:
        ld a,(v_bonus)
        and a
        call nz,bonus_step
        ld a,(v_shape_line_irq)
        ld (v_line_irq),a
        ld a,(v_arches_on)
        and a
        jr nz,j12_fine
        ld a,(v_bg_scroll)
j12_fine:
        cpl
        and 7
        ld (v_fine_scroll),a
        jp clock_tick
