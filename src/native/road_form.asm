; road_paint.asm's drawing (here, in base 0, for room: core.asm): a road
; line's form (sand | road | sand) over some of its pixels, its marks, and
; what they changed.  Called with C4 paged (the marks lists in road_buf).

; (rp_bytes_lit, rp_marks, rp_bs: in C4 too since the sets kept in RAM,
; road_form4.asm; rp_form: since the lists read ahead)

; (rp_touch: in C4 too, road_paint.asm, with rp_none: not here, where
; CORE.BIN would take a 16th sector)

; (here for room) sprites.asm's: before the road, ix -> the hidden screen
; (+14/15: -> its sprites shown: n, then 4 bytes each; +16: the image
; version it drew): if they changed, their bytes marked (spr_erase: spr_lo,
; spr_hi, the road again there unless the road's painter draws it,
; road_paint.asm; spr_frame then shows the new ones)
spr_frame_pre:
        ld l,(ix+14)
        ld h,(ix+15)
        ld a,(spr_img_v)            ; changed: their list, or their images?
        cp (ix+16)
        ld (ix+16),a
        jr nz,spr_frame_changed
        ld a,(spr_n)
        cp (hl)
        jr nz,spr_frame_changed
        add a,a
        add a,a
        jr z,spr_frame_same         ; (none, none)
        ld b,a
        inc hl
        ld de,spr_new
spr_frame_cmp:
        ld a,(de)
        cp (hl)
        jr nz,spr_frame_differ
        inc hl
        inc de
        djnz spr_frame_cmp
spr_frame_same:
        xor a
        ld (spr_changed),a
        ret
spr_frame_differ:
        ld l,(ix+14)
        ld h,(ix+15)
spr_frame_changed:                  ; the old ones' bytes: the road again
        ld a,1
        ld (spr_changed),a
        ld b,(hl)
        inc hl
        inc b
spr_frame_old:
        dec b
        ret z                       ; (the new ones' lines: nothing to do,
        push bc                     ; spr_all draws them whole)
        ld c,(hl)                   ; top pair, first byte
        inc hl
        ld e,(hl)
        inc hl
        inc hl
        inc hl
        push hl
        call spr_erase
        pop hl
        pop bc
        jr spr_frame_old
