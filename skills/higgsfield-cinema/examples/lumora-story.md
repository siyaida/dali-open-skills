# Example: "Ideas, built in light" - a 30-second Lumora brand film

Lumora is a fictional AI product studio (lumora.example). Palette: ink `#11141B`, paper
`#F6F4EF`, signal blue `#5B8CFF`, ember `#F2B84B`. Tagline: "Ideas, built in light." /
«أفكار تُبنى من الضوء». The founder character, Sami, is fictional and an adult.

## Beat sheet (9:16, 30.0 s)

| Time | Beat | Source | Shot / camera |
|---|---|---|---|
| 0.0-2.5 | intro | `logo_bumper.py intro` | mark eases in, "Lumora" |
| 2.5-7.5 | s01 dawn desk | Soul establisher -> Kling | wide / slow dolly in |
| 7.5-12.5 | s02 Sami sketches | portrait -> reference keyframe -> Kling | MCU / arc |
| 12.5-17.5 | s03 wall of cards | portrait -> reference keyframe -> Kling | OTS / handheld |
| 17.5-21.5 | ui the product | real app screenshot, still beat | push-in, no AI |
| 21.5-26.5 | s05 logo emergence | `keyframe_tools.py emergence` -> Kling | static / slow push |
| 26.5-30.0 | outro | `logo_bumper.py outro` | tagline + lumora.example |

Every cut changes shot size and camera character (reference 04).

## Voice-over

English (about 20 s, register `brand`):

> Every idea starts small. A page. A pencil. A little light. [warm] Sami keeps at it, one card
> at a time, until the pieces hold together... and the idea is ready to be seen. Lumora. Ideas,
> built in light.

Arabic, Gulf dialect, no tashkeel in the voice script (the on-screen tagline keeps its mark):

> كل فكرة تبدأ صغيرة… ورقة، وقلم، وشوية ضو. [warm] سامي يشتغل عليها ورقة ورقة… لين تركب
> القطع على بعض، وتصير الفكرة جاهزة تنشاف. لومورا… أفكار تبنى من الضوء.

## Commands, in order

Run from a project folder that holds copies of `lumora-jobs.json` and `lumora-film.json`.

```
SK=${CLAUDE_SKILL_DIR}/scripts

# 0. Free: brand stills
python $SK/keyframe_tools.py emergence ${CLAUDE_SKILL_DIR}/assets/lumora-mark.png keyframes/logo-emergence-9x16.jpg --aspect 9:16
python $SK/logo_bumper.py intro --out bumpers/intro-9x16.mp4 --logo ${CLAUDE_SKILL_DIR}/assets/lumora-mark.png --title "Lumora"
python $SK/logo_bumper.py outro --out bumpers/outro-en-9x16.mp4 --logo ${CLAUDE_SKILL_DIR}/assets/lumora-mark.png --title "Lumora" --tagline "Ideas, built in light." --url lumora.example
python $SK/logo_bumper.py outro --out bumpers/outro-ar-9x16.mp4 --logo ${CLAUDE_SKILL_DIR}/assets/lumora-mark.png --title "لومورا" --tagline "أفكار تُبنى من الضوء" --subtitle "Ideas, built in light." --url lumora.example

# 1. Plan the paid visuals (dry run), then run stage by stage under a cap
python $SK/submit.py batch lumora-jobs.json
python $SK/submit.py batch lumora-jobs.json --stage 1 --run --max-usd 2
#    review keyframes/ (faces, hands, aspect) before paying for motion
python $SK/submit.py batch lumora-jobs.json --stage 2 --run --max-usd 2
python $SK/submit.py batch lumora-jobs.json --stage 3 --run --max-usd 6

# 2. Voice and music (dry run first; pick voice ids per reference 05)
python $SK/tts.py audition --voices ID1,ID2 --registers brand,documentary --text-file vo-ar.txt
python $SK/tts.py synth --voice <chosen-id> --text-file vo-en.txt --out audio/vo-en.mp3 --run --max-usd 1 --usd-per-1k-chars <your price>
python $SK/tts.py music --prompt "warm ambient piano and soft pads, calm, a gentle lift at 20 s" --seconds 30 --out audio/bed.mp3

# 3. Assemble both languages
python $SK/build_film.py lumora-film.json --locale en --dry-run
python $SK/build_film.py lumora-film.json --locale en
python $SK/build_film.py lumora-film.json --locale ar
```

The `ui/lumora-board.png` still is a real screenshot of the product; Lumora is fictional, so
supply any app screenshot you have the right to use, or drop the beat and lengthen s05.

For a 16:9 cut: set `"aspect": "16:9"` in both files, change "vertical" to "horizontal" in
the prompts, render 16:9 bumpers, and point the manifest at the `-16x9` files.
