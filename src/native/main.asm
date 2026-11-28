; The game's start and its main loop, ours: the start (flow_start: the
; game's RAM cleared, the high scores as at power on, the start's values)
; and the main loop (flow_main: the state's step, v_state's, by
; flow_states, again and again).  Not here (the CPC's own, elsewhere): the
; banks, the display, the sound's start and the line interrupt's routine
; (at $DE80: the display's); v_region #FF and v_difficulty 1 are set, not
; tested, and v_paddle stays 0.  Flow.asm includes it in flow_start's to flow_states'
; place (padded to their 131 bytes, so that the flow after them stays in
; place).

; flow_start: the native's pages (the logic's RAM it has: tools/native/course.py
; PAGES, FLOW_PAGES, in one run from v_sound_cmd, asserted) all 0 but the high
; scores' ($DF00-$DFDF: bank 2's, as at power on); v_region #FF (state 0
; straight on to the title) and v_difficulty 1; v_hud_off #FF (the HUD off)
flow_start:
        ld hl,v_sound_cmd
        ld de,v_sound_cmd+1
        ld bc,v_hiscores-v_sound_cmd-1
        ld (hl),0
        ldir
        assert v_profile == v_sound_cmd+#500 && v_depth_lists == v_profile+#300 && v_time_redraw == v_depth_lists+#300
        assert v_rank_screen == v_time_redraw+#100 && v_hiscores == v_rank_screen+#600
        ld hl,b2_hiscores
        ld de,v_hiscores
        ld bc,#00E0
        ldir
        ld a,#FF
        ld (v_region),a
        ld (v_hud_off),a
        ld a,1
        ld (v_difficulty),a
        ; fall through
; flow_main: the state's step (v_state's bits 0-4: flow_states), with
; flow_main its return (DE too: no step reads it)
flow_main:
        ld de,flow_main
        push de
        ld a,(v_state)
        and #1F
        add a,a
        add a,flow_states&#FF
        ld l,a
        ld h,flow_states>>8
        ld a,(hl)
        inc l
        ld h,(hl)
        ld l,a
        jp (hl)

flow_states:                        ; per state ($C102): init, step
        dw flow_logo, flow_logo, flow_demo, title_step, flow_title, demo_step, flow_music, mus_step
        dw flow_race, cd_step, cd_race_on, race_step, timeup_start, timeup_step, flow_map, map_step
        dw flow_rank, rk_step, flow_ending, goal_ending_step
        assert (flow_states&#FF)+2*#13+1 < #100    ; (the game's states 0-#13: in its page)
