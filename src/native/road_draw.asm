; The road's drawing: a line in full (two passes: runs to a fill list, the
; list run on the four scanlines), moved (the pixels at its runs' ends), or
; its marks' colours; the shape's lines expanded into road_buf.  The
; screen's line addresses come from road_lines (two screens), the road
; data and road_buf are in bank C4, paged while the road is drawn, so
; the marks lists are built in place (src/native/road.asm drives it all).

; byte a at hl on the line's four scanlines (hl kept)
macro ROAD_PUT2
        ld (hl),a
        set 3,h                 ; 1
        ld (hl),a
        set 4,h                 ; 3
        ld (hl),a
        res 3,h                 ; 2
        ld (hl),a
        res 4,h
mend

; the pixels b (outside mask keep) into the byte at hl on the line's
; scanlines, keeping its other pixel: read for each logic line (0 and 2), as
; under the car (car.asm) the two hold different pixels, each line's
; on the scanline after it too (hl kept)
macro ROAD_KEEP2 keep
        ld a,(hl)
        and {keep}
        or b
        ld (hl),a
        set 3,h
        ld (hl),a
        set 4,h
        res 3,h
        ld a,(hl)
        and {keep}
        or b
        ld (hl),a
        set 3,h
        ld (hl),a
        res 3,h
        res 4,h
mend


road_draw_all_b:
        ld a,b
road_draw_all:
        ld (hl),a               ; drawn with it
        ld b,a
        ld a,LEFT
        sub b
        ld (road_lo),a          ; the logic column (scrolled) at the left edge
        ld (road_p1_lo+1),a
        ld a,(road_lines)       ; its screen address (lines_a, lines_b:
        add a,c                 ; one page)
        add a,c
        ld l,a
        ld h,lines_a>>8
        ld a,(hl)
        inc l
        ld h,(hl)
        ld l,a
        ld (road_scr),hl        ; (no line crosses a page: the fill's one)
        ld a,(road_sky_i)
        ld b,a
        ld a,c
        sub b
        jr nc,road_draw_road
        ld l,c                  ; sky (for now)
        set 7,l
        ld h,road_ln_kmask>>8
        ld (hl),KEY_SKY
        xor a
        ld (road_p1_lo+1),a
        ld bc,SCR_PX            ; (b: from column 0, c: all of it)
        ld de,road_sky_run
        jp road_draw_one
road_draw_road:                 ; a = its line (pair) in the shape
        and #FC                 ; its row's mask (rows of 4 pairs), * 2
        rrca
        ld e,a
        ld d,0
        ld hl,rs_masks
        add hl,de
        ld a,(hl)
        ld (road_mb),a
        ld b,a                  ; (b: masked?)
        inc hl
        ld e,(hl)
        or e
        ld l,c
        set 7,l
        ld h,road_ln_kmask>>8
        ld (hl),a               ; drawn with this mask
        res 7,l
        ld a,e
        ld (road_neg),a
        ld h,road_ln_marks>>8
        ld a,(road_lit)
        and (hl)
        set 7,l
road_kl4:
        ld h,road_ln_klit>>8
        ld (hl),a               ; and these marks lit
        res 7,l
        ld h,road_ln_lo>>8     ; its runs
        ld e,(hl)
        set 7,l
        ld d,(hl)
        call z,road_unlit       ; (the and's z, the lds and set/res keep it: its marks all unlit, as 3 runs)
        inc b                   ; (not masked: straight to pass 1)
        dec b
        jr nz,road_draw_masked
        ld c,SCR_PX
        jp road_draw_unm
road_draw_masked:
        ld a,b
        add a,a
        add a,a
        neg
        ld (road_m),a           ; the mask's edge: 256 - 4b
        ld (road_main),de
        ld de,road_sand_run     ; masked with sand ...
        ld a,(road_fork)
        or a
        jr z,road_draw_other
        ld h,road_ln_alo>>8    ; ... or the fork's other line
        ld d,(hl)
        res 7,l
        ld e,(hl)
road_draw_other:
        ld (road_other),de
road_draw_pieces:
        ld hl,road_pieces       ; the pieces of the line, from one list
        ld a,(road_lo)          ; of runs each: the masked part and the
        ld b,a                  ; rest, and split where the logic column
road_draw_width:                ; wraps from 255 to 0
        ld c,SCR_PX                ; (the pixels drawn: 40 for road_window)
road_draw_piece:                ; b = its first column, c = pixels left
        ld de,(road_main)
        ld a,(road_mb)
        or a
        ld a,255
        jr z,road_draw_seg      ; not masked: one segment, 0-255
        ld a,(road_m)
        dec a
        cp b
        jr c,road_draw_right
        push af                 ; the segment 0 .. m-1
        ld a,(road_neg)
        or a
        jr z,road_draw_left
        ld de,(road_other)
road_draw_left:
        pop af
        jr road_draw_seg
road_draw_right:                ; the segment m .. 255
        ld a,(road_neg)
        or a
        jr nz,road_draw_right_main
        ld de,(road_other)
road_draw_right_main:
        ld a,255
road_draw_seg:                  ; a = the segment's last column, de -> runs
        sub b                   ; columns after b in the segment
        cp c
        jr nc,road_draw_fits    ; (c - 1 of them or more: the rest fits)
        inc a
        cp c
        jr z,road_draw_fits
        dec a
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld (hl),b
        inc hl
        ld d,a
        ld a,b                  ; to the segment's end
        add a,d
        ld (hl),a
        inc hl
        inc hl
        inc a
        ld b,a                  ; the next piece's first column
        push hl
        ld hl,road_lo
        sub (hl)
        pop hl
        ld (hl),a               ; its end on screen
        inc hl
        ld a,c
        sub d
        dec a
        ld c,a
        jr road_draw_piece
road_draw_fits:                 ; to the right edge
        ld a,l                  ; (the line's only piece: straight to pass 1)
        cp road_pieces&#FF
        jr z,road_draw_one
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld (hl),b
        inc hl
        ld a,b
        add a,c
        dec a
        ld (hl),a
        inc hl
        inc hl
road_draw_width2:
        ld (hl),SCR_PX             ; (as road_draw_width)
        inc hl
        ld (hl),0
        inc hl
        ld (hl),0               ; no more
        jr road_draw_go

; pass 1, one piece: runs de, columns b to b + c - 1, its end on screen c
road_draw_one:
        ld a,b
        ld (road_p1_seek+1),a
        add a,c
        dec a
        ld (road_p1_last+1),a
        ld a,c
        ld (road_p1_lim+1),a
        ex de,hl
        di
        ld (road_sp),sp
        ld sp,hl
        ld hl,road_entries
        ld ix,0                 ; ixl: the next pixel; ixh: the last run's byte
        ld d,road_pen_f>>8
        ld iy,road_p1_run
        jp road_p1_seek_run

; pass 1: the pieces' runs to the fill list
road_draw_go:
        di
        ld (road_sp),sp
        ld iy,road_p1_piece     ; (a list: its pieces one by one)
        ld (road_p1_fin+2),iy
        ld ix,0                 ; ixl: the next pixel; ixh: the last run's byte
        ld hl,road_pieces
        ld (road_piece_at),hl
        ld hl,road_entries
road_p1_piece:                  ; the next piece: its runs, its columns
        ld sp,(road_piece_at)
        pop bc
        ld a,b
        or a
        jp z,road_p1_list_end
        pop de                  ; e = its first column, d = its last
        pop af                  ; a = its end on screen
        ld (road_piece_at),sp
        ld (road_p1_lim+1),a
        ld a,d
        ld (road_p1_last+1),a
        ld a,e
        ld (road_p1_seek+1),a
        ld (road_p1_src),bc
        ld sp,(road_p1_src)
        ld d,road_pen_f>>8
        ld iy,road_p1_run
road_p1_seek_run:               ; to the run with the first column
        pop bc
        ld a,c
        dec a
road_p1_seek:
        cp 0
        jr c,road_p1_seek_run
        jr road_p1_have
road_p1_run:
        pop bc                  ; c = its end (0: 256), b = its pen
road_p1_have:
        ld e,b
        ld a,(de)
        ld e,a                  ; e = its byte
        ld a,c
        dec a
road_p1_last:
        cp 0                    ; (the piece's last column)
        jp nc,road_p1_final
        inc a
road_p1_lo:
        sub 0                   ; (road_lo): its end on screen
road_p1_emit:                   ; up to pixel a (screen) in byte e
        ld c,a
        ld a,ixl
        rrca
        jr c,road_p1_odd
road_p1_even:                   ; a = the next byte
        ld b,a
        ld a,c
        srl a
        sub b                   ; whole bytes
        jr z,road_p1_kept       ; (FILL_MAX at most: a line)
road_p1_fill:
        add a,a
        add a,a
        neg
        inc l
        ld (hl),e
        inc l
        ld (hl),a
        inc l
road_p1_hi:
        ld (hl),-1+road_fast_end>>8 ; (the fill's page)
        inc l
road_p1_kept:
        ld ixl,c
        ld ixh,e
        jp (iy)
road_p1_odd:                    ; the last run's pixel and this one's
        ld a,ixh
        and #AA
        ld b,a
        ld a,e
        and #55
        or b
        inc l
        ld (hl),a
        inc l
        ld (hl),256-4
        inc l
road_p1_hi2:
        ld (hl),-1+road_fast_end>>8
        inc l
        ld a,ixl
        inc a
        cp c
        jr z,road_p1_kept
        rrca
        jr road_p1_even
road_p1_final:                  ; the piece ends in this run
road_p1_lim:
        ld a,0
road_p1_fin:
        ld iy,road_p1_end       ; (road_p1_piece: a list's, road_draw_go)
        jp road_p1_emit
road_p1_list_end:               ; (road_p1_fin back to one piece's)
        ld iy,road_p1_end
        ld (road_p1_fin+2),iy
road_p1_end:                    ; pass 2: run the list, on scanlines 0
        inc l                   ; and 2, then again on 1 and 3
        inc l
        ld (hl),road_p2_done & #FF
        inc l
        ld (hl),road_p2_done>>8
        ld hl,(road_scr)
        ld d,h
        ld e,l
        set 4,d
        ld sp,road_entries
        jp road_fast_end
road_p2_done:
        bit 3,h                 ; (1 and 3 done too?)
        jr nz,road_p2_out
        ld hl,(road_scr)
        set 3,h
        ld d,h
        ld e,l
        set 4,d
        ld sp,road_entries
        jp road_fast_end
road_p2_out:
        ld sp,(road_sp)
        ei
        ret


; the road under the car (car.asm) on line c (a road line, as drawn):
; its pixels 44-83 (bytes 22-41), on the screen at hl
road_window:
        ld de,((2*CAR_BYTE)<<8)|(2*CAR_W)
        ; fall through

; line c (a road line, as drawn): its columns d to d + e - 1 (d, e even),
; on the screen at hl (byte d / 2 of the line)
road_span:
        ld (road_scr),hl
        ld a,e
        ld (road_draw_width+1),a
        ld (road_draw_width2+1),a
road_span_lit:
        ld l,c
        ld h,road_ln_hs>>8
        ld b,(hl)               ; its scroll
        ld a,LEFT
        add a,d
        sub b
        ld (road_lo),a
        ld (road_p1_lo+1),a
        ld a,(road_sky_i)
        ld b,a
        ld a,c
        sub b
        and #FC                 ; its row's mask (rows of 4 pairs), * 2
        rrca
        ld e,a
        ld d,0
        ld hl,rs_masks
        add hl,de
        ld a,(hl)
        ld (road_mb),a
        ld b,a                  ; (b: masked?)
        inc hl
        ld a,(hl)
        ld (road_neg),a
        ld l,c
        ld h,road_ln_marks>>8
        ld a,(road_lit)
        and (hl)                ; lit now
        jr z,road_span_k        ; (none: as 3 runs, z kept)
        ld e,a
        ld a,(road_kl1+1)       ; as drawn (road_ln_klit)
        ld h,a
        set 7,l
        ld a,(road_fork)
        or a
        ld a,(hl)
        jr nz,road_span_fk
        and e                   ; lit as drawn too, else as 3 runs (z)
        res 7,l
        jr road_span_k
road_span_fk:                   ; a fork's line in today's pens: those it
        cpl                     ; wasn't drawn with flagged (bit 6)
        and e
        jr z,$+4
        set 6,(hl)
        res 7,l
        ld a,e
        or a                    ; (nz)
road_span_k:
        ld h,road_ln_lo>>8      ; its runs
        ld e,(hl)
        set 7,l
        ld d,(hl)
        call z,road_unlit       ; (the and's z, kept as above: its marks all unlit, as 3 runs)
        inc b                   ; (not masked: straight to pass 1)
        dec b
        jr nz,road_span_masked
        ld a,(road_draw_width+1)
        ld c,a
        jp road_draw_unm
road_span_masked:
        ld a,b
        add a,a
        add a,a
        neg
        ld (road_m),a
        ld (road_main),de
        ld de,road_sand_run
        ld a,(road_fork)
        or a
        jp z,road_window_other
        ld h,road_ln_alo>>8
        ld d,(hl)
        res 7,l
        ld e,(hl)
road_window_other:
        ld (road_other),de
        jp road_draw_pieces

road_lm_end:    dw 0            ; road_buf: where the next marks list goes

; line c's marks list, built now -> de
road_marks_list:
        push bc
        ld a,c
        call road_lm_one
        pop bc
        ret

; iy -> b descriptor pointers: expand them to de, for the lines from the
; first road line on; c = the page of their pointers (low bytes, high bytes
; at +128)
road_load_set:
        ld a,(road_sky_i)
road_load_set_line:
        push bc
        push af
        ld l,a
        ld h,c
        ld (hl),e
        set 7,l
        ld (hl),d
        ld l,(iy+0)
        ld h,(iy+1)
        inc iy
        inc iy
        call road_expand
        pop af
        push af
        ld l,a
        ld h,road_ln_marks>>8
        ld a,(road_exp_marks)   ; (the fork's other lines' marks too)
        or (hl)
        ld (hl),a
        pop af
        pop bc
        inc a
        djnz road_load_set_line
        ret

; hl -> a descriptor: its full runs to de, its marks to road_exp_marks
road_expand:
        ld b,(hl)               ; runs, bit 7: a full line
        inc hl
        ld a,(hl)
        inc hl
        ld (road_exp_marks),a
        bit 7,b
        jr z,road_expand_half
        res 7,b
        ld a,b
        add a,a
        ld c,a
        ld b,0
        ldir
        ret
road_expand_half:               ; the left half of a symmetric line
        ld a,b
        dec a
        jr nz,road_expand_more
        inc hl                  ; one run: the whole line
        xor a
        ld (de),a
        inc de
        ld a,(hl)
        ld (de),a
        inc de
        ret
road_expand_more:
        push bc
        add a,a
        ld c,a
        ld b,0
        ldir                    ; runs 0 .. n-2 as they are
        pop bc
        dec hl
        dec hl
        ld a,(hl)               ; run n-2's end: the middle run's start
        neg                     ; ... and 256 - it, the middle run's end
        ld (de),a
        inc de
        inc hl
        inc hl
        inc hl
        ld a,(hl)               ; run n-1's pen
        ld (de),a
        inc de
        dec hl
        dec hl
        dec hl                  ; -> run n-2
        dec b
        dec b                   ; b = its index
road_expand_mirror:             ; run i mirrored: ends at 256 - its start
        inc hl
        ld c,(hl)               ; its pen
        dec hl
        xor a                   ; run 0 starts at 0
        inc b
        dec b
        jr z,road_expand_put
        dec hl
        dec hl                  ; -> run i-1, whose end is run i's start
        ld a,(hl)
road_expand_put:
        neg
        ld (de),a
        inc de
        ld a,c
        ld (de),a
        inc de
        ld a,b
        or a
        ret z
        dec b
        jr road_expand_mirror

; line a's marks list (road_paint.asm's, the first time it needs it), at
; road_lm_end on: k | n << 3 (its road's pen k, its marks n), x1 (sand to
; it, road k to 256 - x1, sand; 0: the road k all through), then per mark
; its first column and its length | #10 an edge's | #20, #40 its left,
; right neighbour sand (else the road k; tools/road/build.py checks they
; fit), then 0, 0 -> de
road_lm_one:
        ld de,(road_lm_end)
        ld l,a
        ld h,road_ln_lo>>8
        ld c,(hl)
        set 7,l
        ld h,(hl)
        ld l,c                  ; hl -> its runs
        push hl
        push de                 ; (its head here)
        inc de
        inc de
        inc hl
        ld a,(hl)
        dec hl
        ld (road_lm_first),a    ; the first run's pen, also the last's
        ld (road_lm_prev),a
        xor a
        ld (road_lm_n),a
        ld b,a                  ; the run's first column
road_lm_run:
        ld c,(hl)               ; its end
        inc hl
        ld a,(hl)               ; its pen
        inc hl
        cp #10
        jr c,road_lm_plain
        push af                 ; a mark
        ld a,b
        ld (de),a
        inc de
        ld a,c
        sub b
        ld b,a                  ; its length
        pop af
        push af
        and #08                 ; (an edge's: #10)
        add a,a
        or b
        ld b,a
        ld a,(road_lm_prev)
        cp SAND
        jr nz,$+4
        set 5,b
        ld a,c
        or a
        ld a,(road_lm_first)    ; right of the last run: the first
        jr z,road_lm_right
        inc hl
        ld a,(hl)
        dec hl
road_lm_right:
        cp SAND
        jr nz,$+4
        set 6,b
        ld a,b
        ld (de),a
        inc de
        ld a,(road_lm_n)
        add a,8
        ld (road_lm_n),a
        pop af
road_lm_plain:
        ld (road_lm_prev),a
        ld b,c
        inc c
        dec c
        jr nz,road_lm_run
        xor a                   ; (no more)
        ld (de),a
        inc de
        ld (de),a
        inc de
        ld (road_lm_end),de
        pop de
        pop hl
        ld a,(road_lm_first)    ; x1 and k: sand to run 0's end, then run
        ld c,0                  ; 1's road; else none, run 0's
        cp SAND
        jr nz,road_lm_k
        ld c,(hl)
        inc hl
        inc hl
        inc hl
        ld a,(hl)
road_lm_k:
        and #07
        ld hl,road_lm_n
        or (hl)
        ld (de),a
        inc de
        ld a,c
        ld (de),a
        dec de                  ; de -> the list
        ret

road_sky_run:   db 0,SKY        ; one run, the whole line
road_sand_run:  db 0,SAND

; (here for room: the page's rest) sprites.asm's spr_all: a sprite whole,
; its 8 rows on lines b to b + 7 (all on the screen, under the HUD's, none
; in the car's window), from byte c (all 4 in), its image de (C6 paged)
spr_fast:
        ld a,(road_lines)           ; -> its first line's address (lines_a,
        add a,b                     ; lines_b: one page)
        add a,b
        ld l,a
        ld h,lines_a>>8
        ld a,c
        add a,(hl)
        inc l
        ld h,(hl)
        ld l,a                      ; (no line crosses a page)
        ld b,car_mask>>8
        ld xl,8
        bit 5,h                     ; (an odd line: +#2000)
        jr nz,spr_fast_odd
spr_fast_even:
        call spr_row4               ; (sprites.asm)
        dec xl
        ret z
        set 5,h                     ; the odd line under it
        dec l
        dec l
        dec l
spr_fast_odd:
        call spr_row4
        dec xl
        ret z
        res 5,h                     ; the even one under it: the next SCR_W
        ld a,l
        add a,SCR_W-3
        ld l,a
        jr nc,spr_fast_even
        inc h
        jr spr_fast_even

; (here for room: fdc.asm's, interrupts on) until the ID of the sector
; before e on the track passes (READ ID; the DATA format's 2:1 interleave:
; C1 C6 C2 C7 C3 C8 C4 C9 C5), then 5 interrupts (13-19 ms: e's ID ~23 ms
; after it); or right after sector e - 1 (b = 6: e's ID ~27 ms after its
; end): then the read asked for
disc_find:
        ei
        ld a,#4A
        call disc_out
        xor a
        call disc_out
        ld b,7                      ; ST0-ST2, C, H, R, N
disc_find_id:
        call disc_in
        dec b
        jr z,disc_find_got
        ld c,a                      ; (R: the one before N)
        jr disc_find_id
disc_find_got:
        ld a,e
        call disc_prev
        cp c
        jr nz,disc_find
        ld b,5
disc_ticks:
        ld a,(snd_div)              ; (changed by every interrupt)
        ld c,a
disc_ticks_wait:
        ld a,(snd_div)
        cp c
        jr z,disc_ticks_wait
        ld c,a
        djnz disc_ticks_wait
        di
        jp disc_command

; (disc_job.asm's, here for room) READ ID's result: the sector before the
; one to read? then 4 interrupts to wait
job_id_read:
        ld e,7
job_id_byte:
        call disc_in
        ld d,l                      ; (R: the one before N)
        ld l,a
        dec e
        jr nz,job_id_byte
        ld a,(job_sec)
        call disc_prev
        cp d
        jp nz,job_find
        ld a,4
        ld (job_n),a
        ld a,J_TICKS
        jp job_phase_out

; (here for room) hr.asm's: sprites.asm spr_ol_one's sprite at full
; resolution, its row all in (C6 paged; c free); on a sky line as ever
spr_ol_hr_row:
        res 7,d
        ld a,(road_sky_i)
        ld c,a
        ld a,(spr_ol_line+1)
        cp c
        jp c,spr_ol_row4
        call hr_row8
        jp spr_ol_next

; (here for room) road.asm's road_rl_masked: a masked line's (or a fork's)
; marks' colours changed (l = #80 + it): put off as road_rl_marks' (the
; phase shown moving on, such lines ~1.7 times as many), else in full
road_rl_mput:
        res 7,l
        ld h,road_ln_marks>>8
        ld a,(road_rl_par+1)
        and (hl)
        jp nz,road_rl_next
        jp road_rl_new

; (job_wait: disc_job_x.asm since the sets kept in RAM)

        align 256
road_pen_f:     ds 32           ; per pen: the byte with both pixels in it
road_wtouch     equ road_pen_f+#17 ; road_touch in the car's window (car_pair)
road_entries:   ds 256-32       ; the fill list

        align 256
road_fast:                      ; fill n bytes: from road_fast_end - 4n
        repeat FILL_MAX
        ld (hl),a
        ld (de),a
        inc l
        inc e
        rend
road_fast_end:
        assert (road_fast & #FF) == 0 && (road_fast_end & #FF) == 0   ; (64: all the page)
        pop af
        ret
road_piece_at:  dw 0

; --- state ------------------------------------------------------------------
road_shape:     db #FF          ; the shape in road_buf (#FF: none)
road_sky_i:     db 0            ; its first line's index (0-49)
road_count:     db 0            ; its lines (pairs)
road_rows:      db 0            ; its rows (8 lines)
road_fork:      db 0            ; #FF: a fork shape (two sets of lines)
road_rebuild:   db 0            ; #FF: take every row's mask
road_lit:       db 0            ; the classes lit
road_touch:     db 0,0          ; the line drawn changed in pixels lo to
                                ; hi - 1 (hi <= lo: none)
road_y:         db 0            ; the next line to look at
road_exp_marks: db 0
road_masks_i:   db 0
road_lo:        db 0
road_mb:        db 0
road_neg:       db 0
road_m:         db 0
road_main:      dw 0
road_other:     dw 0
road_p1_src:    dw 0
road_p2_end:    dw 0            ; -> the fill list's last address
road_lm_first:  db 0
road_lm_prev:   db 0
road_lm_n:      db 0
road_pieces:    ds 3*6+2        ; runs, first and last column, 0, end
road_sp:        dw 0
road_scr:       dw 0
; line c's runs at de (C4 paged), its marks all unlit (not a fork's): de ->
; the same as 3 runs, sand | road k | sand (tools/road/build.py three_runs:
; every line of the shapes below $13 is so, its marks of class k on road k)
road_unlit:
        ld a,(road_fork)
        or a
        ret nz
        ld a,(de)
        ld (road_u3),a          ; sand to x1 ..
        neg
        ld (road_u3+2),a        ; .. road k to 256 - x1 ..
        inc de
        inc de
        inc de
        ld a,(de)
        and #07                 ; (run 1's pen, or its mark's class)
        ld (road_u3+3),a
        ld de,road_u3           ; .. sand to 256
        ret
road_u3:        db 0,SAND,0,0,0,SAND

; (here for room) hr.asm's: spr_ol_one's sprite at full resolution, its
; row in spr_on_line's bytes only (hr_clip; c its first byte); on a sky
; line as ever
spr_ol_hr_clip:
        res 7,d
        ld a,(road_sky_i)
        ld b,a
        ld a,(spr_ol_line+1)
        cp b
        jp c,spr_ol_clip_go
        ld a,(spr_ol_lo+1)
        ld (hr_clip_lo+1),a
        ld a,(spr_ol_hi+1)
        ld (hr_clip_hi+1),a
        ld hl,(spr_ol_scr+1)
        call hr_clip
        jp spr_ol_next


        align 128
road_ln_klit:   ds 128          ; per line: the lit marks drawn with
road_key        equ road_ln_klit+#40 ; per line: its row's mask key (road_keys)
        assert (road_key&#FF) == #C0 && (road_key&#FF)+LINES+3 <= 256   ; (road_rl_key: c | #C0)

; per line (0-99): page-aligned, two tables a page
        align 256
road_ln_hs:     ds LINES        ; the scroll drawn with
; (here for room: each table's rest past its LINES, unused) sprites.asm's
; every sprite, last first, whole (C6 paged): its 8 rows (spr_rw)
spr_all:
        ld a,(spr_n)
        or a
        ret z
        ld b,a
        add a,a
        add a,a
        ld l,a
        ld h,0
        ld de,spr_new-4
        add hl,de
spr_all_one:
        push bc
        push hl
        ld b,(hl)                   ; its top pair, first byte, image
        inc hl
        ld c,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld a,(hl)
        add a,SPR_IMAGE>>8
        ld d,a
        jp m,spr_all_hr             ; (at full resolution: hr.asm)
        call spr_try_fast           ; (whole, or row by row: spr_slow)
spr_all_on:
        pop hl
        ld de,-4
        add hl,de
        pop bc
        djnz spr_all_one
        ret
; its 8 rows one by one (spr_rw)
spr_slow:
        ld a,b
        ld b,8
spr_all_row:
        cp LINES
        jr nc,spr_all_off
        push af
        push bc
        push de
        call spr_rw
        pop de
        pop bc
        pop af
spr_all_off:
        inc a
        inc e
        inc e
        inc e
        inc e
        djnz spr_all_row
        ret
; (disc_job_x.asm's, here for room) flow.asm screen_open's: the race's song
; not asked after a horizon given up (disc_chunks); a sprite job's parts
; all in first
gfx_flush:
        push af
        ld a,#FF
        ld (song_want),a
        pop af
        call gfx_call
        dw s_flush
        assert $ <= road_ln_hs+128
        ds road_ln_hs+128-$
road_ln_klit_b: ds LINES        ; (screen B's road_ln_klit)
        assert (road_ln_klit_b&#FF) == (road_ln_klit&#FF)  ; (road_frame: its page alone)
; spr_all's: the sprite at line b, byte c (signed), image de: whole by
; spr_fast if it can be, else row by row (spr_slow)
spr_try_fast:
        ld a,c                      ; all 4 bytes in
        cp SCR_W-3
        jr nc,spr_try_no
        ld a,b                      ; its 8 lines on the screen, under the
        sub HUD_PAIRS               ; HUD's
        cp LINES-HUD_PAIRS-7
        jr nc,spr_try_no
        ld a,b                      ; above the car's, or not in its window
        cp CAR_P0-7
        jr c,spr_try_yes
        ld a,c
        cp CAR_BYTE+CAR_W
        jr nc,spr_try_yes
        add a,4
        cp CAR_BYTE+1
        jr c,spr_try_yes
spr_try_no:
spr_try_jslow   equ $+1             ; (hr.asm spr_all_hr's: hr_slow)
        jp spr_slow
spr_try_yes:
spr_try_jfast   equ $+1             ; (and hr_fast)
        jp spr_fast

spr_car_unpack:                     ; (spr_car_img's)
        call gfx_call
        dw gfx_car_img

; (here for room) road_draw_road's and road_span's line not masked: de ->
; its runs, c: the pixels drawn from column road_lo (one piece, unless it
; wraps past 255)
road_draw_unm:
        ld a,(road_lo)
        ld b,a
        ld a,c
        dec a
        add a,b
        jp nc,road_draw_one     ; (b + c - 1 <= 255: one piece)
        ld (road_main),de       ; (else as before; road_other: masked only)
        jp road_draw_pieces
; (disc_job_x.asm's, here for room)
; flow.asm flow_title's (the demo, demo_start: its song $8E + its stage mod 3):
; that song into the slot now, in the black (not after its first picture)
demo_song:
        ld a,(v_demo_stage)
demo_song_mod:
        sub 3
        jr nc,demo_song_mod
        add a,3
        ld (snd_want),a
        ld a,1
        ld (snd_reset),a            ; (quiet from the next tick: demo_start's sound_reset)
        jp sound_load
        assert $ <= road_ln_klit_b+128
        ds road_ln_klit_b+128-$
road_ln_lo:     ds LINES        ; -> its runs
; (here for room) core.asm's
; the logic's reads of bank 5 (C7, the logic's bank 5 as it is): a = the
; byte at the logic's address hl (its bank window, $8000-$BFFF)
peek5:
        push bc
        ld bc,#7F00|BANK5_CFG
        ld (ram_cfg),bc            ; (for the interrupt: core.asm snd_irq)
        out (c),c
        res 7,h
        set 6,h
        ld a,(hl)
        res 6,h
        set 7,h
        ld c,#C0
        ld (ram_cfg),bc
        out (c),c
        pop bc
        ret

; car.asm's: the car's frame (rs_car_frame) a rear view (1-9)? a = its
; index, car_t its top line; else (0, the crash's and the goal's big
; frames: the sprites show them, spr_lim) none, car_t 0
car_pick:
        ld a,(rs_car_top)
        ld (car_t),a
        ld a,(rs_car_frame)
        dec a
        cp CAR_FRAMES
        ret c
        xor a
        ld (car_t),a
        ret

; (disc_job_hi.asm's, here for room)
; a = a bank: hl -> the 2 bytes what X's read there leaves (C6: the song
; in the sound's slot, snd_want and snd_loaded alike: core.asm sound_load
; none meanwhile, nor the song before after it; C4: the stage's lists
; there)
rec_flag:
        ld hl,snd_want
        cp GFX_CFG
        ret z
        ld hl,ahead_st
        ret
        assert $ <= road_ln_lo+128
        ds road_ln_lo+128-$
road_ln_hi:     ds LINES
; (here for room) core.asm's
crtc_setup:                         ; R0-R13: the 50 Hz screen, 32 words
        db 63,SCR_W/2,42,#0E,38,0,25,30,0,7,0,0,CRTC_B,0 ; wide, centred
                                    ; (R3 #0E: VSYNC 16 lines on every CRTC,
                                    ; 1 and 2 ignore its high nibble: the
                                    ; interrupt's VSYNC test sees it longer)
inks_n0:                            ; pens 0-15, border: all black at first
        ds 17,#54
scr_a:          db CRTC_A           ; R12, line addresses, inks, road save
        dw lines_a,inks_a,road_save_a
        dw 0                        ; the record shown
        db #FF,0                    ; the car shown: frame, top line
        db 0                        ; the HUD shown (its cells' version)
        dw hud_shown_a              ; -> its cells
        dw spr_old_a                ; -> its sprites
        db #FF                      ; their image's version
        db 0                        ; its visits, odd or even (frame)
scr_b:          db CRTC_B
        dw lines_b,inks_b,road_save_b
        dw 0
        db #FF,0
        db 0
        dw hud_shown_b
        dw spr_old_b
        db #FF
        db 0
road_half:      db 1                ; road_frame's marks put off (road_rl_par), the HUD's latch on (n1_test.py's: off)
road_par:       db 0                ; the hidden screen's visit, odd or even
        assert $ <= road_ln_hi+128
        ds road_ln_hi+128-$
road_ln_alo:    ds LINES        ; -> the fork's other line's runs
; (here for room) flow.asm's: the music select's choice (b): a press of
; left or right steps it, and it stays (the race takes it as the button is
; pressed)
music_dial:
        ld a,(v_pad_new)                ; (the presses new this frame)
        ld hl,v_music_choice
        ld b,(hl)
        bit 2,a
        jr z,music_dial_r
        ld a,b
        or a
        ret z
        dec b
        ret
music_dial_r:
        bit 3,a
        ret z
        ld a,b
        cp 2
        ret nc
        inc b
        ret
; (the reader's, disc_job.asm, here for room) stage.asm stage_lists's (a
; the stage, d, e, bc its block's): its lists from C4 if read ahead at its
; checkpoint (lists_ahead: LISTS_C4 its own, gfx.py), else from the disc,
; to the stage area
lists_in:
        ld hl,ahead_st
        cp (hl)
        ld hl,stage_area
        jp nz,disc_read
lists_from4:                        ; (tools/native/disc_test.py: L)
        ex de,hl
        ld hl,LISTS_C4
        ld a,ROAD_CFG
        jp stage_load               ; (C4 to base 1, through SECTOR_BUF)
lists_ask:                          ; (a: what its end leaves; held first:
        call disc_hold              ; rec_new is the interrupt's too,
        ld (rec_new+1),a            ; job_h_end)
        ld a,ROAD_CFG
        ld (rec_new),a
        ld hl,LISTS_C4
        call rec_b_ask
        jp disc_free
; (disc_job_hi.asm job_done_x's, here for room) the race's song in: the head
; to the sets' tracks (the seek, J_SEEK; job_lane 3 till its end:
; job_find), for their reads after
job_park:
        ld a,3
        ld (job_lane),a
        ld a,PARK_TRK
        ld (job_trk),a
        ld d,a
        jp job_seek_go
        assert $ <= road_ln_alo+128
        ds road_ln_alo+128-$
road_ln_ahi:    ds LINES
; spr_lim's: the car's frame this picture shows (rs_car_frame) in the
; sprite image (a big one's tiles: gfx.asm gfx_car_img), not the logic's
; newer one (its sprites a step later), C4 paged again
spr_car_img:
        ld a,(rs_car_frame)
        ld hl,img_car
        cp (hl)
        ret z
        ld (hl),a
        call spr_car_unpack
        ld bc,#7F00|ROAD_CFG
        ld (ram_cfg),bc
        out (c),c
        ret
img_car:        db 0                ; the frame whose tiles the image holds

; (here for room) hr.asm's: as spr_fast, a sprite at full resolution whole
; (spr_try_fast's, from spr_all_hr): its rows by hr_row8
hr_fast:
        ld a,(road_lines)
        add a,b
        add a,b
        ld l,a
        ld h,lines_a>>8
        ld a,c
        add a,(hl)
        inc l
        ld h,(hl)
        ld l,a
        ld b,car_mask>>8
        ld xl,8
        bit 5,h
        jr nz,hr_fast_odd
hr_fast_even:
        call hr_row8
        dec xl
        ret z
        set 5,h
        dec l
        dec l
        dec l
hr_fast_odd:
        call hr_row8
        dec xl
        ret z
        res 5,h
        ld a,l
        add a,SCR_W-3
        ld l,a
        jr nc,hr_fast_even
        inc h
        jr hr_fast_even
        assert $ <= road_ln_ahi+128
        ds road_ln_ahi+128-$
road_ln_marks:  ds LINES        ; the classes whose marks it has
; (here for room: the table's rest; fdc.asm's)
; the read asked for (interrupts off, bc = FDC_MSR): its first byte (read
; here, at once), ~25 ms at most; else too late (its ID went by): the read left to end (an
; overrun), interrupts on, and the sector looked for again
disc_first:
        push de
        ld de,#0820
disc_first_wait:
        in a,(c)
        jp m,disc_first_got
        dec de
        ld a,d
        or e
        jr nz,disc_first_wait
        pop de
        pop af                      ; (not back)
        ei
disc_late:
        in a,(c)
        add a,a
        jr nc,disc_late
        and #40                     ; (EXM, shifted)
        jr nz,disc_late
        push de
        call disc_result
        pop de
        jp disc_find
disc_first_got:                     ; (its byte now: 32 us after it comes
        and #20                     ; the next one has)
        jr z,disc_first_none
        inc c
        in a,(c)
        ld (hl),a
        dec c
        inc hl
disc_first_none:
        pop de
        ret

; disc_ei: the interrupts on (the caller's)?  None just read: a new read
disc_mode:
        ld a,#FF
        ld (disc_last),a
        ld a,i                      ; (P/V: IFF2; an interrupt taken in it
        jp pe,disc_mode_on          ; clears it, the NMOS Z80's: again)
        ld a,i
disc_mode_on:
        ld a,0
        jp po,disc_mode_off
        dec a
disc_mode_off:
        ld (disc_ei),a
        ret
        assert $ <= road_ln_marks+128
        ds road_ln_marks+128-$
road_ln_kmask:  ds LINES        ; the mask drawn with (b | #80 from the left)
; (here for room: the table's rest; fdc.asm's)
disc_recalibrate:
        ld a,#FF
        ld (disc_last),a
        ld a,7
        call disc_out
        xor a
        call disc_out
        call disc_wait
        xor a
        ld (disc_track),a
        ret

; to track d
disc_seek:
        ld a,#FF
        ld (disc_last),a
        ld a,#0F
        call disc_out
        xor a
        call disc_out
        ld a,d
        call disc_out
        call disc_wait
        ld a,d
        ld (disc_track),a
        ret

; until the seek or recalibration has ended (sense interrupt status)
disc_wait:
        ld a,8
        call disc_out
        call disc_in                ; ST0
        cp #80
        jr z,disc_wait              ; (nothing to report yet)
        push af
        call disc_in                ; PCN
        pop af
        bit 5,a                     ; seek end
        jr z,disc_wait
        ret
        assert $ <= road_ln_kmask+128
        ds road_ln_kmask+128-$
road_ln_desc:   ds 2*LINES      ; per line: -> its line in the road data (0: none)
        assert (road_ln_desc & #FF) == 0

