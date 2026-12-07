# Gotchas

Read this before launching, and give the relevant section to anyone debugging one agent. Each rule cost
time or money in a real run (run A: a law firm, Arabic + English, researched facts; run B: a building
contractor, French + English + Arabic, dummy data). Rule first, then why.

## Before launch

**Agree the run settings once, before the first agent starts, and keep them in one place.** Run A was
restarted twice in twelve minutes: first to add a cloud GPU for a 4K bumper, then to drop everything to
720p. Each restart threw away the running agents' work. Ask up front: video resolution, stills at master
or draft size, cloud GPU (auto / never / always), spend caps, languages and which one is served at `/`.
They live in `args.json` and the brief's settings section, nowhere else.

**Say separately what resolution stills get.** "720p for now" was meant for video; the stills agent
applied it to the 3D stills, so the profile cover became a 720p render enlarged four times. Stills take
seconds; the pipeline renders them at master sizes unless `stills.master` is false.

**A loose instruction spreads further than its prompt.** "720p for now" was written only into the bumper
and film prompts, yet four other agents cited it. State the scope of every setting ("video only; stills at
master sizes") in the shared block every agent reads.

**Search for the company before writing a word.** One search showed the "law firm from a logo" was a real
firm with published specialisms, a slogan and contact details. Without it the copy would have been
invented. If the company's domain is a holding page, read the Wayback Machine captures.

**Ask which languages when the user says "three languages".** The answer changes every builder. The first
language is served at `/`.

**When the user says the data comes later, stop researching at once.** Write `dummy-facts.json` yourself
before launch so all nine agents share one set of values: identifiers that could match a real company are
zeros, phone numbers come from a range reserved for fiction, no people's names, project cards are
drawings, never AI photographs.

**Know each provider's gaps before promising "everything through one provider".** When checked, treg had
no audio-file transcription and no sound-effect model. See `providers.md`.

**Disk.** Run B used 3.1 GB, 1.1 GB of it the bumper's 16-bit PNG frames. Check free space at scout time.
Delete frames only after the user approves the bumper.

## Running the agents

**An agent that dies leaves no report, and nothing else notices.** In run A the film agent died seven
minutes in on an API error; the others carried on and QA never became ready. Compare what you launched
with `render_prompts.py status`, then re-run with a `--resume` note that lists what already exists (the
twelve paid voice takes, the scripts) so nothing is paid for twice.

**Every paid call goes into `_work/spend.jsonl` as it happens.** That file let the resumed film agent
report a correct total, including the dead run's spend.

**Stop only at a cheap moment.** Stopping right after launch costs minutes; mid-build it costs an hour of
Blender or paid clips.

**An agent killed every ffmpeg on the machine.** It stopped its own runaway encode by process name, which
would have killed other agents' encodes too. The shared rules say: stop only processes you started, by PID.

**"No git" must say "not even read-only".** The QA agent ran `git status`. The project root may sit inside
another repository (a home folder, for instance), so even a read is out of scope.

## Logo

**AI re-render is acceptable for the mark only after registration and a difference check.** It was
accepted in run A because, registered on the source with one scale and one translation, its difference
from the source matte (0.0121) equalled a classical trace of the same pixels (0.0122), and edges sat within
0.3 source px. A straight-edged mark (run B) may be best served by a classical trace snapped to lines.

**Never accept an AI re-render of lettering.** The first attempt re-typeset the wordmark in different
letterforms. Lettering goes through a classical route; an AI pass may clean edges only, scored glyph by
glyph against the classical outline.

**Keep what you measure in the source; do not fix it.** A rim band was 8.1 px on one side and 6.5 px on the
other. It was kept and flagged, because nobody knows whether it is intended.

**Say it is a reconstruction.** Details under one source pixel are rebuilt. Ask the client for the
designer's vector; the kit is built so it can be swapped in.

**Save the script and request of every generative step.** One call from an interrupted run had only its
request JSON left, so that step could not be re-run from scripts.

**No print colour from a JPEG.** Pantone, CMYK and foil values cannot be read from a screen image.

## Copy

**Drafted wording is not the company's wording.** Tagline, vision, mission and commitments written by the
copy agent are printed as fact. They sit in `to_confirm` and OPEN-ITEMS; the delivery message says so.

**Alt texts come from the images, not from the plan.** The first alt texts described suggested concepts;
one would have presented an invented scene as a named real waterfront. They now come from the manifest.

**Budget the voice-over to be read.** 72 Arabic words needed about 41 s; the film had 37.5 s. Aim for about
60 to 65 Arabic or 80 to 85 English words per 40 s film, and mark the clause to drop first.

**Several phone numbers circulate for most small companies.** Print what the company's own pages show; put
the rest in OPEN-ITEMS; keep phone numbers off the film's end card.

**A sourced fact can still be unconfirmed.** A postcode found only on a map listing reached the PDF but
not the site; QA removed it from both. One source that is not the company means `to_confirm`.

**Headings that count are copy, not data.** "Six trades", "64 people", "Six projects" must be reworded if
the real lists differ. `facts-map.json` lists them under `derived`; keep repeated lists (profile projects,
website project cards) in the data so one swap edits both.

## AI images

**Invented places never sit next to a real address.** A generated seafront stood beside the real office
address, and a city name played over an invented hall. Mark such images `generic_place`; keep them off
contact and location pages, and test them against city and office lines, not only the address block.

**Grade the whole series once.** Raw takes came back with slate-blue shadows; one chroma-only grade made
the set coherent without touching brightness.

**Dress and props follow the market.** Hands came out in Western business dress for a Gulf firm. Flag it;
let the client choose.

**"No flags" needs a definition.** A plain standard on a staff was central to one film idea. Write "no
national flags or emblems" if that is what you mean.

## Blender

**At 720p the local GPU beats renting pods.** A mid-range laptop GPU rendered 270 Cycles frames at 720p in
under ten minutes (1.7 to 2.4 s per frame); pods take longer than that to boot. Measure three frames,
extrapolate, rent only when the local estimate is long.

**Contrast depends on camera angle.** Flat dark-on-metal emblems became raised polished metal that reads
dark only because it mirrors a dark room. Past about 40° from frontal they merged with their background.
Record the safe range in BLENDER-NOTES; the bumper stays in it.

**Keep the backdrop value the same in stills and bumper.** The bumper halved the wall albedo, so its black
differed from the hero plates side by side on the site.

**Motion blur is off in a stills file.** The bumper agent switches it on.

**Blender's Python has no shapely.** Do geometry prep in system Python and call it from the build script.

**Two animatic rounds before the final render.** Four problems were found on 480p contact sheets: a
blown-out macro sweep, the wordmark starting off-frame, a pulse greying the wall, a glint washing the mark
white.

**Never leave a pod running.** Name pods `<slug>-bumper-*`, terminate them, then list pods and volumes to
prove it. QA lists them again.

## Sound and motion

**Nobody hears anything in this pipeline.** Voice, music and stings are checked by transcription, pitch,
envelope and loudness only; motion from still frames. Every report and the final message say "not listened
to, not watched" and name what a human should check: the name's pronunciation in each language, music
fit, the half-second after the logo lands.

**Music models ignore the key you ask for.** The sting came out in A major instead of D; three film beds
ignored the requested key. Measure the key, pitch-shift (the beds went down 3 semitones), and ask someone to
listen for artefacts on piano attacks.

**Check TTS by reading it back.** Transcribe every take and compare word for word. Spell names for the
engine (phonetic spelling; vowelled Arabic) and still flag pronunciation for a native ear.

**Pilot one shot on two video models.** One model made cloth flap like a flag in wind (USD 0.60,
rejected); another at 768p was right and cheaper (eight clips USD 2.52).

**A clip that moves the wrong way can be reversed.** The model closed the doors; played backwards they open.

**AI clips are often 24 fps.** Retiming to 30 fps interpolates motion; look at consecutive frames, not one
frame every two seconds.

**Render titles with a browser.** Chromium PNG layers in the brand fonts shape Arabic correctly; ffmpeg
drawtext does not.

## PDFs

**A PDF open in a viewer cannot be overwritten on Windows.** The build now writes `<name>.new.pdf` beside
the locked file. Never close the user's viewer; ask them to close it.

**Verify fonts by rendering, not by font names.** Chromium embeds web fonts as subsets with unhelpful names.

**Letter-spaced labels extract as separated letters** ("C O M P A N Y"), which hurts search and screen
readers. Keep letter-spacing small on labels, or note it.

**Chromium rounds the page size to whole points** (297.0 × 209.9 mm). Tell the printer.

**Print PDFs are RGB, without crop marks, not PDF/X.** Say so; do not call them print-ready.

**Page count in fours.** 20 pages saddle-stitch; 18 do not.

## Website

**Playwright's bundled Chromium has no H.264.** Ship a WebM beside every MP4, pick by `canPlayType`, and test
MP4 in real Chrome (`channel="chrome"`).

**Full-page screenshots misdraw fixed and clipped layers.** Stitch viewport captures instead. A whole
stitched home page is too small to judge: crop the top 900 to 1,800 px at full width.

**Software rendering draws false bands on some cards.** Screenshot with hardware rendering.

**A nav that is a view-transition layer cannot blur what is behind it.** Make the bar opaque once scrolled.

**Decorative lines cross text at some breakpoint.** Motif outlines ran through body text on the home page
and through 24 detail-page titles. Check every width; move the motif to the gutter or behind pictures.

**Gradient text clips Arabic marks.** `background-clip: text` with a gradient dropped every mark below the
baseline. Give it room below the line and check with a script that finds clipped marks.

**The site build copies web films, never masters.** It nearly shipped two 63 MB files.

**`python -m http.server` does not answer range requests.** Seeking restarts the film locally; test seeking
on the real host.

**Relative links everywhere.** The site then works from the hub's `/website/` folder as well as at a root.

**A contact form without a backend sends nothing.** It hands off to e-mail or a messaging app. Say so.

**The website agent finishes before the films.** It wires the fixed filenames and shows a still with "film
coming"; QA copies the films in and re-tests. Expected, not a failure.

## Delivery

**Look at four things yourself before reporting:** the bumper end card, one profile contact sheet, one
film contact sheet, one home-page screenshot. Reports are detailed, but they are still reports.

**Correct yourself in the final message.** In run A the user had been told stills would keep larger sizes
and a cloud GPU would be used; neither happened. The delivery message said so plainly.

**Most screenshots are never opened.** About 25 of 126 were read by the website agent. Report the count;
never "all pages checked".

**The real domain may be a holding page.** It was printed on the film end card, in the profile and in every
canonical URL. Flag it.

**Never publish the client's raw voice note.** A transcript is enough, and only with the user's agreement.

Hub and Netlify traps are in `hub-gate.md`.
