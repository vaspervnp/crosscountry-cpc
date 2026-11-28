; (disc_job.asm's, here for room: the core's stack's bottom, which goes no
; lower than ~&3FB2 in the flow tests: the main loop's ~&3FD6, the
; interrupt's 34 bytes under it at most) the reader's lanes' state, a
; part's end, the seek; the race's song waited for

job_lane:       db 0                ; the part read: 0 H, 1 S, 2 X (3: the head
                                    ; parked, disc_job_x.asm job_park)
h_on:           db 0                ; H asked (disc_job_x.asm hz_stage)
job_t0:         db 0                ; (frames) its part's start (s_ask_go)
s_on:           db 0                ; S asked (s_hdr: gfx.asm s_ask)
s_ready:        db 0                ; S's part read, in gfx_buf (gfx.asm s_take)
s_hdr:          ds 6                ; S's part: sector, track, bytes, skipped
rec_b:          ds 10               ; X: sector (0: none), track, bytes, -,
                                    ; place, bank, what its end leaves (the
                                    ; first four and the place: where it is,
                                    ; after each sector: job_x_next)
rec_new:        db 0,0              ; (rec_b_ask's: the bank, the value)
ahead_st:       db #FF              ; C4's LISTS_C4: a stage's lists (#FE, #FF:
                                    ; none)
                db 0                ; (rec_flag's second for C4: none)
song_want:      db #FF              ; the race's song, after H (flow.asm flow_race)

; (job_part_done's: a the lane) S's part in gfx_buf; X's read: its value
job_done_sx:
        dec a
        jr nz,job_done_x
        ld (s_on),a                 ; (S asked till its part is in: from its
        inc a                       ; start again if the reader's put back,
        ld (s_ready),a              ; job_phase 0: hz_stage, disc_chunks)
        jr job_done_out
job_done_x:
        dec a                       ; (a = 0: none)
        ld (rec_b),a
        ld a,(job_cfg)
        call rec_flag
        ld a,(rec_b+9)
        ld (hl),a
        inc hl
        ld (hl),a
        ld a,(job_cfg)              ; (the race's song: then the head parked,
        cp SOUND_CFG                ; disc_job_x.asm)
        jp z,job_park
job_done_out:
        xor a
        jp job_phase_out

; (job_find's: d the track) SEEK, its end sensed by the interrupts after
; (J_SEEK; disc_hold's: to its end, disc_job_x.asm job_seek_end)
job_seek_go:
        ld a,#0F
        call disc_out
        xor a
        call disc_out
        ld a,d
        call disc_out
        ld a,J_SEEK
        jp job_phase_out
job_seek:                           ; J_SEEK: sense interrupt status
        ld a,8
        call disc_out
        call disc_in                ; ST0
        cp #80
        jp z,job_out                ; (nothing yet)
        ld d,a
        call disc_in                ; PCN
        bit 5,d
        jp z,job_out                ; (not a seek's end: again)
        ld (disc_track),a
        jp job_find                 ; (READ ID; the head parked: the next part)

; core.asm sound_load's (a the song asked): the reader at it (X: the
; race's, after H, job_h_end)? till it has it (the clock held), and
; sound_load no further if it is in; else sound_load reads it
sound_check:
        ld b,a
        ld a,(rec_b+8)
        cp SOUND_CFG
        jr nz,sound_check_go        ; (C4's, or none)
        ld hl,rec_b
        call job_wait
        ld a,(snd_loaded)
        cp b
        jr nz,sound_check_go
        pop af                      ; (in: sound_load no further)
        ret
sound_check_go:
        ld a,#FF                    ; (the race's not after H then)
        ld (song_want),a
        ld a,b
        ld (snd_loaded),a
        ret
job_hi_end:
        assert snd_loaded == snd_want+1    ; (rec_flag's)
