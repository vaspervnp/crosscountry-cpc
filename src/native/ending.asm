; An ending's code, in its pack at END_CODE (tools/native/endings.py
; assembles it: the logic's variables, the module's MOD_* for the rest).  The
; ending (states $12-$13) is a static screen: its picture (tools/native/
; sunset.py's), then what changes as it goes, by its script (the car's
; cells), and the HUD's cells as the race's HUD has them, and the
; sprites (the SAT's, $C600) from our own image of the logic's sprite
; tiles (C6 SPR_IMAGE: gfx.asm keeps it as the logic's VRAM; every
; other row, 8 pixels in 4 bytes, the race's pens): at 5/8 (columns 0, 2,
; 3, 5, 6 of 8), each row on two lines, the pens through end_pens
; (endings.py's), over what they hide (saved at END_SAVE); a car frame's
; (img_ending's tiles $9A-$A9) not before the image has had one (end_car:
; its first load comes a frame after the SAT's).  Only what changes is
; drawn again, and then where the beam is not: so that no sprite shows
; half drawn or taken off (the screen is shown as it is drawn, with no
; other to draw on).
;
; The script (P_END): per event the timer ($C10E, counting down) it comes
; at, + 1, then its target and value: a cell (0-767) to draw with the word,
; or an address to write the word to (a sprite's image as its tile
; changes: screens.py's sprite list); 0 last.

        include "screen_pack.asm"
SPR_IMAGE       equ #5000               ; (src/native/sprites.asm's)
SPR_CFG         equ #C6

        org END_CODE
        jp end_start
; at each step: the sprites now made off the screen (end_list), the HUD's
; words, the cells due (end_due), those to draw again (end_dirty: the
; sprites not as drawn, those over the cells due, and those over them);
; then on the screen, once the beam has passed under them (end_beam):
; those drawn taken off, the cells, those now drawn (the module's
; esp_draw: src/native/screen.asm)
end_step:
        call end_list
        call end_hud_words
        call end_due
        call end_dirty
        ret z                           ; (nothing to draw)
        call end_beam
        call end_restore
        call end_events
        call end_hud
        jp end_draw
end_events:
        ld hl,(end_next)
end_event:
        ld e,(hl)                       ; its timer + 1
        inc hl
        ld d,(hl)
        inc hl
        ld a,d
        or e
        ret z                           ; (no more)
        push hl
        ld hl,(v_screen_timer)
        or a
        sbc hl,de
        pop hl
        ret nc                          ; (not yet: the timer > its)
        ld e,(hl)                       ; target
        inc hl
        ld d,(hl)
        inc hl
        ld c,(hl)                       ; value
        inc hl
        ld b,(hl)
        inc hl
        ld (end_next),hl
        ld hl,end_event_on
        push hl
        ex de,hl
        ld a,h
        cp 3
        jp c,MOD_CELL
        ld (hl),c
        inc hl
        ld (hl),b
        ret
end_event_on:
        ld hl,(end_next)
        jr end_event

; the HUD (as the race's): the score's 8 digits (row 1, from cell 32), the time's 2
; (cell 44), the gear (cells 17, 49: their low bytes only): its words
; (end_hud_words), the cells that changed (end_hud)
end_hud_words:
        ld ix,end_words
        ld hl,v_score                     ; the score, 4 BCD bytes
        ld bc,#0019                     ; (blank until a digit, as the HUD's)
        ld e,4
end_score:
        ld a,(hl)
        rrca
        rrca
        rrca
        rrca
        call end_digit
        ld a,(hl)
        call end_digit
        inc hl
        dec e
        jr nz,end_score
        ld bc,#0019
        ld a,(v_time)                    ; the time
        or a
        jr nz,end_time
        call end_digit                  ; (0: blank, then 0)
        ld b,#B2
        xor a
        call end_digit
        jr end_gear
end_time:
        push af
        rrca
        rrca
        rrca
        rrca
        call end_digit
        pop af
        call end_digit
end_gear:
        ld a,(v_gear)                    ; L or H
        or a
        ld a,#AA
        jr nz,end_gear_l
        inc a
end_gear_l:
        ld (ix+0),a
        ld a,(end_gear_hi)
        ld (ix+1),a
        ld a,(ix+0)
        add a,#50
        ld (ix+2),a
        ld a,(end_gear_hi+1)
        ld (ix+3),a
        ret
end_hud:
        ld hl,end_words                 ; the cells that changed
        ld de,end_shown
        ld ix,end_cells
        ld b,END_HUD_N
end_hud_cell:
        push bc
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld a,(de)
        cp c
        jr nz,end_hud_new
        inc de
        ld a,(de)
        dec de
        cp b
        jr z,end_hud_same
end_hud_new:
        ld a,c
        ld (de),a
        inc de
        ld a,b
        ld (de),a
        dec de
        push hl
        push de
        ld l,(ix+0)
        ld h,(ix+1)
        call MOD_CELL
        pop de
        pop hl
end_hud_same:
        inc de
        inc de
        inc ix
        inc ix
        pop bc
        djnz end_hud_cell
        ret

; digit a (low nibble) as the HUD writes it -> (ix), ix + 2 (bc: blank, or
; B2 and the attributes once a digit was)
end_digit:
        and #0F
        jr z,end_digit_0
        ld bc,#B219
end_digit_0:
        add a,b
        ld (ix+0),a
        ld (ix+1),c
        inc ix
        inc ix
        ret

; the start: the script from its first event, the HUD's cells drawn
end_start:
        xor a
        ld (end_n),a
        ld (end_car),a
        ld hl,(P_END)
        ld (end_next),hl
        ld hl,end_shown
        ld b,2*END_HUD_N
end_start_none:
        ld (hl),#FF
        inc hl
        djnz end_start_none
        ret

; --- the sprites --------------------------------------------------------------
; Drawn so that the screen shows none half drawn, nor any taken off for
; long: first, off the screen, the sprites now (end_list: per one its
; line, its x at 5/8, its tile and its image's sum, END_NEW; its rows at
; 5/8 in its pens as masks and pixels, END_PRE, made again only where the
; one drawn at its place had another image or side); then, on the screen,
; only the units end_dirty finds (the drawn, END_OLD, end_n of them, each
; matched with the now alike, wherever it went in the list): those drawn
; taken off (the last first), the cells due drawn, and those now drawn
; (end_draw: each a record's place, END_NSLOT, those kept their own; the
; module's esp_blit: what each hides saved, END_SAVE, then its masks and
; pixels, a few instructions a byte)
end_list:
        ld a,(end_car)                  ; the car's frames: none drawn till the
        or a                            ; image has had one (img_ending loads the
        jr nz,end_list_on               ; first a frame after the SAT names it:
        ld a,(v_ending_car_on)          ; v_ending_car_shown = v_car_frame once, a frame $BD-$C1;
        or a                            ; none to come, v_ending_car_on 0: A's, whose
        jr z,end_list_car               ; own tiles are there)
        ld a,(v_car_frame)
        cp #BD
        jr c,end_list_on
        ld hl,v_ending_car_shown
        cp (hl)
        jr nz,end_list_on
end_list_car:
        ld a,1
        ld (end_car),a
end_list_on:
        xor a
        ld (end_new_n),a
        ld b,a                          ; the SAT's entry
end_spr:
        ld a,b
        cp 64
        ret z
        ld a,(MOD_SAT+1)
        ld h,a
        ld l,b
        ld a,(hl)                       ; y
        cp #D0
        ret z
        inc a
        cp 192
        jr nc,end_spr_next
        ld (end_y),a
        ld a,b
        add a,a
        add a,#80
        ld l,a
        ld a,(hl)                       ; x
        inc hl
        ld c,(hl)                       ; the top tile
        push bc
        call end_one
        pop bc
end_spr_next:
        inc b
        jr end_spr

; sprite of x a, top tile c, at line end_y: the next of END_NEW (its line,
; x, tile, its image's sum: 2 bytes), its rows in END_PRE's (unless the
; one there is of the same image and side)
end_one:
        ld l,a                          ; x * 5 / 8
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l
        ld a,l
        cp 160-4                        ; (whole on the screen only)
        ret nc
        ld (end_x),a
        ld a,(end_new_n)
        cp END_MAX
        ret nc
        ld a,c                          ; its image: two tiles' 32 bytes, from C6
        and #FE
        cp SPR_TILES-1
        ret nc
        ld (end_tile),a
        ld l,a
        sub #9A                         ; (a car frame's tiles, $9A-$A9: not
        cp #10                          ; till the image has one, end_car)
        jr nc,end_one_image
        ld a,(end_car)
        or a
        ret z
end_one_image:
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,SPR_IMAGE
        add hl,de
        ld de,END_IMG
        push hl
        ld hl,(MOD_RAM_CFG)             ; (noted for the interrupt: core.asm)
        ld (hl),SPR_CFG
        pop hl
        ld bc,#7F00|SPR_CFG
        out (c),c
        ld bc,32
        ldir
        ld hl,(MOD_RAM_CFG)
        ld (hl),#C0
        ld bc,#7FC0
        out (c),c
        ld a,(end_new_n)                ; its entry
        ld c,a
        call MOD_X5
        ld de,END_NEW
        add hl,de
        ld a,(end_y)
        ld (hl),a
        inc hl
        ld a,(end_x)
        ld (hl),a
        inc hl
        ld a,(end_tile)
        ld (hl),a
        inc hl
        push hl
        ld hl,END_IMG                   ; its image's sum (each byte, and the
        ld de,0                         ; sums so far)
        ld b,32
end_one_sum:
        ld a,(hl)
        inc hl
        add a,e
        ld e,a
        add a,d
        ld d,a
        djnz end_one_sum
        pop hl
        ld (hl),e
        inc hl
        ld (hl),d
        ld a,c
        inc a
        ld (end_new_n),a
        ld a,(end_n)                    ; the one drawn there of the same
        cp c                            ; image and side: its rows as made
        jr z,end_one_new                ; (END_PRE's, END_OLD's)
        jr c,end_one_new
        ld de,5*END_MAX
        ex de,hl
        add hl,de
        ld b,3
end_one_cmp:
        ld a,(de)
        cp (hl)
        jr nz,end_one_new
        dec hl
        dec de
        djnz end_one_cmp
        ld a,(de)
        xor (hl)
        rra
        ret nc
end_one_new:
        ld a,c                          ; its rows at END_PRE + 48 c
        call MOD_X48
        ld de,END_PRE
        add hl,de
        push hl
        pop ix
        ; fall through

; the image's 8 rows (END_IMG: 4 bytes each, a row on two lines) at 5/8
; (end_cols), from pixel end_x & 1, as 3 bytes' masks and pixels at IX on
; (6 a row): a pixel of pen 0 none
end_render:
        ld hl,END_IMG
        ld c,8
end_render_row:
        push bc
        push ix                         ; (masks all, no pixels)
        pop de
        ld b,3
end_render_clear:
        ld a,#FF
        ld (de),a
        inc de
        cpl
        ld (de),a
        inc de
        djnz end_render_clear
        ld a,(end_x)
        and 1
        ld b,a                          ; B: the pixel's place (from its side)
        ld de,end_cols
        ld c,5
end_render_px:
        push bc
        push hl
        ld a,(de)                       ; the column: its byte, its side
        inc de
        push de
        ld e,a
        srl e
        ld d,0
        add hl,de
        rrca
        ld a,(hl)
        jr nc,end_render_left
        add a,a
end_render_left:
        and #AA
        jr z,end_render_none            ; (pen 0: none)
        rrca                            ; its pen's bits 7 5 3 1 as 3 1 2 0
        ld e,a                          ; (end_pens' index)
        and 5
        ld l,a
        ld a,e
        rrca
        rrca
        rrca
        and #0A
        or l
        ld e,a
        ld hl,end_pens
        add hl,de
        ld e,(hl)                       ; its pen here, a left pixel
        ld a,b                          ; its byte's mask and pixels
        and #FE
        push ix
        pop hl
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        ld c,#55
        bit 0,b
        jr z,end_render_put
        srl e
        ld c,#AA
end_render_put:
        ld a,(hl)
        and c
        ld (hl),a
        inc hl
        ld a,(hl)
        or e
        ld (hl),a
end_render_none:
        pop de
        pop hl
        pop bc
        inc b
        dec c
        jr nz,end_render_px
        ld bc,4
        add hl,bc
        ld bc,6
        add ix,bc
        pop bc
        dec c
        jr nz,end_render_row
        ret

; (end_dirty, past its units: those over a cell to draw, those over those
; drawn again; NZ, any, or a cell to draw)
end_dirty_more:
        ld a,(end_cn)                   ; those over a cell to draw
        or a
        jr z,end_dirty_spread0
        ld c,0
end_dirty_cell:
        call end_box_at
        ld a,(end_cn)
        ld b,a
        ld hl,END_CELLB
end_dirty_cell_k:
        call end_meets
        jr c,end_dirty_cell_on
        inc hl
        inc hl
        inc hl
        inc hl
        djnz end_dirty_cell_k
        jr end_dirty_cell_next
end_dirty_cell_on:
        ld l,c
        ld h,END_DIRTIES>>8
        ld (hl),1
end_dirty_cell_next:
        inc c
        ld a,(end_m)
        cp c
        jr nz,end_dirty_cell
end_dirty_spread0:
        ld c,0                          ; after each dirty one, those its box meets
end_dirty_spread:
        ld h,END_DIRTIES>>8
        ld l,c
        ld a,(hl)
        or a
        jr z,end_dirty_next
        call end_box_at
        ld b,c
end_dirty_after:
        inc b
        ld a,(end_m)
        cp b
        jr z,end_dirty_next
        ld a,b
        add a,a
        add a,a
        ld l,a
        ld h,END_BOXES>>8
        call end_meets
        jr nc,end_dirty_after
        ld h,END_DIRTIES>>8
        ld l,b
        ld (hl),1
        jr end_dirty_after
end_dirty_next:
        inc c
        ld a,(end_m)
        cp c
        jr nz,end_dirty_spread
        ld hl,END_DIRTIES               ; any?
        ld b,a
        xor a
end_dirty_any:
        or (hl)
        inc hl                          ; (its flags kept)
        djnz end_dirty_any
        ret nz
end_dirty_cells:
        ld a,(end_cn)                   ; (none: the cells, if any)
        ld hl,end_all
        or (hl)
        ret

; Z: the sprites at HL and DE alike (their 5 bytes: HL, DE, B kept)
end_alike:
        push bc
        push de
        push hl
        ld b,5
end_alike_byte:
        ld a,(de)
        cp (hl)
        jr nz,end_alike_not
        inc de
        inc hl
        djnz end_alike_byte
end_alike_not:
        pop hl
        pop de
        pop bc
        ret

; IX: unit C's box
end_box_at:
        ld a,c
        add a,a
        add a,a
        ld l,a
        ld h,END_BOXES>>8
        push hl
        pop ix
        ret

; carry: the box at IX meets the box at HL (HL kept)
end_meets:
        push hl
        inc hl
        ld a,(ix+0)                     ; lines: its from under the other's to
        cp (hl)
        jr nc,end_meets_not
        dec hl
        ld a,(hl)                       ; and the other's from under its to
        cp (ix+1)
        jr nc,end_meets_not
        inc hl
        inc hl
        inc hl
        ld a,(ix+2)                     ; bytes the same
        cp (hl)
        jr nc,end_meets_not
        dec hl
        ld a,(hl)
        cp (ix+3)
end_meets_not:
        pop hl
        ret

; on when the beam has just passed the lowest of the sprites to draw again
; (their boxes' to: the screen's line y 72 + y lines after the VSYNC's
; start, crtc_setup's R7 30 of R4 38 rows, R6 24), so that the frame's
; whole rest, its blank, and its top to theirs, go by before it comes to
; them again (none: at once)
end_beam:
        ld a,(end_m)
        or a
        ret z
        ld b,a
        ld c,0                          ; C: the lowest's line + 1
        ld hl,END_DIRTIES
        ld de,END_BOXES+1
end_beam_one:
        ld a,(hl)
        or a
        jr z,end_beam_next
        ld a,(de)
        cp c
        jr c,end_beam_next
        ld c,a
end_beam_next:
        inc hl
        inc de
        inc de
        inc de
        inc de
        djnz end_beam_one
        ld a,c
        or a
        ret z
        ld b,#F5
end_beam_vsync:
        in a,(c)
        rra
        jr nc,end_beam_vsync
        ld a,72+2
        call end_lines
        ld a,c
end_lines:                              ; A lines (64 NOPs each)
        ld b,14
end_lines_wait:
        djnz end_lines_wait
        nop
        nop
        nop
        dec a
        jr nz,end_lines
        ret

; the box at IX takes in sprite A of the list at HL (#FF: none; DE kept)
end_box_of:
        cp #FF
        ret z
        push de
        push hl
        call MOD_X5
        pop de
        add hl,de
        pop de
        ; fall through

; the box at IX takes in the sprite at HL (its line, x at 5/8)
end_box:
        ld a,(hl)
        cp (ix+0)
        jr nc,end_box_y
        ld (ix+0),a
end_box_y:
        add a,16
        cp (ix+1)
        jr c,end_box_x
        ld (ix+1),a
end_box_x:
        inc hl
        ld a,(hl)
        srl a
        cp (ix+2)
        jr nc,end_box_x1
        ld (ix+2),a
end_box_x1:
        add a,3
        cp (ix+3)
        ret c
        ld (ix+3),a
        ret

; the cells to draw: an event's due, their boxes (END_CELLB, end_cn of
; them: as a sprite's), or end_all 1 (more than END_CELLS_N, a write
; elsewhere, or the HUD's words not as shown)
end_due:
        xor a
        ld (end_cn),a
        ld (end_all),a
        ld hl,(end_next)
end_due_event:
        ld e,(hl)                       ; its timer + 1
        inc hl
        ld d,(hl)
        inc hl
        ld a,d
        or e
        jr z,end_due_hud
        push hl
        ld hl,(v_screen_timer)
        or a
        sbc hl,de
        pop hl
        jr nc,end_due_hud               ; (not yet)
        ld e,(hl)                       ; its target
        inc hl
        ld d,(hl)
        inc hl
        inc hl
        inc hl
        push hl
        ex de,hl
        call end_due_cell
        pop hl
        jr end_due_event
end_due_hud:
        ld hl,end_words                 ; (the HUD's: all, as at the start)
        ld de,end_shown
        ld b,2*END_HUD_N
end_due_word:
        ld a,(de)
        cp (hl)
        jr nz,end_due_all
        inc hl
        inc de
        djnz end_due_word
        ret
; cell HL's box (an address: end_all)
end_due_cell:
        ld a,h
        cp 3
        jr nc,end_due_all
        ld a,(end_cn)
        cp END_CELLS_N
        jr nc,end_due_all
        inc a
        ld (end_cn),a
        push bc
        add a,a
        add a,a
        add a,(END_CELLB&#FF)-4
        ld e,a
        ld d,END_CELLB>>8
        ld a,l                          ; its column
        and 31
        ld c,a
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,h                          ; its row's lines
        add a,a
        add a,a
        add a,a
        ld (de),a
        inc de
        add a,8
        ld (de),a
        inc de
        ld a,c                          ; its bytes (5 pixels a column)
        add a,a
        add a,a
        add a,c
        ld c,a
        srl a
        ld (de),a
        inc de
        ld a,c
        add a,6
        srl a
        ld (de),a
        pop bc
        ret
end_due_all:
        ld a,1
        ld (end_all),a
        ret

; the drawn of the units to draw again taken off, the last first: what they
; hid back (END_SAVE)
end_restore:
        ld a,(end_m)
end_restore_one:
        or a
        ret z
        dec a
        ld l,a
        ld h,END_DIRTIES>>8
        bit 0,(hl)
        jr z,end_restore_one
        push af
        add a,END_VOLD&#FF
        ld l,a
        ld h,END_VOLD>>8
        ld a,(hl)
        inc a
        jr z,end_restore_none           ; (#FF: none drawn)
        add a,(END_OSLOT&#FF)-1         ; its record's place
        ld l,a
        ld h,END_OSLOT>>8
        ld a,(hl)
        call MOD_REC
        ld c,(hl)                       ; its line
        inc hl
        ld b,(hl)                       ; its byte
        inc hl
        push hl
        ld a,c
        call MOD_LINE_AT
        ld a,b
        add a,l
        ld e,a
        adc a,h
        sub e
        ld d,a                          ; DE: the screen
        pop hl
        ld b,(hl)                       ; its lines
        inc hl
end_restore_line:
        push bc
        ldi
        ldi
        ldi
        pop bc
        dec de
        dec de
        dec de
        inc c                           ; the next line
        ex de,hl
        call MOD_DOWN
        ex de,hl
        djnz end_restore_line
end_restore_none:
        pop af
        jr end_restore_one

SPR_TILES       equ (#3540-#2000)/32    ; (the image's)
end_cols:       db 0,2,3,5,6
end_pens:       ds 16                   ; per pen (a pixel's bits 7 5 3 1 as
                                        ; 3 1 2 0) its pen here (endings.py)

end_cells:      dw 32,33,34,35,36,37,38,39, 44,45, 17,49
end_gear_hi:    db #19,#19              ; (the gear cells' high bytes: endings.py)
end_code_end:

; --- the code's second part (in the pack's second chunk, from its first
; byte: endings.py) ------------------------------------------------------------
        org END_CODE2

; the units (end_m of them; END_VOLD, END_VNEW: per unit its drawn's and
; its now's, #FF none), the drawn (END_OLD, end_n) and the now (END_NEW,
; end_new_n) in their order: each now with the first drawn alike on from
; the last so matched (the drawn passed: gone; none: the now new); per unit
; its box (END_BOXES: from both, its lines from and to, its bytes from and
; to) and END_DIRTIES 1 (draw again) where not matched (all if end_all);
; then those over a cell to draw, those over those drawn again
; (end_dirty_more): NZ, any, or a cell to draw
end_dirty:
        xor a
        ld (end_m),a
        ld (end_i),a
        ld (end_j),a
end_dirty_now:
        ld a,(end_j)
        ld hl,end_new_n
        cp (hl)
        jr nc,end_dirty_rest
        call MOD_X5
        ld de,END_NEW
        add hl,de
        ex de,hl                        ; (DE: the now's)
        ld a,(end_i)
end_dirty_find:
        ld (end_k),a
        ld hl,end_n
        cp (hl)
        jr nc,end_dirty_new             ; (none alike: new)
        call MOD_X5
        ld bc,END_OLD
        add hl,bc
        call end_alike
        jr z,end_dirty_found
        ld a,(end_k)
        inc a
        jr end_dirty_find
end_dirty_found:
        call end_gone
        ld hl,end_i                     ; (end_k's) the two: as drawn
        ld e,(hl)
        inc (hl)
        ld a,(end_all)
        jr end_dirty_pair
end_dirty_new:
        ld e,#FF
        ld a,1
end_dirty_pair:
        ld hl,end_j
        ld d,(hl)
        inc (hl)
        call end_unit
        jr end_dirty_now
end_dirty_rest:
        ld a,(end_n)                    ; the drawn left: gone
        ld (end_k),a
        call end_gone
        ld a,(end_m)
        or a
        jp z,end_dirty_cells
        jp end_dirty_more

; the drawn from end_i to end_k: units, gone
end_gone:
        ld a,(end_k)
        ld hl,end_i
        cp (hl)
        ret z
        ld e,(hl)
        inc (hl)
        ld d,#FF
        ld a,1
        call end_unit
        jr end_gone

; the next unit: the drawn's E, the now's D (#FF: none), END_DIRTIES A
end_unit:
        push af
        ld a,(end_m)
        ld c,a
        inc a
        ld (end_m),a
        call end_box_at                 ; its box (IX, HL): none yet
        ld (hl),#FF
        inc l
        ld (hl),0
        inc l
        ld (hl),#FF
        inc l
        ld (hl),0
        ld a,c
        add a,END_VOLD&#FF
        ld l,a
        ld h,END_VOLD>>8
        ld (hl),e
        ld a,c
        add a,END_VNEW&#FF
        ld l,a
        ld h,END_VNEW>>8
        ld (hl),d
        ld l,c
        ld h,END_DIRTIES>>8
        pop af
        ld (hl),a
        ld a,e
        ld hl,END_OLD
        call end_box_of
        ld a,d
        ld hl,END_NEW
        jp end_box_of

; the records' places (END_NSLOT, per now): a unit not drawn again keeps its
; drawn's (END_OSLOT); a now drawn again takes the first free; then those
; drawn (the module's esp_draw), END_OSLOT as END_NSLOT
end_draw:
        ld hl,END_USED
        ld b,END_MAX
end_draw_clear:
        ld (hl),0
        inc l
        djnz end_draw_clear
        ld c,0
end_draw_keep:
        ld a,(end_m)
        cp c
        jr z,end_draw_new0
        ld l,c
        ld h,END_DIRTIES>>8
        ld a,(hl)
        or a
        jr nz,end_draw_kept
        ld a,c
        add a,END_VOLD&#FF
        ld l,a
        ld h,END_VOLD>>8
        ld e,(hl)
        ld a,c
        add a,END_VNEW&#FF
        ld l,a
        ld h,END_VNEW>>8
        ld d,(hl)
        ld a,e
        add a,END_OSLOT&#FF
        ld l,a
        ld h,END_OSLOT>>8
        ld b,(hl)
        call end_slot
end_draw_kept:
        inc c
        jr end_draw_keep
end_draw_new0:
        ld c,0
end_draw_new:
        ld a,(end_m)
        cp c
        jr z,end_draw_go
        ld l,c
        ld h,END_DIRTIES>>8
        ld a,(hl)
        or a
        jr z,end_draw_next
        ld a,c
        add a,END_VNEW&#FF
        ld l,a
        ld h,END_VNEW>>8
        ld d,(hl)
        inc d
        jr z,end_draw_next              ; (#FF: none now)
        dec d
        ld hl,END_USED
end_draw_free:
        ld a,(hl)
        or a
        jr z,end_draw_take
        inc l
        jr end_draw_free
end_draw_take:
        ld a,l
        sub END_USED&#FF
        ld b,a
        call end_slot
end_draw_next:
        inc c
        jr end_draw_new
end_draw_go:
        call MOD_DRAW
        ld hl,END_NSLOT
        ld de,END_OSLOT
        ld bc,END_MAX
        ldir
        ret

; the now D's record's place B, taken
end_slot:
        ld a,d
        add a,END_NSLOT&#FF
        ld l,a
        ld h,END_NSLOT>>8
        ld (hl),b
        ld a,b
        add a,END_USED&#FF
        ld l,a
        ld h,END_USED>>8
        ld (hl),1
        ret
end_code2_end:
