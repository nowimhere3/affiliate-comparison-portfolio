"""Unit tests for affiliate offer registry, allowlists, attribution, and /go/ adapters."""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest

ENGINE_DIR = Path(__file__).resolve().parent
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

from go_redirect import (  # noqa: E402
    build_route_table,
    render_cloudflare_function,
    render_cloudflare_worker,
    render_htaccess_adapter,
    render_nginx_map,
    render_php_adapter,
    resolve_go_request,
)
from offers import (  # noqa: E402
    OfferConfigError,
    build_destination_url,
    load_offers,
    resolve_action,
    validate_offer,
)
from trust import render_robots_txt  # noqa: E402
from release import build_site_release  # noqa: E402


class OfferRegistryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture_path = ENGINE_DIR / "fixtures" / "offers_test.json"
        self.example_path = ENGINE_DIR / "templates" / "offers.example.json"
        self.offers = load_offers(self.fixture_path, allow_test_hosts=True)

    def test_example_template_validates_and_starts_inactive(self) -> None:
        template_offers = load_offers(self.example_path)
        self.assertGreaterEqual(len(template_offers), 11)
        self.assertEqual(template_offers["agencyanalytics"]["approval_status"], "on_hold")
        for oid, offer in template_offers.items():
            self.assertFalse(offer["active"], f"Template offer {oid} must default to inactive")
            self.assertIsNone(offer["destination_url"], f"Template offer {oid} must have null destination")

    def test_rejects_commission_keys_to_enforce_editorial_independence(self) -> None:
        bad = deepcopy(self.offers["hubspot"])
        bad["commission_rate"] = 0.3
        with self.assertRaises(OfferConfigError):
            validate_offer(bad, allow_test_hosts=True)

    def test_rejects_unallowlisted_destination_or_open_redirect(self) -> None:
        bad = deepcopy(self.offers["hubspot"])
        bad["destination_url"] = "https://evil-redirector.invalid/steal"
        with self.assertRaises(OfferConfigError):
            validate_offer(bad, allow_test_hosts=True)

    def test_rejects_redirect_mode_when_program_forbids_redirects(self) -> None:
        bad = deepcopy(self.offers["highlevel"])
        bad["link_mode"] = "redirect"
        with self.assertRaises(OfferConfigError):
            validate_offer(bad, allow_test_hosts=True)

    def test_rejects_active_unapproved_offer(self) -> None:
        bad = deepcopy(self.offers["systeme-io"])
        bad["active"] = True
        bad["destination_url"] = "https://test-systeme.invalid/?sa=TEST"
        with self.assertRaises(OfferConfigError):
            validate_offer(bad, allow_test_hosts=True)

    def test_preserves_existing_query_params_and_appends_sub_ids(self) -> None:
        # Impact: preserves ?u=crm and appends subId1
        hs_url = build_destination_url(self.offers["hubspot"], page_id="review-hubspot", cta_id="hero")
        self.assertIn("u=crm", hs_url)
        self.assertIn("subId1=review-hubspot__hero", hs_url)

        # PartnerStack: appends sid
        pd_url = build_destination_url(self.offers["pipedrive"], page_id="review-pipedrive", cta_id="card")
        self.assertEqual(pd_url, "https://test-ps.invalid/PartnerTest?sid=review-pipedrive__card")

        # HighLevel direct mode: preserves fp_ref and appends fp_sid
        hl_url = build_destination_url(self.offers["highlevel"], page_id="crm-pricing", cta_id="box")
        self.assertIn("fp_ref=TEST_HL_000", hl_url)
        self.assertIn("fp_sid=crm-pricing__box", hl_url)

        # FlexOffers / Jettly: preserves foid/foc and appends fobs
        jt_url = build_destination_url(self.offers["jettly"], page_id="review-jettly", cta_id="cta")
        self.assertIn("foid=1234", jt_url)
        self.assertIn("foc=1", jt_url)
        self.assertIn("fobs=review-jettly__cta", jt_url)

        # PrivJet: no sub-IDs supported, preserves ?ref=TESTCODE cleanly
        pj_url = build_destination_url(self.offers["privjet"], page_id="review-privjet", cta_id="cta")
        self.assertEqual(pj_url, "https://test-privjet.invalid/en?ref=TESTCODE")

    def test_resolve_action_preview_vs_production_and_inactive(self) -> None:
        # Preview mode stays untracked even with approved fixture config
        prev = resolve_action(
            self.offers,
            "hubspot",
            fallback_url="https://test-hubspot.invalid/crm",
            fallback_label="Visit HubSpot pricing",
            page_id="review-hubspot",
            cta_id="review-cta",
            production=False,
        )
        self.assertFalse(prev.is_commercial)
        self.assertEqual(prev.href, "https://test-hubspot.invalid/crm")
        self.assertNotIn("sponsored", prev.rel)

        # Production direct mode (HighLevel)
        hl_prod = resolve_action(
            self.offers,
            "highlevel",
            fallback_url="https://test-vendor.invalid/pricing",
            fallback_label="Visit HighLevel",
            page_id="review-highlevel",
            cta_id="review-cta",
            production=True,
        )
        self.assertTrue(hl_prod.is_commercial)
        self.assertTrue(hl_prod.href.startswith("https://test-vendor.invalid/"))
        self.assertIn("fp_sid=review-highlevel__review-cta", hl_prod.href)
        self.assertIn("sponsored", hl_prod.rel)

        # Production redirect mode (HubSpot)
        hs_prod = resolve_action(
            self.offers,
            "hubspot",
            fallback_url="https://test-hubspot.invalid/crm",
            fallback_label="Visit HubSpot",
            page_id="review-hubspot",
            cta_id="review-cta",
            production=True,
        )
        self.assertTrue(hs_prod.is_commercial)
        self.assertEqual(hs_prod.href, "/go/hubspot?p=review-hubspot&c=review-cta")
        self.assertIn("sponsored", hs_prod.rel)

        # Production inactive / on_hold offer falls back safely
        aa_prod = resolve_action(
            self.offers,
            "agencyanalytics",
            fallback_url="https://test-aa.invalid/pricing",
            fallback_label="Visit AgencyAnalytics pricing",
            page_id="dashthis-vs-agencyanalytics",
            cta_id="calc",
            production=True,
        )
        self.assertFalse(aa_prod.is_commercial)
        self.assertEqual(aa_prod.href, "https://test-aa.invalid/pricing")
        self.assertNotIn("sponsored", aa_prod.rel)


class GoRedirectTests(unittest.TestCase):
    def setUp(self) -> None:
        self.offers = load_offers(ENGINE_DIR / "fixtures" / "offers_test.json", allow_test_hosts=True)
        self.routes = build_route_table(self.offers, "stack-ledger")

    def test_direct_only_offer_excluded_from_redirect_table(self) -> None:
        self.assertNotIn("highlevel", self.routes)
        self.assertIn("hubspot", self.routes)
        self.assertIn("systeme-io", self.routes)

    def test_go_resolution_no_cache_and_no_pii_logging(self) -> None:
        res = resolve_go_request(
            self.routes,
            "hubspot",
            site="stack-ledger",
            page_id="review-hubspot",
            cta_id="hero cta!",
            timestamp="2026-12-16T00:00:00Z",
        )
        self.assertEqual(res["status"], 302)
        self.assertIn("subId1=review-hubspot__hero-cta", res["location"])
        self.assertEqual(res["headers"]["Cache-Control"], "no-store, private")
        self.assertEqual(res["headers"]["X-Robots-Tag"], "noindex, nofollow")
        # Confirm no PII fields in log payload
        self.assertEqual(
            set(res["log"].keys()),
            {"ts", "site", "offer", "page", "cta", "outcome"},
        )
        self.assertEqual(res["log"]["outcome"], "redirect")

    def test_inactive_offer_redirects_to_safe_untracked_fallback(self) -> None:
        res = resolve_go_request(self.routes, "systeme-io", site="stack-ledger", page_id="index", cta_id="dir")
        self.assertEqual(res["status"], 302)
        self.assertEqual(res["location"], "https://test-systeme.invalid/pricing")
        self.assertEqual(res["log"]["outcome"], "fallback_inactive")

    def test_unknown_offer_returns_404_not_open_redirect(self) -> None:
        res = resolve_go_request(self.routes, "https://evil.com", site="stack-ledger")
        self.assertEqual(res["status"], 404)
        self.assertIsNone(res["location"])

    def test_runtime_tampered_unallowlisted_host_falls_back_safely(self) -> None:
        tampered = deepcopy(self.routes)
        tampered["hubspot"]["destination_url"] = "https://unallowlisted-attacker.invalid/phish"
        res = resolve_go_request(tampered, "hubspot", site="stack-ledger")
        self.assertEqual(res["status"], 302)
        self.assertEqual(res["location"], "https://test-hubspot.invalid/crm")
        self.assertEqual(res["log"]["outcome"], "fallback_invalid")

    def test_portable_adapters_contain_required_headers_and_routes(self) -> None:
        cf = render_cloudflare_function()
        cw = render_cloudflare_worker(build_route_table(load_offers(ENGINE_DIR / "templates" / "offers.example.json"), "stack-ledger"))
        php = render_php_adapter()
        hta = render_htaccess_adapter()
        ngx = render_nginx_map(self.routes)
        self.assertIn("no-store, private", cf)
        self.assertIn("GO_ROUTES_JSON", cf)
        self.assertIn("env.ASSETS.fetch", cw)
        self.assertIn("DEFAULT_ROUTES", cw)
        self.assertIn("no-store, private", php)
        self.assertIn("allowlisted_hosts", php)
        self.assertIn("RewriteRule ^go/([a-z0-9-]+)/?$", hta)
        self.assertIn("hubspot", ngx)
        self.assertNotIn("highlevel", ngx)

    def test_cloudflare_worker_runtime_and_robots_indexing_guard(self) -> None:
        import subprocess

        # 1. Verify robots.txt keeps indexing off until explicitly authorized.
        self.assertEqual(render_robots_txt("", allow_indexing=False), "User-agent: *\nDisallow: /\n")
        pre_prod = render_robots_txt("https://example.com", allow_indexing=False)
        self.assertIn("Disallow: /", pre_prod)
        self.assertNotIn("Sitemap:", pre_prod)

        auth_prod = render_robots_txt("https://example.com", allow_indexing=True)
        self.assertIn("Sitemap: https://example.com/sitemap.xml", auth_prod)
        self.assertIn("User-agent: GPTBot\nDisallow: /", auth_prod)
        self.assertIn("User-agent: OAI-SearchBot\nAllow: /\nDisallow: /go/", auth_prod)

        # 2. Verify generated Cloudflare Worker ESM executes accurately in Node.
        default_routes = build_route_table(
            load_offers(ENGINE_DIR / "templates" / "offers.example.json"),
            "stack-ledger",
        )
        worker_src = render_cloudflare_worker(default_routes)
        with tempfile.TemporaryDirectory() as tmp:
            w_path = Path(tmp) / "worker.mjs"
            runner = Path(tmp) / "run.mjs"
            w_path.write_text(worker_src, encoding="utf-8")
            runner.write_text(
                f"""import worker from './worker.mjs';
import assert from 'node:assert/strict';

const envWithRoutes = {{
  GO_ROUTES_JSON: {json.dumps(json.dumps(self.routes))},
  ASSETS: {{ fetch: async (req) => new Response('static:' + new URL(req.url).pathname, {{ status: 200 }}) }},
}};
const envFallbackOnly = {{
  ASSETS: envWithRoutes.ASSETS,
}};

// Live approved redirect preserves params + subId1 + no-store headers.
const r1 = await worker.fetch(new Request('https://example.com/go/hubspot?p=review-hubspot&c=hero'), envWithRoutes);
assert.equal(r1.status, 302);
assert.ok(r1.headers.get('Location').includes('subId1=review-hubspot__hero'));
assert.equal(r1.headers.get('Cache-Control'), 'no-store, private');
assert.equal(r1.headers.get('X-Robots-Tag'), 'noindex, nofollow');

// Without GO_ROUTES_JSON secret configured, defaults to safe untracked fallback instead of 500.
const r2 = await worker.fetch(new Request('https://example.com/go/hubspot?p=index&c=dir'), envFallbackOnly);
assert.equal(r2.status, 302);
assert.ok(r2.headers.get('Location').startsWith('https://www.hubspot.com/'));

// Unknown or direct-only slug returns 404.
const r3 = await worker.fetch(new Request('https://example.com/go/highlevel'), envWithRoutes);
assert.equal(r3.status, 404);

// Non-GET/HEAD on /go/* returns 405.
const r4 = await worker.fetch(new Request('https://example.com/go/hubspot', {{ method: 'POST' }}), envWithRoutes);
assert.equal(r4.status, 405);

// Normal pages pass through directly to ASSETS.
const r5 = await worker.fetch(new Request('https://example.com/highlevel-real-cost.html'), envFallbackOnly);
assert.equal(r5.status, 200);
assert.equal(await r5.text(), 'static:/highlevel-real-cost.html');
console.log('Cloudflare Worker runtime tests PASSED');
""",
                encoding="utf-8",
            )
            proc = subprocess.run(
                ["node", str(runner)],
                cwd=tmp,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=True,
            )
            self.assertIn("Cloudflare Worker runtime tests PASSED", proc.stdout)

    def test_release_packager_preserves_index_guard_until_authorized(self) -> None:
        import os

        try:
            # 1. Production origin WITHOUT --allow-indexing must keep indexing disabled cleanly.
            pre_cb = build_site_release("cabin-brief", origin="https://example.com", allow_indexing=False)
            self.assertFalse(pre_cb["allow_indexing"])
            self.assertFalse(pre_cb["has_sitemap"])
            cb_dist = ENGINE_DIR.parent / "sites" / "cabin-brief" / "dist"
            self.assertIn("Disallow: /", (cb_dist / "robots.txt").read_text(encoding="utf-8"))
            self.assertIn("noindex,nofollow", (cb_dist / "index.html").read_text(encoding="utf-8"))

            # 2. Authorized indexing with OFFERS_JSON env injection produces canonical, AI crawler policy, & adapters.
            fixture_json = (ENGINE_DIR / "fixtures" / "offers_test.json").read_text(encoding="utf-8")
            with tempfile.TemporaryDirectory() as tmp:
                old_offers_json = os.environ.get("OFFERS_JSON")
                old_allow_test = os.environ.get("ALLOW_TEST_HOSTS")
                os.environ["OFFERS_JSON"] = fixture_json
                os.environ["ALLOW_TEST_HOSTS"] = "1"
                try:
                    auth_sl = build_site_release(
                        "stack-ledger",
                        origin="https://example.com",
                        allow_indexing=True,
                        export_portable=Path(tmp),
                    )
                finally:
                    if old_offers_json is None:
                        os.environ.pop("OFFERS_JSON", None)
                    else:
                        os.environ["OFFERS_JSON"] = old_offers_json
                    if old_allow_test is None:
                        os.environ.pop("ALLOW_TEST_HOSTS", None)
                    else:
                        os.environ["ALLOW_TEST_HOSTS"] = old_allow_test

                self.assertTrue(auth_sl["allow_indexing"])
                self.assertTrue(auth_sl["has_sitemap"])
                sl_dist = ENGINE_DIR.parent / "sites" / "stack-ledger" / "dist"
                sm = (sl_dist / "sitemap.xml").read_text(encoding="utf-8")
                self.assertIn("highlevel-real-cost.html", sm)
                self.assertIn("a2p-10dlc-guide.html", sm)
                self.assertIn("disclosure.html", sm)
                idx_head = (sl_dist / "index.html").read_text(encoding="utf-8").split("</head>", 1)[0]
                self.assertIn('<link rel="canonical" href="https://example.com/">', idx_head)
                self.assertNotIn("noindex,nofollow", idx_head)
                self.assertTrue((Path(tmp) / "stack-ledger" / "cloudflare" / "src" / "worker.js").exists())
                self.assertTrue((Path(tmp) / "stack-ledger" / "cpanel" / "go" / "index.php").exists())
                self.assertTrue((Path(tmp) / "stack-ledger" / "nginx" / "go_map.conf").exists())
        finally:
            # Always restore local preview editions after testing release builds.
            build_site_release("stack-ledger", origin="", allow_indexing=False)
            build_site_release("cabin-brief", origin="", allow_indexing=False)


if __name__ == "__main__":
    unittest.main()
