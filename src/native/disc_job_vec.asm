; (disc_job.asm's, here for room: &0004-&0037, no RST used) its part read:
; H's unpacked (C6), then the next part; S's and X's: disc_job_hi.asm
job_part_done:
        ld a,(job_lane)
        or a
        jp nz,job_done_sx
job_part_h:                         ; (tools/native/disc_test.py: H)
        ld bc,#7F00|GFX_CFG
        out (c),c
        ld hl,(job_skip)
        ld de,gfx_buf
        add hl,de
        ld a,(job_part)
        call gfx_hz_unpack
        ld bc,(ram_cfg)
        out (c),c
        ld hl,job_part
        inc (hl)
        ld a,(hl)
        cp 3
        ld a,J_START
        jp c,job_phase_out
        jp job_h_end                ; (all read: a = 0; disc_job_x.asm)
