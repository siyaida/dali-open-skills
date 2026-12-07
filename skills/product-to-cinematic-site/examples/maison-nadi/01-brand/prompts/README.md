# Logo prompts (example)

`A-dome-bowl-drop.txt` is a first-round prompt; `B-refine.txt` is a second-round prompt sent with the best
first-round image as a reference. They describe a construction (pieces, symmetry, what sits in the gap)
and end with the same flat black-on-white style block, which traces cleanly.

This example's `mark-source.png` was not generated from them: it is drawn by `../draw_mark.py` so the
example ships no AI output and rebuilds offline. On a real run:

```
python <skill>/scripts/gen_image.py --list
python <skill>/scripts/gen_image.py logo-A1 <model> prompts/A-dome-bowl-drop.txt --out _raw --aspect 1:1 --cap 3
python <skill>/scripts/gen_image.py logo-B1 <model> prompts/B-refine.txt _raw/logo-A1.png --out _raw --aspect 1:1 --cap 3
```
