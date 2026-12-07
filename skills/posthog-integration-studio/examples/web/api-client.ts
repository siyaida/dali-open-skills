// src/lib/api-client.ts — API client that keeps browser and server events joined (Fieldnote example).
// posthog-js already adds tracing headers to fetch/XHR for hosts in `tracing_headers`.
// This interceptor is a fallback for setups where that patch is not active
// (custom adapters, a different API hostname added later, tests). Harmless when both apply.
import axios from 'axios';
import { posthogTracingHeaders } from './use-posthog-identity';

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? 'https://api.fieldnote.example',
  withCredentials: true,
});

api.interceptors.request.use((config) => {
  for (const [name, value] of Object.entries(posthogTracingHeaders())) {
    if (!config.headers.has(name)) config.headers.set(name, value);
  }
  return config;
});

// The API must allow these headers in CORS (G19):
//   x-posthog-session-id, x-posthog-distinct-id, x-posthog-window-id
// The server treats them as hints only and overwrites identity after auth (G24).
