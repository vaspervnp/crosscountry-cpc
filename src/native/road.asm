; The road, native: each frame brings the
; hidden screen's road up to the render state (src/native/state.asm),
; from what that screen shows: per line its scroll, mask, lit marks and
; line of the road data (road_save_a/b, swapped in and out of the
; renderer's per-line tables; the lit marks each screen's own table, its
; page patched in).  A line is drawn in full if its line of the
; road data or its mask changed (or on a fork shape), moved if only its
; scroll changed by at most 60 pixels and it isn't masked, or its marks
; again if only their colours changed.  The drawing itself is
; src/native/road_draw.asm's, with the road data and road_buf in bank C4.

ROAD_DIR        equ #4000       ; the road data (tools/road/build.py), in C4
ROAD_BUF        equ ROAD_DIR+#1500 ; a shape's lines, expanded (and marks lists)
ROAD_BUF_SIZE   equ 1632        ; (tools/road/build.py RUNS_BUF)
ROAD_CFG        equ #C4
FIRST_LINE      equ 92          ; the logic line on the CPC's top line
LINES           equ 50          ; logic line pairs, each drawn from the first
LEFT            equ 64          ; the logic column on the CPC's left edge
SCR_W           equ 64          ; a line's bytes (CRTC R1 32: the logic's
SCR_PX          equ 2*SCR_W     ; columns 64-191; core.asm)
SKY             equ 0           ; pens
WHITE           equ 7
SAND            equ 8
FILL_MAX        equ SCR_W       ; bytes one fill entry can do (a whole line)
KEY_SKY         equ #FF         ; road_ln_kmask: drawn as sky
KEY_STALE       equ #FD         ;   not drawn yet
CAR_BYTE        equ 22          ; the car's window (road_wt)
CAR_W           equ 20

; the hidden screen's road up to the render state (C4 paged here)
road_frame:
        ld a,(rs_shape)
        cp 22
        ret nc                  ; (no road)
        ld hl,road_shape
        cp (hl)
        call nz,road_load
        call road_keys              ; (horizon.asm, C4; the rows' masks read
                                    ; in rs_masks: no step runs in a frame)
        call road_phase
        ld a,(road_lit)             ; (the loop's: the marks lit; the
        ld (road_rl_lit+1),a        ; painter's, road_paint.asm)
        ld (road_rl_lit2+1),a
        ld (rp_lit1+1),a
        ld (rp_lit2+1),a
        ld a,(road_lines)           ; (the painter's: the hidden screen's
        ld (rp_lns+1),a             ; lines)
        call road_frame_none
        ld a,(road_fork)            ; a fork shape: its lines all as masked
        or a                        ; ones (in full when they change)
        ld a,#20                    ; (jr nz)
        jr z,road_frame_fk
        ld a,#18                    ; (jr)
road_frame_fk:
        ld (road_rl_mjr),a
        ld a,(road_half)            ; the marks put off (road_rl_marks)
        or a
        jr z,road_frame_par
        ld a,(road_par)
        rra
        sbc a,a
        xor #2A                     ; (#15 or #2A: classes 1, 3, 5 or 2, 4, 6;
        and #3F                     ; not bit 7, tools/road/build.py paintable)
road_frame_par:
        ld (road_rl_par+1),a
        ld (rp_par+1),a
        ld hl,(road_ddesc_p)        ; the shape this screen saw last (road_gen):
        ld de,2*LINES               ; its lines' road data as drawn are this
        add hl,de                   ; one's, none to compare
        ld a,(road_gen)
        cp (hl)
        ld (hl),a
        inc hl                      ; (flags kept) its marks' colours as drawn:
        ld a,(hl)                   ; its own table's page
        ld (road_kl1+1),a
        ld (road_kl2+1),a
        ld (road_kl4+1),a
        ld (rp_klp1+1),a
        ld (rp_klp2+1),a
        ld a,road_rl_key-road_rl_dj-2
        jr z,road_frame_seen
        ld a,road_rl_desc-road_rl_dj-2
road_frame_seen:
        ld (road_rl_dj+1),a
        ld a,(road_sky_i)           ; the sky's lines (2-34: road.bin): drawn
        ld b,a                      ; as sky, or by the horizon
        ld hl,road_ln_kmask         ; (l = #80 + c)
road_frame_sky:
        ld a,(hl)
        cp KEY_HZ
        jr c,road_frame_skyd
road_frame_sky_next:
        inc l
        djnz road_frame_sky
        ld a,#80+LINES+1            ; the road's: l = #80 + the first; b one
        sub l                       ; more, c and de one less (in at the loop's
        ld b,a                      ; end)
        ld c,l
        dec c
        ld a,c
        add a,(rs_scroll&#FF)-#80
        ld e,a
        ld d,rs_scroll>>8
        jr road_rl_next
road_frame_skyd:                    ; (drawn as sky)
        push bc
        push hl
        ld a,l
        and #7F
        ld c,a
        ld l,a
        ld h,road_ln_hs>>8
        xor a
        call road_line_full
        pop hl
        push hl
        ld c,l
        call road_frame_after
        pop hl
        pop bc
        jr road_frame_sky_next

; road line c (#80 + it), de -> its scroll: unchanged lines go straight on
road_rl_desc:                       ; its line of the road data as drawn
        push de
        ld a,c
        add a,a                     ; (2 x its line)
        ld e,a
        ld d,0
        ld hl,(road_ddesc_p)
        add hl,de
        ld d,road_ln_desc>>8        ; (page-aligned)
        ld a,(de)
        cp (hl)
        jr nz,road_rl_dnew
        inc e
        inc hl
        ld a,(de)
        cp (hl)
        pop de
        jr nz,road_rl_new
road_rl_key:                        ; its row's mask as drawn (road_keys)
        ld l,c
        ld h,road_key>>8
        set 6,l
        ld a,(hl)
        ld l,c
        ld h,road_ln_kmask>>8
        cp (hl)
        jp nz,rp_kchg               ; (road_paint.asm: moved by its marks?)
        or a                        ; masked (or a fork's line)?
road_rl_mjr:
        jr nz,road_rl_masked
        ld a,(de)                   ; its scroll
        res 7,l
        ld h,road_ln_hs>>8
        cp (hl)
        jr nz,road_rl_moved
road_rl_still:
        ld h,road_ln_marks>>8       ; the same: its marks' colours?
        ld a,(hl)
road_rl_lit:
        and 0                       ; (road_lit)
        set 7,l
road_kl1:
        ld h,road_ln_klit>>8
        cp (hl)
        jr nz,road_rl_marks
road_rl_next:
        inc e
        inc c
road_rl_dj:
        djnz road_rl_key            ; (or road_rl_desc: road_frame)
        assert road_rl_desc-road_rl_dj-2 >= -128 && road_rl_key-road_rl_dj-2 >= -128
        jp hz_frame                 ; (the horizon on the sky: horizon.asm)
road_rl_marks:                      ; at the screen's next visit, half of the
        res 7,l                     ; bands (road_half, by its visits odd or
        ld h,road_ln_marks>>8       ; even; unmasked: its kmask 0, never
        ld a,(hl)                   ; KEY_STALE)
road_rl_par:
        and 0                       ; (road_frame)
        jr nz,road_rl_next
        push bc
        push de
        ld a,(de)
        res 7,c
        jp rp_lit                   ; (road_paint.asm: on to road_rl_next)
road_rl_masked:                     ; masked or a fork's: in full if it moved
        ld a,(de)                   ; or its marks' colours changed (as
        res 7,l                     ; road_marks draws them unmasked; those
        ld h,road_ln_hs>>8          ; put off as road_rl_marks': road_rl_mput),
        cp (hl)                     ; unless the mask is off the screen
        jp nz,rp_mmove              ; (road_paint.asm)
        ld h,road_ln_marks>>8
        ld a,(hl)
road_rl_lit2:
        and 0                       ; (road_lit)
        set 7,l
road_kl2:
        ld h,road_ln_klit>>8
        cp (hl)
        jr z,road_rl_next
        jp rp_mput
road_rl_moved:                      ; (a = its scroll): by its marks and sand
        push bc                     ; edges (road_paint.asm: on to
        push de                     ; road_rl_next, or in full road_rl_done)
        res 7,c
        jp rp_paint
road_rl_dnew:
        pop de
road_rl_new:                        ; another line of the road data, or
        push bc                     ; mask: in full
        push de
        res 7,c
        ld a,(de)
        ld l,c
        ld h,road_ln_hs>>8
        call road_line_full
road_rl_done:
        pop de
        pop bc
        call road_frame_after
        jr road_rl_next

; line c (#80 + it) drawn: its sprites, the HUD's cells, the car's line again
; where it changed (a line in full's; the painter's own: road_paint.asm
; rp_touch)
road_frame_after:
        ld a,(road_touch)           ; the road changed: its sprites again
        ld hl,road_touch+1
        cp (hl)
        ret nc                      ; (nothing: nothing more, nothing to
                                    ; clear)
        ld l,c
        res 7,l
        ld h,spr_need>>8
        ld (hl),1
        ld a,(road_whole)           ; (1, all of it: no need to draw it
        dec a                       ; again under the old sprites)
        jr nz,road_frame_still
        ld a,l
        add a,SPR_WHOLE_AT
        ld l,a
        ld (hl),1
road_frame_still:
        ld a,c                      ; under the HUD: its cells there again
        cp #80+HUD_PAIRS
        jr nc,road_frame_car
        ld hl,(road_touch)          ; (where the road changed)
        ld a,h
        ld h,l
        ld l,a
        res 7,c
        call hud_mark
        set 7,c
        jr road_frame_none
road_frame_car:
        sub #80+CAR_P0              ; under the car: its line to draw again
        jr c,road_frame_none
        ld l,a                      ; (de kept: road_rl's)
        ld a,(road_wtouch+1)
        ld h,a
        ld a,(road_wtouch)
        cp h
        jr nc,road_frame_none
        ld a,l
        add a,car_touch&#FF
        ld l,a
        ld h,car_touch>>8
        set 0,(hl)                  ; (its other bits car_prep's)
        ld a,(road_whole)           ; (all of the line drawn, the car's
        or a                        ; window too)
        jr z,road_frame_none
        set 1,(hl)
        ; fall through

; what a line changed: none (its check leaves it so if it draws nothing)
road_frame_none:
        ld hl,255                   ; (in the car's window too)
        ld (road_wtouch),hl
        ld (road_touch),hl
        xor a
        ld (road_whole),a
        ret

road_line_full:                 ; a = its scroll, hl -> road_ln_hs + c
        push af
        push hl
        ld a,c                  ; drawn with this line of the road data
        add a,a
        ld e,a
        ld d,0
        ld hl,(road_ddesc_p)
        add hl,de
        ld d,road_ln_desc>>8    ; (page-aligned)
        ld a,(de)
        ld (hl),a
        inc e
        inc hl
        ld a,(de)
        ld (hl),a
        ld a,1
        ld (road_whole),a
        ld hl,SCR_PX<<8         ; (all of it changed: 0 to SCR_PX)
        ld (road_touch),hl
        ld (road_wtouch),hl
        ld a,h                  ; the whole line, on the screen (SCR_PX)
        ld (road_draw_width+1),a
        ld (road_draw_width2+1),a
        pop hl
        pop af
        jp road_draw_all

; a = shape: its lines expanded into road_buf (C4 paged), and which line
; of the road data each line shows
road_load:
        ld (road_shape),a
        ld hl,road_gen          ; (road_frame: the lines' road data changed)
        inc (hl)
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        ld de,ROAD_DIR
        add hl,de
        ld e,(hl)               ; the line table
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        sub FIRST_LINE          ; (a multiple of 8)
        rrca
        ld (road_sky_i),a
        inc hl
        ld a,(hl)
        rrca
        ld (road_count),a       ; pairs
        rrca
        rrca
        and #1F
        ld (road_rows),a
        ld hl,road_ln_marks     ; no marks yet
        ld b,LINES
road_load_clear:
        ld (hl),0
        inc l
        djnz road_load_clear
        push de
        pop iy
        ld hl,road_ln_desc      ; each line's line of the road data (sky: 0)
        ld b,LINES
road_load_desc0:
        ld (hl),0
        inc hl
        ld (hl),0
        inc hl
        djnz road_load_desc0
        ld a,(road_sky_i)
        add a,a
        ld e,a
        ld d,0
        ld hl,road_ln_desc
        add hl,de
        ex de,hl
        push iy
        pop hl
        ld a,(road_count)
        add a,a
        ld c,a
        ld b,0
        ldir
        ld de,ROAD_BUF
        ld a,(road_count)
        ld b,a
        ld c,road_ln_lo>>8
        call road_load_set
        ld a,(road_shape)
        cp #13                  ; the fork shapes have a second set of lines
        ld a,0
        jr c,road_load_fork
        ld a,(road_count)
        ld b,a
        ld c,road_ln_alo>>8
        call road_load_set
        push de                 ; a fork's line is both its lines of the
        ld a,(road_count)       ; road data (road_rl_desc compares one word:
        ld b,a                  ; $13's and $14's share main lines with
        add a,a                 ; other other lines): its main's + its
        neg                     ; other's (#8000 up: no shape's plain line;
        ld e,a                  ; tools/road/build.py: none two ways)
        ld d,#FF
        add iy,de               ; (iy back to the other lines' pointers)
        ld a,(road_sky_i)
        add a,a
        ld l,a
        ld h,road_ln_desc>>8
road_load_key:
        ld a,(hl)
        add a,(iy+0)
        ld (hl),a
        inc l
        ld a,(hl)
        adc a,(iy+1)
        ld (hl),a
        inc l
        inc iy
        inc iy
        djnz road_load_key
        pop de
        ld a,#FF
road_load_fork:
        ld (road_fork),a
        ld (road_lm_end),de     ; lists of the lines' marks after them, built
        call rp_load            ; as road_paint.asm needs them (none yet)
        ld hl,road_full         ; the pens' bytes (the marks' follow the
        ld de,road_pen_f        ; phase)
        ld bc,16
        ldir
        ret

; the band phase: which classes are lit, the marks' bytes, and the inks
; the frame is shown with (frame_inks; the stage's: core.asm stage_inks)
road_phase:
        ld a,(road_dshow)       ; (the phase shown: road_dphase)
        ld e,a
        ld d,0
        ld hl,road_lit_table
        add hl,de
        ld a,(hl)
        ld (road_lit),a
road_mk_on      equ $+1
        and #3F                 ; (0: the stage's lit marks are the road's)
        ld c,a
        ld hl,road_pen_f+#11    ; marks of class k: white if lit (the edges',
        ld de,road_full+1       ; #18 + k: red), else pen k
road_phase_mark:
        ld a,(de)
        ld b,a
        rrc c
        jr nc,road_phase_mark_set
        ld b,ROAD_FULL_RED
        ld a,(road_full+WHITE)
road_phase_mark_set:
        ld (hl),a
        set 3,l
        ld (hl),b
        res 3,l
        inc hl
        inc de
        ld a,l
        cp #17
        jr nz,road_phase_mark
        ld hl,inks_base         ; the inks: pens 1-6 lit or dark road
        ld de,(frame_inks)
        ld bc,17
        push de
        ldir
        pop hl
        inc hl
        ld a,(road_lit)
        ld b,6
road_phase_pen:
        rra
road_lit_ink    equ $+1
        ld (hl),ROAD_INK_LIT
        jr c,road_phase_lit
road_dark_ink   equ $+1
        ld (hl),ROAD_INK_DARK
road_phase_lit:
        inc hl
        djnz road_phase_pen
        ret

road_lit_table:                 ; per phase: bit k-1 = class k lit
        db #07,#23,#31,#38,#1C,#0E
inks_base:                      ; pens 0-15, the border (pen 0 the stage's sky)
        db ROAD_INK_SKY,0,0,0,0,0,0,ROAD_INK_WHITE,ROAD_INK_SAND
        db CAR_INK_9,CAR_INK_10,CAR_INK_11,CAR_INK_12,CAR_INK_13,CAR_INK_14
        db SPRITE_INK_15,CAR_INK_9    ; (the border: black)

; the per-line tables a screen keeps: in (de -> its save area) or out; its
; lines of the road data drawn are used there (road_ddesc_p)
SAVE_SIZE       equ 4*LINES     ; (the marks' colours: each screen's own
road_state_in:                  ; road_ln_klit, its page after the area)
        ex de,hl
        ld de,road_ln_hs
        call road_state_50
        ld de,road_ln_kmask
        call road_state_50
        ld (road_ddesc_p),hl
        ret
road_state_out:
        ld hl,road_ln_hs
        call road_state_50
        ld hl,road_ln_kmask
        ; fall through
road_state_50:                  ; (50 bytes, ldi unrolled)
        repeat LINES
        ldi
        rend
        ret

road_whole:     db 0            ; road_line_full drew all of the line
road_gen:       db 0            ; + 1 a shape loaded, or the screens stale
road_save_a:    ds SAVE_SIZE    ; screen A's (the kmasks: KEY_STALE); the
        db 0                    ; road_gen it saw last, its road_ln_klit's
        db road_ln_klit>>8      ; page
road_save_b:    ds SAVE_SIZE
        db 0
        db road_ln_klit_b>>8
road_ddesc_p:   dw 0            ; -> the hidden screen's: per line the line
                                ; of the road data drawn (its save area's)

        include "road_draw.asm"
