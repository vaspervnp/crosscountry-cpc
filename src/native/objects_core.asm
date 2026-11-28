; The objects' part in base 0: the sprite output (sat_out, our own:
; sprite_out.asm), run with the layouts' bank (C6) paged
; in, and the sprite table it fills.

LAYOUTS         equ #4000           ; in C6: bank 3's sprite layouts (layouts_c6.bin)
LAYOUT_CFG      equ #C6

; GAME OVER (ro_game_over: picture $9A, y $50, logic lines 81-96, above the native's
; window) under the HUD, where the texts over the race go (logic line 108)
GAME_OVER_DOWN  equ 108-81

        include "sprite_out.asm"
