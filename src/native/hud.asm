; The HUD, native: score, time, gear and speed over the sky in the
; top 8 lines (pairs), its glyphs (in C5; CROSS COUNTRY's rally dash:
; tools/native/rally.py, the blank black) at full vertical resolution,
; laid out for 128 pixels (16 cells a row):
;
;     SCORE   TIMELSPD
;     1234560  60H123
;
; Each frame the cells are worked out from the render state (hud_cells);
; a screen keeps the cells it shows and draws a cell again where its
; glyph changed, or on a line the road just drew (hud_touch).  When the
; HUD goes, the road is drawn again under it (its lines: KEY_STALE).

HUD_PAIRS       equ 8
HUD_GLYPHS      equ #4000+#1800         ; in C5 (tools/native/banks.py)
HUD_BLANK       equ 25
HUD_NONE        equ #FF                 ; (a cell the HUD leaves alone)
HUD_COLS        equ 16                  ; cells a row (4 bytes each: SCR_W)
HUD_SCORE       equ 16                  ; cells: 7 digits, then a fixed 0
HUD_TIME        equ 25
HUD_GEAR_L      equ 12
HUD_GEAR_H      equ 28
HUD_SPEED       equ 29
HUD_N           equ 2*HUD_COLS


; before the road, ix -> the hidden screen (ix+11: the HUD's cells' version
; it shows, 0: none): if the HUD went, the road again under it
hud_gone:
        call start_road
        ld a,(rs_hud)
        or a
        ret nz
        ld a,(ix+11)
        or a
        ret z
        ld (ix+11),0
        ld hl,road_ln_kmask
        ld b,HUD_PAIRS
hud_gone_line:
        ld (hl),KEY_STALE
        inc hl
        djnz hud_gone_line
        ret

; HUD line c (0-7): pixels h to l - 1 drawn under it (a, bc, de kept)
hud_mark:
        push de
        push af
        ex de,hl
        ld hl,hud_tlo
        ld a,c
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        ld a,d
        cp (hl)
        jr nc,hud_mark_lo
        ld (hl),a
hud_mark_lo:
        ld a,l
        add a,HUD_PAIRS
        ld l,a
        jr nc,hud_mark_page
        inc h
hud_mark_page:
        ld a,e
        cp (hl)
        jr c,hud_mark_hi
        ld (hl),a
hud_mark_hi:
        pop af
        pop de
        ret

        align 2*HUD_PAIRS               ; (both in one page)
hud_tlo:        ds HUD_PAIRS,255        ; per HUD line: the pixels drawn under
hud_thi:        ds HUD_PAIRS            ; it, lo to hi - 1
        assert hud_tlo>>8 == ($-1)>>8
hud_rany:       db 0                    ; hud_frame: a row's pairs drawn under
hud_cells:                              ; per cell, row by row: its glyph
        db 10,11,19,12,13, HUD_NONE,HUD_NONE,HUD_NONE ; SCORE   TIMELSPD
        db 14,15,16,13, 21, 10,17,18
        db 25,25,25,25,25,25,25,0, HUD_NONE      ; 1234560  60H123
        db 25,25, HUD_NONE, 24
        db 25,25,25
hud_shown_a:    ds HUD_N            ; per screen: the cells it shows
hud_shown_b:    ds HUD_N
