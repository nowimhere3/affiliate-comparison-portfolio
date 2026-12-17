"""Stateful research -> format -> brief -> verification -> review queue pipeline."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from discovery import build_interceptor_seed_record, merge_opportunities
from distribution import generate_distribution_queue
from feedback import load_performance_feedback
from maintenance import run_maintenance_audit
from standards import assess_opportunity_readiness, standard_for_format
from video import VideoCandidateError, evaluate_video_candidate

SUPPORTED_FORMATS = frozenset({
    "educational_article",
    "commercial_comparison",
    "product_review",
    "pricing_guide",
    "interactive_calculator",
    "troubleshooting_resource",
    "glossary_terminology",
    "implementation_guide",
    "migration_checklist",
    "case_study",
    "faq_inline",
})

FORMAT_BY_JOB = {
    "educate": "glossary_terminology",
    "diagnose": "educational_article",
    "compare": "commercial_comparison",
    "price": "pricing_guide",
    "implement": "implementation_guide",
    "migrate": "migration_checklist",
    "troubleshoot": "troubleshooting_resource",
    "verify": "product_review",
}


def select_format(opp: dict) -> str:
    """Select an appropriate content format without creating thin permutation pages."""
    fmt = opp.get("recommended_format")
    if fmt in SUPPORTED_FORMATS:
        return fmt
    return FORMAT_BY_JOB.get(opp.get("lifecycle_job", "educate"), "educational_article")


def evaluate_video_plan(opp: dict, as_of_date: str) -> list[dict]:
    """Score recorded video candidates. Invalid records are reported, never silently dropped."""
    results = []
    for vc in opp.get("video_plan", []) or []:
        try:
            ev = evaluate_video_candidate(
                vc, as_of=as_of_date, max_age_days=vc.get("max_age_days", 548),
                relevant_change_date=vc.get("relevant_change_date"),
            )
        except VideoCandidateError as exc:
            ev = {"video_id": vc.get("video_id"), "decision": "invalid", "reject_reasons": [str(exc)], "notes": []}
        results.append({"candidate": vc, "evaluation": ev})
    return results


def build_content_brief(opp: dict, profile: dict, as_of_date: str = "2026-12-16") -> dict:
    """Produce an evidence-backed content brief ready for writer & verifier review."""
    fmt = select_format(opp)
    return {
        "page_standard": standard_for_format(fmt),
        "readiness": assess_opportunity_readiness(opp),
        "competitive_answer_analysis": opp.get("competitive_answers", []),
        "original_contribution": opp.get("original_contribution", ""),
        "defensible_reason_to_exist": opp.get("defensible_reason_to_exist", ""),
        "video_plan": evaluate_video_plan(opp, as_of_date),
        "opportunity_id": opp["id"],
        "publication": profile["id"],
        "monetization_model": profile["monetization_model"],
        "title": opp["title"],
        "recommended_format": fmt,
        "awareness_stage": opp["awareness_stage"],
        "awareness_label": opp["awareness_label"],
        "market_sophistication": opp["market_sophistication"],
        "buyer_segment": opp["buyer_segment"],
        "buying_trigger": opp["buying_trigger"],
        "frustrations_and_objections": opp["frustrations"] + opp["objections"],
        "desired_outcome": opp["desired_outcome"],
        "lifecycle_job": opp["lifecycle_job"],
        "target_queries_and_prompts": {
            "traditional_search": opp["long_tail_queries"],
            "conversational_ai": opp["conversational_prompts"],
        },
        "required_claims_and_citations": [
            {
                "source": ev.get("source"),
                "summary": ev.get("summary"),
                "verified_date": ev.get("date"),
                "confidence": "primary_verified" if ev.get("is_observed") else "hypothesis_needs_primary_source",
            }
            for ev in opp["evidence_items"]
        ],
        "conversion_next_action": opp["next_action"],
        "relevant_offer": opp["relevant_offer"],
        "held_reason": opp["priority"]["held_reason"],
        "seo_geo_requirements": [
            "Render static summary table/answers without requiring JavaScript",
            "Include primary-source links and explicit verification date",
            "Link to hub, adjacent lifecycle decision, and non-buying alternative",
            "Preserve preview noindex until explicit production release approval",
        ],
    }


def compile_review_queue(
    profile: dict,
    opportunities: list[dict],
    briefs: list[dict],
    maintenance: dict,
    distribution_queue: list[dict],
) -> tuple[dict, str]:
    """Compile one compact, founder-friendly review queue separating human vs auto work."""
    human_approval: list[dict] = []
    standing_auth: list[dict] = []
    automated_done: list[dict] = [
        {"task": "Opportunity deduplication & 9-factor prioritization", "count": len(opportunities)},
        {"task": "SEO/GEO/HTML static & link audit", "pages_audited": maintenance["html_pages_audited"]},
        {"task": "Distribution queue & numerical consistency validation", "assets_queued": len(distribution_queue)},
    ]

    for opp in opportunities[:5]:
        if opp["action_type"] == "create_new_resource" and opp.get("status") not in ("published", "built"):
            human_approval.append({
                "class": "new_resource_brief",
                "id": opp["id"],
                "summary": f"[{opp['awareness_label']}] {opp['title']} (score {opp['priority']['internal_priority_score']}, {opp['evidence_status']})",
                "default_if_unanswered": "hold",
            })
        elif opp["action_type"] == "hold_pending_verification":
            human_approval.append({
                "class": "restricted_or_unverified_hold",
                "id": opp["id"],
                "summary": f"HELD: {opp['title']} — {opp['priority']['held_reason'] or 'Needs verification'}",
                "default_if_unanswered": "hold",
            })

    gates = maintenance.get("quality_gates") or {}
    for defect in gates.get("blocking_defects", [])[:8]:
        human_approval.append({
            "class": "quality_gate_blocking",
            "id": f"{defect['gate']}:{defect['file']}",
            "summary": defect["detail"],
            "default_if_unanswered": "hold",
        })
    if gates:
        automated_done.append({
            "task": "Quality gates (blocking defects separated from advisories)",
            "blocking": len(gates.get("blocking_defects", [])),
            "advisory": len(gates.get("advisory", [])),
        })

    for item in maintenance["stale_claims"]:
        standing_auth.append({
            "class": "non_verdict_claim_refresh",
            "target": item["slug"],
            "summary": f"Recheck primary source pricing (> {item['days_since_check']}d since verification); publish automatically only if verdicts stay unchanged.",
        })

    for link_gap in maintenance["missing_internal_links"][:5]:
        standing_auth.append({
            "class": "internal_link_addition",
            "target": link_gap["slug"],
            "summary": link_gap["issue"],
        })

    for dist in distribution_queue[:4]:
        human_approval.append({
            "class": f"distribution_{dist['kind']}",
            "id": dist["id"],
            "summary": f"{dist['channel']}: {dist['title']}",
            "default_if_unanswered": "hold",
        })

    queue_obj = {
        "publication": profile["id"],
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "human_approval_required": human_approval,
        "standing_authorization_candidates": standing_auth,
        "automated_completed": automated_done,
        "briefs_ready_count": len(briefs),
    }

    lines = [
        f"# Founder Review Queue — {profile['name']}",
        f"Generated: {queue_obj['generated_at']} | Model: {profile['monetization_model']}",
        "",
        "## Requires Human Approval (Default: HOLD)",
    ]
    if not human_approval:
        lines.append("- None pending.")
    else:
        for h in human_approval:
            lines.append(f"- **[{h['class']}] {h['id']}:** {h['summary']}")

    lines.extend(["", "## Eligible for Standing Authorization (Post-Verification)"])
    if not standing_auth:
        lines.append("- None pending.")
    else:
        for s in standing_auth:
            lines.append(f"- **[{s['class']}] {s['target']}:** {s['summary']}")

    lines.extend(["", "## Completed Deterministically (No Human Action Needed)"])
    for a in automated_done:
        lines.append(f"- {a['task']}: { {k: v for k, v in a.items() if k != 'task'} }")

    return queue_obj, "\n".join(lines) + "\n"


def run_intelligence_cycle(
    *,
    profile: dict,
    seed_opportunities: list[dict],
    interceptor_seeds: list[dict] | None = None,
    state_dir: Path,
    site_dist: Path | None = None,
    perf_snapshot_path: Path | None = None,
    ledger_path: Path | None = None,
    calc_js: Path | None = None,
    as_of_date: str = "2026-12-16",
    simulate_interrupt_after_stage: str | None = None,
    resume: bool = False,
) -> dict:
    """Execute or resume a stateful, idempotent distribution intelligence cycle."""
    pub_dir = Path(state_dir) / profile["id"]
    pub_dir.mkdir(parents=True, exist_ok=True)
    state_file = pub_dir / "state.json"

    prior_state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {}
    existing_opps = prior_state.get("opportunities", [])

    # Build a deterministic run key so identical inputs resume cleanly without redoing completed stages.
    payload_hash = hashlib.sha256(
        json.dumps({"profile": profile["id"], "seeds": seed_opportunities, "interceptors": interceptor_seeds or []}, sort_keys=True).encode("utf-8")
    ).hexdigest()[:12]

    run_log = prior_state.get("run_log", {})
    if resume and run_log.get("key") == payload_hash and run_log.get("status") == "interrupted":
        completed_stages = set(run_log.get("completed_stages", []))
    else:
        completed_stages = set()

    def save_checkpoint(stage_name: str, status: str, payload: dict) -> None:
        state_payload = {
            **payload,
            "run_log": {
                "key": payload_hash,
                "last_stage": stage_name,
                "completed_stages": sorted(completed_stages),
                "status": status,
                "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
        }
        state_file.write_text(json.dumps(state_payload, indent=2) + "\n", encoding="utf-8")

    # Stage 1: Discovery & Interceptor expansion (idempotent merge)
    if "discover" not in completed_stages:
        incoming = list(seed_opportunities)
        for ic in interceptor_seeds or []:
            incoming.append(build_interceptor_seed_record(publication=profile["id"], **ic))
        opportunities, merge_stats = merge_opportunities(existing_opps, incoming, profile)
        completed_stages.add("discover")
        save_checkpoint(
            "discover",
            "interrupted" if simulate_interrupt_after_stage == "discover" else "in_progress",
            {
                "publication": profile["id"],
                "opportunities": opportunities,
                "merge_stats": merge_stats,
            },
        )
        if simulate_interrupt_after_stage == "discover":
            return {"status": "interrupted", "stage": "discover", "state_file": str(state_file)}
    else:
        opportunities = prior_state["opportunities"]
        merge_stats = prior_state.get("merge_stats", {"added": 0, "merged": 0, "total": len(opportunities)})

    # Stage 2: Content briefs
    if "briefs" not in completed_stages:
        briefs = [
            build_content_brief(opp, profile, as_of_date)
            for opp in opportunities
            if opp["action_type"] in ("create_new_resource", "improve_existing_page", "add_original_evidence")
            and opp.get("status") not in ("published", "built")
        ]
        completed_stages.add("briefs")
        save_checkpoint(
            "briefs",
            "interrupted" if simulate_interrupt_after_stage == "briefs" else "in_progress",
            {
                "publication": profile["id"],
                "opportunities": opportunities,
                "merge_stats": merge_stats,
                "briefs": briefs,
            },
        )
        if simulate_interrupt_after_stage == "briefs":
            return {"status": "interrupted", "stage": "briefs", "state_file": str(state_file)}
    else:
        briefs = prior_state.get("briefs", [])

    # Stage 3: Maintenance, SEO/GEO audit & Performance feedback
    if "maintain" not in completed_stages:
        maintenance = run_maintenance_audit(profile, opportunities, site_dist=site_dist, as_of_date=as_of_date)
        feedback = load_performance_feedback(perf_snapshot_path, ledger_path, profile["id"], as_of_date)
        completed_stages.add("maintain")
    else:
        maintenance = prior_state.get("maintenance", {})
        feedback = prior_state.get("feedback", {})

    # Stage 4: Distribution queue & numerical verification + Review Queue
    dist_queue = generate_distribution_queue(profile, opportunities, calc_js=calc_js)
    queue_obj, queue_md = compile_review_queue(profile, opportunities, briefs, maintenance, dist_queue)
    completed_stages.add("distribute")

    final_payload = {
        "publication": profile["id"],
        "as_of_date": as_of_date,
        "merge_stats": merge_stats,
        "opportunities": opportunities,
        "briefs": briefs,
        "maintenance": maintenance,
        "feedback": feedback,
        "distribution_queue": dist_queue,
        "review_queue": queue_obj,
    }
    save_checkpoint("distribute", "done", final_payload)
    (pub_dir / "review_queue.md").write_text(queue_md, encoding="utf-8")
    (pub_dir / "briefs.json").write_text(json.dumps(briefs, indent=2) + "\n", encoding="utf-8")
    (pub_dir / "distribution_queue.json").write_text(json.dumps(dist_queue, indent=2) + "\n", encoding="utf-8")

    return {
        "status": "done",
        "publication": profile["id"],
        "state_file": str(state_file),
        "review_queue_md": str(pub_dir / "review_queue.md"),
        "opportunities_total": len(opportunities),
        "briefs_count": len(briefs),
        "distribution_count": len(dist_queue),
        "merge_stats": merge_stats,
    }
