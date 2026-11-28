; An ending's code, in its pack at END_CODE (tools/native/endings.py
; assembles it: the logic's variables, the module's MOD_* for the rest).  The
; ending (states $12-$13) is a static screen: its picture (tools/native/
; sunset.py's), then what changes as it goes, by its script (the car's
; cells), and the HUD's cells as the race's HUD has them, and the
; sprites (the SAT's, $C600) from our own image of the logic's sprite
; tiles (C6 SPR_IMAGE: gfx.asm keeps it as the logic's VRAM; every
; other row, 8 pixels in 4 bytes, the race's pens): at 5/8 (columns 0, 2,
; 3, 5, 6 of 8), each row on two lines, the pens through end_pens
; (endings.py's), over what they hide (saved at END_SAVE, put back at the
; next step); a car frame's (img_ending's tiles $9A-$A9) not before the image
; has had one (end_car: its first load comes a frame after the SAT's).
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
; at each step: the sprites away, the events due, the HUD, the sprites
end_step:
        call end_restore
        call end_events
        call end_hud
        jp end_sprites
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
; (cell 44), the gear (cells 17, 49: their low bytes only)
end_hud:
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
end_sprites:
        ld a,(end_car)                  ; the car's frames: none drawn till the
        or a                            ; image has had one (img_ending loads the
        jr nz,end_sprites_on            ; first a frame after the SAT names it:
        ld a,(v_ending_car_on)                    ; v_ending_car_shown = v_car_frame once, a frame $BD-$C1;
        or a                            ; none to come, v_ending_car_on 0: A's, whose
        jr z,end_sprites_car            ; own tiles are there)
        ld a,(v_car_frame)
        cp #BD
        jr c,end_sprites_on
        ld hl,v_ending_car_shown
        cp (hl)
        jr nz,end_sprites_on
end_sprites_car:
        ld a,1
        ld (end_car),a
end_sprites_on:
        ld hl,END_SAVE
        ld (end_at),hl
        ld b,0                          ; the SAT's entry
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

; sprite of x a, top tile c, at line end_y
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
        ld a,(end_n)
        cp END_MAX
        ret nc
        ld a,c                          ; its image: two tiles' 32 bytes, from C6
        and #FE
        cp SPR_TILES-1
        ret nc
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
        ld de,end_img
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
        ld a,(end_n)                    ; its record: line, byte, lines
        ld e,a
        inc a
        ld (end_n),a
        ld d,0
        ld hl,end_tab
        add hl,de
        add hl,de
        ld de,(end_at)
        ld (hl),e
        inc hl
        ld (hl),d
        ex de,hl
        ld (end_rec),hl
        ld a,(end_y)
        ld (hl),a
        inc hl
        ld a,(end_x)
        srl a
        ld (hl),a
        inc hl
        ld (hl),0
        inc hl
        ld (end_at),hl
        ld e,0                          ; its 16 rows
end_one_row:
        ld a,(end_y)
        add a,e
        cp 192
        ret nc
        push de
        call MOD_LINE_AT
        ld a,(end_x)
        srl a
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        ld (end_scr),hl
        ld de,(end_at)                  ; saved: 3 bytes
        ldi
        ldi
        ldi
        ld (end_at),de
        ld hl,(end_rec)
        inc hl
        inc hl
        inc (hl)
        pop de
        push de
        ld a,e                          ; its row: tile e / 8, row (e & 7) / 2
        and 8
        add a,a
        ld l,a
        ld a,e
        and 6
        add a,a
        add a,l
        ld l,a
        ld h,0
        ld de,end_img
        add hl,de
        ld (end_src),hl
        call end_row
        pop de
        inc e
        ld a,e
        cp 16
        jr nz,end_one_row
        ret

; the row's 4 bytes at end_src onto the line at end_scr, from pixel end_x
end_row:
        ld a,(end_x)
        and 1
        ld (end_side),a
        ld hl,end_cols
        ld b,5
end_px:
        push bc
        ld a,(hl)                       ; the column: its byte, its side
        inc hl
        push hl
        ld e,a
        srl e
        ld d,0
        ld hl,(end_src)
        add hl,de
        ld e,(hl)
        rrca
        ld a,e
        jr nc,end_px_left
        add a,a
end_px_left:
        and #AA
        jr z,end_px_next                ; (pen 0: none)
        ld e,a
        ld d,0
        ld hl,end_pens
        add hl,de
        ld e,(hl)                       ; its pen here, a left pixel
        ld hl,(end_scr)
        ld a,(end_side)
        or a
        jr nz,end_px_right
        ld a,(hl)
        and #55
        or e
        ld (hl),a
        jr end_px_next
end_px_right:
        srl e
        ld a,(hl)
        and #AA
        or e
        ld (hl),a
end_px_next:
        ld a,(end_side)                 ; the next pixel
        xor 1
        ld (end_side),a
        jr nz,end_px_same
        ld hl,(end_scr)
        inc hl
        ld (end_scr),hl
end_px_same:
        pop hl
        pop bc
        djnz end_px
        ret

; what the sprites hid, back (the last drawn first)
end_restore:
        ld a,(end_n)
        or a
        ret z
        dec a
        ld (end_n),a
        add a,a
        ld e,a
        ld d,0
        ld hl,end_tab
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld c,(hl)                       ; its line
        inc hl
        ld b,(hl)                       ; its byte
        inc hl
        ld a,(hl)                       ; its lines
        inc hl
        or a
        jr z,end_restore
end_rest_line:
        push af
        push hl
        ld a,c
        call MOD_LINE_AT
        ld a,b
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        ex de,hl
        pop hl
        ldi
        ldi
        ldi
        inc bc                          ; (ldi: bc - 3)
        inc bc
        inc bc
        inc c                           ; the next line
        pop af
        dec a
        jr nz,end_rest_line
        jr end_restore

END_MAX         equ 30                  ; sprites drawn at most (END_SAVE:
                                        ; 30 * (3 + 16 * 3) bytes)
SPR_TILES       equ (#3540-#2000)/32    ; (the image's)
end_cols:       db 0,2,3,5,6
end_n:          db 0
end_car:        db 0                    ; (a car frame in the image: end_sprites)
end_at:         dw 0
end_rec:        dw 0
end_y:          db 0
end_x:          db 0
end_side:       db 0
end_scr:        dw 0
end_src:        dw 0
end_tab:        ds 2*END_MAX
end_img:        ds 32
end_pens:       ds #AB                  ; per pixel (bits #AA) its pen here
                                        ; (endings.py)

END_HUD_N         equ 12
end_cells:      dw 32,33,34,35,36,37,38,39, 44,45, 17,49
end_next:       dw 0
end_words:      ds 2*END_HUD_N
end_shown:      ds 2*END_HUD_N
end_gear_hi:    db #19,#19              ; (the gear cells' high bytes: endings.py)
end_code_end:
