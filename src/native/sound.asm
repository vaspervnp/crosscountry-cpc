; The sound: Cross Country's own driver, in
; bank C6 from SND_BASE (the core loads it from the disc: core.asm init),
; with its music and effects (compiled by tools/native/music.py, through
; tools/native/sound.py: sound_data.asm; the big songs, $81-$83 and again
; $8E-$90, take turns in the slot at SND_SLOT, from the disc: core.asm
; sound_load). The interrupt ticks it ~48-60 times a second (sprites.asm
; snd_irq), the game's commands handed over. tools/native/ay_model.py is it
; in Python: the AY's registers the same after every tick
; (tools/native/sound_test.py).
;
; Seven slots, in this order each tick: 0-3 the music's A, B, C and its
; drums, 4-6 the effects'. A slot on counts down to its next read (its
; bytes up to a note, a rest or a hit: ay_model.py tells them), steps its
; envelope, vibrato and glide, and gives the AY's image its period (a fine
; period, the SN76489's 3.58 MHz / 32, made the AY's when it changes) and
; its attenuation, unless muted (an effect has the music's channel: the
; slot goes on in time, unheard); the last in order wins. Then the AY:
; the volumes 15 - the attenuations, the noise on the quietest tone
; channel (its tone off), only the registers that changed written.

        include "sound_slot.asm"

; a slot, its bytes (those a tick takes first, in order: hl's)
S_COUNT         equ 0           ; ticks to its next read (its high byte less 1
                                ; while the low's 0)
S_ENVRUN        equ 2           ; ticks its envelope's value has left (0: none,
                                ; or the last: env_held's again every 256 ticks)
S_FX            equ 3           ; bit 0 a vibrato, 1 a glide (2: its sizes
                                ; to take, at its first step)
S_FLAGS         equ 4           ; 7 on, 6 held (the countdown), 5 silent (its
                                ; last a rest, or none since a reset: kept by
                                ; an effect's load), 4 a glide down, 2 muted,
                                ; 1-0 its kind
S_PATT          equ 5           ; where its attenuation goes (snd_att's)
S_ATT           equ 7           ; its attenuation
S_PPER          equ 8           ; where its AY period goes (ay_new's; the
S_OAY           equ 10          ; drums': snd_spare), its AY period
S_OUT           equ 12          ; its channel: 0-2 tone A-C, 3 the noise
S_TEMPO         equ 13          ; ticks a step
S_PTR           equ 14          ; its next byte
S_TR            equ 16          ; its transposition
S_LEN           equ 17          ; a note's ticks (the last's)
S_INSTS         equ 19          ; its instruments (5 bytes each)
S_DRUMS         equ 21          ; its drums (4 bytes each: a song's)
S_ENV           equ 23          ; its envelope (0: none)
S_ENVAT         equ 25          ; the envelope's byte now
S_ENVATT        equ 27          ; the envelope's value
S_VIB           equ 28          ; its vibrato (0: none)
S_VIBAT         equ 30          ; the vibrato's next byte
S_VIBVAL        equ 32          ; its value (signed)
S_VOL           equ 33          ; its volume (an attenuation)
S_FINE          equ 34          ; the note's fine period (0: a rest; a hit's
                                ; its drum)
S_GTO           equ 36          ; a glide's end, for the next note (0: none)
S_GVAL          equ 37          ; a glide: where it is,
S_GQ            equ 39          ; its step a tick, what's left over a tick
S_GR            equ 41          ; (added up in S_GACC: at S_GDEN, the note's
S_GACC          equ 43          ; ticks less 1, one more)
S_GDEN          equ 45
S_OFINE         equ 47          ; the fine period S_OAY is of
S_RSP           equ 49          ; the repeats' depth (S_RSTK: 3 bytes each, its
S_RSTK          equ 50          ; count and start), the calls on (S_CSTK: 4 bytes
S_CSP           equ 62          ; each, the return, the transposition, the
S_CSTK          equ 63          ; repeats' depth)
S_SIZE          equ 79
RSTK            equ 4           ; (tools/native/ay_model.py RSTK, CSTK)
CSTK            equ 4
K_TONE          equ 0
K_DRUMS         equ 1
K_NOISE         equ 2
READ_MAX        equ 32          ; bytes a read takes at most (past it: the slot stops)
COUNTDOWN       equ #86

        org SND_BASE
; a = the game's command (bit 7) or 0, d = 1: the sound reset first
snd_tick:
        jp snd_tick_go
; all quiet (a song loads)
snd_quiet:
        ld a,15
        ld (snd_att),a
        ld (snd_att+1),a
        ld (snd_att+2),a
        ld (snd_att+3),a
        jp ay_flush

snd_tick_go:
        dec d                           ; (d: snd_reset, 0 or 1)
        jr nz,snd_tick_cmd
        push af
        call snd_reset
        pop af
snd_tick_cmd:
        or a
        call m,snd_command
        ld a,(snd_slots+0*S_SIZE+S_FLAGS)       ; the slots in order, each on (bit 7)
        add a,a                                 ; and not held (6): one turned on
        jr nc,snd_tick_0                        ; earlier in the tick runs if it
        jp m,snd_tick_0                         ; comes later
        ld ix,snd_slots+0*S_SIZE
        ld hl,snd_slots+0*S_SIZE
        call slot_tick
snd_tick_0:
        ld a,(snd_slots+1*S_SIZE+S_FLAGS)
        add a,a
        jr nc,snd_tick_1
        jp m,snd_tick_1
        ld ix,snd_slots+1*S_SIZE
        ld hl,snd_slots+1*S_SIZE
        call slot_tick
snd_tick_1:
        ld a,(snd_slots+2*S_SIZE+S_FLAGS)
        add a,a
        jr nc,snd_tick_2
        jp m,snd_tick_2
        ld ix,snd_slots+2*S_SIZE
        ld hl,snd_slots+2*S_SIZE
        call slot_tick
snd_tick_2:
        ld a,(snd_slots+3*S_SIZE+S_FLAGS)
        add a,a
        jr nc,snd_tick_3
        jp m,snd_tick_3
        ld ix,snd_slots+3*S_SIZE
        ld hl,snd_slots+3*S_SIZE
        call slot_tick
snd_tick_3:
        ld a,(snd_slots+4*S_SIZE+S_FLAGS)
        add a,a
        jr nc,snd_tick_4
        jp m,snd_tick_4
        ld ix,snd_slots+4*S_SIZE
        ld hl,snd_slots+4*S_SIZE
        call slot_tick
snd_tick_4:
        ld a,(snd_slots+5*S_SIZE+S_FLAGS)
        add a,a
        jr nc,snd_tick_5
        jp m,snd_tick_5
        ld ix,snd_slots+5*S_SIZE
        ld hl,snd_slots+5*S_SIZE
        call slot_tick
snd_tick_5:
        ld a,(snd_slots+6*S_SIZE+S_FLAGS)
        add a,a
        jr nc,snd_tick_6
        jp m,snd_tick_6
        ld ix,snd_slots+6*S_SIZE
        ld hl,snd_slots+6*S_SIZE
        call slot_tick
snd_tick_6:
        ; fall through

; --- the AY from the image -------------------------------------------------------
ay_flush:
        ld a,(snd_noise)                ; the noise's period (0: tone C's, 31 at
        or a                            ; most: an effect's noise notes)
        jr nz,ay_noise_set
        ld hl,(ay_new+4)
        ld a,h
        or a
        ld a,31
        jr nz,ay_noise_set
        ld a,l
        cp 32
        jr c,ay_noise_set
        ld a,31
ay_noise_set:
        ld (ay_new+6),a
        ld a,(snd_att)                  ; volumes: 15 - the attenuation
        xor 15
        ld (ay_new+8),a
        ld a,(snd_att+1)
        xor 15
        ld (ay_new+9),a
        ld a,(snd_att+2)
        xor 15
        ld (ay_new+10),a
        ld a,#38                        ; the mixer: the tones on, no noise
        ld (ay_new+7),a
        ld a,(snd_att+3)                ; the noise heard?
        cp 15
        jr nc,ay_write_all
        xor 15
        ld c,a                          ; (its volume)
        ld hl,ay_new+8                  ; the quietest tone channel carries it
        ld b,0
        ld a,(hl)
        inc hl
        cp (hl)
        jr c,ay_q1
        jr z,ay_q1
        ld a,(hl)
        ld b,1
ay_q1:
        inc hl
        cp (hl)
        jr c,ay_q2
        jr z,ay_q2
        ld b,2
ay_q2:
        ld hl,ay_new+8
        ld e,b
        ld d,0
        add hl,de
        ld (hl),c
        ld a,1                          ; its tone off, its noise on
        inc b
ay_bit:
        dec b
        jr z,ay_bit_on
        add a,a
        jr ay_bit
ay_bit_on:
        ld c,a
        add a,a
        add a,a
        add a,a
        cpl
        and #38
        or c
        ld (ay_new+7),a
ay_write_all:                           ; the registers that changed
        ld a,(ay_new+0)
        ld hl,ay_old+0
        cp (hl)
        jr z,ay_same_0
        ld (hl),a
        ld c,0
        call ay_write
ay_same_0:
        ld a,(ay_new+1)
        ld hl,ay_old+1
        cp (hl)
        jr z,ay_same_1
        ld (hl),a
        ld c,1
        call ay_write
ay_same_1:
        ld a,(ay_new+2)
        ld hl,ay_old+2
        cp (hl)
        jr z,ay_same_2
        ld (hl),a
        ld c,2
        call ay_write
ay_same_2:
        ld a,(ay_new+3)
        ld hl,ay_old+3
        cp (hl)
        jr z,ay_same_3
        ld (hl),a
        ld c,3
        call ay_write
ay_same_3:
        ld a,(ay_new+4)
        ld hl,ay_old+4
        cp (hl)
        jr z,ay_same_4
        ld (hl),a
        ld c,4
        call ay_write
ay_same_4:
        ld a,(ay_new+5)
        ld hl,ay_old+5
        cp (hl)
        jr z,ay_same_5
        ld (hl),a
        ld c,5
        call ay_write
ay_same_5:
        ld a,(ay_new+6)
        ld hl,ay_old+6
        cp (hl)
        jr z,ay_same_6
        ld (hl),a
        ld c,6
        call ay_write
ay_same_6:
        ld a,(ay_new+7)
        ld hl,ay_old+7
        cp (hl)
        jr z,ay_same_7
        ld (hl),a
        ld c,7
        call ay_write
ay_same_7:
        ld a,(ay_new+8)
        ld hl,ay_old+8
        cp (hl)
        jr z,ay_same_8
        ld (hl),a
        ld c,8
        call ay_write
ay_same_8:
        ld a,(ay_new+9)
        ld hl,ay_old+9
        cp (hl)
        jr z,ay_same_9
        ld (hl),a
        ld c,9
        call ay_write
ay_same_9:
        ld a,(ay_new+10)
        ld hl,ay_old+10
        cp (hl)
        jr z,ay_same_10
        ld (hl),a
        ld c,10
        call ay_write
ay_same_10:
        ret

; AY register c = a (PPI port A, the PSG's control lines on port C)
ay_write:
        ld b,#F4
        out (c),c
        ld bc,#F6C0
        out (c),c
        ld bc,#F600
        out (c),c
        ld b,#F4
        out (c),a
        ld bc,#F680
        out (c),c
        ld bc,#F600
        out (c),c
        ret

; hl = a fine period -> the AY's, the nearest: (9p - p/16) / 16 rounded, in
; 16 bits; 1 at least (de, b not kept)
ay_period:
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,de                       ; 9p
        ld b,4
ay_period_16:
        srl d
        rr e
        djnz ay_period_16               ; p/16
        or a
        sbc hl,de
        ld b,4
ay_period_r:
        srl h
        rr l
        djnz ay_period_r
        jr nc,ay_period_1               ; (its last bit out: a half, up)
        inc hl
ay_period_1:
        ld a,h
        or l
        ret nz
        inc l                           ; (0: the highest, 1)
        ret

; --- a slot's tick (ix, hl: the slot) -------------------------------------------------------
slot_tick:
        dec (hl)                        ; its count
        jr z,slot_count
slot_steps:
        inc hl
        inc hl
        dec (hl)                        ; its envelope's value's ticks
        call z,env_next
        inc hl
        ld a,(hl)                       ; a vibrato, a glide
        or a
        jr nz,slot_fx
; hl at S_FX: its attenuation and period to the AY's image (unless muted; a
; rest silent)
slot_out:
        inc hl
        ld a,(hl)
        and #24
        jr nz,slot_quiet
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ldi
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ldi
        ldi
        ret
slot_quiet:
        and 4                           ; (muted: unheard)
        ret nz
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld a,15
        ld (de),a
        ret
slot_count:                             ; (its low byte 0: its high one's turn)
        inc hl
        ld a,(hl)
        or a
        jr z,slot_count_end
        dec (hl)
        dec hl
        jr slot_steps
slot_count_end:
        call slot_read                  ; (carry: its tick over)
        ret c
        push ix
        pop hl
        inc hl
        inc hl
        inc hl
        jr slot_out
slot_fx:
        push hl
        rra
        call c,vib_step
        bit 1,(ix+S_FX)
        call nz,glide_step
        call slot_period
        pop hl
        jr slot_out

; the period: the note's (its glide's), plus the vibrato's; its AY period
; made again only when it changed
slot_period:
        ld l,(ix+S_FINE)
        ld h,(ix+S_FINE+1)
        bit 1,(ix+S_FX)
        jr z,slot_period_on
        ld l,(ix+S_GVAL)
        ld h,(ix+S_GVAL+1)
slot_period_on:
        ld a,(ix+S_VIBVAL)
        ld e,a
        rla
        sbc a,a
        ld d,a
        add hl,de
        ld a,l
        cp (ix+S_OFINE)
        jr nz,slot_period_new
        ld a,h
        cp (ix+S_OFINE+1)
        ret z
slot_period_new:
        ld (ix+S_OFINE),l
        ld (ix+S_OFINE+1),h
        call ay_period
        ld (ix+S_OAY),l
        ld (ix+S_OAY+1),h
        ret

; the attenuation: the volume plus the envelope's value (15 at most)
slot_att:
        ld a,(ix+S_VOL)
        ld c,(ix+S_ENV+1)
        inc c
        dec c
        jr z,slot_att_set
        add a,(ix+S_ENVATT)
        cp 15
        jr c,slot_att_set
        ld a,15
slot_att_set:
        ld (ix+S_ATT),a
        ret

; a = a channel, c = its attenuation (snd_att's)
slot_att_put:
        ld hl,snd_att
        ld e,a
        ld d,0
        add hl,de
        ld (hl),c
        ret

; the envelope's value's ticks over: its next byte (hl kept)
env_next:
        push hl
        ld a,(ix+S_ENV+1)
        or a
        jr z,env_next_none              ; (none: every 256 ticks, nothing)
        ld l,(ix+S_ENVAT)
        ld h,(ix+S_ENVAT+1)
        inc hl
        call env_load
        call slot_att
env_next_none:
        pop hl
        ret

; hl: the envelope's byte to take: (n - 1) << 4 | a, attenuation a for n
; ticks; $F0 silent for good, $F1 the last held, $F2 k on from byte k
env_load:
        ld a,(hl)
        cp #F2
        jr nz,env_load_on
        inc hl
        ld a,(hl)
        ld l,(ix+S_ENV)
        ld h,(ix+S_ENV+1)
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        ld a,(hl)
env_load_on:
        cp #F0
        jr nc,env_end
        ld (ix+S_ENVAT),l
        ld (ix+S_ENVAT+1),h
        ld c,a
        and 15
        ld (ix+S_ENVATT),a
        ld a,c
        rrca
        rrca
        rrca
        rrca
        and 15
        inc a
        ld (ix+S_ENVRUN),a
        ret
env_end:                                ; (silent, or the last held: for good,
        ld hl,env_held-1                ; env_held taken again every 256 ticks)
        ld (ix+S_ENVAT),l
        ld (ix+S_ENVAT+1),h
        ld (ix+S_ENVRUN),0
        ret nz
        ld (ix+S_ENVATT),15
        ret
env_held:       db #F1

; the vibrato a tick on: its value a byte ($80: the last held; $81 k: on from
; byte k)
vib_step:
        ld l,(ix+S_VIBAT)
        ld h,(ix+S_VIBAT+1)
        ld a,(hl)
        cp #80
        ret z
        cp #81
        jr nz,vib_value
        inc hl
        ld a,(hl)
        ld l,(ix+S_VIB)
        ld h,(ix+S_VIB+1)
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        ld a,(hl)
vib_value:
        ld (ix+S_VIBVAL),a
        inc hl
        ld (ix+S_VIBAT),l
        ld (ix+S_VIBAT+1),h
        ret

; the glide a tick on: its step, and one more each time what's left over
; adds up to the note's ticks less 1 (so d * t / (n - 1), rounded down)
glide_step:
        bit 2,(ix+S_FX)
        call nz,glide_start             ; (its first: its sizes)
        ld l,(ix+S_GACC)
        ld h,(ix+S_GACC+1)
        ld e,(ix+S_GR)
        ld d,(ix+S_GR+1)
        add hl,de
        ld e,(ix+S_GDEN)
        ld d,(ix+S_GDEN+1)
        ld bc,1
        or a
        sbc hl,de
        jr nc,glide_over
        add hl,de
        dec c
glide_over:
        ld (ix+S_GACC),l
        ld (ix+S_GACC+1),h
        ld l,(ix+S_GQ)
        ld h,(ix+S_GQ+1)
        add hl,bc
        ex de,hl
        ld l,(ix+S_GVAL)
        ld h,(ix+S_GVAL+1)
        bit 4,(ix+S_FLAGS)
        jr nz,glide_down
        add hl,de
        jr glide_at
glide_down:
        or a
        sbc hl,de
glide_at:
        ld (ix+S_GVAL),l
        ld (ix+S_GVAL+1),h
        ret

; --- a command (a: #80-#FF): a song (the slots reset), an effect, the reset ----------
snd_command:
        cp #91
        jp nc,snd_reset                 ; ($91 up: the reset)
        sub #81
        ret c                           ; (#80: none)
        ld c,a
        ld b,0
        ld hl,snd_cmds
        add hl,bc
        add hl,bc
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld a,d
        or e
        ret z                           ; (none: $8B)
        ld a,c
        cp 4
        jr c,snd_song                   ; ($81-$84)
        cp #8E-#81
        jp c,snd_effect                 ; ($85-$8D; $8E-$90 the race's songs again)

; de = a song's header (its tempo, instruments, drums, its channels' data and
; transpositions), c = the command less #81: its four channels in slots 0-3
; ($8E-$90: channel A past its countdown)
snd_song:
        push de
        push bc
        call snd_reset
        pop bc
        pop hl
        ld a,c
        cp #8E-#81
        sbc a,a
        inc a
        ld c,a                          ; (1: the title's)
        ld ix,snd_slots
        ld b,0
snd_song_ch:
        push hl
        ld a,b
        add a,a
        add a,5
        ld e,a
        ld d,0
        add hl,de
        ld e,(hl)                       ; its data (0: none)
        inc hl
        ld d,(hl)
        ld a,d
        or e
        jr z,snd_song_next
        ld a,b
        or a
        jr nz,snd_song_at
        ld a,e
        add a,c
        ld e,a
        adc a,d
        sub e
        ld d,a
snd_song_at:
        ld (ix+S_PTR),e
        ld (ix+S_PTR+1),d
        ld a,b
        cp 3
        ld a,#A0|K_TONE                 ; (on, silent: after the reset)
        jr nz,snd_song_kind
        ld a,#A0|K_DRUMS
snd_song_kind:
        ld (ix+S_FLAGS),a
        ld a,b
        call slot_out_at
        pop hl
        push hl
        ld a,(hl)
        ld (ix+S_TEMPO),a
        inc hl
        ld a,(hl)
        ld (ix+S_INSTS),a
        inc hl
        ld a,(hl)
        ld (ix+S_INSTS+1),a
        inc hl
        ld a,(hl)
        ld (ix+S_DRUMS),a
        inc hl
        ld a,(hl)
        ld (ix+S_DRUMS+1),a
        ld a,b
        add a,13-4
        ld e,a
        ld d,0
        add hl,de
        ld a,(hl)
        ld (ix+S_TR),a
        ld (ix+S_ENV+1),d               ; (no envelope, vibrato; silent: its
        ld (ix+S_VIB+1),d               ; first instrument sets them)
        ld (ix+S_VOL),15
        call slot_new
snd_song_next:
        pop hl
        ld de,S_SIZE
        add ix,de
        inc b
        ld a,b
        cp 4
        jr nz,snd_song_ch
        ret

; the slots off (their repeats' counts none, silent: a length alone first a
; rest), the four silent (the AY's periods and the noise's as they are)
snd_reset:
        ld ix,snd_slots
        ld de,S_SIZE
        ld b,7
snd_reset_one:
        ld (ix+S_FLAGS),#20
        xor a
        ld (ix+S_RSTK),a
        ld (ix+S_RSTK+3),a
        ld (ix+S_RSTK+6),a
        ld (ix+S_RSTK+9),a
        add ix,de
        djnz snd_reset_one
        ld a,15
        ld (snd_att),a
        ld (snd_att+1),a
        ld (snd_att+2),a
        ld (snd_att+3),a
        ret

; de = an effect's header: its first slot, its channels; the music's
; channels it mutes, unmutes and silences (A 1, B 2, C 4, N 8), the noise's
; period 9 (bit 0); its tempo, its instruments (the set's); per channel its
; output, data, transposition, instrument ($FF none), volume
snd_effect:
        ex de,hl
        ld a,(hl)                       ; its first slot
        inc hl
        ld ix,snd_slots
        ld de,S_SIZE
        or a
        jr z,snd_effect_at
snd_effect_slot:
        add ix,de
        dec a
        jr nz,snd_effect_slot
snd_effect_at:
        ld b,(hl)                       ; its channels
        inc hl
        ld a,(hl)                       ; the music's muted (a bit at a time while
        inc hl                          ; any are left)
        push hl
        ld hl,snd_slots+S_FLAGS
snd_effect_mute:
        srl a
        jr nc,snd_effect_mute_no
        set 2,(hl)
snd_effect_mute_no:
        add hl,de
        jr nz,snd_effect_mute
        pop hl
        ld a,(hl)                       ; unmuted
        inc hl
        push hl
        ld hl,snd_slots+S_FLAGS
snd_effect_unmute:
        srl a
        jr nc,snd_effect_unmute_no
        res 2,(hl)
snd_effect_unmute_no:
        add hl,de
        jr nz,snd_effect_unmute
        pop hl
        ld a,(hl)                       ; silenced
        inc hl
        push hl
        ld hl,snd_att
snd_effect_silence:
        srl a
        jr nc,snd_effect_silence_no
        ld (hl),15
snd_effect_silence_no:
        inc hl
        jr nz,snd_effect_silence
        pop hl
        ld a,(hl)                       ; the noise's period 9
        inc hl
        rra
        jr nc,snd_effect_nine
        ld a,9
        ld (snd_noise),a
snd_effect_nine:
        ld c,(hl)                       ; its tempo
        inc hl
        ld e,(hl)                       ; its instruments
        inc hl
        ld d,(hl)
        inc hl
snd_effect_ch:
        ld (ix+S_TEMPO),c
        ld (ix+S_INSTS),e
        ld (ix+S_INSTS+1),d
        ld a,(hl)                       ; its output
        inc hl
        push af
        cp 3
        ld a,#80|K_TONE
        jr nz,snd_effect_kind
        ld a,#80|K_NOISE
snd_effect_kind:
        xor (ix+S_FLAGS)                ; (on, unmuted, no glide; silent as it
        and #DF                         ; was: its last a rest, a length alone
        xor (ix+S_FLAGS)                ; first a rest again)
        ld (ix+S_FLAGS),a
        pop af
        push hl
        push de
        call slot_out_at
        pop de
        pop hl
        ld a,(hl)
        ld (ix+S_PTR),a
        inc hl
        ld a,(hl)
        ld (ix+S_PTR+1),a
        inc hl
        ld a,(hl)
        ld (ix+S_TR),a
        inc hl
        ld a,(hl)                       ; its instrument
        inc hl
        push hl
        push de
        push bc
        ld (ix+S_ENV+1),0
        ld (ix+S_VIB+1),0
        inc a
        jr z,snd_effect_none            ; ($FF: none)
        dec a
        call inst_at
        call inst_set
snd_effect_none:
        pop bc
        pop de
        pop hl
        ld a,(hl)                       ; its volume
        inc hl
        ld (ix+S_VOL),a
        call slot_new
        push de
        ld de,S_SIZE
        add ix,de
        pop de
        djnz snd_effect_ch
        ret

; a = a slot's channel (0-2 tone A-C, 3 the noise: the drums', or the
; noise notes' which are tone C's period): where its
; attenuation and period go
slot_out_at:
        ld (ix+S_OUT),a
        ld e,a
        ld d,0
        ld hl,snd_att
        add hl,de
        ld (ix+S_PATT),l
        ld (ix+S_PATT+1),h
        ld hl,snd_spare
        bit 0,(ix+S_FLAGS)              ; (the drums: none)
        jr nz,slot_out_per
        cp 3
        jr c,slot_out_tone
        ld e,2
slot_out_tone:
        ld hl,ay_new
        add hl,de
        add hl,de
slot_out_per:
        ld (ix+S_PPER),l
        ld (ix+S_PPER+1),h
        ret

; a slot loaded: its first read at its next turn, no repeats, calls, glide
slot_new:
        ld (ix+S_COUNT),1
        ld (ix+S_COUNT+1),0
        xor a                           ; (the repeats' counts kept: an effect
        ld (ix+S_RSP),a                 ; again goes on with the count it
        ld (ix+S_CSP),a                 ; left)
        ld (ix+S_GTO),a
        ret

; a = an instrument, de = the instruments -> hl at it (5 bytes each)
inst_at:
        ld l,a
        ld h,0
        ld c,l
        ld b,h
        add hl,hl
        add hl,hl
        add hl,bc
        add hl,de
        ret

; hl at an instrument: its envelope and vibrato (its volume: hl at it)
inst_set:
        ld a,(hl)
        ld (ix+S_ENV),a
        inc hl
        ld a,(hl)
        ld (ix+S_ENV+1),a
        inc hl
        ld a,(hl)
        ld (ix+S_VIB),a
        inc hl
        ld a,(hl)
        ld (ix+S_VIB+1),a
        inc hl
        ret

; --- a read: its bytes up to a note, a rest or a hit ----------------------------------
; -> carry: the slot's tick over (it ended; held for the countdown; garbage)
slot_read:
        ld l,(ix+S_PTR)
        ld h,(ix+S_PTR+1)
        ld b,READ_MAX
read_byte:
        ld a,(hl)
        inc hl
        cp #80
        jr c,read_len
        cp #E0
        jr c,read_event
        cp #F0
        jr c,read_inst
        sub #F0
        cp read_cmds_n
        jr nc,read_stop
        add a,a
        ld e,a
        ld d,0
        push hl
        ld hl,read_cmds
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        pop hl
        push de
        ret                             ; (its command: on to read_more, or the end)
read_more:
        djnz read_byte
read_stop:                              ; (garbage, or a read too long: off)
        res 7,(ix+S_FLAGS)
        scf
        ret

read_inst:                              ; $E0-$EF: an instrument (its envelope,
        and 15                          ; vibrato, volume)
        push hl
        ld e,(ix+S_INSTS)
        ld d,(ix+S_INSTS+1)
        push bc
        call inst_at
        call inst_set
        pop bc
        ld a,(hl)
        ld (ix+S_VOL),a
        pop hl
        jr read_more

read_len:                               ; a length alone: the last again (a
        or a                            ; hit: its drum's again)
        jr z,read_stop
        call slot_len
        ld a,(ix+S_FLAGS)
        and #20|3
        dec a                           ; (K_DRUMS, not silent)
        jr nz,read_go
        ld c,(ix+S_FINE)
        call hit_set
        jr read_go

read_event:                             ; $80 a rest, $81-$DF a note, a hit
        sub #80
        jr z,read_rest
        ld c,a
        res 5,(ix+S_FLAGS)              ; (not silent)
        ld a,(ix+S_FLAGS)
        and 3
        jr z,read_note_tone
        dec a
        jr z,read_hit
        ld e,c                          ; (the noise's notes: a fine period)
        ld d,0
        jr read_note
read_note_tone:
        ld a,c                          ; (the period table's, transposed)
        add a,(ix+S_TR)
        push hl
        ld l,a
        ld h,0
        add hl,hl
        ld de,snd_periods
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        pop hl
read_note:
        ld (ix+S_FINE),e
        ld (ix+S_FINE+1),d
        jr read_ev_len
read_hit:                               ; (c: the song's drum)
        ld (ix+S_FINE),c
        ld (ix+S_FINE+1),0
        call hit_set
        jr read_ev_len
read_rest:
        ld (ix+S_FINE),a
        ld (ix+S_FINE+1),a
        set 5,(ix+S_FLAGS)              ; (silent; a length alone keeps it)
read_ev_len:
        ld a,(hl)                       ; its length, if one follows (else the last)
        dec a
        cp #7F
        jr nc,read_go
        inc a
        inc hl
        call slot_len
read_go:
        ld (ix+S_PTR),l
        ld (ix+S_PTR+1),h
        ld a,(ix+S_LEN)                 ; its ticks: the count (its high byte less
        ld (ix+S_COUNT),a               ; 1 if the low's 0)
        cp 1
        ld a,(ix+S_LEN+1)
        sbc a,0
        ld (ix+S_COUNT+1),a
        ld (ix+S_FX),0
        ld a,(ix+S_GTO)                 ; the glide: on for a note with an end
        or a
        call nz,glide_pend
        ld (ix+S_ENVRUN),0              ; the envelope and the vibrato from their
        ld l,(ix+S_ENV)                 ; start
        ld h,(ix+S_ENV+1)
        ld a,h
        or a
        call nz,env_load
        call slot_att
        ld (ix+S_VIBVAL),0
        ld l,(ix+S_VIB)
        ld h,(ix+S_VIB+1)
        ld a,h
        or a
        jr z,read_go_period
        set 0,(ix+S_FX)
        ld (ix+S_VIBAT),l
        ld (ix+S_VIBAT+1),h
        call vib_step
read_go_period:
        ld a,(ix+S_FLAGS)               ; (a note, not a hit: its AY period)
        bit 5,a
        jr nz,read_go_end
        and 3
        cp K_DRUMS
        call nz,slot_period
read_go_end:
        or a
        ret

; c = a drum: its envelope, its volume, its noise's period (1-31: a 0
; would be tone C's, as $F3 0's; music.py asserts none is written) (not
; while muted, nor while an effect's noise plays: slot 6 on and of the
; noise's kind, where every effect's N is: music.py asserts it) (hl, b kept)
hit_set:
        push hl
        ld l,c
        dec l
        ld h,0
        add hl,hl
        add hl,hl
        ld e,(ix+S_DRUMS)
        ld d,(ix+S_DRUMS+1)
        add hl,de
        ld a,(hl)
        ld (ix+S_ENV),a
        inc hl
        ld a,(hl)
        ld (ix+S_ENV+1),a
        inc hl
        ld a,(hl)
        ld (ix+S_VOL),a
        inc hl
        bit 2,(ix+S_FLAGS)
        jr nz,hit_set_end
        ld a,(snd_slots+6*S_SIZE+S_FLAGS)
        and #80|K_NOISE
        cp #80|K_NOISE
        jr z,hit_set_end
        ld a,(hl)
        ld (snd_noise),a
hit_set_end:
        pop hl
        ret

; a = steps -> S_LEN: a x the tempo (hl, b kept)
slot_len:
        ld c,a
        ld e,(ix+S_TEMPO)
        dec a
        jr z,slot_len_e                 ; (a step: the tempo)
        ld a,e
        dec a
        jr nz,slot_len_mul
        ld e,c                          ; (a tempo of 1: the steps)
slot_len_e:
        ld (ix+S_LEN),e
        ld (ix+S_LEN+1),0
        ret
slot_len_mul:
        push hl
        ld hl,0
        ld d,l
slot_len_bit:
        srl c
        jr nc,slot_len_no
        add hl,de
slot_len_no:
        ex de,hl                        ; (the tempo doubled, the flags srl's)
        add hl,hl
        ex de,hl
        jr nz,slot_len_bit
        ld (ix+S_LEN),l
        ld (ix+S_LEN+1),h
        pop hl
        ret

; S_GTO = the glide's end (a note; the noise's notes: a fine period), at a
; read: a note of 2 ticks at least glides from its fine period to its end
; over its ticks, its sizes taken at its first step (glide_start: the read's
; tick, an effect's start, lighter)
glide_pend:
        ld a,(ix+S_FLAGS)
        and 3
        cp K_DRUMS
        jr z,glide_none                 ; (a hit)
        ld e,(ix+S_FINE)
        ld d,(ix+S_FINE+1)
        ld a,d
        or e
        jr z,glide_none                 ; (a rest)
        ld a,(ix+S_LEN+1)
        or a
        jr nz,glide_on
        ld a,(ix+S_LEN)
        dec a
        jr z,glide_none                 ; (a note of a tick: none)
glide_on:
        ld (ix+S_GVAL),e
        ld (ix+S_GVAL+1),d
        ld (ix+S_FX),6                  ; (on; 2: its sizes to take)
        ret
glide_none:
        ld (ix+S_GTO),0
        ret

; the glide's sizes, at its first step: its end's fine period less the
; note's, the note's ticks less 1, the step and what's left over a tick
glide_start:
        res 2,(ix+S_FX)
        ld c,(ix+S_GTO)
        ld (ix+S_GTO),0
        ld e,(ix+S_FINE)
        ld d,(ix+S_FINE+1)
        ld a,(ix+S_FLAGS)
        and 3
        cp K_NOISE
        ld l,c
        ld h,0
        jr z,glide_end
        ld a,c
        add a,(ix+S_TR)
        ld l,a
        add hl,hl
        ld bc,snd_periods
        add hl,bc
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
glide_end:
        res 4,(ix+S_FLAGS)
        or a
        sbc hl,de                       ; (its end less its start)
        jr nc,glide_up
        set 4,(ix+S_FLAGS)              ; (down: its size)
        ex de,hl
        xor a
        ld l,a
        ld h,a
        sbc hl,de
glide_up:
        ld c,l
        ld b,h
        ld e,(ix+S_LEN)
        ld d,(ix+S_LEN+1)
        dec de
        ld (ix+S_GDEN),e
        ld (ix+S_GDEN+1),d
        xor a
        ld (ix+S_GACC),a
        ld (ix+S_GACC+1),a
        ld hl,0                         ; bc / de: bc the step, hl what's left
        or b                            ; (a size under 256, as the files' always:
        ld a,16                         ; its 8 bits only)
        jr nz,glide_div
        ld b,c
        ld c,h
        ld a,8
glide_div:
        sla c
        rl b
        adc hl,hl
        sbc hl,de
        jr nc,glide_div_fits
        add hl,de
        jr glide_div_next
glide_div_fits:
        inc c
glide_div_next:
        dec a
        jr nz,glide_div
        ld (ix+S_GQ),c
        ld (ix+S_GQ+1),b
        ld (ix+S_GR),l
        ld (ix+S_GR+1),h
        ret

; the commands $F0-$FC
read_cmds:
        dw read_vol                     ; $F0 v
        dw read_end                     ; $F1
        dw read_give                    ; $F2 m
        dw read_noise                   ; $F3 p
        dw read_jump                    ; $F4 a
        dw read_rep                     ; $F5 n
        dw read_rep_end                 ; $F6
        dw read_call                    ; $F7 a
        dw read_callt                   ; $F8 t a
        dw read_ret                     ; $F9
        dw read_glide                   ; $FA to
        dw read_cdown                   ; $FB
        dw read_go_on                   ; $FC
read_cmds_n     equ ($-read_cmds)/2

read_vol:                               ; the volume
        ld a,(hl)
        inc hl
        ld (ix+S_VOL),a
        jp read_more

read_end:                               ; a song's channel's end: silent (muted or
        res 7,(ix+S_FLAGS)              ; not), off
        ld a,(ix+S_OUT)
        ld c,15
        call slot_att_put
        scf
        ret

read_give:                              ; an end, the music's channels in m given
        res 7,(ix+S_FLAGS)              ; back (unmuted, silenced; N: the noise's
        ld a,(hl)                       ; period 9 too); $80 all four, this one
        cp #80                          ; silenced
        jr nz,read_give_m
        ld hl,snd_slots+S_FLAGS
        ld de,S_SIZE
        ld b,4
read_give_all:
        res 2,(hl)
        add hl,de
        djnz read_give_all
        ld a,(ix+S_OUT)
        ld c,15
        call slot_att_put
        scf
        ret
read_give_m:
        ld c,a
        and 8
        jr z,read_give_n
        ld a,9
        ld (snd_noise),a
read_give_n:
        ld hl,snd_slots+S_FLAGS
        ld de,snd_att
        ld b,4
read_give_one:
        rr c
        jr nc,read_give_next
        res 2,(hl)
        ld a,15
        ld (de),a
read_give_next:
        push de
        ld de,S_SIZE
        add hl,de
        pop de
        inc de
        djnz read_give_one
        scf
        ret

read_noise:                             ; the noise's period (0: tone C's), unless
        ld a,(hl)                       ; muted
        inc hl
        bit 2,(ix+S_FLAGS)
        jp nz,read_more
        ld (snd_noise),a
        jp read_more

read_jump:
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl
        jp read_more

read_rep:                               ; a repeat's start: past its count (its
        inc hl                          ; end takes it there), its start kept
        ld a,(ix+S_RSP)
        cp RSTK
        jp nc,read_stop
        inc (ix+S_RSP)
        ld c,S_RSTK+1
        call slot_frame
        ld a,l
        ld (de),a
        inc de
        ld a,h
        ld (de),a
        jp read_more

read_rep_end:                           ; a repeat's end: its count (taken at its
        ld a,(ix+S_RSP)                 ; first end: an effect again goes on
        or a                            ; with the count it left) down,
        jp z,read_stop                  ; back to its start till 0
        dec a
        ld c,S_RSTK
        call slot_frame
        ld a,(de)
        or a
        jr nz,read_rep_count
        push hl
        ex de,hl
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        dec hl
        dec hl
        dec de
        ld a,(de)
        ex de,hl
        pop hl
read_rep_count:
        dec a
        ld (de),a
        jr z,read_rep_done
        inc de
        ld a,(de)
        ld l,a
        inc de
        ld a,(de)
        ld h,a
        jp read_more
read_rep_done:
        dec (ix+S_RSP)
        jp read_more

read_callt:                             ; a call, transposed by t
        ld c,(hl)
        inc hl
        jr read_call_t
read_call:
        ld c,0
read_call_t:
        ld a,(ix+S_CSP)
        cp CSTK
        jp nc,read_stop
        inc (ix+S_CSP)
        add a,a
        add a,a
        add a,S_CSTK
        push bc
        call slot_byte
        pop bc
        inc hl                          ; (its return, the transposition, the
        inc hl                          ; repeats' depth now)
        ld a,l
        ld (de),a
        inc de
        ld a,h
        ld (de),a
        inc de
        ld a,(ix+S_TR)
        ld (de),a
        add a,c
        ld (ix+S_TR),a
        inc de
        ld a,(ix+S_RSP)
        ld (de),a
        dec hl
        ld a,(hl)
        dec hl
        ld l,(hl)
        ld h,a
        ld a,(hl)                       ; (the phrase's first byte: its repeats'
        inc hl                          ; depth, its deepest call's: an effect
        ld (ix+S_RSP),a                 ; again meets the counts it left)
        cp RSTK+1
        jp nc,read_stop
        jp read_more

read_ret:                               ; back, the transposition and the repeats'
        ld a,(ix+S_CSP)                 ; depth as they were
        or a
        jp z,read_stop
        dec a
        ld (ix+S_CSP),a
        add a,a
        add a,a
        add a,S_CSTK
        call slot_byte
        ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        ld (ix+S_TR),a
        inc hl
        ld a,(hl)
        ld (ix+S_RSP),a
        ex de,hl
        jp read_more

read_glide:                             ; the next note's glide's end
        ld a,(hl)
        inc hl
        ld (ix+S_GTO),a
        jp read_more

read_cdown:                             ; the countdown ($86) first: the music's
        ld (ix+S_PTR),l                 ; four held (not muted) till its end, this
        ld (ix+S_PTR+1),h               ; one on from here then
        ld (ix+S_COUNT),1
        ld (ix+S_COUNT+1),0
        ld hl,snd_slots+S_FLAGS
        ld de,S_SIZE
        ld b,4
read_cdown_one:
        bit 7,(hl)
        jr z,read_cdown_next
        set 6,(hl)
read_cdown_next:
        add hl,de
        djnz read_cdown_one
        push ix
        ld a,COUNTDOWN
        call snd_command
        pop ix
        scf
        ret

read_go_on:                             ; the countdown's end: the music's four on
        ld hl,snd_slots+S_FLAGS         ; (from the next tick: they come before),
        ld de,S_SIZE                    ; unmuted; this one silenced, off
        ld b,4
read_go_one:
        ld a,(hl)
        and #BB
        ld (hl),a
        add hl,de
        djnz read_go_one
        res 7,(ix+S_FLAGS)
        ld a,(ix+S_OUT)
        ld c,15
        call slot_att_put
        scf
        ret

; de = ix + c + 3 a: a repeat's frame (c: S_RSTK, its count; +1 its start)
slot_frame:
        ld e,a
        add a,a
        add a,e
        add a,c
; de = ix + a: a byte of the slot's
slot_byte:
        push ix
        pop de
        add a,e
        ld e,a
        adc a,d
        sub e
        ld d,a
        ret

        include "sound_data.asm"

; --- state -------------------------------------------------------------------------
snd_slots:
        repeat 7
        ds S_FLAGS
        db #20                          ; (off, silent: as after a reset)
        ds S_OAY-S_FLAGS-1
        dw 1                            ; (the AY's period of a fine period 0)
        ds S_SIZE-S_OAY-2
        rend
ay_new:         db 1,0,1,0,1,0,9,#38,0,0,0      ; the AY's registers 0-10 as they
                                                ; should be (a period 0: 1)
ay_old:         ds 11,#FF                       ; as written
snd_att:        db 15,15,15,15                  ; A, B, C, the noise: attenuations
snd_noise:      db 9                            ; the noise's period (0: tone C's)
snd_spare:      dw 0                            ; (the drums' period: none)
snd_end:
        assert snd_end <= SND_SLOT
