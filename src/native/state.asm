; The render state: what the logic hands the renderer each step (15 Hz).
; In the tests, written by the harness from a trace, at step (the same
; layout as its records, then the record's number).

rs:
rs_state:       db 0            ; the game's state ($C102)
rs_shape:       db #FF          ; road shape (#FF: none)
rs_phase:       db 0            ; band phase, 0-5
rs_scroll:      ds 50           ; per line (pair): its scroll
        assert (rs_scroll&#FF)+50 <= 256    ; (road.asm road_frame: one page)
rs_masks:       ds 26           ; per row (4 lines): bytes masked, #80 from the left
rs_car_frame:   db 0
rs_car_top:     db 0            ; the car's top logic line (0: none)
rs_score:       ds 4            ; BCD
rs_time:        db 0            ; BCD
rs_speed:       dw 0
rs_gear:        db 0
rs_hud:         db 0            ; the HUD shown
rs_sprites:     ds 1+64*3       ; n, then (y, x, tile)
rs_end:
        assert rs_end - rs == 283
rs_n:           dw 0            ; (the trace record's number)
