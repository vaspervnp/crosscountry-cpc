; The goal and the endings: the goal (goal_step: the race loop's, while v_goal), the
; ending's start (goal_ending_start, state #12: flow.asm flow_ending) and its step
; (goal_ending_step, #13), and the endings' objects (types #1F-#35, the objects'
; table's), each under the names flow.asm and the objects' table call.
; The variables are the logic's, in their pages (ram_vars.asm); of the
; logic's VRAM loads only the sprite image's are kept (vdp_planar: gfx.py's
; entries, by the unpack's number, gfx.txt's); its name table's panels
; (vdp_raw), its sprite table's end in VRAM and its VDP's registers not at
; all (the ending, ending.asm, draws its own).  Placed with the flow in the
; screens' tails (tools/native/tails.py: each label a block, its jumps
; absolute there).

; --- the goal ------------------------------------------------------------------
; the goal (goal_step: race_loop's, while v_goal isn't 0), by v_goal: 1, the goal's
; graphics (set #14), 2; 2, when the sprites' stream is idle (v_stream_queue 0), the
; time left as seconds and tenths (v_bonus_seconds v_time, v_bonus_tenths v_second_frames / 6: math_div8),
; the bonus's pause 30 (v_bonus_pause) and the bonus on (v_bonus 1), the stage's set
; (v_stage + #0B), 3; 3, when the bonus is done (v_bonus 0) and v_demo_glide is 1,
; v_demo_brake #FF, 4; 4 and 5, the car under 150 and then 100 (v_speed), on; 6 and
; past, the car stopped: v_bg_scroll #FF and the ending (state #12)
goal_step:
        ld a,(v_goal)
        or a
        ret z
        dec a
        jr z,goal_1
        dec a
        jr z,goal_2
        dec a
        jr z,goal_3
        ld de,150                   ; (4)
        dec a
        jr z,goal_slow
        ld e,100                    ; (5)
        dec a
        jr z,goal_slow
        ld e,1                      ; (6 and past: stopped)
goal_slow:
        ld hl,(v_speed)
        or a
        sbc hl,de
        ret nc
        ld hl,v_goal
        ld a,(hl)
        cp 6
        jr nc,goal_end
        inc (hl)
        ret
goal_end:
        ld a,#FF
        ld (v_bg_scroll),a
        ld a,#12
        ld (v_state),a
        ret
goal_1:
        ld a,2
        ld (v_goal),a
        ld a,#14
        jp tile_script
goal_2:
        ld a,(v_stream_queue)
        or a
        ret nz
        ld a,(v_second_frames)
        ld l,a
        ld h,0
        ld e,6
        call math_div8                  ; (L the tenths)
        ld a,(v_time)
        ld h,l
        ld l,a
        ld (v_bonus_seconds),hl
        ld hl,v_bonus_pause
        ld (hl),30
        ld a,3
        ld (v_goal),a
        ld a,1
        ld (v_bonus),a
        ld a,(v_stage)
        add a,#0B
        jp tile_script
goal_3:
        ld hl,v_bonus
        ld a,(hl)
        or a
        ret nz
        ld a,(v_demo_glide)
        dec a
        ret nz
        dec a
        ld (v_demo_brake),a
        ld a,4
        ld (v_goal),a
        ret

; --- the ending ------------------------------------------------------------------
; state #12's start (flow.asm flow_ending, then its screen): 3600 frames,
; state #13; the objects' slots empty (slots_clear); by the stage (v_stage,
; the last stage's: #0A-#0E): A (#0A) its sprites (gfx.txt's unpacks 8
; and 9, people A and A2), slots 0-3 #21, #23, #25, #27; B its sprites
; (unpack 10, people B); B-E the stage's set (v_stage + #10), slot 0 the stage's (#29 B, #2F
; C, #34 D and E), slot 1 the car (#1F), v_ending_car_on #FF; then the objects
goal_ending_start:
        ld hl,3600
        ld a,#13
        call st_go
        call slots_clear
        ld a,(v_stage)
        cp #0A
        jr nz,end_bcde
        ld de,#6000
        ld hl,8                       ; (gfx.txt's unpack 8: people A)
        call vdp_planar
        ld de,#7140
        ld hl,9                       ; (gfx.txt's unpack 9: people A2)
        call vdp_planar
        assert v_car_object == v_slots+#20 && v_slot2 == v_slots+#40 && v_slot3 == v_slots+#60
        ld hl,v_slots
        ld (hl),#21
        ld l,v_car_object&#FF
        ld (hl),#23
        ld l,v_slot2&#FF
        ld (hl),#25
        ld l,v_slot3&#FF
        ld (hl),#27
        jp ob_loop
end_bcde:
        cp #0B
        jr nz,end_cde
        ld de,#7140
        ld hl,10                      ; (gfx.txt's unpack 10: people B)
        call vdp_planar
end_cde:
        ld a,(v_stage)
        add a,#10
        call tile_script
        ld a,(v_stage)
        ld c,#29
        cp #0C
        jr c,end_first
        ld c,#2F
        jr z,end_first
        ld c,#34
end_first:
        ld hl,v_slots
        ld (hl),c
        ld l,v_car_object&#FF
        ld (hl),#1F
        ld a,#FF
        ld (v_ending_car_on),a
        jp ob_loop

; state #13: a frame (job #1C: the ending's), the objects; the timer out:
; the map (#E)
goal_ending_step:
        ld a,#1C
        call flow_frame
        call ob_loop
        assert v_screen_timer>>8 == (v_screen_timer+1)>>8
        ld hl,v_screen_timer
        ld a,(hl)
        inc l
        or (hl)
        ret nz
        ld a,#0E
        ld (v_state),a
        ret

; --- the endings' objects ---------------------------------------------------------
; Each object a slot (IY, v_slots + #20 k): its type, its picture (+1), x (+2,
; +3: 8.8), y (+4, +5), its flags (+18) set in turn, +19 a picture of its
; moves', +26 a count, +27 the frames to its next picture (past 0, its bit
; 7: again).  A type's start is a record (en_make: its fields, then where
; on: the step at once, the sprite, or nothing); a step's every end its
; sprite (sat_out) but where it says not.

; the car (#1F, slot 1 in B-E: then #20): pictures #BD on, one each #20
; frames, to #C0 in B, #C1 in C-E (at #C1 slot 2 the man, #31); past its
; last done (bit 0): slot 1 the stage's next (#2B B, #2D C, #32 D, E), its
; flags and frames afresh (v_car_flags, v_car_frame_wait 0), v_ending_car_on 0
en_car_start:
        ld hl,en_car
        jr en_make
en_car_step:
        bit 0,(iy+18)
        jr nz,car_next
        dec (iy+27)
        jp p,sat_out
        ld (iy+27),#1F
        ld a,(v_stage)
        cp #0B
        ld a,#C0
        jr z,car_last
        inc a
car_last:
        cp (iy+1)
        jr z,car_done
        inc (iy+1)
        ld a,(iy+1)
        cp #C1
        jp nz,sat_out
        ld a,#31
        ld (v_slot2),a
        jp sat_out
car_done:
        set 0,(iy+18)
        jp sat_out
car_next:
        ld a,(v_stage)
        ld hl,car_nexts-#0B
        ld e,a
        ld d,0
        add hl,de
        xor a
        ld (v_car_flags),a
        ld (v_car_frame_wait),a
        ld (v_ending_car_on),a
        ld a,(hl)
        ld (v_car_object),a
        jp sat_out
car_nexts:                          ; (B-E)
        db #2B,#2D,#32,#32

; A's (#21, slot 0: then #22): its picture by slot 3's x (#D3 at #98 and
; past, else #D4) till slot 2's is #CF: #D5, done
en_a_folk_start:
        ld hl,en_a0
        jr en_make
en_a_folk_step:
        bit 0,(iy+18)
        jp nz,sat_out
        ld a,(v_slot2_frame)
        cp #CF
        jr z,a0_done
        ld a,(v_slot3_y)
        cp #98
        ld a,#D3
        adc a,0
        ld (iy+1),a
        jp sat_out
a0_done:
        ld (iy+1),#D5
        set 0,(iy+18)
        jp sat_out

; A's (#23, slot 1: then #24): at slot 2's #CF, #1E frames on picture #D2
en_a_blonde_start:
        ld hl,en_a1
        jr en_make
en_a_blonde_step:
        bit 0,(iy+18)
        jr nz,a1_wait
        ld a,(v_slot2_frame)
        cp #CF
        jp nz,sat_out
        ld (iy+27),#1E
        set 0,(iy+18)
        jp sat_out
a1_wait:
        dec (iy+27)
        jp p,sat_out
        ld (iy+1),#D2
        jp sat_out

; A's (#25, slot 2: then #26): 256 frames (+27 from 0 to 0 again), then down
; (+#50 a frame, pictures +19 #CD and #CE) to y #50: #CF, done
en_a_girl_start:
        ld hl,en_a2
        jr en_make
en_a_girl_step:
        bit 0,(iy+18)
        jr nz,a2_down
        dec (iy+27)
        jp nz,sat_out
        ld (iy+27),7
        ld (iy+19),#CD
        set 0,(iy+18)
        jp sat_out
a2_down:
        bit 1,(iy+18)
        jp nz,sat_out
        ld hl,#0050
        call en_mover
        ld a,(iy+2)
        cp #50
        jp nz,sat_out
        ld (iy+1),#CF
        set 1,(iy+18)
        jp sat_out

; A's (#27, slot 3: then #28): across (x +4,+5 by +14,+15, its speed, #10
; more a frame), at x #98 back (its speed -3) and #10 frames still (bit 0 a
; while); a bounce with slot 0 at #D5: gone, the timer 240
en_a_driver_start:
        ld hl,en_a3
        jr en_make
en_a_driver_step:
        bit 0,(iy+18)
        jr nz,a3_still
        ld a,(iy+15)
        add a,#10
        ld (iy+15),a
        ld c,a
        ld a,(iy+14)
        adc a,0
        ld (iy+14),a
        ld b,a
        ld a,(iy+5)
        add a,c
        ld (iy+5),a
        ld a,(iy+4)
        adc a,b
        ld (iy+4),a
        cp #98
        jp c,sat_out
        ld (iy+15),0
        ld (iy+14),#FD
        set 0,(iy+18)
        ld a,(v_slot0_frame)
        cp #D5
        jp nz,sat_out
        ld (iy+0),0
        ld hl,240
        ld (v_screen_timer),hl
        jp sat_out
a3_still:
        dec (iy+27)
        jp p,sat_out
        ld (iy+27),#0F
        res 0,(iy+18)
        jp sat_out

; B's (#29, slot 0: then #2A): pictures #D6-#D8 round, one each #10 frames;
; gone once slot 1 isn't the car (#20)
en_b_smoke_start:
        ld hl,en_b0
        jr en_make
en_b_smoke_step:
        ld a,(v_car_object)
        cp #20
        jr z,b0_on
        ld (iy+0),0
b0_on:
        dec (iy+27)
        jp p,sat_out
        ld (iy+27),#0F
        ld a,(iy+1)
        cp #D8
        inc a
        jr c,b0_pic
        ld a,#D6
b0_pic:
        ld (iy+1),a
        jp sat_out

; B's (#2B, slot 1 after the car: then #2C): no sprite (its panels, 0-4,
; in the name table: not drawn); its count (+1) one on each #10
; frames, at 4 gone, the timer 240
en_b_panels_start:
        ld hl,en_b1
        jr en_make
en_b_panels_step:
        dec (iy+27)
        ret p
        ld (iy+27),#0F
        inc (iy+1)
        ld a,(iy+1)
        sub 4
        ret nz
        ld (iy+0),a
        ld hl,240
        ld (v_screen_timer),hl
        ret

; C's (#2D, slot 1 after the car: then #2E): at slot 0's #DE, #CC; then
; each #20 frames, at slot 0's #E0, #DF; then #E1 and #E2 in turn, each
; #10 frames; at slot 0's #DB gone, the timer 240
en_c_driver_start:
        ld hl,en_c1
        jr en_make
en_c_driver_step:
        ld a,(iy+18)
        rra
        jr c,c1_on
        ld a,(v_slot0_frame)
        cp #DE
        jp nz,sat_out
        ld (iy+1),#CC
        ld (iy+27),#1F
        set 0,(iy+18)
        jp sat_out
c1_on:
        rra
        jr c,c1_last
        dec (iy+27)
        jp p,sat_out
        ld (iy+27),#1F
        ld a,(v_slot0_frame)
        cp #E0
        jp nz,sat_out
        ld (iy+1),#DF
        set 1,(iy+18)
        jp sat_out
c1_last:
        ld a,(v_slot0_frame)
        cp #DB
        jr nz,c1_flip
        ld (iy+0),0
        ld hl,240
        ld (v_screen_timer),hl
c1_flip:
        ld bc,#E1E2
        jr en_flip0F

; C's (#2F, slot 0, once slot 1's is #CB: then #30): down (+#50 a frame,
; pictures +19 #DC, #DD) to y #6C: #DE; then each #20 frames, at slot 1's
; #CC, #E0 (+19 #E3) and at the next, done; up (-#50) to y 0: y #80, #DA;
; #DB, then #DA and gone, each #10 frames
en_c_farmer_start:
        ld a,(v_car_frame)
        cp #CB
        ret nz
        ld hl,en_c0
        jr en_make
en_c_farmer_step:
        ld a,(iy+18)
        rra
        rra
        jr c,c0_on
        ld hl,#0050
        call en_mover
        ld a,(iy+2)
        cp #6C
        jp nz,sat_out
        ld (iy+1),#DE
        set 1,(iy+18)
        jp sat_out
c0_on:
        rra
        jr c,c0_up
        dec (iy+27)
        jp p,sat_out
        ld a,(iy+1)
        cp #E0
        jr z,c0_done
        ld (iy+27),#1F
        ld a,(v_car_frame)
        cp #CC
        jp nz,sat_out
        ld (iy+1),#E0
        ld (iy+19),#E3
        jp sat_out
c0_done:
        set 2,(iy+18)
        jp sat_out
c0_up:
        rra
        jr c,c0_last
        ld hl,#FFB0
        call en_mover
        ld a,(iy+2)
        or a
        jp nz,sat_out
        ld (iy+1),#DA
        set 3,(iy+18)
        ld (iy+27),#0F
        ld (iy+2),#80
        jp sat_out
c0_last:
        dec (iy+27)
        jp p,sat_out
        ld (iy+27),#0F
        ld a,(iy+1)
        xor #DA
        jr nz,c0_gone
        ld (iy+1),#DB
        jp sat_out
c0_gone:
        ld (iy+1),#DA
        ld (iy+0),0
        jp sat_out

; the man (#31, slot 2 in C-E, the car's at #C1): at x #99 y #88 (+19 #C2),
; down (+#28) to y #A0: y #A8, #C4; across (x +1 each #10 frames, #C4 and
; #C5 in turn) to x #9F: #C6; in D at slot 0's #E7, #EE on to #F1, one each
; #20 frames
en_cde_blonde_step:
        bit 0,(iy+18)
        jr nz,man_on
        ld (iy+19),#C2
        ld (iy+2),#88
        ld (iy+4),#99
        set 0,(iy+18)
man_on:
        ld a,(iy+18)
        rra
        rra
        jr c,man_across
        ld hl,#0028
        call en_mover
        ld a,(iy+2)
        cp #A0
        jp nz,sat_out
        ld (iy+2),#A8
        ld (iy+1),#C4
        set 1,(iy+18)
        jp sat_out
man_across:
        rra
        jr c,man_d
        ld bc,#C4C5
        ld a,#0F
        call en_walk
        jp nc,sat_out
        ld (iy+1),#C6
        set 2,(iy+18)
        jp sat_out
man_d:
        rra
        jr c,man_wave
        ld a,(v_stage)
        cp #0D
        jp nz,sat_out
        ld a,(v_slot0_frame)
        cp #E7
        jp nz,sat_out
        ld (iy+1),#EE
        set 3,(iy+18)
man_wave:
        dec (iy+27)
        jp p,sat_out
        ld (iy+27),#1F
        ld a,(iy+1)
        cp #F1
        jp z,sat_out
        inc (iy+1)
        jp sat_out

; D's and E's (#32, slot 1 after the car: then #33): #C9 and #CA in turn
; each #40 frames, four times (+26 3 down past 0); across (#C7, #C8, x +1
; each #10 frames) to x #9F: #CB; at slot 0's y #60, #CC; then in D at its
; y #80 #EB, and at its #E8 #EC and #ED in turn each #10 frames; in E at
; its #E8 #F2 on to #F4 each #20 frames, at #F4 slot 0 gone
en_de_driver_start:
        ld hl,en_de1
        jr en_make
en_de_driver_step:
        ld a,(iy+18)
        rra
        jr c,de1_across
        ld bc,#C9CA
        ld a,#3F
        call en_flipped
        jp nc,sat_out
        dec (iy+26)
        jp p,sat_out
        set 0,(iy+18)
        jp sat_out
de1_across:
        rra
        jr c,de1_by
        ld bc,#C7C8
        ld a,#0F
        call en_walk
        jp nc,sat_out
        ld (iy+1),#CB
        set 1,(iy+18)
        jp sat_out
de1_by:
        rra
        jr c,de1_end
        ld a,(v_slot0_x)
        cp #60
        jp c,sat_out
        ld (iy+1),#CC
        set 2,(iy+18)
        jp sat_out
de1_end:
        rra
        ld a,(v_stage)
        jr c,de1_last
        cp #0D
        jr nz,de1_e
        ld a,(v_slot0_x)
        cp #80
        jp c,sat_out
        ld (iy+1),#EB
de1_e8:
        ld a,(v_slot0_frame)
        cp #E8
        jp nz,sat_out
        ld (iy+27),#1F
        set 3,(iy+18)
        jp sat_out
de1_e:
        ld a,(v_slot0_frame)
        cp #E8
        jp nz,sat_out
        ld (iy+1),#F2
        jr de1_e8
de1_last:
        cp #0D
        jr nz,de1_e_last
        ld bc,#ECED
en_flip0F:
        ld a,#0F
        call en_flipped
        jp sat_out
de1_e_last:
        dec (iy+27)
        jp p,sat_out
        ld (iy+27),#1F
        ld a,(iy+1)
        sub #F3
        jr z,de1_f4                 ; (#F3: #F4, slot 0 gone)
        dec a
        jp z,sat_out                ; (#F4: as it is)
        inc (iy+1)
        jp sat_out
de1_f4:
        ld (iy+1),#F4
        ld (v_slots),a
        jp sat_out

; D's and E's (#34, slot 0, once slot 1's is #C9: then #35): from y #FF
; down (+#50, pictures +19 #E5, #E6) to y +26 (#98 D, #70 E): #E7; then
; the next #14 frames on, #E8, done (its step's one picture), the timer
; 300
en_de_girl_start:
        ld a,(v_car_frame)
        cp #C9
        ret nz
        ld a,(v_stage)
        sub #0D
        ld a,#98
        jr z,de0_y
        ld a,#70
de0_y:
        ld (iy+26),a
        ld hl,en_de0
        jr en_make
en_de_girl_step:
        ld a,(iy+18)
        rra
        jr c,de0_on
        ld hl,#0050
        call en_mover
        ld a,(iy+2)
        cp (iy+26)
        jp nz,sat_out
        ld (iy+1),#E7
        set 0,(iy+18)
        jp sat_out
de0_on:
        rra
        jp c,sat_out
        dec (iy+27)
        jp p,sat_out
        ld (iy+27),#14
        inc (iy+1)                  ; (#E7, bit 0's: #E8)
        set 1,(iy+18)
        ld hl,300
        ld (v_screen_timer),hl
        jp sat_out

; --- the objects' common steps -------------------------------------------------------
; a type's start: its type one on (its step's), the record's fields at HL
; (each its offset and value, to an offset 0), then on at the record's
; address after (its step at once, its sprite, or en_none)
en_make:
        inc (iy+0)
        push iy
        pop de
        ld c,e
en_make_k:
        ld a,(hl)
        inc hl
        or a
        jr z,en_make_on
        add a,c
        ld e,a
        ld a,(hl)
        inc hl
        ld (de),a
        jr en_make_k
en_make_on:
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        jp (hl)
en_none:
        ret

; each A + 1 frames (+27): x one on, the picture B C in turn (en_flip); at
; x #9F the carry set
en_walk:
        call en_flipped
        ret nc
        inc (iy+4)
        ld a,(iy+4)
        cp #9F
        scf
        ret z
        or a
        ret

; each A + 1 frames (+27): the carry set and the picture B C in turn: C if
; the next is C, else B
en_flipped:
        and a
        dec (iy+27)
        ret p
        ld (iy+27),a
        ld a,(iy+1)
        inc a
        sub c
        ld a,c
        jr z,en_flip_hi
        ld a,b
en_flip_hi:
        ld (iy+1),a
        scf
        ret

; the mover (en_mover: en_a_girl_step's, en_c_farmer_step's, en_cde_blonde_step's, en_de_girl_step's): y (+2, +3: 8.8) +
; HL; each 8 frames (+27 from 7) the picture between +19 and the next (+19
; + 1 if it is +19, else +19)
en_mover:
        ld a,(iy+3)
        add a,l
        ld (iy+3),a
        ld a,(iy+2)
        adc a,h
        ld (iy+2),a
        dec (iy+27)
        ret p
        ld (iy+27),7
        ld a,(iy+1)
        sub (iy+19)
        sub 1
        ld a,(iy+19)
        adc a,0
        ld (iy+1),a
        ret

; the types' starts (offset, value; 0; then on)
en_car: db 4,#9B, 2,#70, 1,#BD, 27,#7F, 0
        dw sat_out
en_a0:  db 4,#A3, 2,#68, 0
        dw en_a_folk_step
en_a1:  db 4,#9F, 2,#A0, 1,#D1, 0
        dw en_a_blonde_step
en_a2:  db 4,#9F, 2,#FF, 1,#CD, 0
        dw en_none
en_a3:  db 4,#60, 2,#70, 1,#D0, 27,#0F, 0
        dw sat_out
en_b0:  db 4,#99, 2,#98, 1,#D6, 0
        dw en_none
en_b1:  db 1,0, 0
        dw en_none
en_c1:  db 4,#9B, 2,#7D, 1,#CB, 0
        dw en_c_driver_step
en_c0:  db 4,#9B, 2,#04, 19,#DC, 0
        dw en_c_farmer_step
en_de1: db 4,#9B, 2,#80, 26,3, 0
        dw en_de_driver_step
en_de0: db 4,#9F, 2,#FF, 19,#E5, 0
        dw en_de_girl_step
