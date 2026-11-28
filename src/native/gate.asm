; The checkpoints' gate: shown by v_gate_size (8 far .. 1 near:
; ro_gate_or_arches), where the horizon is (the horizon gone while it
; shows).  CROSS COUNTRY's own, an arch over the
; road (tools/native/gate.py: per size its cells, from line pair 10 down;
; sizes 1 and 2 size 3's), is read from the disc into screen A's tails as
; a stage's horizon is (horizon.py gate_streams, GATE_HZ: the horizon off
; then, no magic), when v_gate_size is set; when it is 0 again the stage's
; horizon is read back (gate_step, the race loop's).
; Each frame of it (start.asm's start_frame) its lines are drawn again
; before the road (KEY_STALE: no sprites' leftovers), on a screen that
; showed it once more, and its cells over them after the road and the
; horizon, pen 0 not drawn (the sprites over them), moved with the road:
; the camera is the car's, so the gate goes by the road's scroll at its
; feet.  Here for room (base 0, before spr_cnt; gate_at at the
; core's end).

GATE_T0         equ HZ_T+#40        ; T0's: per size its cells' address, count
GATE_MAGIC      equ HZ_T+60
GATE_MAGIC_V    equ #A55A
GATE_SHOWN      equ HZ_T+#800+60    ; per screen (A, B): it showed the gate
GATE_P0         equ 10              ; (its first line pair: gate.py TOP)

; the race loop's (C0 paged): the gate's cells, or the horizon back, from the
; disc; then ro_gate_or_arches
gate_step:
        ld hl,gate_got
        ld a,(v_gate_size)
        or a
        ld a,(hl)
        jr z,gate_step_off
        or a
        jp nz,ro_gate_or_arches
        inc (hl)
        ld a,GATE_HZ
        jr gate_step_read
gate_step_off:
        or a
        jp z,ro_gate_or_arches
        ld (hl),0
        ld a,(v_stage)
gate_step_read:
        call hz_stage
        jp ro_gate_or_arches

; start_frame's (C6 paged), before the road: gate_c (its size, 0: none);
; the hidden screen's lines again if it shows it, or showed it
gate_frame:                         ; (c kept)
        xor a
        ld hl,(GATE_MAGIC)
        ld de,GATE_MAGIC_V
        sbc hl,de
        jr nz,gate_frame_c
        ld hl,v_gate_size
        call peek1
gate_frame_c:
        ld (gate_c),a
        ld e,a
        ld hl,(START_IX)
        ld a,(hl)
        ld hl,GATE_SHOWN
        cp CRTC_A
        jr z,gate_frame_scr
        inc hl
gate_frame_scr:
        ld a,(hl)
        ld (hl),e
        or e
        ret z
        ld hl,road_ln_kmask+GATE_P0
        ld b,LINES-GATE_P0
gate_frame_stale:
        ld (hl),KEY_STALE
        inc hl
        djnz gate_frame_stale
        ret

; after the road and the horizon: its cells (line pair, byte, image), all
; moved by gate_at's shift; a cell's bytes as they are (pen 0 not drawn)
; unless one of them is part see-through (its byte | 1: masked; the arch's
; but a few, gate.py) or the cell is cut at the window's edges (bytes 0-63:
; those off it not drawn); one wholly off it not drawn
gate_draw:
        ld a,(gate_c)
        or a
        ret z
        call gate_at                ; (core.asm): hl -> its cells, b their
gate_cell:                          ; count; the shift
        push bc
        ld b,(hl)                   ; its line pair
        inc hl
        ld a,(hl)                   ; its byte (| 1: masked)
        inc hl
        ld e,(hl)                   ; its image
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ld hl,gate_bytes
        bit 0,a
        jr z,gate_cell_x
        dec a
        ld hl,gate_byte
gate_cell_x:
gate_dx equ $+1
        add a,0                     ; (gate_at's)
        ld c,a
        cp SCR_W-3
        jr c,gate_cell_rows
        ld hl,gate_byte             ; cut,
        add a,3
        cp SCR_W+3
        jr nc,gate_cell_off         ; or off the window
gate_cell_rows:
        ld (gate_row_put+1),hl
        ld a,b
        ld b,4
gate_row:
        push bc
        push af
        ld l,a
        ld h,0
        add hl,hl
        push de
        ld de,(road_lines)
        add hl,de
        pop de
        ld a,(hl)
        inc hl
        ld h,(hl)
        add a,c
        ld l,a                      ; (no line crosses a page; cut, l wraps
gate_row_put:                       ; in it)
        jp gate_bytes
gate_bytes:                         ; (as they are)
        repeat 4
        ld a,(de)
        or a
        jr z,$+14                   ; (past ROAD_PUT2)
        ROAD_PUT2
        inc de
        inc l
        rend
gate_row_next:
        pop af
        inc a
        pop bc
        djnz gate_row
gate_cell_off:
        pop hl
        pop bc
        dec b
        jp nz,gate_cell
        ret
gate_byte:                          ; (masked; cut, byte by byte: xh its x)
        ld xh,c
        ld b,car_mask>>8
        ld xl,4
gate_byte_on:
        ld a,xh
        cp SCR_W
        jr nc,gate_byte_next
        ld a,(de)
        or a
        jr z,gate_byte_next
        ld c,a
        ld a,(bc)
        and (hl)
        or c
        ROAD_PUT2
gate_byte_next:
        inc xh
        inc de
        inc l
        dec xl
        jr nz,gate_byte_on
        jp gate_row_next
