# Models — which model for which job (verified 2026-12)

Read this when choosing image, video or agent models, or when a model in this table has disappeared.

Model lists change monthly. The table is a starting point checked on 2026-12-07 against OpenRouter's
public model lists; the agents are told to look again before they spend.

## Re-check in one minute (free, no key)

```
python ${CLAUDE_SKILL_DIR}/scripts/gen_image.py --list    # image-output models, newest first
python ${CLAUDE_SKILL_DIR}/scripts/gen_video.py --list    # video models: resolutions, durations, first/last frame
```

They read `https://openrouter.ai/api/v1/models` and `https://openrouter.ai/api/v1/videos/models`.

## Generative jobs

| Job | Recommended (verified 2026-12) | Fallback | Why / watch for |
|---|---|---|---|
| Logo drafts (flat black symbol on white, no text) | `google/gemini-nano-banana-2.1` | `openai/gpt-5.4-image-2`, `google/gemini-3-pro-image` | Run two or three models side by side; the construction prompt matters more than the model |
| Atmosphere stills, mark sent as a reference | `google/gemini-nano-banana-2.1` | `google/gemini-3-pro-image` | Honours `image_config.aspect_ratio`; reject any frame where the mark is redrawn |
| Second frame of a film, made from the first | the model that made the first | — | Same camera, light and object; send the first frame as reference |
| Scroll-scrubbed film with first AND last frame, 1080p | `bytedance/seedance-2.5` | `alibaba/wan-3.0`, `google/veo-3.1` | All three list `first_frame` + `last_frame`; Veo 3.1 takes only 4, 6 or 8 s |
| Loops (8 s or more, silent) | `alibaba/wan-3.0` | `bytedance/seedance-2.5` | Ask for 8 s+; set no audio (`gen_video.py` sends `generate_audio: false` by default) |
| Cheap motion pilot before paying for 1080p | `bytedance/seedance-2.5-flash` (480p/720p) | the flagship at its lowest resolution | Judge the motion on the pilot, then render the keeper |
| Product photos | **never generated** | the maker's own photos | AI packs, labels and faces are off limits |

The reference run (Dec 2026) used the same families one release earlier; its hero film compared two
newest video models and kept the better one. Do the same when the cap allows.

Other providers work as well. If the user already pays for another image or video API, use it and record
the model in `03-assets/manifest.json`; keep the spend cap and the call log.

## Agent models (Claude Code)

| Agent | Model alias | Why |
|---|---|---|
| copy master, engine | `inherit` (the session model) | The two creative pieces; run the session on the strongest model you have |
| transcreators, integrator, QA | `opus` | Judgement, languages, looking at screenshots |
| stills, films | `sonnet` | Tool-driven loops with a budget |

Current Claude models (Dec 2026): Fable 5.2, Opus 5.5, Sonnet 5.5, Haiku 5.5. Agent files use the aliases,
so they follow whatever those aliases point to.

## Site stack (verified 2026-12-07 with `npm view <pkg> version`)

| Package | Version | Note |
|---|---|---|
| `vite` | 8.4.1 | Needs Node 20.19+ or 22.12+; multi-page input through `build.rollupOptions.input` still works |
| `gsap` | 3.15.1 | ScrollTrigger and SplitText ship in the npm package; every GSAP plugin is free since 3.13 (April 2025) |
| `lenis` | 1.3.30 | Smooth scroll; drive it from GSAP's ticker |
| `three` | 0.187.0 | `SVGLoader` + `ExtrudeGeometry` from `three/examples/jsm` (also `three/addons`) |
| `sharp` | 0.35.6 | Image derivatives in the asset sync |
| `@fontsource-variable/fraunces`, `@fontsource-variable/readex-pro`, `@fontsource/ibm-plex-sans-arabic` | 5.3.1 | Self-hosted OFL fonts from npm, no CDN |
| `netlify-cli` | 27.23.0 on npm | Only for the optional deploy; flags in [deploy.md](deploy.md) |

Python: Playwright 1.65, uharfbuzz 0.57, fonttools 4.69, opencv-python 5.1 (PyPI, Dec 2026).
