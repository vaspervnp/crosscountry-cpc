; The arithmetic and the random numbers, our own: each routine written to
; its contract, under the name its callers (the logic, course.asm) call it
; by.  What a contract gives back is fixed to the register, for every
; input; F is none of it (no caller reads the flags these leave).  Base 0
; (here for room: core.asm).

; math_mul8: HL = H x E (8 x 8), D 0; A, BC, E kept (the lap's time, its 56
; calls: small, not fast)
math_mul8:
        push bc
        ld b,8
        ld d,0
        ld l,d                      ; (hl = H:0: H's bits out at the top as the
math_m8:                            ; product comes in at the bottom)
        add hl,hl
        jr nc,math_m8n
        add hl,de
math_m8n:
        djnz math_m8
        pop bc
        ret

; math_mul16_by_signed: DE:HL = DE x BC, BC signed (32 bits, two's complement); BC its
; magnitude after, A the product's top byte if BC was negative, else BC's
; high byte as it came
math_mul16_by_signed:
        ld a,b
        or a
        jp p,math_mul16                  ; (A = B: math_mul16 keeps it)
        call math_negbc
math_mneg:                          ; (the product's sign negative)
        call math_mul16
        ; fall through

; DE:HL = -DE:HL; A its top byte
math_neg32:
        xor a
        sub l
        ld l,a
        ld a,0
        sbc a,h
        ld h,a
        ld a,0
        sbc a,e
        ld e,a
        ld a,0
        sbc a,d
        ld d,a
        ret

; math_mul16_signed: DE:HL = DE x BC, both signed; BC its magnitude after, A the
; product's top byte if its sign (D's and B's bit 7 apart) is negative,
; else 0
math_mul16_signed:
        ld a,d
        xor b
        push af                     ; (the sign: bit 7)
        bit 7,d
        call nz,math_negde
        bit 7,b
        call nz,math_negbc
        pop af
        or a
        jp m,math_mneg
        xor a                       ; (A 0: math_mul16 keeps it)
        ; fall through

; math_mul16: DE:HL = DE x BC (16 x 16, unsigned); A, BC kept (af' is the
; logic's scratch: the interrupt keeps it).  By bytes of the multiplier:
; C x DE when B is 0 (the commonest: 3 calls in 5), else E x BC, and
; D x BC a byte up when D isn't 0; a byte x 16 bits by its 8 bits, the top
; first into a:hl, 9-11 NOPs a bit
math_mul16:
        ex af,af'
        inc b
        dec b
        jr nz,math_mbc
        ld a,c                      ; (B 0: C x DE)
        ld hl,0
        add a,a
        jr nc,$+4
        ld h,d
        ld l,e
        repeat 7
        add hl,hl
        rla
        jr nc,$+5
        add hl,de
        adc a,0
        rend
        ld e,a
        ld d,0
        ex af,af'
        ret
math_mbc:
        ld a,e
        ld hl,0
        add a,a
        jr nc,$+4
        ld h,b
        ld l,c
        repeat 7
        add hl,hl
        rla
        jr nc,$+5
        add hl,bc
        adc a,0
        rend
        inc d
        dec d
        jr z,math_md0
        ld e,a                      ; (E x BC: e:hl)
        push hl
        ld a,d
        ld hl,0
        add a,a
        jr nc,$+4
        ld h,b
        ld l,c
        repeat 7
        add hl,hl
        rla
        jr nc,$+5
        add hl,bc
        adc a,0
        rend
        ld d,a                      ; (D x BC: d:hl, added a byte up: d:e:h:l
        ld a,e                      ; = d:(h + e):(l + the other's h):its l)
        add a,h
        ld e,a
        jr nc,$+3
        inc d
        ld a,l
        pop hl
        add a,h
        ld h,a
        jr nc,math_mout
        inc e
        jr nz,math_mout
        inc d
math_mout:
        ex af,af'
        ret
math_md0:                           ; (D 0: the product E x BC, 24 bits)
        ld e,a
        ex af,af'
        ret

; DE = -DE, A its high byte
math_negde:
        xor a
        sub e
        ld e,a
        ld a,0
        sbc a,d
        ld d,a
        ret

; BC = -BC
math_negbc:
        xor a
        sub c
        ld c,a
        ld a,0
        sbc a,b
        ld b,a
        ret

; math_div8: HL = HL / E, A the remainder (E 0: HL #FFFF, A HL's low byte);
; BC, DE kept.  The remainder in A, a bit of HL at a time from the top,
; the quotient's bits in at the bottom of HL; E under #80 (every caller's:
; 60, 55, 23, the speed's at most #7F) never takes A past 8 bits, 8-9 NOPs
; a bit; else a loop that does
math_div8:
        xor a
        bit 7,e
        jr nz,math_d8x
        repeat 16
        add hl,hl
        rla
        cp e
        jr c,$+4
        sub e
        inc l
        rend
        ret
math_d8x:
        push bc
        ld b,16
math_d8:
        add hl,hl
        rla
        jr c,math_d8s               ; (past 8 bits: past E)
        cp e
        jr c,math_d8n
math_d8s:
        sub e
        inc l
math_d8n:
        djnz math_d8
        pop bc
        ret

; math_div16_signed: DE = HL:A:C / DE, both signed (the quotient toward 0), HL the
; magnitudes' remainder; B the dividend's magnitude's third byte, C the
; quotient's low byte before its sign, A the quotient's high byte if
; negative, else 0 (math_div16's on the magnitudes)
math_div16_signed:
        ld b,a
        ld a,d
        xor h
        push af                     ; (the quotient's sign: bit 7)
        bit 7,d
        call nz,math_negde
        bit 7,h
        jr z,math_sd
        xor a                       ; (HL:B:C = -HL:B:C)
        sub c
        ld c,a
        ld a,0
        sbc a,b
        ld b,a
        ld a,0
        sbc a,l
        ld l,a
        ld a,0
        sbc a,h
        ld h,a
math_sd:
        ld a,b
        call math_div16
        pop af
        rla
        ld a,0
        ret nc
        jp math_negde

; (math_div16's) the contract's 16 steps, for any HL:A:C and DE:
; each shifts HL:A:C left, the last step's bit in, then keeps HL - DE - c
; where it is not negative (the step's bit 1), c the bit the shift took
; out of HL's top.  Restoring: the subtraction put back where it borrows
; (DE and c added again), the carry left the step's bit complemented
; either way (the first, any: it leaves A's top at the end)
math_d16x:
        push bc
        ld b,16
math_d16:
        ccf                         ; (the bit in)
        rl c
        rla
        adc hl,hl
        jr c,math_d16c
        sbc hl,de                   ; (c 0)
        jr nc,math_d16n
        add hl,de                   ; (back: the carry 1 again)
        jr math_d16n
math_d16c:
        sbc hl,de                   ; (c 1: the carry's)
        jr nc,math_d16n
        adc hl,de                   ; (back, c too: the carry 1 again)
math_d16n:
        djnz math_d16
        ccf
        rl c
        rla
        ld e,c
        ld d,a
        pop bc
        ld c,e
        ret

; math_div16: DE = HL:A:C / DE (32 / 16), HL the remainder; A = D, C = E, B
; kept.  HL < DE < #8000 (every call in the race): 16 steps of a shift and
; a subtraction, put back where it borrows (the quotient's bits, the
; borrows, complemented at the end), the first 8 shifting A's bits into
; HL as the quotient's come into A, the last 8 C's; 12-14 NOPs a step.
; Else (a quotient past 16 bits, or DE's 17th bit): the contract's 16-bit
; steps (the bit each shift takes out of HL is subtracted too)
math_div16:
        bit 7,d
        jr nz,math_d16x
        or a
        sbc hl,de
        add hl,de                   ; (HL back; carry: HL < DE)
        jr nc,math_d16x
        repeat 8                    ; (the carry, 1, in first: out at the 9th)
        rla
        adc hl,hl
        sbc hl,de
        jr nc,$+3
        add hl,de
        rend
        rla                         ; (A: the quotient's high byte)
        repeat 8
        rl c
        adc hl,hl
        sbc hl,de
        jr nc,$+3
        add hl,de
        rend
        rl c                        ; (C: its low byte)
        cpl
        ld d,a
        ld a,c
        cpl
        ld c,a
        ld e,a
        ld a,d
        ret
; math_random: the random numbers: v_random a 16-bit shift register, its new bit
; that of bits 15, 13, 4 and 0 (their parity), 0 never (then #733C); A its
; low byte xor R; HL kept
math_random:
        push hl
        ld hl,(v_random)
        ld a,h
        and #A0                     ; (P: bits 15 and 13 the same)
        ld a,l
        jp pe,math_r1
        xor #01                     ; (else one more)
math_r1:
        and #11                     ; (P: the new bit 0)
        scf
        jp po,math_r2
        ccf
math_r2:
        adc hl,hl
        jr nz,math_r3
        ld hl,#733C
math_r3:
        ld (v_random),hl
        ld a,r
        xor l
        pop hl
        ret
