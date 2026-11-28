; The other sprites, native: scenery, signs, traffic, as the logic's
; sprite table has them (rs_sprites: y, x, tile), drawn from the sprite
; image in bank C6 (the sprite tiles, the sprite image's VRAM $2000-$353F,
; every other row: tools/sprites/convert.py).
;
; Each is 8x16 logic pixels: 4 bytes on 8 pairs, its x in 2-pixel steps.
; A screen
; remembers the sprites it shows (spr_old_a/b).  If they changed, the road
; is drawn again under the old ones (per line, over the bytes they had)
; and every line where that happened, or where the road just changed, gets
; all its sprites again, last first; then the HUD's cells and the car there.

SPR_MAX         equ 48
        ifndef SPR_LINE_SH          ; (make native-perline-test's: 2)
SPR_LINE_SH     equ 4               ; a line's sprites, 1 << this at most (the
        endif                       ; most on a line: 15, the crash trace's big
SPR_PER_LINE    equ 1<<SPR_LINE_SH  ; car frames; in a list made, 11). More:
                                    ; spr_build_idx leaves those out, writing
                                    ; nothing; while the line holds more, a
                                    ; line drawn again alone misses them until
                                    ; the list changes and all are drawn, and
                                    ; the car's window (spr_on_car) whenever
                                    ; the car's line is drawn again: n1_test.py
                                    ; N1_PER_LINE)
SPR_WHOLE_AT       equ 64              ; (spr_whole - spr_need)
SPR_CFG         equ #C6
SPR_IMAGE       equ #5000           ; in C6 (after the layouts: objects_core.asm)
CAR_TILE        equ #6A             ; the player car's (its own: src/native/car.asm)
SPR_TRAFFIC     equ (#2FC0-#2000)/32 ; the traffic cars', the crowd's, signs'
SPR_TILES_END   equ (#3540-#2000)/32

; the render state's sprite table -> spr_new, spr_n (once a frame)
spr_build:
        call spr_lim                ; (core.asm: the car's tiles?)
        ld hl,rs_sprites
        ld b,(hl)
        inc hl
        ld ix,spr_new               ; (kept: ix - spr_new, 4 each)
        inc b
spr_build_one:
        dec b
        jr z,spr_build_done
        ld d,(hl)                   ; y
        inc hl
        ld e,(hl)                   ; x
        inc hl
        ld a,(hl)                   ; tile
        inc hl
        and #FE
        cp CAR_TILE                 ; the stages' tiles, or those the game
        jr c,spr_build_tile         ; copies (traffic, crowd, signs; the car's
spr_car_lim     equ $+1             ; in its big frames: spr_lim, core.asm:
        cp SPR_TRAFFIC              ; the car's tiles left out while the
spr_car_to      equ $+1             ; native draws it, else spr_build_car's,
        jp c,spr_build_one          ; the traffic's too where they are its)
        cp SPR_TILES_END
        jr nc,spr_build_one
        cp SPR_TRAFFIC+24           ; (the crowd's, the signs')
        jr nc,spr_build_tile
        ld c,a                      ; the traffic's: bit 0 set if its object
        cp SPR_TRAFFIC+12           ; is drawn at full resolution (hr.asm)
        ld a,(hr_ok)
        jr c,spr_build_obj
        ld a,(hr_ok+1)
spr_build_obj:
        or c
spr_build_tile:
        ld c,a                      ; (the tile; bit 0: at full resolution)
spr_build_xy:
        ld a,e                      ; (x first: most of those left out)
        sub LEFT-7                  ; x from LEFT-7 to LEFT+SCR_PX-1? (one
        cp SCR_PX+7                 ; compare: those left of it wrap)
        jr nc,spr_build_one
        sub 7                       ; -7..SCR_PX-1: halved with the borrow as
        rra                         ; its sign
        ld (ix+1),a                 ; its first byte: -4..63
        ld a,d
        sub FIRST_LINE-16           ; y not all above the screen, nor below?
        cp 2*LINES+15
        jr nc,spr_build_one
        sub 14                      ; y + 1 - (FIRST_LINE - 1): -14..100
        sra a
        ld (ix+0),a                 ; its top pair: -7..50
        assert LEFT+SCR_PX <= 256 && FIRST_LINE >= 16 && FIRST_LINE+2*LINES-1 <= 256   ; (the one compares)
        ld a,c                      ; its image offset: tile * 16 (the
        rlca                        ; nibbles swapped: the high byte the
        rlca                        ; low 4 bits, the low byte the high 4;
        rlca                        ; the tile even: its bit 0, at full
        rlca                        ; resolution, from bit 4 to the high
        ld c,a                      ; byte's bit 7: spr_all_one, spr_ol_one)
        and #E0
        ld (ix+2),a
        xor c
        add a,#70
        and #8F
        ld (ix+3),a
        ld de,4                     ; (d, e: done with)
        add ix,de
        ld a,xl                     ; (SPR_MAX: a low byte the list's only
        cp (spr_new+4*SPR_MAX)&#FF  ; at its end)
        jr nz,spr_build_one
spr_build_done:
        ld a,xl                     ; the count: (ix - spr_new) / 4 (< 256)
        sub spr_new&#FF
        rrca
        rrca
        ld (spr_n),a
        ret

; per line its sprites (spr_cnt, spr_idx: spr_on_line's), when the list is
; as the screen shows it (else spr_all draws them all)
spr_build_idx:
        ld a,(spr_n)
        ld c,a
        ld hl,spr_cnt               ; per line: the sprites on it
        ld b,LINES
spr_build_clear:
        ld (hl),0
        inc l
        djnz spr_build_clear
        ld b,c
        inc b
        ld de,spr_new
spr_build_lines:
        dec b
        ret z
        ld a,(de)                   ; its top pair
        ld c,8
spr_build_line:
        cp LINES
        jr nc,spr_build_off
        push af
        ld l,a
        ld h,spr_cnt>>8
        ld a,(hl)
        cp SPR_PER_LINE             ; (the line full: left out, nothing
        jr nc,spr_build_full        ; written)
        inc (hl)
        push de
        ld e,a                      ; spr_idx + SPR_PER_LINE line + count: its
        ld a,l                      ; offset in spr_new
        ld h,0
        repeat SPR_LINE_SH
        add hl,hl
        rend
        ld d,0
        add hl,de
        ld de,spr_idx
        add hl,de
        pop de
        ld a,e
        sub spr_new & #FF
        ld (hl),a
spr_build_full:
        pop af
spr_build_off:
        inc a
        dec c
        jr nz,spr_build_line
        inc de
        inc de
        inc de
        inc de
        jr spr_build_lines

; after the road (C4 paged), ix -> the hidden screen: the sprites up to date
spr_frame:
        ld a,(spr_changed)
        or a
        jr nz,spr_frame_keep
        call spr_idx_build          ; (spr_idx_ok set: core.asm spr_on_car)
        jp spr_frame_lines
spr_frame_keep:                     ; the screen shows these now
        ld e,(ix+14)
        ld d,(ix+15)
        ld hl,spr_n
        ld a,(hl)
        add a,a
        add a,a
        inc a
        ld c,a
        ld b,0
        ldir
        ld hl,spr_need              ; the pass: only the lines with the old
spr_pass_line:                      ; ones' bytes, the road again there;
        ld a,(hl)                   ; then every sprite whole (spr_all)
        or a
        jr nz,spr_pass_do
spr_pass_next:
        inc l
        ld a,l
        cp LINES
        jr c,spr_pass_line
        call spr_all_go
        jr spr_frame_out
spr_pass_do:
        ld (hl),0
        set 6,l                     ; (spr_whole: SPR_WHOLE_AT)
        ld b,(hl)
        ld (hl),0
        res 6,l
        inc h                       ; (spr_lo)
        ld a,(hl)
        ld (hl),SCR_W               ; (none, for next time)
        inc h                       ; (spr_hi)
        ld d,(hl)
        ld (hl),0
        dec h
        dec h
        cp d
        jr nc,spr_pass_next         ; (none on it)
        inc b
        dec b
        jr nz,spr_pass_next         ; (the road drew all of it)
        push hl
        ld c,l
        ld e,a                      ; bytes e to d - 1
        ld a,l
        cp HUD_PAIRS
        jr c,spr_pass_hud
        sub CAR_P0                  ; in the car's window: its line again
        jr c,spr_pass_road
        ld b,a
        ld a,e
        cp CAR_BYTE+CAR_W
        jr nc,spr_pass_road
        ld a,d
        cp CAR_BYTE+1
        jr c,spr_pass_road
        ld a,b
        ld hl,car_touch
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        set 0,(hl)                  ; (the road there: the car's rows again)
spr_pass_road:
        call spr_road_c4
        pop hl
        jr spr_pass_next
spr_pass_hud:
        call spr_hud_road           ; (under the HUD: its gaps only)
        pop hl
        jr spr_pass_next
spr_frame_lines:                    ; each line to do: the road again where
        ld c,0                      ; the old ones were, then all of its
spr_frame_line:                     ; sprites
        ld l,c
        ld h,spr_need>>8
        ld a,(hl)
        or a
        jr z,spr_frame_next
        ld (hl),0
        push bc
        call spr_line
        pop bc
spr_frame_next:
        inc c
        ld a,c
        cp LINES
        jr c,spr_frame_line
spr_frame_out:
        ld bc,#7F00|ROAD_CFG
        ld (ram_cfg),bc            ; (for the interrupt: core.asm snd_irq)
        out (c),c
        ret

; an old sprite at top pair c, first byte e: its bytes on its lines to
; draw the road again over
spr_erase:
        ld a,e                      ; its bytes on the screen: d to e - 1
        or a
        jp p,spr_erase_lo
        xor a
spr_erase_lo:
        ld d,a
        ld a,e
        add a,4
        cp SCR_W+1
        jr c,spr_erase_hi
        ld a,SCR_W
spr_erase_hi:
        ld e,a
        ld a,c                      ; its lines on the screen (c: -7..50):
        ld b,8                      ; from l, b of them
        or a
        jp p,spr_erase_top
        add a,b                     ; (above the top: c + 8 of them, from 0)
        ld b,a
        xor a
spr_erase_top:
        ld l,a
        ld c,spr_need>>8            ; (c: free, the caller's kept)
        add a,b
        sub LINES
        jr c,spr_erase_line
        jr z,spr_erase_line
        neg
        add a,b                     ; (LINES - c; c 50: all below, none)
        ret z
        ld b,a
spr_erase_line:
        ld h,c
        ld (hl),h                   ; (to do: not 0)
        inc h                       ; (spr_lo)
        ld a,d
        cp (hl)
        jr nc,spr_erase_lo_ok
        ld (hl),a
spr_erase_lo_ok:
        inc h                       ; (spr_hi)
        ld a,e
        cp (hl)
        jr c,spr_erase_hi_ok
        ld (hl),a
spr_erase_hi_ok:
        inc l
        djnz spr_erase_line
        ret

; line c: the road again over spr_lo..spr_hi (if any), then its sprites;
; then the HUD's cells or the car there
spr_line:
        ld a,c                      ; (the road drew the whole line now: no
        add a,SPR_WHOLE_AT              ; old sprites left on it)
        ld l,a
        ld h,spr_need>>8
        ld b,(hl)
        ld (hl),0
        ld l,c
        ld h,spr_lo>>8
        ld a,(hl)
        ld (hl),SCR_W               ; (none, for next time)
        ld h,spr_hi>>8
        ld d,(hl)
        ld (hl),0
        cp d
        jp nc,spr_line_sprites
        inc b
        dec b
        jp nz,spr_line_sprites
        cp CAR_BYTE+CAR_W           ; (in the car's window?)
        jr nc,spr_line_out
        ld e,a
        ld a,d
        cp CAR_BYTE+1
        ld a,e
        jr c,spr_line_out
        ld hl,spr_line_win
        ld (hl),1
spr_line_out:
        push bc
        ld e,a                      ; bytes e to d - 1
        ld a,c
        cp HUD_PAIRS
        jr nc,spr_line_road
        call spr_hud_road           ; (under the HUD: its gaps only)
        pop bc
        jr spr_line_sprites
spr_line_road:
        call spr_road
        pop bc
spr_line_sprites:
        push bc
        ld de,SCR_W<<8                 ; all its bytes
        call spr_hud_on_line
        pop bc
        ld a,(spr_ol_car)
        ld hl,spr_line_win
        or (hl)
        ld (hl),0
        ld b,a                      ; (b: they were, or are, in the window)
        ld a,c                      ; (under the HUD: shown, they were in
        cp HUD_PAIRS                ; its gaps; else drawn whole when it
        ret c                       ; comes)
spr_line_car:
        sub CAR_P0
        ret c
        inc b
        dec b
        ret z
        ld l,a
        ld h,0
        ld de,car_touch
        add hl,de
        set 4,(hl)                  ; (the road under the car again there:
        ret                         ; car.asm car_frame)

; line c's road again over bytes e to d - 1 (C4 paged for it)
spr_road:
        ld a,ROAD_CFG               ; (c: the line)
        ld (ram_cfg),a
        ld b,#7F
        out (c),a
spr_road_c4:                        ; (C4 paged already)
        ld a,(road_lines)           ; (lines_a, lines_b: one page)
        add a,c
        add a,c
        ld l,a
        ld h,lines_a>>8
        ld a,(hl)
        inc l
        ld h,(hl)
        add a,e
        ld l,a                      ; (no line crosses a page)
        ld a,(road_sky_i)
        ld b,a
        ld a,c
        cp b
        jp c,hz_span                ; (above the road: the horizon.asm's)
        ld a,d                      ; road_span: columns 2e, 2 (d - e) of them
        sub e
        add a,a
        ld b,a
        ld a,e
        add a,a
        ld d,a
        ld e,b
        jp road_span

; line c's sprites, last first, in bytes e to d - 1 (C6 paged here); c
; set if any is in the car's window (spr_ol_car)
spr_on_line:
        xor a
        ld (spr_ol_car),a
        ld l,c                      ; (none on it: nothing to do)
        ld h,spr_cnt>>8
        or (hl)
        ret z
        ld a,e
        ld (spr_ol_lo+1),a
        ld a,d
        ld (spr_ol_hi+1),a
        xor a
        ld (spr_ol_car),a
        ld a,(road_lines)           ; the line on the screen (lines_a,
        add a,c                     ; lines_b: one page)
        add a,c
        ld l,a
        ld h,lines_a>>8
        ld a,(hl)
        inc l
        ld h,(hl)
        ld l,a
        ld (spr_ol_scr+1),hl
        ld a,c
        ld (spr_ol_line+1),a
        ld a,(spr_ol_lo+1)
        ld (spr_ol_lo2+1),a
        ld a,(spr_ol_hi+1)
        inc a
        ld (spr_ol_hi2+1),a
        ld hl,(spr_ol_scr+1)
        ld (spr_ol_scr2+1),hl
        ld l,c                      ; its sprites
        ld h,spr_cnt>>8
        ld a,(hl)
        or a
        ret z
        ld b,a
        ld l,c
        ld h,0
        repeat SPR_LINE_SH
        add hl,hl
        rend
        ld e,a
        ld d,0
        add hl,de
        ld de,spr_idx-1
        add hl,de                   ; -> the last's
        ld a,SPR_CFG
        push bc
        ld (ram_cfg),a
        ld b,#7F
        out (c),a
        pop bc
spr_ol_one:
        push bc
        push hl
        ld a,(hl)
        ld l,a
        ld h,0
        ld de,spr_new
        add hl,de
spr_ol_line:
        ld a,0                      ; (the line): its row on it
        sub (hl)
        add a,a
        add a,a
        inc hl
        ld c,(hl)                   ; first byte
        inc hl
        add a,(hl)                  ; -> its row's 4 bytes
        ld e,a
        inc hl
        ld a,(hl)
        adc a,SPR_IMAGE>>8
        ld d,a
        ld a,c                      ; (in the car's window? its first
        add a,4                     ; byte signed: by its end)
        cp CAR_BYTE+1
        jr c,spr_ol_far
        cp CAR_BYTE+CAR_W+4
        jr nc,spr_ol_far
        ld a,1
        ld (spr_ol_car),a
spr_ol_far:
        ld a,c                      ; all 4 bytes in?  (the usual)
        or a
        jp m,spr_ol_clip
spr_ol_lo2:
        cp 0
        jr c,spr_ol_clip
        add a,4
spr_ol_hi2:
        cp SCR_W+1
        jr nc,spr_ol_clip
        ld a,c
spr_ol_scr2:
        ld hl,0                     ; (the line's address)
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        ld b,car_mask>>8
        bit 7,d                     ; (at full resolution: hr.asm)
        jp nz,spr_ol_hr_row
spr_ol_row4:
        call spr_row4
        jp spr_ol_next
spr_ol_clip:
        bit 7,d
        jp nz,spr_ol_hr_clip
spr_ol_clip_go:
        ld b,4
spr_ol_byte:
        ld a,(de)
        or a
        jr z,spr_ol_skip
        ld a,c                      ; its byte on the screen: in the bytes?
spr_ol_lo:
        cp 0
        jp m,spr_ol_skip            ; (negative: off the left)
        jr c,spr_ol_skip
spr_ol_hi:
        cp SCR_W
        jr nc,spr_ol_skip
        push bc
spr_ol_scr:
        ld hl,0                     ; (the line's address)
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        ld a,(de)
        ld c,a
        ld b,car_mask>>8
        ld a,(bc)                   ; what it leaves of the road
        and (hl)
        or c
        ROAD_PUT2
        pop bc
spr_ol_skip:
        inc de
        inc c
        djnz spr_ol_byte
spr_ol_next:
        pop hl
        pop bc
        dec hl
        dec b
        jp nz,spr_ol_one
        ret

; a sprite's row: its 4 bytes from de (inc e) at hl (inc l: no line crosses
; a page), b = car_mask>>8; l left at the 4th byte, e past it
spr_row4:
        repeat 3
        ld a,(de)
        inc e
        or a
        jr z,$+18                   ; (none of it: to inc l; ROAD_PUT2: 12 bytes)
        ld c,a
        ld a,(bc)                   ; what it leaves
        and (hl)
        or c
        ROAD_PUT2
        inc l
        rend
        ld a,(de)
        inc e
        or a
        ret z
        ld c,a
        ld a,(bc)
        and (hl)
        or c
        ROAD_PUT2
        ret

spr_ol_car:     db 0
spr_line_win:   db 0                    ; spr_line: the road again in the window                    ; spr_on_line: one in the car's window
spr_n:          db 0
spr_new:        ds 4*SPR_MAX        ; per sprite: top pair, first byte (both
                                    ; signed), image offset
        assert 4*SPR_MAX < 256      ; (spr_build: its end, its count by xl)
spr_img_v:      db 0                ; the image's version (the harness's)
spr_changed:    db 0                ; spr_frame_pre's: the screen's sprites changed
spr_old_a:      ds 1+4*SPR_MAX      ; per screen: the ones it shows
spr_old_b:      ds 1+4*SPR_MAX

; (here for room: the page's end before spr_cnt; core.asm's)
; the sprites' image's code (gfx.asm, in C6), for the logic: its registers
; as they were, C6 paged in while it runs (each stub: call gfx_call, then
; the routine's address)
; (tile_script: disc_job_x.asm, for room; gfx_none as gfx_call,
; no set's parts read ahead after it)
stage_gfx:                          ; (the stage's graphics)
        ld a,(v_stage)
        call gfx_none
        dw gfx_stage
vdp_planar:                         ; (hl the unpack's
vdp_copy:                           ; number, gfx.txt's, de the VRAM address)
        call gfx_none
        dw gfx_unpack
img_stream:                         ; (none queued, v_stream_queue 0:
        push af                     ; nothing to do, no gfx_call)
        ld a,(v_stream_queue)
        or a
        jr nz,img_stream_go
        pop af
        ret
img_stream_go:
        pop af
        call gfx_call
        dw gfx_stream
img_crowd:
        call gfx_call
        dw gfx_crowd
img_sign:                           ; (v_sign_shown = v_sign_frame: the sign
        push af                     ; shown already, nothing to do)
        push hl
        ld hl,v_sign_frame
        ld a,(hl)
        inc l                       ; (v_sign_shown: one page)
        cp (hl)
        pop hl
        jr nz,img_sign_go
        pop af
        ret
img_sign_go:
        pop af
        call gfx_call
        dw gfx_sign
img_ending:
        call gfx_call
        dw gfx_ending
; (hz_stage, stage_objects's: disc_job_x.asm, for room)
start_road:                         ; (hud_gone's: before the road, ix ->
        ld (START_IX),ix            ; the hidden screen; and hz_frame's: after
        xor a                       ; it) the start line's picture
        jr start_hook               ; (start.asm), C4 paged after
start_draw:
        call arch_go                ; (the arches first: arch.asm)
        ld a,1
        jr start_hook
hud_text:                           ; (core.asm's: the HUD, in C5 by its
        ld bc,#7F00|CAR_CFG         ; glyphs, and the start's banner, then
        ld (ram_cfg),bc             ; the texts over the race, texts.asm)
        out (c),c
        call ban_hud                ; (banner.asm: hud_frame first)
        ld a,2
start_hook:                         ; (C6 for it, not through gfx_call: its
        ld bc,#7F00|GFX_CFG         ; callers keep no registers over it;
        ld (ram_cfg),bc             ; ix: start_road's back as it was,
        out (c),c                   ; start_draw's, hud_text's not kept)
        call start_frame
        ld bc,#7F00|ROAD_CFG
        ld (ram_cfg),bc
        out (c),c
        ret
gfx_call:
        ex (sp),ix                  ; ix -> the routine's address
        push af
        push bc
        push de
        push hl
        ld c,(ix+0)
        ld b,(ix+1)
        push bc
        pop ix
        ld bc,#7F00|GFX_CFG
        ld (ram_cfg),bc            ; (for the interrupt: core.asm snd_irq)
        out (c),c
        call gfx_jp
        ld bc,#7FC0
        ld (ram_cfg),bc
        out (c),c
        pop hl
        pop de
        pop bc
        pop af
        pop ix                      ; (back to the stub's caller)
        ret
gfx_jp:
        jp (ix)

; for gfx.asm (C6 paged back after): a = base 1's (hl); base 1's (hl) = a;
; bc bytes from C4's hl to de
peek1:
        push bc
        ld bc,#7FC0
        ld (ram_cfg),bc
        out (c),c
        ld a,(hl)
gfx_c6:
        ld bc,#7F00|GFX_CFG
        ld (ram_cfg),bc
        out (c),c
        pop bc
        ret
poke1:
        push bc
        ld bc,#7FC0
        ld (ram_cfg),bc
        out (c),c
        ld (hl),a
        jr gfx_c6
fetch4:                             ; (or C5's: fetch_cfg set by gfx.asm)
        push bc
fetch_cfg       equ $+1
        ld bc,#7FC4
        ld (ram_cfg),bc
        out (c),c
        pop bc
        ldir
        push bc
        jr gfx_c6

; the sound's tick (src/native/sound.asm, in bank C6), at 60 Hz whatever
; the game does (here for room), the game's command ($C000, base 1) handed
; over; a big song not in the slot yet: quiet, the
; command kept, the song asked for (sound_load); bc, af saved already
snd_irq:
        ld a,(snd_on)
        or a
        ret z
        ld a,(snd_race)             ; in a race (flow.asm flow_sound): one
        or a                        ; tick in five not (the race loop
        jr z,snd_irq_tick           ; takes a frame more one loop in five:
        dec a                       ; its music there ~48 ticks a second)
        ld (snd_race),a
        jr z,snd_irq_ended
snd_irq_lag_on:
        ld a,(snd_lag)
        dec a
        jr nz,snd_irq_lag
        ld a,5
snd_irq_lag:
        ld (snd_lag),a
        ret z
snd_irq_tick:
        push hl
        push de
        push ix
        ex af,af'                   ; (af' kept: the driver's ex af,af', and
        push af                     ; the logic's math_mul16's: math.asm)
        ld bc,#7FC0
        out (c),c
        ld hl,v_sound_cmd
        ld a,(hl)
        or a
        jp p,snd_irq_none
        ld e,a
        sub #81                     ; ($81-$83, $8E-$90: the slot's)
        cp 3
        jr c,snd_irq_song
        sub #8E-#81
        cp 3
        jr nc,snd_irq_take
snd_irq_song:
        ld b,a
        ld a,(snd_loaded)
        cp b
        jr z,snd_irq_take
        ld a,b
        ld (snd_want),a
        ld bc,#7F00|SOUND_CFG
        out (c),c
        call SND_QUIET
        jr snd_irq_out
snd_irq_take:
        ld (hl),0
        ld a,e
        jr snd_irq_go
snd_irq_none:
        xor a
snd_irq_go:
        ld bc,#7F00|SOUND_CFG
        out (c),c
        ld hl,snd_reset
        ld d,(hl)
        ld (hl),0
        call SND_TICK
snd_irq_out:
        ld bc,(ram_cfg)
        out (c),c
        pop af
        ex af,af'
        pop ix
        pop de
        pop hl
        ret
snd_irq_ended:                      ; (the race's lag over: the clock's step
        ld a,4                      ; every 4 again, from the next period:
        ld (irq_lim),a              ; core.asm irq_sound)
        jr snd_irq_lag_on

        include "gate.asm"          ; (here for room)

; (here for room) road.asm's road_phase's: the band phase a picture shows
; (road_dshow), by frame_draw (base 1 paged).  n1_test.py (road_half 0):
; the record's.  The game: its own, forward only (the logic's moves ~4.5 of
; the 6 a step at full speed: a picture at a time it went back, or half a
; cycle), as the speed: + the speed x the frames since it moved x 1.5
; (256ths: the logic's own rate, 3 x speed twice a loop, ~1.44 a frame), at
; most 2 a picture; still while the logic's is (v_band_phase: the pause, time
; up's)
road_dphase:
        ld a,(road_half)
        or a
        ld a,(rs_phase)
        jr z,road_dph_on
        ld hl,(v_band_phase)               ; (carry clear: or a)
        ld de,(road_dpl)
        ld (road_dpl),hl
        sbc hl,de
        ret z
        ld a,(frames)               ; the frames since (1-16, mod 16 with
        ld hl,road_dfr              ; 0 as 16: after a stop any, at most 2
        ld b,(hl)                   ; then)
        ld (hl),a
        sub b
        dec a
        and 15
        inc a
        ld b,a
        ld de,(rs_speed)
        ld hl,0
road_dph_add:
        add hl,de                   ; (16 x 293 x 1.5: no carry)
        djnz road_dph_add
        ld d,h
        ld e,l
        srl d
        rr e
        add hl,de
        ld a,h                      ; at most 2 (3: half a cycle; more: back)
        cp 2
        jr c,road_dph_max
        ld hl,#200
road_dph_max:
        ld de,(road_dph)
        add hl,de
        ld a,h
        cp 6
        jr c,road_dph_set
        sub 6
        ld h,a
road_dph_set:
        ld (road_dph),hl
road_dph_on:
        ld (road_dshow),a
        ret
road_dph:       dw 0                ; the game's phase (h) and its 256ths
road_dpl:       dw 0                ; v_band_phase at the last picture
road_dfr:       db 0                ; frames at the phase's last move
road_dshow:     db 0                ; the phase shown

        align 256
spr_cnt:        ds LINES            ; per line: its sprites (spr_idx)
spr_idx:        ds SPR_PER_LINE*LINES ; per line: SPR_PER_LINE offsets in spr_new
        if SPR_LINE_SH < 4          ; (a build of fewer a line, make native-perline-
        ds (16-SPR_PER_LINE)*LINES  ; test's: the room of 16 a line kept, so that
        endif                       ; what follows is where the game's is: prof_buf
                                    ; in its page)
prof_buf:       ds 80               ; a curve profile, from bank 5 (core.asm's:
                                    ; here for room, before the page's end)

; (here for room: the page's rest) hr.asm's: hr_slow's spr_rw writer for a
; row in part (spr_rw_clip's: bytes spr_clip_lo to a - 1); on a sky line
; as ever
hr_rw_clip:
        ld (hr_clip_hi+1),a
        ld a,b
        ld hl,road_sky_i
        cp (hl)
        ld a,(hr_clip_hi+1)
        jp c,spr_rw_clip
        ld a,(spr_clip_lo+1)
        ld (hr_clip_lo+1),a
        call spr_rw_at
        ld l,a
        ; fall through

; a row at full resolution from byte c (signed) of the line at hl (its
; first), its bytes hr_clip_lo to hr_clip_hi - 1 only (the operands); de
; as hr_row8's (C6 paged)
hr_clip:
        ld b,4
hr_clip_byte:
        ld a,c
hr_clip_lo:
        cp 0
        jp m,hr_clip_next           ; (negative: off the left)
        jr c,hr_clip_next
hr_clip_hi:
        cp SCR_W
        jr nc,hr_clip_next
        push hl
        push bc
        add a,l
        ld l,a
        ld b,car_mask>>8
        ld a,(de)                   ; the even row's byte: scanlines 0, 1
        or a
        jr z,hr_clip_odd
        ld c,a
        ld a,(bc)
        and (hl)
        or c
        ld (hl),a
        set 3,h
        ld (hl),a
        res 3,h
hr_clip_odd:
        ld a,d                      ; the odd row's: 2, 3
        sub HR_K
        ld d,a
        set 4,h
        ld a,(de)
        or a
        jr z,hr_clip_back
        ld c,a
        ld a,(bc)
        and (hl)
        or c
        ld (hl),a
        set 3,h
        ld (hl),a
hr_clip_back:
        ld a,d
        add a,HR_K
        ld d,a
        pop bc
        pop hl
hr_clip_next:
        inc e
        inc c
        djnz hr_clip_byte
        ret
arch_on:        db 0                ; (objects.asm arch_tiles': the arches'
arch_pp:        dw 0                ; sizes, a bit each, 2-9; the stage's parts)
        align 256
spr_need:       ds LINES            ; per line: its sprites to draw again
        ds SPR_WHOLE_AT-LINES
spr_whole:      ds LINES            ; per line: the road drew all of it

; (here for room: the page's rest)
; spr_line's and spr_pass's on a HUD line c (spr_road pages C4): the road again over bytes e to
; d - 1; the HUD shown, only in its gaps (its cells hide the rest: the
; sprites are drawn there only too), else all, its cells then again
spr_hud_road:
        ld a,(rs_hud)
        or a
        jr nz,spr_hud_road_gaps
        push de
        ld a,e
        add a,a
        ld h,a
        ld a,d
        add a,a
        ld l,a
        call hud_mark
        pop de
        jp spr_road
spr_hud_road_gaps:
        call spr_hud_gaps
spr_hud_road_gap:
        ld a,(hl)                   ; this gap's bytes and e - d's
        or a
        ret z
        push de
        cp e
        jr c,spr_hud_road_lo
        ld e,a
spr_hud_road_lo:
        inc hl
        ld a,(hl)
        inc hl
        cp d
        jr nc,spr_hud_road_hi
        ld d,a
spr_hud_road_hi:
        ld a,e
        cp d
        jr nc,spr_hud_road_none
        push hl
        push bc
        call spr_road
        pop bc
        pop hl
spr_hud_road_none:
        pop de
        jr spr_hud_road_gap

; spr_line's: line c's sprites in bytes e to d - 1; on a HUD line (the HUD
; shown) in its gaps
spr_hud_on_line:
        ld a,c
        cp HUD_PAIRS
        jp nc,spr_on_line
        ld a,(rs_hud)
        or a
        jp z,spr_on_line
        call spr_hud_gaps
spr_hud_on_gap:
        ld e,(hl)
        inc e
        dec e
        ret z
        inc hl
        ld d,(hl)
        inc hl
        push hl
        push bc
        call spr_on_line
        pop bc
        pop hl
        jr spr_hud_on_gap

; hl -> line c's row's gaps (HUD_NONE cells: bytes lo, hi; 0)
spr_hud_gaps:
        ld hl,spr_hud_gap0
        ld a,c
        cp 4
        ret c
        ld hl,spr_hud_gap1
        ret
spr_hud_gap0:   db 20,32,0          ; (hud.asm hud_cells: row 0's 5-7)
spr_hud_gap1:   db 32,36,44,48,0    ; (row 1's 8, 11; each lo 3 or more:
                                    ; spr_rw_gap's test, c from -4)

; the pass's end: every sprite whole
spr_all_go:
        ld bc,#7F00|SPR_CFG
        ld (ram_cfg),bc
        out (c),c
        jp spr_all

; (here for room) hr.asm's: hr_slow's spr_rw writer for a row all in
; (spr_rw_in's); on a sky line as ever
hr_rw_in:
        ld a,b
        ld hl,road_sky_i
        cp (hl)
        jp c,spr_rw_in
        call spr_rw_at
        add a,c
        ld l,a
        ld b,car_mask>>8
        jp hr_row8
arch_go:                            ; (start_draw's: the arches, C5's:
        call arch_hook              ; arch.asm; here for room)
        jp arch_draw
        align 256
spr_lo:         ds LINES            ; per line: the bytes to draw the road

; (here for room: the page's rest) horizon.asm's hz_line: ixl whole cells
; from de's on, at hl (as hz_lcell, then hz_lbytes' 4 bytes each, inline:
; hz_setup sets the row's page and wrap here too); ixh kept (hz_line's)
hz_cells:
        ld a,(de)
        inc e
hz_cells_wrap:
        set 7,e
        cp #40                      ; the sky's? (horizon.py: image 0, zeros)
        jp z,hz_cells_sky           ; (core.asm)
hz_cells_img:
        ld c,a
        and 1
hz_cells_page:
        add a,0
        ld b,a
        res 0,c
        ld a,(bc)
        inc c
        cp (hl)
        jr z,$+14
        ld (hl),a
        set 3,h
        ld (hl),a
        set 4,h
        ld (hl),a
        res 3,h
        ld (hl),a
        res 4,h
        inc l
        ld a,(bc)
        inc c
        cp (hl)
        jr z,$+14
        ld (hl),a
        set 3,h
        ld (hl),a
        set 4,h
        ld (hl),a
        res 3,h
        ld (hl),a
        res 4,h
        inc l
        ld a,(bc)
        inc c
        cp (hl)
        jr z,$+14
        ld (hl),a
        set 3,h
        ld (hl),a
        set 4,h
        ld (hl),a
        res 3,h
        ld (hl),a
        res 4,h
        inc l
        ld a,(bc)
        inc c
        cp (hl)
        jr z,$+14
        ld (hl),a
        set 3,h
        ld (hl),a
        set 4,h
        ld (hl),a
        res 3,h
        ld (hl),a
        res 4,h
        inc l
        dec ixl
        jp nz,hz_cells
        ret

; spr_all's: row de (4 bytes) of a sprite on line a, from byte c (signed);
; the car's line marked if it is in its window; on the HUD's lines (shown)
; only in its gaps
spr_rw:
        ld b,a
        cp HUD_PAIRS
        jr nc,spr_rw_car
        ld a,(rs_hud)
        or a
        jr z,spr_rw_go
        ld hl,spr_hud_gap0
        ld a,b
        cp 4
        jr c,spr_rw_gap
        ld hl,spr_hud_gap1
spr_rw_gap:
        ld a,(hl)
        or a
        ret z
        ld (spr_clip_lo+1),a
        ld a,c                      ; (its last byte before the gap: none)
        add a,3
        cp (hl)
        inc hl
        jr c,spr_rw_gap_out
        ld a,c                      ; (from its end: none; c < 0 there too)
        cp (hl)
        ld a,(hl)
        inc hl
        jr nc,spr_rw_gap
        push hl
        push bc
        push de
spr_rw_cclip    equ $+1             ; (hr.asm hr_slow's: hr_rw_clip)
        call spr_rw_clip
        pop de
        pop bc
        pop hl
        jr spr_rw_gap
spr_rw_gap_out:
        inc hl
        jr spr_rw_gap
spr_rw_car:
        cp CAR_P0
        jr c,spr_rw_go
        ld a,c                      ; (c signed: by its end)
        add a,4
        cp CAR_BYTE+1
        jr c,spr_rw_go
        cp CAR_BYTE+CAR_W+4
        jr nc,spr_rw_go
        ld a,b
        sub CAR_P0
        ld hl,car_touch
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        set 4,(hl)                  ; (as spr_line_car)
spr_rw_go:
        ld a,c                      ; all 4 bytes in?  (the usual)
        cp SCR_W-3
spr_rw_jin      equ $+1             ; (hr_slow's: hr_rw_in)
        jp c,spr_rw_in
        xor a
        ld (spr_clip_lo+1),a
        ld a,SCR_W
spr_rw_jclip    equ $+1             ; (hr_slow's: hr_rw_clip)
        jp spr_rw_clip
arch_erase:                         ; (arch.asm's, C5 paged: spr_road, C4
        call spr_road               ; for it, then C5 again; here for room)
arch_hook:                          ; (C5 for arch.asm)
        ld bc,#7F00|CAR_CFG
        ld (ram_cfg),bc
        out (c),c
        ret

        align 256                   ; again over, lo to hi - 1
spr_hi:         ds LINES
        assert spr_lo == spr_need+#100 && spr_hi == spr_need+#200 && SPR_WHOLE_AT == 64 ; (the pass, spr_erase: inc h, set 6,l)
