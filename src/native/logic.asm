; The game's logic, native: base RAM 1,
; paged in (configuration &C0) whenever the core runs a step.  It keeps the
; logic's variables at their offsets in their pages (tools/native/course.py):
;
;   &4000-&44FF   logic $C000-$C4FF   (game variables, the 16 objects)
;   &4500-&47FF   logic $CA00-$CCFF   (curve profile, scroll tables)
;   &4800-&4AFF   logic $CE00-$D0FF   (the objects' depth lists)
;   &4B00-&4BFF   logic $DE00-$DEFF   (time, score, ...)
;
; then the current stage's lists (stage_area), the code and its data.
; (The logic's arithmetic is in base 0, for room.)  Assembled with the core (one
; image, split by the Makefile: LOGIC.BIN).

        include "ram_vars.asm"
        include "traffic_data.asm"  ; (the traffic's and the crashes' numbers:
                                    ; the course set's)
        include "physics_data.asm"  ; (the physics' numbers, engine.asm's and
                                    ; steer.asm's: the course set's)

        org #4000
lram:
        ds #4C00-#4000
stage_area:                         ; (also the logic's $D400-$D9FF: the
        ds STAGE_ROOM               ; ranking's screen image)
        assert $ == #5200
hiscores:                           ; the logic's $DF00-$DFDF: the high scores
        ds #E0

; a step (15 Hz): the logic's main loop's (flow_on: the game's flow runs it,
; flow.asm; else, the tests': a race loop, the flow's state given)
logic_step:
        ld a,(flow_on)
        or a
        jr z,logic_race_only
        call flow_resume
        jr logic_out
logic_race_only:
        call hook_state
        ld a,(v_state)
        cp #05                      ; the attract demo's race, or the race
        jr z,logic_race
        cp #0B
        jr nz,logic_out
logic_race:
        call course_loop
logic_out:
        call course_out
        call player_out
hook_done:
        ret

hook_state:
        ret

flow_on:        db 1                ; the game's flow runs (else the harness's)

        include "course.asm"
        include "geometry.asm"      ; (the road's geometry: ours; here,
                                    ; in course.asm's routines' place, for the
                                    ; tables' pages after it)
        include "stage.asm"         ; (the stages and their colours: ours;
                                    ; here, in course.asm's routines' place)
        include "flow.asm"
        include "player.asm"
        include "objects.asm"
        include "score.asm"         ; (the score: ours)
        include "traffic.asm"       ; (the traffic, the spawners: ours)
        include "roadside.asm"      ; (the roadside objects, the gate's flags: ours)
        include "project.asm"       ; (the projection, the depth lists: ours)
        include "engine.asm"        ; (the engine: ours)
        include "steer.asm"         ; (the steering and the distance: ours)
        include "carobj.asm"        ; (the car's objects: ours)
        include "objloop.asm"       ; (the object loop, a slot cleared: ours)
        include "logic_code.asm"
        include "course_data.asm"
logic_end:
        assert logic_end <= #8000
