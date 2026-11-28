; The player, native: steering and distance (st_steer: ours, steer.asm),
; engine, gears and speed (en_step: ours, engine.asm), the car's and its
; smoke's objects with the crash states (ours: carobj.asm), collisions
; (traffic.asm's).
; Here: what the renderer takes from them.

player_out:
        call sprites_out
        call img_step               ; (core.asm: the traffic's models for that table
                                    ; at the race loop's end; then car_lean: v_car_frame,
                                    ; leaning as just read)
        ld a,(car_top)
        ld (rs_car_top),a
        ld hl,(v_speed)
        ld (rs_speed),hl
        ld a,(v_gear)
        ld (rs_gear),a
        ret

car_top:        db 0

