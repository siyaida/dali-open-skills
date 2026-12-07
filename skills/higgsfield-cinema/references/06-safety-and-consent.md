# 06 - Content safety and consent

These are rules first and filter workarounds second. Moderation behaviour was observed in
2026-04; the billing facts were verified 2026-12-07.

## Hard rules

- **No photorealistic minors.** Do not generate realistic children, as subjects or as
  bystanders. Cast adults. If the story needs a child, it is told through an adult (an adult
  son or daughter, an elderly parent) or through objects and places.
- **Only use a real person's likeness or voice with their consent**, in writing, for this
  use. That covers portraits from photos, look-alike prompts, voice clones and "in the style
  of" a named person. No public figures without a licence.
- **No impersonation of real brands or organisations.** Use the client's own assets, or a
  clearly fictional brand for examples (Lumora here).
- Real places come from real, licensed photos (reference 09), not from generated imitations.
  Keep sacred and culturally sensitive sites respectful: wide, unhurried, never stylised for
  shock, and only with the client's agreement.

## What the moderation filter rejected (observed 2026-04)

- A portrait prompt for a young child: accepted, ran, then ended `nsfw` with no image.
- Background mentions of small children ("a mother with her toddler behind her").
- Romantic contact between named characters (sometimes); family embraces passed.

The emotional beat almost always survives an adult swap:

| Risky | Safe |
|---|---|
| parent and young child | adult child and elderly parent |
| grandparent and grandchild | elderly mother and adult daughter |
| family with small children in the background | blurred silhouettes of passers-by, no age markers |

## When a job ends `nsfw`

1. It is terminal and, per the 2026-12 billing docs, not charged (observed 2026-04: it
   appeared billed; check your balance).
2. Rewrite the prompt without the flagged element.
3. `submit.py batch jobs.json --reset <id>` so the next run submits a fresh request (the
   journal otherwise keeps the rejected one).

## Audit before a paid batch

- Any age under 18 stated or implied ("little", "small", "girl", "boy", "child")? Rewrite.
- Any real, named person or a look-alike? Consent on file, or remove.
- Romantic framing between characters? Soften to platonic or remove.
- Real logo or brand that is not the client's? Remove.
- Sacred or sensitive site? Real licensed photo, wide framing, client sign-off.
