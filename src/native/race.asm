; The race loop, ours: the race loop race_loop (the race's state's step,
; race_step, its alias, and states.asm's demo, demo_step's), its four
; frames each handed its job (the frame's handshake flow_frame: the job
; runs there, jobs.asm's), the steps between them in the game's order; and
; course_loop, the traces' race loop (logic.asm's logic_step with flow_on
; 0: the tests', no frames, a harness giving what the frames' jobs and the
; flow make).  The steps they call are other steps' (ours, or the
; native's), called in their fixed order (the game's order of its steps,
; as a table's layout).  Course.asm includes it, at its head, after
; race_step's 7 bytes (with the pause's test), lap_shown and scroll.asm
; after it: padded to their places' 605 bytes, so that course_out and the
; logic after it stay in place.

; race_loop: a race loop.  Job #C's frame; the engine (en_step), the road's
; shapes (gs_step), the stage's part (stage_step), the curves (cv_step), the
; steering and the distance (st_steer), the scroll table (tb_build).  Job #E's;
; the gate's flags (ro_masks_again), the objects (ob_loop), their sprites (pl_sprites),
; the background's scroll (cv_bg_scroll), the lap's time shown while v_lap_shown isn't
; 0 (lap_shown), the sprites' rows' order turned (v_sprite_order
; complemented: after pl_sprites, before job #10's frame; before cv_bg_scroll or
; after: they share nothing).  Job #10's; the engine again, the row masks
; (rm_build), the gate (gate_step: the native's horizon for it, then ro_gate_or_arches),
; the goal while v_goal isn't 0 (goal_step).  Job #12's (the step's end: the
; core takes its picture there); the spawners (spawn_roadside, spawn_traffic), and the
; fork's straight's first loop done: v_fork 1 -> 2 (no other value
; changed)
race_loop:
        ld a,#0C
        call flow_frame
        call en_step
        call gs_step
        call stage_step
        call cv_step
        call st_steer
        call tb_build
        ld a,#0E
        call flow_frame
        call ro_masks_again
        call ob_loop
        call pl_sprites
        call cv_bg_scroll
        ld a,(v_lap_shown)
        and a
        call nz,lap_shown
        ld hl,v_sprite_order
        ld a,(hl)
        cpl
        ld (hl),a
        ld a,#10
        call flow_frame
        call en_step
        call rm_build
        call gate_step
        ld a,(v_goal)
        and a
        call nz,goal_step
        ld a,#12
        call flow_frame
rl_done:                            ; (course_loop's: the loop before's end)
        call spawn_roadside
        call spawn_traffic
        ld hl,v_fork
        ld a,(hl)
        dec a
        ret nz
        inc (hl)
        ret

; the traces' race loop (logic.asm's, flow_on 0): the loop before's end
; first (the trace's record is taken at job #12's frame, before it; none
; before a race's first: job12_due 0, the harness's), the band's phase
; at job #C's and job #10's places as many steps as the jobs' there
; (phase_n, the trace's: stage.asm's phases, ph_step a times), the steps in
; the loop's order.  What the frames' jobs make, the blink (v_sprite_order), the
; lap's time (v_lap_shown) and the goal (v_goal) are the trace's: not the
; logic's (the harness's owned variables), it gives them at the loop's
; places (race_loop's start, each en_step's)
course_loop:
        ld hl,job12_due
        ld a,(hl)
        ld (hl),1
        and a
        call nz,rl_done
        ld a,(phase_n)
        call phases
        call en_step
        call gs_step
        call stage_step
        call cv_step
        call st_steer
        call tb_build
        call ro_masks_again
        call ob_loop
        call pl_sprites
        call cv_bg_scroll
        ld a,(phase_n+1)
        call phases
        call en_step
        call rm_build
        jp gate_step
