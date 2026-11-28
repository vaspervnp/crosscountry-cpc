; Cross Country, native - the loader.
;
; RUN"CROSS loads it (CROSS.BIN, at &9000) and runs it (no BASIC file:
; the disc's file blocks are all used).
; With the firmware still alive it shows the loading screen (LOADING.BIN:
; tools/native/splash.py, its inks then the screen ZX0, unpacked to &C000
; in Mode 0), unpacks the extra banks' images and the
; logic's (BANK4.BIN ..., LOGIC.BIN, ZX0: each loaded at &0400, then
; unpacked into its bank, or base 1, paged at &4000) and loads the core,
; packed (CORE.BIN), at &C000 (the firmware's screen; all black); then
; takes the machine over: interrupts off, the disc motor on
; for good (the game reads the disc itself, src/native/fdc.asm), the core
; unpacked to &0000 and started there (it sets up the ROMs, screens and
; interrupts itself).

CAS_IN_OPEN     equ #BC77
CAS_IN_CLOSE    equ #BC7A
CAS_IN_DIRECT   equ #BC83
SCR_SET_INK     equ #BC32
SCR_SET_BORDER  equ #BC38
SCR_SET_MODE    equ #BC0E
KL_INIT_BACK    equ #BCCE

STAGE           equ #C000           ; the packed core lands here
BANK_STAGE      equ #0400           ; a packed bank image lands here
DISC_BUFFER     equ #9800           ; 2K for the firmware's file buffer

        org #9000

start:
        ld c,7                      ; (run by RUN": the disc's ROM started
        ld de,#0040                 ; again, its workspace under &ABFF)
        ld hl,#ABFF
        call KL_INIT_BACK
        xor a                       ; all inks black until the picture
.black: push af
        ld bc,0
        call SCR_SET_INK
        pop af
        inc a
        cp 16
        jr nz,.black
        ld bc,0
        call SCR_SET_BORDER
        xor a                       ; the loading screen
        call SCR_SET_MODE
        ld hl,loading_name
        ld de,BANK_STAGE
        ld b,11
        call load
        ld hl,BANK_STAGE+17
        ld de,#C000
        call dzx0
        ld hl,BANK_STAGE            ; its inks
        call inks
        ld hl,banks
.bank:  ld a,(hl)                   ; its configuration (0: no more)
        or a
        jr z,.core
        inc hl
        push af
        push hl
        ld de,BANK_STAGE
        ld b,9
        call load
        pop hl
        pop af
        push hl
        ld b,#7F
        ld c,a
        out (c),c
        ld hl,BANK_STAGE
        ld de,#4000
        call dzx0
        ld bc,#7FC0
        out (c),c
        pop hl
        ld de,9
        add hl,de
        jr .bank
.core:  ld hl,inks_black              ; (the core lands on the screen)
        call inks
        ld hl,core_name
        ld de,STAGE
        ld b,8
        push de
        ld de,DISC_BUFFER
        call CAS_IN_OPEN
        pop hl
        jr nc,failed
        call CAS_IN_DIRECT
        jr nc,failed
        call CAS_IN_CLOSE
        di
        ld bc,#7F8C                 ; both ROMs off
        out (c),c
        ld bc,#FA7E                 ; the disc motor on
        ld a,1
        out (c),a
        ld sp,#A000
        ld hl,STAGE
        ld de,#0000
        call dzx0
        jp #0000

; load the file named at hl (b characters) to de
load:   push de
        ld de,DISC_BUFFER
        call CAS_IN_OPEN
        pop hl
        jr nc,failed
        call CAS_IN_DIRECT
        jr nc,failed
        jp CAS_IN_CLOSE

; the 16 inks and the border at hl (BANK_STAGE: the loading screen's)
inks:   xor a
.ink:   push af
        push hl
        ld b,(hl)
        ld c,b
        cp 16
        jr z,.border
        call SCR_SET_INK
        pop hl
        pop af
        inc hl
        inc a
        jr .ink
.border:
        call SCR_SET_BORDER
        pop hl
        pop af
        ret

failed: ld bc,#0606                 ; red border: the core didn't load
        call SCR_SET_BORDER
.hang:  jr .hang

core_name:  db "CORE.BIN"
loading_name: db "LOADING.BIN"
inks_black: ds 17
banks:                              ; configuration, file name (9)
        db #C4,"BANK4.BIN"
        db #C5,"BANK5.BIN"
        db #C6,"BANK6.BIN"
        db #C7,"BANK7.BIN"
        db #C0,"LOGIC.BIN"
        db 0

        include "dzx0_standard.asm" ; from rasm's decrunch/ (Makefile: -I)
dzx0:   dzx0_standard
