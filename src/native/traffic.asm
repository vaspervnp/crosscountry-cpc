; The traffic and the spawners, our own: the traffic's two cars (object types
; #0F-#12, slots 3 and 4: their starts tc3_start, tc4_start, their steps
; tc3_step, tc4_step, the touch tc_touch), the car's collisions (col_check,
; the car's object's), the roadside objects from the stage's lists
; (spawn_roadside) and the traffic's spawner (spawn_traffic; both the race
; loop's end's, race.asm), each written to its spec, under the names their
; callers use.  The variables are the logic's, in their pages (ram_vars.asm);
; the pointers to the stage's lists and the shape's depth table natively their
; places.  In base 1 with the logic (logic.asm).

; --- a car made ----------------------------------------------------------------------
; slot 3's (tc3_start, type #0F) and slot 4's (tc4_start, #11): the slot cleared
; (ob_slot_clear), its type one on, its pictures (+1, and +19 the first of its
; moves'), its model's flag (v_slot3_shown, v_slot4_shown) 0; then by random numbers
; (math_random) in turn, n: its x (+6, +7) n + n/4 - 160, its speed (+29) #A8 +
; n & #3F, its model (v_slot3_model, v_slot4_model) its number k + 1, 1-4 (the word's
; high byte 0; hr.asm's hr_load takes the number), by the course set's
; (TC_BY_SPEED, traffic_data.asm) k = 3 less the speed's band of 16 (168-183
; the fourth, 216-231 the first), else by a third, k = n/2 & 3
tc3_start:
        call ob_slot_clear
        xor a
        ld (v_slot3_shown),a
        ld hl,v_slot3_model
        ld bc,#241C                 ; (+1, +19)
        jr tc_make
tc4_start:
        call ob_slot_clear
        xor a
        ld (v_slot4_shown),a
        ld hl,v_slot4_model
        ld bc,#2D25
tc_make:
        inc (iy+0)
        ld (iy+1),b
        ld (iy+19),c
        call math_random                  ; (keeps BC, DE, HL)
        ld e,a
        srl a
        srl a
        add a,e                     ; (n + n/4: past 255 the carry)
        ld d,0
        rl d
        sub #A0
        ld (iy+6),a
        ld a,d
        sbc a,0
        ld (iy+7),a
        call math_random
        and #3F
        sub #58                     ; (+#A8)
        ld (iy+29),a
        if TC_BY_SPEED              ; (the course set's: traffic_data.asm)
        sub #A8                     ; its model by its speed's band of 16:
        rrca                        ; the speed less 168, its bits 4-5
        rrca                        ; (168-183 0, 184-199 1, 200-215 2,
        rrca                        ; 216-231 3: 168 not on a 16, so not
        cpl                         ; the speed's own), turned: the slowest
        and 6                       ; band the fourth (the van), the fastest
        else                        ; the first (the beetle)
        call math_random            ; (a random number)
        and 6
        endif
        rrca                        ; its number k + 1, 1-4
        inc a
        ld (hl),a
        inc hl
        ld (hl),0
        ret
        ds 5                        ; (padding, with the 8 below, so that
                                    ; no place of base 1's after
                                    ; them moves: without them RO_PICS leaves
                                    ; its page, roadside.asm's assert)

; --- a car's step --------------------------------------------------------------------
; slot 3's (tc3_step, #10) and slot 4's (tc4_step, #12).  Moved, while the race's
; start's flags (v_objects_still) are 0: its depth (+10, +11; 0 the horizon, #30 the
; car) 4 x (the car's speed v_speed less its own +29) on; from under 1
; (+10 0) to negative, as it was and not drawn; else under #30 kept, and
; from #18 the touch (tc_touch); else gone (tc_off), not drawn.  Then its
; place on the screen (the projection: pr_car3, pr_car4; off the screen it
; returns from this, not drawn), its picture (+19 and its depth's,
; tc_pics), and with the car's own picture (v_car_frame) under #0A the depth
; lists and the sprite (pl_add); else its model's flag (v_slot3_shown, v_slot4_shown) 0
tc3_step:
        ld a,(v_objects_still)
        or a
        jr nz,tc3_place
        ld hl,(v_speed)
        ld a,l
        sub (iy+29)
        ld l,a
        jr nc,tc3_4x
        dec h
tc3_4x:
        add hl,hl
        add hl,hl
        ld e,(iy+11)
        ld d,(iy+10)
        add hl,de
        ld a,d
        or a
        jr nz,tc3_on
        or h
        ret m                       ; (at the horizon, pulling away: as it was)
tc3_on:
        ld a,h
        cp #30
        jr nc,tc_off
        ld (iy+11),l
        ld (iy+10),a
        cp #18
        call nc,tc_touch
tc3_place:
        call pr_car3
        ld hl,v_slot3_shown
        jr tc_show
tc4_step:
        ld a,(v_objects_still)
        or a
        jr nz,tc4_place
        ld hl,(v_speed)
        ld a,l
        sub (iy+29)
        ld l,a
        jr nc,tc4_4x
        dec h
tc4_4x:
        add hl,hl
        add hl,hl
        ld e,(iy+11)
        ld d,(iy+10)
        add hl,de
        ld a,d
        or a
        jr nz,tc4_on
        or h
        ret m                       ; (at the horizon, pulling away: as it was)
tc4_on:
        ld a,h
        cp #30
        jr nc,tc_off
        ld (iy+11),l
        ld (iy+10),a
        cp #18
        call nc,tc_touch
tc4_place:
        call pr_car4
        ld hl,v_slot4_shown
tc_show:
        ld a,(iy+10)
        add a,tc_pics&#FF
        ld e,a
        ld d,tc_pics>>8
        ld a,(de)
        add a,(iy+19)
        ld (iy+1),a
        ld a,(v_car_frame)
        cp #0A
        jp c,pl_add
        ld (hl),0
        ret
; its depth's new high byte H #30 up: gone (type 0, +10 0); passed (H
; #30-#7F; not past the horizon, negative) #50's points (score_add)
tc_off:
        xor a
        ld (iy+10),a
        ld (iy+0),a
        or h
        ret m
        ld a,#50
        jp score_add

; --- the touch -----------------------------------------------------------------------
; a car from depth #18 (tc_touch): its place on the screen, #80 + v_scroll_at_car less
; the middle bytes of x (+6, +7) times (the shape's depth table's byte
; #5F, signed, less #7F: math_mul16_signed); there (under #100) the car's x (v_car_screen_x)
; less it 0 to #23: x 4 less, -160 at least; -#24 to -1: x 4 more, 160 at
; most
tc_touch:
        ld hl,(v_depth_table)
        ld de,#5F
        add hl,de
        ld a,(hl)
        sub #7F
        ld e,a
        ld d,#FF
        jr nz,tch_mul
        inc d                       ; (#7F: 0)
tch_mul:
        ld c,(iy+6)
        ld b,(iy+7)
        call math_mul16_signed
        ld c,h
        ld b,e
        ld hl,(v_scroll_at_car)
        ld de,#80
        add hl,de
        or a
        sbc hl,bc
        ld a,h
        or a
        ret nz
        ex de,hl
        ld hl,(v_car_screen_x)
        sbc hl,de                   ; (the carry clear: or a)
        ld a,h
        or a
        jr z,tch_left
        inc a
        ret nz
        ld a,l
        cp #DC
        ret c
        ld a,(iy+6)
        add a,4
        ld c,a
        ld (iy+6),a
        ld a,(iy+7)
        adc a,0
        ld (iy+7),a
        ret m
        ld a,c
        cp #A0
        ret c
        ld (iy+6),#A0
        ld (iy+7),0
        ret
tch_left:
        ld a,l
        cp #24
        ret nc
        ld a,(iy+6)
        sub 4
        ld c,a
        ld (iy+6),a
        ld a,(iy+7)
        sbc a,0
        ld (iy+7),a
        ret p
        ld a,c
        cp #60
        ret nc
        ld (iy+6),#60
        ld (iy+7),#FF
        ret

; --- the car's collisions ------------------------------------------------------------
; col_check (the car's object's: IY its slot): slots 3-10 (IX) in turn, each
; with a type: #1E at a depth (+10) #28-#2F with v_off_road not 0, or another
; with a picture (+1) at a depth #2C-#2F, on the screen (+3 0) and its x
; (+2) the car's (+2) less #1B to plus #1C, the car's #1C-#E3 (the
; window inside the byte): A #FF, IX that slot; none: A 0
col_check:
        ld ix,v_slot3
        ld de,#20
        ld b,8
col_k:
        ld a,(ix+0)
        or a
        jr z,col_next
        cp #1E
        jr z,col_gate
        ld a,(ix+1)
        or a
        jr z,col_next
        ld a,(ix+10)
        sub #2C
        cp 4
        jr nc,col_next
        ld a,(ix+3)
        or a
        jr nz,col_next
        ld a,(ix+2)
        sub (iy+2)
        add a,#1B
        cp #38
        jr nc,col_next
        ld a,(iy+2)
        sub #1C
        cp #C8
        jr c,col_hit                ; (the car's x #1C-#E3: its window inside the byte)
col_next:
        add ix,de
        djnz col_k
        xor a
        ret
col_gate:
        ld a,(v_off_road)
        or a
        jr z,col_next
        ld a,(ix+10)
        sub #28
        cp 8
        jr nc,col_next
col_hit:
        ld a,#FF
        ret

; --- the roadside objects ------------------------------------------------------------
; spawn_roadside: the stage's lists' next entry (v_object_list: its distance, a word; its
; type; its +19) once the distance run (v_distance) is at it: the first of
; slots 5-10 with no type cleared, its type and +19 the entry's, v_object_list the
; entry after, IY the slot; none free: the entry waits
spawn_roadside:
        ld hl,(v_object_list)
        ld a,(v_distance)
        sub (hl)
        inc hl
        ld a,(v_distance+1)
        sbc a,(hl)
        ret c
        push hl
        ld hl,v_slot5
        ld de,#20
        ld b,6
sp_k:
        ld a,(hl)
        or a
        jr z,sp_new
        add hl,de
        djnz sp_k
        pop hl
        ret
sp_new:
        ex (sp),hl
        inc hl
        ld d,(hl)                   ; (its type)
        inc hl
        ld e,(hl)                   ; (its +19)
        inc hl
        ld (v_object_list),hl
        pop hl
        push hl
        pop iy
        assert (v_slot5&#1F) == 0
        ld b,8
sp_clear:
        ld (hl),a                   ; (0: the slot's 32 bytes, in its page)
        inc l
        ld (hl),a
        inc l
        ld (hl),a
        inc l
        ld (hl),a
        inc l
        djnz sp_clear
        ld (iy+0),d
        ld (iy+19),e
        ret

; --- the traffic's spawner -----------------------------------------------------------
; spawn_traffic: the car's object driving (v_car_object 2), no goal (v_goal 0), and moving
; (v_speed not 0): v_spawn_wait one less; past 0 v_spawn_period's again and a car asked,
; its slot by R's bit 0 (0: slot 3 first, 1: slot 4 first): the first's
; type (#0F slot 3's, #11 slot 4's; +1 0) where it has none; else the
; other's where it has none and the first's depth (+10) isn't 0
spawn_traffic:
        ld a,(v_car_object)
        xor 2
        ld c,a
        ld a,(v_goal)
        or c
        ret nz
        ld hl,(v_speed)
        ld a,l
        or h
        ret z
        ld hl,v_spawn_wait
        dec (hl)
        ret p
        ld a,(v_spawn_wait+1)              ; (v_spawn_period)
        ld (hl),a
        ld a,r
        rra
        ld hl,v_slot3
        ld de,v_slot4
        ld bc,#0F11
        jr nc,tr_pick
        ex de,hl
        ld bc,#110F
tr_pick:
        ld a,(hl)
        or a
        jr z,tr_put
        ld a,(de)
        or a
        ret nz
        assert (v_slot3&#FF)+10 < #100 && (v_slot4&#FF)+10 < #100
        ld a,l
        add a,10
        ld l,a
        ld a,(hl)
        or a
        ret z
        ex de,hl
        ld b,c
tr_put:
        ld (hl),b
        inc l
        ld (hl),0
        ret

; 8 bytes of padding (with tc_make's 5, above), and a car's picture by its
; depth (+10 0-#2F: tc_pics), in a page
        ds 8
        include "sizes_tc.asm"      ; (tc_pics: the course set's, its
                                    ; sizes.txt, ours without one;
                                    ; rehost.py's, 48 bytes)
        assert tc_pics>>8 == (tc_pics+#2F)>>8
