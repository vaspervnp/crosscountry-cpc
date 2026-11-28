; The player's car: drawn over the road from the render state
; (rs_car_frame, rs_car_top).  Its rear views (frames 1-9; the others, the
; crash's and the goal's, are sprites: car_pick) are in bank C5
; (tools/road/car.py: 32 rows of 20 bytes), always in the centre, CPC
; bytes 22-41 (the logic's camera follows the player).  A screen
; remembers the car it shows; where
; the road under it changed (car_touch, from the road's pass), the car's
; rows are drawn again over it, masked (such a row as it is:
; car_row_opaque): the road's bytes left there are as they are now.  Where
; the car changed (car_prep, in C5) and the new one doesn't hide all of
; the old there, or a sprite was drawn there (a sprite's row as ever is
; drawn from scanline 0 on all four, ROAD_PUT2: the car's pixels there
; brought down), the road under it is drawn again first (road_window; not
; under two rows with no see-through byte) with the sprites there, unless
; the road drew all of the window again.  The rear wheels' tread over it
; (wheels.asm: its phase the road's bands'), on the lines drawn again or,
; its phase changed, all of it.

CAR_P0          equ 34              ; the first line (pair) the car can reach
CAR_LINES       equ LINES-CAR_P0
CAR_ROWS        equ 32
CAR_FRAMES      equ 9               ; 1-9
CAR_DATA        equ #4000           ; in bank C5
CAR_CFG         equ #C5

; after the road (C4 paged), ix -> the hidden screen: the car up to date
car_frame:
        call car_pick               ; (road_draw.asm: a rear view, or none)
        ld (car_f),a
        ld e,a
        add a,a                     ; its opaque rows (car_row's fast ones:
        add a,car_opq&#FF           ; core.asm car_row_opaque)
        ld l,a
        ld h,car_opq>>8             ; (in one page)
        ld a,(hl)
        ld (car_row_olo+1),a
        inc l
        ld a,(hl)
        ld (car_row_on+1),a
        ld l,e                      ; its bytes: CAR_DATA + 640 f
        ld h,0
        ld d,h
        add hl,hl
        add hl,hl
        add hl,de                   ; * 5
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl                   ; * 128
        ld de,CAR_DATA
        add hl,de
        ld (car_src),hl
        ld a,(ix+10)                ; the car the screen shows (ix: the road
        ld (car_old),a              ; wipes it)
        push ix
        ld hl,car_touch             ; (car_prep's and the passes')
        ld bc,CAR_LINES<<8|CAR_P0
car_frame_line:
        ld a,(hl)
        or a
        jr z,car_frame_next
        ld a,(car_old)              ; the old car or the new on it?
        call car_covers             ; (a, e only)
        jr c,car_frame_redo
        ld a,(car_t)
        call car_covers
        jr nc,car_frame_seen
car_frame_redo:
        ld a,(hl)                   ; the road under it again: 8 or 16
        and #1A                     ; without 2 (car_fresh not 0); else its
        bit 1,a                     ; rows alone
        jr z,$+3
        xor a
        ld (car_fresh),a
        push bc
        push de
        push hl
        call car_line
        pop hl
        pop de
        pop bc
car_frame_seen:
        ld (hl),0                   ; (car_touch all 0 after)
car_frame_next:
        inc l                       ; (in one page)
        inc c
        djnz car_frame_line
        pop ix
        ld bc,#7F00|CAR_CFG         ; (the car shown, then its wheels: C5,
        ld (ram_cfg),bc            ; wheels.asm wheel_frame)
        out (c),c
        jp wheel_frame

; does a car with top logic line a (0: none) cover line c? c if so
car_covers:
        or a
        ret z                       ; (nc)
        ld e,a
        ld a,c                      ; its rows on the line: y - top, + 1
        add a,a
        add a,FIRST_LINE+1
        sub e                       ; (y + 1 - top: 0-32 if so)
        cp CAR_ROWS+1
        ret

; line c's window again: the road (as drawn), then the car (C4 paged)
car_line:
        ld a,c
        ld (car_c),a
        ld a,(road_lines)           ; (lines_a, lines_b: one page)
        add a,c
        add a,c
        ld l,a
        ld h,lines_a>>8
        ld a,(hl)
        inc l
        ld h,(hl)
        add a,CAR_BYTE
        ld l,a                      ; (no line crosses a page)
        push hl
        ld a,(car_fresh)
        or a
        jr z,car_line_car
        ld a,(car_row_olo+1)        ; its two rows opaque (car_row's fast
        ld e,a                      ; ones: car_frame's): they hide the road
        ld a,(car_t)                ; and the sprites there, on all 4
        add a,e                     ; scanlines
        ld e,a
        ld a,(car_row_on+1)
        dec a
        ld b,a
        ld a,c                      ; (its first row - the first opaque one
        add a,a                     ; < their count - 1; car_t 0: never)
        add a,FIRST_LINE
        sub e
        cp b
        jr c,car_line_car
        ld a,(road_sky_i)
        ld b,a
        ld a,c
        cp b
        jr c,car_line_sky
        call road_window
        ld a,(car_c)                ; the sprites there
        ld c,a
        ld de,((CAR_BYTE+CAR_W)<<8)|CAR_BYTE
        call spr_on_car             ; (core.asm: the lists made first if stale)
        jr car_line_car
car_line_sky:                       ; (above the road: sky)
        ld b,CAR_W
car_line_zero:
        xor a
        ROAD_PUT2
        inc hl
        djnz car_line_zero
car_line_car:
        pop hl
        ld a,(car_t)
        or a
        ret z
        ld e,a
        ld a,(car_c)                ; its rows: y - top, y + 1 - top
        add a,a
        add a,FIRST_LINE
        sub e
        ld bc,#7F00|CAR_CFG
        ld (ram_cfg),bc            ; (for the interrupt: core.asm snd_irq)
        out (c),c
        push af
        push hl
        call car_row
        pop hl
        pop af
        set 4,h                     ; the second logic line: scanline 2
        inc a
        call car_row
        call wheel_line             ; (its wheels' tread: wheels.asm)
        ld bc,#7F00|ROAD_CFG
        ld (ram_cfg),bc            ; (for the interrupt: core.asm snd_irq)
        out (c),c
        ret

; car row a (outside 0-31: none) over the screen at hl, masked (C5 paged;
; its opaque rows, no pen 0 in them, as they are: car_row_opaque)
car_row:
        cp CAR_ROWS
        ret nc
        ld e,a
        ld d,0
        push hl
        ld h,d
        ld l,e
        add hl,hl
        add hl,hl
        add hl,de                   ; * 5
        add hl,hl
        add hl,hl                   ; * 20
        ld de,(car_src)
        add hl,de
        ex de,hl
        pop hl
car_row_olo:
        sub 0                       ; (car_frame: the frame's first opaque row,
car_row_on:
        cp 0                        ; their count)
        jp c,car_row_opaque
        ld b,car_mask>>8
        repeat CAR_W
        ld a,(de)
        inc de
        or a
        jr z,$+12                   ; none of it: the road as it is
        ld c,a
        ld a,(bc)                   ; the pixels it leaves
        and (hl)
        or c
        ld (hl),a
        set 3,h                     ; (the scanline after it too)
        ld (hl),a
        res 3,h
        inc l                       ; (no line crosses a page)
        rend
        ret

car_fresh:      db 0                ; car_line: not 0 if the road under it too
car_old:        db 0                ; the top line of the car shown
car_c:          db 0                ; the line car_line draws
car_f:          db 0                ; the frame (0-8) and top line to draw
car_t:          db 0
car_src:        dw 0                ; -> its bytes
car_touch:      ds CAR_LINES        ; per car line: 1 the road changed in
                                    ; the window, 2 the road drew all of it
                                    ; again, 4 the car changed there (the new
                                    ; hides the old: car_prep), 8 the car
                                    ; changed there (the road under it again
                                    ; unless 2), 16 a sprite drawn there
                                    ; (likewise: sprites.asm)
        assert (car_touch&#FF)+CAR_LINES <= 256     ; (road.asm road_frame_car, car_frame, car_prep)
