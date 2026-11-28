; The objects, native: ours (logic.asm's includes), the object loop and
; every handler: the roadside objects, signs, the traffic and its AI, the
; spawners, the projection through the shape's depth table, the depth sort.
; Here: what the display does for them.

; sat_out's caller's part (base 1): the gate's tiles go to the
; display only; the second then has the masks taken again.  With the
; gate ro_gate_or_arches doesn't call arch_tiles: no arches then
gate_none:
        xor a
        ld (arch_on),a
        ret
gate_masks:
        ld a,#FF
        ld (v_masks_redo),a
        ret

; arch_tiles (ro_gate_or_arches's, the gate not shown): while v_arches_on is on, the arches' sizes
; (objects of type $1E, ro_arch_step's) 2-9 for arch.asm (arch_on: bit size - 2),
; and the stage's design (arch_pp: C its own, v_stage 12; 2a's the
; town's); not their tiles (the display's).  Its flags $C253-$C25A
; set and cleared in the call, and v_arch_size1 (size 1's: #FF, never cleared
; there, nothing reads it)
arch_tiles:
        ld hl,arch_town
        ld a,(v_stage)
        cp 12
        jr nz,arch_tiles_st
        ld hl,arch_tulips
arch_tiles_st:
        ld (arch_pp),hl
        ld c,0
        ld a,(v_arches_on)
        or a
        jr z,arch_tiles_on
        ld hl,v_slot5
        ld de,#0020
        ld b,6
arch_tiles_slot:
        ld a,(hl)
        cp #1E
        jr nz,arch_tiles_next
        inc l
        ld a,(hl)                   ; its size
        dec l
        sub 2
        jr nc,arch_tiles_size
        inc a                       ; (size 1: v_arch_size1 #FF; 0: none)
        jr nz,arch_tiles_next
        dec a
        ld (v_objects_still+1),a
        jr arch_tiles_next
arch_tiles_size:
        push bc
        inc a
        ld b,a
        xor a
        scf
arch_tiles_bit:
        rla
        djnz arch_tiles_bit
        pop bc
        or c
        ld c,a
arch_tiles_next:
        add hl,de
        djnz arch_tiles_slot
arch_tiles_on:
        ld a,c
        ld (arch_on),a
        ret

; the sprite table, as the renderer takes it (the logic's SAT, in base 0:
; objects_core.asm), and the car's top line (its top row's y, + 1)
sprites_out:
        ld hl,v_sat                 ; (l: the entry; v_sat 256-aligned)
        ld bc,v_sat_x                 ; (c: #80 -> 0 after 64 entries)
        ld de,rs_sprites+1
        xor a
        ld (car_top),a
sprites_out_one:                    ; (the car's top not found yet)
        ld a,(hl)
        cp #D0
        jr z,sprites_out_end
        ld (de),a
        inc de
        inc l
        ld a,(bc)
        ld (de),a
        inc de
        inc c
        ld a,(bc)
        ld (de),a
        inc de
        sub CAR_TOP_TILE            ; (the first of the car's top tiles)
        cp CAR_TOP_TILES
        jr c,sprites_out_car
sprites_out_xt:
        inc c
        jr nz,sprites_out_one
        jr sprites_out_end
sprites_out_car:
        dec l
        ld a,(hl)
        inc l
        inc a
        ld (car_top),a
        jr z,sprites_out_xt         ; (y #FF: none yet, as before)
        inc c
        jr z,sprites_out_end
sprites_out_fast:                   ; (found: the rest copied only)
        ld a,(hl)
        cp #D0
        jr z,sprites_out_end
        ld (de),a
        inc de
        inc l
        ld a,(bc)
        ld (de),a
        inc de
        inc c
        ld a,(bc)
        ld (de),a
        inc de
        inc c
        jr nz,sprites_out_fast
sprites_out_end:
        ld a,l
        ld (rs_sprites),a
        ret
        assert (v_sat & #FF) == 0 && v_sat_x == v_sat + #80

CAR_TOP_TILE    equ #6A             ; (the car's frames' top rows' tiles)
CAR_TOP_TILES   equ 10
