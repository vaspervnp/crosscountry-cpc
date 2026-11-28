; The HUD's drawing (src/native/hud.asm), in bank C5 by its glyphs: its
; cells drawn at HUD_C5 (between the car's frames and the glyphs), their
; values at HUD_C5B (after the glyphs); assembled at HUD_PHYS and
; HUD_PHYS2, gaps of screen A's (tools/native/split.py, banks.py).  C5
; paged by its caller (sprites.asm hud_text): base 0 had no room.  The
; car's car_prep (car.asm's) at CAR_C5, C5's end, likewise.

HUD_C5          equ #5680
HUD_PHYS        equ #A800
HUD_C5B         equ #5B40
HUD_PHYS2       equ #AA00

        org HUD_C5,HUD_PHYS
hud_c5_start:

; a glyph's row (4 bytes at de, in one page: glyphs 32-aligned) on a
; scanline (hl) and the one after it, by turns
macro HUD_ROW
        repeat 2
        ld a,(de)
        ld (hl),a
        set 3,h                         ; (the scanline after it too)
        ld (hl),a
        inc e
        inc l
        ld a,(de)
        ld (hl),a
        res 3,h
        ld (hl),a
        inc e
        inc l
        rend
mend

; after the road (C5 paged: hud_text), ix -> the hidden screen (ix+11: the
; cells' version it shows, 0: none; ix+12/13: -> its cells shown): the HUD
; up to date
hud_frame:
        ld a,(rs_hud)
        or a
        ret z
hud_frame_on:
        call hud_values
        ld l,(ix+12)
        ld h,(ix+13)
        push hl
        ld hl,hud_thi                   ; any of its lines drawn under?
        xor a
        repeat HUD_PAIRS
        or (hl)
        inc l
        rend
        ld (hud_rall),a
        pop hl
        ld a,(ix+11)                    ; coming: every cell
        or a
        jr nz,hud_frame_shown
        push hl
        ld b,HUD_N
hud_frame_all:
        ld (hl),HUD_NONE
        inc hl
        djnz hud_frame_all
        pop hl
        xor a
hud_frame_shown:
        ld c,a
        ld a,(hud_ver)
        ld (ix+11),a
        cp c
        jr nz,hud_frame_cells
        ld a,(hud_rall)                 ; (the cells it shows: none changed,
        or a                            ; none drawn under)
        ret z
hud_frame_cells:                        ; hl -> the cells shown
        ld de,hud_cells
        ld c,0                          ; c = the row's first pair
hud_frame_row:
        ld b,0                          ; b = the cell's column
        ld a,(hud_rall)
        or a
        jr z,hud_frame_rany
        push hl                         ; (any of its pairs drawn under?)
        ld hl,hud_thi
        ld a,l
        add a,c
        ld l,a
        ld a,(hl)
        inc l
        or (hl)
        inc l
        or (hl)
        inc l
        or (hl)
        pop hl
hud_frame_rany:
        ld (hud_rany),a
        or a
        jr nz,hud_frame_cell
hud_frame_fast:                         ; (none: only the cells that changed;
        ld a,(de)                       ; HUD_NONE's are so in both)
        cp (hl)
        jr nz,hud_frame_cell
        inc hl
        inc de
        inc b
        ld a,b
        cp HUD_COLS
        jr c,hud_frame_fast
        jr hud_frame_rowend
hud_frame_cell:
        ld a,(de)
        cp HUD_NONE
        jr z,hud_frame_next
        cp (hl)
        jr z,hud_frame_same
        ld (hl),a
        jr hud_frame_new
hud_frame_same:
        ld a,(hud_rany)                 ; the same glyph: on the lines the
        or a                            ; road drew under it
        jr z,hud_frame_next
        ld a,(hl)
        push hl
        push de
        push bc
        call hud_touched
        jr hud_frame_done
hud_frame_new:
        push hl
        push de
        push bc
hud_frame_whole:
        call hud_cell
hud_frame_done:
        pop bc
        pop de
        pop hl
hud_frame_next:
        inc hl
        inc de
        inc b
        ld a,b
        cp HUD_COLS
        jr nc,hud_frame_rowend
        ld a,(hud_rany)
        or a
        jr z,hud_frame_fast
        jr hud_frame_cell
hud_frame_rowend:
        ld a,c
        add a,4
        ld c,a
        cp HUD_PAIRS
        jr c,hud_frame_row
        ld a,(hud_rall)
        or a
        ret z
        ; fall through

; none of the HUD's lines drawn under it
hud_untouch:
        ld hl,hud_tlo
        ld b,HUD_PAIRS
hud_untouch_line:
        ld (hl),255
        inc hl
        djnz hud_untouch_line
        ld b,HUD_PAIRS
hud_untouch_hi:
        ld (hl),0
        inc hl
        djnz hud_untouch_hi
        ret

; glyph a in column b of the row from pair c: on its pairs where the road
; was drawn under its pixels (8 b to 8 b + 7)
hud_touched:
        ld e,4
hud_touched_pair:
        push af
        push de
        push bc
        ld hl,hud_tlo
        ld e,c
        ld d,0
        add hl,de
        ld e,a
        ld a,b
        add a,a
        add a,a
        add a,a
        ld d,a                          ; (its first pixel)
        add a,8
        cp (hl)                         ; lo < its end
        jr c,hud_touched_no
        jr z,hud_touched_no
        ld a,l
        add a,HUD_PAIRS
        ld l,a                          ; (hud_thi: in hud_tlo's page)
        ld a,d
        cp (hl)                         ; hi > its first
        ld a,e
        call c,hud_put
hud_touched_no:
        pop bc
        pop de
        pop af
        inc c
        dec e
        jr nz,hud_touched_pair
        ret

; glyph a in column b of the row from pair c: whole
hud_cell:
        ld e,4
        jr hud_gpairs

; glyph a in column b, its two rows on pair c (C5 paged)
hud_put:
        ld e,1
hud_gpairs:                             ; (e pairs from c; not hud_pairs:
        push de                         ; HUD_PAIRS)
        ld l,a                          ; its rows there: 8 bytes a pair
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,c
        and 3
        add a,a
        add a,l
        ld l,a
        add hl,hl
        add hl,hl
        ld de,HUD_GLYPHS
        add hl,de
        push hl
        ld a,(road_lines)               ; -> the cell on the screen
        add a,c                         ; (lines_a, lines_b: one page)
        add a,c
        ld l,a
        ld h,lines_a>>8
        ld a,(hl)
        inc l
        ld h,(hl)
        ld l,a
        ld a,b
        add a,a
        add a,a
        add a,l
        ld l,a                          ; (the HUD's lines: in one 256)
        assert (HUD_PAIRS/2-1)*SCR_W+HUD_COLS*4 <= 256
        pop de
        pop bc                          ; (c: e, the pairs)
        ld b,c
hud_gpair:                              ; its first row on scanline 0, its
        HUD_ROW                         ; second on 2
        ld a,l
        sub 4
        ld l,a
        set 4,h
        HUD_ROW
        ld a,l
        sub 4
        ld l,a
        res 4,h
        ld a,h                          ; the next pair: +#2000 after an
        xor #20                         ; even one, -#2000 +SCR_W after an
                                        ; odd one (core.asm lines_a)
        ld h,a
        and #20
        jr nz,hud_gpair_odd
        ld a,l
        add a,SCR_W
        ld l,a
hud_gpair_odd:
        djnz hud_gpair
        ret

hud_c5_end:
        assert hud_c5_end <= HUD_GLYPHS

        org HUD_C5B,HUD_PHYS2
hud_c5b_start:
; the cells from the render state (as hw_hud); the speed's and
; the score's once in HUD_EVERY pictures (road_half on: n1_test.py's, every
; time), both screens the same values (each draws them at its next visit)
HUD_EVERY       equ 6
hud_values:
        ld a,(rs_gear)                  ; the gear in use lit
        or a
        ld de,21<<8|23                  ; (L, H lit: high)
        jr nz,hud_values_high
        ld de,22<<8|24
hud_values_high:
        ld b,HUD_GEAR_L
        ld a,d
        call hud_set
        ld b,HUD_GEAR_H
        ld a,e
        call hud_set
        ld hl,rs_time                   ; the time: 2 BCD digits
        ld bc,HUD_TIME<<8
        ld a,(hl)
        rrca
        rrca
        rrca
        rrca
        call hud_digit
        ld a,(hl)
        inc c
        call hud_digit
        ld a,(road_half)                ; the speed and the score: now?
        or a
        jr z,hud_values_now
        ld hl,hud_tick
        dec (hl)
        ret nz
        ld (hl),HUD_EVERY
hud_values_now:
        ld hl,(rs_speed)                ; the speed: 3 digits
        ld bc,HUD_SPEED<<8
        ld de,100
        call hud_div
        ld de,10
        call hud_div
        ld a,l
        inc c                           ; (the last one always)
        call hud_digit
        ld hl,rs_score                  ; the score: 8 BCD digits, the first
        ld c,(hl)                       ; not shown (no room; if not 0, no
        ld a,c                          ; blanks after it)
        and #F0
        ld c,a
        ld b,HUD_SCORE
        ld a,(hl)
        call hud_digit
        ld e,3
hud_values_byte:
        inc hl
        ld a,(hl)
        rrca
        rrca
        rrca
        rrca
        call hud_digit
        ld a,(hl)
        call hud_digit
        dec e
        jr nz,hud_values_byte
        ret

; hl / de: the quotient as a digit of cell b (then b + 1), hl = the rest
hud_div:
        ld a,-1
        or a
hud_div_sub:
        inc a
        sbc hl,de
        jr nc,hud_div_sub
        add hl,de
        ; fall through

; a's low 4 bits: a digit, to cell b, then b + 1 (c = 0: still blanks)
hud_digit:
        and #0F
        jr nz,hud_digit_on
        or c                            ; (a = 0)
        ld a,HUD_BLANK
        jr z,hud_set
        xor a
        jr hud_set
hud_digit_on:
        ld c,1
        ; fall through

; glyph a to cell b, then b + 1
hud_set:
        push hl
        ld l,b
        ld h,0
        push de
        ld de,hud_cells
        add hl,de
        pop de
        cp (hl)
        jr z,hud_set_same
        ld (hl),a
        ld hl,hud_ver                   ; (a cell changed: a new version)
        inc (hl)
        jr nz,hud_set_same
        inc (hl)                        ; (never 0: none shown)
hud_set_same:
        inc b
        pop hl
        ret

hud_tick:       db 1                ; pictures to the speed's, the score's next
hud_ver:        db 1                ; the cells' version (hud_set)
hud_rall:       db 0                ; hud_frame: any HUD line drawn under

hud_c5b_end:
        assert hud_c5b_end <= #5C00

; car.asm's (frame_draw's, C5 paged, before the road; here for room: C5's
; end, banks.py): where the car to draw (car_pick) is
; not the one the hidden screen shows (ix+9, ix+10; ix kept), per car line
; in car_touch (all 0 before: car_frame) 8, the road under it to draw
; again (car_frame; road_paint.asm rp_paint_car draws its window's form),
; or with the same top, its frame changed, 4 where the new car hides all
; of the old (car_cover: its rows alone)
CAR_C5          equ #7E40
CAR_C5_PHYS     equ #B100           ; (in the image: a gap of screen A's)

        org CAR_C5,CAR_C5_PHYS
car_c5_start:
car_prep:
        call wheel_prep             ; (car_pick's: a its frame, car_t its top,
                                    ; 0: none; its wheels: wheels.asm)
        ld c,a
        ld a,(car_t)
        cp (ix+10)
        jr nz,car_prep_all          ; (another top, or none: all of it)
        or a
        ret z                       ; (none, none)
        ld a,(ix+9)
        cp c
        ret z                       ; (the same: only where the road changed)
        ld e,a                      ; the old's rows the new leaves pixels
        add a,a                     ; of (car_cover: 4 bytes, old * 9 + new)
        add a,a
        add a,a
        add a,e
        add a,c
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        ld de,car_cover
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a                      ; (hlde: rows 31-0)
        ld a,(car_t)                ; row 0 on the car's first line's first
        sub 2*CAR_P0+FIRST_LINE     ; logic line: the rows down by top - it
        jr z,car_prep_lines
        ld b,a
        jr c,car_prep_up
car_prep_down:
        sla e
        rl d
        adc hl,hl
        djnz car_prep_down
        jr car_prep_lines
car_prep_up:                        ; (the first rows above the car's lines)
        neg
        ld b,a
car_prep_up_1:
        srl h
        rr l
        rr d
        rr e
        djnz car_prep_up_1
car_prep_lines:                     ; per line its two rows: 8 if either
        ld b,l                      ; shows the road (or a sprite), else 4
        ld c,h
        ld hl,car_touch
        ld a,e
        call car_prep_4
        ld a,d
        call car_prep_4
        ld a,b
        call car_prep_4
        ld a,c
car_prep_4:                         ; (4 lines' rows: a's bits)
        push bc
        ld b,4
car_prep_line:
        ld (hl),4
        rrca
        jr nc,$+4
        ld (hl),8
        rrca
        jr nc,$+4
        ld (hl),8
        inc l
        djnz car_prep_line
        pop bc
        ret
car_prep_all:
        ld hl,car_touch
        ld b,CAR_LINES
car_prep_road:
        ld (hl),8
        inc l
        djnz car_prep_road
        ret
        include "car_cover.asm"     ; (build/cpc: tools/road/car.py)
car_c5_end:
        assert car_c5_end <= #8000
        assert CAR_LINES == 16      ; (car_prep_lines: 4 bytes of rows)
