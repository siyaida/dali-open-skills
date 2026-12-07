# Accessibility for 3D pages

Read this in step 5, and whenever the 3D is more than decoration (a configurator, a product
viewer, a game-like experience).

## Principles

1. **Content lives in the DOM.** Headings, copy, links, prices and calls to action are HTML.
   The canvas adds atmosphere or a view of the product; it never holds the only copy of
   information. This also keeps the page indexable.
2. **Decorative canvas: hide it.** `aria-hidden="true"` on the canvas or its wrapper, no
   focusable elements inside.
3. **Meaningful canvas: describe it and make it operable.** A product viewer gets
   `role="img"` and an `aria-label` that says what is shown, plus visible buttons for every
   pointer interaction (rotate, zoom, change colour) that work with the keyboard.
4. **Motion is optional.** Respect `prefers-reduced-motion: reduce` everywhere.
5. **No 3D still means a designed page.** A poster replaces the canvas when WebGL/WebGPU is
   missing, the init fails, the context is lost, or Save-Data is on.

## Reduced motion

What to turn off under `prefers-reduced-motion: reduce`:

- Autonomous animation (spinning, floating, particle drift): render still frames only.
- Smooth-scroll hijacking: Lenis 1.3 disables smoothing itself (`respectReducedMotion`
  defaults to true); check any other library.
- Parallax on pointer move and device orientation.
- Camera moves tied to scroll may stay if they are small and directly follow the scroll
  position; big swoops do not.

Vanilla:

```js
const reduced = matchMedia('(prefers-reduced-motion: reduce)')
const sync = () => (reduced.matches ? stopLoopAndRenderOnce() : startLoop())
reduced.addEventListener('change', sync) // users can flip it while the page is open
sync()
```

R3F: `frameloop={reduced ? 'demand' : 'always'}` and call `invalidate()` when scroll or
layout changes (see `templates/r3f-vite/src/App.jsx`).

GSAP: wrap motion in `gsap.matchMedia().add('(prefers-reduced-motion: no-preference)', () => { ... })`
so it is created and reverted automatically when the setting changes.

## Fallbacks

| Case | Detect | Show |
|---|---|---|
| Neither WebGPU nor WebGL2 | `'gpu' in navigator`, `canvas.getContext('webgl2')` | Poster (CSS gradient, image or video still) |
| Init throws | `try/catch` around renderer creation and `await renderer.init()` | Poster |
| Context or device lost | `webglcontextlost` event, `renderer.onDeviceLost` | Dispose, poster |
| Save-Data | `navigator.connection?.saveData` | Poster, skip the download |
| JavaScript off | nothing runs | HTML content, poster from CSS |

R3F's `<Canvas fallback={...}>` renders its children when WebGL is unavailable, but the
starters check before loading R3F at all, which also saves the download.

Make the poster look intended: same composition and colours as the 3D frame, ideally a
still exported from the scene itself.

## Text over a canvas

- The scene's brightness changes over time, so contrast must not depend on it. Put a
  gradient scrim between the canvas and the copy (both starters do).
- Check contrast against the brightest frame the scene can produce, not the first one.
- Never render body text inside WebGL (drei `<Text>`, `Text3D`) unless the same text is also
  in the DOM; canvas text is invisible to screen readers, translation tools and search.

## Input

- Do not attach `OrbitControls` (or wheel listeners) to a full-viewport hero: it captures the
  wheel and touch gestures and the user cannot scroll past it. Use drei
  `<PresentationControls>` with limits, or enable orbiting only after a click on a visible
  "Explore in 3D" button, with a visible exit.
- Pointer-only interactions need a keyboard equivalent and a visible focus state.
- If the canvas sits under the copy, listen for pointer events on the section, not the
  canvas (R3F `eventSource`), so text stays selectable and links clickable.

## Checklist

- [ ] All content readable with 3D off (the smoke test's no-3D run passes).
- [ ] Canvas `aria-hidden`, or labelled with keyboard controls if it carries meaning.
- [ ] Reduced motion: still frame, no smooth scroll, no parallax (smoke test checks the frame).
- [ ] Copy contrast ≥ 4.5:1 (≥ 3:1 for large text) over the brightest scene frame.
- [ ] Page scrolls normally with wheel, touch and keyboard over the canvas.
- [ ] No flashing content: nothing flashes more than three times per second.
