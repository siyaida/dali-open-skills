// next.config.js — PostHog reverse proxy through Next.js rewrites (EU Cloud shown).
// For US Cloud use us-assets.i.posthog.com and us.i.posthog.com.
// Specific rules first, catch-all last. No separate /decide or /flags rule is needed.

/** @type {import('next').NextConfig} */
const nextConfig = {
  async rewrites() {
    return [
      { source: '/ingest/static/:path*', destination: 'https://eu-assets.i.posthog.com/static/:path*' },
      { source: '/ingest/array/:path*', destination: 'https://eu-assets.i.posthog.com/array/:path*' },
      { source: '/ingest/:path*', destination: 'https://eu.i.posthog.com/:path*' },
    ];
  },
  // Without this, PostHog API calls with a trailing slash take an extra 308 redirect.
  skipTrailingSlashRedirect: true,
};

module.exports = nextConfig;
