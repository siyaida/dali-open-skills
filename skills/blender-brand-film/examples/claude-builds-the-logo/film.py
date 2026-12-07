"""Single source of truth for "Claude builds the logo": shots, typing timeline, story beats.

Imported by the Blender scene builder, the laptop-screen renderer and the audio mixer, so key
presses, screen text and key-click sounds always share the same frame numbers.
Pure standard library on purpose (Blender's Python imports it as-is). Run it to print the shot list.
"""
FPS = 24
RES = (3840, 2160)
TEXT = "Build something that matters."
BRAND = dict(name="Lumora", tagline="Ideas, built in light.",
             ink="#11141B", paper="#F6F4EF", accent="#5B8CFF", warm="#F2B84B",
             font_regular="Inter-Regular.ttf", font_bold="Inter-Bold.ttf")   # assets/fonts; built-in font if missing
VIEW_TRANSFORM = "AgX"        # "Standard" when the film's point is the logo's exact colours

# name, first frame, last frame (exclusive), one-line intent
SHOTS = [
    ("S01_discover",   0,    108,  "Golden hour wide. Slow push-in finds the companion beside the sleeping laptop."),
    ("S02_climb",      108,  180,  "Medium. It trots to the laptop and hops onto the keyboard. The screen wakes."),
    ("S03_keys",       180,  222,  "Macro on the keys. It hops letter to letter; keys dip under its feet."),
    ("S03b_ecu",       222,  264,  "Extreme close-up tracking its feet: single keys bottoming out."),
    ("S04_screen",     264,  348,  "Screen close-up. 'Build something that matters.' completes."),
    ("S05_design",     348,  432,  "Over-the-shoulder. The logo resolves on screen; it looks up at it."),
    ("S06_construct",  432,  576,  "Desk. The letters and the arch rise out of the stone one by one."),
    ("S07_struggle",   576,  720,  "The spark pops out and falls; too heavy to lift, so a pencil-and-eraser seesaw flings it home."),
    ("S08_macro",      720,  840,  "Macro dolly along the bevels while the day drains into night."),
    ("S09_night",      840,  912,  "Night. Lamp-lit, the companion polishes a letter."),
    ("S10_sunrise",    912,  1056, "Sunrise. Low wide lens: the logo as architecture."),
    ("S11_proud",      1056, 1152, "It stands proud beside the sculpture, then settles."),
    ("S12_endcard",    1152, 1260, "2D end card: exact logo + tagline (composited, not Cycles)."),
]
SHOT = {n: (a, b) for n, a, b, _ in SHOTS}
CG_END = SHOT["S12_endcard"][0]          # frames [0, CG_END) are rendered in 3D
TOTAL = SHOTS[-1][2]
LAST_CAM = "S11_proud"                   # the end card starts where the logo sits in this camera's last frame

# ---- typing --------------------------------------------------------------------------------
TYPE_START = 190          # first key lands
SLOW_CHARS = 12           # "Build someth" at hop pace (seen in the macro shot)
SLOW_STEP = 6             # frames per key while hopping
FAST_STEP = 3             # frames per key once the rhythm is found (seen on screen)
SCREEN_WAKE = 150         # laptop wakes when the companion lands on the palm rest
LOGO_ON_SCREEN = 352      # text hands over to the logo artboard
LOGO_SETTLED = 400


def typing_events():
    """[(frame, char)] - the frame on which each character's key bottoms out."""
    ev, f = [], TYPE_START
    for i, ch in enumerate(TEXT):
        ev.append((f, ch))
        f += SLOW_STEP if i < SLOW_CHARS - 1 else FAST_STEP
    return ev


TYPING = typing_events()
TYPE_END = TYPING[-1][0]
assert TYPE_END < SHOT["S04_screen"][1] - 20, TYPE_END


def typed_text(frame):
    return "".join(ch for f, ch in TYPING if f <= frame)


# ---- keyboard layout (shared by the 3D keys and the hop targets) ---------------------------
ROWS = ["`1234567890-=", "qwertyuiop[]\\", "asdfghjkl;'", "zxcvbnm,./"]
ROW_OFFSET = [0.0, 1.5, 1.8, 2.3]       # in key pitches, from the left edge of the key field


def key_for_char(ch):
    ch = ch.lower()
    if ch == " ":
        return "space"
    for r in ROWS:
        if ch in r:
            return ch
    raise KeyError(ch)


# ---- light clock: 0 golden hour, 1 dusk, 2 night, 3 sunrise --------------------------------
TIME_KEYS = [(0, 0.0), (700, 0.25), (760, 1.0), (830, 2.0), (912, 2.0), (913, 3.0), (1152, 3.25)]

# ---- story beats shared by the animation and the sound mix (frames) ------------------------
# piece names are the ids in assets/logo_src/lumora-mark.svg (see assets/logo_traced.json)
LETTERS = ["L", "U", "M", "O", "R", "A"]
EMERGE = {"L": 440, "U": 458, "M": 476, "O": 494, "R": 512, "A": 530, "arch": 546, "spark": 554}
EMERGE_LEN = 15
FALLER = "spark"                   # the piece that overshoots, falls and is flung home by the seesaw
FALL0, FALL1 = 566, 573            # it tips out of the stone and drops to the desk
STOMP = 676                        # the companion lands on the pencil seesaw
SEAT = 690                         # the spark docks
LAMP_ON = 800

if __name__ == "__main__":
    for n, a, b, d in SHOTS:
        print(f"{n:14s} {a:5d}-{b:5d}  {(b - a) / FPS:4.1f}s  {d}")
    print("total %.1fs (%d frames, %d in 3D), typing %d-%d" % (TOTAL / FPS, TOTAL, CG_END, TYPE_START, TYPE_END))
