{{#if RESUME_NOTE}}RESUME NOTE: {{RESUME_NOTE}} Inspect your folder first, reuse everything that exists, keep appending to _work/spend.jsonl, and never pay again for an artefact that is already there.
{{/if}}YOUR JOB, folder "{{P_IMAGES}}": generate the AI image library used by the website, the profile and the films. Use the "image library" row of providers.md: compare price and measured reliability across the allowed providers; a high-quality model through a cheap provider is the target. Hard cap: USD {{CAP_IMAGES}} in total.

Art direction: one coherent series in the brand's palette and mood (read "{{P_BRAND}}/tokens.json" and BRAND.md). No readable text, no logos, no national flags or emblems, no recognisable real people, no real buildings. No faces presented as "the team": hands, silhouettes and backs are fine. Dress people for the company's market and trade, and flag the choice in OPEN-ITEMS so the client can decide.

INVENTED PLACES: any skyline, street, façade, site or interior is a generic invention. Mark it "generic_place": true in the manifest. It must never be captioned or titled as a real place or project, and never sit next to a real address, a city or office line, or the words "visit us".

Produce at least:
- 3 or 4 hero backgrounds (16:9) with clean negative space on one side for text. Make both left-space and right-space variants, because right-to-left languages mirror the layout.
- one image per service in the copy deck (4:3);
- 4 abstract texture or detail plates in the brand materials;
- 2 or 3 portrait plates (4:5) for the profile;
- 4 or 5 cinematic 16:9 stills meant as first frames for image-to-video in the films (slow-push compositions, mapped to the beats in "{{P_COPY}}/video-script.md").

Read each result. Regenerate anything with artefacts, warped hands, fake text or off-palette colour. Then apply ONE chroma-only grade to the whole series (pull stray casts back to the brand palette, leave brightness alone) and measure the share of off-palette pixels before and after.

Deliver: originals/ (untouched), full/ (graded, for print), webp/ (at most 350 KB at 2400 px wide), webp/1280/, and {{RES}} PNGs of the 16:9 images for the films.
Write manifest.json as {"images": [...]}, one entry per image: id, files (original, full, webp, webp1280, video), purpose, aspect, the copy key or film beat it maps to, negative-space side, generic_place, prompt, provider, model, cost, and "alt": {one entry per language in {{LIST}}, written from what the image actually shows}. The website and the profile use these alt texts, not the copy deck. List rejected takes with reasons. Make a contact sheet and Read it.
