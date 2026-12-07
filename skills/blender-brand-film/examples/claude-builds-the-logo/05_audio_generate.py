"""Original score and bespoke sound effects for "Claude builds the logo" (ElevenLabs, paid).

  python scripts/05_audio_generate.py                     dry run: plan + estimate, sends nothing
  python scripts/05_audio_generate.py --max-credits 2500  generate, stop once measured spend reaches the cap
  python scripts/05_audio_generate.py --only score_b,vo_tagline --max-credits 800
Reads ELEVENLABS_API_KEY from the environment. Existing files in audio/src are skipped.
Describe the score with timestamps that match the story beats: the model follows them loosely.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film
from elevenlabs_audio import run

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEC = film.TOTAL / film.FPS

# name: (length in ms, prompt)
MUSIC = {
    "score": (int(SEC * 1000) + 1500, "Original instrumental score for a premium technology brand film. No vocals. "
              "Opens intimate and curious: solo felt piano with a warm analog pad and delicate plucked notes, golden-hour calm. "
              "Around 8 seconds a light, playful pizzicato and soft hand-percussion pulse enters as a small character gets to work. "
              "From 18 seconds it builds steadily with warm strings and a gentle frame drum, purposeful and optimistic. "
              "At 32 seconds it thins to a hushed, starry night passage: sustained strings, soft piano, a single plucked motif. "
              "At 38 seconds a sunrise crescendo blooms: full strings, soft brass, shimmering high notes, emotional and uplifting. "
              "It resolves by 50 seconds on one calm, confident, sustained final chord that rings out. "
              "Modern cinematic, elegant, restrained, beautifully mixed."),
    # version B: a different angle - modern, rhythmic, with a spoken tagline at the end
    "score_b": (int(SEC * 1000) + 1500, "Original instrumental soundtrack for a modern technology brand film. No vocals. "
                "Starts minimal: a soft pulsing analog synth arpeggio and warm sub bass, curious and light, with gentle finger snaps. "
                "Around 8 seconds a playful marimba and plucked synth melody enters with crisp, light electronic percussion, as a small character starts typing. "
                "From 18 seconds a confident mid-tempo groove builds with handclaps, hand percussion and bright plucks, energetic and optimistic. "
                "At 32 seconds it drops to a spacious ambient breakdown: airy pads, a single soft bell motif, night-time calm. "
                "At 38 seconds it lifts into a bright, wide, uplifting finale with full drums, shimmering synths and warm strings. "
                "It lands by 50 seconds on a clean, confident final hit that rings out. Contemporary, polished, premium, hopeful."),
}
# name: (text, preferred premade voice names in order) - used by mix variant b
VOICE = {"vo_tagline": (film.BRAND["tagline"], ["George", "Brian", "Daniel", "Bill", "Adam"])}
# name: (seconds, prompt_influence, prompt)
SFX = {
    "key_a": (0.5, 0.7, "One single soft laptop keyboard key press, close microphone, crisp low-profile scissor switch click, dry, no reverb"),
    "key_b": (0.5, 0.7, "A single quiet laptop key tap, close-up, short clean tactile click, dry studio recording"),
    "key_c": (0.5, 0.7, "Single low-profile keyboard key click with a slightly deeper thock, close microphone, dry"),
    "key_space": (0.6, 0.7, "A single laptop space bar press, soft deeper clack, close microphone, dry"),
    "footsteps": (2.0, 0.6, "Tiny soft rubber toy feet pattering quickly across a wooden desk, very light quick little taps, cute, close microphone, dry"),
    "hop_land": (0.6, 0.7, "A tiny soft rubbery thud of a small toy landing on a wooden surface, single short bounce, dry"),
    "wake": (1.2, 0.5, "A soft warm laptop wake-up tone, single gentle glassy note, subtle and elegant"),
    "chime": (1.8, 0.5, "An elegant warm interface chime, two soft ascending glass bell notes with a gentle shimmer tail, premium, subtle"),
    "stone_a": (1.3, 0.6, "A smooth heavy stone block sliding outward and settling into place with a soft solid thunk, close, tactile, dry"),
    "stone_b": (1.3, 0.6, "Polished stone on stone sliding briefly then seating with a low satisfying knock, close microphone, dry"),
    "drop": (1.2, 0.6, "A small solid metal piece falling onto a wooden desk, one clack then a short rattle as it settles"),
    "strain": (1.8, 0.5, "A tiny cute creature straining with effort, small high-pitched cartoon grunt and squeaks, non-verbal, soft"),
    "idea": (0.8, 0.5, "A tiny bright curious chirp, short cute rising two-note squeak, like a small toy having an idea"),
    "launch": (1.0, 0.6, "A wooden pencil lever snapping down on a desk with a quick whoosh as a small object is flung into the air"),
    "seat": (1.4, 0.6, "A satisfying magnetic metal clunk as a part snaps precisely into place, followed by a subtle warm resonant ring"),
    "lamp": (0.5, 0.8, "A single desk lamp switch click, crisp, close, dry"),
    "polish": (2.5, 0.6, "A soft cloth polishing a smooth lacquered surface in small quick circles, gentle rhythmic rubbing with faint squeaks, close"),
    "cheer": (0.9, 0.5, "A tiny delighted cute creature chirp, short happy high-pitched squeak, non-verbal"),
    "sigh": (1.4, 0.5, "A tiny content creature sigh, soft small exhale, cute, settling down, non-verbal"),
    "dawn": (8.0, 0.4, "Very quiet early morning ambience through a window, a few distant birds, soft warm air, calm, no traffic"),
    "room": (8.0, 0.4, "Quiet warm interior room tone of a calm studio in the late afternoon, very subtle, no hum, no voices"),
}

if __name__ == "__main__":
    run(ROOT, MUSIC, SFX, VOICE)
