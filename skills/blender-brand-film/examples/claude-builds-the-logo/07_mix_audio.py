"""Mix the score and sound effects of "Claude builds the logo" against the shared timeline (film.py).

  python scripts/07_mix_audio.py              variant a: cinematic score + tiny character voices -> audio/mix.wav
  python scripts/07_mix_audio.py --variant b  modern score, tactile foley only, spoken tagline -> audio/mix_b.wav
  python scripts/07_mix_audio.py --check      cue sheet and missing files, runs nothing
Keep creature and voice-like effects low: they read as cute at -15 to -20 dB and as noise above that.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film
from audio_mix import Mix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VARIANT = sys.argv[sys.argv.index("--variant") + 1] if "--variant" in sys.argv else "a"
S = film.SHOT
m = Mix(ROOT, film.FPS, film.TOTAL)
cue = m.cue

# beds
for f in (0, 190, 380, 570):
    cue("room", f, -30)
cue("room", 740, -32)
cue("dawn", S["S10_sunrise"][0], -24); cue("dawn", S["S10_sunrise"][0] + 180, -24, trim=6.0)
# act one: discover, climb, type (one click per typed character, on its own frame)
cue("footsteps", 111, -15, -0.1, 1.2)
cue("hop_land", 150, -10, -0.2); cue("wake", film.SCREEN_WAKE + 2, -15, -0.2)
for i, (f, ch) in enumerate(film.TYPING):
    slow = i < film.SLOW_CHARS
    name = "key_space" if ch == " " else ("key_a", "key_b", "key_c")[i % 3]
    cue(name, f, -7 if slow else -10, -0.25 + 0.02 * (i % 7))
cue("hop_land", 320, -14, -0.2); cue("hop_land", 331, -13, -0.2)
cue("chime", film.LOGO_ON_SCREEN + 12, -14, -0.15)
cue("cheer", 399, -19, -0.1); cue("hop_land", 405, -15, -0.1); cue("hop_land", 413, -17, -0.1)
# act two: the stone
cue("footsteps", 435, -17, 0.0, 1.4)
for i, n in enumerate(film.LETTERS + ["arch"]):
    cue("stone_a" if i % 2 == 0 else "stone_b", film.EMERGE[n] + 1, -9, 0.1 + 0.04 * i)
cue("stone_b", film.EMERGE[film.FALLER] + 2, -15, 0.2, 0.6)
cue("hop_land", 492, -16, 0.0)
cue("drop", film.FALL1 - 1, -7, 0.2); cue("idea", 571, -20, 0.0)
cue("footsteps", 580, -18, 0.15, 0.6)
cue("strain", 600, -14, 0.15); cue("hop_land", 628, -14, 0.15)
cue("idea", 650, -15, 0.1); cue("footsteps", 656, -16, 0.0, 0.5)
cue("launch", film.STOMP - 1, -7, -0.05); cue("seat", film.SEAT - 1, -6, 0.15)
cue("cheer", 697, -15, -0.05); cue("hop_land", 702, -15, -0.05); cue("hop_land", 710, -17, -0.05)
# act three: night and sunrise
cue("lamp", film.LAMP_ON, -8, 0.3)
cue("polish", 844, -13, -0.05); cue("polish", 866, -14, -0.05, 0.9)
cue("sigh", 896, -16, -0.1)
cue("hop_land", 1066, -15, -0.2); cue("footsteps", 1068, -19, -0.2, 0.8)
cue("sigh", 1120, -17, -0.2)

duck = [(film.TYPE_START / film.FPS - 0.3, film.TYPE_END / film.FPS + 0.3, 0.72)]     # dip the score under the typing
if VARIANT == "b":
    m.drop({"strain", "idea", "cheer", "sigh"})                                        # tactile foley only
    cue("vo_tagline", film.CG_END + 26, -3.0)
    m.run(score="score_b", out="audio/mix_b.wav", score_db=-7.5, duck=duck, late=((film.CG_END + 24) / film.FPS, 0.45))
else:
    m.run(score="score", out="audio/mix.wav", score_db=-7.5, duck=duck)
