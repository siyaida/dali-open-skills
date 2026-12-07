'use client';
// app/providers.tsx — Next.js App Router (Fieldnote example). Wrap {children} in app/layout.tsx with <Providers>.
// On Next.js 15.3+ you can instead call posthog.init in instrumentation-client.ts with the same options.
// Rewrites for /ingest live in next.config.js (examples/proxy/next.config.js).
import posthog from 'posthog-js';
import { PostHogProvider } from 'posthog-js/react';
import { useEffect, type ReactNode } from 'react';

const token = process.env.NEXT_PUBLIC_POSTHOG_KEY; // phc_ only (G12, G13)

export function Providers({ children }: { children: ReactNode }) {
  useEffect(() => {
    if (!token || posthog.__loaded) return;
    posthog.init(token, {
      api_host: '/ingest',
      ui_host: process.env.NEXT_PUBLIC_POSTHOG_UI_HOST ?? 'https://eu.posthog.com',
      defaults: '2026-08-30', // includes history-change pageviews and head script injection (G10)
      person_profiles: 'identified_only',
      capture_exceptions: true,
      tracing_headers: [window.location.hostname, 'api.fieldnote.example'], // hostnames (G18)
      session_recording: { maskAllInputs: true, maskTextSelector: '[data-sensitive]' },
    });
  }, []);

  return <PostHogProvider client={posthog}>{children}</PostHogProvider>;
}
