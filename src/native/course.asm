; The course and the road: the race loop's road part, on the logic's
; variables (tools/native/course.py: Vxxxx in base 1).  Bank 3's lists
; are resident (course_data.asm); bank 5 (the curve profiles, the stage
; palettes) is C7, read through the core (peek5, copy5).

; the logic's addresses the code names: banked data (the logic's bank
; window at $8000), and the depth tables' bank 2
BANK_WIN        equ #8000

; the race's step (race_step): the race loop itself (v_paused is 0
; whenever flow_frame returns: flow_frame waits a pause out itself); its 7
; bytes room, so that race_loop keeps its address (bank 6's tails jump to
; it)
COURSE_AT:
race_step           equ race_loop
        ds 7

; the race loop (race_loop) and the traces' (course_loop): race.asm
        include "race.asm"

; (the road's shapes, gs_step and gs_flat_road, the curves, cv_step, and the
; background's scroll, cv_bg_scroll: geometry.asm)

; (the stages: the stage's end, the fork, the next stage and its checkpoint,
; stage_step, a stage's lists, objects and time, stage_lists, stage_objects, stage_time, and the
; band's phase and a stage's fading colours, ph_step by phases: stage.asm)

; lap_shown: the lap's time shown, a race
; step's while v_lap_shown isn't 0 (A, from race_loop's): v_lap_shown one less while the
; sign's request is the lap's (v_sign_frame #48: score.asm lap_time's) and the car
; isn't crashing (v_bend 0), else put away (0).  (Its banner, tiles in the
; ranking's page, is not drawn)
lap_shown:
        dec a
        ld c,a
        ld a,(v_sign_frame)
        sub #48
        ld hl,v_bend
        or (hl)                     ; (0: shown on)
        ld a,c
        jr z,lap_shown_left
        xor a
lap_shown_left:
        ld (v_lap_shown),a
        ret

; (the scroll table, tb_build, with the profile the other way, and the
; fork's both roads, tb_fork, and the row masks, rm_build: scroll.asm)
        include "scroll.asm"

; (race.asm, lap_shown and scroll.asm with SCROLL_PAD, padded to 605
; bytes, so that course_out and base 1 after it keep their addresses;
; race_step's 7 bytes, before race.asm, room)
COURSE_PAD      equ 605-($-COURSE_AT)
        ds COURSE_PAD
        assert $-COURSE_AT == 605

; --- the render state ---------------------------------------------------------
course_out:
        ld a,(v_shape)
        ld (rs_shape),a
        ld a,(v_band_phase+1)
        cp 6
        jr c,course_out_phase
        xor a
course_out_phase:
        ld (rs_phase),a
        ld a,(v_fork)                ; the scroll of logic lines 92 + 2i, within
        cp #02                      ; the table's page; in the fork's split
        ld a,v_scroll_table>>8               ; both roads, on alternate pairs: its
        jr nz,course_out_page       ; second table's on even ones, the
        inc a                       ; first's on odd ones (at a line the two
course_out_page:                    ; differ: the logic shows them on alternate
        ld (course_out_pg),a        ; lines, and the tables in turn)
        ld de,rs_scroll             ; (lines 92 and 94: the logic's copy leaves
        xor a                       ; them 0)
        ld (de),a
        inc de
        ld (de),a
        inc de
        ld l,182+8-3                ; (rows 190 + 4i, even: ldi's inc hl
        ld bc,48                    ; never carries into h; inc l wraps in
course_out_scroll:                  ; the page)
course_out_pg   equ $+1
        ld h,v_scroll_table>>8
        inc l
        inc l
        inc l
        ldi
        ld h,v_scroll_table>>8
        inc l
        inc l
        inc l
        ldi
        jp pe,course_out_scroll     ; (ldi's P/V: right after it)
        ld hl,mask_rows             ; (de: rs_masks, next)
        assert rs_masks == rs_scroll+50
        ld bc,26
        ldir
        ld a,(view)                 ; the horizon's (horizon.asm: in screen
        or a                        ; A's tails; a static screen's picture
        jr nz,course_out_hz         ; there: the race's first step's)
        ld hl,(v_bg_scroll)
        ld (HZ_B1),hl
        ld a,(v_horizon_row)
        ld (HZ_246),a
        ld a,(v_shape_rows)
        ld (HZ_192),a
course_out_hz:
        ld hl,v_score                 ; the HUD's (as tools/native/trace.py's
        ld de,rs_score              ; record): score, time, speed, gear,
        ld bc,4                     ; shown if $DE2B is 0
        ldir
        ld a,(v_time)
        ld (de),a
        ld hl,(v_speed)
        ld (rs_speed),hl
        ld a,(v_gear)
        ld (rs_gear),a
        ld a,(v_hud_off)
        sub 1
        sbc a,a
        ld (rs_hud),a
        jp stage_inks               ; (core.asm: the stage's colours)

MASK_N       equ 16
; (padded: so that depth_buf is in a page and the logic from flow.asm's
; FLOW_SP on keeps its addresses, traffic.asm's and roadside.asm's tables
; each in a page (their asserts), up to engine.asm's page, whose alignment
; would take any bytes saved; the screens' tails hold 136 bytes of the
; flow's rest: tools/native/tails.py, goal.asm's en_mover and the endings'
; objects' en_car to en_de0)
STAGE_PAD       equ 138             ; (stage.asm's end asserts it)
        ds STAGE_PAD
job12_due:      db 0                ; (the game's flow starts a race with 0)
phase_n:        db 1,1              ; band phase steps: before the first physics, after
depth_buf:      ds 96               ; the shape's depth table (v_depth_table)
mask_rows:      ds 2*MASK_N,#FF  ; per row: its mask (bytes, side)
        assert mask_rows>>8 == (mask_rows+2*MASK_N-1)>>8   ; (scroll.asm's rm_build: by inc l)
