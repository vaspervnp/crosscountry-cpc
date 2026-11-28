; The sprites' image: what the logic writes into its sprite tiles' VRAM
; (ours, $2000-$353F), into our image of it (C6 SPR_IMAGE, every other
; row: tools/sprites/convert.py), so that the sprites are drawn from what
; the logic's VRAM holds.  In bank C6 (from GFX_AT), paged in by core.asm
; gfx_call for the logic; the logic's variables through peek1 and poke1,
; the graphics in C4 through fetch4 (all in base 0).
;
;   the sets (tile_script)        the streamer's queue, its timing the logic's: a
;                           job's planes take as many calls (job #10's, the
;                           ending's: gfx_stream) as the logic's ($C122 the
;                           planes left), and when a job starts its parts
;                           are asked of the disc's reader (disc_job.asm S;
;                           the sets kept in RAM's from C4: gfx.py RESIDENT;
;                           a stage's, read ahead at its fork, from its block
;                           in C4: disc_job_x.asm tile_script, s_ask_go)
;   the stages' (stage_gfx),    at once, from the disc
;   the flow's unpacks
;   the traffic (img_models),    from their CPC images in C4: the models as they
;   the crowd (img_crowd),      change (core.asm img_models decides: in the
;   the sign (img_sign),       race from img_step, with the sprite table; hr.asm
;   the ending's car (img_ending) hr_load, packed, at full resolution), the
;                           crowd's 20 tiles, the sign and the ending's
;                           car's frame (ZX0, gfx_c4_image; and the player
;                           car's big frames past its own tiles, img_player,
;                           from C5)
;
; A write over the traffic's tiles turns their object's full resolution off
; (gfx_wrote: hr.asm), until its model's next load.

GFX_CFG         equ #C6
GFX_AT          equ #5AA0           ; (in C6: tools/native/banks.py)
GFX_PHYS        equ #8800           ; (in the image: screen A's first gap,
GFX_PHYS2       equ #9000           ; and its second: split.py)

        org GFX_AT,GFX_PHYS
gfx_start:

; tile_script: a = the set, its jobs queued, the first started
gfx_set:
        ld l,a
        ld h,0
        add hl,hl
        ld de,gfx_sets
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld (str_next),hl
str_job:                            ; (the next job, if any;
        call s_flush                ; the job before's parts all in first)
        ld hl,(str_next)
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (str_next),hl
        ld a,d
        or e
        ld hl,v_stream_queue
        jp z,poke1                  ; (none: 0 planes)
        ld (str_entry),de
        ld a,4
        call poke1
        ld a,(de)
        ld (str_left),a
        ex de,hl
        call s_queue                ; its parts asked: in by its first plane's
        rla                         ; end (gfx_stream) if its entry lets (its
        ret c                       ; parts' byte's bit 7: gfx.py, all in the
        jp s_flush                  ; scenery's tiles), else at once

; gfx_stream: a call of the streamer (a part of its job read: into the image)
gfx_stream:
        ld hl,v_stream_queue
        call peek1
        or a
        ret z
        call s_take
        ld hl,str_left
        dec (hl)
        ret nz
        call s_flush                ; the plane's end (the first's: the job's
        ld hl,v_stream_queue                 ; parts in by it, the logic's own job no
        call peek1                  ; shorter: tools/native/flow_test.py)
        dec a
        call poke1
        jr z,str_job                ; (s_flush keeps the flags)
        ld c,a                      ; the next plane's calls: entry + 4 -
        ld a,4                      ; planes left
        sub c
        ld hl,(str_entry)
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        ld a,(hl)
        ld (str_left),a
        ret

; stage_gfx: a = the stage, its graphics at once
gfx_stage:
        ld l,a
        ld h,0
        add hl,hl
        ld de,gfx_stages
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
gfx_stage_next:
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,d
        or e
        ret z
        push hl
        ex de,hl
        call gfx_load
        pop hl
        jr gfx_stage_next

; vdp_planar, vdp_copy: hl = the unpack's number (gfx.txt's unpack
; table), de = the VRAM address | $4000; if it is the sprites', its graphics at once
gfx_unpack:
        ld (gfx_src),hl
        ld (gfx_dst),de
        ld hl,gfx_unpacks
gfx_unpack_next:
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,d
        or e
        ret z
        push hl
        ld hl,(gfx_src)
        or a
        sbc hl,de
        pop hl
        jr nz,gfx_unpack_skip
        ld e,(hl)
        inc hl
        ld d,(hl)
        dec hl
        push hl
        ld hl,(gfx_dst)
        sbc hl,de
        pop hl
        jr nz,gfx_unpack_skip
        inc hl
        inc hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        jr gfx_load
gfx_unpack_skip:
        inc hl
        inc hl
        inc hl
        inc hl
        jr gfx_unpack_next

; an entry's sprites (hl: tools/native/gfx.py), if any, from the disc: its
; parts, each read into gfx_buf by the interrupt (from its sector's start:
; the ZX0 bytes after those of others: disc_job.asm, S), then unpacked into
; the image (s_take), at once (a job's before them first)
gfx_load:
        call s_flush
        call s_queue
        jr s_flush
; hl = the entry: its parts asked (the first: s_ask), a = its parts' byte
s_queue:
        ld de,4
        add hl,de
        ld a,(hl)
        inc hl
        ld (s_ptr),hl
        push af
        and #7F
        ld (s_n),a
        call nz,s_ask
        pop af
        ret
; all the parts asked in (the clock held; the interrupts on meanwhile)
s_flush:
        push af
        push hl
        ld a,(s_n)
        or a
        jr z,s_flush_out
        ld a,i                      ; (P/V: IFF2; an interrupt taken in it
        jp pe,s_flush_ei            ; clears it, the NMOS Z80's: again)
        ld a,i
s_flush_ei:
        push af
        ld hl,job_hold
        set 7,(hl)
        ei
s_flush_on:
        call s_take
        ld a,(s_n)
        or a
        jr nz,s_flush_on
        ld hl,job_hold
        res 7,(hl)
        pop af
        jp pe,s_flush_out
        di
s_flush_out:
        pop hl
        pop af
        ret
; a part read (s_ready: the interrupt's, disc_job.asm S) into the image
; from gfx_buf, then the next asked
s_take:
        ld a,(s_ready)
        or a
        ret z
s_take_go:                          ; (tools/native/disc_test.py: S)
        ld hl,(s_ptr)               ; (track, sector, image offset, ...)
        inc hl
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        inc hl
        inc hl
        push hl                     ; (the next part's)
        ld hl,SPR_IMAGE
        add hl,de
        push hl
        ld hl,(s_hdr+4)             ; (the bytes before it in its sector)
        ld de,gfx_buf
        add hl,de
        pop de
        push de
        call gfx_dzx0
        pop hl
        call gfx_wrote
        call gfx_new
        pop hl
        ld (s_ptr),hl
        xor a
        ld (s_ready),a
        ld hl,s_n
        dec (hl)
        ret z
        jp s_ask                    ; (start.asm's: here for room)
; (s_ask_go: disc_job_x.asm, for room)
; (s_ask's) a part kept in C4 (gfx.py RESIDENT: track 0), its ZX0 stream
; at ca: to SECTOR_BUF, then into the image at once (s_take: from gfx_buf
; + s_hdr+4)
s_ask_res:
        ld h,a
        ld l,c
        call c4_fetch
s_ask_got:                          ; (tools/native/disc_test.py: R)
        ld hl,SECTOR_BUF-gfx_buf
        ld (s_hdr+4),hl
        ld a,1
        ld (s_ready),a
        jp s_take


; the image written from hl to de (past it: gfx_dzx0's): the traffic's
; objects whose tiles it reaches no longer at full resolution (hr_ok: their
; models loaded again, core.asm img_model; hr.asm)
gfx_wrote:
        call gfx_tile
        ld c,a                      ; its first tile
        ex de,hl
        dec hl
        call gfx_tile
        ld b,a                      ; its last
        ld hl,hr_ok
        ld de,SPR_TRAFFIC*256+SPR_TRAFFIC+11        ; object 1's first, last
        call gfx_wrote_obj
        inc hl
        ld de,(SPR_TRAFFIC+12)*256+SPR_TRAFFIC+23   ; object 2's
gfx_wrote_obj:
        ld a,e                      ; its last before the first written, or
        cp c                        ; its first after the last: not
        ret c
        ld a,b
        cp d
        ret c
        ld (hl),0
        ret
gfx_tile:                           ; a = hl's tile ((hl - SPR_IMAGE) / 16)
        ld a,l
        xor h
        and #F0
        xor h
        rrca
        rrca
        rrca
        rrca
        ret
        assert (SPR_IMAGE&#FFF) == 0 && SPR_TILES_END <= 256  ; (hl's bits 4-11)

gfx_c4_image:                       ; C4's ZX0 stream at hl to the image at
        call c4_fetch               ; (sp) (gfx.py: the signs, the ending's
        pop de                      ; car)
        ld hl,SECTOR_BUF
        call gfx_dzx0
        jp gfx_new
c4_fetch:                           ; C4's ZX0 stream at hl to SECTOR_BUF
        ld de,SECTOR_BUF            ; (its longest's bytes: gfx.py)
        ld bc,C4_ZMAX
        jp fetch4

; road_draw.asm spr_car_img's: a = the car's frame a picture shows; from
; $0A (gfx_car_img: the crash's, the goal's) its 20 tiles and what goes past
; them, from $2D40, from C5 (ZX0: gfx_car_over); the rear views' the
; native draws itself (car.asm car_pick; core.asm spr_lim leaves them out)
gfx_car_img:
        sub #0A
        ret c
        cp #19+1-#0A
        ret nc
        add a,a
        add a,a
        ld c,a
        ld b,0
        ld hl,gfx_car_over
        add hl,bc
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        ex de,hl
        ld de,SPR_IMAGE+(#2D40-#2000)/2
        call gfx_c5_zx0
        ld hl,SPR_IMAGE+(#2D40-#2000)/2     ; (past #2FC0: the traffic's)
        call gfx_wrote
        jp gfx_new

; flow.asm's rank_image (rk_start): the ranking's image (ZX0 in C5) to $D400,
; through the sprite image (the ranking's sprites unpacked there next; the
; traffic's tiles past it)
        assert #600 <= (#2FC0-#2000)/2
gfx_rank:
        ld hl,RANK_Z
        ld bc,RANK_ZN
        ld de,SPR_IMAGE
        call gfx_c5_zx0
        ld a,SPR_CFG
        ld hl,SPR_IMAGE
        ld de,v_rank_screen
        ld bc,#0600
        jp stage_load               ; (back to gfx_call, base 0)

; bc ZX0 bytes from C5's hl unpacked to de (through SECTOR_BUF)
gfx_c5_zx0:
        push de
        ld de,SECTOR_BUF
        ld a,#C5
        ld (fetch_cfg),a
        call fetch4
        ld a,#C4
        ld (fetch_cfg),a
        ld hl,SECTOR_BUF
        pop de
        jp gfx_dzx0

; img_crowd: the crowd's 20 tiles, as v_slot0_frame changes (v_frame_shown: the one shown;
; till it moves on, the start's set's: our frame 0, tools/native/gfx.py WAVER)
gfx_crowd:
        ld hl,v_frame_shown
        call peek1
        ld b,a
        ld hl,v_slot0_frame
        call peek1
        cp b
        ret z
        ld hl,v_frame_shown
        call poke1
        ld l,a                      ; its 20 tiles' numbers
        ld h,0
        add hl,hl
        add hl,hl
        ld e,l
        ld d,h
        add hl,hl
        add hl,hl
        add hl,de
        ld de,CROWD_TAB_C4
        add hl,de
        ld de,SECTOR_BUF+#180
        ld bc,20
        call fetch4
        ld ix,SECTOR_BUF+#180
        ld de,SECTOR_BUF
        ld b,20
gfx_crowd_tile:
        push bc
        ld l,(ix+0)
        inc ix
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld bc,CROWD_C4
        add hl,bc
        ld bc,16
        call fetch4
        pop bc
        djnz gfx_crowd_tile
        ld hl,SECTOR_BUF
        ld de,SPR_IMAGE+(#3260-#2000)/2
        ld bc,20*16
        ldir
        xor a                       ; (over object 2's last tiles: hr.asm)
        ld (hr_ok+1),a
        jp gfx_new
        assert (#3260-#2000)/2 >= #8A0 && (#3260-#2000)/2 < #960

; img_sign: the sign, as v_sign_frame changes (v_sign_shown: the one shown)
gfx_sign:
        ld hl,v_sign_frame
        call peek1
        ld c,a
        inc hl
        call peek1
        cp c
        ret z
        ld a,c
        call poke1
        rrca
        rrca
        rrca
        and #0F
        sub #05
        ld l,a                      ; * SIGN_STEP (ZX0: gfx.py), 128
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,SIGNS_C4
        add hl,de
        ld de,SPR_IMAGE+(#32C0-#2000)/2     ; (past the traffic's tiles)
        push de
        jp gfx_c4_image
        assert (#32C0-#2000)/2 >= #960

; img_ending: the ending's car, its frames (v_car_frame $BD-$C1) as they change
; (v_ending_car_shown: the one shown; v_ending_car_on 0 after the last)
gfx_ending:
        ld hl,v_ending_car_on
        call peek1
        or a
        ret z
        ld hl,v_ending_car_shown
        call peek1
        ld b,a
        ld hl,v_car_frame
        call peek1
        cp b
        ret z
        ld hl,v_ending_car_shown
        call poke1
        cp #C1
        jr nz,gfx_ending_frame
        push af
        xor a
        ld hl,v_ending_car_on
        call poke1
        pop af
gfx_ending_frame:
        sub #BD                     ; (256 CPC bytes each, ZX0 ENDING_STEP
        ld l,a                      ; apart: gfx.py)
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld e,l
        ld d,h
        add hl,hl
        add hl,hl
        add hl,de
        ld de,ENDING_C4
        add hl,de
        ld de,SPR_IMAGE+(#3340-#2000)/2     ; (past the traffic's tiles)
        push de
        jp gfx_c4_image

; (stage_objects's horizon: sprites.asm hz_stage, base 0's since the sets kept in
; RAM)

; (the interrupt's, disc_job.asm) part a's streams, from hl, to the tails:
; 0 to T6-T7, 1 to T4-T5, 2 to T0-T3 (T0's from its stage's values, T1-T3's
; after their 64: tools/native/horizon.py HEAD); then the screens' keys
; none (#FF: their high bytes, T1 A's, T3 B's), so that every line is drawn
; again from the new one (a screen not drawn while it was read kept the
; stage before's under keys the same)
gfx_hz_unpack:
        ld de,HZ_T+6*#800
        ld b,2
        or a
        jr z,gfx_hz_stream
        ld d,(HZ_T+4*#800)>>8
        dec a
        jr z,gfx_hz_stream
        ld de,HZ_T+54
        call gfx_dzx0
        ld de,HZ_T+#800+64
        ld b,3
        call gfx_hz_stream
        ld de,HZ_T+#800             ; (hl kept: disc_job_hz.asm hz_part)
        ld b,LINES
        ld a,#FF
gfx_hz_nokey:
        ld (de),a
        set 4,d                     ; (T3: T1 + #1000)
        ld (de),a
        res 4,d
        inc e
        djnz gfx_hz_nokey
        ret
gfx_hz_stream:
        push bc
        push de
        call gfx_dzx0               ; (hl: on to the next stream)
        pop de
        ld a,d
        add a,8
        ld d,a
        pop bc
        djnz gfx_hz_stream
        ret

gfx_dzx0:                           ; (hl ZX0 -> de: screen.asm's macro)
        dzx0_standard

; (here for room: start.asm start_frame's, before the road; hl, a) the
; start line's picture and its lights (snap_state COUNTDOWN in them) past
; the countdown, as the logic's name table holds them: the step that turns
; the lights green ends it (cd_step: v_state #0A), but cd_step goes on while the
; car stands (#0A: shown, its lights green) and the picture stays until the
; race's first job #12 (job_race_scroll: its name table; #0B).  The first picture
; past the countdown in #0B is kept too if none was in #0A (the car moving
; at the green: the logic shows it 12 of its frames, the CPC's next
; picture comes after 8-11 of its own: without this none showed it)
start_keep:
        ld hl,snap_state
        ld a,(hl)
        cp COUNTDOWN
        jr z,start_keep_set         ; (the countdown: one kept, a not 0)
        sub COUNTDOWN+1
        jr z,start_keep_on          ; (#0A)
        dec a
        ret nz                      ; (#0B: one left?)
start_keep_n    equ $+1
        or 0
        ret z
start_keep_on:
        ld (hl),COUNTDOWN
        xor a
start_keep_set:
        ld (start_keep_n),a
        ret

; (here for room: core.asm keys_take's, C6 paged by it, interrupts off: the
; PSG and PPI port A are the sound's too) the keyboard and joystick 0: a =
; e = the logic's joypad bits pressed (1: pressed; bits 0
; up, 1 down, 2 left, 3 right, 4 button 1 (brake), 5 button 2 (accelerate))
; and bit 6 the pause button (P):
;   joystick 0      directions, fire accelerate (row 9 bit 4, the one
;                   button joysticks have), second fire (bit 5) brake
;   cursor keys     directions (up and down: the gears)
;   space           accelerate, Z brake, P pause
keys_read:
        ld bc,#F40E                 ; PSG register 14 (the keyboard row)
        out (c),c
        ld bc,#F6C0                 ; ... selected
        out (c),c
        ld bc,#F600
        out (c),c
        ld bc,#F792                 ; PPI port A as input
        out (c),c
        ld bc,#F649                 ; row 9: joystick 0, its directions the
        out (c),c                   ; pad's bits, its fires swapped
        ld b,#F4
        in a,(c)
        cpl                         ; 1: pressed
        and #3F
        ld e,a                      ; e = the pad bits pressed
        and #30
        jp pe,keys_fire             ; (both or neither: as they are)
        ld a,e
        xor #30
        ld e,a
keys_fire:
        ld hl,keys_rows
keys_row:
        ld a,(hl)                   ; the row's select (0: done)
        inc hl
        or a
        jr z,keys_done
        ld b,#F6                    ; read it
        out (c),a
        ld b,#F4
        in a,(c)
        cpl                         ; 1: pressed
        ld d,a
keys_bit:
        ld a,(hl)                   ; key bit mask (0: next row)
        inc hl
        or a
        jr z,keys_row
        and d
        ld a,(hl)                   ; the pad bit
        inc hl
        jr z,keys_bit
        or e
        ld e,a
        jr keys_bit
keys_done:
        ld bc,#F782                 ; PPI port A as output again
        out (c),c
        ld bc,#F600
        out (c),c
        ld a,e
        ret

str_next:       dw 0                ; the queue's next job
str_entry:      dw 0                ; the job's entry
str_left:       db 0                ; calls left in its plane
s_ptr:          dw 0                ; the job's part being read (S: disc_job.asm)
s_n:            db 0                ; its parts not in the image yet
gfx_src:        dw 0
gfx_dst:        dw 0

gfx_code_end:
        assert GFX_PHYS+gfx_code_end-gfx_start <= #8F80     ; (the tail at &8F80)
        org gfx_code_end,GFX_PHYS2      ; (on in C6; in the image, the next gap)
gfx_data:
        include "gfx_data.asm"
gfx_buf:                            ; a part's ZX0 bytes, as read
gfx_end:
        assert SIGN_STEP == 128 && ENDING_STEP == 80    ; (gfx_sign's, gfx_ending's steps)
        assert gfx_buf+GFX_ZMAX <= SND_BASE
        assert HR_BUF <= 512                ; (hr.asm hr_load's: SECTOR_BUF's)
        assert GFX_PHYS2+gfx_end-gfx_data <= #9780
