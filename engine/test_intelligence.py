"""Unit and integration tests for the reusable Distribution Intelligence Engine V1."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
INTEL = ROOT / "engine" / "intelligence"
if str(INTEL) not in sys.path:
    sys.path.insert(0, str(INTEL))

from discovery import (  # noqa: E402
    OpportunityError,
    build_interceptor_seed_record,
    classify_evidence_status,
    merge_opportunities,
    score_opportunity,
    validate_opportunity,
)
from distribution import (  # noqa: E402
    NumericalConsistencyError,
    build_verified_hl_video_script,
    generate_distribution_queue,
    verify_calculator_claim,
)
from feedback import (  # noqa: E402
    empty_performance_snapshot,
    load_performance_feedback,
    summarize_revenue_ledger,
)
from maintenance import audit_seo_geo_practices, run_maintenance_audit  # noqa: E402
from pipeline import run_intelligence_cycle  # noqa: E402
from profiles import ProfileError, load_profile, validate_profile  # noqa: E402


class IntelligenceEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.sl_profile = load_profile(INTEL / "profiles" / "stack-ledger.json")
        self.cb_profile = load_profile(INTEL / "profiles" / "cabin-brief.json")
        self.fx_profile = load_profile(INTEL / "profiles" / "sample-leadgen-saas.fixture.json")
        self.sl_seeds = json.loads((INTEL / "seeds" / "stack-ledger-seeds.json").read_text(encoding="utf-8"))
        self.cb_seeds = json.loads((INTEL / "seeds" / "cabin-brief-seeds.json").read_text(encoding="utf-8"))
        self.fx_seeds = json.loads((INTEL / "seeds" / "sample-leadgen-saas-seeds.fixture.json").read_text(encoding="utf-8"))

    def test_profiles_validate_and_block_secrets(self) -> None:
        self.assertEqual(self.sl_profile["monetization_model"], "affiliate")
        self.assertEqual(self.fx_profile["monetization_model"], "direct_lead")
        self.assertTrue(self.fx_profile["is_fixture"])

        bad = dict(self.sl_profile)
        bad["products_and_offers"] = [{"id": "highlevel", "url": "https://example.com/?fp_ref=secret123"}]
        with self.assertRaises(ProfileError):
            validate_profile(bad)

        missing = dict(self.sl_profile)
        missing.pop("editorial_requirements")
        with self.assertRaises(ProfileError):
            validate_profile(missing)

    def test_opportunity_validation_rejects_fabricated_metrics(self) -> None:
        sample = dict(self.sl_seeds["opportunities"][0])
        bad = dict(sample, search_volume=12000)
        with self.assertRaises(OpportunityError):
            validate_opportunity(bad, self.sl_profile)

        bad_kd = dict(sample, keyword_difficulty=42)
        with self.assertRaises(OpportunityError):
            validate_opportunity(bad_kd, self.sl_profile)

    def test_evidence_classification_and_held_offer_guard(self) -> None:
        self.assertEqual(classify_evidence_status([]), "hypothesis")
        self.assertEqual(classify_evidence_status([{"is_observed": True}]), "observed")
        self.assertEqual(
            classify_evidence_status([{"is_observed": True}, {"is_observed": False}]),
            "mixed",
        )

        aa_opp = next(o for o in self.sl_seeds["opportunities"] if o["relevant_offer"] == "agencyanalytics")
        validated = validate_opportunity(aa_opp, self.sl_profile)
        self.assertEqual(validated["action_type"], "hold_pending_verification")
        self.assertIn("agencyanalytics", validated["priority"]["held_reason"].lower())

    def test_deduplication_and_idempotent_merge(self) -> None:
        base = self.sl_seeds["opportunities"][:3]
        ic = build_interceptor_seed_record(
            opp_id="SL-IC-TEST-1",
            publication="stack-ledger",
            term="What is white-label reporting?",
            topic_key="white-label-reporting",
            buyer_segment="small-agency-owner",
            business_problem="Sharing client logins exposes raw dashboards",
            desired_outcome="Branded client portal reports",
            buying_trigger="Monthly reporting deadline",
            relevant_offer="dashthis",
            next_action="Compare white-label reporting tiers in DashThis vs AgencyAnalytics",
        )
        merged1, s1 = merge_opportunities([], base + [ic], self.sl_profile)
        self.assertEqual(s1["added"], 4)
        self.assertEqual(s1["merged"], 0)

        # Re-run with an updated note on the first record — should merge without duplicating.
        dup = dict(base[0], long_tail_queries=base[0]["long_tail_queries"] + ["a2p 10dlc timeline"])
        merged2, s2 = merge_opportunities(merged1, [dup], self.sl_profile)
        self.assertEqual(s2["added"], 0)
        self.assertEqual(s2["merged"], 1)
        self.assertEqual(len(merged2), 4)
        merged_rec = next(m for m in merged2 if m["id"] == base[0]["id"])
        self.assertIn("a2p 10dlc timeline", merged_rec["long_tail_queries"])

    def test_stack_ledger_covers_all_five_awareness_stages(self) -> None:
        ic_records = [
            build_interceptor_seed_record(publication="stack-ledger", **ic)
            for ic in self.sl_seeds["interceptor_seeds"]
        ]
        all_opps = self.sl_seeds["opportunities"] + ic_records
        stages = {o["awareness_stage"] for o in all_opps}
        self.assertEqual(stages, {1, 2, 3, 4, 5})
        self.assertGreaterEqual(len(all_opps), 15)

    def test_numerical_consistency_reconciles_hl_video_math(self) -> None:
        # Exact solo math in hl-calc.js is $108.21/mo (reconciling earlier rough $105 estimate).
        with self.assertRaises(NumericalConsistencyError):
            verify_calculator_claim(preset_key="solo", claimed_monthly_usd=105.00)

        solo_ok = verify_calculator_claim(preset_key="solo", claimed_monthly_usd=108.21)
        self.assertTrue(solo_ok["consistent"])
        self.assertEqual(solo_ok["verified_monthly_usd"], 108.21)

        local_ok = verify_calculator_claim(preset_key="local", claimed_monthly_usd=188.96)
        self.assertTrue(local_ok["consistent"])

        small_ok = verify_calculator_claim(preset_key="small-agency", claimed_monthly_usd=184.33)
        self.assertTrue(small_ok["consistent"])

        script_asset = build_verified_hl_video_script()
        self.assertEqual(script_asset["verified_figures"]["solo_monthly_usd"], 108.21)
        self.assertEqual(script_asset["verified_figures"]["local_monthly_usd"], 188.96)
        self.assertEqual(script_asset["verified_figures"]["small_agency_monthly_usd"], 184.33)
        self.assertIn("$108.21/month", script_asset["script"])

    def test_zero_traffic_feedback_and_estimated_ledger_isolation(self) -> None:
        empty = empty_performance_snapshot("stack-ledger", "2026-12-16")
        self.assertEqual(empty["launch_state"], "pre_launch_or_zero_traffic")
        self.assertEqual(empty["gsc_web"]["status"], "unavailable")
        self.assertEqual(empty["collected_revenue"]["status"], "unavailable")

        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "ledger.csv"
            csv_path.write_text(
                "event_id,ts_utc,site,offer_id,page_id,cta_id,sub_id,event_stage,currency,amount,is_estimated,notes\n"
                "e1,2026-12-16T00:00:00Z,stack-ledger,highlevel,highlevel-real-cost,hl-cost-cta,s1,observed_click,USD,0,false,\n"
                "e2,2026-12-16T00:05:00Z,stack-ledger,highlevel,highlevel-real-cost,hl-cost-cta,s1,estimated_allocation,USD,38.80,true,est\n"
                "e3,2026-12-16T00:10:00Z,stack-ledger,pipedrive,crm-pricing,pricing-panel,s2,collected_commission,USD,45.00,false,paid\n",
                encoding="utf-8",
            )
            summary = summarize_revenue_ledger(csv_path, "stack-ledger")
            self.assertEqual(summary["observed_clicks"], 1)
            self.assertEqual(summary["measured_conversions"], 0)
            self.assertEqual(summary["estimated_allocations"]["USD"], 38.80)
            self.assertEqual(summary["collected_revenue"]["USD"], 45.00)

            fb = load_performance_feedback(None, csv_path, "stack-ledger", "2026-12-16")
            self.assertEqual(fb["collected_revenue"]["totals_by_currency"]["USD"], 45.00)

    def test_seo_geo_audit_and_no_auto_prune_policy(self) -> None:
        practices = audit_seo_geo_practices()
        self.assertTrue(practices["proven_practices"])
        self.assertTrue(practices["experimental_hypotheses"])
        self.assertTrue(practices["rejected_hacks"])

        validated_opps = [validate_opportunity(o, self.sl_profile) for o in self.sl_seeds["opportunities"]]
        dist_dir = ROOT / "sites" / "stack-ledger" / "dist"
        if dist_dir.exists() and list(dist_dir.glob("*.html")):
            audit = run_maintenance_audit(
                self.sl_profile,
                validated_opps,
                site_dist=dist_dir,
                as_of_date="2026-12-16",
            )
            self.assertGreater(audit["html_pages_audited"], 15)
        else:
            with tempfile.TemporaryDirectory() as tmp:
                sample_dist = Path(tmp) / "dist"
                sample_dist.mkdir()
                (sample_dist / "index.html").write_text(
                    "<!doctype html><html><head><title>Sample</title>"
                    '<meta name="description" content="Sample page">'
                    '<meta name="viewport" content="width=device-width,initial-scale=1">'
                    "</head><body><h1>Sample</h1></body></html>",
                    encoding="utf-8",
                )
                audit = run_maintenance_audit(
                    self.sl_profile,
                    validated_opps,
                    site_dist=sample_dist,
                    as_of_date="2026-12-16",
                )
                self.assertEqual(audit["html_pages_audited"], 1)
        self.assertIn("Do not auto-delete low-traffic pages", audit["pruning_policy"])
        self.assertEqual(audit["seo_and_link_issues"], [])

    def test_stateful_cycle_interrupt_resume_and_portability_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state_dir = Path(tmp) / "state"
            interrupted = run_intelligence_cycle(
                profile=self.fx_profile,
                seed_opportunities=self.fx_seeds["opportunities"],
                interceptor_seeds=self.fx_seeds["interceptor_seeds"],
                state_dir=state_dir,
                as_of_date="2026-12-16",
                simulate_interrupt_after_stage="discover",
            )
            self.assertEqual(interrupted["status"], "interrupted")

            resumed = run_intelligence_cycle(
                profile=self.fx_profile,
                seed_opportunities=self.fx_seeds["opportunities"],
                interceptor_seeds=self.fx_seeds["interceptor_seeds"],
                state_dir=state_dir,
                as_of_date="2026-12-16",
                resume=True,
            )
            self.assertEqual(resumed["status"], "done")
            self.assertEqual(self.fx_profile["monetization_model"], "direct_lead")
            self.assertGreaterEqual(resumed["opportunities_total"], 5)
            queue_md = Path(resumed["review_queue_md"]).read_text(encoding="utf-8")
            self.assertIn("sample-leadgen-saas-fixture", queue_md)
            self.assertIn("Requires Human Approval", queue_md)

    def test_stack_ledger_and_cabin_brief_end_to_end_cycles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state_dir = Path(tmp) / "state"
            sl_res = run_intelligence_cycle(
                profile=self.sl_profile,
                seed_opportunities=self.sl_seeds["opportunities"],
                interceptor_seeds=self.sl_seeds["interceptor_seeds"],
                state_dir=state_dir,
                site_dist=ROOT / "sites" / "stack-ledger" / "dist",
                as_of_date="2026-12-16",
            )
            cb_res = run_intelligence_cycle(
                profile=self.cb_profile,
                seed_opportunities=self.cb_seeds["opportunities"],
                interceptor_seeds=self.cb_seeds["interceptor_seeds"],
                state_dir=state_dir,
                site_dist=ROOT / "sites" / "cabin-brief" / "dist",
                as_of_date="2026-12-16",
            )
            self.assertEqual(sl_res["status"], "done")
            self.assertGreaterEqual(sl_res["opportunities_total"], 15)
            self.assertEqual(cb_res["status"], "done")
            self.assertGreaterEqual(cb_res["opportunities_total"], 5)
            # Ensure distribution queue generated without raising NumericalConsistencyError
            validated_opps = [validate_opportunity(o, self.sl_profile) for o in self.sl_seeds["opportunities"]]
            queue = generate_distribution_queue(self.sl_profile, validated_opps)
            self.assertGreaterEqual(len(queue), 4)


if __name__ == "__main__":
    unittest.main()
