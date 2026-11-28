# Cross Country's own instruments: the volume envelopes and vibratos our
# sound driver gives the names the songs take (env=pluck, vib=vibrato), our
# table set's (music.py OURS; tools/native/music/COMPOSING.md, "Our own
# driver"). Each is drawn a tick at a time from segments:
#
#   envelope NAME SEGMENTS END      attenuations: 0 the instrument's volume, 15 silent
#   vibrato  NAME SEGMENTS END      fine periods added to the note's (+ lower; one
#                                   is 7 cents at A4, 14 at A5, 27 at A6)
#
#   v           one tick at v
#   v:n         v for n ticks
#   a>b:n       a ramp from a to b over n ticks (both ends in it)
#   a~b:n/p     a swing for n ticks: from a to b and back every p ticks;
#               a~b1>b2:n/p1>p2 its far end moving from b1 to b2 and its
#               period from p1 to p2 over them (a singer's vibrato deepening
#               and slowing)
#   ~d:n/p      a swing around 0 (up to +d first, down to -d); ~d1>d2:n/p1>p2
#
#   END         hold (the last value for good), stop (an envelope silent, a
#               vibrato held), loop [k] (round again from the tick k, 0 the
#               first)
#
# Values are rounded to the nearest (a half away from 0). A segment's
# numbers may have a decimal point (its ends, not its ticks).
#
# The envelopes: holds and ramps (sigh, swell, stutter, warble, fade5: no
# song of ours plays them, drawn after their names). The vibratos: a
# singer's gesture (ten ticks still, then swings deepening and slowing for
# 60, then still), centred on the note (the leads in tune with the bass and
# the chords: the user's choice, by ear, of three designs, C).

envelope tick    0:2 stop                       # a 2-tick click (the hats)
envelope stab    0>6:12 stop                    # a short plucked decay (12 ticks)
envelope crack   1 5 0>10:8 stop                # a snap (10 ticks): the snares
envelope burst   0:6 1:2 stop                   # an 8-tick burst: the kicks
envelope pluck   2>0:3 1>4:6 hold               # a quick attack, a short decay, a sustain
envelope sigh    0>5:11 5:6 6>8:8 8>6:5 hold    # a slow decay that swells back a little
envelope swell   15>3:32 hold                   # a fade in over half a second
envelope decay   0:3 1>11:11 14 stop            # a 16-tick decay to silence
envelope stutter 15 0:2 6 0:2 10 0:2 15 loop 1  # a 10-tick stutter
envelope bump    1>0:2 0>4:6 stop               # a soft 8-tick bump
envelope warble  1>5:6 4>2:4 loop               # a 10-tick tremolo
envelope fade    3>14:62 hold                   # a long fade (~70 ticks) from 3 to 14
envelope fade5   5>14:53 hold                   # the same from 5

vibrato vibrato   0:10 ~1>3.25:60/7>10 0 hold       # a delayed singer's vibrato
vibrato vibrato2  0 ~1.5>2.75:48/8>10 0 hold        # the same, starting deeper and sooner
vibrato vibrato3  ~2.5:20/10 0 hold                 # two deep swings, then still
vibrato scoop     8>1:5 0:9 ~1>3.25:60/7>10 0 hold  # the note scooped up into, then the vibrato
