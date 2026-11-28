; (road_form.asm's, here in C4 (horizon.asm's) for room in base 0: the
; reader's lanes, disc_job_hi.asm, the sets kept in RAM; C4 paged when
; they run, and when road_paint.asm patches them)

; the line's form (sand | the road from rp_fa, r = 256 - q pixels | sand)
; over its pixels a to a + b - 1 (mod 256, b 1-128), those on the screen,
; in whole bytes: pieces of sand and the road (iyh), where they meet in a
; byte one pixel of each (ix: S ^ K, its left pixel's: rp_paint's); in what
; changed (rp_drawn; iyl: the car's window)
rp_form:
        cp SCR_PX
        jr c,rp_form_in
        add a,b                     ; (off the right: shown if past 255, from
        ret nc                      ; the left edge)
        ret z
        ld b,a
        xor a
        jr rp_form_go
rp_form_in:
        ld c,a
        add a,b
        cp SCR_PX+1
        jr c,rp_form_cut
        ld a,SCR_PX
rp_form_cut:
        ld b,a
        ld a,c
rp_form_go:                         ; pixels a to b - 1
        and #FE                     ; (whole bytes)
        ld c,a
        ld a,b
        inc a
        and #FE
        ld b,a
        ld (rp_drawn+1),a           ; (drawn: b 2 up)
        cp 2*CAR_BYTE+1             ; (the car's window: its pixels 44-83)
        jr c,rp_form_nw
        ld a,c
        cp 2*(CAR_BYTE+CAR_W)
        jr nc,rp_form_nw
        ld iyl,b
rp_form_nw:
        ld a,c                      ; the pen at c: the road if c - a1 < r
rp_fa:
        sub 0                       ; (a1)
        ld h,a
        ld a,(rp_fq+1)              ; r = 256 - q (q 0: the road all through)
        neg
        jr z,rp_form_road
        sub h
        jr z,rp_form_sand
        jr c,rp_form_sand
rp_form_road:
        ld d,a                      ; the road for r - (c - a1) pixels
        ld a,iyh
        jr rp_form_first
rp_form_sand:
        xor a                       ; sand for 256 - (c - a1)
        sub h
        ld d,a
        ld a,(rp_bs)
rp_form_first:
        ld e,a                      ; e: the piece's byte, d its pixels (0:
        ld a,c                      ; 256)
        srl a
rp_scr_f:
        ld hl,0                     ; (the line's screen address: no line
        add a,l                     ; crosses a page)
        ld l,a
        ld a,b
        sub c
        ld b,a                      ; b: the pixels (even)
rp_form_piece:
        ld a,d
        dec a
        cp b
        jr nc,rp_form_last          ; (the piece to the end)
        inc a
        ld c,a                      ; c: its pixels
        srl a
        jr z,rp_form_mid
        push bc
        ld b,a
        ld a,e
rp_form_byte:
        ROAD_PUT2
        inc l
        djnz rp_form_byte
        pop bc
rp_form_mid:
        ld a,b
        sub c
        ret z
        ld b,a
        ld a,e                      ; the next piece's byte
        xor ixl
        ld e,a
        bit 0,c                     ; (an odd piece ends in a byte)
        ld c,0
        jr z,rp_form_len
        xor ixh                     ; (the last's pixel left)
        ROAD_PUT2
        inc l
        dec b
        ret z
        inc c
rp_form_len:                        ; its pixels: r (the road) or q, less c
        ld a,e
        cp iyh
rp_fq:
        ld a,0                      ; (q = 2 x1)
        jr nz,$+4
        neg
        sub c
        ld d,a
        jr rp_form_piece
rp_form_last:
        srl b
        ld a,e
rp_form_lbyte:
        ROAD_PUT2
        inc l
        djnz rp_form_lbyte
        ret

; the marks' bytes lit or not as now (ixh a lane's, ixl an edge's)
rp_bytes_lit:
rp_k:
        ld a,0                      ; (k)
        or #10
        ld l,a
        ld h,road_pen_f>>8
        ld a,(hl)
        ld ixh,a
        set 3,l
        ld a,(hl)
        ld ixl,a
        ret

; the line's marks (rp_list's) at scroll a, those on the screen, in bytes
; ixh (a lane's) and ixl (an edge's); where a mark shares a byte with its
; neighbour, that one's pixel (the road's, iyh, or the sand's); the list
; read by sp, the interrupts off (no push or pop a mark, the touch and the
; car's window once a line).  In what changed (rp_drawn); iyl not 0 if one
; is in the car's window (rp_mk_cw0: #FF on a line above the car's)
rp_marks:
        ld b,a
        ld a,LEFT
        sub b
        ld (rp_mk_lo+1),a
rp_scrh:
        ld h,0                      ; (the line's screen address)
        ld e,0                      ; (none drawn)
        di
        ld (rp_mk_sp+1),sp
rp_list:
        ld sp,0                     ; (rp_line's: its marks)
        jr rp_mk_next
rp_mk_end:
rp_mk_sp:
        ld sp,0
        ei
        ld a,e
        or a
        ret z
        ld (rp_drawn+1),a
        ret
rp_mk_wrap:
        jr z,rp_mk_next             ; (ends at the left edge: none shown)
        ld c,0                      ; (from it)
        jr rp_mk_go
rp_mk_right:
        ld a,c
        cp SCR_PX                   ; (from past it: none shown)
        jr nc,rp_mk_next
        ld a,SCR_PX                 ; (to it)
        jr rp_mk_go
rp_mk_win:                          ; (it ends past the car's window's first
        ld a,c                      ; pixel: does it start before its end?)
        cp 2*(CAR_BYTE+CAR_W)
        jr nc,rp_mk_nw
        ld iyl,e
        jr rp_mk_nw
rp_mk_next:
        pop bc                      ; c: its first column, b: its length |
        ld a,c                      ; its flags (0: no more)
rp_mk_lo:
        sub 0                       ; (LEFT - scroll): its first pixel, c
        ld c,a
        ld a,b
        and #0F
        jr z,rp_mk_end
        add a,c                     ; its end, a (all past 255: off the left
        jr c,rp_mk_wrap             ; edge or across it)
        cp SCR_PX+1
        jr nc,rp_mk_right           ; (past the right edge)
rp_mk_go:
        ld e,a
rp_mk_cw0:
        cp #FF                      ; (the car's window: its first pixel + 1)
        jr nc,rp_mk_win
rp_mk_nw:
        ld d,ixh                    ; its byte: a lane's or an edge's
        bit 4,b
        jr z,$+4
        ld d,ixl
        ld a,c
        srl a                       ; its first byte (c: a right-hand pixel)
        jr c,rp_mk_odd
rp_scr:
        add a,0                     ; (the line's address)
        ld l,a
rp_mk_body:
        ld a,e                      ; its whole bytes (c: a left-hand pixel
        sub c                       ; last)
        srl a
        jr z,rp_mk_tail
rp_mk_bytes:
        ld (hl),d
        set 3,h
        ld (hl),d
        set 4,h
        ld (hl),d
        res 3,h
        ld (hl),d
        res 4,h
        inc l
        dec a
        jr nz,rp_mk_bytes
rp_mk_tail:
        jr nc,rp_mk_next
        ld a,d                      ; with its right neighbour's pixel
        bit 6,b
        jr nz,rp_mk_rs
        xor iyh
        and #AA
        xor iyh
rp_mk_put:
        ROAD_PUT2
        jp rp_mk_next
rp_mk_rs:
rp_mk_s1:
        xor 0                       ; (the sand's byte: rp_frame)
        and #AA
rp_mk_s2:
        xor 0
        jr rp_mk_put
rp_mk_odd:                          ; with its left neighbour's pixel
rp_scr2:
        add a,0
        ld l,a
        ld a,d
        bit 5,b
        jr nz,rp_mk_ls
        xor iyh
        and #55
        xor iyh
rp_mk_lput:
        ROAD_PUT2
        inc l
        inc c
        jr rp_mk_body
rp_mk_ls:
rp_mk_s3:
        xor 0
        and #55
rp_mk_s4:
        xor 0
        jr rp_mk_lput

rp_bs:          db 0            ; the sand's byte
