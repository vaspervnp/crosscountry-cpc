; The static screens: the music select, the
; course map and the ranking, shown on screen A (80-byte lines, 24 rows:
; flow.asm screen_open).  This code comes from the disc with each screen's
; pack (tools/native/screens.py) into screen B, not shown then: itself at
; &C000, the pack at &C800 in chunks of 1536 bytes &800 apart (blocks 1-6;
; a pack with sprites in blocks 1-4, their saves in block 5: SPR_SAVE_AT),
; the words the screen shows in block 7.
;
; screen_show draws the pack's picture, then whatever the game has changed
; already; screen_update, at each step, what it changes: the cells the
; ranking's image ($D400) or the music select's choice and level name (its
; parts: the pack's rectangles, their words per state), a cell at a time
; from its key's image, and the sprites (the logic's sprite table, $C600),
; each over what it hides, put back at the next (the ranking's only when
; the table changes: scr_update).

        include "screen_pack.asm"

        org #C000
screen_show:
        jp scr_show
screen_update:
        jp scr_update
        jp cell                         ; (for an ending's code, in its pack:
        jp line_at                      ; src/native/ending.asm, made apart
        dw ram_cfg                      ; from the core: MOD_* there)
        dw v_sat
        jp esp_draw
        jp esp_x5
        jp esp_x48
        jp esp_rec
        jp esp_down

; --- the picture ------------------------------------------------------------------
scr_show:
        ld a,(P_KIND)
        cp 5
        call z,END_CODE                 ; (an ending: its start)
        ld hl,P_PENMAP                  ; (the pen map where a pen is one add)
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl
        ld de,pmap
        ld bc,32
        ldir
        ld hl,pmap+16                   ; the sprites': pen 0 none (1: no pen's)
        ld de,smap
        ld bc,16
        ldir
        ld a,1
        ld (smap),a
        ld ix,P_PIECES                  ; the picture: two rows a piece
        ld de,SCREEN_A
        ld b,12
show_piece:
        push bc
        push de
        ld l,(ix+0)
        ld h,(ix+1)
        inc ix
        inc ix
        ld de,SCRATCH
        call dzx0
        pop de
        ld hl,SCRATCH
        call show_row
        call show_row
        pop bc
        djnz show_piece
        ld hl,(P_NT)                    ; the words it shows
        ld de,SCR_SHOWN
        call dzx0
        ld a,#FF
        ld (music_choice),a
        ld (music_level),a
        xor a
        ld (scr_spr_n),a
        call scr_update_all             ; what the game changed already
        call spr_sum                    ; (core.asm screen_step)
        ld (spr_sum_v),hl
        ld hl,P_INKS
        jp inks

; 8 scanlines of 80 bytes from hl to the row at de; de -> the next row
show_row:
        push de
        ld b,8
show_line:
        push bc
        push de
        ld bc,80
        ldir
        pop de
        ld a,d
        add a,8
        ld d,a
        pop bc
        djnz show_line
        pop de
        ex de,hl
        ld bc,80
        add hl,bc
        ex de,hl
        ret

; --- at each step -----------------------------------------------------------------
; the ranking: its cells each step (the name entry), its sprites (the route
; icons, over none of the cells the game writes) only when the sprite table
; changes (as the map's and the title card's: core.asm screen_step), so that
; they are drawn once, not taken off and drawn again under the beam; else
; the sprites taken off, the changes, the sprites again
scr_update:
        ld a,(P_KIND)
        cp 3
        jr nz,scr_update_all
        call spr_sum
        ld de,(spr_sum_v)
        ld (spr_sum_v),hl
        or a
        sbc hl,de
        ld hl,v_rank_screen
        jp z,sync
scr_update_all:
        call spr_restore
        ld a,(P_KIND)
        cp 1
        call z,music_update
        ld a,(P_KIND)
        cp 3
        ld hl,v_rank_screen                     ; the ranking: its image
        call z,sync
        ld a,(P_KIND)
        cp 5
        call z,END_CODE+3               ; (an ending: its step)
        jp spr_draw

; the cells whose words at hl (768) the screen doesn't show yet
sync:
        ld de,SCR_SHOWN
sync_loop:
        ld a,(de)
        cp (hl)
        jr nz,sync_cell
        inc hl
        inc de
        ld a,(de)
        cp (hl)
        jr nz,sync_cell_hi
        inc hl
        inc de
sync_on:
        ld a,d
        cp SCR_SHOWN_END>>8
        jr nz,sync_loop
        ret
sync_cell_hi:
        dec hl
        dec de
sync_cell:
        ld c,(hl)                       ; bc = the word
        inc hl
        ld b,(hl)
        inc hl
        push hl
        ex de,hl
        ld (hl),c
        inc hl
        ld (hl),b
        inc hl
        push hl
        ld de,(-SCR_SHOWN-2)&#FFFF         ; its cell
        add hl,de
        srl h
        rr l
        call cell
        pop de
        pop hl
        jr sync_on

; the music select: its parts (the pack's: the choice's, the level's), each
; as its state names
music_update:
        ld a,(v_music_choice)                    ; the choice (0-2)
        ld hl,music_choice
        ld de,0
        call music_part
        ld a,(v_bars)                    ; the level (0-7)
        and 7
        ld hl,music_level
        ld de,2
        ; fall through

; the pack's part de (0, 2) in state a, unless shown (hl: the state shown):
; a part -> its words, a state's bytes, its rectangles (rows, columns, the
; first cell; 0 ends)
music_part:
        cp (hl)
        ret z
        ld (hl),a
        ld hl,(P_MUSIC)
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl                        ; hl -> the part
        ld e,(hl)                       ; de -> its words
        inc hl
        ld d,(hl)
        inc hl
        ld c,(hl)                       ; bc: a state's bytes
        inc hl
        ld b,(hl)
        inc hl
        ld (music_at),hl
        ex de,hl
        or a
        jr z,music_next
music_state:
        add hl,bc
        dec a
        jr nz,music_state
music_next:
        push hl                         ; (the words)
        ld hl,(music_at)                ; its next rectangle
        ld a,(hl)
        or a
        jr z,music_end
        ld b,a
        inc hl
        ld c,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (music_at),hl
        pop hl
        call music_rect
        jr music_next
music_end:
        pop hl
        ret

; b rows of c words from hl to the cells from de (index); hl past them
music_rect:
        push bc
        push de
music_cell:
        push bc
        push de
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        push hl
        ex de,hl                        ; hl = the cell
        push hl
        add hl,hl
        ld de,SCR_SHOWN
        add hl,de
        ld a,(hl)                       ; shown already?
        cp c
        jr nz,music_new
        inc hl
        ld a,(hl)
        cp b
        jr z,music_same
        dec hl
music_new:
        ld (hl),c
        inc hl
        ld (hl),b
        pop hl
        push hl
        call cell
music_same:
        pop hl
        pop hl
        pop de
        inc de
        pop bc
        dec c
        jr nz,music_cell
        pop de
        ex de,hl
        ld bc,32
        add hl,bc
        ex de,hl
        pop bc
        dec b
        jr nz,music_rect
        ret

; --- a cell -----------------------------------------------------------------------
; draw the word bc at cell hl (0-767): its tile's image (flipped, in its
; palette), 5 pixels: two cells are 5 bytes, the middle one shared
cell:
        ld a,l                          ; the column
        and 31
        ld (cell_col),a
        add hl,hl                       ; h = the row
        add hl,hl
        add hl,hl
        ld l,h
        ld h,0
        add hl,hl                       ; row * 80
        add hl,hl
        add hl,hl
        add hl,hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        ld a,(cell_col)                 ; + (column / 2) * 5 (+ 2 if odd)
        srl a
        ld e,a
        add a,a
        add a,a
        add a,e
        ld e,a
        ld d,0
        add hl,de
        ld a,(cell_col)
        and 1
        jr z,cell_even
        inc hl
        inc hl
cell_even:
        ld de,SCREEN_A
        add hl,de
        ld (cell_at),hl
        ld a,b                          ; its palette (word bit 11)
        and 8
        add a,a
        or pmap&255
        ld (cell_pal),a
        ld a,b                          ; flipped upside down (bit 10)
        and 4
        ld (cell_vf),a
        ld a,b
        and 3
        ld b,a
        call key_find
        ld (cell_img),hl
        ld e,0                          ; its 8 rows
cell_row:
        ld a,(cell_vf)
        or a
        ld a,e
        jr z,cell_up
        xor 7
cell_up:
        push de
        ld hl,(cell_img)
        ld c,16
        call row_pens
        ld hl,(cell_at)
        call row_put
        ld hl,(cell_at)
        ld a,h
        add a,8
        ld (cell_at+1),a
        pop de
        inc e
        ld a,e
        cp 8
        jr nz,cell_row
        ret

; image hl's row a (pens: 2 bytes a row, then the fifth pens from c on) ->
; their Mode 0 bytes as left pixels (cpen, in the palette cell_pal)
row_pens:
        push af
        ld e,a
        add a,a
        ld e,a
        ld d,0
        push hl
        add hl,de
        ld a,(hl)
        call pen_hi
        ld (cpen+0),a
        ld a,(hl)
        call pen_lo
        ld (cpen+1),a
        inc hl
        ld a,(hl)
        call pen_hi
        ld (cpen+2),a
        ld a,(hl)
        call pen_lo
        ld (cpen+3),a
        pop hl
        pop af
        ld e,a                          ; the fifth: byte c + row / 2
        srl a
        add a,c
        ld c,a
        ld b,0
        add hl,bc
        ld a,(hl)
        bit 0,e
        jr nz,row_pen5
        call pen_hi
        ld (cpen+4),a
        ret
row_pen5:
        call pen_lo
        ld (cpen+4),a
        ret
pen_hi:
        rrca
        rrca
        rrca
        rrca
pen_lo:
        push hl
        and 15
        ld l,a
        ld a,(cell_pal)
        or l
        ld l,a
        ld h,pmap>>8
        ld a,(hl)
        pop hl
        ret

; cpen's 5 pixels to the row at hl, the cell's column even or odd
row_put:
        ld a,(cell_col)
        and 1
        jr nz,row_odd
        ld a,(cpen+1)
        rrca
        ld b,a
        ld a,(cpen+0)
        or b
        ld (hl),a
        inc hl
        ld a,(cpen+3)
        rrca
        ld b,a
        ld a,(cpen+2)
        or b
        ld (hl),a
        inc hl
        ld a,(hl)
        and #55
        ld b,a
        ld a,(cpen+4)
        or b
        ld (hl),a
        ret
row_odd:
        ld a,(cpen+0)
        rrca
        ld b,a
        ld a,(hl)
        and #AA
        or b
        ld (hl),a
        inc hl
        ld a,(cpen+2)
        rrca
        ld b,a
        ld a,(cpen+1)
        or b
        ld (hl),a
        inc hl
        ld a,(cpen+4)
        rrca
        ld b,a
        ld a,(cpen+3)
        or b
        ld (hl),a
        ret

; the image of key bc (a word's tile and its left-right flip) -> hl; none:
; a blank one (counted: scr_miss)
key_find:
        ld hl,(P_KEYS)
        ld de,(P_NKEYS)
key_next:
        ld a,d
        or e
        jr z,key_none
        ld a,(hl)
        inc hl
        cp c
        jr nz,key_skip
        ld a,(hl)
        cp b
        jr nz,key_skip
        inc hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ret
key_skip:
        inc hl
        inc hl
        inc hl
        dec de
        jr key_next
key_none:
        ld hl,scr_miss
        inc (hl)
        ld hl,blank_img
        ret

; --- the sprites ------------------------------------------------------------------
; the sprites (8 x 16) the SAT names, over what they hide (saved first: per
; sprite, in spr_save, its top line, its first byte, its lines, 3 bytes
; each; spr_tab -> each one's)
spr_draw:
        ld a,(cell_pal)
        push af
        ld a,smap&255                   ; (their palette: the second)
        ld (cell_pal),a
        ld hl,spr_save
        ld (spr_at),hl
        xor a
        ld (scr_spr_n),a
        ld b,a                          ; the SAT's entry
spr_entry:
        ld a,b
        cp 64
        jr z,spr_done
        ld h,v_sat>>8
        ld l,b
        ld a,(hl)                       ; y
        cp #D0
        jr z,spr_done
        inc a
        cp 192
        jr nc,spr_skip                  ; (off the screen: past its foot,
        ld (spr_y),a                    ; or above it)
        ld a,b
        add a,a
        add a,#80
        ld l,a
        ld a,(hl)                       ; x
        inc hl
        ld c,(hl)                       ; the top tile
        res 0,c
        push bc
        call spr_one
        pop bc
spr_skip:
        inc b
        jr spr_entry
spr_done:
        pop af
        ld (cell_pal),a
        ret

; sprite of x a, top tile c at line spr_y
spr_one:
        ld l,a                          ; the pixel: x * 5 / 8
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
        ld (spr_x),a
        ld a,(P_NSPR)                   ; its image
        or a
        ret z
        ld b,a
        ld hl,(P_SPR)
spr_find:
        ld a,(hl)
        cp c
        jr z,spr_found
        inc hl
        inc hl
        inc hl
        inc hl
        djnz spr_find
        ret
spr_found:
        inc hl
        inc hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld (cell_img),hl
        ld a,(scr_spr_n)
        cp SPR_SAVES
        ret nc
        ld e,a
        inc a
        ld (scr_spr_n),a
        ld d,0
        ld hl,spr_tab
        add hl,de
        add hl,de
        ld de,(spr_at)                  ; its record
        ld (hl),e
        inc hl
        ld (hl),d
        ex de,hl
        ld (spr_rec),hl
        ld a,(spr_y)
        ld (hl),a
        inc hl
        ld a,(spr_x)
        srl a
        ld (hl),a
        inc hl
        ld (hl),0
        inc hl
        ld (spr_at),hl
        ld e,0                          ; its 16 rows
spr_row:
        ld a,(spr_y)
        add a,e
        cp 192
        ret nc
        push de
        call spr_line_at                ; hl -> the line's bytes
        ld de,(spr_at)                  ; saved: 3 bytes
        push hl
        ldi
        ldi
        ldi
        ld (spr_at),de
        ld hl,(spr_rec)
        inc hl
        inc hl
        inc (hl)
        pop hl
        pop de
        push de
        push hl
        ld a,e
        ld hl,(cell_img)
        ld c,32
        call row_pens
        pop hl
        call spr_pixels
        pop de
        inc e
        ld a,e
        cp 16
        jr nz,spr_row
        ret

; hl -> line a's byte the record at spr_rec starts at
spr_line_at:
        call line_at
        push de
        ld de,(spr_rec)
        inc de
        ld a,(de)
        pop de
        add a,l
        ld l,a
        ret nc
        inc h
        ret

; the row's pixels (cpen) but pen 0's (1) onto the line at hl, from spr_x
spr_pixels:
        ld a,(spr_x)
        and 1
        ld c,a                          ; c: this pixel's side (1: right)
        ld de,cpen
        ld b,5
spr_px:
        ld a,(de)
        inc de
        cp 1
        jr z,spr_px_next
        bit 0,c
        jr nz,spr_px_right
        push bc
        ld b,a
        ld a,(hl)
        and #55
        or b
        ld (hl),a
        pop bc
        jr spr_px_next
spr_px_right:
        rrca
        push bc
        ld b,a
        ld a,(hl)
        and #AA
        or b
        ld (hl),a
        pop bc
spr_px_next:
        inc c
        bit 0,c
        jr nz,spr_px_on
        inc hl
spr_px_on:
        djnz spr_px
        ret

; what the sprites hid, back (the last drawn first)
spr_restore:
        ld a,(scr_spr_n)
        or a
        ret z
        dec a
        ld (scr_spr_n),a
        add a,a
        ld e,a
        ld d,0
        ld hl,spr_tab
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld (spr_rec),hl
        ld b,(hl)                       ; its top line
        inc hl
        inc hl
        ld c,(hl)                       ; its lines
        inc hl
        inc c
spr_rest_line:
        dec c
        jr z,spr_restore
        push hl
        ld a,b
        call spr_line_at
        ex de,hl
        pop hl
        push bc
        ldi
        ldi
        ldi
        pop bc
        inc b
        jr spr_rest_line

; hl -> screen A's line a (0-191)
line_at:
        push bc
        push de
        ld e,a
        and 7                           ; its block
        add a,a
        add a,a
        add a,a
        add a,SCREEN_A>>8
        ld d,a
        ld a,e                          ; + its row * 80
        and #F8
        ld l,a
        ld h,0
        add hl,hl
        ld b,h
        ld c,l
        add hl,hl
        add hl,hl
        add hl,bc
        ld a,h
        add a,d
        ld h,a
        pop de
        pop bc
        ret

        include "dzx0_standard.asm" ; (rasm's decrunch/: the Makefile's -I)
dzx0:   dzx0_standard

; --- state ------------------------------------------------------------------------
cell_col:       db 0
cell_at:        dw 0
cell_pal:       db 0
cell_vf:        db 0
cell_img:       dw 0
cpen:           ds 5
music_choice:   db 0
music_level:    db 0
music_at:       dw 0
; --- an ending's sprites ------------------------------------------------------------
; (src/native/ending.asm's: its units, END_DIRTIES, END_VOLD, END_VNEW, by
; its end_dirty; screen_pack.asm's tables) taken off and drawn again, the
; few instructions a byte the beam leaves them time for

; the now of the units to draw again drawn, the first first; END_OLD as
; END_NEW
esp_draw:
        xor a
esp_draw_one:
        ld hl,end_m
        cp (hl)
        jr z,esp_draw_done
        ld l,a
        ld h,END_DIRTIES>>8
        bit 0,(hl)
        jr z,esp_draw_next
        push af
        add a,END_VNEW&#FF
        ld l,a
        ld h,END_VNEW>>8
        ld a,(hl)
        cp #FF
        call nz,esp_blit
        pop af
esp_draw_next:
        inc a
        jr esp_draw_one
esp_draw_done:
        ld a,(end_new_n)
        ld (end_n),a
        call esp_x5
        ld a,h
        or l
        ret z
        ld b,h
        ld c,l
        ld hl,END_NEW
        ld de,END_OLD
        ldir
        ret

; END_NEW's sprite A on the screen: its record (END_SAVE's, at its place
; END_NSLOT's: its line, byte, lines, what they hide), then its rows' masks and pixels (END_PRE's, a row
; on two lines)
esp_blit:
        push af
        call esp_x48
        ld de,END_PRE
        add hl,de
        ld (end_src),hl
        pop af
        push af
        call esp_x5
        ld de,END_NEW
        add hl,de
        ld c,(hl)                       ; C: its line
        inc hl
        ld a,(hl)
        srl a
        ld b,a                          ; B: its byte
        pop af
        add a,END_NSLOT&#FF             ; its record's place
        ld l,a
        ld h,END_NSLOT>>8
        ld a,(hl)
        call esp_rec
        ld (hl),c
        inc hl
        ld (hl),b
        inc hl
        ld a,192                        ; its lines (16, or to the screen's foot)
        sub c
        cp 16
        jr c,esp_blit_n
        ld a,16
esp_blit_n:
        ld (hl),a
        inc hl
        ld (end_left),a
        ex de,hl                        ; DE: the saves
        ld a,c
        ld (end_y),a
        call line_at
        ld a,b
        add a,l
        ld c,a
        adc a,h
        sub c
        ld b,a                          ; BC: the screen
        xor a
        ld (end_odd),a
        ld hl,(end_src)                 ; HL: the masks and pixels
esp_blit_line:
        ld a,(bc)                       ; (saved, then masked and drawn)
        ld (de),a
        inc de
        and (hl)
        inc hl
        or (hl)
        inc hl
        ld (bc),a
        inc bc
        ld a,(bc)
        ld (de),a
        inc de
        and (hl)
        inc hl
        or (hl)
        inc hl
        ld (bc),a
        inc bc
        ld a,(bc)
        ld (de),a
        inc de
        and (hl)
        inc hl
        or (hl)
        inc hl
        ld (bc),a
        ld a,(end_odd)                  ; (its first line: the row again)
        xor 1
        ld (end_odd),a
        jr z,esp_blit_row
        ld a,l
        sub 6
        ld l,a
        jr nc,esp_blit_row
        dec h
esp_blit_row:
        dec bc
        dec bc
        ld a,(end_y)                    ; the next line
        inc a
        ld (end_y),a
        and 7
        jr z,esp_blit_char
        ld a,b
        add a,8
        ld b,a
        jr esp_blit_next
esp_blit_char:
        ld a,c
        add a,80
        ld c,a
        ld a,b
        adc a,-#38
        ld b,a
esp_blit_next:
        ld a,(end_left)
        dec a
        ld (end_left),a
        jr nz,esp_blit_line
        ret

; HL on to line C's (the one after it)
esp_down:
        ld a,c
        and 7
        ld a,h
        jr z,esp_down_char
        add a,8
        ld h,a
        ret
esp_down_char:
        ld a,l
        add a,80
        ld l,a
        ld a,h
        adc a,-#38
        ld h,a
        ret

; HL = A * 5 (DE kept); A * 48; END_SAVE + A * END_RECORD (the record of
; sprite A, its saves: ending.asm's too)
esp_x5:
        push de
        ld l,a
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        pop de
        ret
esp_x48:
        ld l,a
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ret
esp_rec:
        ld l,a
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,de                       ; (51 A)
        ld de,END_SAVE
        add hl,de
        ret
        assert END_RECORD == 51

spr_y:          db 0
spr_x:          db 0
spr_at:         dw 0
spr_rec:        dw 0
scr_spr_n:          db 0                ; sprites drawn
scr_miss:       db 0                ; words without an image (the tests')
blank_img:      ds 20
screen_file:                        ; (the disc's: what follows is set at run time)
spr_tab:        ds 2*SPR_SAVES
        align 64
pmap:           ds 32               ; the pack's pen map
smap:           ds 16               ; the sprites' (pen 0: 1, none)
spr_save        equ SPR_SAVE_AT         ; (screen_pack.asm: block 5)
        assert SPR_SAVES*(3+16*3) <= #600   ; (within the block's 1536 bytes)
screen_end:
        assert screen_end <= #C640
