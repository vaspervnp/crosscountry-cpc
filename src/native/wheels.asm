; The player car's rear wheels turning: their tread drawn over the car's
; rear views as sprites of their own (tools/road/wheels.py: per steer its
; tread's place, then a strip of rows, 4 bytes each, the tread's two bytes a
; side; the zone, WHEEL_ROWS rows from WHEEL_ZONE on a level frame, a row
; lower uphill and higher downhill: where the level one's is on the screen,
; the frames' tops a line apart).  The phase, w: the road's band phase as
; the picture shows it (road_dshow, 0-5: in the game its own, by v_band_phase,
; forward only, at most 2 a picture, still while the logic's is; n1_test.py's
; harness and the arches' test the render state's) x WHEEL_STEPS / 6, so
; that the tread goes as the road's bands do; the zone's row r at phase w
; the strip's r + w.  The strips' bytes have no pen 0 (the tyres' are
; opaque there, as the frames' are: car_cover's and car_opq's rows hold),
; and phase 0 is the frames' own.
;
; A screen keeps the phase it shows (wheel_sh).  wheel_prep, car_prep's
; first (frame_draw's, C5 paged, before the road): the zone this picture
; (wz_*'s immediates); if the phase isn't the screen's, the zone's bytes
; whole after the car (wheel_frame, at car_frame's end: the tread's bytes
; alone, 64), else only on the lines car_line draws again (wheel_line,
; after its rows: car_row draws the frame's own tread there).  No rear view
; (car_t 0: none, or a big frame), or the zone not whole on the car's
; lines: neither.  Here for room, in C5 (banks.py WHEEL_C5: after the car's
; big frames, gfx.py GFX_C5_END; before ARCH_T5), assembled at WHEEL_PHYS,
; a gap of screen A's (split.py).

WHEEL_C5        equ #67C4           ; (banks.py WHEEL_C5, gfx.py GFX_C5_END)
WHEEL_PHYS      equ #B300           ; (in the image: a gap of screen A's)

        org WHEEL_C5,WHEEL_PHYS
wheel_c5_start:
        include "wheels_data.asm"   ; (build/cpc: tools/road/wheels.py)
        assert WHEEL_STEP == 2      ; (a row's bytes on its two scanlines)

; car_prep's first (ix -> the hidden screen, kept): car_pick's (a its frame,
; car_t its top; kept), and the wheels this picture
wheel_prep:
        call car_pick
        push af
        ld c,a                      ; (its frame: 3 x steer + hill)
        ld a,(car_t)
        or a
        jr z,wp_none
        ld b,a
        ld a,c
        ld hl,wheel_strips-WHEEL_SSIZE
        ld de,WHEEL_SSIZE
wp_steer:                           ; its steer's
        add hl,de
        sub 3
        jr nc,wp_steer
        neg                         ; (3 - the hill)
        add a,b                     ; the zone's first row's logic line from
        sub FIRST_LINE+2*CAR_P0-WHEEL_ZONE+2   ; FIRST_LINE (top + ZONE +
        cp 2*(LINES-CAR_P0)-WHEEL_ROWS+1        ; 1 - hill - it), the zone
        jr nc,wp_none               ; whole on the car's lines
        add a,2*CAR_P0
        ld (wz_y0+1),a
        ld (wl_y0+1),a
        add a,WHEEL_ROWS
        ld (wl_ye+1),a
        ld de,wz_col+1              ; its tread's place (the left's first
        ldi                         ; byte, from the left's second to the
        ld e,wz_gap+1&#FF           ; right's, back to the first)
        ldi
        ld e,wz_back+1&#FF
        ldi
        ld a,(wz_col+1)
        ld (wz_col2+1),a
        ld a,(road_dshow)           ; the phase: x WHEEL_STEPS / 6
        if WHEEL_STEPS == 3
        srl a
        endif
        ld c,a
        add a,a
        add a,a
        ld e,a
        ld d,0
        add hl,de                   ; its strip at the phase
        ld (wz_src+1),hl
        ld hl,wheel_sh              ; the screen's phase
        ld a,ixl
        cp scr_a&#FF
        jr z,$+3
        inc hl
        ld a,c
        cp (hl)
        ld (hl),a
        ld de,#C900                 ; (the same: the lines drawn again;
        jr z,wp_set                 ; wheel_line on, wheel_frame off)
        ld de,#00C9                 ; (another: the zone whole)
        jr wp_set
wp_none:
        ld de,#C9C9                 ; (neither)
wp_set:
        ld a,e
        ld (wl_on),a
        ld a,d
        ld (wf_on),a
        pop af
        ret

; car_frame's end (C5 paged; ix -> the hidden screen, kept): its car shown,
; then the zone's bytes whole if the phase isn't the screen's
wheel_frame:
        ld a,(car_f)
        ld (ix+9),a
        ld a,(car_t)
        ld (ix+10),a
wf_on:  ret                         ; (nop: the zone whole)
        ld a,(wl_y0+1)
        ld b,a
        ld c,WHEEL_ROWS
        jr wz_run

; car_line's, after its two rows (C5 paged): the zone's rows on its line
; (car_c) at the phase, if the screen's
wheel_line:
wl_on:  ret                         ; (nop: on)
        ld a,(car_c)
        add a,a                     ; the line's first row
        ld c,a
wl_y0:  cp 0                        ; (the zone's first)
        jr nc,wl_from
        ld a,(wl_y0+1)
wl_from:
        ld b,a                      ; the first: the later
        ld a,c
        add a,2
wl_ye:  cp 0                        ; (the zone's end)
        jr c,wl_to
        ld a,(wl_ye+1)
wl_to:
        sub b                       ; to the sooner end
        ret z
        ret c
        ld c,a
; rows b (logic lines from FIRST_LINE) to b + c - 1 of the zone, at the phase:
; the strip read by pop (the interrupts off, as car_row_opaque's)
wz_run:
        ld a,b
wz_y0:  sub 0                       ; (the zone's first)
        add a,a
        add a,a
        ld e,a
        ld d,0
wz_src: ld hl,0                     ; its strip's row at the phase
        add hl,de
        push ix
        ld ixl,c                    ; (the rows)
        di
        ld (wz_sp+1),sp
        ld sp,hl
        ld a,b
        and #FE                     ; its line's address
        ld hl,road_lines            ; (lines_a, lines_b: one page)
        add a,(hl)
        ld e,a
        ld d,lines_a>>8             ; (de -> it)
        ld a,(de)
wz_col: add a,0                     ; (CAR_BYTE + the left's first byte)
        ld l,a
        inc e
        ld a,(de)
        dec e
        bit 0,b
        jr z,$+4
        or #10                      ; (the line's second logic line)
        ld h,a
wz_row:                             ; a row: the left's two bytes, the
        pop bc                      ; right's, each on its two scanlines
        ld (hl),c
        set 3,h
        ld (hl),c
        inc l
        ld (hl),b
        res 3,h
        ld (hl),b
        ld a,l
wz_gap: add a,0                     ; (the left's second to the right's)
        ld l,a
        pop bc
        ld (hl),c
        set 3,h
        ld (hl),c
        inc l
        ld (hl),b
        res 3,h
        ld (hl),b
        dec ixl
        jr z,wz_sp
        ld a,l
wz_back: sub 0                      ; (back to the left's first)
        ld l,a
        bit 4,h                     ; the next row: the line's second, or
        jr nz,wz_line               ; the next line's first
        set 4,h
        jr wz_row
wz_line:
        inc e
        inc e
        ld a,(de)
wz_col2: add a,0                    ; (wz_col's)
        ld l,a
        inc e
        ld a,(de)
        dec e
        ld h,a
        jr wz_row
wz_sp:  ld sp,0
        ei
        pop ix
        ret

wheel_sh:       db #FF,#FF          ; per screen (A, B) the phase it shows
wheel_c5_end:
        assert wheel_c5_end <= ARCH_T5
        assert WHEEL_PHYS+wheel_c5_end-wheel_c5_start <= #B780  ; (the tail at &B780)
        assert scr_a&#FF != scr_b&#FF
        assert (wz_col+1)>>8 == (wz_gap+1)>>8 && (wz_col+1)>>8 == (wz_back+1)>>8  ; (wheel_prep)
        assert (lines_a+2*LINES)>>8 == lines_a>>8 && (lines_b+2*LINES)>>8 == lines_a>>8
