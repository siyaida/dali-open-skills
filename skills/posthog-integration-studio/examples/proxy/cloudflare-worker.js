// Cloudflare Worker: PostHog reverse proxy on a route such as app.fieldnote.example/ingest/*
// EU Cloud shown; for US use us.i.posthog.com and us-assets.i.posthog.com.

const PREFIX = '/ingest';
const API_HOST = 'eu.i.posthog.com';
const ASSET_HOST = 'eu-assets.i.posthog.com';

export default {
  async fetch(request) {
    const url = new URL(request.url);
    if (!url.pathname.startsWith(PREFIX + '/')) {
      return fetch(request); // not ours: pass through to the origin
    }

    const path = url.pathname.slice(PREFIX.length); // keeps the leading slash
    const isAsset = path.startsWith('/static/') || path.startsWith('/array/');
    const upstream = `https://${isAsset ? ASSET_HOST : API_HOST}${path}${url.search}`;

    const forwarded = new Request(upstream, request);
    forwarded.headers.delete('cookie'); // PostHog does not need your app's cookies
    return fetch(forwarded);
  },
};
