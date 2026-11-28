; The projection and the depth lists, our own: an object's place on the screen
; by its depth through the shape's depth table (pr_car3, pr_car4: the
; traffic's; pr_roadside_left, pr_roadside_right: the roadside objects'), the
; depth lists the objects to draw go into (pl_add) and their sprites from
; them, near to far (pl_sprites), each written to its spec, under the names
; their callers use.  The variables are the logic's, in their pages
; (ram_vars.asm): the depth table v_depth_table points into (the native's
; copy, depth_buf), the scroll table's page v_scroll_table, the lists'
; $CE00-$D0FF.  In base 1 with the logic (logic.asm); the sprite output,
; sat_out, is base 0's (sprite_out.asm).

; --- the places --------------------------------------------------------------------
; each: its depth's two bytes (v_depth_table + 2 x +10: natively depth_buf, the
; shape's table's copy, course.asm's, in a page: asserted), its row, y,
; and a scale (the traffic's) or an offset (the roadside's); the row's middle the scroll table's word for row y - 1
; (v_scroll_table + 2 x (y - 1), in its page); +2 (x's low) and +3 (its high) the
; place: a high byte not 0, off the screen.  Off: back from the caller (its
; return popped), the object not drawn

; pr_car3 (the first car's, tc3_step's) and pr_car4 (the second's, tc4_step's): the
; row with bit 0 clear 0, off; else y that + 1 (pr_car4: + 0), +4 y, and x the row's
; middle + #80 less bits 8-23 of x (+6, +7) x (the scale, signed, less #7F:
; math_mul16_signed's)
pr_car3:
        ld a,(iy+10)
        add a,a
        ld hl,(v_depth_table)
        add a,l
        ld l,a                      ; HL: its depth's two bytes
        ld a,(hl)
        and #FE
        jr z,pr_off
        inc a
        jr pr_car
pr_car4:
        ld a,(iy+10)
        add a,a
        ld hl,(v_depth_table)
        add a,l
        ld l,a                      ; HL: its depth's two bytes
        ld a,(hl)
        and #FE
        jr z,pr_off
pr_car: ld (iy+4),a
        inc l
        ld c,(hl)                   ; the scale
        dec a
        add a,a
        ld l,a
        ld h,v_scroll_table>>8
        ld a,(hl)
        inc l
        ld h,(hl)
        ld l,a
        push hl                     ; (the row's middle)
        ld a,c
        sub #7F
        ld e,a
        add a,#FF
        sbc a,a
        ld d,a                      ; DE: the scale less #7F (-255 to 0: #FF but for 0)
        ld c,(iy+6)
        ld b,(iy+7)                 ; BC: x
        call math_mul16_signed                  ; DE:HL the product
        ld l,h
        ld h,e
        ex de,hl                    ; DE: its bits 8-23
        pop hl
        ld bc,#80
        add hl,bc
        or a
        sbc hl,de                   ; the middle + #80 less them
pr_put: ld (iy+2),l
        ld (iy+3),h
        ld a,h
        or a
        ret z
pr_off: pop hl                      ; (the caller's return: off the screen)
        ret
        assert (depth_buf&#FF)+96 <= #100       ; (its depths' bytes by L's add alone)

; pr_roadside_left (the left's: ro_sign_left's, ro_grid_left's) and pr_roadside_right (the right's: ro_sign_right's,
; ro_grid_right's): y the row; 0, off; else +4 y, and x the row's middle + the
; offset, signed (pr_roadside_right: + its negative as a byte, #100 more where that is
; under #80: the offset #80, + #80)
pr_roadside_left:
        ld a,(iy+10)
        add a,a
        ld hl,(v_depth_table)
        add a,l
        ld l,a                      ; HL: its depth's two bytes
        ld a,(hl)
        or a
        jr z,pr_off
        ld (iy+4),a
        inc l
        ld c,(hl)                   ; the offset
        dec a
        add a,a
        ld l,a
        ld h,v_scroll_table>>8
        ld a,(hl)
        inc l
        ld h,(hl)
        ld l,a                      ; HL: the row's middle
        ld a,c
        rla
        sbc a,a
        ld b,a                      ; BC: the offset, signed
        add hl,bc
        jr pr_put
pr_roadside_right:
        ld a,(iy+10)
        add a,a
        ld hl,(v_depth_table)
        add a,l
        ld l,a                      ; HL: its depth's two bytes
        ld a,(hl)
        or a
        jr z,pr_off
        ld (iy+4),a
        dec a
        add a,a
        ld e,a                      ; (the row's word's place, low)
        inc l
        xor a
        sub (hl)
        ld c,a                      ; C: the offset's negative, a byte
        ld b,1
        jp p,pr_r_hi
        dec b                       ; (from #80: no #100)
pr_r_hi:
        ld l,e
        ld h,v_scroll_table>>8
        ld a,(hl)
        inc l
        ld h,(hl)
        ld l,a
        add hl,bc
        jr pr_put

; --- the depth lists ---------------------------------------------------------------
; pl_add (the objects' steps': an object to draw): its depth (+10) #30 up,
; none; else its list (v_depth_lists + 16 x the depth: a count, then at +2, +4, ...
; +14 the slots' places): the count 7 up, none (full); else the count one
; more, IY the new last
pl_add:
        ld a,(iy+10)
        cp #30
        ret nc
        rrca
        rrca
        rrca
        rrca                        ; (16 x the depth, its nibbles turned)
        ld l,a
        and #0F
        add a,v_depth_lists>>8
        ld h,a
        ld a,l
        and #F0
        ld l,a                      ; HL: the list
        ld a,(hl)
        cp 7
        ret nc
        inc (hl)
        inc a
        add a,a
        add a,l
        ld l,a                      ; its new last's place
        ld a,iyl
        ld (hl),a
        inc l
        ld a,iyh
        ld (hl),a
        ret
        assert (v_depth_lists&#FF) == 0     ; (the lists 16 bytes each, from a page)

; pl_sprites (the race loop's, the start's, the demo's): each list from depth #2F
; down to 0, its slots from the last put in to the first, the count one less
; each: that slot's sprites (sat_out); then the sprite
; table's end, #D0 at v_sat_y_next.  Two lists a turn
pl_sprites:
        ld hl,v_depth_lists_last                 ; (the last depth's list)
        ld de,-#10
        ld b,#18
        xor a
pl_turn:
        cp (hl)
        call nz,pl_draw
        add hl,de
        cp (hl)
        call nz,pl_draw
        add hl,de
        djnz pl_turn
        ld hl,(v_sat_y_next)
        ld (hl),#D0
        ret
        assert v_depth_lists_last == v_depth_lists+#2F*#10

; a list's slots, its count (not 0) one less each, from its last: their
; sprites; A 0, DE -#10 again
pl_draw:
        ld a,(hl)
        dec (hl)
        push hl
        push bc
        add a,a
        add a,l
        ld l,a                      ; its last's place
        ld a,(hl)
        inc l
        ld h,(hl)
        ld iyl,a
        ld a,h
        ld iyh,a                    ; IY: the slot
        call sat_out
        pop bc
        pop hl
        ld a,(hl)
        or a
        jr nz,pl_draw
        ld de,-#10
        ret
