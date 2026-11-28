; The scroll table and the row masks, ours, written to their specs, in
; base 1 with the logic, under the names their callers use: tb_build (a
; race step's scroll table, with what only it calls, the profile the other
; way, and the fork's both roads, tb_fork: race.asm race_loop and
; course_loop) and rm_build (the row masks: the same).  course.asm includes
; it in its routines' place, padded to their bytes (SCROLL_PAD, COURSE_PAD
; with the race loop), so that base 1 after it stays in place.  It calls
; the arithmetic's math_mul16_by_signed (math.asm).

        assert (v_profile & #FF) == 0           ; (a line's profile byte by C alone)

; tb_build: per line of the shape (v_shape_lines of them, from v_shape_scroll on, a word
; each): its sum, x across the road (v_car_x_drawn) times the shape's slope
; (v_shape_slope), the product's bits 8-31, line by line (a line's the sum after
; it), its bits 8-23 plus the line's profile byte (v_profile on: a byte a
; line, a byte more where v_shape_profile_frac plus v_shape_profile_step so far carries); on the other
; road (v_fork_way not 0) the profile the other way (its bytes negated); on the
; fork's straight (v_fork 1, 2) a table for each road, v_shape_scroll's and the page
; after it's, each from the sum and the profile's start, the lines in
; turn as it is and the other way (the second table's the other way first)
tb_build:
        ld hl,(v_fork)               ; (L the stage's part, H the side)
        ld a,l
        dec a
        cp 2
        jr c,tb_fork
        ld a,h
        or a
        jr nz,tb_other
        call tb_set
        jp nc,tb_aa                 ; (an odd count: its last pair's
        jp tb_aa2                   ; second line first)
tb_other:
        call tb_set
        jp nc,tb_bb
        jp tb_bb2
tb_fork:
        call tb_set
        call tb_ab
        exx
        ld bc,(v_shape_scroll)               ; the other road's: the next page
        inc b
        exx
        call tb_go
        jp tb_ba

; the sum's step: the product's bits 16-31 (DE') and 8-15 (IXH); the table
; (BC') v_shape_scroll; then tb_go
tb_set:
        ld de,(v_shape_slope)
        ld bc,(v_car_x_drawn)
        call math_mul16_by_signed                  ; DE:HL the product
        ld a,h
        ld ixh,a
        push de
        exx
        pop de
        ld bc,(v_shape_scroll)
        exx
; a table's start: the sum 0 (its bits 8-23 in HL' less #80: the profile's
; byte as unsigned by xor #80; bits 0-7 in A'), the profile's place 0 and
; its fraction v_shape_profile_frac (HL), its step a byte and v_shape_profile_step (DE), the line pairs
; (IXL: v_shape_lines 0 for 256 lines); CF an odd count
tb_go:
        exx
        ld hl,#FF80
        exx
        xor a
        ex af,af'
        ld de,(v_shape_profile_step)
        ld l,d
        ld h,0
        ld d,1
        ld b,v_profile>>8
        ld a,(v_shape_lines)
        ld c,a
        dec a
        srl a
        inc a
        ld ixl,a
        ld a,c
        rra
        ret

; the line pairs: aa the profile as it is, bb the other way, ab and ba in
; turn; a line: the profile's byte (A, by C its place's whole part), its
; place on (HL by DE), then in the shadow set the sum on (A' by IXH, HL' by
; DE' and A's carry), the byte as unsigned plus the sum's low byte, its
; carry into the high byte, into the table (BC')
tb_aa:
        ld c,h
        ld a,(bc)
        add hl,de
        exx
        ex af,af'
        add a,ixh
        adc hl,de
        ex af,af'
        xor #80
        add a,l
        ld (bc),a
        inc c
        ld a,h
        adc a,0
        ld (bc),a
        inc c
        exx
tb_aa2:
        ld c,h
        ld a,(bc)
        add hl,de
        exx
        ex af,af'
        add a,ixh
        adc hl,de
        ex af,af'
        xor #80
        add a,l
        ld (bc),a
        inc c
        ld a,h
        adc a,0
        ld (bc),a
        inc c
        exx
        dec ixl
        jp nz,tb_aa
        ret
tb_bb:
        ld c,h
        ld a,(bc)
        add hl,de
        exx
        ex af,af'
        add a,ixh
        adc hl,de
        ex af,af'
        cpl                         ; (the byte negated, unsigned: #81 less
        add a,#81                   ; it, less 1)
        add a,l
        ld (bc),a
        inc c
        ld a,h
        adc a,0
        ld (bc),a
        inc c
        exx
tb_bb2:
        ld c,h
        ld a,(bc)
        add hl,de
        exx
        ex af,af'
        add a,ixh
        adc hl,de
        ex af,af'
        cpl
        add a,#81
        add a,l
        ld (bc),a
        inc c
        ld a,h
        adc a,0
        ld (bc),a
        inc c
        exx
        dec ixl
        jp nz,tb_bb
        ret
tb_ab:
        ld c,h
        ld a,(bc)
        add hl,de
        exx
        ex af,af'
        add a,ixh
        adc hl,de
        ex af,af'
        xor #80
        add a,l
        ld (bc),a
        inc c
        ld a,h
        adc a,0
        ld (bc),a
        inc c
        exx
        ld c,h
        ld a,(bc)
        add hl,de
        exx
        ex af,af'
        add a,ixh
        adc hl,de
        ex af,af'
        cpl
        add a,#81
        add a,l
        ld (bc),a
        inc c
        ld a,h
        adc a,0
        ld (bc),a
        inc c
        exx
        dec ixl
        jp nz,tb_ab
        ret
tb_ba:
        ld c,h
        ld a,(bc)
        add hl,de
        exx
        ex af,af'
        add a,ixh
        adc hl,de
        ex af,af'
        cpl
        add a,#81
        add a,l
        ld (bc),a
        inc c
        ld a,h
        adc a,0
        ld (bc),a
        inc c
        exx
        ld c,h
        ld a,(bc)
        add hl,de
        exx
        ex af,af'
        add a,ixh
        adc hl,de
        ex af,af'
        xor #80
        add a,l
        ld (bc),a
        inc c
        ld a,h
        adc a,0
        ld (bc),a
        inc c
        exx
        dec ixl
        jp nz,tb_ba
        ret

; rm_build: the row masks: per row of the shape (v_shape_rows of them, their records
; from v_shape_masks on, 16 bytes apart in its page), mask_rows' 2 bytes, the
; record's +8 bits 3-7 (the bytes masked, two a step) and its +9 bit 7
; (the side); on a new shape (v_masks_redo not 0: 0 then) every row and the rest
; of the 16 #FF; else every row on the fork's shapes (v_shape #13 on), the
; last 9 on the others'
rm_build:
        ld iy,(v_shape_masks)
        ld hl,mask_rows
        ld a,(v_shape_rows)
        ld b,a
        ld a,(v_masks_redo)
        or a
        jr nz,rm_new
        ld a,(v_shape)
        cp #13
        jr nc,rm_rows
        ld a,b
        sub 9                       ; (the rows before the last 9: as they
        jr c,rm_rows                ; were)
        jr z,rm_rows
        ld b,9
        ld c,a
        add a,a
        add a,l
        ld l,a
        ld a,c
        rlca
        rlca
        rlca
        rlca
        add a,iyl
        ld iyl,a
rm_rows:
        ld a,(iy+8)
        and #F8
        rrca
        rrca
        ld (hl),a
        inc l
        ld a,(iy+9)
        and #80
        ld (hl),a
        inc l
        ld a,#10                    ; (the next row's record: IY's low byte
        add a,iyl                   ; 16 on, its high byte as it was)
        ld iyl,a
        djnz rm_rows
        ret
rm_new:
        xor a
        ld (v_masks_redo),a
        ld a,16
        sub b
        push af
        call rm_rows
        pop bc
        inc b
        dec b
        ret z
        ld a,#FF
rm_none:
        ld (hl),a
        inc l
        ld (hl),a
        inc l
        djnz rm_none
        ret
