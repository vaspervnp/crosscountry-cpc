; The start line: while the logic counts down (state $09) its name table
; holds the start's picture: the stands, the crowd, the lights' post (the
; gantry above the native's window: its banner smaller under the HUD,
; banner.asm; the lights at the window's left, texts.asm); no horizon then.
; Here (in C6 from START_AT, by sprites.asm's start_road and start_draw:
; start_hook pages C6, no registers kept) its cells the window shows
; (tools/native/start.py: start_data.asm) are drawn over the road (the
; sprites over them) every frame of the countdown and of the green till
; the race (its lights green: gfx.asm start_keep), each 8 pixels on its 4
; line pairs, opaque (the sprite palette's colour 0 there is the sky's);
; the crowd's images from SPR_IMAGE, where gfx.asm's gfx_crowd keeps them
; waving.  When it ends, a screen that showed it has its lines drawn again
; (KEY_STALE) before its road.

START_AT        equ #4950           ; (in C6: tools/native/banks.py)
START_PHYS      equ #A000           ; (in the image: a gap of screen A's)

        org START_AT,START_PHYS
start_start:

; a = 0: before the road (the horizon off in the countdown, HZ_OFF; else a
; screen that showed the picture: its lines again); 1: after the road and
; the horizon (in the countdown: the picture, its lines' sprites again over
; it); START_IX -> the hidden screen
start_frame:
        cp 2
        jp z,txt_draw               ; (after the sprites: texts.asm)
        ld c,a
        or a
        jr nz,start_texts
        call start_keep             ; (gfx.asm: the picture past the countdown)
        call txt_check
        call gate_frame             ; (the checkpoints' gate: gate.asm)
start_texts:
        ld a,(snap_state)           ; the game's state (v_state)
        sub COUNTDOWN
        sub 1
        sbc a,a                     ; #FF in the countdown
        ld b,a
        ld (HZ_OFF),a
        ld ix,(START_IX)
        ld hl,start_on              ; this screen's: shown
        ld a,(ix+0)
        cp CRTC_A
        jr z,start_scr
        inc hl
start_scr:
        ld a,c
        or a
        jr nz,start_draw_on
        or b
        ret nz                      ; (the countdown: after the sprites)
        or (hl)
        ret z
        ld (hl),0
        ld hl,road_ln_kmask+START_P0
        ld b,LINES-START_P0
start_stale:
        ld (hl),KEY_STALE
        inc hl
        djnz start_stale
        ret
start_draw_on:
        push bc
        push hl
        call gate_draw
        pop hl
        pop bc
        ld a,b
        or a
        ret z
        ld (hl),1
        ld hl,start_cells
        ld b,START_N
start_cell:
        push bc
        ld a,(hl)                   ; its byte
        and #0F
        add a,a
        add a,a
        ld e,a
        ld a,(hl)                   ; its first line pair
        and #F0
        rrca
        rrca
        add a,START_P0
        inc hl
        ld c,(hl)                   ; its image
        inc hl
        ld b,(hl)
        inc hl
        push hl
        ld d,4
start_row:
        push de
        ld l,a                      ; the line's address + the byte
        ld h,0
        add hl,hl
        push de
        ld de,(road_lines)
        add hl,de
        pop de
        push af
        ld a,(hl)
        inc hl
        ld h,(hl)
        add a,e
        ld l,a                      ; (no line crosses a page)
        repeat 4
        ld a,(bc)
        inc bc
        ROAD_PUT2
        inc l
        rend
        pop af
        inc a
        pop de
        dec d
        jr nz,start_row
        pop hl
        pop bc
        djnz start_cell
        ld hl,spr_need+START_P0     ; the sprites again over it (as if the
        ld b,LINES-START_P0         ; road drew the lines whole: none of the
start_need:                         ; old ones drawn over, they don't move)
        ld (hl),1
        ld a,l
        add a,SPR_WHOLE_AT
        ld l,a
        ld (hl),1
        sub SPR_WHOLE_AT-1
        ld l,a
        djnz start_need
        ret

COUNTDOWN       equ #09
start_on:       db 0,0              ; per screen (A, B): the picture shown
        include "start_data.asm"
        include "texts.asm"

; (here for room: gfx.asm's, C6)
; the part at s_ptr asked of the interrupt (s_hdr, as GFX_HZ_C5's: sector,
; track, bytes read, bytes before it)
s_ask:
        ld hl,(s_ptr)
        ld d,(hl)
        inc hl
        ld e,(hl)
        ld (s_hdr),de
        inc hl
        inc hl
        inc hl
        ld c,(hl)                   ; (its ZX0 bytes | those before / 16 << 10)
        inc hl
        ld a,(hl)
        inc d
        dec d
        jp z,s_ask_res              ; (track 0: kept in C4 at ca, gfx.asm)
        and 3
        ld b,a
        xor (hl)
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        ld (s_hdr+4),hl
        add hl,bc
        ld (s_hdr+2),hl
        jp s_ask_go                 ; (gfx.asm)

; (gfx.asm keys_read's, here for room)
keys_rows:                          ; #40 + row, (key mask, joypad bit) pairs, 0
        db #40, #01,#01, #04,#02, #02,#08, 0        ; cursor up, down, right
        db #41, #01,#04, 0                          ; cursor left
        db #43, #08,#40, 0                          ; P: pause
        db #45, #80,#20, 0                          ; space
        db #48, #80,#10, 0                          ; Z
        db 0

gfx_new:                            ; (gfx.asm's, here for room)
        ld hl,spr_img_v             ; (the sprites drawn again)
        inc (hl)
        ret
start_end:
        assert start_end <= #4000+#1000         ; (SPR_IMAGE)
