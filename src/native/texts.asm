; The texts over the race: what the logic writes in its name table above
; the native's window, moved under the HUD (line pairs TXT_P0 on: the
; logic's rows 10-11 on pairs 8-15, 13-14 on 18-25), drawn over the sprites
; as the logic has them (their cells have the priority), pen 0 not drawn:
;   the start's lights (cd_lights, v_lights) at the window's left, in the countdown
;       (the start's banner beside them, drawn before them: banner.asm);
;   EXTEND PLAY! (blinking) and the lap's time (v_lap_tiles) while v_lap_shown counts
;       (lap_shown);
;   BONUS POINTS. (its board as wide as EXTEND PLAY!'s, in its place) and
;       the time's bonus (bonus_step, txt_vdp_bonus: v_bonus_seconds, v_bonus_tenths) while v_bonus is set;
;       its line from the logic's column 7 (the tens), "PTS" left out.
; The thin rows (the lap's time, the bonus's line) at full vertical
; resolution as the HUD's, their images from C5 (TXT_C5: opaque, written as
; they are); the others from SPR_IMAGE (rows 0, 2, 4, 6), but a cell past
; its tiles (TXT_IMAGE_END on: TXT_C5's, its rows twice).  The words are
; CROSS COUNTRY's rally dash (tools/native/texts.py, rally.py:
; texts_data.asm, texts_c5.bin; the lights the logic's tiles).  Before the road
; (start_frame's a = 0) what they are now is worked out; if the hidden
; screen showed others (txt_shown) its lines are drawn again first
; (KEY_STALE); after the sprites (a = 2: sprites.asm's hud_text) they are
; drawn, every frame (the road, the horizon and the sprites draw over
; them).

TXT_P0          equ 8               ; (under the HUD)
TXT_P1          equ 26
TXT_C5          equ #4000+#2A80     ; in C5: per tile its image (tools/native/banks.py)
TK_LIGHT       equ 1               ; txt_kind's
TK_LAP         equ 2
TK_EXTEND      equ 3
TK_BONUS       equ 4

; a = 0's: txt_kind, txt_v; the hidden screen's lines again if they changed
txt_check:
        push bc
        ld de,0
        ld a,(snap_state)
        cp COUNTDOWN
        jr nz,txt_check_race
        ld hl,v_lights                 ; the lights: 0, 1 the picture's; 2-4
        call peek1
        sub 1
        jr nc,txt_check_l
        xor a
txt_check_l:
        ld d,a
        ld a,TK_LIGHT
        jr txt_check_got
txt_check_race:
        ld a,(snap_bonus)
        or a
        jr z,txt_check_lap
        ld hl,v_bonus_seconds
        call peek1
        ld d,a
        ld hl,v_bonus_tenths
        call peek1
        ld e,a
        ld a,TK_BONUS
        jr txt_check_got
txt_check_lap:
        ld a,(snap_lap)
        or a
        jr z,txt_check_got
        and 7                       ; (lap_shown: EXTEND PLAY! shown at 4-7)
        cp 4
        ld a,TK_EXTEND
        sbc a,0
txt_check_got:
        ld (txt_kind),a
        ld (txt_v),de
        ld ix,(START_IX)
        ld hl,txt_shown
        ld a,(ix+0)
        cp CRTC_A
        jr z,txt_check_scr
        ld hl,txt_shown+3
txt_check_scr:
        ld a,(txt_kind)
        cp (hl)
        jr nz,txt_check_new
        inc hl
        ld a,e
        cp (hl)
        jr nz,txt_check_new1
        inc hl
        ld a,d
        cp (hl)
        jr z,txt_check_done
        dec hl
txt_check_new1:
        dec hl
txt_check_new:
        ld a,(txt_kind)
        ld (hl),a
        inc hl
        ld (hl),e
        inc hl
        ld (hl),d
        ld hl,road_ln_kmask+TXT_P0
        ld b,TXT_P1-TXT_P0
txt_check_stale:
        ld (hl),KEY_STALE
        inc hl
        djnz txt_check_stale
txt_check_done:
        pop bc
        ret

; a = 2's: the texts on the hidden screen (road_lines)
txt_draw:
        xor a
        ld (txt_full),a
        ld a,(txt_kind)
        dec a
        jr z,txt_draw_lights
        dec a
        jr z,txt_draw_lap
        dec a
        jr z,txt_draw_extend
        dec a
        ret nz
        ld hl,txt_title             ; BONUS POINTS.
        ld a,TXT_P0
        ld de,2*256+15
        call txt_row2
        ld hl,txt_line              ; the time's line, its digits
        ld de,txt_buf
        ld bc,32
        ldir
        ld a,(txt_v+1)              ; (v_bonus_seconds: the seconds, BCD)
        rrca
        rrca
        rrca
        rrca
        and #0F
        ld hl,txt_buf
        call nz,txt_digit
        ld a,(txt_v+1)
        ld hl,txt_buf+1
        call txt_digit
        ld a,(txt_v)                ; (v_bonus_tenths: the tenth)
        ld hl,txt_buf+3
        call txt_digit
        ld a,1
        ld (txt_full),a
        ld hl,txt_buf
        ld a,TXT_P0+10
        ld de,0*256+16
        jr txt_row2
txt_draw_extend:
        ld hl,txt_extend
        ld a,TXT_P0
        ld de,0*256+15
        call txt_row2
txt_draw_lap:
        ld hl,v_lap_tiles                 ; the game's words: their tiles
        ld de,txt_buf
        ld b,11
txt_draw_lap_w:
        call peek1
        ld (de),a
        inc hl
        inc hl
        inc de
        djnz txt_draw_lap_w
        ld a,1
        ld (txt_full),a
        ld hl,txt_buf
        ld a,TXT_P0+10
        ld de,8*256+11
        jr txt_row
txt_draw_lights:
        ld a,(txt_v+1)              ; its set: 8 cells
        add a,a
        add a,a
        add a,a
        ld l,a
        ld h,0
        ld de,txt_lights
        add hl,de
        ld a,TXT_P0
        ld de,0*256+2
        call txt_row2
        ld a,TXT_P0+8
        ld de,0*256+2
        jr txt_row2

; digit a (low nibble) at hl, its bottom 16 cells after (its tiles: top
; TXT_FONT + 2 a, bottom the next)
txt_digit:
        and #0F
        add a,a
        add a,TXT_FONT
        ld (hl),a
        ld de,16
        add hl,de
        inc a
        ld (hl),a
        ret

; two rows (the second's cells after the first's): pairs a, a + 4
txt_row2:
        push af
        push de
        call txt_row
        pop de
        pop af
        add a,4

; a row of e cells from hl at pair a, byte d; hl after them
txt_row:
        ld (txt_pair),a
        ld b,e
        ld e,d
txt_row_cell:
        ld a,(hl)
        inc hl
        or a
        jr z,txt_row_next
        push hl
        push bc
        push de
        call txt_cell
        pop de
        pop bc
        pop hl
txt_row_next:
        ld a,e
        add a,4
        ld e,a
        djnz txt_row_cell
        ret

; cell a (texts_data.asm's) at pair txt_pair, byte e: its 4 pairs
txt_cell:
        ld c,a
        ld a,(txt_full)
        or a
        ld a,c
        jp nz,txt_cell_full
        cp TXT_IMAGE_END            ; (past the sprite image: TXT_C5's)
        jp nc,txt_cell_full
        ld c,0                      ; (flipped: #FF)
        cp #40
        jr nc,txt_cell_plain
        add a,#80
        dec c
txt_cell_plain:
        ld hl,SPR_IMAGE
        push de
        ld e,a
        ld d,0
        ex de,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,de
        ex de,hl                    ; de -> its image
        pop hl
        ld a,l
        ld (txt_cell_x+1),a
        ld a,c
        ld (txt_cell_flip+1),a
        ld a,(txt_pair)
        ld b,4
txt_cell_line:
        push bc
        push af
        ld l,a                      ; the line's address + the byte
        ld h,0
        add hl,hl
        ld bc,(road_lines)
        add hl,bc
        ld a,(hl)
        inc hl
        ld h,(hl)
txt_cell_x:
        add a,0
        ld l,a                      ; (no line crosses a page)
        ld b,car_mask>>8
txt_cell_flip:
        ld a,0
        or a
        jr nz,txt_cell_rev
        ld xl,4
txt_cell_fwd:
        ld a,(de)
        or a
        jr z,txt_cell_fwd_n         ; (none of it)
        ld c,a
        ld a,(bc)                   ; what it leaves
        and (hl)
        or c
        ROAD_PUT2
txt_cell_fwd_n:
        inc de
        inc l
        dec xl
        jr nz,txt_cell_fwd
        jr txt_cell_next
txt_cell_rev:
        inc de
        inc de
        inc de
        ld xl,4
txt_cell_rev_b:
        ld a,(de)
        or a
        jr z,txt_cell_rev_n
        ld c,a                      ; its pixels swapped
        rlca
        and #AA
        ld b,a
        ld a,c
        rrca
        and #55
        or b
        ld c,a
        ld b,car_mask>>8
        ld a,(bc)
        and (hl)
        or c
        ROAD_PUT2
txt_cell_rev_n:
        dec de
        inc l
        dec xl
        jr nz,txt_cell_rev_b
        ld a,e                      ; (the next row's: + 5)
        add a,5
        ld e,a
        adc a,d
        sub e
        ld d,a
txt_cell_next:
        pop af
        inc a
        pop bc
        dec b
        jp nz,txt_cell_line
        ret

; a full one (texts_c5.bin's): tile a at pair txt_pair, byte e, its 8 rows
; on 4 pairs, two scanlines each
txt_cell_full:
        push de
        sub TXT_FULL0
        ld l,a
        ld h,0
        ld de,TXT_C5                ; its image's number
        add hl,de
        ld de,txt_img
        ld bc,1
        call txt_fetch
        ld a,(txt_img)
        inc a
        jr z,txt_cell_none          ; (#FF: none)
        dec a
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,TXT_C5+64
        add hl,de
        ld de,txt_img
        ld bc,32
        call txt_fetch
        pop hl
        ld a,l
        ld (txt_full_x+1),a
        ld de,txt_img
        ld a,(txt_pair)
        ld b,4
txt_full_line:
        push bc
        push af
        ld l,a
        ld h,0
        add hl,hl
        ld bc,(road_lines)
        add hl,bc
        ld a,(hl)
        inc hl
        ld h,(hl)
txt_full_x:
        add a,0
        ld l,a
        call txt_full_row           ; (scanlines 0, 1)
        ld a,l
        sub 4
        ld l,a
        set 4,h
        call txt_full_row           ; (2, 3)
        pop af
        inc a
        pop bc
        djnz txt_full_line
        ret
txt_cell_none:
        pop de
        ret
txt_full_row:                       ; (opaque: as they are, texts.py)
        repeat 4
        ld a,(de)
        ld (hl),a
        set 3,h
        ld (hl),a
        res 3,h
        inc de
        inc l
        rend
        ret

; bc bytes from C5's hl to de
txt_fetch:
        ld a,#C5
        ld (fetch_cfg),a
        call fetch4
        ld a,#C4
        ld (fetch_cfg),a
        ret

txt_buf         equ prof_buf        ; (the logic's, between its steps: 32
txt_kind        equ prof_buf+32     ; bytes, then the frame's kind, its
txt_v           equ prof_buf+33     ; values (lights: its set high; bonus:
txt_pair        equ prof_buf+35     ; v_bonus_seconds high, v_bonus_tenths low), a full row's
txt_full        equ prof_buf+36     ; (else from SPR_IMAGE), a full cell's
txt_img         equ prof_buf+40     ; image)
txt_shown       equ HZ_T+#800+54    ; per screen (A, B): kind, txt_v (T1's
                                    ; spare bytes: horizon.asm)
        include "texts_data.asm"
