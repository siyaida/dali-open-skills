# Session replay privacy

Replay records the DOM. In B2B apps the DOM is full of customer content: tender documents,
contracts, prices, personal data. Decide what to mask before you turn it on; recordings made before
masking stay unmasked (G21). Verified against posthog.com/docs/session-replay/privacy (2026-12-07).

## The levers

| Lever | Covers | Use for |
|---|---|---|
| `session_recording.maskAllInputs` (on by default) | `input`, `textarea`, `select` values | Leave on |
| `session_recording.maskInputOptions` | per input type | Unmask a harmless search box, mask a custom type |
| `session_recording.maskTextSelector` | text of matching elements | Rendered documents, AI drafts, prices |
| `ph-no-capture` class | removes the element from replay and autocapture | Whole panels you never want recorded |
| `session_recording.blockSelector` | blocks matching elements | Embeds, canvases, previews |
| project settings | network payload capture, console logs, canvas | Keep network bodies and console off unless needed (G20) |
| `mask_all_text`, `mask_all_element_attributes` | autocapture only, not replay | Autocapture of labels |

## A simple, auditable pattern

Pick one attribute for "sensitive content" and use it everywhere:

```ts
posthog.init(token, {
  session_recording: {
    maskAllInputs: true,
    maskTextSelector: '[data-sensitive]',
  },
});
```

```tsx
<article data-sensitive className="tender-answer">{draft}</article>
```

`data-sensitive` is this skill's convention, not a PostHog name; any selector works. The scanner
lists candidate surfaces (section 12 of its report); the architect turns them into a table:

| Component | Element | Why |
|---|---|---|
| `TenderViewer.tsx` | document body | customer tender text |
| `AnswerEditor.tsx` | AI draft panel | generated answers |
| `PricingTable.tsx` | table body | commercial terms |

## Check it

Record a session on staging, open it in PostHog, and look at each surface in the table. Masked
text shows as blocks of `*`. Fix leaks by adding the attribute, deploy, record again.

Note for right-to-left languages: masking keeps length and layout, so paragraph shapes remain
visible. If even structure is sensitive, use `ph-no-capture` or `blockSelector` instead.
