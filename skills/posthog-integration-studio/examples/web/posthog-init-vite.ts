// src/lib/posthog.ts — browser init for a Vite + React app (Fieldnote example).
// Import this file once in main.tsx, before createRoot(). Options checked against posthog-js 1.457.
// If node_modules/posthog-js/skills/posthog-js/references/config.md exists, it wins over this file.
import posthog from 'posthog-js';

const token = import.meta.env.VITE_POSTHOG_KEY as string | undefined; // phc_ project token only (G13)
const apiHost = (import.meta.env.VITE_POSTHOG_HOST as string | undefined) ?? '/ingest'; // your proxy path (G01)
const uiHost = (import.meta.env.VITE_POSTHOG_UI_HOST as string | undefined) ?? 'https://eu.posthog.com'; // match the region (G08)
const apiHostname = (import.meta.env.VITE_API_HOSTNAME as string | undefined) ?? 'api.fieldnote.example';

export function initPostHog(): typeof posthog | null {
  if (!token) {
    if (import.meta.env.DEV) console.info('[posthog] VITE_POSTHOG_KEY not set; analytics off');
    return null;
  }
  posthog.init(token, {
    api_host: apiHost,
    ui_host: uiHost,
    defaults: '2026-08-30', // date-pinned defaults; review the changelog before moving it (G10)
    person_profiles: 'identified_only',
    capture_exceptions: true, // Error Tracking autocapture (G11)
    // Hostnames, not origins: posthog-js matches new URL(url).hostname (G18)
    tracing_headers: [window.location.hostname, apiHostname],
    session_recording: {
      maskAllInputs: true,
      // tender text, client names and uploaded file previews are masked in replays (G21)
      maskTextSelector: '[data-sensitive], .tender-body, .answer-editor',
    },
    enable_recording_console_log: false, // overrides the project setting; keep off unless approved (G20)
    loaded: (ph) => {
      if (import.meta.env.MODE === 'test') ph.opt_out_capturing();
    },
  });
  return posthog;
}

export { posthog };
