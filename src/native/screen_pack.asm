; The static screens' pack (tools/native/screens.py, endings.py): where its
; parts are (src/native/screen.asm, ending.asm)

PACK            equ #C800
P_KIND          equ PACK+0
P_INKS          equ PACK+1
P_PIECES        equ PACK+18
P_NT            equ PACK+42
P_KEYS          equ PACK+44
P_NKEYS         equ PACK+46
P_PENMAP        equ PACK+48
P_SPR           equ PACK+50
P_NSPR          equ PACK+52
P_MUSIC         equ PACK+53
SCR_SHOWN           equ #F800               ; 768 words (block 7)
SCR_SHOWN_END       equ SCR_SHOWN+1536
SCRATCH         equ #F800               ; (before: a piece of the picture)
SPR_SAVES       equ 16                  ; sprites drawn at most (the ranking's
                                        ; 7 route icons, 2 each: 14)
SPR_SAVE_AT     equ #E800               ; their saves (block 5: a screen's pack
                                        ; with sprites 4 chunks at most, from
                                        ; PACK: screens.py asserts it)
END_SAVE        equ #F800               ; an ending's sprites' saves (block 7:
                                        ; it shows no words; ending.asm)
P_END           equ PACK+53             ; an ending's: -> its script
END_CODE2       equ PACK+#800           ; (and its second part: the next chunk's)
END_CODE        equ PACK+55             ; an ending's code (ending.asm): its
                                        ; start, then (+3) its step (its
                                        ; sprites: P_NSPR 0)
MOD_CELL        equ #C006               ; the module's (screen.asm's start), for
MOD_LINE_AT     equ #C009               ; an ending's code: cell, line_at,
MOD_RAM_CFG     equ #C00C               ; -> ram_cfg, -> v_sat
MOD_SAT       equ #C00E
MOD_DRAW        equ #C010               ; screen.asm's esp_draw, esp_x5,
MOD_X5          equ #C013               ; esp_x48, esp_rec
MOD_X48         equ #C016
MOD_REC         equ #C019
MOD_DOWN        equ #C01C               ; (and esp_down)

; an ending's sprites (src/native/ending.asm, their drawing screen.asm's
; esp_*): their tables in screen B's blocks 5 and 6 past what the pack's
; chunks take (tools/native/endings.py: 5 chunks at most, the fifth
; END_CHUNK5 bytes), their saves at END_SAVE
END_MAX         equ 30                  ; sprites drawn at most
END_HUD_N       equ 12                  ; the HUD's cells (ending.asm end_cells)
END_RECORD      equ 3+16*3              ; END_SAVE's: line, byte, lines, the bytes
                                        ; under (30 of them: block 7's)
        assert END_SAVE+END_MAX*END_RECORD <= END_SAVE+1600
END_PRE         equ #F000               ; per sprite its 8 rows' 3 bytes' masks and
                                        ; pixels (48): block 6's
END_CHUNK5      equ 512
END_NEW         equ #E800+END_CHUNK5    ; per sprite now its line, x, tile, its
                                        ; image's sum (5); block 5's, past the
                                        ; pack's fifth chunk
END_OLD         equ END_NEW+5*END_MAX   ; per sprite drawn, the same
END_IMG         equ END_OLD+5*END_MAX   ; an image's 32 bytes
end_words       equ END_IMG+32          ; the HUD's words now, shown
end_shown       equ end_words+2*END_HUD_N
END_UNITS       equ 2*END_MAX           ; (ending.asm end_dirty's: the drawn and the now)
END_VOLD        equ #EB80               ; per unit its drawn's, its now's
END_VNEW        equ #EBC0               ; (#FF: none)
END_BOXES       equ #EC00               ; per unit its box (4)
END_DIRTIES     equ #ED00               ; per unit 1: drawn again
END_OSLOT       equ #F5A0               ; per drawn, per now: its record's place
END_NSLOT       equ #F5C0               ; (END_SAVE's: block 6's, past END_PRE)
END_USED        equ #F5E0               ; per place 1: taken
END_CELLB       equ #ED40               ; per cell to draw its box (end_due's)
END_CELLS_N     equ 32
END_VARS        equ END_CELLB+4*END_CELLS_N
end_n           equ END_VARS            ; drawn (END_OLD's)
end_new_n       equ END_VARS+1          ; now (END_NEW's)
end_m           equ END_VARS+2          ; units (the more of the two)
end_all         equ END_VARS+3          ; all dirty (end_due's)
end_d           equ END_VARS+4
end_cn          equ END_VARS+5          ; the cells to draw
end_car         equ END_VARS+6          ; (a car frame in the image: end_list)
end_tile        equ END_VARS+7
end_y           equ END_VARS+8
end_x           equ END_VARS+9
end_at          equ END_VARS+10
end_src         equ END_VARS+12
end_next        equ END_VARS+14
end_i           equ END_VARS+16         ; (end_dirty's: the drawn, the now, the
end_j           equ END_VARS+17         ; drawn looked at)
end_k           equ END_VARS+18
end_left        equ END_VARS+19
end_odd         equ END_VARS+20
END_VARS_END    equ END_VARS+21
        assert END_PRE+48*END_MAX <= #F600 && end_shown+2*END_HUD_N <= END_VOLD
        assert END_VOLD+END_UNITS <= END_VNEW && END_VNEW+END_UNITS <= END_BOXES
        assert END_BOXES+4*END_UNITS <= END_DIRTIES && END_DIRTIES+END_UNITS <= END_CELLB
        assert END_PRE+48*END_MAX <= END_OSLOT && END_OSLOT+END_MAX <= END_NSLOT
        assert END_NSLOT+END_MAX <= END_USED && END_USED+END_MAX <= #F600
        assert END_VARS_END <= #EE00 && (END_CELLB&#FF)+4*END_CELLS_N <= #100
