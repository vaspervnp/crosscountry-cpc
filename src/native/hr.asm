; The traffic at full vertical resolution.  A sprite's row is a line's
; 4 scanlines: its image (C6 SPR_IMAGE) holds a tile's rows 0, 2, 4,
; 6 (tools/sprites/convert.py), each drawn on all four (spr_row4,
; ROAD_PUT2).  The traffic's two objects' tiles ($7E-$89, $8A-$95: the
; sprite image's VRAM $2FC0-$32BF, the image's #57E0-#595F) are drawn at full resolution,
; as the player car is (car.asm): their rows 1, 3, 5, 7 in hr_odd (base 0:
; always in), at the same low byte as the image's, HR_K pages below; a
; row's even row on scanlines 0-1, its odd row on 2-3 (hr_row8).
;
; An object is drawn so while its tiles are those its model's part put
; there both ways (hr_ok, core.asm: hr_load sets it; a write to the image
; over its tiles clears it, gfx.asm gfx_wrote, the crowd's over object 2's
; last tiles gfx_crowd itself; while it is set the same part is not loaded
; again, img_model; the loads and the flags tools/native/hr_test.py's).
; spr_build sets bit 0 of such a sprite's tile, bit 7 of its image offset's
; high byte, which the drawing reads: spr_all_one (spr_all_hr), spr_ol_one
; (spr_ol_hr_row, spr_ol_hr_clip, road_draw.asm); spr_frame's compare of
; the lists sees it (and spr_img_v changes with it).  Only on the road's
; lines (road_sky_i on): a sky line's bytes are drawn again by the horizon
; where scanline 0 differs (horizon.asm hz_lbytes, hz_cells), which would
; leave an odd row on 2-3, so there such a row is drawn as ever (from its
; even row).  A sprite drawn as ever over one at full resolution (or a text
; over the race: texts.asm) leaves the pixels under it from scanline 0 on
; all four (ROAD_PUT2: n1_test.py models the sprites').
;
; The drawing as ever's, its writers swapped while one sprite is drawn:
; spr_try_fast's jumps (hr_fast, hr_slow), spr_rw's (hr_rw_in, hr_rw_clip),
; each set back before spr_all_hr returns (nothing else draws sprites
; meanwhile: the interrupt draws none).  (Also, in gaps elsewhere: hr_fast,
; spr_ol_hr_row, spr_ol_hr_clip in road_draw.asm; hr_clip, hr_rw_clip,
; hr_rw_in in sprites.asm.)
;
; The models' parts (tools/sprites/convert.py traffic: art/traffic.aseprite
; at full resolution) are in C4, packed (tools/native/gfx.py: TRAFFIC_C4),
; each loaded whole (hr_load).  The n1 test (tools/native/n1_test.py) gives
; hr_odd the tiles' own odd rows.

; spr_all_one's (C6 paged): a sprite at full resolution whole (b its top
; pair, c its first byte, de its image with bit 15 set)
spr_all_hr:
        res 7,d
        ld a,b
        or a
        jp m,spr_all_hr_slow        ; (above the top: row by row)
        ld hl,road_sky_i
        cp (hl)
        jr nc,spr_all_hr_road       ; (all on the road)
        add a,7
        cp (hl)
        jr nc,spr_all_hr_slow       ; (on both)
        call spr_try_fast           ; (all on the sky: as ever)
        jp spr_all_on
spr_all_hr_slow:
        call hr_slow
        jp spr_all_on
spr_all_hr_road:
        ld hl,hr_slow               ; (spr_try_fast's, these)
        ld (spr_try_jslow),hl
        ld hl,hr_fast
        ld (spr_try_jfast),hl
        call spr_try_fast
        ld hl,spr_slow
        ld (spr_try_jslow),hl
        ld hl,spr_fast
        ld (spr_try_jfast),hl
        jp spr_all_on

; as spr_slow: its rows by spr_rw, its writers these (sprites.asm)
hr_slow:
        ld hl,hr_rw_in
        ld (spr_rw_jin),hl
        ld hl,hr_rw_clip
        ld (spr_rw_jclip),hl
        ld (spr_rw_cclip),hl
        call spr_slow
        ld hl,spr_rw_in
        ld (spr_rw_jin),hl
        ld hl,spr_rw_clip
        ld (spr_rw_jclip),hl
        ld (spr_rw_cclip),hl
        ret

; core.asm img_model's (by gfx_call: C6 paged, its registers kept): part a
; (hr_model_parts) of model l (its number 1-4, h 0: traffic.asm tc_make's, where
; its car's place in bank C, $8000, $8780, $8F00 or $9680, decoded) to its object's tiles at de (the image's: #57E0 the first's, #58A0
; the second's), both ways.  Its ZX0 stream (C4: TRAFFIC_C4's index, per
; part and model where it starts, then the next: tools/native/gfx.py) to
; SECTOR_BUF's end, unpacked there in place from its start (gfx.py checks
; that it can be), 32 bytes a tile: the first half its even rows (to the
; image), the rest its odd rows (to hr_odd); its object at full resolution
; then (hr_ok).  The part from its run's first tile (every part's sprite j
; at the object's pair (2, 1, 0, 5, 4, 3)[j]:
; a part of 3 pairs or fewer ends at the object's third, 96 bytes on, its
; first its half's bytes before; tools/native/layouts.py traffic_at,
; flow_test.py hr_at)
hr_load:
        push de
        add a,a                     ; its stream: part * 4 + model, the
        add a,a                     ; model l - 1
        add a,l
        dec a
        add a,a
        ld l,a
        ld h,0
        ld de,TRAFFIC_C4
        add hl,de
        ld de,SECTOR_BUF            ; (where it starts, where the next)
        ld bc,4
        call fetch4
        ld hl,(SECTOR_BUF+2)
        ld de,(SECTOR_BUF)
        or a
        sbc hl,de
        ld b,h                      ; its bytes
        ld c,l
        ld hl,SECTOR_BUF+HR_BUF
        sbc hl,bc
        ex de,hl
        push de
        call fetch4                 ; (C6 paged after it)
        pop hl
        ld de,SECTOR_BUF
        call gfx_dzx0
        ld a,d                      ; (de past it: half of it, both halves
        rra                         ; less than 256)
        ld a,e
        rra
        ld c,a
        ld b,0
        pop de                      ; (the object's first tile)
        ld hl,hr_ok
        bit 6,e                     ; (#E0: object 1, #A0: 2)
        jr nz,hr_load_k
        inc hl
hr_load_k:
        push hl
        ld a,3*32                   ; (its run's first: a part of 3 pairs or
        sub c                       ; fewer, c 32 a pair, 3 - its pairs on)
        jr c,hr_load_at
        add a,e
        ld e,a
        adc a,d
        sub e
        ld d,a
hr_load_at:
        ld hl,SECTOR_BUF
        push bc
        push de
        ldir                        ; the even rows
        pop de
        pop bc
        ld a,d
        sub HR_K
        ld d,a
        ldir                        ; the odd rows
        pop hl
        ld (hl),1
        ld hl,spr_img_v             ; (the sprites drawn again: as gfx_new)
        inc (hl)
        ret
        assert (SECTOR_BUF&#1FF) == 0   ; (the half: d's bit 0 its 256s)
        assert ((SPR_IMAGE+#7E0)&#40) == #40 && ((SPR_IMAGE+#8A0)&#40) == 0    ; (hr_load's bit 6,e)

        ds (#E0-$)&#FF              ; (the image's low bytes: SPR_IMAGE+#7E0)
hr_odd:         ds 24*16            ; tiles $7E-$95: their rows 1, 3, 5, 7
HR_K            equ ((SPR_IMAGE+#7E0)>>8)-(hr_odd>>8)
        assert (hr_odd&#FF) == ((SPR_IMAGE+#7E0)&#FF)

; a row at full resolution at hl (scanline 0, its first byte), its even row
; at de (inc e: no row crosses a page), its odd row HR_K pages below, b =
; car_mask>>8: the even row on scanlines 0-1, the odd on 2-3 (its 4th byte
; back to its 1st); l left at the 4th byte, e past the row (as spr_row4)
hr_row8:
        repeat 3
        ld a,(de)
        inc e
        or a
        jr z,$+12                   ; (none of it: to inc l)
        ld c,a
        ld a,(bc)                   ; what it leaves
        and (hl)
        or c
        ld (hl),a
        set 3,h
        ld (hl),a
        res 3,h
        inc l
        rend
        ld a,(de)
        or a
        jr z,$+12
        ld c,a
        ld a,(bc)
        and (hl)
        or c
        ld (hl),a
        set 3,h
        ld (hl),a
        res 3,h
        ld a,d                      ; the odd row, on scanline 2
        sub HR_K
        ld d,a
        set 4,h
        repeat 3
        ld a,(de)
        dec e
        or a
        jr z,$+12                   ; (to dec l)
        ld c,a
        ld a,(bc)
        and (hl)
        or c
        ld (hl),a
        set 3,h
        ld (hl),a
        res 3,h
        dec l
        rend
        ld a,(de)
        or a
        jr z,$+12
        ld c,a
        ld a,(bc)
        and (hl)
        or c
        ld (hl),a
        set 3,h
        ld (hl),a
        res 3,h
        res 4,h
        ld a,d
        add a,HR_K
        ld d,a
        ld a,e
        add a,4
        ld e,a
        inc l
        inc l
        inc l
        ret
