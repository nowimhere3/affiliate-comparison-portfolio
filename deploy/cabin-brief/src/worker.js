// Portable Cloudflare Worker with Static Assets entrypoint: src/worker.js
// Configure GO_ROUTES_JSON via Wrangler secret/env var (never commit affiliate credentials).
const SAFE_TOKEN = /[^A-Za-z0-9_-]+/g;
const clean = (v, max = 48) => String(v || "").trim().replace(SAFE_TOKEN, "-").replace(/^-+|-+$/g, "").slice(0, max) || "unknown";
const DEFAULT_ROUTES = {
  "jettly": {
    "active": false,
    "destination_url": null,
    "fallback_url": "https://jettly.com/",
    "allowlisted_hosts": [
      "jettly.com",
      "www.jettly.com",
      "track.flexlinkspro.com"
    ],
    "sub_id_param": "fobs",
    "sub_id_max_len": 64
  },
  "privjet": {
    "active": false,
    "destination_url": null,
    "fallback_url": "https://www.privjet.net/en",
    "allowlisted_hosts": [
      "www.privjet.net",
      "privjet.net"
    ],
    "sub_id_param": null,
    "sub_id_max_len": 64
  }
};

function handleGoRedirect(offerRaw, request, env) {
  const offer = clean(offerRaw, 64);
  const url = new URL(request.url);
  const page = clean(url.searchParams.get("p"), 48);
  const cta = clean(url.searchParams.get("c"), 32);

  let routes = DEFAULT_ROUTES;
  if (env && env.GO_ROUTES_JSON) {
    try {
      routes = JSON.parse(env.GO_ROUTES_JSON);
    } catch {
      return new Response("Route configuration error", { status: 500, headers: { "Cache-Control": "no-store" } });
    }
  }

  const route = routes[offer];
  if (!route) {
    return new Response("Not found", { status: 404, headers: { "Cache-Control": "no-store, private", "X-Robots-Tag": "noindex, nofollow" } });
  }

  let target = route.fallback_url;
  let outcome = "fallback_inactive";
  if (route.active && route.destination_url) {
    try {
      const dest = new URL(route.destination_url);
      const allowed = (route.allowlisted_hosts || []).map((h) => h.toLowerCase());
      if (dest.protocol === "https:" && allowed.includes(dest.hostname.toLowerCase())) {
        if (route.sub_id_param) {
          dest.searchParams.set(route.sub_id_param, clean(`${page}__${cta}`, Number(route.sub_id_max_len || 64)));
        }
        target = dest.toString();
        outcome = "redirect";
      }
    } catch {
      outcome = "fallback_invalid";
    }
  }

  // Minimal privacy-conscious log (no IP, no cookies, no user identifiers).
  console.log(JSON.stringify({ ts: new Date().toISOString(), offer, page, cta, outcome }));
  return new Response(null, {
    status: 302,
    headers: {
      Location: target,
      "Cache-Control": "no-store, private",
      "X-Robots-Tag": "noindex, nofollow",
    },
  });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const match = url.pathname.match(/^\/go\/([^\/]+)\/?$/);
    if (match) {
      if (request.method !== "GET" && request.method !== "HEAD") {
        return new Response("Method Not Allowed", { status: 405, headers: { "Cache-Control": "no-store" } });
      }
      return handleGoRedirect(decodeURIComponent(match[1]), request, env);
    }
    return env.ASSETS.fetch(request);
  },
};
