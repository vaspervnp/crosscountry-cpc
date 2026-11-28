; The engine: the physics' start (en_init: the race's start's and the demo's)
; and a step of the engine (en_step: the race loop's, twice a frame; the
; countdown's): the controls, the gears, the revs and the speed they give,
; each under the names their callers use.  The variables are the logic's,
; in their pages (ram_vars.asm); the tables bank 9's and the numbers the
; course set's (its physics.txt, cross/'s without one: rehost.py's
; physics_tables.asm and physics_data.asm's EN_ equs).  In base 1 with the logic
; (logic.asm, after project.asm: en_step's controls and a crash first, then
; its tables from a page's start, then the rest).

; --- a step ------------------------------------------------------------------------
; en_step: the controls (the pedal, the brake, the gear), a crash's slowing,
; else the gears, the revs and the speed they give
en_step:
        ld a,(v_demo_drive)
        or a
        jp nz,en_demo
        ld a,(v_hud_off)
        or a
        ld a,#20                    ; (the HUD off: the pedal down alone)
        jr nz,en_brake
        ld a,(v_pad)                ; (the pad; the paddle out: v_paddle 0 natively)
        ld c,a
        and 3
        jr z,en_held                ; (no gear's button: as it was)
        rra
        ld (v_gear),a                ; (1 the high, over the low's)
en_held:
        ld a,c
en_brake:                           ; A: bit 4 the brake, bit 5 the pedal
        ld c,a
        and #10
        add a,#F0
        sbc a,a
        ld l,a
        ld h,0
        ld (v_brake),hl
        ld a,(v_gear)
        ld b,a
en_pedal:                           ; C's bit 5 the pedal, B the gear
        ld hl,0
        bit 5,c
        jr z,en_pull
        ld a,(v_bump_steps)                ; (a bump's push on: none)
        or a
        jr nz,en_pull
        ld a,(v_goal)
        ld e,a
        ld a,(v_time)
        or e
        jr z,en_pull                ; (the time out but at the goal: none)
        ld a,(v_off_road)
        ld l,#FF
        or a
        jp nz,en_sand
en_pull:
        ld (v_pedal),hl
        ld a,(v_crash)
        or a
        jp z,en_gears               ; (no crash)
; a crash (v_crash): the speed less a 32nd (x 248 / 256), the revs, the gear
; and the gear set 0, v_revs_fade 0, the ratio #1000
en_crash:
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
        ld c,l
        ld l,h
        ld h,a
        ex de,hl
        xor a
        sub c
        sbc hl,de
        ld (v_speed),hl
        xor a
        ld (v_revs_fade),a
        ld h,a
        ld l,a
        ld (v_gear),hl
        ld (v_revs),hl
        ld (v_revs_frac),hl
        ld h,#10
        ld (v_ratio),hl
        ret

        align 256
; the torque by the revs' high word (#FF and up its last), the ratios, v_ratio_index's
; 0-#1F, then their squares' bits 12-27 (the pedal's pull: en_squares =
; en_ratios + #40, both in this page): bank 9's (the course set's:
; rehost.py's)
        include "physics_tables.asm" ; (en_torque, en_ratios, en_squares)
        assert en_ratios == en_torque+#100
        assert en_squares == en_ratios+#40

; the gears (standing: en_stand), then the revs and the speed they give
en_gears:
        ld a,(v_under_way)
        or a
        jp z,en_stand
        ld a,(v_shift_steps)
        or a
        jr nz,en_ratio              ; (a shift going on: the gears wait)
        ld hl,v_gear_set
        ld a,(v_gear)
        or a
        jr nz,en_high
        cp (hl)
        jr nz,en_down
        ld hl,(v_speed)               ; (the low gear's squeal: under #50 with the
        ld a,h                      ; pedal at #E0 or more)
        or a
        jr nz,en_low
        ld a,l
        cp #50
        jr nc,en_low
        ld hl,(v_pedal)
        ld a,h
        or a
        jr nz,en_squeal
        ld a,l
        cp #E0
        jr c,en_low
en_squeal:
        ld a,1
        ld (v_squeal),a
en_low:                             ; (the ratio's place toward #10: one up, or 4 down)
        ld a,(v_ratio_index)
        sub #10
        jr z,en_ratio
        jr c,en_low_up
        sub 4
        jr nc,$+3
        xor a
        add a,#10
        jr en_place
en_low_up:
        add a,#11
        jr en_place
en_high:                            ; (the ratio's place toward #1F, one up)
        ld a,(hl)
        dec a
        jr nz,en_up
        ld a,(v_ratio_index)
        cp #1F
        jr z,en_ratio
        inc a
en_place:
        ld (v_ratio_index),a
        jr en_ratio
en_up:
        ld (hl),1
        ld hl,EN_TOP_HI
        jr en_shift
en_down:
        ld (hl),0
        ld hl,EN_TOP_LO
en_shift:                           ; (a shift: the top speed HL, 4 steps' fade)
        ld (v_top_speed),hl
        ld a,4
        ld (v_shift_steps),a

; the revs (v_revs:v_revs_frac) over the ratio as it was, times the ratio now
en_ratio:
        ld a,(v_ratio_index)
        add a,a
        ld l,a
        ld h,en_ratios>>8
        ld e,(hl)
        inc l
        ld d,(hl)
        ld hl,(v_ratio)
        ld (v_ratio),de
        or a
        sbc hl,de
        jr nz,en_new
        ld hl,(v_revs_frac)               ; (the same: the revs less the remainder)
        ld c,l
        ld a,h
        ld hl,(v_revs)
        call math_div16
        ex de,hl
        ld hl,(v_revs_frac)
        or a
        sbc hl,de
        ex de,hl
        ld hl,(v_revs)
        jr nc,en_revs
        dec hl
        jr en_revs
en_new:
        add hl,de
        push de
        ex de,hl
        ld hl,(v_revs_frac)
        ld c,l
        ld a,h
        ld hl,(v_revs)
        call math_div16
        pop bc
        call math_mul16
        ex de,hl
en_revs:                            ; HL:DE the revs so
        push hl
        push de
        ld a,(v_shift_steps)
        or a
        jr nz,en_shifting
        ld a,(v_revs_fade)
        or a
        jp nz,en_last
        ex de,hl
        ld hl,(v_pedal)
        or a
        sbc hl,de
        jr z,en_zero
        jr c,en_slow
        ld a,d                      ; (under the pedal: up by the torque at
        or a                        ; them, x 2 under #14, x 2 under way,
        ld a,e                      ; times the ratio's square)
        jr z,$+4
        ld a,#FF
        ld l,a
        ld h,en_torque>>8
        ld e,(hl)
        ld hl,(v_speed)
        ld a,h
        or a
        jr nz,en_fast
        ld a,l
        cp #14
        jr nc,en_fast
        sla e
en_fast:
        ld a,(v_under_way)
        or a
        jr z,$+4
        sla e
        ld d,0
        ld a,(v_ratio_index)
        add a,a
        add a,en_squares&#FF
        ld l,a
        ld h,en_squares>>8
        ld c,(hl)
        inc l
        ld b,(hl)
        call math_mul16
        jr en_brakes
en_zero:
        ld d,h
        ld e,l
        jr en_brakes
en_slow:                            ; (past it: down by 68 x the ratio, 272 x off
        ld hl,(v_ratio)               ; the road)
        ld d,h
        ld e,l
        xor a
        add hl,hl
        rla
        add hl,hl
        rla
        add hl,hl
        rla
        add hl,hl
        rla
        add hl,de
        adc a,0                     ; (17 x)
        ld c,a
        ld a,(v_off_road)
        or a
        ld a,c
        ld b,2
        jr z,$+4
        ld b,4
        add hl,hl
        rla
        djnz $-2
        ex de,hl
        ld c,a
        ld hl,0
        or a
        sbc hl,de
        ld a,b
        sbc a,c
        ld e,a
        sbc a,a
        ld d,a
        jr en_brakes
en_shifting:                        ; (a shift's 4 steps: the last change faded;
        dec a                       ; at their end, the revs past #E0 with the
        ld (v_shift_steps),a                ; pedal at #E0 or more, v_revs_fade its excess:
        jr nz,en_sh_fade            ; the fade's steps after)
        ld a,h
        or a
        jr nz,en_sh_hot
        ld a,#E0
        cp l
        jr nc,en_sh_fade
en_sh_hot:
        ld hl,(v_pedal)
        ld bc,-#E0
        add hl,bc
        jr nc,en_sh_fade
        ld a,l
        ld (v_revs_fade),a
en_sh_fade:
        ld hl,(v_revs_change_frac)
        ld de,(v_revs_change)
        call en_fade
        ld a,(v_revs_fade)
        or a
        jr z,en_brakes
        jr en_fading
en_last:                            ; (v_revs_fade's steps: the last change faded, v_squeal
        ld hl,(v_revs_change_frac)               ; the steps left from 8)
        ld de,(v_revs_change)
en_fading:
        call en_fade
        ld a,(v_revs_fade)
        dec a
        ld (v_revs_fade),a
        cp 8
        jr c,en_brakes
        ld (v_squeal),a
en_brakes:                          ; DE:HL the change; the brake's -its fall
        ld a,(v_brake)                    ; (-the brake's fall: its bytes 1-3, the
        or a                            ; low byte 0, EN_BRAKE_H, EN_BRAKE_E, #FF)
        jr z,en_change
        ld a,h
        add a,EN_BRAKE_H
        ld h,a
        ld a,e
        adc a,EN_BRAKE_E
        ld e,a
        ld a,d
        adc a,#FF
        ld d,a
en_change:
        ld (v_revs_change_frac),hl
        ld (v_revs_change),de
        pop bc
        add hl,bc
        ex de,hl
        pop bc
        adc hl,bc
        ld a,h                      ; (0 to #13C:0000)
        or a
        jr z,en_rev_ok
        jp m,en_rev_0
        dec a
        jr nz,en_rev_top
        ld a,l
        cp #3C
        jr c,en_rev_ok
en_rev_top:
        ld hl,#013C
        ld de,0
        jr en_rev_ok
en_rev_0:
        ld hl,0
        ld d,h
        ld e,h
en_rev_ok:
        ld (v_revs_frac),de
        ld (v_revs),hl
        ld a,(v_start_revs_steps)
        or a
        call nz,en_shown

; the speed the revs give: (v_revs x 425) & ~#F, 8 bits up, over the ratio,
; x 9 / 512, v_top_speed at most
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,de                   ; (25 x)
        ld d,h
        ld e,l
        xor a
        add hl,hl
        rla
        add hl,hl
        rla
        add hl,hl
        rla
        add hl,hl
        rla
        add hl,de
        adc a,0                     ; (425 x: A:HL)
        ld b,a
        ld a,l
        and #F0
        ld l,h
        ld h,b
        ld c,0
        ld de,(v_ratio)
        call math_div16
        ld h,d
        ld l,e
        xor a
        add hl,hl
        rla
        add hl,hl
        rla
        add hl,hl
        rla
        add hl,de
        adc a,0
        rra
        ld d,a
        ld a,h
        rra
        ld e,a
        ld hl,(v_top_speed)
        or a
        sbc hl,de
        jr nc,$+6
        ld de,(v_top_speed)

; the speed: 0 standing; else to it by 2 (down by EN_BRAKE_STEP braking)
        ld a,(v_under_way)
        or a
        ld hl,0
        jr z,en_speed
        ld hl,(v_speed)
        or a
        sbc hl,de
        jr c,en_faster
        ld bc,2
        ld a,(v_brake)
        or a
        jr z,$+4
        ld c,EN_BRAKE_STEP
        sbc hl,bc
        jr c,en_target
        add hl,de
        jr en_speed
en_faster:
        ld bc,2
        add hl,bc
        jr c,en_target
        add hl,de
        jr en_speed
en_target:
        ex de,hl
en_speed:
        ld (v_speed),hl
        ret

en_sand:                            ; (off the road, v_off_road A: #99 in the low
        cp 2                        ; gear, #4C in the high; 2.5 x but at 2)
        ld a,b
        jr z,en_sand_2
        or a
        ld hl,#017E
        jp z,en_pull
        ld hl,#00BE
        jp en_pull
en_sand_2:
        or a
        ld l,#99
        jp z,en_pull
        ld l,#4C
        jp en_pull


; the controls' other way: the demo's drive
en_demo:                            ; (v_demo_drive: the demo's drive, the gear by the
        ld a,(v_gear)                ; speed, the brake v_demo_brake's; the pedal's by the
        ld b,a                      ; gear as it was)
        ld hl,(v_speed)
        ld de,-#A0
        add hl,de
        sbc a,a
        and 1
        ld (v_gear),a
        ld a,(v_demo_brake)
        or a
        ld hl,0
        jr z,$+4
        ld l,#FF
        ld (v_brake),hl
        ld c,#20                    ; (the pedal down: the paddle out, v_paddle 0
        jp en_pedal                 ; natively)

; standing (v_under_way 0: the ratio's place 0): after a crash's wait (v_crash_wait on,
; v_crash_wait_steps its steps), or in the race (v_state #0A) or the demo's (5), under
; way: v_under_way 1, v_start_revs the revs' high word, the ratio's place (EN_START,
; less the torque at them) / 4, v_start_pedal the pedal, v_start_revs_steps #0E
en_stand:
        ld h,a
        ld l,a
        ld (v_ratio_index),hl
        ld hl,v_crash_wait
        or (hl)
        jr z,en_st_race
        ld l,v_crash_wait_steps&#FF
        dec (hl)
        jp nz,en_ratio
        ld l,v_crash_wait&#FF
        ld (hl),0
        jr en_go
en_st_race:
        ld a,(v_state)
        cp 5
        jr z,en_go
        cp #0A
        jp nz,en_ratio
en_go:
        ld a,1
        ld (v_under_way),a
        ld hl,(v_pedal)
        ld (v_start_pedal),hl
        ld hl,#000E
        ld (v_start_revs_steps),hl
        ld hl,(v_revs)
        ld (v_start_revs),hl
        ld a,h
        or a
        ld a,l
        jr z,$+4
        ld a,#FF
        ld l,a
        ld h,en_torque>>8
        ld a,EN_START
        sub (hl)
        rra
        rra
        and #3F
        ld l,a
        ld h,0
        ld (v_ratio_index),hl
        jp en_ratio


; the start's revs shown (v_start_revs_steps not 0: v_start_revs, falling toward the revs, at
; #1F at least; v_start_revs_steps one less but at 1, 2 in the high gear); HL the revs'
; high word, kept
en_shown:
        push hl
        ld a,h
        or a
        jr nz,en_sh_least
        ld a,l
        cp #1F
        jr nc,en_sh_least
        ld l,#1F
en_sh_least:
        ex de,hl
        ld hl,(v_start_revs)
        or a
        sbc hl,de
        jr c,en_shown_end
        add hl,de
        ld bc,(v_start_revs_steps)
        ld a,(v_pedal)
        or a
        jr z,$+4
        sbc hl,bc
        srl h
        rr l
        ld a,l
        sub e
        ld a,h
        sbc a,d
        jr c,en_sh_less
        srl h
        rr l
        srl b
        rr c
        ld a,l
        sub e
        ld a,h
        sbc a,d
        jr c,en_sh_less
        srl b
        rr c
en_sh_less:
        or a
        sbc hl,bc
        ld a,h
        or a
        jr nz,en_sh_st
        ld a,l
        cp #1F
        jr nc,en_sh_st
        ld l,#1F
en_sh_st:
        ld (v_start_revs),hl
        ld hl,v_start_revs_steps
        ld a,(v_gear)
        or a
        ld a,1
        jr z,$+3
        inc a
        cp (hl)
        jr z,en_shown_out
        dec (hl)
        jr en_shown_out
en_shown_end:
        xor a
        ld (v_start_revs_steps),a
en_shown_out:
        pop hl
        ret

; DE:HL = x less a 16th of it (x >> 4, its sign kept), x in DE:HL (DE its
; high word); BC lost
en_fade:
        push de
        push hl
        ld b,4
en_fade_4:
        sra d
        rr e
        rr h
        rr l
        djnz en_fade_4
        ld b,h
        ld c,l
        pop hl
        or a
        sbc hl,bc                   ; (the low words)
        ex (sp),hl
        sbc hl,de                   ; (the high, the low's borrow)
        ex de,hl
        pop hl
        ret

; --- the physics' start -------------------------------------------------------------
; en_init: v_top_speed EN_TOP_LO (the low gear's top speed), the
; revs' low word and the ratio's place #1F, the gear and the gear set 0, the
; ratio #1000
en_init:
        ld hl,EN_TOP_LO
        ld (v_top_speed),hl
        ld l,#1F
        ld (v_revs_frac),hl
        ld (v_ratio_index),hl
        ld l,h
        ld (v_gear),hl
        ld h,#10
        ld (v_ratio),hl
        ret
