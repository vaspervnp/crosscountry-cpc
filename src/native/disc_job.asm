; Reads from the disc by the interrupt, while the game goes on: each
; interrupt a step of one (job_tick), none waiting:
;   the seek (to another track: ~6 ms a track and 15 to settle) asked, its
;   end sensed (J_SEEK); READ ID until the ID of the sector before it on
;   the track (2:1 interleave: disc_prev) passes, then 4 interrupts (13-17
;   ms: its ID ~23 ms after that one), then READ DATA and its transfer
;   (interrupts off ~28 ms); too late for it (another interrupt long), the
;   read left to end (an overrun) and the ID looked for again.
; Three lanes (job_lane), the first asked first (job_start):
;   S (1)   a sprite job's part (gfx.asm s_ask: s_hdr), into gfx_buf, then
;           left there for the game's own unpack (s_ready: gfx.asm s_take)
;   H (0)   a horizon's (or the gate's) three parts (disc_job_x.asm hz_stage:
;           GFX_HZ_C5's 6 bytes each: sector, track, bytes, those before the
;           ZX0 data), each into gfx_buf and unpacked to the tails here
;           (gfx_hz_unpack); while gfx_buf holds no S part
;   X (2)   rec_b: bytes into a bank (disc_job_x.asm rec_b_ask): the next
;           stage's graphics ahead into C4 at its fork (fork_ahead: its
;           horizon's and its set's parts) and its lists at its checkpoint,
;           the race's song into the sound's slot (another asked: that one,
;           from its start); where it is
;           kept after each sector, S asked meanwhile first (job_x_next);
;           after the song the head parked by the sets' tracks (job_park)
; The game's own reads hold it off (disc_hold, disc_free: fdc.asm's
; disc_read and disc_chunks): what it asked the controller is brought to
; its end first (drained; a seek to its end too), then it goes on (from
; READ ID).  (Here, from &0004 (disc_job_vec.asm), below the stack
; (disc_job_low.asm), after the core (disc_job_x.asm), at the core's
; stack's bottom (disc_job_hi.asm) and in road_draw.asm's gaps, for room.)

J_START         equ 0               ; job_phase's: the next part (job_start)
J_FIND          equ 1               ;   to its track, READ ID
J_ID            equ 2               ;   READ ID going
J_TICKS         equ 3               ;   interrupts to wait (job_n)
J_LATE          equ 4               ;   a READ DATA to end
J_SEEK          equ 5               ;   a seek going

; the interrupt's (af, bc saved): a step of the read, if any and not held
job_tick:
        ld a,(job_hold)
        and #7F                     ; (bit 7: the clock alone held, job_wait)
        ret nz
        push hl
        push de
        push ix
        ld bc,FDC_MSR
        ld a,(job_phase)
        or a
        jp z,job_start              ; (disc_job_x.asm)
        dec a
        jr z,job_find
        dec a
        jr z,job_id
        dec a
        jr z,job_ticks
        dec a
        jp nz,job_seek              ; (J_SEEK: disc_job_hi.asm)
        in a,(c)                    ; J_LATE: until its result
        add a,a
        jr nc,job_out
        and #40                     ; (EXM, shifted)
        jr nz,job_out
        call disc_result
        jr job_find
job_out:
        pop ix
        pop de
        pop hl
        ret

job_find:                           ; to its track (the seek: J_SEEK), READ ID
        ld a,(job_lane)
        cp 3
        jp nc,job_done_out          ; (the head parked: the next part)
        ld a,(job_trk)
        ld d,a
        ld a,(disc_track)
        cp d
        jp nz,job_seek_go           ; (disc_job_hi.asm)
job_find_id:
        ld a,#4A                    ; READ ID
        call disc_out
        xor a
        call disc_out
        ld a,J_ID
job_phase_out:
        ld (job_phase),a
        jr job_out

job_id:
        in a,(c)
        and #C0                     ; (RQM, DIO: its result)
        cp #C0
        jr nz,job_out
        jp job_id_read

job_ticks:
        ld hl,job_n
        dec (hl)
        jr nz,job_out
        ld de,(job_sec)             ; e: sector, d: track
        call disc_cmd
        ld a,(job_cfg)              ; (its bank)
        ld bc,#7F00
        out (c),a
        ld bc,FDC_MSR
        ld hl,(job_dst)
        ld de,(job_left)
        call job_xfer
        push af
        ld bc,(ram_cfg)
        out (c),c
        pop af
        ld a,J_LATE
        jr c,job_phase_out
        ld (job_dst),hl
        ld hl,(job_left)
        ld de,-512
        add hl,de
        jp nc,job_part_done         ; (<= 512 left: all read)
        ld a,h
        or l
        jp z,job_part_done
        ld (job_left),hl
        ld hl,job_sec               ; the next sector
        ld a,(hl)
        inc a
        cp #CA
        jr c,job_next_sec
        ld a,#C1
        inc hl
        inc (hl)
        dec hl
job_next_sec:
        ld (hl),a
        ld a,(job_lane)
        cp 2
        jp nz,job_find
        jp job_x_next               ; (X: disc_job_x.asm)

; the game's own read (hold, then free): the job's command to its end,
; then on from READ ID.  A seek or a READ DATA too late (J_SEEK, J_LATE:
; up to a turn or more) waited for with the interrupts on, the clock and
; the reader held meanwhile (job_hold: core.asm irq_sound, job_tick), then
; as they were (a hold asked with them off: an S, s_ask_back, after
; cd_start's di); the others (J_FIND, J_ID, J_TICKS: a READ ID's result at
; most, ~23 ms) as they are: the interrupt's own hold, rec_b_ask by
; job_h_end, is at J_TICKS (never the interrupts on in it)
disc_hold:
        push af
        ld a,(job_hold)
        inc a
        ld (job_hold),a
        dec a
        and #7F
        jr nz,disc_hold_out         ; (held already)
        ld a,(job_on)
        or a
        jr z,disc_hold_out
        ld a,(job_phase)
        or a
        jr z,disc_hold_out          ; (nothing asked yet)
        push bc
        ld b,a
        ld a,i                      ; (P/V: IFF2; an interrupt taken in it
        jp pe,disc_hold_if          ; clears it, the NMOS Z80's: again)
        ld a,i
disc_hold_if:
        push af
        ld a,b
        cp J_LATE
        jr c,disc_hold_wait         ; (short: as they are)
        ei
        cp J_SEEK
        call z,job_seek_end         ; (a seek: to its end)
disc_hold_wait:
        ld bc,FDC_MSR
disc_hold_drain:                    ; (its result's bytes; data left to
        in a,(c)                    ; overrun)
        bit 4,a
        jr z,disc_hold_done
        add a,a
        jr nc,disc_hold_drain
        add a,a
        jr nc,disc_hold_drain
        add a,a                     ; (EXM)
        jr c,disc_hold_drain
        inc c
        in a,(c)
        dec c
        jr disc_hold_drain
disc_hold_done:
        pop af
        jp pe,disc_hold_was
        di                          ; (as they were)
disc_hold_was:
        ld a,J_FIND
        ld (job_phase),a
        pop bc
disc_hold_out:
        pop af
        ret
