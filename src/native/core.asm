; Cross Country for the Amstrad CPC: the core and the renderer, driven by
; the logic's step (or the harness, which writes the render state).
;
; Base RAM 0 (&0000-&3FFF): this core.  &4000: base 1 or an extra bank;
; &8000 and &C000: the two screens, one shown while the other is drawn.
;
; The interrupt (300 Hz, IM 1 at &0038) counts frames at the VSYNC: there it
; shows the screen the main loop finished (CRTC R12/R13, read by the CRTC at
; the frame's start, after the VSYNC) with that frame's inks (pens 0-6
; only, the sky's and the road's, once the others are the race's:
; inks_part); and keeps the logic's clock, in the sound's periods: 15 steps
; a second (3/10 of a 50 Hz frame), the logic's race loop's; and every
; other period reads the keys (the taps the step would miss: keys_irq).
;
; The main loop runs the steps due, then brings the hidden screen up to the
; render state (src/native/state.asm) from what that screen shows, and has
; it shown at the next frame.

SCREEN_A        equ #8000
SCREEN_B        equ #C000
CRTC_A          equ #20             ; R12: the 16K page (bits 4-5)
CRTC_B          equ #30
GA_MODE         equ #8C             ; mode 0, both ROMs off
STACK           equ #4000
SECTOR_BUF      equ #3C00           ; 512 bytes (fdc.asm)
BANK5_CFG       equ #C7                 ; the logic's bank 5 (the curve profiles)
SOUND_CFG       equ #C6                 ; the sound (sound.asm), where the
                                        ; flow's code was kept
SOUND_TRACK     equ 32                  ; (its code; then the big songs)
        include "sound_slot.asm"        ; (SND_BASE, SND_SLOT)
SND_TICK        equ SND_BASE
SND_QUIET       equ SND_BASE+3


NATIVE_GAME     equ 1               ; (build/cpc/road_tables.asm: not the port's)
        org #0000
        di
        jp init
        include "disc_job_vec.asm"  ; (here for room)
        ds #38-$
; --- the interrupt ------------------------------------------------------------
irq:
        push af
        ld a,#F5                    ; PPI port B (#F5xx): bit 0 = VSYNC
        in a,(0)
        rra
        jr c,irq_vsync
irq_tick:
        ld a,(job_on)               ; a read from the disc going on
        or a                        ; (disc_job.asm)
        jr nz,irq_job
irq_jobbed:
        ld a,(snd_div)              ; the sound: every 5th (60 Hz)
        dec a
        jr z,irq_sound
irq_sound_wait:
        ld (snd_div),a
        pop af
        ei
irq_out:                            ; (tools/native/disc_test.py: back)
        ret
irq_job:                            ; (job_tick, snd_irq: af, bc kept here)
        push bc
        call job_tick
        pop bc
        jr irq_jobbed
irq_sound:                          ; the logic's clock, in the sound's periods
        ld a,(job_hold)             ; (60 a second, counted in the interrupts: a
        or a                        ; handler longer than two periods (6,656 us)
        ld a,(clock)                ; loses a request, the gate array keeping
        jr nz,irq_clock_on          ; one, and the clock is a period (3.3 ms)
        inc a                       ; behind for good. The disc job's long
irq_lim         equ $+1             ; handlers lose some, and so does the
        cp 4                        ; sound's costliest tick, past about 6,500
        jr c,irq_clock_on           ; NOPs, one each
        ld a,(steps_due)            ; (tools/native/sound_test.py's
        inc a                       ; budget). No frame is
        ld (steps_due),a            ; lost by them, but a frame's VSYNC can be
        xor a                       ; missed behind a long handler. Stopped
                                    ; while the game waits for the disc,
                                    ; disc_hold: no steps to catch up after with
                                    ; no picture, the sound on): a step every 4
                                    ; (15 a second); in a race every 5 (12:
                                    ; flow_sound, snd_irq), as the race loop (a
                                    ; frame more than its 4 jobs, mostly: 47
                                    ; jobs a second)
irq_clock_on:
        ld (clock),a
        push bc
        call keys_irq               ; (every other: the keys pressed)
        call snd_irq
        pop bc
        ld a,5
        jr irq_sound_wait
irq_vsync:                          ; a frame
        push hl
        ld hl,(frames)
        inc hl
        ld (frames),hl
        ld a,(flip)                 ; a finished screen to show?
        or a
        jr z,irq_vsync_out
        push bc
        ld bc,#BC0C
        out (c),c
        inc b
        out (c),a                   ; R12
        ld (shown),a
        ld hl,(flip_inks)
        ld a,(inks_part)            ; pens 7-16 the race's already?
        or a
        jr nz,irq_pens
        call inks                   ; all 17 (inks clears inks_part)
        dec hl                      ; the border's: not 0 only in a buffer
        ld a,(hl)                   ; road_phase filled (a zero one changes
        ld (inks_part),a            ; no pen)
        jr irq_pens_done
irq_pens:
        ld bc,#7F00                 ; pens 0-6 only (road_phase's: the sky,
        call inks_pens              ; the road)
irq_pens_done:
        pop bc
        xor a
        ld (flip),a
irq_vsync_out:
        pop hl
        jr irq_tick

; the big song the interrupt asked for into the slot, from the disc (track
; SOUND_TRACK + 1 + it: tools/native/sound_disc.py); or, being read there
; by the interrupt (the race's: disc_job_x.asm job_h_end), till it is in
; (disc_job_hi.asm sound_check)
sound_load:
        ld a,(snd_want)
        ld hl,snd_loaded
        cp (hl)
        ret z
        call sound_check            ; (disc_job_hi.asm)
        add a,SOUND_TRACK+1
        ld d,a
        ld e,#C1
        ld bc,#7F00|SOUND_CFG
        ld (ram_cfg),bc
        out (c),c
        ld hl,SND_SLOT
        ld bc,SND_SLOT_SIZE
        xor a                       ; (the sound off meanwhile, not the
        ld (snd_on),a               ; interrupts: fdc.asm)
        ei
        call disc_read
        ld bc,#7FC0
        ld (ram_cfg),bc
        out (c),c
        ld a,1
        ld (snd_on),a
        ret

; the keys, every other sound's period (irq_sound's, 30 a second: a frame's
; VSYNC can be lost; bc saved): those newly pressed since the read before
; into keys_tap, so that a tap let go before the step (they are 1-150 ms
; apart) still counts there
keys_irq:
keys_odd        equ $+1
        ld a,0
        xor 1
        ld (keys_odd),a
        ret z
        push de
        push hl
        call keys_take
        pop hl
        pop de
        ret
keys_take:                          ; (the step's too: hl -> keys_tap after)
        ld bc,#7F00|GFX_CFG         ; (as snd_irq pages the sound's)
        out (c),c
        call keys_read              ; (gfx.asm)
        ld bc,(ram_cfg)
        out (c),c
        ld hl,keys_now
        ld b,a
        ld a,(hl)
        cpl
        and b                       ; (newly pressed)
        ld (hl),b
        inc hl
        or (hl)
        ld (hl),a
        ret
; the step's (interrupts off): pad, the keys held now and those tapped since
; the step before (once: a held key's press is no tap, its release not put
; off); opposite directions together (up and down, left and right: the
; keyboard's and the joystick's, or a tap of one and the other held) as
; neither, the pad's domain (a rocker can't press both; up and down at the
; second code would make difficulty 3)
keys:
        call keys_take
        ld a,(hl)
        ld (hl),0
        dec hl
        or (hl)
        ld b,a                      ; (bit 0 up and down, bit 2 left and
        rrca                        ; right: both pressed)
        and b
        and #05
        ld c,a                      ; (and their second bits)
        rlca
        jp keys_pad                 ; (core.asm's end, here for room: base
                                    ; 0 after keys where it was)

; the 16 inks and the border at hl (hardware colours); hl past them
inks:
        xor a                       ; (any other write: the next flip's all
        ld (inks_part),a            ; 17)
        ld bc,#7F00
inks_pen:
        out (c),c
        ld a,(hl)
        out (c),a
        inc hl
        inc c
        ld a,c
        cp 17
        jr nz,inks_pen
        ret

; --- the loop: a step when due, then a frame of it into the hidden screen ------
main:
        ld a,(steps_due)
        or a
        jr nz,main_step
        ld a,(view)                 ; (a static screen: no frames)
        or a
        jr nz,main
        ld a,(flip)                 ; the last frame shown: the next one
        or a
        jr nz,main
        call frame
        jr main
main_step:                          ; every step due first (also while the
        di                          ; last frame waits to be shown)
        ld a,(steps_due)
        dec a
        ld (steps_due),a
        ei
        call step
        jr main

; a step of the logic (src/native/logic.asm, in base 1: paged in now); off,
; the harness writes the render state here (the renderer's tests).  A static screen
; shown (flow.asm screen_open): what the step changed on it
step:
        call sound_load             ; (a big song the sound asked for)
        ld a,(logic_on)
        or a
        ret z
        ld a,(keys_on)              ; the keyboard and joystick into pad,
        or a                        ; just before the logic reads it, and
        di                          ; the taps since (the interrupt's sound
        call nz,keys                ; and keys_irq use the PSG)
        ei
        call logic_step
        ld a,(view)
        or a
        ret z
        jp screen_step

; bc bytes from bank a's address hl to de (base 1), through SECTOR_BUF,
; 512 at a time (a stage's lists into its area: src/native/course.asm)
stage_load:
        ld (stage_cfg),a
stage_load_chunk:
        ld a,b
        or c
        ret z
        push bc                     ; [rest]
        ld a,b
        cp 2
        jr c,stage_load_n
        ld bc,512
stage_load_n:
        push de                     ; [rest, dest]
        push bc                     ; [rest, dest, n]
        ld a,(stage_cfg)
        ld (ram_cfg),a
        ld b,#7F
        out (c),a
        ld de,SECTOR_BUF
        pop bc
        push bc
        ldir
        ld bc,#7FC0
        ld (ram_cfg),bc            ; (for the interrupt: core.asm snd_irq)
        out (c),c
        pop bc                      ; [rest, dest]
        pop de                      ; [rest]
        push hl                     ; [rest, src]
        push bc                     ; [rest, src, n]
        ld hl,SECTOR_BUF
        ldir
        pop bc                      ; [rest, src]
        pop hl                      ; [rest]
        ex (sp),hl                  ; [src]
        or a
        sbc hl,bc
        ld b,h
        ld c,l
        pop hl
        jr stage_load_chunk

; bc bytes from the logic's address hl (bank 5) to de (base 0); hl, de past them
copy5:
        push bc
        ld bc,#7F00|BANK5_CFG
        ld (ram_cfg),bc            ; (for the interrupt: core.asm snd_irq)
        out (c),c
        pop bc
        res 7,h
        set 6,h
        ldir
        res 6,h
        set 7,h
        ld bc,#7FC0
        ld (ram_cfg),bc            ; (for the interrupt: core.asm snd_irq)
        out (c),c
        ret

; bring the hidden screen up to the render state, then have it shown at the
; next frame (a stage's horizon read ahead first, a part a picture:
; disc_job_hz.asm hz_more)
frame:
        call hz_more
        ld a,(shown)                ; the hidden one
        cp CRTC_A
        ld ix,scr_b
        jr z,frame_draw
        ld ix,scr_a
frame_draw:
        ld a,(ix+17)                ; (its visits: road.asm road_rl_par)
        xor 1
        ld (ix+17),a
        ld (road_par),a
        ld l,(ix+1)                 ; its line addresses, inks
        ld h,(ix+2)
        ld (road_lines),hl
        ld l,(ix+3)
        ld h,(ix+4)
        ld (frame_inks),hl
        ld a,(v_state)                ; what start.asm's and texts.asm's hooks
        ld (snap_state),a           ; read of the game's (C6 paged there;
        ld a,(v_bonus)                ; no step until the frame's end)
        ld (snap_bonus),a
        ld a,(v_lap_shown)
        ld (snap_lap),a
        call road_dphase            ; (the band phase shown: by v_band_phase)
        ld bc,#7F00|ROAD_CFG
        ld (ram_cfg),bc            ; (for the interrupt: core.asm snd_irq)
        out (c),c
        ld e,(ix+5)                 ; its road as it shows it
        ld d,(ix+6)
        push ix
        push de
        call road_state_in
        pop de
        pop ix
        push ix
        push de
        ld bc,#7F00|CAR_CFG         ; where the car changed (car_prep, C5;
        ld (ram_cfg),bc            ; the arches' first: arch.asm arch_prep)
        out (c),c
        call arch_prep
        ld bc,#7F00|ROAD_CFG
        ld (ram_cfg),bc            ; (for the interrupt: core.asm snd_irq)
        out (c),c
        call hud_gone
        call spr_build_new          ; (spr_idx_ok cleared: spr_on_car)
        pop de
        pop ix
        push ix
        push de
        call spr_frame_pre          ; (the old sprites' bytes first: the
        call road_frame             ; road's painter may draw them)
        pop de
        call road_state_out
        pop ix
        push ix
        call spr_frame
        pop ix
        push ix
        call hud_text
        pop ix
        call car_frame
        ld bc,#7FC0
        ld (ram_cfg),bc            ; (for the interrupt: core.asm snd_irq)
        out (c),c
        ld hl,(rs_n)                ; (which record it shows)
        ld (ix+7),l
        ld (ix+8),h
        ld hl,(frame_inks)          ; shown at the next frame
        ld (flip_inks),hl
        ld a,(ix+0)                 ; (until then the other is still shown:
        ld (flip),a                 ; main waits for it before the next)
        ret

; hl -> a screen's road save area: nothing drawn
frame_stale:
        ld a,(road_gen)             ; (its lines' road data to compare)
        inc a
        ld (road_gen),a
        ld d,h
        ld e,l
        inc de
        ld (hl),0
        ld bc,SAVE_SIZE-1
        ldir
        ret

inks_a:         ds 17
inks_b:         ds 17
road_lines:     dw 0
frame_inks:     dw 0

        include "road.asm"
        include "car.asm"
        include "hud.asm"
        include "sprites.asm"
        include "state.asm"
        include "road_tables.asm"   ; (build/cpc: road_full, the inks)

; (here for room: before car_mask's page) sprites.asm's spr_all, spr_rw's
; line address and clipped row
; spr_rw's: all 4 bytes on the line (the usual)
spr_rw_in:
        call spr_rw_at
        add a,c
        ld l,a
        ld b,car_mask>>8
        jp spr_row4                 ; (sprites.asm)
; line b's address: hl, its low byte a too
spr_rw_at:
        ld a,(road_lines)           ; (lines_a, lines_b: one page)
        add a,b
        add a,b
        ld l,a
        ld h,lines_a>>8
        ld a,(hl)
        inc l
        ld h,(hl)
        ret
; row de on line b from byte c, its bytes spr_clip_lo to a - 1 only
spr_rw_clip:
        ld (spr_clip_hi+1),a
        call spr_rw_at
        ld l,a
        ld xh,c
        ld xl,4
spr_clip_byte:
        ld a,(de)
        or a
        jr z,spr_clip_next
        ld a,xh
spr_clip_lo:
        cp 0
        jp m,spr_clip_next          ; (negative: off the left)
        jr c,spr_clip_next
spr_clip_hi:
        cp 0
        jr nc,spr_clip_next
        push hl
        add a,l
        ld l,a
        ld a,(de)
        ld c,a
        ld b,car_mask>>8
        ld a,(bc)
        and (hl)
        or c
        ROAD_PUT2
        pop hl
spr_clip_next:
        inc e
        inc xh
        dec xl
        jr nz,spr_clip_byte
        ret

        include "car_tables.asm"

lines_a:                            ; per line (pair): its first scanline
cnt = 0
        repeat LINES
        dw SCREEN_A + (cnt & 1) * #2000 + (cnt >> 1) * SCR_W
cnt = cnt + 1
        rend
lines_b:
cnt = 0
        repeat LINES
        dw SCREEN_B + (cnt & 1) * #2000 + (cnt >> 1) * SCR_W
cnt = cnt + 1
        rend
        assert (SCREEN_A & #3FFF) == 0 && (SCREEN_B & #3FFF) == 0 && (LINES+1)/2*SCR_W <= #800  ; (road_draw.asm spr_fast: odd +#2000, even +SCR_W)
        assert lines_a>>8 == ($-1)>>8   ; (both in one page: by the low byte)

        include "fdc.asm"
        include "disc_job.asm"


; --- state --------------------------------------------------------------------
frames:         dw 0                ; VSYNCs seen
clock:          db 0                ; the sound's periods (5 interrupts)
                                    ; since the last step
steps_due:      db 0
flip:           db 0                ; R12 of the screen to show next (0: none)
flip_inks:      dw 0                ; its inks
shown:          db 0                ; R12 of the screen shown
frame_scr:      dw 0
view:           db 0
ram_cfg:        dw #7FC0            ; the RAM's configuration paged now (snd_irq
                                    ; puts it back)
snd_div:        db 5                ; interrupts to the sound's next tick
snd_on:         db 0                ; (its code loaded)
snd_reset:      db 0                ; 1: the driver reset first (sound_reset)
snd_race:       db 0                ; ticks the race's lag still goes on for
                                    ; (irq_lim follows it: flow_sound, snd_irq)
snd_lag:        db 5                ; ticks to the next one left out
snd_want:       db #FF              ; the big song asked for (0-2), loaded
snd_loaded:     db #FF                ; 1: a static screen shown (flow.asm)
logic_on:       db 1                ; the logic runs the steps (else the harness)
keys_on:        db 1                ; the step reads the keyboard (else the
pad:            db #FF              ; harness sets pad): the joypad byte
keys_now:       db 0                ; the pad's bits pressed at the last read
keys_tap:       db 0                ; and pressed since the last step's
stage_cfg:      db 0

        include "math.asm"          ; (the logic's, here for room)
        include "logic_data.asm"
        include "objects_core.asm"

; (here for room) the logic's img_player, img_models (C0 paged, its registers kept
; but a; once a gfx stub, sprites.asm): the frame the car's tiles hold
; (v_frame_shown); the traffic's two models in the image as they change (v_slot3_shown,
; v_slot4_shown), by hr.asm's hr_load.  The race loop's apart: img_player's at its
; job #C (jobs.asm job_race_car), img_models's at its end, with the sprite table
; (img_step)
img_traffic:
        call img_player
img_models:
        push af
        push bc
        push de
        push hl
        push ix
        ld a,(v_goal)
        or a
        jr nz,img_traffic_out
        ld a,(v_car_frame)
        cp #0A
        jr nc,img_traffic_out
        ld a,(v_slot3)
        cp #10
        jr nz,img_traffic_2
        ld a,(v_slot3_frame)
        cp #24
        jr z,img_traffic_1
        ld hl,v_slot3_shown
        cp (hl)
        jr z,img_traffic_2
        or a
        jr z,img_traffic_2
img_traffic_1:
        ld (v_slot3_shown),a
        sub #1C
        ld hl,(v_slot3_model)
        ld de,SPR_IMAGE+(#2FC0-#2000)/2
        ld ix,mdl_1
        call img_model
img_traffic_2:
        ld a,(v_slot4)
        cp #12
        jr nz,img_traffic_out
        ld a,(v_slot4_frame)
        cp #2D
        jr z,img_traffic_3
        ld hl,v_slot4_shown
        cp (hl)
        jr z,img_traffic_out
        or a
        jr z,img_traffic_out
img_traffic_3:
        ld (v_slot4_shown),a
        sub #25
        ld hl,(v_slot4_model)
        ld de,SPR_IMAGE+(#3140-#2000)/2
        ld ix,mdl_2
        call img_model
img_traffic_out:
        pop ix
        pop hl
        pop de
        pop bc
        pop af
        ret
; img_player: the player car's tiles, drawn by the native itself, but which
; frame they hold (the crowd's too)
img_player:
        ld a,(v_car_frame)
        ld (v_frame_shown),a
        ret
; model part a of model hl (its number 1-4) to de in the image, unless
; the same as the last there (ix: its object's mdl_1 or mdl_2) with its
; tiles still that part's (hr_ok: a write of the image over them clears
; it, gfx.asm gfx_wrote; the logic writes model $24 every race loop)
img_model:
        ld c,a
        ld a,(ix+8)                 ; (hr_ok)
        or a
        jr z,img_model_new
        ld a,c
        cp (ix+4)
        jr nz,img_model_new
        ld a,l
        cp (ix+0)
        jr nz,img_model_new
        ld a,h
        cp (ix+2)
        ret z
img_model_new:
        ld (ix+0),l
        ld (ix+2),h
        ld (ix+4),c
        ld a,(spr_img_v)            ; (as hr_load will)
        inc a
        ld (ix+6),a
        ld a,c
        call gfx_call
        dw hr_load
; per object (ix: mdl_1, mdl_2), a pair each: its model (lo, hi: 1-4, 0),
; its part, the image's version after it (the tests'), at full resolution
; (hr.asm)
mdl_1:          db #FF
mdl_2:          db #FF, #FF,#FF, #FF,#FF, #FF,#FF
hr_ok:          db 0,0

; (here for room) car.asm's car_row for an opaque row (car_opq: no pen 0
; in it) as it is: its 20 bytes at de read by pop (interrupts off), over
; the screen at hl and the scanline after it
car_row_opaque:
        di
        ld (car_row_sp+1),sp
        ex de,hl
        ld sp,hl
        ex de,hl
        repeat CAR_W/2
        pop bc
        ld (hl),c
        set 3,h
        ld (hl),c
        inc l
        ld (hl),b
        res 3,h
        ld (hl),b
        inc l
        rend
car_row_sp:
        ld sp,0
        ei
        ret
        include "car_opq.asm"       ; (build/cpc: tools/road/car.py)
        assert car_opq>>8 == ($-1)>>8   ; (car.asm car_frame)

; a static screen's step (screen.asm screen_update): on the map and the
; title's card only the sprites change; the sprite table the same as drawn
; (its sum: the logic turns its order about every step), nothing (drawn
; again, a word was seen half drawn)
screen_step:
        ld a,(P_KIND)
        cp 2
        jr z,screen_step_spr
        cp 4
        jp nz,screen_update
screen_step_spr:
        call spr_sum
        ld de,(spr_sum_v)
        ld (spr_sum_v),hl
        or a
        sbc hl,de
        ret z
        jp screen_update

; hl = the sprite table's sum (y and the tile in h, x), its order apart
spr_sum:
        ld hl,0
        ld de,v_sat
spr_sum_one:
        ld a,(de)                   ; y (#D0: the table's end)
        cp #D0
        ret z
        add a,h
        ld h,a
        push de
        ld a,e
        add a,a
        add a,#80
        ld e,a
        ld a,(de)                   ; x
        add a,l
        ld l,a
        inc e
        ld a,(de)                   ; the tile (and x's carry)
        adc a,h
        ld h,a
        pop de
        inc e
        bit 6,e
        jr z,spr_sum_one
        ret
spr_sum_v:      dw 0                ; what the screen's sprites were drawn from

; (player.asm's, here for room) player_out's: the car's frame shown, the
; logic's (v_car_frame), but a rear view leaning as the steering just read (job
; #E's $C104: the logic's own lean a step later, st_steer then cr_pic), so
; that it shows a step sooner; the logic's as it is out of the race (the
; lights, the demo's, time up), with the keys off (the harnesses), in a
; bump (type #13: cr_bump holds its lean), in a crash and till the car goes
; again (v_crash, v_under_way: cr_step), at the goal (v_goal) and where the fork
; steers (v_fork_steer with v_off_road 2)
car_lean:
        ld hl,(v_car_object)               ; (l: the type, h: v_car_frame)
        ld a,h
        ld (rs_car_frame),a
        dec l                       ; (type 2, cr_step's: driving; not a
        dec l                       ; bump's #13, its lean held, nor a
        ret nz                      ; crash's #15-#17)
        ld a,(keys_on)
        or a
        ret z
        ld hl,v_state                 ; (VC1xx: one page)
        ld a,(hl)
        cp #0B
        ret nz
        ld l,v_under_way&#FF
        ld a,(hl)
        or a
        ret z
        ld l,v_crash&#FF
        ld a,(v_goal)
        or (hl)
        ret nz
        ld a,(v_fork_steer)
        or a
        jr z,car_lean_key
        ld l,v_off_road&#FF
        ld a,(hl)
        cp 2
        ret z
car_lean_key:
        ld l,v_pad&#FF              ; 0, 3 or 6: none, left (bit 2), right
        ld a,(hl)                   ; (bit 3; both: right, st_steer's order)
        and #0C
        rrca
        rrca
        cp 3
        adc a,#FF                   ; (3: 2)
        ld c,a
        add a,a
        add a,c
        ld l,v_shape_pitch&#FF              ; (+ the hill's, + 1: cr_pic)
        add a,(hl)
        inc a
        ld (rs_car_frame),a
        ret

        include "disc_job_hz.asm"   ; (here for room)

; sprites.asm spr_build's (here for room): the car's tiles (CAR_TILE on)
; left out of the sprites (spr_car_lim SPR_TRAFFIC, spr_car_to
; spr_build_one) while the native draws the car, a rear view; else
; (spr_car_to spr_build_car) as they are but for its big frames (the
; crash's, the goal's: $0A-$19, gfx.asm gfx_car_img), one group kept whole
; on the screen: its tiles from CAR_TILE on, past SPR_TRAFFIC into the
; traffic's (a frame of 22 sprites to $95: one block of tiles, the car's
; alone, in every flow and trace), where the group's top pair, its least
; y's as spr_build takes it ((y - FIRST_LINE + 2) >> 1), is above the
; CPC's top line (the crash's flip, in the logic's sky, which the CPC
; doesn't show), or under the HUD where it is shown (rs_hud: a race; its HUD_PAIRS
; over the sky), all down by as many pairs (spr_car_dy), its top the top
; line's or the HUD's next (the user's "below the HUD") (spr_car_lim
; SPR_TRAFFIC+24: the traffic's tiles there the car's, their objects not at
; full resolution, gfx.asm gfx_wrote).  The picture's alone: the game's
; sprite table as it was
spr_lim:
        call spr_car_img
        ld a,(rs_hud)               ; d: FIRST_LINE - 1 + 2 x the pairs the
        or a                        ; car keeps out of (the HUD's, or none)
        ld d,FIRST_LINE-1
        jr z,spr_lim_ceil
        ld d,FIRST_LINE-1+2*HUD_PAIRS
spr_lim_ceil:
        ld a,(rs_car_frame)
        dec a
        cp CAR_FRAMES
        ld hl,spr_build_one
        jr c,spr_lim_traffic        ; (a rear view)
        sub #0A-1
        cp #19+1-#0A
        ld c,d                      ; (the group's least y: none above its
        jr nc,spr_lim_dy            ; top)
        ld hl,rs_sprites
        ld b,(hl)
        inc b
        jr spr_lim_next
spr_lim_one:
        inc hl
        ld e,(hl)                   ; y
        inc hl
        inc hl
        ld a,(hl)                   ; the tile (CAR_TILE and SPR_TRAFFIC even:
        sub CAR_TILE                ; its bit 0 no matter)
        cp SPR_TRAFFIC+24-CAR_TILE
        jr nc,spr_lim_next
        ld a,e
        cp c
        jr nc,spr_lim_next
        ld c,a
spr_lim_next:
        djnz spr_lim_one
spr_lim_dy:
        ld a,d                      ; d - y, even: 2 lines a pair, down (0:
        sub c                       ; none above its top)
        and #FE
        ld (spr_car_dy),a
        ld hl,spr_build_car
        jr z,spr_lim_traffic
        ld a,SPR_TRAFFIC+24
        jr spr_lim_set
spr_lim_traffic:
        ld a,SPR_TRAFFIC
spr_lim_set:
        ld (spr_car_lim),a
        ld (spr_car_to),hl
        ret
        assert ((CAR_TILE|SPR_TRAFFIC)&1) == 0
spr_build_car:                      ; (spr_build's: a, the tile; d, its y)
        ld c,a
        ld a,d
spr_car_dy      equ $+1
        add a,0
        ld d,a
        jp spr_build_xy
base0_end:
        align 256
v_sat:                              ; the logic's sprite table (C600: y; C680: x, tile);
                                    ; at boot the start (run once) here: the flow's
                                    ; clear_sprites clears it before anything reads it
; 8 tails of bc bytes from hl to de, &800 apart
init_tails:
        ld a,8
init_tail:
        push af
        push bc
        push de
        ldir
        pop de
        ld a,d
        add a,8
        ld d,a
        pop bc
        pop af
        dec a
        jr nz,init_tail
        ret

; --- start --------------------------------------------------------------------
init:
        ld sp,STACK
        im 1
        ld bc,#7F00|GA_MODE
        out (c),c
        ld c,#C0
        out (c),c
        ld hl,crtc_setup            ; the CRTC: 64 bytes a line, 200 lines,
        ld c,0                      ; screen B shown
init_crtc:
        ld b,#BC
        out (c),c
        ld a,(hl)
        inc hl
        inc b
        out (c),a
        inc c
        ld a,c
        cp 14
        jr nz,init_crtc
        ld hl,SCREEN_A              ; both screens blank
        ld de,SCREEN_A+1
        ld bc,#8000-1
        ld (hl),0
        ldir
        ld bc,#7F00|TAILS_CFG       ; the flow's code to the screens' tails
        ld (ram_cfg),bc            ; (for the interrupt: core.asm snd_irq)
        out (c),c                   ; (tools/native/tails.py; banner.asm's after it)
        ld hl,TAILS_AT              ; (screen B's 8, 448 bytes each, then
        ld de,#C640                 ; screen A's, 128)
        ld bc,448
        call init_tails
        ld de,#8780
        ld bc,128
        call init_tails
        ld hl,SND_BASE              ; the sound where they were (C6 still)
        ld bc,SND_SLOT-SND_BASE
        ld d,SOUND_TRACK
        ld e,#C1
        call disc_read
        ld a,1
        ld (snd_on),a
        ld bc,#7FC0
        ld (ram_cfg),bc            ; (for the interrupt: core.asm snd_irq)
        out (c),c
        ld hl,inks_n0
        call inks
        ld a,CRTC_B
        ld (shown),a
        ld hl,road_save_a       ; neither screen's road drawn yet
        call frame_stale
        ld hl,road_save_b
        call frame_stale
        ld hl,spr_lo                ; no road to draw again under sprites
        ld b,LINES
init_spr:
        ld (hl),SCR_W
        inc l
        djnz init_spr
        ei
        jp main
init_end:
        assert init_end <= v_sat+#100
        ds v_sat+#100-$
v_sat_x           equ v_sat+#80
v_sat_y_rest           equ v_sat+1         ; (the flow's clear_sprites clears them in one go)

; (here for room: sprites.asm's hz_cells') a sky cell: the screen's 4 bytes
; zero too (hz_cells compares the first scanline's)? then nothing to draw
hz_cells_sky:
        ld a,(hl)
        inc l
        or (hl)
        inc l
        or (hl)
        inc l
        or (hl)
        jr nz,hz_cells_fix          ; (Z before the last inc l)
        inc l
        dec ixl
        jp nz,hz_cells
        ret
hz_cells_fix:
        dec l
        dec l
        dec l
        ld a,#40
        jp hz_cells_img

; (here for room: the interrupt's flip) pens c..6 from hl (b = #7F)
inks_pens:
        out (c),c
        ld a,(hl)
        out (c),a
        inc hl
        inc c
        ld a,c
        cp 7
        jr nz,inks_pens
        ret
inks_part:      db 0                ; not 0: pens 7-16 hold inks_base's
                                    ; (a flip then writes pens 0-6 only)
snap_state:     db 0                ; (frame_draw's for the C6 hooks, start.asm
snap_bonus:     db 0                ; and texts.asm: v_state, v_bonus, v_lap_shown)
snap_lap:       db 0

; (here for room) car.asm's car_line draws the road again in the car's
; window, then the sprites on the line by spr_on_line, from the per-line
; lists (spr_cnt, spr_idx); spr_frame makes them only when the screen
; showed the same list (spr_frame_same): when it changed (spr_all drew them
; all) they were an older list's, and other sprites' rows (or none) were
; drawn there beside the car.  Made now, once a frame, when a car line
; needs them
spr_build_new:                      ; (frame_draw's: spr_new made again, the
        xor a                       ; lists not of it)
        ld (spr_idx_ok),a
        jp spr_build
spr_idx_build:                      ; (spr_frame_same's, and spr_on_car's)
        ld a,1
        ld (spr_idx_ok),a
        jp spr_build_idx
spr_on_car:                         ; (car_line's spr_on_line: c the line,
        ld a,(spr_idx_ok)           ; de its bytes)
        or a
        jr nz,spr_on_car_go
        push bc
        push de
        call spr_idx_build
        pop de
        pop bc
spr_on_car_go:                      ; (spr_on_line leaves C6 paged: C4 again
        call spr_on_line            ; for the next car_line's road_window,
        ld bc,#7F00|ROAD_CFG        ; which car_line_car pages back only when
        ld (ram_cfg),bc             ; there is a car: the crash's big frames)
        out (c),c
        ret
spr_idx_ok:     db 0                ; 1: spr_cnt, spr_idx are spr_new's

; (here for room) course.asm's course_out: the stage's colours as the
; renderer's inks (each step), as the logic's colours show (tools/road/
; tables.py stage_ink_table): pen 0 the sky (no fork's yet, v_fade_next 0:
; its stage's start, b10_stage_colours, as stage_road_colours and the
; race's start; else the fork's fade's: stage_sky, stage.asm ph_step's),
; pens 1-6 the road lit and dark (v_road_lit; 0, the race's start: the
; plain road), the lit marks white unless the logic's are the lit road's
; (v_marks_lit: road_phase's mask; at
; a change every line's drawn again, on both screens); not the ground (pen
; 8 is the sprites' too)
stage_inks:
        ld hl,(v_fade_next)
        ld a,h
        or l
        jr nz,stage_inks_sky
        ld a,(v_stage)                ; (h 0)
        ld l,a
        add a,a
        add a,l
        add a,a
        ld l,a
        ld de,b10_stage_colours
        add hl,de
        ld a,(hl)
        ld (stage_sky),a
stage_inks_sky:
        ld a,(stage_sky)
        call stage_ink
        ld (inks_base),a
        ld hl,(v_road_lit)               ; (l lit, h dark)
        ld a,l
        or a
        jr nz,stage_inks_road
        ld hl,#2A2A
stage_inks_road:
        ld a,h
        call stage_ink
        ld (road_dark_ink),a
        ld a,l
        call stage_ink
        ld (road_lit_ink),a
        ld a,(v_marks_lit)
        sub l
        jr z,stage_inks_mk
        ld a,#3F
stage_inks_mk:
        ld hl,road_mk_on
        cp (hl)
        ret z
        ld (hl),a
        ld hl,road_ln_klit
        call stage_inks_kl
        ld hl,road_ln_klit_b
stage_inks_kl:                      ; (none drawn with these: #FF)
        ld b,LINES
stage_inks_line:
        ld (hl),#FF
        inc l
        djnz stage_inks_line
        ret
stage_ink:                          ; a = a logic colour: its ink (hl kept)
        add a,stage_ink_table&#FF
        ld e,a
        ld d,stage_ink_table>>8
        ld a,(de)
        ret
        assert stage_ink_table>>8 == (stage_ink_table+63)>>8
stage_sky:      db #38              ; the logic's sky (stage.asm ph_step's fade)

; (here for room) player.asm player_out's, after the sprite table
; (sprites_out): at the race loop's end (its job #12, where the step
; ends: flow.asm flow_frame) the traffic's models for that table (img_models),
; as the logic sends them with it at its next job #C (job_race_car: the sprite table's
; upload, img_models),
; not a step after it; then the car (car_lean)
img_step:
        ld a,(flow_job)
        cp #12
        call z,img_models
        jp car_lean

        include "hr.asm"            ; (the traffic at full resolution)
        include "road_form.asm"     ; (road_paint.asm's drawing)

; (here for room) gate.asm's gate_draw (C6 paged), size a's: its cells
; (hl, b how many: GATE_T0 + 3 (a - 1)) and their shift (gate_dx): the
; road's scroll at the size's feet (gfx_data.asm gate_feet, C6's: gate.py
; FEET), a byte 2 pixels (the road's centre x 64 + the scroll there)
gate_at:
        ld c,a
        add a,(gate_feet-1)&#FF
        ld l,a
        ld h,gate_feet>>8
        ld l,(hl)                   ; (rs_scroll + its line pair)
        ld h,rs_scroll>>8
        ld a,(hl)
        sra a
        ld (gate_dx),a
        ld a,c
        add a,a
        add a,c
        add a,(GATE_T0-3)&#FF
        ld l,a
        ld h,GATE_T0>>8
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld b,(hl)
        ex de,hl
        ret
gate_got:       db 0                ; the tails hold the gate's
gate_c:         db 0                ; this frame's size

; (keys' end, here for room: base 0 after keys where it was; the
; painter's code fills road_draw.asm's page before road_pen_f)
keys_pad:
        or c                        ; (both bits of such a pair off)
        xor b
        cpl
        ld (pad),a
        ld a,1                      ; (the interrupt's next read a period
        ld (keys_odd),a             ; on)
        ret

        include "disc_job_x.asm"    ; (here for room)
        assert $ <= SECTOR_BUF
core_end:

        org #3E00                   ; (below the stack: disc_job_low.asm)
        include "disc_job_low.asm"
        org #3F00                   ; (the core's stack's bottom: disc_job_hi.asm)
        include "disc_job_hi.asm"
        assert $ <= #3F98           ; (the stack no lower than ~&3FB2)

        include "logic.asm"         ; (base 1)
        assert v_pad>>8 == v_state>>8 && v_shape_pitch>>8 == v_state>>8 && v_under_way>>8 == v_state>>8 && v_crash>>8 == v_state>>8 && v_off_road>>8 == v_state>>8  ; (car_lean's: one page)
        include "tails.asm"         ; (the screens' tails: copied there at init)
        include "screen.asm"        ; (screen B, &C000: on the disc with each
                                    ; static screen's pack)
TAILS_CFG       equ #C6             ; (kept in bank C6: tools/native/banks.py)
TAILS_AT        equ #4000+#2540
        include "gfx.asm"           ; (bank C6, from GFX_AT: assembled in a
                                    ; gap of screen A's, split.py)
        include "horizon.asm"       ; (bank C4, from HZ_AT: likewise)
        include "start.asm"         ; (bank C6, from START_AT: likewise)
        include "hud_draw.asm"      ; (bank C5, from HUD_C5: likewise)
        include "arch.asm"          ; (bank C5, from ARCH_C5: likewise)
        include "wheels.asm"        ; (bank C5, from WHEEL_C5: likewise)
        include "banner.asm"        ; (the start's banner: in the screens' tails
                                    ; with the flow's code, after it)
        assert v_stage>>8 == v_fork_way>>8 && AHEAD_SET+14 < #80  ; (disc_job_x.asm fork_ahead's)
