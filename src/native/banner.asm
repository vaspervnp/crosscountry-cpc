; The start's banner: the start line (start.asm) has its banner across
; the top of its picture (START on the cloth, the logo, two poles; the
; lights hang by the left one), above the window.  Drawn small
; (art/banner.aseprite, 92 x 14: tools/native/
; banner.py, banner_data.asm), under the HUD: x 18-109 (bytes BAN_X on) of
; line pairs BAN_P0-15, centred on the road (pair 8 left to the sky, the
; HUD's digits clear of it); at full vertical resolution as the HUD's, its
; rows 2k and 2k + 1 on pair BAN_P0 + k's scanlines 0-1 and 2-3; its poles
; under it to pair 25 (the left one: the flagman's flag under it) and 27
; (the right one: the crowd's heads).  Drawn opaque (its pen 0 the sky's)
; after the sprites, the start's cells and the HUD (sprites.asm hud_text:
; ban_hud, C5 paged for its hud_frame), before the lights (texts.asm: at
; the window's left, as they were), on every frame that shows the lights
; (txt_kind TK_LIGHT: the countdown and gfx.asm start_keep's pictures):
; the sprites under it are drawn every frame (start.asm start_need).  When
; they go, txt_check's KEY_STALE (pairs 8-25) and start_stale's (14-49)
; have its lines drawn again.
; Its first rows (scanlines 0-1) are here, in the screens' tails (where
; the flow's code ends: tools/native/tails.py ROOM; copied there at init
; with it); its second rows (2-3) come with stage 0's horizon, past its
; images in T4-T7 (horizon.py: every start reads it, stage_objects); until it is
; in (HZ_MAGIC: hz_stage clears it, gfx_hz_unpack writes T6-T7, T4-T5,
; then T0's) none of it is drawn (a start's first picture, the disc
; timed).  Its code is in the tails
; too (base 0 and the banks had no room): no bank paged for it.  ~9,300
; NOPs a picture: two bytes of a pair's rows a turn of 47 (its scanlines
; 0, 1, 3, 2 then 2, 3, 1, 0: a bit of h each), a pole's pair 56.

        include "banner_data.asm"   ; (BAN_P0, BAN_X, BAN_PL, BAN_PL1, BAN_PR, BAN_PR1,
                                    ; BAN_W, BAN_PAIRS, BAN_POLE0-1, BAN_ODD*, BAN_BYTES*)

        org #D7A1                   ; (screen B's tail 2)
ban_start:

; hud_text's, for its hud_frame (C5 paged): the HUD, then the banner if
; the lights are shown, on the hidden screen (road_lines)
ban_hud:
        call hud_frame
        ld a,(txt_kind)
        cp TK_LIGHT
        ret nz
        ld hl,(HZ_MAGIC)            ; stage 0's horizon in (its second rows):
        ld de,HZ_MAGIC_V            ; none of it till then (no carry: cp)
        sbc hl,de
        ret nz
        ld hl,ban_rows
        ld a,BAN_P0
ban_pair:
        push af
        push hl
        add a,a
        ld hl,(road_lines)          ; (lines_a, lines_b: one page)
        add a,l
        ld l,a
        ld a,(hl)
        inc l
        ld h,(hl)
        add a,BAN_X
        ld l,a                      ; (no line crosses a page)
        ex (sp),hl
        ld e,(hl)                   ; de -> its first row, bc -> its second
        inc hl
        ld d,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ex (sp),hl
        ld xl,BAN_W/2
ban_byte:                           ; two bytes: scanlines 0, 1, 3, 2, then
        ld a,(de)                   ; 2, 3, 1, 0 (no row crosses a page)
        ld (hl),a
        set 3,h
        ld (hl),a
        set 4,h
        ld a,(bc)
        ld (hl),a
        res 3,h
        ld (hl),a
        inc e
        inc c
        inc l
        ld a,(bc)                   ; (the next, from scanline 2)
        ld (hl),a
        set 3,h
        ld (hl),a
        res 4,h
        ld a,(de)
        ld (hl),a
        res 3,h
        ld (hl),a
        inc e
        inc c
        inc l
        dec xl
        jr nz,ban_byte
        pop hl
        pop af
        inc a
        cp BAN_P0+BAN_PAIRS
        jr nz,ban_pair
        jp ban_poles
        assert $ <= #D800

        org #A7C9                   ; (screen A's tail 4: tails.py ROOM)
ban_row9:
        BAN_BYTES9
        assert $ <= #A800

        org #AF83                   ; (tail 5, after its stub)
ban_row10:
        BAN_BYTES10
ban_row11:
        BAN_BYTES11
ban_rows:                           ; per pair: its first row, its second
        dw ban_row9,BAN_ODD9
        dw ban_row10,BAN_ODD10
        dw ban_row11,BAN_ODD11
        dw ban_row12,BAN_ODD12
        dw ban_row13,BAN_ODD13
        dw ban_row14,BAN_ODD14
        dw ban_row15,BAN_ODD15
        assert $ <= #B000

        org #B783                   ; (tail 6)
ban_row12:
        BAN_BYTES12
ban_row13:
        BAN_BYTES13

; ban_poles': a pole, bytes e and e + 1 (c, b) of pairs a to d - 1, its
; scanlines 0, 1, 3, 2
ban_pole:
        push af
        add a,a
        ld hl,(road_lines)
        add a,l
        ld l,a
        ld a,(hl)
        inc l
        ld h,(hl)
        add a,e
        ld l,a
        ld (hl),c
        inc l
        ld (hl),b
        set 3,h
        ld (hl),b
        dec l
        ld (hl),c
        set 4,h
        ld (hl),c
        inc l
        ld (hl),b
        res 3,h
        ld (hl),b
        dec l
        ld (hl),c
        jp ban_pole_n               ; (on in tail 7)
        assert $ <= #B800

        org #BF83                   ; (tail 7)
ban_row14:
        BAN_BYTES14
ban_row15:
        BAN_BYTES15

; ban_hud's (a = the pair after the banner's): the poles
ban_poles:
        ld bc,BAN_POLE1*256+BAN_POLE0
        ld de,BAN_PL1*256+BAN_PL
        call ban_pole
        ld de,BAN_PR1*256+BAN_PR
        ld a,BAN_P0+BAN_PAIRS
        jp ban_pole
ban_pole_n:                         ; (ban_pole's: the next pair)
        pop af
        inc a
        cp d
        jp nz,ban_pole
        ret
ban_end:
        assert $ <= #C000
        ; (its lines drawn again when it goes: txt_check's, start_stale's)
        assert TXT_P0 <= BAN_P0 && BAN_P0+BAN_PAIRS <= TXT_P1 && BAN_PL1 <= TXT_P1
        assert START_P0 <= TXT_P1 && BAN_PR1 <= LINES && BAN_PR+2 <= SCR_W
        assert BAN_W%2 == 0 && BAN_PL == BAN_X && BAN_PR == BAN_X+BAN_W-2
        assert ban_row9>>8 == (ban_row9+BAN_W-1)>>8 && ban_row10>>8 == (ban_row10+BAN_W-1)>>8
        assert ban_row11>>8 == (ban_row11+BAN_W-1)>>8 && ban_row12>>8 == (ban_row12+BAN_W-1)>>8
        assert ban_row13>>8 == (ban_row13+BAN_W-1)>>8 && ban_row14>>8 == (ban_row14+BAN_W-1)>>8
        assert ban_row15>>8 == (ban_row15+BAN_W-1)>>8
