; The car's objects: the car (type 1, its start cr_start; 2, a race step
; cr_step: its picture, the collisions' outcome, a shake off the road), its
; smoke (3, sm_start; 4, sm_step), a bump (#13, cr_bump), the second spin (#14,
; cr_second_spin) and the crashes (#15 the flight cr_crash_flight, #16 the spin cr_crash_spin, #17
; the hop cr_crash_hop).  Each under the name the objects' table (ob_loop's)
; uses; IY the object's slot, kept.  The variables are the logic's, in their
; pages (ram_vars.asm).  In base 1 with the logic (logic.asm, after steer.asm).

; --- the car's start and the smoke's -------------------------------------------------
cr_start:
        call ob_slot_clear                  ; (the slot's bytes 1-31 0)
        ld (iy+1),2
        ld (iy+2),#80
        ld (iy+4),#BF
        ld (iy+10),#2F
        inc (iy+0)
        ret

sm_start:
        call ob_slot_clear
        ld (iy+1),#1A
        ld (iy+2),#80
        ld (iy+4),#BF
        inc (iy+0)
        ret

; --- the car, a race step --------------------------------------------------------------
; none in a crash (v_crash); its picture and the collisions while it goes
; (v_under_way) with the race on (v_objects_still 0): at the goal's parts 5 and 6 #11 and
; #10, else the shape's pitch (v_shape_pitch) + 1, + 4 steering left, + 7 right
; (the target's low byte: 0, under 0, else); then a hit (col_check) its
; outcome, or off the road (v_off_road) the shake, on it y #BF; then x on the
; screen (cr_x) and its sprite
cr_step:
        ld hl,v_crash
        ld a,(hl)
        or a
        ret nz
        ld l,v_under_way&#FF
        or (hl)
        jr z,cr_x
        ld a,(v_objects_still)
        or a
        jr nz,cr_x
        ld a,(v_goal)
        or a
        jr nz,cr_goal
cr_drive:
        ld a,(v_steer_target)
        or a
        ld c,1
        jr z,cr_pic
        ld c,4
        jp m,cr_pic
        ld c,7
cr_pic:
        ld a,(v_shape_pitch)
        add a,c
        ld (iy+1),a
        call col_check
        or a
        jr nz,cr_hit
        ld a,(v_off_road)
        or a
        jr nz,cr_shake
        ld (iy+4),#BF
; cr_x: x on the screen #80 + v_car_x_drawn less v_car_x, its low byte
; (+2); past a byte off the screen, none; else the sprite (sat_out)
cr_x:
        ld hl,(v_car_x_drawn)
        ld de,(v_car_x)
        or a
        sbc hl,de
        ld a,l
        add a,#80
        ld (iy+2),a
        ld a,h
        adc a,0
        ret nz
        jp sat_out

cr_goal:                            ; (5: #11, 6: #10; else as driving)
        sub 5
        cp 2
        jr nc,cr_drive
        xor #11
        ld (iy+1),a
        jr cr_x

; off the road (A v_off_road: 1 the sand, else past it): by the speed, to #0A
; none, to #3C (#1E past it) a jolt with R a multiple of 4, to #78 (#3C)
; with R even, faster with R odd
cr_shake:
        ld hl,(v_speed)
        ld de,#793D
        dec a
        jr z,cr_sand
        ld de,#3D1F
cr_sand:
        ld a,h
        or a
        jr nz,cr_rough
        ld a,l
        cp #0B
        jr c,cr_x
        cp e
        jr c,cr_r4
        cp d
        jr c,cr_r2
cr_rough:
        ld a,r
        rrca
        jr nc,cr_x
        jr cr_jolt
cr_r2:
        ld a,r
        rrca
        jr c,cr_x
        jr cr_jolt
cr_r4:
        ld a,r
        and 3
        jr nz,cr_x
cr_jolt:                            ; (y's bit 0 turned: a line up or down)
        ld a,(iy+4)
        xor 1
        ld (iy+4),a
        jr cr_x

; a hit (IX the object): the sound #89; a roadside object (a type under
; #0F) or the gate (#1E) a crash by the speed; else (the traffic) the
; bump: the traffic's pictures off, the speed the car's +29 less
; HIT_BUMP_LOSS, the push HIT_BUMP_PUSH away from it for HIT_BUMP_STEPS
; steps (the course set's: traffic_data.asm), #13,
; or by R (a multiple of 4) the second spin #14, its turns +28 7
cr_hit:
        ld a,#89
        ld (v_sound_cmd),a
        ld a,(ix+0)
        cp #0F
        jr c,cr_crash
        cp #1E
        jr z,cr_crash
        call cr_off
        ld a,(ix+29)
        sub HIT_BUMP_LOSS
        ld l,a
        ld h,0
        ld (v_speed),hl
        ld de,HIT_BUMP_STEPS*256+HIT_BUMP_PUSH
        ld a,(iy+2)
        sub (ix+2)
        call cr_away
        ld a,r
        and 3
        sub 1
        ld a,#13
        adc a,0
        ld (iy+0),a
        ld (iy+28),7
        jp cr_x

; a crash (v_crash #FF): past HIT_FLIGHT the flight #15, the two cars of
; the traffic gone; past HIT_SPIN the spin #16, its turns #0F; past HIT_HOP
; the spin, 7; to HIT_HOP the hop #17 (turns 7, no push); the flight and
; the spin pushed HIT_CRASH_PUSH away (the gate: the car's way across the
; road) for HIT_CRASH_STEPS steps (the course set's: traffic_data.asm)
cr_crash:
        ld a,#FF
        ld (v_crash),a
        ld hl,(v_speed)
        ld a,h
        or a
        jr nz,cr_fly
        ld a,l
        cp HIT_FLIGHT+1
        jr nc,cr_fly
        ld c,7
        cp HIT_SPIN+1
        jr c,cr_pace
        ld c,#0F
cr_pace:
        ld (iy+28),c
        cp HIT_HOP+1
        ld c,#16
        jr nc,cr_thrown
        ld (iy+0),#17
        jp cr_x
cr_fly:
        xor a
        ld (v_slot3),a
        ld (v_slot4),a
        ld c,#15
cr_thrown:
        call cr_off
        ld de,HIT_CRASH_STEPS*256+HIT_CRASH_PUSH
        ld a,(ix+0)
        cp #1E
        jr z,cr_gate
        ld a,(iy+2)
        sub (ix+2)
        jr cr_side
cr_gate:
        ld a,(v_car_x_hi)
        add a,#FF                   ; (carry: x's high byte not 0)
cr_side:
        call cr_away
        ld (iy+0),c
        jp cr_x

; cr_away: the push away from the object, v_bump_push +E with the carry (the
; car left of it, or the gate's way), else -E; its steps v_bump_steps D
cr_away:
        sbc a,a
        cpl
        ld h,a
        xor e
        sub h
        ld l,a
        ld (v_bump_push),hl
        ld a,d
        ld (v_bump_steps),a
        ret

cr_off:                             ; the traffic's pictures off (slots 3, 4), its models again
        xor a
        ld (v_slot3_frame),a
        ld (v_slot4_frame),a
        ld h,a
        ld l,a
        ld (v_slot3_shown),hl
        ret

; --- the smoke, a race step --------------------------------------------------------------
; with the car's picture under #0A and a push on (v_bump_steps) or the squeal
; (v_squeal: taken, with no push): at the car's x, the race on (v_objects_still 0) its
; picture #1A after #1B, else #1B, its sprite
sm_step:
        ld a,(v_car_frame)
        sub #0A
        ret nc                      ; (the car's picture a crash's)
        ld a,(v_bump_steps)
        or a
        jr nz,sm_on                 ; (a push)
        ld hl,v_squeal
        or (hl)
        ret z                       ; (no squeal)
        ld (hl),0                   ; (the squeal taken)
sm_on:
        ld a,(v_objects_still)
        or a
        ld a,(v_car_screen_x)
        ld (iy+2),a
        jp nz,sat_out
        ld a,#1B
        cp (iy+1)
        jr nz,sm_pic
        dec a
sm_pic:
        ld (iy+1),a
        jp sat_out

; --- the bump (#13), the second spin (#14), a step each -------------------------------
; the race on (v_objects_still 0): the bump's picture at its start, the push's way
; (v_bump_push_hi: under 0, + 4; else + 7 on the pitch's), back to 2 once the push
; is done (v_bump_steps 0); the speed slowed (cr_slow); x and the sprite
cr_bump:
        ld a,(v_objects_still)
        or a
        jp nz,cr_x
        bit 7,(iy+18)
        jr nz,bp_on
        set 7,(iy+18)
        ld a,(v_bump_push_hi)
        add a,a
        sbc a,a
        and #FD
        add a,7
        ld hl,v_shape_pitch
        add a,(hl)
        ld (iy+1),a
bp_on:
        ld a,(v_bump_steps)
        or a
        jr nz,bp_slow
        ld (iy+0),2
        ld (iy+18),a
bp_slow:
        call cr_slow
        jp cr_x

cr_second_spin:
        ld a,(v_objects_still)
        or a
        call z,cr_spin
        jp cr_x

; cr_slow: the speed 31/32 of itself, down (x #F8, bits 8-23):
; less its 32nd, less 1 more where the 32nd has a remainder
cr_slow:
        ld hl,(v_speed)
        ld d,h
        ld e,l
        xor a
        add hl,hl
        rla
        add hl,hl
        rla
        add hl,hl
        rla
        ld b,a                      ; (BC the 32nd)
        ld c,h
        ld a,l                      ; (L 0: no remainder)
        add a,#FF
        ex de,hl
        sbc hl,bc
        ld (v_speed),hl
        ret

; cr_spin (#14's and #16's), then the speed slowed: at its start
; the way by the push's (v_bump_push_hi under 0: frames down, from 0, +18's bit 0
; on; else up, from 7); a frame a step (+26 0-7, the picture #0A + it)
; while the turns (+28) one less aren't under 0; then, unless still in a
; crash (v_crash) moving (v_speed's low byte not 0), back to 2
cr_spin:
        ld a,(iy+18)
        or a
        jp m,sp_on
        ld c,a
        ld a,(v_bump_push_hi)
        rlca
        sbc a,a
        ld b,a
        cpl
        ld (iy+26),a
        ld a,c
        and #FE
        or #80
        sub b
        ld (iy+18),a
sp_on:                              ; (A +18: bit 0 the way down)
        rrca
        sbc a,a
        add a,a
        inc a
        dec (iy+28)
        jp m,sp_end
        add a,(iy+26)
        and 7
        ld (iy+26),a
        add a,#0A
        ld (iy+1),a
        jr cr_slow
sp_end:
        ld a,(v_crash)
        or a
        jr z,sp_back
        ld a,(v_speed)
        or a
        jr nz,cr_slow
sp_back:
        ld (iy+0),2
        ld (iy+18),0
        jr cr_slow

; --- the crashes, a step each ---------------------------------------------------------
; #16 (cr_crash_spin): the spin (cr_spin) with the race on; x on the screen
; (cr_xs: off it none), the collisions (cr_glance), the sprite
cr_crash_spin:
        ld a,(v_objects_still)
        or a
        call z,cr_spin
        call cr_glance
        ret nz
        jp sat_out

; #15 (cr_crash_flight): the flight with the race on (below), the speed slowed; x
; on the screen, the collisions, the object to its depth's list (pl_add)
cr_crash_flight:
        ld a,(v_objects_still)
        or a
        call z,cr_flight
        call cr_glance
        ret nz
        jp pl_add

; cr_glance: x on the screen (as cr_x's), off it NZ; else the collisions
; (col_check), a hit the push 12 the car's way (v_bump_push: #000C with x's high
; byte not 0, else #FFF4); Z
cr_glance:
        ld hl,(v_car_x_drawn)
        ld de,(v_car_x)
        or a
        sbc hl,de
        ld a,l
        add a,#80
        ld (iy+2),a
        ld a,h
        adc a,0
        ret nz
        call col_check
        or a
        ret z
        ld a,(v_car_x_hi)
        cp 1
        sbc a,a
        ld h,a
        xor #0C
        sub h
        ld l,a
        ld (v_bump_push),hl
        xor a
        ret

; cr_flight, then the speed slowed: at its start the picture
; #12, up at 16 (+14 -#10), +27 4; each step of a fall its speed 2 more
; (+14) and y (+4) by it, and every 4 steps (+27 one less, under 0: 3
; again) a picture on (+1) and a depth nearer (+10); the first fall's end
; (falling, y #B0 up) a bounce (the sound #8A, up at 12), the second's (y
; #A4 up) the car over (the sound); then a picture on and a depth nearer
; each step to picture #19 (the sound), 16 steps' wait, back to 2 at the
; depth #2F
cr_flight:
        ld a,(iy+18)
        or a
        jp m,fl_on
        or #80
        ld (iy+18),a
        ld (iy+27),4
        ld (iy+14),#F0
        ld (iy+1),#12
fl_on:
        rrca
        jr c,fl_second
        dec (iy+27)
        jp p,fl_fall1
        ld (iy+27),3
        inc (iy+1)
        dec (iy+10)
fl_fall1:
        ld a,(iy+14)
        add a,2
        ld (iy+14),a
        ld c,a
        add a,(iy+4)
        ld (iy+4),a
        bit 7,c
        jp nz,cr_slow
        cp #B0
        jp c,cr_slow
        set 0,(iy+18)
        ld (iy+14),#F4
fl_sound:
        ld a,#8A
        ld (v_sound_cmd),a
        jp cr_slow
fl_second:
        rrca
        jr c,fl_over
        dec (iy+27)
        jp p,fl_fall2
        ld (iy+27),3
        inc (iy+1)
        dec (iy+10)
fl_fall2:
        ld a,(iy+14)
        add a,2
        ld (iy+14),a
        ld c,a
        add a,(iy+4)
        ld (iy+4),a
        bit 7,c
        jp nz,cr_slow
        cp #A4
        jp c,cr_slow
        set 1,(iy+18)
        jr fl_sound
fl_over:
        rrca
        jr c,fl_wait
        inc (iy+1)
        dec (iy+10)
        ld a,(iy+1)
        cp #19
        jp nz,cr_slow
        set 2,(iy+18)
        ld (iy+27),#0F
        jr fl_sound
fl_wait:
        dec (iy+27)
        jp p,cr_slow
        ld (iy+0),2
        ld (iy+18),0
        ld (iy+10),#2F
        jp cr_slow

; #17 (cr_crash_hop): the hop with the race on, x and the sprite.  The hop: at
; its start up at the speed's low byte's top nibble (+14 less it), the
; speed 0; down at y #BF (the fall as the flight's), then 16 steps' wait,
; back to 2
cr_crash_hop:
        ld a,(v_objects_still)
        or a
        jp nz,cr_x
        bit 7,(iy+18)
        jr nz,hp_on
        set 7,(iy+18)
        ld hl,v_speed
        ld a,(hl)
        and #F0
        rrca
        rrca
        rrca
        rrca
        neg
        ld (iy+14),a
        xor a
        ld (hl),a
        inc l
        ld (hl),a
hp_on:
        bit 0,(iy+18)
        jr nz,hp_wait
        ld a,(iy+14)
        add a,2
        ld (iy+14),a
        ld c,a
        add a,(iy+4)
        ld (iy+4),a
        bit 7,c
        jp nz,cr_x
        cp #BF
        jp c,cr_x
        ld (iy+4),#BF
        ld (iy+27),#0F
        set 0,(iy+18)
        jp cr_x
hp_wait:
        dec (iy+27)
        jp p,cr_x
        ld (iy+0),2
        ld (iy+18),0
        jp cr_x
