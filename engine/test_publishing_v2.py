"""Tests for the V2 publishing methodology: evidence register, standards, video evaluation and quality gates."""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
INTEL = ROOT / "engine" / "intelligence"
SITE = ROOT / "sites" / "stack-ledger"
for path in (INTEL, SITE):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
if str(ROOT / "engine") not in sys.path:
    sys.path.insert(0, str(ROOT / "engine"))

from discovery import OpportunityError, merge_opportunities, validate_opportunity  # noqa: E402
from evidence import load_register, practice_tiers, render_register_markdown, validate_register  # noqa: E402
from profiles import load_profile  # noqa: E402
from quality_gates import run_quality_gates  # noqa: E402
from standards import assess_opportunity_readiness  # noqa: E402
from video import VideoCandidateError, evaluate_video_candidate, render_video_card  # noqa: E402

LIVE_SEEDS = INTEL / "seeds" / "stack-ledger-live-2026-12-16.json"
OLD_SEEDS = INTEL / "seeds" / "stack-ledger-seeds.json"
AS_OF = "2026-12-16"


def candidate(**over) -> dict:
    base = {
        "video_id": "abcdefghijk", "title": "Test video", "channel": "Some Channel", "category": "independent_tutorial",
        "published_date": "2026-10-01", "embeddable": True, "sponsorship": "none_found",
        "creator_credibility": "practitioner", "version_match": "matches", "relevance": 2, "educational_value": 2,
    }
    base.update(over)
    return base


PAGE = (
    '<!doctype html><html lang="en"><head><title>{title}</title><meta name="viewport" content="width=device-width">'
    '{robots}<script type="application/ld+json">{{"dateModified":"{modified}"}}</script></head><body><main>'
    '<h1>{title}</h1><h2>One</h2><h2>Two</h2><h2>Three</h2><ul><li>x</li></ul>{extra}'
    '<p>' + ("Source-checked documentation text with enough words to be readable without scripts. " * 6) + '</p>'
    '</main></body></html>'
)


def write_site(tmp: Path, pages: dict[str, dict], robots: str = "Disallow") -> None:
    for name, kw in pages.items():
        args = {"title": name, "robots": '<meta name="robots" content="noindex,nofollow">', "modified": AS_OF, "extra": ""}
        args.update(kw)
        (tmp / f"{name}.html").write_text(PAGE.format(**args), encoding="utf-8")
    (tmp / "robots.txt").write_text("User-agent: *\nDisallow: /\n" if robots == "Disallow" else "User-agent: *\nAllow: /\n", encoding="utf-8")


def gates(pages: dict[str, dict], **kw):
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        write_site(tmp, pages, **kw)
        return run_quality_gates(tmp, as_of_date=AS_OF)


def kinds(result: dict, bucket: str) -> set[str]:
    return {d["gate"] for d in result[bucket]}


class EvidenceRegisterTests(unittest.TestCase):
    def test_register_is_complete_and_classified(self) -> None:
        reg = load_register()
        self.assertEqual(validate_register(reg), [])
        classes = {e["class"] for e in reg["entries"]}
        self.assertEqual(classes, {"A", "B", "C", "D"})

    def test_class_a_never_rests_on_secondary_or_vendor_sources(self) -> None:
        reg = load_register()
        for e in reg["entries"]:
            if e["class"] == "A":
                self.assertNotIn(e["evidence_quality"], ("vendor_study", "secondary_reported"), e["id"])

    def test_validator_catches_missing_fields_and_misclassification(self) -> None:
        reg = load_register()
        reg["entries"].append({"id": "A-99", "class": "A", "practice": "x", "source": "y", "evidence_quality": "vendor_study",
                               "source_date": "z", "expected_benefit": "", "effort": "huge", "evaluation_method": "m"})
        problems = " ".join(validate_register(reg))
        self.assertIn("missing expected_benefit", problems)
        self.assertIn("effort", problems)
        self.assertIn("Downgrade", problems)

    def test_tiers_feed_the_maintenance_audit(self) -> None:
        tiers = practice_tiers()
        for key in ("proven_practices", "promising_practices", "experimental_hypotheses", "rejected_hacks"):
            self.assertTrue(tiers[key], key)
        self.assertTrue(any("llms.txt" in t for t in tiers["rejected_hacks"]))

    def test_checked_in_markdown_matches_the_register(self) -> None:
        md = ROOT / "docs" / "intelligence" / "research-evidence-register.md"
        if md.exists():
            self.assertEqual(md.read_text(encoding="utf-8").replace("\r\n", "\n"), render_register_markdown())


class VideoEvaluationTests(unittest.TestCase):
    def test_verified_fresh_independent_video_embeds(self) -> None:
        ev = evaluate_video_candidate(candidate(), as_of=AS_OF)
        self.assertEqual(ev["decision"], "embed")

    def test_unknown_date_and_sponsorship_never_pass_as_independent(self) -> None:
        ev = evaluate_video_candidate(candidate(published_date=None, sponsorship="unknown"), as_of=AS_OF)
        self.assertEqual(ev["decision"], "link_only")
        self.assertEqual(ev["scores"]["freshness"], 0)

    def test_vendor_video_with_unknown_date_embeds_with_caveat(self) -> None:
        ev = evaluate_video_candidate(candidate(published_date=None, creator_credibility="vendor_official",
                                                category="vendor_walkthrough", sponsorship="unknown"), as_of=AS_OF)
        self.assertEqual(ev["decision"], "embed_with_caveat")

    def test_hard_rejects(self) -> None:
        for over in ({"embeddable": False}, {"version_match": "outdated"}, {"sponsorship": "undisclosed_suspected"},
                     {"relevance": 0}, {"policy_flags": ["circumvents_platform_rules"]}):
            ev = evaluate_video_candidate(candidate(**over), as_of=AS_OF)
            self.assertEqual(ev["decision"], "reject", over)

    def test_video_published_before_the_relevant_change_is_not_fresh(self) -> None:
        ev = evaluate_video_candidate(candidate(published_date="2026-01-10"), as_of=AS_OF, relevant_change_date="2026-03-23")
        self.assertEqual(ev["scores"]["freshness"], 0)
        self.assertIn("before the relevant change", " ".join(ev["notes"]))

    def test_old_video_on_evergreen_topic_can_pass_when_max_age_is_none(self) -> None:
        ev = evaluate_video_candidate(candidate(published_date="2022-01-01"), as_of=AS_OF, max_age_days=None)
        self.assertEqual(ev["scores"]["freshness"], 2)

    def test_invalid_records_raise(self) -> None:
        with self.assertRaises(VideoCandidateError):
            evaluate_video_candidate(candidate(video_id="short"), as_of=AS_OF)
        with self.assertRaises(VideoCandidateError):
            evaluate_video_candidate(candidate(sponsorship="maybe"), as_of=AS_OF)

    def test_card_is_click_to_load_with_a_no_javascript_link(self) -> None:
        c = candidate()
        html = render_video_card(c, evaluate_video_candidate(c, as_of=AS_OF))
        self.assertNotIn("<iframe", html)
        self.assertIn("https://www.youtube.com/watch?v=abcdefghijk", html)
        self.assertIn("<button", html)
        self.assertIn("hidden", html)
        self.assertIn("Some Channel", html)

    def test_link_only_candidates_cannot_be_rendered_as_embeds(self) -> None:
        c = candidate(published_date=None, sponsorship="unknown")
        with self.assertRaises(VideoCandidateError):
            render_video_card(c, evaluate_video_candidate(c, as_of=AS_OF))


class ReadinessTests(unittest.TestCase):
    def setUp(self) -> None:
        self.profile = load_profile(INTEL / "profiles" / "stack-ledger.json")
        self.opp = json.loads(LIVE_SEEDS.read_text(encoding="utf-8"))["opportunities"][0]

    def test_complete_record_is_ready(self) -> None:
        self.assertEqual(assess_opportunity_readiness(self.opp)["blocking"], [])

    def test_ready_to_build_without_competitive_analysis_blocks(self) -> None:
        opp = dict(self.opp, status="ready_to_build", competitive_answers=[], original_contribution="")
        result = assess_opportunity_readiness(opp)
        self.assertFalse(result["ready"])
        self.assertTrue(any("competing answers" in b for b in result["blocking"]))
        self.assertTrue(any("original contribution" in b for b in result["blocking"]))

    def test_early_stage_records_receive_advice_not_blocks(self) -> None:
        opp = dict(self.opp, status="discovered", competitive_answers=[], original_contribution="", defensible_reason_to_exist="")
        result = assess_opportunity_readiness(opp)
        self.assertTrue(result["ready"])
        self.assertTrue(result["advisory"])

    def test_missing_video_plan_is_only_advisory(self) -> None:
        opp = dict(self.opp, video_plan=[])
        result = assess_opportunity_readiness(opp)
        self.assertEqual(result["blocking"], [])
        self.assertTrue(any("video" in a.lower() for a in result["advisory"]))

    def test_fabricated_metrics_are_rejected_even_when_nested(self) -> None:
        bad = json.loads(json.dumps(self.opp))
        bad["competitive_answers"][0]["search_volume"] = 1200
        with self.assertRaises(OpportunityError):
            validate_opportunity(bad, self.profile)
        bad2 = json.loads(json.dumps(self.opp))
        bad2["evidence_items"][0]["keyword_difficulty"] = 40
        with self.assertRaises(OpportunityError):
            validate_opportunity(bad2, self.profile)

    def test_malformed_competitive_answer_is_rejected(self) -> None:
        bad = json.loads(json.dumps(self.opp))
        del bad["competitive_answers"][0]["overlooks"]
        with self.assertRaises(OpportunityError):
            validate_opportunity(bad, self.profile)


class LiveDiscoveryBatchTests(unittest.TestCase):
    def setUp(self) -> None:
        self.profile = load_profile(INTEL / "profiles" / "stack-ledger.json")
        self.live = json.loads(LIVE_SEEDS.read_text(encoding="utf-8"))["opportunities"]
        self.old = json.loads(OLD_SEEDS.read_text(encoding="utf-8"))["opportunities"]

    def test_at_least_ten_new_opportunities_none_duplicating_existing_seeds(self) -> None:
        self.assertGreaterEqual(len(self.live), 10)
        old_keys = {o["topic_key"] for o in self.old}
        self.assertFalse(old_keys & {o["topic_key"] for o in self.live})
        fps = [validate_opportunity(o, self.profile)["fingerprint"] for o in self.live]
        self.assertEqual(len(fps), len(set(fps)))

    def test_every_record_carries_dated_sourced_evidence_and_no_fabricated_metrics(self) -> None:
        for o in self.live:
            self.assertTrue(o["evidence_items"], o["id"])
            for ev in o["evidence_items"]:
                self.assertTrue(ev["source"].startswith("https://"), o["id"])
                self.assertRegex(ev["date"], r"^\d{4}-\d{2}-\d{2}$")
            self.assertNotIn("search_volume", json.dumps(o))

    def test_unverified_topics_are_held_not_built(self) -> None:
        held = [o for o in self.live if o["topic_key"] in ("hl-wallet-failed-payment-behaviour", "lc-phone-vs-own-twilio", "a2p-resubmission-fee-conflict")]
        self.assertEqual(len(held), 3)
        self.assertTrue(all(o["action_type"] == "hold_pending_verification" for o in held))

    def test_merging_the_batch_twice_is_idempotent(self) -> None:
        first, stats1 = merge_opportunities(self.old, self.live, self.profile)
        second, stats2 = merge_opportunities(first, self.live, self.profile)
        self.assertEqual(stats1["added"], len(self.live))
        self.assertEqual(stats2["added"], 0)
        self.assertEqual(len(first), len(second))


class QualityGateTests(unittest.TestCase):
    def test_clean_preview_site_has_no_blocking_defects(self) -> None:
        result = gates({"a": {}, "b": {}})
        self.assertEqual(result["blocking_defects"], [])

    def test_mixed_noindex_and_indexable_pages_block(self) -> None:
        result = gates({"a": {}, "b": {"robots": '<link rel="canonical" href="https://x.test/b.html">'}})
        self.assertIn("preview_noindex", kinds(result, "blocking_defects"))

    def test_preview_with_sitemap_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            write_site(tmp, {"a": {}})
            (tmp / "sitemap.xml").write_text("<urlset/>", encoding="utf-8")
            result = run_quality_gates(tmp, as_of_date=AS_OF)
        self.assertIn("preview_noindex", kinds(result, "blocking_defects"))

    def test_commercial_link_without_sponsored_rel_blocks(self) -> None:
        result = gates({"a": {"extra": '<p>How we are funded: affiliate links.</p><a href="/go/hl">Try</a>'}})
        self.assertIn("commercial_link_rel", kinds(result, "blocking_defects"))

    def test_commercial_link_before_disclosure_blocks_and_after_passes(self) -> None:
        before = gates({"a": {"extra": '<a href="/go/hl" rel="sponsored nofollow">Try</a><p>affiliate</p>'}})
        self.assertIn("disclosure_before_commercial_link", kinds(before, "blocking_defects"))
        after = gates({"a": {"extra": '<p>Affiliate disclosure: we may earn a commission.</p><a href="/go/hl" rel="sponsored nofollow">Try</a>'}})
        self.assertNotIn("disclosure_before_commercial_link", kinds(after, "blocking_defects"))

    def test_unofficial_iframe_blocks_and_official_lazy_iframe_passes(self) -> None:
        bad = gates({"a": {"extra": '<iframe src="https://evil.test/embed/x" title="v"></iframe>'}})
        self.assertIn("video_embed_safety", kinds(bad, "blocking_defects"))
        good = gates({"a": {"extra": '<iframe src="https://www.youtube-nocookie.com/embed/abcdefghijk" title="v" loading="lazy"></iframe>'}})
        self.assertEqual(good["blocking_defects"], [])

    def test_eager_official_iframe_is_advisory_only(self) -> None:
        result = gates({"a": {"extra": '<iframe src="https://www.youtube-nocookie.com/embed/abcdefghijk" title="v"></iframe>'}})
        self.assertEqual(result["blocking_defects"], [])
        self.assertIn("video_embed_safety", kinds(result, "advisory"))

    def test_video_card_needs_attribution_and_a_no_js_link(self) -> None:
        card = '<figure class="video-card" data-yt-id="abcdefghijk" data-yt-category="vendor_walkthrough"><div></div></figure>'
        result = gates({"a": {"extra": card}})
        self.assertIn("video_embed_safety", kinds(result, "blocking_defects"))

    def test_future_and_mismatched_dates_block(self) -> None:
        future = gates({"a": {"modified": "2027-01-05"}})
        self.assertIn("date_integrity", kinds(future, "blocking_defects"))
        mismatch = gates({"a": {"extra": "<p>Prices checked 2026-11-01.</p>"}})
        self.assertIn("date_integrity", kinds(mismatch, "blocking_defects"))

    def test_guarantee_language_blocks_but_superlatives_only_advise(self) -> None:
        guar = gates({"a": {"extra": "<p>Guaranteed approval for every campaign.</p>"}})
        self.assertIn("misleading_commercial_claim", kinds(guar, "blocking_defects"))
        sup = gates({"a": {"extra": "<p>This is the cheapest option.</p>"}})
        self.assertEqual(sup["blocking_defects"], [])
        self.assertIn("misleading_commercial_claim", kinds(sup, "advisory"))

    def test_prices_without_any_source_link_block(self) -> None:
        result = gates({"a": {"extra": "<p>Plans cost $10, $20 and $30 a month.</p>"}})
        self.assertIn("unsupported_claims", kinds(result, "blocking_defects"))
        sourced = gates({"a": {"extra": '<p>Plans cost $10, $20 and $30 checked 2026-12-16.</p><a href="https://vendor.test/pricing">Source</a>'}})
        self.assertNotIn("unsupported_claims", kinds(sourced, "blocking_defects"))

    def test_broken_links_and_anchors_block(self) -> None:
        result = gates({"a": {"extra": '<a href="missing.html">x</a><a href="b.html#nope">y</a>'}, "b": {}})
        details = " ".join(d["detail"] for d in result["blocking_defects"])
        self.assertIn("Broken local link", details)
        self.assertIn("Missing anchor", details)

    def test_duplicate_title_blocks(self) -> None:
        result = gates({"a": {"title": "Same title"}, "b": {"title": "Same title"}})
        self.assertIn("duplicate_intent", kinds(result, "blocking_defects"))

    def test_thin_page_is_advisory_never_blocking(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            (tmp / "thin.html").write_text(
                '<!doctype html><html lang="en"><head><title>Thin</title><meta name="robots" content="noindex,nofollow"></head>'
                '<body><h1>Thin</h1><p>' + "A short but true note. " * 20 + '</p></body></html>', encoding="utf-8")
            (tmp / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
            result = run_quality_gates(tmp, as_of_date=AS_OF)
        self.assertEqual(result["blocking_defects"], [])
        self.assertIn("thin_or_unstructured", kinds(result, "advisory"))

    def test_page_with_no_readable_text_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            (tmp / "empty.html").write_text('<!doctype html><html lang="en"><head><title>E</title></head><body><h1>E</h1><div id="app"></div></body></html>', encoding="utf-8")
            result = run_quality_gates(tmp, as_of_date=AS_OF)
        self.assertIn("static_answer_present", kinds(result, "blocking_defects"))


class BuiltSiteTests(unittest.TestCase):
    """Run only after sites/stack-ledger/build.py has produced dist/."""

    def setUp(self) -> None:
        self.dist = SITE / "dist"
        if not (self.dist / "highlevel-wallet-auto-recharge.html").exists():
            self.skipTest("Stack Ledger dist not built")

    def test_built_site_has_zero_blocking_defects(self) -> None:
        result = run_quality_gates(self.dist, profile=load_profile(INTEL / "profiles" / "stack-ledger.json"), as_of_date=AS_OF)
        self.assertEqual(result["blocking_defects"], [], json.dumps(result["blocking_defects"], indent=1))

    def test_new_pages_render_video_cards_without_loading_third_party_players(self) -> None:
        wallet = (self.dist / "highlevel-wallet-auto-recharge.html").read_text(encoding="utf-8")
        self.assertIn('class="video-card"', wallet)
        self.assertNotIn("<iframe", wallet)
        rejected = (self.dist / "highlevel-a2p-campaign-rejected.html").read_text(encoding="utf-8")
        self.assertNotIn('class="video-card"', rejected)
        self.assertIn("Not embedded", rejected)

    def test_page_rates_equal_calculator_rates(self) -> None:
        import billing_pages

        js = (SITE / "hl-calc.js").read_text(encoding="utf-8")

        def rate(name: str) -> float:
            return float(re.search(name + r":([0-9.]+)", js).group(1))

        self.assertEqual(billing_pages.RATES["number_monthly"], rate("numberMonthly"))
        self.assertEqual(billing_pages.RATES["sms_segment"], rate("smsSegment"))
        self.assertEqual(billing_pages.RATES["email_per_thousand"], rate("emailPerThousand"))
        blended = (billing_pages.RATES["voice_out"] + billing_pages.RATES["voice_in"]) / 2
        self.assertAlmostEqual(blended, rate("voiceMinute"), places=6)

    def test_wallet_example_total_matches_the_calculator_preset(self) -> None:
        import billing_pages

        js = (SITE / "hl-calc.js").read_text(encoding="utf-8")
        preset = re.search(r"'growing-agency':\{[^}]*numbers:(\d+),sms:(\d+),voice:(\d+),emails:(\d+)", js)
        numbers, sms, voice, emails = (int(x) for x in preset.groups())
        expected = numbers * 1.15 + sms * 0.00747 + voice * 0.014125 + emails / 1000 * 0.675
        self.assertAlmostEqual(billing_pages.wallet_example()["total"], expected, places=6)

    def test_new_pages_are_in_the_profile_inventory_and_linked(self) -> None:
        profile = load_profile(INTEL / "profiles" / "stack-ledger.json")
        slugs = {i["slug"] for i in profile["content_inventory"]}
        self.assertTrue({"highlevel-wallet-auto-recharge", "highlevel-a2p-campaign-rejected"} <= slugs)
        real_cost = (self.dist / "highlevel-real-cost.html").read_text(encoding="utf-8")
        self.assertIn("highlevel-wallet-auto-recharge.html", real_cost)
        a2p = (self.dist / "a2p-10dlc-guide.html").read_text(encoding="utf-8")
        self.assertIn("highlevel-a2p-campaign-rejected.html", a2p)


if __name__ == "__main__":
    unittest.main()
