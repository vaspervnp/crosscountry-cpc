; The score, the clock, the lap's time and the goal's bonus, our own: each
; written to its contract, under the name its callers (the logic, flow.asm's
; jobs, course.asm) call it by.  The variables are the logic's, at their
; places in the pages (ram_vars.asm);
; what each shows is the native's (the HUD's time and score, texts.asm's
; bonus), from them.  Base 1.

; score_add: the score: A the offset of a points entry's last byte in bank 2's
; table (b2_hiscores+#E0: 4 BCD bytes each, high first), added to the score
; ($DE21-$DE24, BCD, high first; past 99999999 it wraps) and the score
; drawn again (v_score_redraw #FF); not while v_hud_off isn't 0 (the score not counted:
; then A is v_hud_off).  A #FF, DE v_score_redraw, BC kept, HL not.  Its own walk: the
; entry by DE from its lowest byte (its place by A, the table's address
; added byte by byte), the score by L in its page; the lowest bytes added,
; the three above with their carries
score_add:
        ld h,a                      ; (the offset, while v_hud_off is read)
        ld a,(v_hud_off)
        or a
        ret nz
        ld a,h
        add a,(b2_hiscores+#E3)&#FF
        ld e,a
        adc a,(b2_hiscores+#E3)>>8
        sub e
        ld d,a                      ; DE: the entry's lowest byte
        ld hl,v_score_units                 ; HL: the score's
        assert v_score_redraw>>8 == v_score_units>>8
        ld a,(de)
        add a,(hl)
        daa
        ld (hl),a
        dec l
        dec de
        ld a,(de)
        adc a,(hl)
        daa
        ld (hl),a
        dec l
        dec de
        ld a,(de)
        adc a,(hl)
        daa
        ld (hl),a
        dec l
        dec de
        ld a,(de)
        adc a,(hl)
        daa
        ld (hl),a
        dec hl                      ; (v_score_redraw: drawn again; F the top's daa's)
        ld a,#FF
        ld (hl),a
        ex de,hl
        ret

; clock_tick: the clock, a frame of it (the jobs C, E, #10, #12 and the lights'
; last): stopped while v_goal isn't 0 (the goal's); else the stage's time
; (v_lap_time, frames, 16 bits) one more, and the second's frames (v_second_frames, 59 to
; 0) one less; past 0 (#80-#FF) a second gone: v_second_frames 59, and the time
; left (v_time, BCD) one less and drawn again (v_time_redraw #FF), or, none left,
; the time is up: slot 0's object (v_slots) the time up's, #18, if the slot
; is free.  BC, DE kept.  The stage's frames a byte at a time (the high
; one only on the low's carry), the time left and its flag as a pair
clock_tick:
        ld a,(v_goal)
        or a
        ret nz
        ld hl,v_lap_time
        inc (hl)
        jr nz,clock_second
        inc l
        inc (hl)
clock_second:
        assert v_second_frames>>8 == (v_lap_time+1)>>8
        ld l,v_second_frames&#FF
        dec (hl)
        ret p                       ; (0-#7F: the same second)
        ld (hl),59
        ld hl,(v_time_redraw)               ; (H the time left, L its flag)
        ld a,h
        sub 1
        jr c,clock_up               ; (none left)
        daa
        ld h,a
        ld l,#FF                    ; (drawn again)
        ld (v_time_redraw),hl
        ret
clock_up:
        ld a,(v_slots)
        or a
        ret nz
        ld a,#18
        ld (v_slots),a
        ret

; lap_time: the lap's time, the stage's (v_last_lap_time, frames at 60 a second) shown
; for a while (v_lap_shown 64 steps, course.asm lap_shown; v_sign_frame #48: the sign's
; request): its digits as the logic's tiles (#B2 + n) at v_lap_minutes_tile (minutes),
; v_lap_sec_tens_tile and v_lap_sec_units_tile (seconds), v_lap_tenths_tile (tenths: the frames / 6) and v_lap_hundredths_tile (the
; hundredths: 0, 2, 4, 6, 8, 8 by the frames left over, one more for R's bit
; 0).  IX v_lap_minutes_tile, A #48, BC kept (DE, HL not: the race loop's next,
; curve_step, loads both first)
lap_time:
        ld ix,v_lap_minutes_tile
        ld hl,(v_last_lap_time)
        ld de,-3600
        ld a,#B2-1
lap_min:
        inc a
        add hl,de
        jr c,lap_min
        ld (ix+0),a
        ld de,3600
        add hl,de                   ; (the minute's frames)
        ld e,60
        call math_div8                  ; (HL the seconds, A the frames left)
        ld d,a
        ld a,l
        call lap_tens
        ld (ix+4),h
        ld (ix+6),a
        ld a,d
        ld h,#B2-1
lap_tenths:
        inc h
        sub 6
        jr nc,lap_tenths
        ld (ix+10),h
        add a,a                     ; (-12 to -2: 2 x the frames left over - 12)
        add a,#B2+12
        cp #B2+10
        jr c,lap_hundredths
        sub 2                       ; (5 left: 8, as 4's)
lap_hundredths:
        ld d,a
        ld a,r
        and #01
        add a,d
        ld (ix+12),a
        ld a,#40
        ld (v_lap_shown),a
        ld a,#48
        ld (v_sign_frame),a
        ret
; A (0-99) -> H its tens' tile, A its units'
lap_tens:
        ld h,#B2-1
lap_tens_k:
        inc h
        sub 10
        jr nc,lap_tens_k
        add a,#B2+10
        ret

; bonus_step: the goal's bonus (a job's, every frame while v_bonus isn't 0): 1, it
; is shown (the native's texts: v_bonus_seconds, v_bonus_tenths) and counting starts at the
; next frame that isn't the race loop's job (v_frame_job #12): 2; 2, after v_bonus_pause
; frames, a tenth of the time left a frame (v_bonus_tenths, 10 to a second: v_bonus_seconds,
; BCD), 1,000 points each (bank 2's entry #54), the tick sounded (v_sound_cmd
; #8D) every second tenth; the time all gone, 3, for 30 frames (v_bonus_pause),
; then 0.  Its states stepped by inc (hl) on v_bonus; the pause by a
; borrow; the time left as a pair in DE
bonus_step:
        ld a,(v_bonus)
        or a
        ret z
        ld hl,v_bonus
        dec a
        jr nz,bonus_on
        ld a,(v_frame_job)                ; (1: shown)
        cp #12
        ret z
        inc (hl)                    ; (2)
        ret
bonus_on:
        dec a
        jr nz,bonus_last            ; (3, or past it)
        ld a,(v_bonus_pause)                ; (2: the pause, then a tenth a frame)
        sub 1
        jr c,bonus_tenth
        ld (v_bonus_pause),a
        ret
bonus_tenth:
        ld de,(v_bonus_seconds)               ; (E the seconds, D the tenths)
        inc d
        dec d
        jr nz,bonus_point
        ld a,e                      ; (a second more, in tenths)
        sub 1
        jr c,bonus_done
        daa
        ld e,a
        ld d,10
bonus_point:
        dec d
        ld (v_bonus_seconds),de
        bit 0,d
        jr nz,bonus_add
        ld a,#8D
        ld (v_sound_cmd),a
bonus_add:
        ld a,#54
        jp score_add
bonus_done:
        ld a,30
        ld (v_bonus_pause),a
        inc (hl)                    ; (3)
        ret
bonus_last:
        ld hl,v_bonus_pause
        dec (hl)
        ret nz
        xor a
        ld (v_bonus),a
        ret
