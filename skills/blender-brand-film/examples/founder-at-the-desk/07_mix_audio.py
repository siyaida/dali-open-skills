"""Mix the score and sound effects of "Founder at the desk" against the shared timeline (film.py).

Every cue comes from film.py: the pencil scratch starts with each stroke, the staff tap lands on
film.TAP and each pillar rumbles on its own rise frame. Output: audio/mix.wav.
  python scripts/07_mix_audio.py            mix
  python scripts/07_mix_audio.py --check    cue sheet and missing files, runs nothing
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film
from audio_mix import Mix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = film.SHOT
m = Mix(ROOT, film.FPS, film.TOTAL)
cue = m.cue

for f in (0, 190, 380, 570):                                   # beds
    cue("room", f, -30)
cue("dawn", S["S09_sunrise"][0], -23); cue("dawn", S["S09_sunrise"][0] + 180, -23, trim=6.0)
cue("pencil_roll", film.ROLL0, -10, 0.25); cue("hop_land", film.ROLL1 + 10, -18, 0.1)   # the pencil arrives, the idea
cue("idea", 126, -19, 0.0)
kinds = ["pencil_draw_a", "pencil_draw_b", "pencil_draw_b", "pencil_draw_b", "pencil_tick", "pencil_tick"]
for (a, b, _), k, pan in zip(film.STROKES, kinds, (-0.1, 0.3, 0.0, -0.3, 0.0, 0.05)):    # one scratch per stroke
    cue(k, a, -8, pan, trim=min(2.0, (b - a) / film.FPS + 0.15))
cue("small_steps", 304, -17, -0.2, 0.8)
cue("staff_tap", film.TAP - 1, -5, -0.25)                     # the staff and the pillars
for i, f in enumerate(film.RISE):
    cue("pillar_a" if i % 2 == 0 else "pillar_b", f, -7, -0.25 + 0.25 * i)
    cue("hop_land", f + 16, -18, 0.3)
cue("cheer", 399, -19, 0.3)
cue("line_tension", film.HOOK - 14, -12, 0.3); cue("slab_lift", film.LIFT0 - 1, -9, 0.35)   # the crane
cue("crane_creak", film.LIFT0 + 6, -11, 0.3); cue("crane_creak", film.SWING0 + 14, -11, 0.1)
cue("seat", film.SEAT - 1, -4, 0.0); cue("line_tension", film.RELEASE, -16, 0.0, 0.6)
cue("hop_land", film.LAMP_ON - 1, -16, 0.1); cue("lamp", film.LAMP_ON, -7, 0.1)            # night and sunrise
cue("small_steps", 786, -15, 0.0); cue("small_steps", 816, -15, 0.0, 1.2)
for f in (812, 828, 844):
    cue("hop_land", f, -17, 0.1)
cue("cheer", 953, -17, 0.15); cue("hop_land", 958, -17, 0.15); cue("sigh", 990, -18, 0.15)

m.run(score="score", out="audio/mix.wav", score_db=-7.0,
      duck=[(film.DRAW_START / film.FPS - 0.3, film.DRAW_END / film.FPS + 0.3, 0.75)])
