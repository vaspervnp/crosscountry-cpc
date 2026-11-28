; (disc_job.asm's, here for room) the next part; X asked; the race's song

; J_START: the next part: S's, else H's (gfx_buf free), else X's (rec_b)
job_start:
        ld hl,s_on
        ld a,(hl)
        or a
        jr z,job_start_h            ; (S: from s_hdr; s_on 0 at its end)
        ld hl,s_hdr
        jr job_start_buf
job_start_h:
        ld a,(s_ready)
        or a
        jr nz,job_start_x
        ld a,(h_on)
        or a
        jr z,job_start_x
        ld a,(job_part)             ; H: its part's GFX_HZ_C5 header (C5)
        ld e,a
        add a,a
        add a,e
        add a,a
        ld e,a
        ld d,0
        ld hl,(job_ptr)
        add hl,de
        xor a
job_start_buf:                      ; (a: the lane; hl -> its header: C5 paged)
        ld (job_lane),a
        ld a,(frames)               ; (its start: s_ask_go)
        ld (job_t0),a
        ld bc,#7F00|CAR_CFG
        out (c),c
        ld de,job_sec               ; sector, track, bytes, skipped
        ld bc,6
        ldir
        ld bc,(ram_cfg)
        out (c),c
        ld hl,gfx_buf
        ld (job_dst),hl
        ld a,GFX_CFG
        ld (job_cfg),a
        jp job_find
job_start_x:
        ld hl,rec_b
        ld a,(hl)
        or a
        jr nz,job_start_rec
        ld a,(h_on)                 ; (H asked, gfx_buf S's till s_take: on,
        ld (job_on),a               ; J_START again; else nothing: 0)
        jp job_out
job_start_rec:
        ld de,job_sec               ; (sector, track, bytes, -, place, bank)
        ld bc,9
        ldir
        ld a,2
        ld (job_lane),a
        jp job_find

; X asked (base 1, the core, the interrupt): bc bytes from track d, sector
; e on to hl in rec_new's bank (rec_new + 1: what its end leaves); rec_b's
; read before given up (from its start: J_START)
rec_b_ask:
        call disc_hold
        xor a                       ; (a set's parts no longer from LISTS_C4:
        ld (s_ahead+1),a            ; s_ask_go; nor its horizon: hz_more)
        ld (hz_k),a
        ld (rec_b+6),hl
        ld (rec_b+2),bc
        ld a,d
        ld (rec_b+1),a
        ld hl,(rec_new)
        ld (rec_b+8),hl
        ld a,l
        call rec_flag               ; (none there meanwhile)
        ld (hl),#FE
        inc hl
        ld (hl),#FE
        ld a,(job_lane)
        cp 2
        jr nz,rec_b_ask_on
        xor a
        ld (job_phase),a
rec_b_ask_on:
        ld a,e
        ld (rec_b),a
        ld (job_on),a               ; (not 0: on)
rec_b_asked:                        ; (tools/native/disc_test.py: X asked)
        jp disc_free

; (job_part_done's, a = 0: H all read) the race's song next, if asked
; (song_want: flow.asm flow_race), into the sound's slot (X)
job_h_end:
        ld (h_on),a
        ld hl,song_want
        ld a,(hl)
        ld (hl),#FF
        cp 3
        jr nc,job_h_end_on          ; (none)
        ld hl,snd_loaded
        cp (hl)
        jr z,job_h_end_on           ; (in the slot already)
        ld h,a
        ld l,SOUND_CFG
        ld (rec_new),hl
        add a,SOUND_TRACK+1
        ld d,a
        ld e,#C1
        ld hl,SND_SLOT
        ld bc,SND_SLOT_SIZE
        call rec_b_ask
job_h_end_on:
        xor a
        jp job_phase_out

; (disc_hold's: disc_job_hi.asm job_seek's; bc kept there) the seek to
; its end (sense interrupt status), disc_track where it ended (its PCN)
job_seek_end:
        ld a,8
        call disc_out
        call disc_in                ; ST0
        cp #80
        jr z,job_seek_end           ; (nothing yet)
        ld b,a
        call disc_in                ; PCN
        bit 5,b
        jr z,job_seek_end           ; (not a seek's end: again)
        ld (disc_track),a
        ret

; (job_ticks') X's next sector: where it is kept (rec_b: taken up there
; again from J_START when put back, an S asked: s_ask_go)
job_x_next:
        ld hl,job_sec               ; (sector, track, bytes left, -, place:
        ld de,rec_b                 ; rec_b's order, disc_job_low.asm)
        ld bc,8
        ldir
        jp job_find

; (gfx.asm s_ask's, start.asm, here for room) the part asked, S first: X's
; read put back (taken up from where it is: job_x_next), the park's seek,
; a horizon's part begun less than 2 frames before (its seek, its first
; READ IDs: little lost); one further on, or at its ticks (its sector
; next), on to its end, no hold (its READ ID, its ticks not lost), then S.
; s_on first: job_start takes S from then on (a lane changing meanwhile:
; an S put back at worst, from its start again).  A set read ahead at its
; fork (tile_script: s_ahead, its block's next part in C4), none of this:
; its part from there into gfx_buf at once, as one the reader read (s_ready:
; unpacked at the streamer's next call, gfx.asm s_take; a part a call)
s_ask_go:
s_ahead         equ $+1
        ld hl,0                     ; (0: none; tile_script; none
        inc h                       ; after the next X asked, rec_b_ask, and
        dec h                       ; a gfx_load, gfx_none)
        jr nz,s_ask_ahead
        ld a,1
        ld (s_on),a
        ld (job_on),a
        ld a,(job_lane)
        or a
        jr nz,s_ask_back            ; (X, the park)
        ld a,(job_phase)
        cp J_TICKS
        ret z                       ; (H: its sector next)
        ld a,(frames)
        ld hl,job_t0
        sub (hl)
        cp 2
        ret nc                      ; (H: 2 frames on or more)
s_ask_back:
        call disc_hold
        xor a
        ld (job_phase),a
        jp disc_free
s_ask_ahead:                        ; (C6 paged, bc: its ZX0 bytes, s_ask's:
        ld de,gfx_buf               ; GFX_ZMAX at most, 512 at a time)
s_ask_ahead_n:
        push bc
        ld a,b
        cp 2
        jr c,s_ask_ahead_1
        ld bc,512
s_ask_ahead_1:
        push bc
        push de
        ld de,SECTOR_BUF
        call fetch4                 ; (C4's to SECTOR_BUF, C6 again: hl on)
        pop de
        pop bc
        push hl
        ld hl,SECTOR_BUF
        push bc
        ldir                        ; (to gfx_buf: de on)
        pop bc
        pop hl
        ex (sp),hl                  ; (the bytes left)
        or a
        sbc hl,bc
        ld b,h
        ld c,l
        pop hl
        jr nz,s_ask_ahead_n
        ld (s_ahead),hl
        ld (s_hdr+4),bc             ; (none before it there)
s_ask_ahead_got:                    ; (tools/native/disc_test.py: Sa)
        ld a,1
        ld (s_ready),a
        ret

; (sprites.asm's, here for room) tile_script: a = the set.  A stage's set read
; ahead at its fork (fork_ahead: the set | #80 in ahead_st, its block in
; LISTS_C4; no horizon being read, as ever there): its parts as they are
; asked (s_ahead: ahead_at, past the horizon's; s_ask_go), and its horizon
; a part a picture from the one after the pick's (hz_more: hz_k 1, its magic
; cleared now as hz_stage's; hz_stage none to read then, hz_have), not from
; the disc
tile_script:
        push af
        push hl
        or #80
        ld hl,ahead_st
        cp (hl)
        ld hl,0
        ld (s_ahead),hl
        ld (ahead_ask),hl           ; (and hz_have: none)
        jr nz,tile_script_set
        ld a,(h_on)
        or a
        jr nz,tile_script_set
        dec a
        ld (hz_have),a
        ld hl,(ahead_at)
        ld (s_ahead),hl
        ld hl,LISTS_C4
        ld (hz_ptr),hl
        ld a,1
        ld (hz_k),a
        xor a
        ld (HZ_MAGIC),a
        ld (GATE_MAGIC),a
tile_script_set:
        pop hl
        pop af
        call gfx_call
        dw gfx_set
; (sprites.asm's stage_gfx, vdp_planar's and the flow's unpacks, gfx.asm
; gfx_load) as gfx_call, no set's parts nor horizon from LISTS_C4 after
; it: those of tile_script alone
gfx_none:
        push af
        xor a
        ld (s_ahead+1),a
        ld (hz_k),a
        pop af
        jp gfx_call
ahead_ask:      db 0                ; (fork_ahead's: the stage asked, 0 none)
hz_have:        db 0                ; (tile_script's: the horizon from its block,
                                    ; hz_stage's none to read)
ahead_at:       dw 0                ; (fork_ahead's: the set's parts in LISTS_C4)

; (sprites.asm's, here for room; gfx.asm's before the sets kept in RAM)
; stage_objects's: a = the stage, its horizon (src/native/horizon.asm) from the
; disc into screen A's tails: 3 reads (GFX_HZ_C5: per stage sector, track,
; bytes, bytes before its own) of 2, 2 and 4 ZX0 streams (tools/native/
; horizon.py), to T6, T4, T0; the registers kept
hz_stage:
        push hl
        push de
        push af
        ld hl,hz_have               ; (in from its block already: tile_script)
        ld a,(hl)
        ld (hl),0
        or a
        jr nz,hz_stage_out
        pop af
        push af
        ld l,a                      ; (18 bytes a stage)
        ld h,0
        add hl,hl
        ld e,l
        ld d,h
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,de
        ld de,GFX_HZ_C5
        add hl,de
        call disc_hold              ; (a read going: to its end, base 0's
        ld (job_ptr),hl             ; disc_job.asm), then this one, by the
        xor a                       ; interrupt; none shown meanwhile (nor a
        ld (hz_k),a                 ; block's: hz_more)
        ld (job_part),a
        ld (job_phase),a
        ld (HZ_MAGIC),a
        ld (GATE_MAGIC),a
        inc a
        ld (h_on),a
        ld (job_on),a
        call disc_free
hz_stage_out:                       ; (tools/native/disc_test.py: none in)
        pop af
        pop de
        pop hl
        ret

; course.asm stage_fork's (sg_fork: a = v_fork, 3 on) to stage_next:
; while it is 3 (the fork's way chosen, v_fork_way; till the stage pick) the
; next stage (sg_pick's; none at the goal's fork, level 4) read ahead, its
; block (gfx.py AHEAD_C5: per stage its sector, track, bytes; its
; horizon's parts and its set's, ZX0) into C4's LISTS_C4 by X, its set |
; #80 in ahead_st at its end (tile_script); asked again if the way changes
; (the flows' routes, poked); the lists ahead at its
; checkpoint after it there (lists_ahead: its parts all in by then, its
; jobs ~1 s on, the checkpoint ~9 s; one asked before them: from the disc,
; rec_b_ask)
fork_next:
        cp 4
        jp nc,sg_next
        push af
        call fork_ahead
        pop af
        jp sg_next
fork_ahead:
        ld a,(v_level)
        inc a
        cp 5
        ret nc
        ld hl,v_fork_way
        add a,(hl)
        ld l,v_stage&#FF
        add a,(hl)
        and #0F
        ld hl,ahead_ask             ; (asked: not again; none, tile_script)
        cp (hl)
        ret z
        ld (hl),a
        ld l,a
        add a,AHEAD_SET|#80
        push af
        ld h,0
        add hl,hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,de                   ; (6 bytes a stage)
        ld de,AHEAD_C5
        add hl,de
        ld bc,#7F00|CAR_CFG
        ld (ram_cfg),bc
        out (c),c
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld (ahead_at),hl
        ld a,#C0                    ; (base 1 again: the logic's)
        ld (ram_cfg),a
        push bc
        ld bc,#7FC0
        out (c),c
        pop bc
        pop af
        jp lists_ask

; (core.asm's, here for room)
; stage.asm stage_step's (the checkpoint's: a = v_stage, the next
; stage): its lists ahead into C4 (LISTS_C4, gfx.py: their own), by X
lists_ahead:
        push af
        call stage_block
        ld d,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        pop af
        jp lists_ask

; (the reader's, here for room) hl -> a byte not 0 while its read goes on
; (X's rec_b): till then, the clock held (the interrupts on meanwhile: the
; reader goes on; then as they were)
job_wait:
        push af
        push bc
        ld a,i                      ; (P/V: IFF2; an interrupt taken in it
        jp pe,job_wait_ei           ; clears it, the NMOS Z80's: again)
        ld a,i
job_wait_ei:
        push af
        ld bc,job_hold
        ld a,(bc)
        set 7,a
        ld (bc),a
        ei
job_wait_on:
        ld a,(hl)
        or a
        jr nz,job_wait_on
        ld a,(bc)
        res 7,a
        ld (bc),a
        pop af
        jp pe,job_wait_out
        di
job_wait_out:
        pop bc
        pop af
        ret
; (fdc.asm's, here for room: base 0 before v_sat full)
; a to the controller
disc_out:
        push bc
        ld bc,FDC_MSR
        push af
disc_out_wait:
        in a,(c)
        add a,a                     ; RQM
        jr nc,disc_out_wait
        add a,a                     ; DIO: it has something to say first
        jr c,disc_out_wait
        pop af
        inc c
        out (c),a
        pop bc
        ret
job_x_end:
