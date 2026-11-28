; (disc_job.asm's, here for room: below the stack, which goes no lower
; than ~&3EB4 in the flow tests (tools/cpcdbg sp_min), its deepest with
; the interrupt's read ~50 bytes more)
STACK_LOW       equ #3E78

; a sector's bytes (C6 paged, interrupts off): its first ~25 ms at most
; (carry: too late), de of them to hl on (hl after them), its result
job_xfer:
        dec de                      ; (stored while de >= 0)
        ld ix,#0680
job_xfer_wait:
        in a,(c)
        jp m,job_xfer_go
        dec ix
        ld a,ixh
        or ixl
        jr nz,job_xfer_wait
        scf
        ret
job_xfer_go:
        and #20
        jr z,job_xfer_end
job_xfer_byte:
        inc c
        in a,(c)
        dec c
        ld (hl),a
        dec de
        bit 7,d
        jr nz,job_xfer_last
        inc hl
job_xfer_next:
        in a,(c)
        jp p,job_xfer_next
        and #20
        jr nz,job_xfer_byte
job_xfer_end:
        push hl
        call disc_result
        pop hl
        or a
        ret
job_xfer_last:                      ; (the rest read, not kept)
        inc hl
job_xfer_skip:
        in a,(c)
        jp p,job_xfer_skip
        and #20
        jr z,job_xfer_end
        inc c
        in a,(c)
        dec c
        jr job_xfer_skip

; fdc.asm's (a static screen's pack): the interrupt's H given up (the
; screen shows where it unpacks: screen A's tails; the race asks again),
; S's and X's on after it
disc_chunks:
        call disc_hold
        xor a
        ld (h_on),a
        ld (job_phase),a
        call disc_chunks_go
        jr disc_free

disc_free:
        push af
        ld a,(job_hold)
        dec a
        ld (job_hold),a
        pop af
        ret

; a = the sector before sector a on the track (2:1 interleave: C1 C6 C2
; C7 C3 C8 C4 C9 C5)
disc_prev:
        cp #C6
        jr nc,disc_prev_hi
        add a,4+5
disc_prev_hi:
        sub 5
        ret

job_on:         db 0                ; a read going
job_hold:       db 0                ; the game's reads going
job_phase:      db 0
job_n:          db 0
job_part:       db 0
job_ptr:        dw 0                ; -> its parts' headers (C5)
job_sec:        db 0                ; (the header's order, then rec_b's:
job_trk:        db 0                ; disc_job_hi.asm)
job_left:       dw 0
job_skip:       dw 0
job_dst:        dw 0
job_cfg:        db 0                ; (the bank it goes to)
        assert $ <= STACK_LOW
