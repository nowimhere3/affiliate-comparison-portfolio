"""Portable first-party /go/ redirect resolver and host-adapter exporter.

Supports ordinary PHP/cPanel shared hosting, Cloudflare Pages Functions,
and Nginx redirect maps from a single allowlisted route table.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.parse import urlparse

from offers import (
    _sanitize_token,
    build_destination_url,
    is_offer_live,
    load_offers,
)


def build_route_table(offers: dict[str, dict], site: str) -> dict[str, dict]:
    """Build a minimal allowlisted route table for one site without commission data."""
    routes: dict[str, dict] = {}
    for oid, offer in sorted(offers.items()):
        if offer["site"] != site:
            continue
        if offer["link_mode"] != "redirect" or not offer["redirect_permitted"]:
            continue
        routes[oid] = {
            "active": is_offer_live(offer),
            "destination_url": offer["destination_url"] if is_offer_live(offer) else None,
            "fallback_url": offer["fallback_url"],
            "allowlisted_hosts": [h.lower() for h in offer["allowlisted_hosts"]],
            "sub_id_param": (offer.get("tracking") or {}).get("sub_id_param"),
            "sub_id_max_len": int((offer.get("tracking") or {}).get("sub_id_max_len", 64)),
        }
    return routes


def resolve_go_request(
    routes: dict[str, dict],
    offer_id: str,
    *,
    site: str,
    page_id: str = "",
    cta_id: str = "",
    timestamp: str | None = None,
) -> dict:
    """Resolve a /go/<offer> click to an allowlisted HTTPS redirect + privacy-safe log."""
    clean_offer = _sanitize_token(offer_id, 64)
    clean_page = _sanitize_token(page_id, 48)
    clean_cta = _sanitize_token(cta_id, 32)
    ts = timestamp or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    route = routes.get(clean_offer)
    if not route:
        return {
            "status": 404,
            "location": None,
            "headers": {
                "Cache-Control": "no-store, private",
                "X-Robots-Tag": "noindex, nofollow",
            },
            "log": {
                "ts": ts,
                "site": site,
                "offer": clean_offer,
                "page": clean_page,
                "cta": clean_cta,
                "outcome": "not_found",
            },
        }

    # Reconstruct minimal offer dict to reuse shared allowlist + sub-ID builder.
    pseudo_offer = {
        "active": bool(route.get("active")),
        "approval_status": "approved" if route.get("active") else "not_applied",
        "destination_url": route.get("destination_url"),
        "fallback_url": route["fallback_url"],
        "allowlisted_hosts": route["allowlisted_hosts"],
        "tracking": {
            "sub_id_param": route.get("sub_id_param"),
            "sub_id_max_len": route.get("sub_id_max_len", 64),
        },
    }

    raw_dest = route.get("destination_url")
    allowed = {h.lower() for h in route["allowlisted_hosts"]}
    if not route.get("active") or not raw_dest:
        target = route["fallback_url"]
        outcome = "fallback_inactive"
    else:
        raw_parsed = urlparse(raw_dest)
        if raw_parsed.scheme != "https" or not raw_parsed.hostname or raw_parsed.hostname.lower() not in allowed:
            target = route["fallback_url"]
            outcome = "fallback_invalid"
        else:
            target = build_destination_url(pseudo_offer, page_id=clean_page, cta_id=clean_cta)
            outcome = "redirect"

    return {
        "status": 302,
        "location": target,
        "headers": {
            "Location": target,
            "Cache-Control": "no-store, private",
            "Pragma": "no-cache",
            "X-Robots-Tag": "noindex, nofollow",
        },
        "log": {
            "ts": ts,
            "site": site,
            "offer": clean_offer,
            "page": clean_page,
            "cta": clean_cta,
            "outcome": outcome,
        },
    }


def _cloudflare_resolve_helper_js(default_routes: dict[str, dict] | None = None) -> str:
    default_json = json.dumps(default_routes or {}, indent=2)
    return f"""const SAFE_TOKEN = /[^A-Za-z0-9_-]+/g;
const clean = (v, max = 48) => String(v || "").trim().replace(SAFE_TOKEN, "-").replace(/^-+|-+$/g, "").slice(0, max) || "unknown";
const DEFAULT_ROUTES = {default_json};

function handleGoRedirect(offerRaw, request, env) {{
  const offer = clean(offerRaw, 64);
  const url = new URL(request.url);
  const page = clean(url.searchParams.get("p"), 48);
  const cta = clean(url.searchParams.get("c"), 32);

  let routes = DEFAULT_ROUTES;
  if (env && env.GO_ROUTES_JSON) {{
    try {{
      routes = JSON.parse(env.GO_ROUTES_JSON);
    }} catch {{
      return new Response("Route configuration error", {{ status: 500, headers: {{ "Cache-Control": "no-store" }} }});
    }}
  }}

  const route = routes[offer];
  if (!route) {{
    return new Response("Not found", {{ status: 404, headers: {{ "Cache-Control": "no-store, private", "X-Robots-Tag": "noindex, nofollow" }} }});
  }}

  let target = route.fallback_url;
  let outcome = "fallback_inactive";
  if (route.active && route.destination_url) {{
    try {{
      const dest = new URL(route.destination_url);
      const allowed = (route.allowlisted_hosts || []).map((h) => h.toLowerCase());
      if (dest.protocol === "https:" && allowed.includes(dest.hostname.toLowerCase())) {{
        if (route.sub_id_param) {{
          dest.searchParams.set(route.sub_id_param, clean(`${{page}}__${{cta}}`, Number(route.sub_id_max_len || 64)));
        }}
        target = dest.toString();
        outcome = "redirect";
      }}
    }} catch {{
      outcome = "fallback_invalid";
    }}
  }}

  // Minimal privacy-conscious log (no IP, no cookies, no user identifiers).
  console.log(JSON.stringify({{ ts: new Date().toISOString(), offer, page, cta, outcome }}));
  return new Response(null, {{
    status: 302,
    headers: {{
      Location: target,
      "Cache-Control": "no-store, private",
      "X-Robots-Tag": "noindex, nofollow",
    }},
  }});
}}"""


def render_cloudflare_function(default_routes: dict[str, dict] | None = None) -> str:
    """Return a portable Cloudflare Pages Function for /go/[offer]."""
    helper = _cloudflare_resolve_helper_js(default_routes)
    return f"""// Portable Cloudflare Pages Function: functions/go/[offer].js
// Configure GO_ROUTES_JSON in Cloudflare Pages environment variables (never commit secrets).
{helper}

export async function onRequestGet({{ params, request, env }}) {{
  return handleGoRedirect(params.offer, request, env);
}}
"""


def render_cloudflare_worker(default_routes: dict[str, dict] | None = None) -> str:
    """Return a Cloudflare Workers Static Assets entrypoint handling /go/<offer> + ASSETS."""
    helper = _cloudflare_resolve_helper_js(default_routes)
    return f"""// Portable Cloudflare Worker with Static Assets entrypoint: src/worker.js
// Configure GO_ROUTES_JSON via Wrangler secret/env var (never commit affiliate credentials).
{helper}

export default {{
  async fetch(request, env) {{
    const url = new URL(request.url);
    const match = url.pathname.match(/^\\/go\\/([^\\/]+)\\/?$/);
    if (match) {{
      if (request.method !== "GET" && request.method !== "HEAD") {{
        return new Response("Method Not Allowed", {{ status: 405, headers: {{ "Cache-Control": "no-store" }} }});
      }}
      return handleGoRedirect(decodeURIComponent(match[1]), request, env);
    }}
    return env.ASSETS.fetch(request);
  }},
}};
"""


def render_php_adapter() -> str:
    """Return a portable PHP /go/ adapter for cPanel / Apache / LiteSpeed shared hosting."""
    return """<?php
// Portable cPanel / shared-hosting /go/ handler (place routes.json outside webroot or block via .htaccess).
declare(strict_types=1);
header('Cache-Control: no-store, private');
header('Pragma: no-cache');
header('X-Robots-Tag: noindex, nofollow');

$clean = static function (?string $v, int $max = 48): string {
    $s = preg_replace('/[^A-Za-z0-9_-]+/', '-', trim((string)$v));
    $s = trim((string)$s, '-');
    return $s !== '' ? substr($s, 0, $max) : 'unknown';
};

$routesPath = getenv('GO_ROUTES_PATH') ?: (__DIR__ . '/../../private/go_routes.json');
$routes = is_readable($routesPath) ? json_decode((string)file_get_contents($routesPath), true) : null;
if (!is_array($routes)) {
    http_response_code(500);
    exit('Route configuration unavailable');
}

$offer = $clean($_GET['offer'] ?? '', 64);
$page = $clean($_GET['p'] ?? '', 48);
$cta = $clean($_GET['c'] ?? '', 32);

if (!isset($routes[$offer])) {
    http_response_code(404);
    exit('Not found');
}

$route = $routes[$offer];
$target = $route['fallback_url'];
$outcome = 'fallback_inactive';

if (!empty($route['active']) && !empty($route['destination_url'])) {
    $parts = parse_url($route['destination_url']);
    $host = strtolower($parts['host'] ?? '');
    $allowed = array_map('strtolower', $route['allowlisted_hosts'] ?? []);
    if (($parts['scheme'] ?? '') === 'https' && $host !== '' && in_array($host, $allowed, true)) {
        $target = $route['destination_url'];
        if (!empty($route['sub_id_param'])) {
            $sep = strpos($target, '?') === false ? '?' : '&';
            $maxLen = (int)($route['sub_id_max_len'] ?? 64);
            $subVal = $clean($page . '__' . $cta, $maxLen);
            $target .= $sep . rawurlencode($route['sub_id_param']) . '=' . rawurlencode($subVal);
        }
        $outcome = 'redirect';
    } else {
        $outcome = 'fallback_invalid';
    }
}

$logPath = getenv('GO_LOG_PATH') ?: (__DIR__ . '/../../private/go_clicks.jsonl');
$event = json_encode(['ts' => gmdate('c'), 'offer' => $offer, 'page' => $page, 'cta' => $cta, 'outcome' => $outcome]);
@file_put_contents($logPath, $event . "\\n", FILE_APPEND | LOCK_EX);

header('Location: ' . $target, true, 302);
exit;
"""


def render_htaccess_adapter() -> str:
    """Return Apache/LiteSpeed rewrite rules routing /go/<offer> to /go/index.php."""
    return """RewriteEngine On
RewriteRule ^go/([a-z0-9-]+)/?$ /go/index.php?offer=$1 [QSA,L]
"""


def render_nginx_map(routes: dict[str, dict]) -> str:
    """Return an Nginx map + location snippet with no-store headers."""
    lines = ["# Portable Nginx /go/ map (include inside http {} block)"]
    lines.append("map $go_offer $go_target {")
    lines.append("    default \"\";")
    for oid, r in sorted(routes.items()):
        dest = r["destination_url"] if (r["active"] and r["destination_url"]) else r["fallback_url"]
        lines.append(f"    {oid} \"{dest}\";")
    lines.append("}")
    lines.append("")
    lines.append("# Inside server {} block:")
    lines.append("# location ~ ^/go/([a-z0-9-]+)$ {")
    lines.append("#     set $go_offer $1;")
    lines.append("#     if ($go_target = \"\") { return 404; }")
    lines.append("#     add_header Cache-Control \"no-store, private\" always;")
    lines.append("#     add_header X-Robots-Tag \"noindex, nofollow\" always;")
    lines.append("#     return 302 $go_target;")
    lines.append("# }")
    return "\n".join(lines) + "\n"


def export_adapters(
    offers_path: Path,
    output_root: Path,
    site: str,
    *,
    allow_test_hosts: bool = False,
) -> Path:
    """Write portable /go/ route tables and host adapters into output_root/<site>/."""
    offers = load_offers(offers_path, allow_test_hosts=allow_test_hosts)
    routes = build_route_table(offers, site)
    out = Path(output_root) / site
    (out / "cloudflare" / "src").mkdir(parents=True, exist_ok=True)
    (out / "cloudflare" / "functions" / "go").mkdir(parents=True, exist_ok=True)
    (out / "cpanel" / "go").mkdir(parents=True, exist_ok=True)
    (out / "nginx").mkdir(parents=True, exist_ok=True)

    (out / "go_routes.json").write_text(json.dumps(routes, indent=2) + "\n", encoding="utf-8")
    (out / "cloudflare" / "src" / "worker.js").write_text(
        render_cloudflare_worker(), encoding="utf-8"
    )
    (out / "cloudflare" / "functions" / "go" / "[offer].js").write_text(
        render_cloudflare_function(), encoding="utf-8"
    )
    (out / "cpanel" / "go" / "index.php").write_text(render_php_adapter(), encoding="utf-8")
    (out / "cpanel" / ".htaccess.go").write_text(render_htaccess_adapter(), encoding="utf-8")
    (out / "nginx" / "go_map.conf").write_text(render_nginx_map(routes), encoding="utf-8")
    return out
