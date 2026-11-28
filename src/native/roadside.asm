; The roadside objects, our own: the signs (object types 5-8), the start
; grid's cars (9, #0A), the fork's gate's wait (#0B), the checkpoint's gate
; (#0C), the time up's sign (#18, #19), the arches' mark (#1C) and the arches
; (#1D, #1E), the demo's logo (#36, #37), and the gate's flags each frame
; (ro_gate_or_arches, gate_step's; ro_masks_again, the race loop's), each
; written to its spec, under the names their callers use.  The variables are
; the logic's, in their pages (ram_vars.asm).  In base 1 with the logic
; (logic.asm).

; --- the move ---------------------------------------------------------------------
; each of the moving objects' steps (while v_objects_still is 0): its depth (+10, +11)
; 6 x v_speed on, 16 bits, the new high byte in A: #30 up gone, else kept
; (the low byte stored first).  Inline in each (their speed's), as:
;       ld hl,(v_speed) : ld c,l : ld b,h : add hl,hl : add hl,bc : add hl,hl
;       ld a,l : add a,(iy+11) : ld l,a : ld a,h : adc a,(iy+10)
;       cp #30 : jr nc,(gone) : ld (iy+11),l : ld (iy+10),a

; --- the signs ---------------------------------------------------------------------
; ro_sign_left (types 5-7, on the left) and ro_sign_right (8, on the right): while time is
; left (v_time not 0); at the first step (+18's bit 7 clear) the sign's frame
; (+19, the stage's lists') the sign's request (v_sign_frame), +19 the sign's
; first picture (#2E, #34), bit 7 on; then moved (v_objects_still 0), its place on
; the screen (pr_roadside_left, pr_roadside_right: off it, not drawn), its picture and sprite
; (ro_show)
ro_sign_left:
        bit 7,(iy+18)
        jr z,ro_l_new
        ld a,(v_time)
        or a
        ret z
ro_l_on:
        ld a,(v_objects_still)
        or a
        jr nz,ro_l_place
        ld hl,(v_speed)
        ld c,l
        ld b,h
        add hl,hl
        add hl,bc
        add hl,hl
        ld a,l
        add a,(iy+11)
        ld l,a
        ld a,h
        adc a,(iy+10)
        cp #30
        jr nc,ro_gone
        ld (iy+11),l
        ld (iy+10),a
ro_l_place:
        call pr_roadside_left
        jr ro_show
ro_l_new:
        ld a,(v_time)
        or a
        ret z
        ld a,(iy+19)
        ld (v_sign_frame),a
        ld (iy+19),#2E
        set 7,(iy+18)
        jr ro_l_on

ro_sign_right:
        bit 7,(iy+18)
        jr z,ro_r_new
        ld a,(v_time)
        or a
        ret z
ro_r_on:
        ld a,(v_objects_still)
        or a
        jr nz,ro_r_place
        ld hl,(v_speed)
        ld c,l
        ld b,h
        add hl,hl
        add hl,bc
        add hl,hl
        ld a,l
        add a,(iy+11)
        ld l,a
        ld a,h
        adc a,(iy+10)
        cp #30
        jr nc,ro_gone
        ld (iy+11),l
        ld (iy+10),a
ro_r_place:
        call pr_roadside_right
        jr ro_show
ro_r_new:
        ld a,(v_time)
        or a
        ret z
        ld a,(iy+19)
        ld (v_sign_frame),a
        ld (iy+19),#34
        set 7,(iy+18)
        jr ro_r_on

; gone: no type
ro_gone:
        ld (iy+0),0
        ret

; a drawn object's picture: +19 and its depth's (ro_pics by +10), then the
; depth lists and its sprite (pl_add)
ro_show:
        ld a,(iy+10)
        add a,ro_pics&#FF
        ld c,a
        ld b,ro_pics>>8
        ld a,(bc)
        add a,(iy+19)
        ld (iy+1),a
        jp pl_add

; --- the start grid's cars ---------------------------------------------------------
; ro_grid_left (type 9, the left of a row) and ro_grid_right (#0A, the right): moved
; (v_objects_still 0), their place (pr_roadside_left, pr_roadside_right), their picture and sprite (ro_show)
ro_grid_left:
        ld a,(v_objects_still)
        or a
        jr nz,ro_gl_place
        ld hl,(v_speed)
        ld c,l
        ld b,h
        add hl,hl
        add hl,bc
        add hl,hl
        ld a,l
        add a,(iy+11)
        ld l,a
        ld a,h
        adc a,(iy+10)
        cp #30
        jr nc,ro_gone
        ld (iy+11),l
        ld (iy+10),a
ro_gl_place:
        call pr_roadside_left
        jr ro_show

ro_grid_right:
        ld a,(v_objects_still)
        or a
        jr nz,ro_gr_place
        ld hl,(v_speed)
        ld c,l
        ld b,h
        add hl,hl
        add hl,bc
        add hl,hl
        ld a,l
        add a,(iy+11)
        ld l,a
        ld a,h
        adc a,(iy+10)
        cp #30
        jr nc,ro_gone
        ld (iy+11),l
        ld (iy+10),a
ro_gr_place:
        call pr_roadside_right
        jr ro_show

; --- the gates ---------------------------------------------------------------------
; ro_gate_wait (type #0B, the fork's gate waiting): the slot's bytes 1-31 0
; (ob_slot_clear); at the distance run (v_distance) #1A0 and past, the type one on
ro_gate_wait:
        call ob_slot_clear
        ld hl,(v_distance)
        ld de,-#1A0
        add hl,de
        ret nc
        inc (iy+0)
        ret

; ro_checkpoint (#0C, the checkpoint's gate): moved (v_objects_still 0), and its size by its
; depth (ro_gate) the gate's (v_gate_size), 0 when gone; not drawn
ro_checkpoint:
        ld a,(v_objects_still)
        or a
        ret nz
        ld hl,(v_speed)
        ld c,l
        ld b,h
        add hl,hl
        add hl,bc
        add hl,hl
        ld a,l
        add a,(iy+11)
        ld l,a
        ld a,h
        adc a,(iy+10)
        cp #30
        jr nc,ro_gate_off
        ld (iy+11),l
        ld (iy+10),a
        add a,ro_gate&#FF
        ld l,a
        ld h,ro_gate>>8
        ld a,(hl)
        ld (v_gate_size),a
        ret
ro_gate_off:
        xor a
        ld (iy+0),a
        ld (v_gate_size),a
        ret

; --- the arches ------------------------------------------------------------------
; ro_arch_mark (#1C, the arches' mark): gone; v_fork_steer 0: v_fork_steer and v_arches_on (the
; arches on) #FF; else v_arches_on 0, v_fork_steer 1
ro_arch_mark:
        xor a
        ld (iy+0),a
        ld hl,v_fork_steer
        or (hl)
        jr nz,ro_mark_off
        dec a
        ld (hl),a
        ld (v_arches_on),a
        ret
ro_mark_off:
        ld (hl),1
        xor a
        ld (v_arches_on),a
        ret

; ro_arch_start (#1D): the slot's bytes 1-31 0, the type one on (#1E)
ro_arch_start:
        call ob_slot_clear
        inc (iy+0)
        ret

; a sign's or a grid car's picture by its depth (+10 0-#2F:
; ro_pics), the checkpoint gate's size (ro_gate) and an arch's (ro_arch), each
; in a page (here, where no jr crosses them; the asserts fail a build where
; one would cross a page's end): the course set's (its sizes.txt, ours
; without one: tools/native/sizes.py), as rehost.py writes them, 48
; bytes each
        include "sizes_ro.asm"      ; (ro_pics, ro_gate, ro_arch)
        assert ro_gate == ro_pics+#30 && ro_arch == ro_gate+#30
        assert ro_pics>>8 == (ro_pics+#2F)>>8
        assert ro_gate>>8 == (ro_gate+#2F)>>8
        assert ro_arch>>8 == (ro_arch+#2F)>>8

; ro_arch_step (#1E, an arch): moved (v_objects_still 0), and its size (+1) by its depth
; (ro_arch); not drawn (arch.asm draws the arches)
ro_arch_step:
        ld a,(v_objects_still)
        or a
        ret nz
        ld hl,(v_speed)
        ld c,l
        ld b,h
        add hl,hl
        add hl,bc
        add hl,hl
        ld a,l
        add a,(iy+11)
        ld l,a
        ld a,h
        adc a,(iy+10)
        cp #30
        jr nc,ro_arch_off
        ld (iy+11),l
        ld (iy+10),a
        add a,ro_arch&#FF
        ld l,a
        ld h,ro_arch>>8
        ld a,(hl)
        ld (iy+1),a
        ret
ro_arch_off:
        ld (iy+0),0
        ret

; --- the time up's sign ------------------------------------------------------------
; ro_timeup_start (type #18, slot 0 when the time is out: clock_tick's): the goal on
; (v_goal) or time left (v_time): gone; else the slot's bytes 1-31 0, type
; #19, its picture (+1) #9A, x (+2) #60, y (+4) #50, the sign's request
; (v_sign_frame) #50
ro_timeup_start:
        ld a,(v_time)
        ld c,a
        ld a,(v_goal)
        or c
        jr nz,ro_up_off
        call ob_slot_clear
        inc (iy+0)
        ld (iy+1),#9A
        ld (iy+2),#60
        ld a,#50
        ld (iy+4),a
        ld (v_sign_frame),a
        ret

; ro_timeup_step (#19): its sprite (sat_out) while v_objects_still; else the goal on or time
; left: gone; else the time up's state (v_state #0C) and its sprite
ro_timeup_step:
        ld a,(v_objects_still)
        or a
        jp nz,sat_out
        ld a,(v_time)
        ld c,a
        ld a,(v_goal)
        or c
        jr nz,ro_up_off
        ld a,#0C
        ld (v_state),a
        jp sat_out
ro_up_off:
        ld (iy+0),0
        ret

; --- the logo --------------------------------------------------------------------
; ro_logo_start (type #36, the demo's slot 0): the slot's bytes 1-31 0, type #37,
; its picture (+1) #F7, y (+4) #54
ro_logo_start:
        call ob_slot_clear
        inc (iy+0)
        ld (iy+1),#F7
        ld (iy+4),#54
        ret

; ro_logo_step (#37): in state 2 (v_state), picture #F7 and +27 0, not drawn; else
; +27 one less, past 0 (its bit 7) #1F again in state 3, else 7, and the
; next picture (+1 + 1; from #F7 to #FE, #F5); its sprite (sat_out)
ro_logo_step:
        ld a,(v_state)
        sub 2
        jr z,ro_logo_still
        dec (iy+27)
        jp p,sat_out
        dec a
        ld a,#1F
        jr z,ro_logo_n
        ld a,7
ro_logo_n:
        ld (iy+27),a
        ld a,(iy+1)
        cp #F7
        jr c,ro_logo_on
        inc a
        jr z,ro_logo_put            ; (#FF: 0)
        ld a,#F4
ro_logo_on:
        inc a
ro_logo_put:
        ld (iy+1),a
        jp sat_out
ro_logo_still:
        ld (iy+1),#F7
        ld (iy+27),a                ; (0)
        ret

; --- the gate's flags --------------------------------------------------------------
; ro_gate_or_arches (gate_step's, the race loop's, each frame): with no gate (v_gate_size 0)
; the arches' sizes (arch_tiles); else gate_none (natively the arches off)
ro_gate_or_arches:
        ld a,(v_gate_size)
        or a
        jp z,arch_tiles
        jp gate_none

; ro_masks_again (the race loop's, each frame): the gate (v_gate_size not 0), or with the
; arches on (v_arches_on) one of slots 5-10 an arch (#1E) of a size (+1 not 0):
; gate_masks (the masks taken again); neither on, at once
ro_masks_again:
        ld a,(v_gate_size)
        ld hl,v_arches_on
        or (hl)
        ret z
        ld a,(v_gate_size)
        or a
        jp nz,gate_masks
        ld hl,v_slot5+1
        ld de,#20
        ld b,6
        assert ((v_slot5+1)&#1F) == 1
ro_arches:
        dec l
        ld a,(hl)
        inc l
        cp #1E
        jr nz,ro_arches_next
        ld a,(hl)
        or a
        jp nz,gate_masks
ro_arches_next:
        add hl,de
        djnz ro_arches
        ret
