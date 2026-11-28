; A stage's horizon read ahead at its fork (its block's first three
; ZX0 parts in C4's LISTS_C4: disc_job_x.asm fork_ahead, tools/native/
; gfx.py AHEAD) into the tails, a part a picture from the one after the
; stage pick's (tile_script: hz_k 1, the magic cleared, as hz_stage's for
; a read), so that no picture takes more than one part's unpack (~17 ms,
; as the interrupt's for a part read: gfx.asm gfx_hz_unpack) and the
; pick's picture none; part 2's (T0-T3) its magic: the horizon shown from
; that picture on.  None after an X asked (rec_b_ask: LISTS_C4 another's),
; a gfx_load (gfx_none) or a horizon read (hz_stage).  Here for room
; (base 0's before v_sat).

; (core.asm frame's: at each picture's start, before it is drawn) hz_k:
; 0 none, 1 the pick's picture (none yet), 2-4 its part 0-2 next
hz_more:
        ld a,(hz_k)
        or a
        ret z
        dec a
        jr nz,hz_more_part
        ld a,2
        ld (hz_k),a
        ret
hz_more_part:                       ; (a: the part + 1)
        call gfx_call
        dw hz_part
hz_part:                            ; (C6 paged by gfx_call)
        dec a
        ld hl,(hz_ptr)
hz_ahead_part:                      ; (tools/native/disc_test.py: Ha) a the
        push af                     ; part, hl its place in C4
        push hl
        ld de,SECTOR_BUF
        ld bc,HZ_ZMAX               ; (gfx.py: a block's part at most)
        call fetch4                 ; (C4's to SECTOR_BUF, C6 again)
        pop de
        pop af
        push de
        ld hl,SECTOR_BUF
        call gfx_hz_unpack          ; (hl past its streams)
        pop de
        add hl,de
        ld de,-SECTOR_BUF
        add hl,de
        ld (hz_ptr),hl
        ld hl,hz_k
        inc (hl)
        ld a,(hl)
        cp 5
        ret c
        ld (hl),0
hz_ahead_in:                        ; (tools/native/disc_test.py: J) its
        ret                         ; three parts in, the magic part 2's
hz_ptr:         dw 0                ; (the next part's place in C4)
hz_k:           db 0
