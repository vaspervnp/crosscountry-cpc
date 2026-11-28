; A road line moved by its marks and its sand edges (from Country
; Ride's "only the road, and a margin"): the road's surface between its
; marks is one pen (its colour the inks') and the sand never changes, so a
; line that only moved (its line of the road data as drawn, its mask's
; other part off the screen before and after) changes in its marks and its
; sand edges alone.  Its old marks, if they showed lit, become the road
; (rp_marks with the road's byte, at the scroll drawn with: the line then
; its form, sand | road | sand, as drawn), the new form is drawn between
; the old edges and the new (rp_form: sand where the road left, the road
; where it came), its new marks if lit; the line in full instead if that
; costs more (rp_paint), or if its mask showed or shows; the old sprites'
; bytes on it (spr_frame_pre's) in its new form too, so the sprites' pass
; draws no road under them there (spr_whole); its marks in their new
; colours alone likewise (rp_lit).  What it drew it marks itself (rp_touch:
; road_frame_after's, its sprites, the HUD's cells, the car's line again),
; on to road_rl_next.
; road_frame's (road.asm, C4 paged: here, in C4, for room; horizon.asm
; includes it).

RP_WHOLE        equ 112         ; rp_paint's costs, in ~15 NOPs (measured
RP_WHOLE_FORK   equ 120         ; per line, its thresholds the least NOPs a
                                ; picture on the goal flow's 400-1400,
                                ; 2000-3500 and 8000-9500 with the
                                ; painter's costs then): a line in full
                                ; ~1,970 (a fork's ~2,240) and its ~260 for
                                ; the rule; against
                                ; a mark drawn or drawn again as the road
                                ; ~120 (8), the sand's edges ~8 a pixel of
                                ; |d| (|d| / 2), the old sprites' bytes ~30
                                ; each (2, and 8)

; road_frame's (c = #80 + the line, de -> its scroll, b: kept): its mask key
; changed (a: the new one); as drawn none or a mask (not sky, the
; horizon's, stale), the mask off the screen then and now: moved, or its
; marks' colours
rp_kchg:
        ld l,c
        ld h,road_ln_kmask>>8
        ld a,(hl)
        cp KEY_STALE
        jp nc,road_rl_new
        jr rp_mask_k

; masked (or a fork's line), the key as drawn, moved
rp_mmove:
        ld l,c
        ld h,road_ln_kmask>>8
        ld a,(hl)
rp_mask_k:                          ; a = the key as drawn
        res 7,l
        ld h,road_ln_hs>>8
        ld h,(hl)                   ; at the scroll drawn with
        call rp_mon
        jp c,road_rl_new
        ld l,c
        set 6,l
        ld h,road_key>>8
        ld a,(hl)                   ; the key now
        res 6,l
        ld h,road_ln_kmask>>8
        ld (hl),a                   ; (drawn with it: off the screen)
        ld l,a
        ld a,(de)
        ld h,a                      ; at the scroll now
        ld a,l
        call rp_mon
        jp c,road_rl_new
        ld a,(de)
        ld l,c
        res 7,l
        ld h,road_ln_hs>>8
        cp (hl)
        jp z,road_rl_still          ; (not moved: its marks' colours?)
        push bc
        push de
        res 7,c
        ; fall through

; line c (0-49) as drawn but for its scroll, now a (hl -> road_ln_hs + c);
; its mask's other part off the screen before and after: its marks and sand
; edges moved, or the line in full if that costs more (jumped to: bc, de
; pushed, road_rl_moved's and rp_mask_k's; on to road_rl_next, rp_touch,
; or in full to road_rl_done)
rp_paint:
        ld b,(hl)                   ; b: the scroll drawn with
        ld (hl),a                   ; (now this)
        ld e,a                      ; e: the scroll now
        ld h,road_ln_marks>>8
        ld a,(hl)
        or a
        jp m,rp_paint_full          ; (its marks not listed: in full)
        ld d,a                      ; d: its marks
        set 7,l
rp_klp1:
        ld h,0                      ; (road_frame's: the hidden screen's
        ld a,(hl)                   ; road_ln_klit) lit as drawn (drawn again
        ld ixl,a                    ; as the road)
        or a
rp_par:
        ld a,0                      ; (road_frame's: road_rl_par's) lit now
        jr z,$+3                    ; (drawn); unlit as drawn, those put off
        xor a                       ; as road_rl_marks' are stay so (drawn
        and d                       ; the next visit)
        ld a,0
        jr nz,rp_paint_lit
rp_lit1:
        ld a,0                      ; (road_frame's: road_lit)
        and d
rp_paint_lit:
        ld (hl),a                   ; (drawn with these)
        ld d,a                      ; d: lit now
        or ixl                      ; (none lit as drawn or now: anything to
        call z,rp_none              ; draw?)
        call rp_line                ; (iyl: its marks << 3)
        ld a,ixl                    ; the marks to draw: 8 for each
        or a
        jr z,$+4
        ld a,iyl
        inc d
        dec d
        jr z,$+4
        add a,iyl
        ld ixh,a                    ; (ixh: the cost)
        ld a,(rp_fq+1)              ; the sand's edges: |d| / 2 (no sand: none)
        or a
        jr z,rp_paint_x
        ld a,e
        sub b
        jp p,$+5
        neg
        srl a
        add a,ixh
        jr c,rp_paint_full
        ld ixh,a
rp_paint_x:                         ; the old sprites' bytes on it: 2 each, 8
        ld l,c
        ld h,spr_hi>>8
        ld a,(hl)
        dec h
        sub (hl)
        jr c,rp_paint_y
        jr z,rp_paint_y
        add a,4
        add a,a
        add a,ixh
        jr c,rp_paint_full
        ld ixh,a
rp_paint_y:
        ld a,ixh
rp_wcmp:
        cp RP_WHOLE                 ; (rp_load's: a fork's RP_WHOLE_FORK)
        jr c,rp_paint_go
rp_paint_full:
        ld a,e                      ; (costs more: in full)
        ld l,c
        ld h,road_ln_hs>>8
        call road_line_full
        jp road_rl_done
rp_paint_go:
        ld iyl,0                    ; (nothing drawn yet: the car's window)
        push de                     ; (d: lit now, e: the scroll now)
        ld a,ixl                    ; (lit as drawn)
        or a                        ; the old marks: the road again
        jr z,rp_paint_sw
        ld a,iyh                    ; (the road's byte)
        ld ixh,a
        ld ixl,a
        ld a,b
        push bc
        call rp_marks
        pop bc
        pop de
        push de
rp_paint_sw:
rp_bsk:
        ld a,0                      ; (rp_frame's: the sand's byte) S ^ K, its
        xor iyh                     ; left pixel: ixl, ixh (rp_form's, once a
        ld ixl,a                    ; line)
        and #AA
        ld ixh,a
        ld a,(rp_fq+1)
        or a
        jr z,rp_line_c              ; (no sand: no edges)
        ld a,e                      ; the new form, from the old edges to
        sub b                       ; the new: from a1 = x1 - LEFT + e (to the
        ld l,a                      ; left) or a0 = a1 - d, |d| pixels, and r
        ld a,e                      ; on
rp_x1:
        add a,0                     ; (rp_line's: x1 - LEFT)
        ld (rp_fa+1),a
        bit 7,l
        jr nz,rp_paint_l
        ld b,l
        sub b
        jr rp_paint_a
rp_paint_l:
        ld h,a
        xor a
        sub l
        ld b,a
        ld a,h
rp_paint_a:
        push af
        push bc
        call rp_form
        pop bc
        pop af
rp_fr:
        sub 0                       ; (rp_line's: q, + r)
        call rp_form
rp_line_c:
        ld c,0                      ; (rp_line's: the line)
        ld l,c                      ; the old sprites' bytes on it, if any
        ld h,spr_lo>>8              ; (spr_frame_pre's): its form there too,
        ld a,(hl)                   ; the road under them drawn (spr_whole)
        inc h
        cp (hl)
        jr nc,rp_paint_car
        ld b,(hl)
        ld h,spr_need>>8
        set 6,l
        ld (hl),h
        assert spr_need+#100 == spr_lo && spr_need+#200 == spr_hi && SPR_WHOLE_AT == 64
        ld c,a
        ld a,b
        sub c
        add a,a
        ld b,a
        ld a,c
        add a,a
        call rp_form
rp_paint_car:
        ld a,(rp_line_c+1)          ; a car's line where the road under the
        sub CAR_P0                  ; car is drawn again (car_touch 8,
        jr c,rp_paint_marks         ; car_prep's: the car changed there, the
        add a,car_touch&#FF         ; new not hiding the old), its window
        ld l,a                      ; changed: its form there, all of it
        ld h,car_touch>>8           ; (car_touch 2: car_line draws only the
        bit 3,(hl)                  ; car's rows, not the road under it and
        jr z,rp_paint_marks         ; its sprites again; elsewhere only the
        ld a,iyl                    ; car's rows, over what the painter drew;
        or a                        ; 1 with it, rp_touch's: iyl stays)
        jr z,rp_paint_marks
        set 1,(hl)
        ld b,2*CAR_W                ; (its pixels from 2 CAR_BYTE)
        ld a,2*CAR_BYTE
        call rp_form
rp_paint_marks:
        pop de
        ld a,d                      ; the new marks, if lit
        or a
        jr z,rp_touch
        call rp_bytes_lit
        ld a,e
        call rp_marks
        ; fall through

; rp_paint's and rp_lit's end (bc, de pushed): what rp_form and rp_marks
; drew (rp_drawn: all of the line; iyl: the car's window) as
; road_frame_after takes it: its sprites again, the HUD's cells there
; (hud_mark's, 0 to SCR_PX), the car's line again (car_touch 1); on to
; road_rl_next (road_touch, road_wtouch, road_whole untouched: none)
rp_touch:
        pop de
        pop bc
rp_drawn:
        ld a,0                      ; (rp_line's: 0; rp_form's, rp_marks')
        or a
        jp z,road_rl_next
        ld l,c
        res 7,l
        ld h,spr_need>>8
        ld (hl),1                   ; (its sprites again)
        ld a,l
        cp HUD_PAIRS
        jr c,rp_touch_hud
        sub CAR_P0
        jp c,road_rl_next
        ld l,a
        ld a,iyl
        or a
        jp z,road_rl_next
        ld a,l
        add a,car_touch&#FF
        ld l,a
        ld h,car_touch>>8
        set 0,(hl)                  ; (its others car_prep's, rp_paint_car's)
        jp road_rl_next
rp_touch_hud:                       ; (hud_mark's: from 0, to SCR_PX)
        add a,hud_tlo&#FF
        ld l,a
        ld h,hud_tlo>>8
        ld (hl),0
        add a,HUD_PAIRS
        ld l,a
        ld a,SCR_PX
        cp (hl)
        jp c,road_rl_next
        ld (hl),a
        jp road_rl_next
        assert hud_tlo>>8 == (hud_tlo+2*HUD_PAIRS-1)>>8

; road_rl_marks' (jumped to: bc, de pushed; c = the line, 0-49; a = its
; scroll): its marks again in their colours now (road_ln_klit: these), in
; what changed
rp_lit:
        ld e,a
        ld l,c
        ld h,road_ln_marks>>8
        ld a,(hl)
        or a
        jp m,rp_paint_full          ; (its marks not listed: in full)
rp_lit2:
        and 0                       ; (road_frame's: road_lit)
        ld b,a
        set 7,l
rp_klp2:
        ld h,0                      ; (road_frame's: road_ln_klit's page)
        ld (hl),b
        call rp_line
        ld iyl,0                    ; (nothing drawn yet: the car's window)
        call rp_bytes_lit
        ld a,e
        call rp_marks
        jr rp_touch

; masked (or a fork's line), as drawn but for its marks' colours: as
; road_rl_marks' if the mask is off the screen
rp_mput:
        ld l,c
        ld h,road_ln_kmask>>8
        ld a,(hl)
        res 7,l
        ld h,road_ln_hs>>8
        ld h,(hl)
        call rp_mon
        ld l,c
        jp nc,road_rl_marks
        jp road_rl_mput

; mask key a (b | #80 from the left; KEY_STALE up as shown) at scroll h:
; c if its other part (sand, the fork's other line) shows on the screen (l
; changed): the columns m = 256 - 4b up, or (from the left) those before
; m, against those shown, lo = LEFT - scroll to lo + 127 (mod 256)
rp_mon:
        ld l,a
        and #7F
        ret z                       ; (no mask: nc)
        add a,a
        add a,a
        ret c                       ; (b 64 up: as shown)
        bit 7,l
        ld l,a                      ; l = 4b
        ld a,LEFT
        jr nz,rp_mon_left
        sub h                       ; m up shows unless lo + 128 <= m: lo +
        add a,l                     ; 4b <= 128
        ret c
        cp SCR_PX+1
        ccf
        ret
rp_mon_left:
        sub h                       ; before m shows unless m <= lo <= 128:
        cp SCR_PX+1                 ; lo + 4b past 255
        ccf
        ret c
        add a,l
        ccf
        ret

; line c (0-49): its marks list (built if not yet: rp_lists) and its
; form, x1 (sand to it, then its road k to 256 - x1; 0: the road k all
; through, a fork's) and k: q = 2 x1 (rp_fq, rp_fr), x1 - LEFT (rp_x1), k
; (rp_k), the road's byte (iyh); its screen address; the car's window if a
; car's line (rp_mk_cw0); the line (rp_line_c); nothing drawn yet
; (rp_drawn).  iyl = its marks << 3 (bc, de kept)
rp_line:
        ld a,c
        ld (rp_line_c+1),a
        add a,a                     ; its marks list (built if not yet)
        add a,rp_lists&#FF
        ld l,a
        ld h,rp_lists>>8
        ld a,(hl)
        inc l
        ld h,(hl)
        ld l,a
        inc h
        dec h
        call z,rp_list_new
        ld a,(hl)                   ; k | n << 3
        and #38
        ld iyl,a
        xor (hl)                    ; k
        inc hl
        ld (rp_k+1),a
        ld (rp_pk+1),a
rp_pk:
        ld a,(road_pen_f)           ; the road's byte
        assert (road_pen_f&#FF) == 0
        ld iyh,a
        ld a,(hl)                   ; x1
        inc hl
        ld (rp_list+1),hl
        sub LEFT
        ld (rp_x1+1),a
        add a,LEFT
        add a,a
        ld (rp_fq+1),a
        ld (rp_fr+1),a
rp_lns:
        ld a,0                      ; (road_frame's: road_lines' low byte)
        add a,c                     ; its screen address (lines_a, lines_b:
        add a,c                     ; one page)
        ld l,a
        ld h,lines_a>>8
        ld a,(hl)
        inc l
        ld h,(hl)
        ld l,a
        ld (rp_scr_f+1),hl
        ld (rp_scr+1),a
        ld (rp_scr2+1),a
        ld a,h
        ld (rp_scrh+1),a
        ld a,c                      ; the car's window, if a car's line
        cp CAR_P0
        ld a,#FF
        jr c,$+4
        ld a,2*CAR_BYTE+1
        ld (rp_mk_cw0+1),a
        xor a                       ; (none drawn)
        ld (rp_drawn+1),a
        ret

; rp_line's: line c's marks list built now (road_draw.asm road_lm_one),
; its pointer in rp_lists -> hl (bc, de kept)
rp_list_new:
        push de
        call road_marks_list
        ld a,c
        add a,a
        add a,rp_lists&#FF
        ld l,a
        ld h,rp_lists>>8
        ld (hl),e
        inc l
        ld (hl),d
        ex de,hl
        pop de
        ret

; rp_paint's (bc, de its; ixl, d 0: no marks lit as drawn or now): no old
; sprites' bytes on it and its edges' pixels (rp_paint's, rp_form's) both
; off the screen, or no sand: nothing to draw, on (bc, de popped) to
; road_rl_next; else back (its marks list not yet built: back, rp_line
; builds it)
rp_none:
        ld l,c
        ld h,spr_hi>>8
        ld a,(hl)
        dec h
        cp (hl)
        jr c,$+3
        ret nz                      ; (the old sprites' bytes on it)
        ld a,c
        add a,a
        add a,rp_lists&#FF
        ld l,a
        ld h,rp_lists>>8
        ld a,(hl)
        inc l
        ld h,(hl)
        ld l,a
        inc h
        dec h
        ret z                       ; (no list yet)
        inc hl
        ld a,(hl)                   ; x1
        ld l,a
        add a,a
        jr z,rp_none_go             ; (q 0: no sand, no edges)
        ld h,a                      ; h: q
        ld a,l
        sub LEFT
        add a,e
        ld l,a                      ; l: a1
        ld a,e
        sub b                       ; d, the short way
        jp m,rp_none_n
        ld iyl,a                    ; (iyl: m; rp_line's after)
        ld a,l
        sub iyl                     ; (from a0 = a1 - m)
        jr rp_none_lr
rp_none_n:
        neg
        ld iyl,a
        ld a,l                      ; (from a1)
rp_none_lr:
        ld l,a
        cp SCR_PX                   ; (rp_form's: off if from 128 up, not
        ret c                       ; past 256)
        add a,iyl
        jr nc,$+3
        ret nz
        ld a,l                      ; (the right's: r on, - q)
        sub h
        cp SCR_PX
        ret c
        add a,iyl
        jr nc,$+3
        ret nz
rp_none_go:                         ; (nothing to draw)
        pop hl                      ; (rp_paint's)
        pop de
        pop bc
        jp road_rl_next

; road_load's (road.asm, a = road_fork): no marks lists yet; the cost of a
; line in full
rp_load:
        or a
        ld a,RP_WHOLE
        jr z,$+4
        ld a,RP_WHOLE_FORK
        ld (rp_wcmp+1),a
        ld hl,rp_lists
        ld b,2*LINES
rp_load_0:
        ld (hl),0
        inc l
        djnz rp_load_0
        ret

; road_keys' (horizon.asm, each frame): the sand's byte for rp_form and
; rp_marks
rp_frame:
        ld a,(road_pen_f+SAND)
        ld (rp_bs),a
        ld (rp_bsk+1),a
        ld (rp_mk_s1+1),a
        ld (rp_mk_s2+1),a
        ld (rp_mk_s3+1),a
        ld (rp_mk_s4+1),a
        ret

rp_lists:       ds 2*LINES      ; per line: -> its marks list (0: none yet)
        assert (rp_lists&#FF)+2*LINES <= 256
