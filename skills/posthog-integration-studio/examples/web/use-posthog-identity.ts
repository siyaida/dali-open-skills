// src/lib/use-posthog-identity.ts — keeps PostHog identity in step with the signed-in user (Fieldnote example).
// Call usePostHogIdentity(user) in the app shell. It runs on every mount and every user change (G14, G16).
import { useEffect } from 'react';
import { posthog } from './posthog';

export interface SessionUser {
  id: string | number; // immutable database ID, never username or email (G15)
  email?: string;
  role?: string;
  companyId?: string | number;
  companyName?: string;
  plan?: string;
}

export function usePostHogIdentity(user: SessionUser | null | undefined): void {
  useEffect(() => {
    if (!user) return;
    const distinctId = String(user.id);
    if (posthog.get_distinct_id() !== distinctId) {
      posthog.identify(distinctId, { email: user.email, role: user.role });
    }
    if (user.companyId != null) {
      // group() is session state: set it again after every reload, not only at login (G16)
      posthog.group('company', String(user.companyId), { name: user.companyName, plan: user.plan });
    }
  }, [user?.id, user?.companyId]); // eslint-disable-line react-hooks/exhaustive-deps
}

// Call from the logout handler before clearing the auth state.
export async function posthogLogout(): Promise<void> {
  posthog.capture('user logged out');
  await new Promise((resolve) => setTimeout(resolve, 300)); // let the queue flush before reset (G17)
  posthog.reset(); // new anonymous ID, super properties and groups cleared
}

// For transports posthog-js does not patch (web workers, custom clients, SSR fetches).
export function posthogTracingHeaders(): Record<string, string> {
  const headers: Record<string, string> = {};
  const sessionId = posthog.get_session_id();
  const distinctId = posthog.get_distinct_id();
  if (sessionId) headers['X-POSTHOG-SESSION-ID'] = sessionId;
  if (distinctId) headers['X-POSTHOG-DISTINCT-ID'] = distinctId;
  return headers;
}
