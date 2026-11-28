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
END_CODE        equ PACK+55             ; an ending's code (ending.asm): its
                                        ; start, then (+3) its step (its
                                        ; sprites: P_NSPR 0)
MOD_CELL        equ #C006               ; the module's (screen.asm's start), for
MOD_LINE_AT     equ #C009               ; an ending's code: cell, line_at,
MOD_RAM_CFG     equ #C00C               ; -> ram_cfg, -> v_sat
MOD_SAT       equ #C00E
