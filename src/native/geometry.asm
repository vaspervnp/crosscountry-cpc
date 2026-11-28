; The road's geometry, under the names its callers use: the shapes along
; the course (gs_step, a race step's; gs_flat_road, the flat road: the
; race's and the demo's starts, the fork's), the curves and their profiles
; (cv_step, a race step's) and the background's scroll (cv_bg_scroll, a
; race step's: the horizon).  Base 1, with the logic.

        assert prof_buf>>8 == (prof_buf+79)>>8     ; (a profile's bytes by inc l)
        assert v_profile>>8 == v_profile_end>>8                 ; (and its place by dec e)

; --- the shapes ---------------------------------------------------------------
; A race step's: with no sequence running (v_shape_seq 0) the shape list's next
; record (v_shape_list: its distance, a sequence, a byte) once the distance run
; (v_distance) is there: a graphics set (sequence 0: the byte its number), or a
; sequence (the byte its repeats) and its first pair; with one running,
; its next pair 2 on (v_shape_dist), each pair v_shape_repeats times over (v_shape_repeats_left counts).
gs_step:
        ld de,(v_distance)
        ld a,(v_shape_seq)
        and a
        jr nz,gs_running
        ld hl,(v_shape_list)
        ld c,(hl)                   ; BC: the record's distance
        inc hl
        ld b,(hl)
        inc hl
        ld a,e
        sub c
        ld a,d
        sbc a,b
        ret c                       ; (not there yet)
        ld a,(hl)                   ; the sequence (0: a graphics set)
        inc hl
        ld e,(hl)                   ; its repeats, or the set
        inc hl
        ld (v_shape_list),hl
        ld (v_shape_seq),a
        or a
        jr z,gs_graphics
        ld hl,v_shape_repeats
        ld (hl),e
        inc l
        ld (hl),e                   ; (v_shape_repeats_left)
        inc l
        inc bc
        inc bc
        ld (hl),c                   ; (v_shape_dist: the next pair's distance)
        inc l
        ld (hl),b
        add a,a                     ; (its pairs: shape_seqs's word, by
        ld l,a                      ; twice the sequence's low byte)
        ld h,0
        ld bc,shape_seqs
        add hl,bc
        ld c,(hl)
        inc hl
        ld h,(hl)
        ld l,c
        jr gs_pair
gs_graphics:
        ld a,e
        jp tile_script              ; (A the set)
gs_running:
        ld hl,(v_shape_dist)
        ld a,e
        sub l
        ld a,d
        sbc a,h
        ret c
        inc hl
        inc hl
        ld (v_shape_dist),hl
        ld hl,v_shape_repeats_left
        ld a,(hl)
        sub 1
        jr c,gs_again
        ld (hl),a
        ret
gs_again:                           ; (its repeats done: the next pair, the
        dec l                       ; repeats again)
        ld a,(hl)
        inc l
        ld (hl),a
        ld hl,(v_shape_next)
; HL: a pair (the shape, the horizon's row), then the next's shape (#FF:
; the sequence's last)
gs_pair:
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld (v_shape_next),hl
        ld a,(hl)
        inc a
        jr nz,gs_more
        ld (v_shape_seq),a                ; (none running after it)
gs_more:
        ld a,b
        ld (v_horizon_row),a
        ; x across the road off its middle (its low byte past -#30 to #2F)
        ; moved by the old shape's delta less the new's, toward the middle's
        ; side's edge: up with x under 0, else down
        ld b,0
        ld hl,shape_delta
        add hl,bc
        ld a,(v_shape_delta)
        sub (hl)
        ld e,a
        add a,a
        sbc a,a
        ld d,a
        ld a,(hl)
        ld (v_shape_delta),a
        ld a,(v_car_x)
        sub #D0
        cp #60
        ld a,c
        jr c,gs_load
        ld hl,(v_car_x)
        bit 7,h
        jr z,gs_down
        add hl,de
        ld (v_car_x),hl
        jr gs_load
gs_down:
        sbc hl,de                   ; (the carry clear: cp #60's)
        ld (v_car_x),hl
        jr gs_load

; The flat road: shape 0, the horizon's row 4, no sequence running.
gs_flat_road:
        ld hl,shape_recs
        call gs_record
        xor a
        ld (v_shape_seq),a
        ld (v_shape),a
        ld a,4
        ld (v_horizon_row),a
        ld hl,DEPTH_TABLES
        jr gs_depth
; A the shape: its number, its record (16 bytes into v_shape_rows), its depth
; table (natively a copy in depth_buf, v_depth_table its place), a new shape (v_masks_redo)
gs_load:
        ld (v_shape),a
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        push hl
        ld bc,shape_recs
        add hl,bc
        call gs_record
        pop hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        add hl,hl                   ; (96 x the shape)
        ld de,DEPTH_TABLES
        add hl,de
gs_depth:
        ld de,depth_buf
        ld (v_depth_table),de
        ld bc,96
        ld a,DEPTH_CFG
        call stage_load
        ld a,#FF
        ld (v_masks_redo),a
        ret
gs_record:                          ; (HL: a shape's record)
        ld de,v_shape_rows
        repeat 16
        ldi
        rend
        ret

; --- the curves ---------------------------------------------------------------
; A race step's: the physics list's next record (v_physics_list: its distance, the
; way, the sharpness, ...; 4 bytes) once the distance run is there: the
; way (on the fork's other road, v_fork_way, 1 made 2, 2 and up 1, 0 kept),
; the sharpness, the next record's way as it is (v_bend_next_way); then the
; profile: a sequence running (v_profile_seq under 0) its next profile 2 on
; (v_profile_dist), else the profile list's next record (v_profile_list: its distance, a
; sequence; 3 bytes) once there: #FF the course's end (the distance run 0,
; stage 0's lists), else the sequence's first profile.
cv_step:
        ld de,(v_distance)
        ld hl,(v_physics_list)
        ld a,e
        sub (hl)
        inc hl
        ld a,d
        sbc a,(hl)
        jr c,cv_profile
        inc hl
        ld a,(v_fork_way)
        or a
        ld a,(hl)                   ; the way
        jr z,cv_way
        sub 1
        jr z,cv_two
        sbc a,a                     ; (2 and up 1, 0 kept: its borrow)
        inc a
        jr cv_way
cv_two:
        ld a,2
cv_way:
        ld (v_bend),a
        inc hl
        ld a,(hl)
        ld (v_bend_sharpness),a
        inc hl
        ld (v_physics_list),hl
        inc hl
        inc hl
        ld a,(hl)
        ld (v_bend_next_way),a
cv_profile:
        ld a,(v_profile_seq)
        or a
        jp m,cv_running
        ld hl,(v_profile_list)
        ld a,e
        sub (hl)
        inc hl
        ld a,d
        sbc a,(hl)
        ret c
        ld b,(hl)
        dec hl
        ld c,(hl)
        inc bc
        inc bc
        ld (v_profile_dist),bc
        inc hl
        inc hl
        ld a,(hl)                   ; the sequence (bit 7: negated)
        inc hl
        ld (v_profile_list),hl
        ld b,a
        inc a
        jr z,cv_end
        ld a,b                      ; its first profile's place: bank 5's
        and #7F                     ; word at $BEF4 + its low 7 bits
        ld e,a
        ld d,0
        ld hl,BANK_WIN+#3EF4
        add hl,de
        ld de,prof_buf
        push bc
        ld bc,2
        call copy5
        pop bc
        ld a,b
        rlca
        or #FE                      ; (#FE, #FF negated)
        ld (v_profile_seq),a
        ld hl,(prof_buf)
        jr cv_one
cv_end:                             ; (the course's end: the distance run
        ld (v_distance_frac),a                ; 0, stage 0's lists)
        ld h,a
        ld l,a
        ld (v_distance),hl
        ld hl,START_PROFILES
        ld (v_profile_list),hl
        ld hl,START_PHYSICS
        ld (v_physics_list),hl
        ret
cv_running:
        ld hl,(v_profile_dist)
        ld a,e
        sub l
        ld a,d
        sbc a,h
        ret c
        inc hl
        inc hl
        ld (v_profile_dist),hl
        ld hl,(v_profile_next)
; HL: the sequence's next profile (bank 5): #FF its end (v_profile_seq 0), else
; its 80 bytes (bank 5, $8000 on) into v_profile_end down to v_profile, negated with
; v_profile_seq's bit 0
cv_one:
        call peek5
        inc hl
        ld (v_profile_next),hl
        inc a
        jr z,cv_last
        dec a
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        add hl,hl
        add hl,hl                   ; (80 x the profile: its place in bank 5,
        ld de,prof_buf              ; copy5's by its low 14 bits)
        ld bc,80
        call copy5
        ld hl,prof_buf
        ld de,v_profile_end
        ld b,80
        ld a,(v_profile_seq)
        rrca
        jr c,cv_neg
cv_copy:
        ld a,(hl)
        ld (de),a
        inc l
        dec e
        djnz cv_copy
        ret
cv_neg:
        xor a
        sub (hl)
        ld (de),a
        inc l
        dec e
        djnz cv_neg
        ret
cv_last:
        ld (v_profile_seq),a                ; (A 0: none running)
        ret

; --- the background's scroll (the horizon) ------------------------------------
; A race step's: v_bg_scroll_frac (a word) and v_bg_scroll_hi's low 2 bits, 18 bits, plus the
; curve's push v_curve_push (signed); no tiles of it (the display's: not
; taken)
cv_bg_scroll:
        ld de,(v_curve_push)
        ld a,d
        add a,a
        sbc a,a                     ; (its sign's: 0 or -1)
        ld hl,(v_bg_scroll_frac)
        add hl,de
        ld (v_bg_scroll_frac),hl
        ld hl,v_bg_scroll_hi
        adc a,(hl)
        and 3
        ld (hl),a
        ret

; (ours padded to the 539 bytes of course.asm's routines it replaces, so
; that the logic after it, up to engine.asm's page (whose alignment would
; take any bytes saved), stays where it was: roadside.asm's tables each in
; a page, its asserts)
        ds 539-($-gs_step)
