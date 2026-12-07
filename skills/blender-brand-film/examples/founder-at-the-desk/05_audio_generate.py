"""Original score and bespoke sound effects for "Founder at the desk" (ElevenLabs, paid).

  python scripts/05_audio_generate.py                     dry run: plan + estimate, sends nothing
  python scripts/05_audio_generate.py --max-credits 2500  generate, stop once measured spend reaches the cap
Reads ELEVENLABS_API_KEY from the environment. Existing files in audio/src are skipped.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film
from elevenlabs_audio import run

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEC = film.TOTAL / film.FPS

MUSIC = {
    "score": (int(SEC * 1000) + 1500, "Original instrumental score for a premium brand film about a founder building something lasting. No vocals. "
              "Opens quiet and thoughtful: a solo cello phrase over a warm low string pad, golden-hour stillness. "
              "Around 6 seconds a gentle piano motif answers the cello, curious and hopeful, as an idea arrives. "
              "From 13 seconds a soft frame-drum pulse and plucked strings carry steady, purposeful work. "
              "At 22 seconds the strings rise in three clear lifts, noble and architectural, like pillars going up. "
              "At 28 seconds a hush: sustained strings and a single cello line, night falling. "
              "At 32 seconds a wide sunrise crescendo: full strings, warm brass, cello and piano together, proud and human. "
              "It resolves by 44 seconds on one calm, confident, sustained chord that rings out. "
              "Modern cinematic, elegant, restrained, beautifully mixed."),
}
# name: (seconds, prompt_influence, prompt)
SFX = {
    "pencil_roll": (2.4, 0.6, "A hexagonal wooden pencil rolling across a sheet of paper on a desk, soft ticking roll that slows and stops, close microphone, dry"),
    "pencil_draw_a": (1.8, 0.7, "A graphite pencil drawing one long confident straight line on textured sketch paper, close microphone, dry, no voice"),
    "pencil_draw_b": (1.0, 0.7, "A graphite pencil sketching four short strokes of a small square on paper, crisp scratch, close microphone, dry"),
    "pencil_tick": (0.5, 0.7, "One quick short pencil stroke on paper, a single flick, close microphone, dry"),
    "staff_tap": (0.9, 0.6, "A wooden staff struck once, firmly, on a thick pad of paper on a desk, a deep soft authoritative thud with a little resonance"),
    "pillar_a": (1.6, 0.6, "A heavy stone column rising smoothly out of the ground with a low grinding rumble, then stopping with a solid thunk, close, dry"),
    "pillar_b": (1.6, 0.6, "A stone pillar sliding upward, deep smooth stone-on-stone rumble ending in a satisfying low knock, close microphone, dry"),
    "crane_creak": (3.0, 0.5, "A brass desk lamp arm slowly swinging under a heavy load, gentle metallic creak and soft strain, subtle, close, dry"),
    "line_tension": (1.2, 0.6, "A thin cord pulling taut with a soft stretch and a small metallic hook click, close microphone, dry"),
    "slab_lift": (1.4, 0.6, "A heavy stone slab lifting off a stone base, short gritty scrape and release, close, dry"),
    "small_steps": (2.0, 0.6, "Small soft footsteps of a tiny toy figure walking across paper, light quick taps, close, dry"),
    "hop_land": (0.6, 0.7, "A tiny soft rubbery thud of a small toy landing on a wooden surface, single short bounce, dry"),
    "idea": (0.8, 0.5, "A tiny bright curious chirp, short cute rising two-note squeak, like a small toy having an idea"),
    "cheer": (0.9, 0.5, "A tiny delighted cute creature chirp, short happy high-pitched squeak, non-verbal"),
    "sigh": (1.4, 0.5, "A tiny content creature sigh, soft small exhale, cute, settling down, non-verbal"),
    "seat": (1.4, 0.6, "A satisfying heavy stone block settling precisely into place, a low solid clunk with a subtle warm resonant ring"),
    "lamp": (0.5, 0.8, "A single desk lamp switch click, crisp, close, dry"),
    "dawn": (8.0, 0.4, "Very quiet early morning ambience through a window, a few distant birds, soft warm air, calm, no traffic"),
    "room": (8.0, 0.4, "Quiet warm interior room tone of a calm studio in the late afternoon, very subtle, no hum, no voices"),
}

if __name__ == "__main__":
    run(ROOT, MUSIC, SFX)
