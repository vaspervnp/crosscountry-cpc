; The horizon: the stage's backdrop on the sky's lines, CROSS COUNTRY's
; (tools/native/skyline.py), placed and scrolled as the logic does: it keeps a
; stage's panorama (bank 4: rows of 128 cells, v_panorama) and cv_bg_scroll copies 32
; cells of each row into the name table every race loop, from the cell its
; scroll is at ($C1B1-$C1B2: 0-1023 pixels), the rows from nametable row
; v_panorama_top's + v_horizon_row (the hills move it), its fine scroll ~v_bg_scroll;
; with the vertical scroll 32 a logic line y shows nametable line y + 32.
;
; Here, per stage (tools/native/horizon.py, on the disc with the sprite
; graphics: disc_job_x.asm hz_stage) in screen A's tails (&x640-&x77F of each
; 2K block: free while the race shows, the static screens' otherwise):
;   T0-T3   per screen its lines' keys (A: T0 low, T1 high; B: T2, T3), the
;           render state's (course_out) and the stage's values (HZ_*), then
;           its bottom 8 rows of the panorama (T k: rows 2k at &x680, 2k+1
;           at &x700), a byte a cell: its image's address (bit 0: the page
;           after)
;   T4-T7   the images' lines 0-3 (4 bytes each, the race's pens), 80 at
;           most, from &x640; the first: sky
; Each frame (road_frame's end, C4 paged) a sky line whose key (its row,
; the scroll) differs from what its screen shows is drawn again (in 2-pixel
; steps; under the HUD only between its cells), its sprites then; the
; sprites' leftovers on such a line are drawn over with it too (hz_span).
; A byte the screen has already is left (the line's four scanlines are the
; same there).  A line all sky the whole way round (horizon.py SKYL), or
; whose row's cells in view are all sky, keys plain (hz_own: #C0 | its
; row's key, #A0 | it with the first cell in view), looked at only when
; its key differs: kept while that holds, so drawn again only when the
; sky ends in view; sky already, its key only.  The code is in C4 (from
; HZ_AT; split.py, banks.py).

HZ_T            equ #8640           ; T0 (T k: + k * #800)
        assert (((HZ_T+#800)>>8)&#10) == 0 && (HZ_T&#FF)+LINES <= #100
                                    ; (gfx.asm gfx_hz_nokey: T3's keys T1's | #1000)
HZ_B1           equ HZ_T+50         ; v_bg_scroll, v_bg_scroll_hi (course_out)
HZ_246          equ HZ_T+52         ; v_horizon_row
HZ_192          equ HZ_T+53         ; v_shape_rows
HZ_TOP0         equ HZ_T+54         ; the stage's: its first row's nametable
HZ_NTOT         equ HZ_T+55         ;   row (v_horizon_row 0), its rows (v_panorama_rows; 3a's,
HZ_ROFF         equ HZ_T+56         ;   4a's, 4d's more: horizon.py TALLER),
                                    ;   the rows above the 8 kept
HZ_MAGIC        equ HZ_T+57         ; (2 bytes: the tails hold a stage's)
HZ_MAGIC_V      equ #C35A
START_IX        equ HZ_T+#800+50    ; (start.asm's: the hidden screen)
HZ_OFF          equ HZ_T+#800+52    ; (start.asm's: #FF in the countdown, none)
HZ_IMG          equ #A6             ; T4's page (T4 + r * #800: row 2r's)
HZ_ZERO         equ #5B80           ; in C4: a row of sky cells (HZ_ZERO_M) ..
HZ_ZERO_M       equ #7C             ; .. whose image is at &5B7C (zeros)
HZ_PLAIN        equ #80             ; a key's high byte: sky
SKYL            equ 59              ; T0's: per 2 kept rows their lines all sky
                                    ; (horizon.py SKYL: bit r, + 4 the second)
KEY_HZ          equ #FE             ; road_ln_kmask: drawn by the horizon
HZ_AT           equ #77DE           ; (in C4: tools/native/banks.py)
HZ_PHYS         equ #9800           ; (in the image: gaps of screen A's: this,
HZ_PHYS2        equ #8000           ; and the first for road_form4.asm: split.py)

        org HZ_AT,HZ_PHYS2
hz_start:
        include "road_form4.asm"    ; (road_form.asm's, here for room)
hz_rest:
        org hz_rest,HZ_PHYS

; road_frame's end (C4 paged): the sky's lines up to date (a row's key in
; de, worked out once a row; a line's checked against it in a short loop)
hz_frame:
        call hz_params
        ld hl,(road_lines)          ; the hidden screen's keys
        ld de,lines_a
        or a
        sbc hl,de
        ld b,HZ_T>>8
        jr z,hz_frame_a
        ld b,(HZ_T>>8)+#10
hz_frame_a:
        ld a,(road_sky_i)
        or a
        jp z,start_draw
        add a,road_ln_kmask&#FF
        ld (hz_fr_end+1),a          ; (the first road line's kmask)
        ld c,HZ_T&#FF               ; bc -> line 0's key (low; high + #800)
        ld hl,road_ln_kmask         ; hl -> its kmask
        ld a,(hz_su_k+1)            ; line 0's nametable row (15) - (top +
        cpl                         ; roff) - 1
        add a,15
        ld (hz_fr_a+1),a
        ld iyl,2                    ; (its row's lines: 2, then 4 each)
hz_fr_row:                          ; the row's key: de (iyh: its lines'
hz_fr_a:                            ; plain keys not looked at, hz_own)
        ld a,0
        inc a
        ld (hz_fr_a+1),a
hz_fr_n:
        cp 0                        ; (n - roff: shown and kept? a row above
        jr nc,hz_fr_plain           ; top is past it too)
        add a,a
hz_fr_khi:
        add a,0                     ; (S >> 9, + roff * 2)
        ld d,a
hz_fr_klo:
        ld e,0                      ; (S / 2's low byte)
        ld iyh,0
        jr hz_fr_line
hz_fr_plain:
        ld de,HZ_PLAIN*256
        ld iyh,1                    ; (none of its lines its own)
hz_fr_line:
        ld a,(hl)                   ; drawn by the horizon: as its key?
        cp KEY_HZ
        jr nz,hz_fr_sky
        set 3,b
        ld a,(bc)
        res 3,b
        cp d
        jr nz,hz_fr_hdiff
        ld a,(bc)
        cp e
        jr nz,hz_fr_diff
hz_fr_next:
        inc c
        inc l
        ld a,l
hz_fr_end:
        cp 0                        ; (the sky's end)
        jp z,start_draw             ; (then the start line's picture: start.asm)
        dec iyl
        jr nz,hz_fr_line
        ld iyl,4
        jr hz_fr_row
hz_fr_hdiff:                        ; its plain keys at the row's (hz_own):
        xor d                       ; #C0 | d all sky round, #A0 | d and the
        cp #C0                      ; first cell in view all sky in view
        jr z,hz_fr_next
        cp #A0
        jr nz,hz_fr_diff
        ld a,(bc)
hz_fr_vc:
        cp 0                        ; (hz_params: the first cell in view)
        jr z,hz_fr_next
        jr hz_fr_diff
hz_fr_sky:
        cp KEY_SKY
        jr nz,hz_fr_next            ; (the road's)
        ld a,d                      ; sky: as plain
        cp HZ_PLAIN
        jr z,hz_fr_next
hz_fr_diff:                         ; another key than the row's (or the
        ld a,iyh                    ; road's sky): its own plain one?
        dec a                       ; (iyh 1: none of the row's lines)
        jr z,hz_fr_draw
        push hl
        call hz_own
        pop hl
        jr z,hz_fr_draw             ; (no: the row's)
        push de                     ; (the row's, kept)
        or d
        ld d,a
        bit 6,a
        jr nz,hz_fr_pk              ; (all sky round: e as it is)
        ld a,(hz_fr_vc+1)
        ld e,a
hz_fr_pk:
        ld a,(hl)                   ; sky already (the road's, or a plain
        cp KEY_HZ                   ; key: #80-#DF)?
        jr nz,hz_fr_pkey
        set 3,b
        ld a,(bc)
        res 3,b
        cp #E0
        jr nc,hz_fr_pdraw
        cp #80
        jr c,hz_fr_pdraw
hz_fr_pkey:                         ; its key only (its pixels the same)
        ld (hl),KEY_HZ
        ld a,e
        ld (bc),a
        set 3,b
        ld a,d
        ld (bc),a
        res 3,b
        pop de
        jr hz_fr_next
hz_fr_pdraw:
        ld (hl),KEY_HZ
        push hl
        push bc
        ld h,b
        ld l,c
        ld (hl),e
        set 3,h
        ld (hl),d
        res 6,c
        call hz_fr_one
        pop bc
        pop hl
        pop de
        jr hz_fr_next
hz_fr_draw:
        ld (hl),KEY_HZ
        push hl
        push bc
        push de
        ld h,b
        ld l,c
        ld (hl),e
        set 3,h
        ld (hl),d
        res 6,c                     ; (the line: c - HZ_T's low byte)
        assert (HZ_T&#FF) == #40 && LINES <= #40
        call hz_fr_one
        pop de
        pop bc
        pop hl
        jp hz_fr_next

; hz_frame's: line c (bc -> its key) of the row p (hz_fr_a's, one of the 8
; kept), keyed otherwise: its own plain key? -> a and nz: #C0 the line all
; sky the whole way round (horizon.py SKYL), #A0 the row's cells in view
; all sky (17 from the first, so at any of its 4 fine steps; the HUD's
; gaps' only, bytes 20-47: 8 from the first + 5, if all of its lines are
; under it; hud_gone's KEY_STALE when the HUD goes); else z.  iyh: the
; row's looked at (0 not yet, 1 none of its lines may (SKYL's last byte;
; or its cells in view not all sky and none of its lines all sky round), 4
; its cells in view not yet, 2 not all sky, #A0 all sky); bc, de, iyl kept,
; hl not (C4 paged)
hz_own:
        ld a,iyh
        or a
        jr nz,hz_pl_row
        ld a,(hz_fr_a+1)            ; (p)
        add a,hz_rm_bits&#FF
        ld l,a
        ld h,hz_rm_bits>>8
        ld a,(HZ_T+SKYL+4)
        and (hl)
        ld iyh,1
        ret z
        ld a,(hz_fr_a+1)            ; its lines all sky round: SKYL's p / 2,
        ld h,a                      ; the high nibble if p odd
        srl a
        add a,(HZ_T&#FF)+SKYL
        ld l,a
        ld a,h
        ld h,HZ_T>>8
        rra
        ld a,(hl)
        jr nc,hz_pl_lo
        rrca
        rrca
        rrca
        rrca
hz_pl_lo:
        and #0F
        ld (hz_pl_sk+1),a
        ld iyh,4
hz_pl_row:
hz_pl_sk:
        ld a,0                      ; (the row's lines all sky round)
        or a
        jr z,hz_pl_view
        ld h,a
        ld a,c                      ; (its line of the row: (c + 2) & 3)
        add a,2
        and 3
        add a,hz_rm_bits&#FF
        ld l,a
        ld a,h
        ld h,hz_rm_bits>>8
        and (hl)
        ld a,#C0
        ret nz
hz_pl_view:
        ld a,iyh
        cp 4
        jp nz,hz_pl_seen
        push bc
        push de
        ld a,(hz_fr_a+1)
        ld e,a                      ; (p)
        ld a,(rs_hud)
        or a
        jr z,hz_pl_full
        ld a,iyl                    ; (its last line under the HUD?)
        add a,c
        cp (HZ_T&#FF)+HUD_PAIRS+1
        jr nc,hz_pl_full
hz_rm_vc5:
        ld a,0                      ; (hz_params: the first cell in view + 5)
        ld b,8
        jr hz_pl_go
hz_pl_full:
hz_rm_vc:
        ld a,0                      ; (hz_params: the first cell in view)
        ld b,17
hz_pl_go:
        ld l,a
        ld a,e                      ; its cells: T (p / 2) + #80 if p even,
        add a,a                     ; + #100 if odd (as hz_setup)
        add a,a
        add a,HZ_T>>8
        ld h,a
        ld d,#FD                    ; (set 7,l)
        bit 0,e
        jr z,hz_pl_even
        dec h
        dec h
        dec h
        ld d,#BD                    ; (res 7,l)
hz_pl_even:
        ld a,l
        add a,b
        cp #81
        jr nc,hz_pl_wrap            ; (around the row's end: hz_rm_cell)
        bit 0,e
        jr nz,hz_pl_odd
        set 7,l
hz_pl_odd:
        ld a,#40                    ; (the sky's: image 0)
        bit 3,b
        jr nz,hz_pl_c8
        cp (hl)
        jr nz,hz_pl_some
        inc l
        cp (hl)
        jr nz,hz_pl_some
        inc l
        cp (hl)
        jr nz,hz_pl_some
        inc l
        cp (hl)
        jr nz,hz_pl_some
        inc l
        cp (hl)
        jr nz,hz_pl_some
        inc l
        cp (hl)
        jr nz,hz_pl_some
        inc l
        cp (hl)
        jr nz,hz_pl_some
        inc l
        cp (hl)
        jr nz,hz_pl_some
        inc l
        cp (hl)
        jr nz,hz_pl_some
        inc l
hz_pl_c8:
        cp (hl)
        jr nz,hz_pl_some
        inc l
        cp (hl)
        jr nz,hz_pl_some
        inc l
        cp (hl)
        jr nz,hz_pl_some
        inc l
        cp (hl)
        jr nz,hz_pl_some
        inc l
        cp (hl)
        jr nz,hz_pl_some
        inc l
        cp (hl)
        jr nz,hz_pl_some
        inc l
        cp (hl)
        jr nz,hz_pl_some
        inc l
        cp (hl)
        jr nz,hz_pl_some
        inc l
        ld a,#A0
        jr hz_pl_out
hz_pl_wrap:
        ld a,d
        ld (hz_rm_wrap+1),a
        ld (hz_rm_wrap0+1),a
hz_rm_wrap0:
        set 7,l
hz_rm_cell:
        ld a,(hl)
        cp #40
        jr nz,hz_pl_some
        inc l
hz_rm_wrap:
        set 7,l                     ; (the row's 128 cells around: or res)
        djnz hz_rm_cell
        ld a,#A0
        jr hz_pl_out
hz_pl_some:
        ld a,(hz_pl_sk+1)           ; not all sky: 2, or 1 if none of its
        cp 1                        ; lines all sky round (its next lines
        ld a,2                      ; the row's key at once)
        sbc a,0
hz_pl_out:
        ld iyh,a
        pop de
        pop bc
hz_pl_seen:
        ld a,iyh                    ; (#A0: nz; else the row's key, z)
        cp #A0
        jr z,hz_pl_sky
        xor a
        ret
hz_pl_sky:
        or a
        ret
hz_rm_bits:
        db 1,2,4,8,16,32,64,128
        assert (hz_rm_bits&#FF) < #F8
        assert 17*4+1 < 128         ; (hz_pl_some from the first)

hz_fr_one:                          ; line c drawn again
        call hz_setup
        ld l,c                      ; its sprites again (all of the line
        ld h,spr_need>>8            ; drawn)
        ld (hl),1
        ld a,l
        add a,SPR_WHOLE_AT
        ld l,a
        ld (hl),1
        ld a,(rs_hud)               ; under the HUD: between its cells
        or a
        jr z,hz_frame_full
        ld a,c
        cp HUD_PAIRS
        jr nc,hz_frame_full
        cp 4
        ld de,32*256+20
        jr c,hz_bytes
        ld de,36*256+32
        push bc
        call hz_bytes
        pop bc
        ld de,48*256+44
        jr hz_bytes
hz_frame_full:
        ld de,SCR_W*256
        ; fall through

; line c's bytes e to d - 1 (C4 paged)
hz_bytes:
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
        jr hz_line

; spr_road's (C4 paged): line c's bytes e to d - 1, hl -> e's
hz_span:
        push hl
        push de
        call hz_setup
        pop de
        pop hl
        ; fall through

; the line set up (hz_setup): its bytes e to d - 1 at hl
hz_line:
        ld a,d
        sub e
        ret z
        ld b,a                      ; bytes to go
        ld a,(hz_fr_klo+1)          ; its byte of the panorama's line:
        add a,e                     ; S / 2 + e
        ld c,a
        ld a,(hz_fr_khi+1)          ; (its bit 0: S >> 9)
        adc a,0
        rra
        ld a,c
        rra
        rrca
        and #7F                     ; its cell
hz_lrow:
        ld de,0                     ; (hz_setup's: the row's cell 0)
        or e
        ld e,a                      ; de -> it
        ld a,c
        and 3                       ; its byte in the cell
        jr z,hz_line_whole
        ld c,a                      ; the first cell's last bytes (or up to
        neg                         ; the end)
        add a,4
        cp b
        jr c,hz_line_f
        ld a,b
hz_line_f:
        ld ixh,a
        neg
        add a,b
        ld ixl,a
        call hz_lcell
        call hz_lbytes
        ld a,ixl
        or a
        ret z
        ld b,a
hz_line_whole:                      ; the whole cells (hz_cells), then the
        ld a,b                      ; last's first bytes
        and 3
        ld ixh,a                    ; (hz_cells keeps ixh)
        xor b
        rrca
        rrca
        jr z,hz_line_last
        ld ixl,a
        call hz_cells
hz_line_last:
        ld a,ixh
        or a
        ret z
        ld c,0
        call hz_lcell
hz_lbytes:                          ; ixh bytes from bc to hl's (each if not
        ld a,(bc)                   ; there already)
        inc c
        cp (hl)
        jr z,$+14                   ; (ROAD_PUT2: 12 bytes)
        ROAD_PUT2
        inc l
        dec ixh
        jr nz,hz_lbytes
        ret

; bc -> the image (its row) of the cell at de, + c; de -> the next cell
hz_lcell:
        ld a,(de)
        inc e
hz_wrap:
        set 7,e                     ; (the row's 128 cells around: or res)
        ld b,a
        and #FE
        or c
        ld c,a
        ld a,b
        and 1
hz_page:
        add a,0                     ; (the row's images' page)
        ld b,a
        ret

; the render state's values (hz_frame's and hz_setup's immediates): the
; rows from the first of the 8 kept (n - roff, top + roff), the scroll's
; part of a key
hz_params:
        xor a
        ld (hz_fr_n+1),a            ; (none: no stage in the tails, or the
        ld (hz_su_n+1),a            ; countdown's picture: start.asm)
        ld c,a                      ; (roff * 2: none)
        ld a,(HZ_OFF)
        or a
        jr nz,hz_params_s
        ld hl,(HZ_MAGIC)
        ld de,HZ_MAGIC_V
        sbc hl,de
        jr nz,hz_params_s
        ld a,(HZ_NTOT)              ; the rows cv_bg_scroll copies: v_panorama_rows -
        ld b,a                      ; (v_horizon_row - (12 - v_shape_rows)), v_panorama_rows at most
        add a,12
        ld hl,HZ_246
        sub (hl)
        inc hl
        sub (hl)
        jp m,hz_params_s
        cp b
        jr c,hz_params_n
        ld a,b
hz_params_n:
        ld hl,HZ_ROFF               ; from the first of the 8 kept: n - roff
        sub (hl)                    ; (none of them: all sky)
        jr c,hz_params_s
        ld (hz_fr_n+1),a
        ld (hz_su_n+1),a
        ld a,(HZ_TOP0)              ; top + roff
        add a,(hl)
        ld hl,HZ_246
        add a,(hl)
        ld (hz_su_k+1),a
        ld a,(HZ_ROFF)              ; (a key's row * 2 then from the first
        add a,a                     ; kept too)
        ld c,a
hz_params_s:
        ld hl,(HZ_B1)               ; S, the panorama's pixel at the CPC's
        ld de,57                    ; left: (v_bg_scroll & ~7) + 64 - (~v_bg_scroll & 7),
        add hl,de                   ; in 2-pixel steps (S / 2: 0-511)
        ld a,h
        rra
        ld a,l
        rra
        ld (hz_fr_klo+1),a          ; (S / 2's low byte)
        ld e,a
        ld a,h
        rra
        and 1
        ld d,a
        add a,c
        ld (hz_fr_khi+1),a          ; (S >> 9, + roff * 2)
        ld a,e                      ; the first cell in view (hz_own): S / 8,
        and #FC                     ; 0-127 (P''s low byte), and the HUD's
        or d                        ; gaps' (bytes 20-47) from 5 on
        rrca
        rrca
        ld (hz_rm_vc+1),a
        ld (hz_fr_vc+1),a
        add a,5
        and #7F
        ld (hz_rm_vc5+1),a
        ret

; line c: its row in the panorama (hz_lrow, hz_wrap), its images' row
; (hz_page)
hz_setup:
        ld a,c                      ; its images' row: logic line 124 + 2c
        add a,2                     ; of the nametable, row (c + 2) & 3 of
        and 3                       ; the 4 kept
        add a,a
        add a,a
        add a,a
        add a,HZ_IMG
        ld (hz_page+1),a
        ld (hz_cells_page+1),a
        ld a,c                      ; its nametable row: (124 + 2c) / 8
        add a,62
        rrca
        rrca
        and #3F
hz_su_k:
        sub 0                       ; (top + roff: its row of the 8 kept)
hz_su_n:
        cp 0                        ; (n - roff: shown and kept? a row above
        jr nc,hz_setup_plain        ; top is past it too)
        ld b,a                      ; T (p / 2) + #40, + #80 if p odd
        add a,a
        add a,a
        add a,HZ_T>>8
        ld l,#80
        bit 0,b
        ld b,#FB                    ; (set 7,e)
        jr z,hz_setup_even
        sub 3
        ld l,0
        ld b,#BB                    ; (res 7,e)
hz_setup_even:
        ld h,a
        ld (hz_lrow+1),hl
        ld a,b
        ld (hz_wrap+1),a
        ld (hz_cells_wrap+1),a
        ret
hz_setup_plain:
        ld a,HZ_ZERO>>8
        ld (hz_page+1),a
        ld (hz_cells_page+1),a
        ld l,HZ_ZERO&#FF
        ld b,#FB
        jr hz_setup_even

; road.asm's (here for room, C4 paged): per road line its row's mask key
; (rs_masks' two bytes or'ed), at road_key + c, as road_frame compares it
; with road_ln_kmask
road_keys:
        ld a,(road_sky_i)
        add a,road_key&#FF
        ld e,a
        ld d,road_key>>8
        ld hl,rs_masks
road_keys_row:
        ld a,(hl)
        inc hl
        or (hl)
        inc hl
        ld (de),a
        inc e
        ld (de),a
        inc e
        ld (de),a
        inc e
        ld (de),a
        inc e
        ld a,e
        cp (road_key&#FF)+LINES
        jr c,road_keys_row
        jp rp_frame                 ; (road_paint.asm's: the sand's byte)

        include "road_paint.asm"    ; (road.asm's: a line moved by its marks)

hz_end:
        assert hz_end <= #8000
        assert HZ_PHYS+hz_end-hz_rest <= #9F80      ; (the tail at &9F80: tails.py)
        assert HZ_PHYS2+hz_rest-hz_start <= #8780   ; (the tail at &8780: tails.py)
