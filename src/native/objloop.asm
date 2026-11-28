; The object loop and an object's slot cleared: ours, written to their specs,
; under the names their callers use: ob_loop (race.asm's race_loop and
; course_loop, the countdown's cd_step, states.asm's tit_card, title_step,
; timeup_step and map_step, goal.asm's goal_ending_start and goal_ending_step)
; and ob_slot_clear (the objects' starts: carobj.asm's, roadside.asm's,
; traffic.asm's, states.asm's mk_start).  The jump through a table only
; ob_loop uses is in ob_type here.

; ob_loop: a step of the objects.  The sprite table's next places first
; (v_sat_x_next its x's and tiles, v_sat_x; v_sat_y_next its y's, v_sat), then each of the
; 16 slots in turn (v_slots on, 32 bytes each; IY the slot): its type t, the
; slot's +0 bits 0-6, 0 none, else its step, the objects' table's t-th
; word (obj_types, base 0), called with IY the slot;
; then the sprites' end, #D0 at v_sat_y_next's place as the steps left it
ob_loop:
        ld iy,v_slots
        ld b,16
        ld de,#0020                 ; (a slot's step: again after a type's)
        ld hl,v_sat_x
        ld (v_sat_x_next),hl
        ld l,v_sat&#FF              ; (v_sat at a page's start: asserted)
        ld (v_sat_y_next),hl
ob_slot:
        ld a,(iy+0)
        add a,a                     ; (2 x the type, bit 7 out: 0, none)
        jr z,ob_next
        push bc
        call ob_type
        ld de,#0020
        pop bc
ob_next:
        add iy,de
        djnz ob_slot
        ld hl,(v_sat_y_next)
        ld (hl),#D0
        ret
ob_type:                            ; (A 2 x the type: the table's word at
        ld c,a                      ; obj_types + A - 2, its high byte first;
        ld b,0                      ; then the type's step, back to ob_slot)
        ld hl,obj_types-1
        add hl,bc
        ld d,(hl)
        dec hl
        ld e,(hl)
        ex de,hl
        jp (hl)
        assert (v_sat&#FF) == 0 && v_sat_x == v_sat+#80

; ob_slot_clear: an object's slot cleared: its bytes 1-31 0 (IY the slot, 32
; bytes on a 32-byte edge: its +0, the type, kept), the first, then 15
; turns of 2; HL the slot's +31
ob_slot_clear:
        push iy
        pop hl
        xor a
        inc l
        ld (hl),a
        ld b,15
ob_clear:
        inc l
        ld (hl),a
        inc l
        ld (hl),a
        djnz ob_clear
        ret
        assert (v_slots&#1F) == 0

; (padded to 72 bytes: ob_type, ob_loop and ob_slot_clear's place, so that
; the logic after it stays in place)
        ds 72-($-ob_loop)
