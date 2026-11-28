; The steering and the distance, our own: a race step's (st_steer: the race
; loop's, once a frame, race.asm race_loop), the steering's target and the
; lean, the car across the road, the distance run, the bends' pulls, the
; horizon's scroll back, a bump's push, off the road, the road's edges, the
; squeal, the points, the fork's steering and a crash's end; the demo's drive
; (st_demo_drive) among them.  Each written to its spec, under the name its
; caller uses.  The variables are the logic's, in their pages (ram_vars.asm);
; the sand's table, st_sand, the course set's (roadc.py's offroad: rehost.py
; writes it into logic_code.asm).  In base 1 with the logic (logic.asm, after
; engine.asm).

; --- a race step ---------------------------------------------------------------------
st_steer:
; the steering's target: the fork's on its gate's sand (v_fork_steer, v_off_road 2),
; else none in a crash, else the pad's (bit 3 right over bit 2 left; the
; paddle out: v_paddle 0 natively)
        ld a,(v_fork_steer)
        or a
        jr z,st_pad
        ld a,(v_off_road)
        cp 2
        jr nz,st_pad
        ld a,(v_car_x_hi)
        call st_side
        jr st_target
st_pad:
        ld hl,0
        ld a,(v_crash)
        or a
        jr nz,st_target
        ld a,(v_pad)
        ld l,#7F
        bit 3,a
        jr nz,st_target
        ld l,h
        and 4
        jr z,st_target
        ld hl,#FF81
st_target:
        ld a,(v_demo_steer)
        or a
        ld (v_steer_target),hl
        call nz,st_demo_drive               ; (the demo's: HL its target)
; the lean (v_steer_lean) toward it, #40 a step at most (by the difference's
; low byte alone)
        ld bc,(v_steer_lean)
        or a
        sbc hl,bc
        ld a,h
        rla
        ld a,l
        jr c,st_lean_under
        cp #40
        jr c,st_leaned
        ld hl,#0040
        jr st_leaned
st_lean_under:
        add a,#40
        jr c,st_leaned
        ld hl,#FFC0
st_leaned:
        add hl,bc
        ld (v_steer_lean),hl
; with the goal's bonus shown, the bends' pull's target 0 and no more
        ld a,(v_bonus)
        or a
        jp nz,st_ease0
; the car across the road (moving): x less b / 8 + b / 32, b the lean;
; on the road under #80 the lean times the speed (math_mul16_by_signed's), its bits
; 16-23 and 7-14; past #93 in a bend sharper than #40 b times #24C0 less
; (the speed less #93) times (#40 less the bend), / #24C0 (math_div16_signed's)
        ld bc,(v_speed)
        ld a,b
        or c
        jr z,st_run
        ld a,(v_off_road)
        or b
        jr nz,st_lean_b
        bit 7,c
        jr nz,st_lean_b
        ld d,b
        ld e,c
        ld b,h
        ld c,l
        call math_mul16_by_signed
        add hl,hl
        ld c,h
        ld b,e
        jr st_bend_share
st_lean_b:
        ld b,h
        ld c,l
st_bend_share:
        ld a,(v_bend_sharpness)
        dec a
        cp #3F
        jr nc,st_across             ; (no bend, or #40 up)
        ld hl,(v_speed)
        ld de,-#94
        add hl,de
        jr nc,st_across             ; (under #94)
        inc hl
        push bc
        cpl
        and #3F
        ld c,a
        ld b,0                      ; (#40 less the bend)
        ex de,hl
        call math_mul16
        ld a,#C0                    ; (#24C0 less its low 16 bits)
        sub l
        ld e,a
        ld a,#24
        sbc a,h
        ld d,a
        pop bc
        call math_mul16_by_signed
        ld a,h
        ld c,l
        ex de,hl
        ld de,#24C0
        call math_div16_signed
        ld b,d
        ld c,e
st_across:
        ld a,c                      ; b / 8
        sra b
        rra
        sra b
        rra
        sra b
        rra
        ld c,a
        ld h,b
        sra h                       ; / 32
        rra
        sra h
        rra
        ld l,a
        add hl,bc
        ex de,hl
        ld hl,(v_car_x)
        or a
        sbc hl,de
        ld (v_car_x),hl
; the distance run ($C1A8-$C1AA, 24 bits): the speed times f, bits 8-23;
; f #280 off the bends, in a bend #280 times the bend plus x / 32 (to the
; bend's outside) over the bend (math_div16's)
st_run:
        ld a,(v_bend)
        or a
        jr nz,st_bend
        ld hl,(v_speed)               ; (2.5 times: #280's bits 8-23)
        ld d,h
        ld e,l
        add hl,hl
        srl d
        rr e
        add hl,de
        jr st_step
st_bend:
        ld hl,(v_car_x)
        cp 2
        jr z,st_outside
        xor a                       ; (bend 1: the other way)
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
st_outside:
        ld a,l
        sra h
        rra
        sra h
        rra
        sra h
        rra
        sra h
        rra
        sra h
        rra
        ld l,a
        ld a,(v_bend_sharpness)
        add a,l
        ld c,a
        ld a,h
        adc a,0
        ld b,a
        ld de,#0280
        call math_mul16
        ld a,h
        ld c,l
        ex de,hl
        ld de,(v_bend_sharpness)
        ld d,0
        call math_div16                  ; (f)
        ld b,d
        ld c,e
        ld de,(v_speed)
        call math_mul16
        ld l,h
        ld h,e
st_step:                            ; HL the step
        ex de,hl
        ld hl,(v_distance_frac)
        add hl,de
        ld (v_distance_frac),hl
        jr nc,st_ran
        ld hl,v_distance_hi
        inc (hl)
st_ran:
        ld a,(v_bend)
        or a
        jr z,st_straight
; the bends' pulls: x's (the target) the speed times #443 over the bend
; (#7F at most) less 1, / ST_PUSH_DIV (math_div16_signed's; the course
; set's physics.txt's: physics_data.asm); on the horizon (v_curve_push)
; the step times #A2 over the bend; bend 2 the other way
        push de                     ; (the step)
        ld a,(v_bend_sharpness)
        bit 7,a
        jr z,st_sharp
        ld a,#7F
st_sharp:
        ld hl,#0443
        ld e,a
        call math_div8
        dec hl
        ld b,h
        ld c,l
        ld de,(v_speed)
        call math_mul16
        ld a,h
        ld c,l
        ex de,hl
        ld de,ST_PUSH_DIV
        call math_div16_signed
        call st_way
        pop hl
        push de                     ; (the pull's target)
        ex de,hl
        ld bc,#00A2
        call math_mul16
        ld a,h
        ld c,l
        ex de,hl
        ld de,(v_bend_sharpness)
        ld d,0
        call math_div16
        call st_way
        ld (v_curve_push),de
        pop de
        jr st_ease
; off the bends, the horizon's scroll back (v_bend_next_way #FF): v_bg_scroll less 7, 10
; bits, by 2 toward 0 (from #200 up, on to #400), then 7 on; there (its
; low byte #FE-#01), v_bg_scroll_frac and v_bend_next_way 0, v_bg_scroll 7
st_straight:
        ld h,a
        ld l,a
        ld (v_curve_push),hl
        ld a,(v_bend_next_way)
        inc a
        jr nz,st_ease0
        ld hl,(v_bg_scroll)
        ld de,-7
        add hl,de
        ld de,2
        bit 1,h
        jr nz,st_back
        ld de,-2
st_back:
        add hl,de
        ld a,h
        and 3
        ld h,a
        ld a,l
        add a,2
        cp 4
        jr c,st_home
        ld de,7
        add hl,de
        ld (v_bg_scroll),hl
        jr st_ease0
st_home:
        xor a
        ld (v_bg_scroll_frac),a
        ld (v_bend_next_way),a
        ld hl,7
        ld (v_bg_scroll),hl
st_ease0:
        ld de,0
; the bends' pull on x (v_bend_pull) toward DE, ST_EASE_BY a step at most (its
; difference's low byte alone; the set's), and x by it
st_ease:
        ld bc,(v_bend_pull)
        ex de,hl
        or a
        sbc hl,bc
        ld a,h
        rla
        ld a,l
        jr c,st_ease_under
        cp ST_EASE_BY
        jr c,st_eased
        ld hl,ST_EASE_BY
        jr st_eased
st_ease_under:
        add a,ST_EASE_BY
        jr c,st_eased
        ld hl,ST_EASE_DOWN
st_eased:
        add hl,bc
        ld (v_bend_pull),hl
        ld de,(v_car_x)
        add hl,de
; a bump's push (v_bump_steps steps of v_bump_push)
        ld a,(v_bump_steps)
        or a
        jr z,st_pushed
        dec a
        ld (v_bump_steps),a
        ld de,(v_bump_push)
        add hl,de
st_pushed:
; off the road (v_off_road): |x|'s low byte past the shape's sand's edge 1,
; past its second 2 (shapes #12 up their own, the others #12's); the
; sound's #88 off it, but in a crash or standing
        ld a,h
        add a,a
        ld a,l
        jr nc,st_side_x
        neg
st_side_x:
        ld c,a
        ld a,(v_shape)
        sub #12
        jr nc,st_shape
        xor a
st_shape:
        add a,a
        add a,st_sand&#FF
        ld e,a
        adc a,st_sand>>8
        sub e
        ld d,a
        ld b,0
        ld a,c
        ex de,hl
        cp (hl)
        jr c,st_sanded
        inc b
        inc hl
        cp (hl)
        jr c,st_sanded
        inc b
st_sanded:
        ex de,hl
        ld a,b
        ld (v_off_road),a
        or a
        jr z,st_edges
        ld a,(v_crash)
        or a
        jr nz,st_edges
        ld de,(v_speed)
        ld a,d
        or e
        jr z,st_edges
        ld a,#88
        ld (v_sound_cmd),a
; the road's edges: x -#C8 to #C8
st_edges:
        bit 7,h
        jr nz,st_x_left
        ld a,l
        sub #C8
        ld a,h
        sbc a,0
        jr c,st_x
        ld hl,#00C8
        jr st_x
st_x_left:
        ld a,l
        sub #38
        ld a,h
        sbc a,#FF
        jr nc,st_x
        ld hl,#FF38
st_x:
        ld (v_car_x),hl
; the squeal (v_squeal the bend, the sound's #87 but in a crash): in a bend,
; the target's low byte #20 from 0 either way, x moved the target's way,
; not the bend's (1 under, 2 up)
        ld de,(v_squeal_x)
        ld (v_squeal_x),hl
        ld a,(v_bend)
        or a
        jr z,st_points
        ld a,(v_steer_target)
        ld c,a
        sub #20
        cp #C1
        jr nc,st_points
        ld a,h                      ; x and the one before, signed
        xor #80
        ld h,a
        ld a,d
        xor #80
        ld d,a
        or a
        sbc hl,de
        jr z,st_points
        ld a,c
        jr c,st_moved_under
        add a,a
        jr c,st_points
        ld a,2
        jr st_squeal
st_moved_under:
        add a,a
        jr nc,st_points
        ld a,1
st_squeal:
        ld hl,v_bend
        cp (hl)
        jr z,st_points
        ld a,(hl)
        ld (v_squeal),a
        ld a,(v_crash)
        or a
        jr nz,st_points
        ld a,#87
        ld (v_sound_cmd),a
; the points on the road: the speed's bits 4-9 x 4, less 4 (score_add's)
st_points:
        ld a,(v_off_road)
        or a
        jr nz,st_fork
        ld hl,(v_speed)
        ld a,l
        srl h
        rra
        srl h
        rra
        and #FC
        jr z,st_fork
        sub 4
        call score_add
; the fork's steering (v_fork_steer 1): off when x a step before (v_car_x_drawn), 8 on
; toward x, is past it or at it (by the signs)
st_fork:
        ld a,(v_fork_steer)
        dec a
        jr nz,st_crash
        ld hl,(v_car_x)
        ld de,(v_car_x_drawn)
        or a
        sbc hl,de
        ld c,h
        ld hl,8
        bit 7,c
        jr z,st_fork_y
        ld hl,-8
st_fork_y:
        add hl,de
        ld de,(v_car_x)
        or a
        sbc hl,de
        ld a,h
        xor c
        jp m,st_crash
        xor a
        ld (v_fork_steer),a
; a crash's end (the car's object driving, v_car_object 2): x 8 a step toward 0;
; at it, or past it, x 0, the crash over (v_crash, v_under_way 0), the car's object
; 1, its waits (v_crash_wait, v_crash_wait_steps) #1E
st_crash:
        ld hl,(v_car_x)
        ld a,(v_car_object)
        cp 2
        jr nz,st_y
        ld a,(v_crash)
        or a
        jr z,st_y
        call st_middle
        jr c,st_cr_end
        ld (v_car_x),hl
st_y:
        ld (v_car_x_drawn),hl               ; (x, the fork's next)
        ret
st_cr_end:
        ld a,#1E
        ld (v_crash_wait_steps),a
        ld (v_crash_wait),a
        ld a,1
        ld (v_car_object),a
        xor a
        ld (v_under_way),a
        ld (v_crash),a
        ld h,a
        ld l,a
        ld (v_car_x),hl
        ld (v_car_x_drawn),hl
        ret

; --- helpers -------------------------------------------------------------------------
; st_middle: HL (x) 8 nearer 0; carry: at it or past it (its sign turned)
st_middle:
        ld c,h
        ld de,8
        bit 7,h
        jr nz,st_mid
        ld de,-8
st_mid:
        add hl,de
        ld a,h
        xor c
        rla
        ret

; st_side: HL #007F with A 0 (x's high byte: x 0-#FF), else #FF81
st_side:
        or a
        ld hl,#007F
        ret z
        ld hl,#FF81
        ret

; st_way: DE negated in bend 2
st_way:
        ld a,(v_bend)
        cp 2
        ret nz
        xor a
        sub e
        ld e,a
        sbc a,a
        sub d
        ld d,a
        ret

; --- the demo's drive ----------------------------------------------------------------
; st_demo_drive: v_demo_glide 2 up, x glides to 0 by 8 a step, then 1: at 1 x 0; the
; target 0.  At 0, off the road toward the middle (st_side), on it the
; next bend's way within 6 of its start (#30 off the bends; the next's
; direction, if any), else this one's: 1 to -#60, 2 to #60, none to 0;
; x short of it #FF81 (to -#60: none), past it none (#007F); halved off
; the bends, none within 15.  HL the target (v_steer_target)
st_demo_drive:
        ld a,(v_demo_glide)
        or a
        jp nz,st_dg
        ld a,(v_off_road)
        or a
        jr z,st_dd_road
        ld a,(v_car_x_hi)
        call st_side
        ld (v_steer_target),hl
        ret
st_dd_road:
        ld hl,(v_physics_list)               ; (the next bend's start: its direction read
        ld a,(hl)                   ; again only within its distance)
        inc hl
        ld h,(hl)
        ld l,a
        ld bc,-6
        ld a,(v_bend)
        or a
        jr nz,st_dd_near
        ld bc,-#30
st_dd_near:
        add hl,bc
        ld bc,(v_distance)
        or a
        sbc hl,bc
        jr nc,st_dd_way
        ld hl,(v_physics_list)
        inc hl
        inc hl
        ld a,(hl)
        or a
        jr nz,st_dd_way
        ld a,(v_bend)
st_dd_way:                          ; A the way: 1 to -#60, 2 to #60, else 0
        ld de,(v_car_x)
        dec a
        jr z,st_dd_1
        ld hl,#0060
        dec a
        jr z,st_dd_2
        ld l,h
st_dd_2:                            ; (to #60 or 0: short of it #FF81, past none)
        or a
        sbc hl,de                   ; d: the target less x
        ld de,#FF81
        jp p,st_dd_abs
        inc d
        ld e,d
        jr st_dd_neg
st_dd_1:                            ; (to -#60: short of it none, past #007F)
        ld hl,#FFA0
        or a
        sbc hl,de
        ld de,0
        jp p,st_dd_abs
        ld e,#7F
st_dd_neg:
        xor a
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
st_dd_abs:                          ; HL |d|, DE the target: none within 15
        ld bc,-15
        add hl,bc
        jr c,st_dd_half
        ld de,0
st_dd_half:                         ; (halved off the bends: 0 stays 0)
        ld a,(v_bend)
        or a
        jr nz,st_dd_set
        sra d
        rr e
st_dd_set:
        ex de,hl
        ld (v_steer_target),hl
        ret
st_dg:                              ; (the glide to the middle)
        dec a
        jr z,st_dg_end
        ld hl,(v_car_x)
        call st_middle
        jr c,st_dg_end
        ld (v_car_x),hl
st_dg_none:
        ld hl,0
        ld (v_steer_target),hl
        ret
st_dg_end:
        ld hl,0
        ld (v_car_x),hl
        ld (v_steer_target),hl
        ld a,1
        ld (v_demo_glide),a
        ret
