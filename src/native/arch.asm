; The arches: stages 2a and C (v_stage 1, 12; the attract demo's 1) have
; arches over the road on their straights, course objects of type $1E
; (ro_arch_step: sizes 9 far .. 1 near by the distance gone), shown, sizes
; 9-2, while v_arches_on is on.  Drawn as CROSS COUNTRY's own
; (tools/native/arches.py: per size its rows from line
; pair 10 in groups of a part, a row its front face, its inner side and the
; opening, mirrored; per stage its parts' tones, one byte a row of 4 line
; pairs), drawn far first after the road and the horizon (sprites.asm
; start_draw's arch_go, C5 paged; the sprites over them), moved with the
; road as the gate is (centred on the road's centre at its feet: rs_scroll
; there, halved), cut at the window's edges.
; A screen keeps what it shows of them (arch_rec_a, arch_rec_b: the sizes,
; each one's shift).  The same again: a row neither the road nor the horizon
; touched since, nor old bytes to draw the road again over in its span
; (spr_need 0; or #23, spr_erase's and arch_xr's, and spr_lo..spr_hi off c
; - O'..c + O'), nor on the car's lines over its window (car_frame may draw
; the road there), is left as it is.  Else (another shift, or gone) the old
; one's halves' bytes on a line, first to last, are an old sprite's to the
; renderer (arch_prep, before the road: spr_lo, spr_hi, spr_need, as
; spr_erase merges them; arch_xr): the road's painter draws its form there
; if the line moves, else the road or the horizon goes there again
; (spr_road) before an arch's row is drawn on the line, or in the sprites'
; pass.  A row drawn: first those bytes the road again (sprites.asm
; arch_erase; then spr_whole: the sprites' pass draws no road over it),
; then its halves, each two pieces of a tone (its face, its inner side:
; arch_dput, 4 scanlines a byte, the tone's byte by the line pair & 3); its
; sprites again over it (spr_need 1).  On the car's lines: the road in the
; car's window first, the car's rows alone over it (car_touch 2 and 1).  A
; size's rows down to the first more than a byte off the window (Ib > |c -
; 32| + 32: the rest off too, arches.py's).  A size on the window whole is
; worked out straight (arch_drf, arch_xrf), else cut at its edges
; (arch_drs, arch_xrs).  objects.asm arch_tiles keeps arch_on
; (sizes 2-9: bits 0-7) and arch_pp (the stage's parts) at each step.  Here
; for room, in C5 (banks.py): the code before car_prep (a row's drawing
; after ARCH_R5's data, an old row's after ARCH_T5's), its variables after
; the HUD's code (ARCH_V4, ARCH_V5); the tones, more sizes, their table and
; their feet after the car's big frames (gfx.py GFX_C5_END), the parts
; after the texts (texts.py IMAGES).

ARCH_C5         equ #7BC0
ARCH_PHYS       equ #B800           ; (in the image: gaps of screen A's)
ARCH_T5         equ #6955
ARCH_PHYS2      equ #BB00
ARCH_R5         equ #6F20
ARCH_PHYS3      equ #BD00
ARCH_V4         equ #57F4           ; (hud_c5_end on: the bank's zeros)
ARCH_V5         equ #5BE2           ; (hud_c5b_end on: likewise)

arch_rec_a      equ ARCH_V5         ; (9) per screen (A, B) what it shows: the
arch_rec_b      equ ARCH_V5+9       ; (9) sizes (arch_on's), their shifts (9
arch_new        equ ARCH_V5+18      ; (9) first); this picture's
arch_rec        equ ARCH_V4         ; (2) the hidden screen's
arch_y          equ ARCH_V4+2       ; the row's line pair
arch_o          equ ARCH_V4+3       ; the group's half span (a band's 1 more)
arch_pt         equ ARCH_V4+4       ; (2) its part's band and tones
arch_sm         equ ARCH_V4+6       ; the sizes the same as the screen shows
arch_c          equ ARCH_V4+7       ; the size's centre (+ 64)
        assert hud_c5_end <= ARCH_V4 && ARCH_V4+8 <= HUD_GLYPHS
        assert rs_scroll>>8 == (rs_scroll+LINES-1)>>8   ; (arch_feet's)
        assert hud_c5b_end <= ARCH_V5 && ARCH_V5+27 <= #5C00 && (ARCH_V5>>8) == (ARCH_V5+17)>>8

        org ARCH_C5,ARCH_PHYS
arch_c5_start:

; frame_draw's (C5 paged, before the road; ix -> the hidden screen, kept;
; road_lines its): the sizes on now, their shifts (arch_new); those shown
; and not the same now (another shift, or off): their bytes on each line an
; old sprite's (spr_lo, spr_hi, spr_need); then car_prep
arch_prep:
        ld hl,arch_rec_a            ; the hidden screen's
        ld a,(road_lines)           ; (lines_a, lines_b: one page)
        cp lines_a&#FF
        jr z,arch_prep_rec
        ld l,arch_rec_b&#FF
arch_prep_rec:
        ld (arch_rec),hl
        ld a,(arch_on)
        ld de,arch_new
        ld (de),a
        ld c,a
        or (hl)
        jp z,car_prep               ; (none, none shown)
        push ix
        push hl
        ld hl,arch_feet
        ld b,8
arch_prep_sh:                       ; per size (9 first) its shift, 0 if off
        inc de
        xor a
        sla c
        jr nc,arch_prep_sh0
        push hl
        ld l,(hl)                   ; (rs_scroll at its feet's line pair)
        ld h,rs_scroll>>8
        ld a,(hl)
        sra a                       ; (a byte: 2 pixels)
        pop hl
arch_prep_sh0:
        ld (de),a
        inc hl
        djnz arch_prep_sh
        pop hl                      ; the same: on in both, the same shift
        ld de,arch_new
        ld a,(de)
        and (hl)
        ld b,a
        push hl
arch_prep_cmp:
        inc de
        inc hl
        ld a,(de)
        sub (hl)
        sub 1                       ; (c: the same)
        rl c
        ld a,e
        cp (arch_new+8)&#FF
        jr nz,arch_prep_cmp
        ld a,c
        and b
        pop hl
        push af
        cpl
        and (hl)
        ld c,a                      ; (those shown, not the same)
        push hl
        ld hl,arch_xrf              ; (the mode: their bytes the road again)
        ld (arch_mf),hl
        ld hl,arch_xrs
        ld (arch_ms),hl
        pop hl
        call arch_all
        pop af
        ld (arch_sm),a
        pop ix
        jp car_prep

; start_draw's (arch_go: C5 paged, after the road and the horizon): the
; sizes on now, the same ones' rows untouched since left as they are; the
; hidden screen's record theirs
arch_draw:
        ld hl,arch_new
        ld de,(arch_rec)
        ld bc,9
        ldir
        ld hl,arch_drf              ; (the mode: drawn)
        ld (arch_mf),hl
        ld hl,arch_drs
        ld (arch_ms),hl
        ld hl,arch_new
        ld c,(hl)
                                    ; (arch_all)
; the sizes c of a record (hl: its sizes, then their shifts, 9 first), each
; row on the window by the mode's (arch_mf: a size on the window whole,
; arch_ms: cut at its edges; arch_sm: those the same)
arch_all:
        ld de,arch_sizes
arch_all_size:
        inc hl
        ld a,(arch_sm)
        add a,a
        ld (arch_sm),a
        sbc a,a
        ld (arch_same),a
        sla c
        jr nc,arch_all_next
        push bc
        push de
        push hl
        ld a,(de)
        ld iyl,a
        inc de
        ld a,(de)
        ld iyh,a
        ld a,(hl)                   ; its shift
        call arch_one
        pop hl
        pop de
        pop bc
arch_all_next:
        inc de
        inc de
        inc c
        dec c
        jr nz,arch_all_size
        ret

; a size's (iy -> its record: its first row, its half span, its groups;
; a: its shift) rows on the window (Ib < |c - 32| + 32), each by the mode's
; (a row's halves: from c - O' its face O' - I bytes, its inner side I -
; Ib; from c + Ib the same mirrored), c its centre (32 + the shift)
arch_one:
        add a,32+64
        ld (arch_c),a               ; (c + 64)
        sub 64+32
        jp p,arch_one_l
        neg
arch_one_l:
        ld b,a                      ; |c - 32|
        add a,32
        ld (arch_lim),a
        ld a,(iy+1)                 ; on the window whole (c - HS - 1 >= 0,
        inc a                       ; c + HS + 1 <= 64)?
        add a,b
arch_mf equ $+1
        ld hl,0                     ; (the mode's: whole)
        cp 33
        jr c,arch_one_m
arch_ms equ $+1
        ld hl,0                     ; (cut)
arch_one_m:
        ld (arch_rcall+1),hl
        ld a,(iy+0)
        ld (arch_y),a
        ld a,(iy+1)
        ld (arch_hs),a
        ld bc,2
        add iy,bc
arch_grp:                           ; a group: part * 32 + its rows (#FF: the
        ld a,(iy+0)                 ; end); parts 0-1 no opening, 2-4 their
        inc iy                      ; I, Ib, 5 (an arch's) its first row's
        cp #FF                      ; then a byte a row its steps
        ret z
        ld c,a
        and #1F
        ld b,a
        ld a,c
        and #E0
        rrca
        rrca
        rrca
        ld e,a
        rrca
        rrca
        add a,e                     ; (5 bytes a part: its band, its tones)
        ld hl,(arch_pp)             ; (the stage's parts)
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        ld (arch_pt),hl
        ld a,(hl)
arch_hs equ $+1
        add a,0                     ; O': its half span (a band's 1 more)
        ld (arch_o),a
        ld hl,0                     ; (h: I, l: Ib)
        ld a,c
        cp 2*32
        jr c,arch_rows
        ld h,(iy+0)
        ld l,(iy+1)
        inc iy
        inc iy
arch_rows:                          ; b rows to go (c: the group's head;
        ld a,l                      ; h: I, l: Ib)
arch_lim equ $+1
        cp 0
        jr nc,arch_rows_off
arch_rcall:
        call arch_drf               ; (arch_one's: the mode's)
arch_rows_y:
        ld a,(arch_y)
        inc a
        ld (arch_y),a
        dec b
        jr z,arch_grp
        ld a,c
        cp 5*32
        jr c,arch_rows              ; (the same)
        ld a,(iy+0)                 ; (an arch's next row: its steps)
        inc iy
        ld e,a
        rrca
        rrca
        rrca
        rrca
        and #0F
        add a,h
        ld h,a
        ld a,e
        and #0F
        add a,l
        ld l,a
        jr arch_rows
arch_rows_off:                      ; (off the window: Ib = the limit, the
        jr z,arch_rows_y            ; next may be on; more, the rest off too:
        ret                         ; arches.py's, Ib drops 1 at most)

; a byte + 64 on the window (0-64); arch_clm's: after a sub, its carry the
; byte less than -64
arch_clm:
        jr nc,arch_cl
        xor a
arch_cl:
        cp 64
        jr nc,arch_cl0
        ld a,64
arch_cl0:
        cp 129
        jr c,arch_cl1
        ld a,128
arch_cl1:
        sub 64
        ret

; an old size's row (h: I, l: Ib; bc, hl, iy kept): its halves' bytes, from
; the first on the window to the last, an old sprite's (arch_xr); whole
; (arch_xrf, after ARCH_T5's data: c - O' to c + O') or cut (arch_xrs)
arch_xrs:
        push bc
        ld a,(arch_c)
        ld b,a
        ld a,(arch_o)
        ld c,a
        ld a,b
        sub c
        call arch_clm               ; (the left: e to d)
        ld e,a
        ld a,b
        sub l
        call arch_clm
        ld d,a
        ld a,b
        add a,c
        call arch_cl                ; (the right: b to c)
        ld c,a
        ld a,b
        add a,l
        call arch_cl
        ld b,a
        ld a,e
        cp d
        jr c,arch_xrs_l             ; (the left on: from its first)
        ld e,b
arch_xrs_l:
        ld a,b
        cp c
        jr nc,arch_xrs_r            ; (the right off: to the left's end)
        ld d,c
arch_xrs_r:
        ld (arch_xlo),de
        pop bc
        jp arch_xr

; a new size's row (arch_y; h: I, l: Ib; bc, hl, iy kept), drawn unless its
; size is the same as the screen shows and nothing touched it since: its
; halves' first bytes and pieces' bytes, whole (arch_drf) or cut (arch_drs)
arch_drf:
        call arch_dpro
        ret z
        ld a,(arch_c)
        sub 64
        ld e,a                      ; (c)
        ld a,(arch_o)
        ld d,a
        sub h
        ld (arch_l1),a              ; its faces' bytes
        ld (arch_r2),a
        ld a,h
        sub l
        ld (arch_l2),a              ; its inner sides'
        ld (arch_r1),a
        ld a,e
        sub d
        ld (arch_x0),a              ; the left's first: c - O'
        ld a,e
        add a,l
        ld (arch_y0),a              ; the right's: c + Ib
        jp arch_dput
arch_drs:
        call arch_dpro
        ret z
        push bc
        ld a,(arch_c)
        ld b,a
        ld a,(arch_o)
        ld c,a
        ld a,b
        sub c
        call arch_clm
        ld (arch_x0),a
        ld d,a
        ld a,b
        sub h
        call arch_clm
        ld e,a
        sub d
        ld (arch_l1),a
        ld ixl,a
        ld a,b
        sub l
        call arch_clm
        sub e
        ld (arch_l2),a
        or ixl
        ld ixl,a
        ld a,b
        add a,l
        call arch_cl
        ld (arch_y0),a
        ld d,a
        ld a,b
        add a,h
        call arch_cl
        ld e,a
        sub d
        ld (arch_r1),a
        or ixl
        ld ixl,a
        ld a,b
        add a,c
        call arch_cl
        sub e
        ld (arch_r2),a
        or ixl
        pop bc
        ret z                       ; (none on the window)
        jp arch_dput

; nz: the row drawn: its size not the same as the screen shows; or on the
; car's lines its span (c - O' to c + O') over the car's window (car_frame
; draws the road there again where the car or a sprite in it changed and
; the road didn't, but after arch_dput: car_touch 2); or its line touched
; since: by the road or the horizon (spr_need 1), or old bytes to draw the
; road again over in its span (spr_need #23: spr_erase's, arch_xr's)
arch_dpro:
arch_same equ $+1
        ld a,0
        cpl
        or a
        ret nz
        ld a,(arch_y)
        cp CAR_P0
        jr c,arch_dpro_need
        push hl
        ld hl,((CAR_BYTE+CAR_W+64)<<8)|(CAR_BYTE+64)
        call arch_dpro_ov
        pop hl
        ret nz
        ld a,(arch_y)
arch_dpro_need:
        ld e,a
        ld d,spr_need>>8
        ld a,(de)
        or a
        ret z
        cp d
        ret nz
        push hl
        inc d
        ld a,(de)
        add a,64
        ld l,a                      ; (spr_lo + 64)
        inc d
        ld a,(de)
        add a,64
        ld h,a                      ; (spr_hi + 64)
        call arch_dpro_ov
        pop hl
        ret
arch_dpro_ov:                       ; nz: c - O' to c + O' (+ 64) meets l to
        ld a,(arch_o)               ; h - 1 (+ 64)
        ld e,a
        ld a,(arch_c)
        add a,e
        sub l
        jr c,arch_dpro_no           ; (its end not past l)
        jr z,arch_dpro_no
        ld a,(arch_c)
        sub e
        jr c,arch_dpro_yes          ; (its first left of the window)
        cp h
        jr c,arch_dpro_yes          ; (its first before h)
arch_dpro_no:
        xor a
        ret
arch_dpro_yes:
        ld a,h                      ; (not 0)
        or a
        ret

; bytes e to d - 1 (if any) of line arch_y the road again (sprites.asm
; arch_erase: C4 for spr_road, then C5 again)
arch_road:
        ld a,e
        cp d
        ret nc
        ld a,(arch_y)
        ld c,a
        jp arch_erase

        include "arch_data.asm"     ; (build/native: tools/native/arches.py;
                                    ; this block's end arch_c5_end, then
                                    ; ARCH_T5's, ARCH_R5's: arch_r5_end)

; (the code's second block, after ARCH_R5's data) a row drawn
        org arch_r5_end,ARCH_PHYS3+arch_r5_end-ARCH_R5
arch_dput:
        push bc
        push hl
        push iy
        ld a,(arch_y)
        ld l,a
        ld h,spr_need>>8
        ld (hl),1                   ; its sprites again over it
        set 6,l                     ; (spr_whole)
        ld a,(hl)
        ld (hl),1                   ; (no leftovers after: here)
        or a
        jr nz,arch_dp_car
        res 6,l
        inc h                       ; (spr_lo)
        ld e,(hl)
        inc h                       ; (spr_hi)
        ld d,(hl)
        call arch_road              ; the old bytes on it the road again
arch_dp_car:
        ld a,(arch_y)               ; on the car's lines: the road in its
        sub CAR_P0                  ; window first, its rows alone over it
        jr c,arch_dp_put
        add a,car_touch&#FF
        ld l,a
        ld h,car_touch>>8
        bit 1,(hl)
        jr nz,arch_dp_c3
        push hl
        ld de,((CAR_BYTE+CAR_W)<<8)|CAR_BYTE    ; (its bytes e to d - 1)
        call arch_road
        pop hl
arch_dp_c3:
        ld a,(hl)
        or 3
        ld (hl),a
arch_dp_put:
        ld a,(arch_y)               ; the line (no line crosses a page)
        ld c,a
        ld a,(road_lines)
        add a,c
        add a,c
        ld l,a
        ld h,lines_a>>8
        ld a,(hl)
        ld (arch_lb1),a
        ld (arch_lb2),a
        inc l
        ld d,(hl)
        ld a,c
        and 3
        ld c,a                      ; c: the tones' row
        ld ix,(arch_pt)
        ld h,arch_tones>>8
arch_x0 equ $+1
        ld a,0                      ; the left: its face, its inner side
arch_lb1 equ $+1
        add a,0
        ld e,a
        ld a,(ix+1)
arch_l1 equ $+1
        ld b,0
        call arch_tb
        ld a,(ix+2)
arch_l2 equ $+1
        ld b,0
        call arch_tb
arch_y0 equ $+1
        ld a,0                      ; the right: its inner side, its face
arch_lb2 equ $+1
        add a,0
        ld e,a
        ld a,(ix+3)
arch_r1 equ $+1
        ld b,0
        call arch_tb
        ld a,(ix+4)
arch_r2 equ $+1
        ld b,0
        call arch_tb
        pop iy
        pop hl
        pop bc
        ret

arch_tb:                            ; b bytes (0: none) of tone a (its low
        add a,c                     ; byte; + the row)
        ld l,a
        ld a,(hl)
        inc b
        dec b
        ret z
arch_fill:                          ; b bytes of a at de, on the line's four
        ld (de),a                   ; scanlines
        set 3,d
        ld (de),a
        set 4,d
        ld (de),a
        res 3,d
        ld (de),a
        res 4,d
        inc e
        djnz arch_fill
        ret

arch_r5_code_end:
        assert arch_r5_code_end <= ARCH_R5+R5_ROOM

; (the code's third block, after ARCH_T5's data) an old arch's row: its
; halves' bytes arch_xlo to arch_xhi - 1 (arch_xrf: c - O' to c + O';
; arch_xrs) an old sprite's on line arch_y (spr_erase's way; bc, hl, iy
; kept)
        org arch_t5_end,ARCH_PHYS2+arch_t5_end-ARCH_T5
arch_xrf:
        ld a,(arch_o)
        ld e,a
        ld a,(arch_c)
        sub 64
        ld d,a
        sub e
        ld (arch_xlo),a
        ld a,d
        add a,e
        ld (arch_xhi),a
arch_xr:
arch_xlo equ $+1
        ld de,0                     ; (e: the first, d: the end)
        ld a,e
        cp d
        ret nc
        push hl
        ld a,(arch_y)
        ld l,a
        ld h,spr_need>>8
        ld (hl),h                   ; (to do: not 0)
        inc h                       ; (spr_lo)
        ld a,e
        cp (hl)
        jr nc,$+3
        ld (hl),a
        inc h                       ; (spr_hi)
        ld a,d
        cp (hl)
        jr c,$+3
        ld (hl),a
        pop hl
        ret
arch_xhi        equ arch_xlo+1
arch_t5_code_end:
        assert arch_t5_code_end <= ARCH_T5+T5_ROOM
