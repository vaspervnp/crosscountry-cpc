; The floppy controller (uPD765), driven without the firmware: drive 0,
; DATA format (sectors #C1-#C9, 512 bytes, 2:1 interleave: C1 C6 C2 C7 C3
; C8 C4 C9 C5), the motor left on by the loader.  For any caller;
; SECTOR_BUF (512 bytes) is the caller's.
; Interrupts must be off while a sector comes (a byte every 32 us).
; Called with them off, they stay off.  Called with them on (the game's),
; only a sector's transfer has them off (~25 ms): the seeks and the wait
; for the sector with them on, timed by the interrupts (300 a second):
; the ID of the sector before it on the track (READ ID), then 5 interrupts
; (its ID ~23 ms after); a sector after the one just read (one between: its
; ID ~27 ms after its end), 6.  Too late for its ID (the interrupt long),
; the read is left to end (an overrun) and the sector looked for again.
; (Here and in road_draw.asm's table rests, for room.)

FDC_MSR         equ #FB7E           ; main status (#FB7F: data)
FDC_READ        equ #46             ; read data, MFM

; bc bytes from track d, sector e (and on) to hl: the whole sectors
; straight there (no copy between: the next one's ID still to come), the
; last part through SECTOR_BUF
disc_read:
        call disc_hold              ; (the interrupt's read held off: disc_job.asm)
        call disc_read_go
        jp disc_free
disc_read_go:
        call disc_mode
        ld a,(disc_track)
        inc a
        call z,disc_recalibrate     ; (#FF: not known yet)
disc_sector:
        ld a,b
        or c
        ret z                       ; all read
        ld a,(disc_track)
        cp d
        call nz,disc_seek
        ld a,b
        cp 2
        jr c,disc_part              ; (less than a sector left)
        push bc
        call disc_read_sector
        pop bc
        dec b
        dec b
        ld a,(disc_next_id)         ; the next sector
        ld e,a
        ld a,(disc_next_track)
        ld d,a
        jr disc_sector
disc_part:
        push bc
        push hl
        ld hl,SECTOR_BUF
        call disc_read_sector
        pop de
        pop bc
        ld hl,SECTOR_BUF
        ldir
        ret

; b sectors from track d, sector e on, straight to hl: 3 to a 2K block's
; first 1536 bytes, the next 3 to the next block's (src/native/screen.asm's
; packs); interrupts off
disc_chunks_go:                     ; (disc_chunks: disc_job_low.asm)
        call disc_mode
        ld a,(disc_track)
        inc a
        call z,disc_recalibrate
        ld c,3
disc_chunk:
        ld a,(disc_track)
        cp d
        call nz,disc_seek
        push bc
        call disc_read_sector
        pop bc
        ld a,(disc_next_id)
        ld e,a
        ld a,(disc_next_track)
        ld d,a
        dec c
        jr nz,disc_chunk_on
        ld c,3
        inc h                       ; (past the block's other 512)
        inc h
disc_chunk_on:
        djnz disc_chunk
        ret

; read sector e of track d (the head there) to hl; the next one's id and
; track -> disc_next_id, disc_next_track
disc_read_sector:
        ld a,e
        inc a
        cp #CA
        ld c,d
        jr c,disc_same_track
        ld a,#C1
        inc c
disc_same_track:
        ld (disc_next_id),a
        ld a,c
        ld (disc_next_track),a
        ld a,(disc_ei)
        or a
        jr z,disc_command           ; (interrupts off: at once)
        ld a,(disc_last)            ; right after sector e - 1?
        inc a
        cp e
        jp nz,disc_find
        ld b,6
        jp disc_ticks
disc_command:
        ld a,e
        ld (disc_want),a
        call disc_cmd
        ld bc,FDC_MSR
        ld a,(disc_ei)
        or a
        call nz,disc_first          ; (interrupts on: its first byte)
        jr disc_byte

; READ DATA: track d, sector e, the sector only
disc_cmd:
        ld a,FDC_READ
        call disc_out
        xor a                       ; drive 0, head 0
        call disc_out
        ld a,d                      ; C
        call disc_out
        xor a                       ; H
        call disc_out
        ld a,e                      ; R
        call disc_out
        ld a,2                      ; N: 512 bytes
        call disc_out
        ld a,e                      ; EOT: this sector only
        call disc_out
        ld a,#2A                    ; GPL
        call disc_out
        ld a,#FF                    ; DTL
        jp disc_out
disc_byte:                          ; the execution phase: a byte when RQM,
        in a,(c)                    ; until EXM ends
        jp p,disc_byte
        and #20
        jr z,disc_done
        inc c
        in a,(c)
        ld (hl),a
        dec c
        inc hl
        jr disc_byte
disc_done:
        call disc_result
        ld a,(disc_want)
        ld (disc_last),a
        ld a,(disc_ei)              ; (the interrupt held up, now: before
        or a                        ; the next one's ID)
        ret z
        ei
        ret
disc_result:                        ; ST0-ST2, C, H, R, N (the CPC has no
        ld e,7                      ; terminal count: "end of cylinder" is
disc_result_byte:                   ; how a read ends)
        call disc_in
        dec e
        jr nz,disc_result_byte
        ret

; a from the controller
disc_in:
        push bc
        ld bc,FDC_MSR
disc_in_wait:
        in a,(c)
        add a,a
        jr nc,disc_in_wait
        inc c
        in a,(c)
        pop bc
        ret

disc_track:     db #FF              ; where the head is (#FF: not known)
disc_next_id:   db 0
disc_next_track: db 0
disc_ei:        db 0                ; the caller's interrupts on
disc_last:      db #FF              ; the sector just read (#FF: none)
disc_want:      db 0
