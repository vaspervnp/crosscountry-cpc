; The sprite output, our own: an object's sprites into the sprite table
; (v_sat: its y's, v_sat_x: its x's and tiles), by its picture's layout
; (bank 3's, in C6 at LAYOUTS), written to its spec, as sat_out, the name
; its callers use (the objects' handlers' jp sat_out, pl_sprites's call:
; base 1's code calling this label in base 0 directly).  In base 0
; (objects_core.asm): the layouts' bank is paged in over base 1 meanwhile,
; the object's fields, v_sprite_order and the table's ends read before.

; the object at IY (base 1): its picture (+1: 0, none), x (+2), y (+4;
; GAME OVER's, picture #9A, 27 lines lower: under the HUD); each row of the
; layout (its rows, its columns, a y and an x offset, then its tiles row by
; row) at y + the y offset + 16 x the row, its tiles in v_sprite_order's order (bit 7
; on: left to right, else right to left), column c's x x0 + 8c (x0: x + the x
; offset), the shown (by the columns: sl_lr's, sl_rl's) whose tile's bit 0
; is clear: the y at v_sat_y_next, the x and the tile at v_sat_x_next (each one on).
; IY kept.  The rows: the y's side in the shadow set (HL' the y's next, C'
; the row's y, B' the rows left, E' a row's skip where there is one), the
; tiles' in the main (HL the layout, DE the x's and tiles' next, C the shown
; left, B 0); each row's first x and its shown from the immediate of its
; loop's ld bc (lu_row's, lc_row's, rl_row's: B and C), stored once a sprite.
so_over:                            ; (GAME OVER: 27 lines lower)
        ld a,e
        add a,GAME_OVER_DOWN
        ld e,a
        jr so_order
sat_out:
        ld a,(iy+1)
        or a
        ret z
        ld l,a
        ld h,LAYOUTS/512
        add hl,hl                   ; HL: its layout's place (C6)
        ld de,(v_sat_x_next)        ; DE: the x's and tiles' next
        ld b,(iy+2)                 ; B: x
        exx
        ld hl,(v_sat_y_next)        ; HL': the y's next
        cp #9A
        ld e,(iy+4)                 ; E': y
        jr z,so_over
so_order:
        ld a,(v_sprite_order)
        or a                        ; (S: its order, kept to the jp p)
        ld bc,#7F00|LAYOUT_CFG      ; the layouts in (C6)
        ld (ram_cfg),bc             ; (for the interrupt: core.asm snd_irq)
        out (c),c
        exx
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a                      ; HL: the layout
        jp p,sl_rl

; left to right: with x under #80 and x0 #C0 up, the columns from the first
; whose x passes #FF (8 bits); else those to the last before it
sl_lr:  ld a,(hl)
        inc hl
        exx
        ld b,a                      ; B': the rows
        exx
        ld c,(hl)                   ; C: the columns
        inc hl
        ld a,(hl)
        inc hl
        exx
        add a,e
        ld c,a                      ; C': the first row's y (+ the y offset)
        exx
        ld a,b
        add a,(hl)                  ; x0 (+ the x offset)
        inc hl                      ; HL: the first row's tiles
        bit 7,b
        ld b,a                      ; B: x0
        jr nz,lu_test
        cp #C0
        jr nc,lc_left
lu_test:
        ld a,c
        dec a
        add a,a
        add a,a
        add a,a
        add a,b                     ; x0 + 8 x (the columns - 1)
        jr c,lc_right               ; (past #FF: those to it)
        ld (lu_row+1),bc            ; (all shown, from x0)
        ld a,b
        ld b,0
lu_tile:
        bit 0,(hl)
        jr nz,lu_skip
        exx
        ld (hl),c                   ; the y
        inc l
        exx
        ld (de),a                   ; the x
        inc e
        add a,8
        ldi                         ; the tile (BC one less: P/V on, more)
        jp pe,lu_tile
lu_end: exx
        djnz lu_more
sl_end: ld bc,#7FC0                 ; base 1 back (the shadow set's BC)
        ld (ram_cfg),bc
        out (c),c
        ld (v_sat_y_next),hl
        exx
        ld (v_sat_x_next),de
        ret
lu_more:
        ld a,c
        add a,#10
        ld c,a                      ; (the next row's y)
        exx
lu_row: ld bc,0                     ; (x0 and the shown: lu_test's)
        ld a,b
        ld b,0
        jp lu_tile
lu_skip:
        add a,8
        inc hl
        dec c
        jp nz,lu_tile
        jr lu_end

lc_left:                            ; (x0 #C0 up: x0 & 7 the first shown's x)
        cpl
        rrca
        rrca
        rrca
        and #1F
        inc a                       ; the columns not shown
        exx
        ld e,a                      ; E': a row's skip
        exx
        add a,l
        ld l,a                      ; (a layout's first row in a page: rehost.py's check)
        exx
        ld a,e
        exx
        sub c
        jr nc,sl_none
        neg
        ld c,a                      ; C: the shown
        ld a,b
        and 7
        ld b,a                      ; B: the first shown's x
        ld (lc_row+1),bc
        jr lc_row
lc_right:
        ld a,b
        cpl
        rrca
        rrca
        rrca
        and #1F
        inc a                       ; the columns to #FF: the shown
        ld (lc_row+1),a
        neg
        add a,c
        exx
        ld e,a                      ; E': a row's skip (those past)
        exx
        ld a,b
        ld (lc_row+2),a             ; (from x0)
        jr lc_row

lc_tile:
        bit 0,(hl)
        jr nz,lc_skip
        exx
        ld (hl),c                   ; the y
        inc l
        exx
        ld (de),a                   ; the x
        inc e
        add a,8
        ldi                         ; the tile
        jp pe,lc_tile
lc_end: exx
        djnz lc_more
        jp sl_end
lc_more:
        ld a,c
        add a,#10
        ld c,a                      ; (the next row's y)
        ld a,e
        exx
        add a,l
        ld l,a
        jr nc,lc_row
        inc h
lc_row: ld bc,0                     ; (the first shown's x and the shown)
        ld a,b
        ld b,0
        jp lc_tile
lc_skip:
        add a,8
        inc hl
        dec c
        jp nz,lc_tile
        jr lc_end

sl_none:                            ; (none shown: v_sat_y_next, v_sat_x_next as they were)
        ld bc,#7FC0                 ; base 1 back
        ld (ram_cfg),bc
        out (c),c
        ret

; right to left (xr: x0 + 8 x (the columns - 1), the last column's x): with
; x #80 up and xr under #40, the columns from the first (from the right)
; whose x goes under 0; else those to the last before it
sl_rl:  ld a,(hl)
        inc hl
        exx
        ld b,a                      ; B': the rows
        exx
        ld c,(hl)                   ; C: the columns
        inc hl
        ld a,(hl)
        inc hl
        exx
        add a,e
        ld c,a                      ; C': the first row's y (+ the y offset)
        exx
        ld a,b
        add a,(hl)                  ; x0 (+ the x offset)
        inc hl
        bit 7,b
        ld b,a                      ; B: x0
        ld a,c
        jr nz,rr_neg
        dec a
        add a,l
        ld l,a                      ; HL: the first row's last tile (in its page)
        ld a,c
        dec a
        add a,a
        add a,a
        add a,a
        add a,b                     ; xr (past #FF: those down to 0)
        jr c,rc_left
ru_all: ld b,a
        ld (rl_row+1),bc            ; (all shown, from xr)
        ld a,c
        add a,a
        exx
        ld e,a                      ; E': a row's skip (2 x the columns)
        exx
        ld a,b
        ld b,0
rl_tile:
        bit 0,(hl)
        jr nz,rl_skip
        exx
        ld (hl),c                   ; the y
        inc l
        exx
        ld (de),a                   ; the x
        inc e
        sub 8
        ldd                         ; the tile (DE back at the x, BC one less)
        inc de
        inc de
        jp pe,rl_tile
rl_end: exx
        djnz rl_more
        ld bc,#7FC0                 ; base 1 back (the shadow set's BC)
        ld (ram_cfg),bc
        out (c),c
        ld (v_sat_y_next),hl
        exx
        ld (v_sat_x_next),de
        ret
rl_more:
        ld a,c
        add a,#10
        ld c,a                      ; (the next row's y)
        ld a,e
        exx
        add a,l
        ld l,a
        jr nc,rl_row
        inc h
rl_row: ld bc,0                     ; (the first shown's x and the shown)
        ld a,b
        ld b,0
        jp rl_tile
rl_skip:
        sub 8
        dec hl
        dec c
        jp nz,rl_tile
        jr rl_end

rc_left:
        ld b,a                      ; B: xr
        rrca
        rrca
        rrca
        and #1F
        inc a                       ; the columns down to 0: the shown
        ld (rl_row+1),a
        add a,c
        exx
        ld e,a                      ; E': a row's skip (the columns + the shown)
        exx
        ld a,b
        ld (rl_row+2),a             ; (from xr)
        jr rl_row
rr_past:
        cp #40                      ; (past #FF: under #40 with 9 columns or
        jr nc,rc_left               ; fewer; else those down to 0)
        jr rc_right
rr_neg: dec a                       ; (x #80 up)
        add a,l
        ld l,a                      ; HL: the first row's last tile (in its page)
        ld a,c
        dec a
        add a,a
        add a,a
        add a,a
        add a,b                     ; xr
        jr c,rr_past
        cp #40
        jr nc,ru_all
rc_right:                           ; (xr under #40: xr | #F8 the first shown's x)
        ld b,a
        rrca
        rrca
        rrca
        and #1F
        inc a                       ; the columns not shown (from the right)
        sub c
        jp nc,sl_none
        neg
        ld (rl_row+1),a             ; (the shown)
        add a,c
        exx
        ld e,a                      ; E': a row's skip (the columns + the shown)
        exx
        sub c
        sub c
        add a,l
        ld l,a                      ; HL: the first row's first shown (in its page)
        ld a,b
        or #F8
        ld (rl_row+2),a
        jr rl_row
