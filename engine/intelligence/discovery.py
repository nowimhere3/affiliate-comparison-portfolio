"""Continuous buying intelligence, Interceptor seed expansion, and explainable prioritization."""
from __future__ import annotations

from datetime import date
import re

AWARENESS_LABELS = {
    1: "Unaware",
    2: "Problem aware",
    3: "Solution aware",
    4: "Product aware",
    5: "Most aware",
}

ALLOWED_LIFECYCLE_JOBS = frozenset({
    "educate",
    "diagnose",
    "compare",
    "price",
    "implement",
    "migrate",
    "troubleshoot",
    "verify",
})

ALLOWED_ACTION_TYPES = frozenset({
    "create_new_resource",
    "improve_existing_page",
    "add_original_evidence",
    "refresh_outdated_info",
    "strengthen_internal_linking",
    "produce_distribution_asset",
    "hold_pending_verification",
})

FORBIDDEN_VOLUME_KEYS = frozenset({
    "search_volume",
    "monthly_searches",
    "keyword_difficulty",
    "kd",
    "estimated_traffic",
    "projected_conversion_rate",
})

SLUG_TOKEN_RE = re.compile(r"[^a-z0-9]+")


class OpportunityError(ValueError):
    """Raised when an opportunity record contains fabricated metrics or invalid fields."""


def make_fingerprint(publication: str, topic_key: str, lifecycle_job: str, buyer_segment: str) -> str:
    """Generate a stable deduplication key separating lifecycle jobs cleanly."""
    clean = lambda s: SLUG_TOKEN_RE.sub("-", (s or "").lower()).strip("-") or "general"
    return f"{clean(publication)}|{clean(topic_key)}|{clean(lifecycle_job)}|{clean(buyer_segment)}"


def classify_evidence_status(evidence_items: list[dict]) -> str:
    """Distinguish observed demand/facts from unverified hypotheses."""
    if not evidence_items:
        return "hypothesis"
    observed_count = sum(1 for e in evidence_items if e.get("is_observed"))
    if observed_count == len(evidence_items):
        return "observed"
    if observed_count > 0:
        return "mixed"
    return "hypothesis"


def score_opportunity(opp: dict, profile: dict) -> dict:
    """Compute an explainable internal priority score across 9 explicit factors.

    This score is an internal editorial ranking heuristic only—never a substitute
    for measured search volume, keyword difficulty, or conversion rate.
    """
    factors = opp.get("scoring_inputs") or {}
    demand = int(factors.get("demand_evidence", 0))          # 0..3
    relevance = int(factors.get("commercial_relevance", 1))  # 0..3
    proximity = int(factors.get("purchase_proximity", 1))    # 0..3
    comp_gap = int(factors.get("competitor_gap", 1))         # 0..3
    originality = int(factors.get("original_contribution", 1))  # 0..3
    dist_fit = int(factors.get("distribution_potential", 1)) # 0..3
    cov_gap = int(factors.get("coverage_gap", 2))            # 0..3 (3=missing, 1=needs link/refresh)
    offer_avail = int(factors.get("offer_availability", 1))# 0..3
    effort = int(factors.get("effort", 1))                   # 0..3 subtracted

    for name, val in (
        ("demand_evidence", demand),
        ("commercial_relevance", relevance),
        ("purchase_proximity", proximity),
        ("competitor_gap", comp_gap),
        ("original_contribution", originality),
        ("distribution_potential", dist_fit),
        ("coverage_gap", cov_gap),
        ("offer_availability", offer_avail),
        ("effort", effort),
    ):
        if val < 0 or val > 3:
            raise OpportunityError(f"{opp.get('id')}: factor {name} must be 0..3 (got {val})")

    # Keep early-stage Interceptor / educational seeds viable when distribution + originality are strong,
    # while still ranking purchase-ready gaps ahead on commercial sites.
    raw_total = (
        demand
        + relevance
        + proximity
        + comp_gap
        + originality
        + dist_fit
        + cov_gap
        + offer_avail
        - effort
    )

    restrictions = " ".join(profile.get("publishing_restrictions", [])).lower()
    offer_name = (opp.get("relevant_offer") or "").lower()
    held_reason = None
    if offer_name and "hold" in restrictions and offer_name in restrictions:
        held_reason = f"Offer '{opp.get('relevant_offer')}' is restricted/on hold in publication profile."

    return {
        "internal_priority_score": raw_total,
        "factors": {
            "demand_evidence": demand,
            "commercial_relevance": relevance,
            "purchase_proximity": proximity,
            "competitor_gap": comp_gap,
            "original_contribution": originality,
            "distribution_potential": dist_fit,
            "coverage_gap": cov_gap,
            "offer_availability": offer_avail,
            "effort_subtracted": effort,
        },
        "held_reason": held_reason,
        "disclaimer": "Internal priority heuristic only; not measured search volume, keyword difficulty, or traffic.",
    }


def validate_opportunity(opp: dict, profile: dict) -> dict:
    """Validate an opportunity record and compute explainable score & evidence status."""
    if not isinstance(opp, dict):
        raise OpportunityError("Opportunity must be a dict")
    bad_keys = FORBIDDEN_VOLUME_KEYS & set(opp.keys())
    if bad_keys:
        raise OpportunityError(
            f"Opportunity {opp.get('id')!r} contains forbidden fabricated metric keys: {sorted(bad_keys)}"
        )

    required = {
        "id",
        "publication",
        "topic_key",
        "source_mode",
        "title",
        "awareness_stage",
        "market_sophistication",
        "buyer_segment",
        "buying_trigger",
        "frustrations",
        "objections",
        "desired_outcome",
        "lifecycle_job",
        "relevant_offer",
        "next_action",
        "action_type",
        "recommended_format",
        "long_tail_queries",
        "conversational_prompts",
        "evidence_items",
        "scoring_inputs",
        "status",
    }
    missing = required - set(opp.keys())
    if missing:
        raise OpportunityError(f"Opportunity {opp.get('id')!r} missing fields: {sorted(missing)}")

    from standards import validate_extended_fields  # local import: standards depends on this module

    validate_extended_fields(opp)

    stage = opp["awareness_stage"]
    if stage not in AWARENESS_LABELS:
        raise OpportunityError(f"{opp['id']}: awareness_stage must be 1..5")
    if opp["lifecycle_job"] not in ALLOWED_LIFECYCLE_JOBS:
        raise OpportunityError(f"{opp['id']}: invalid lifecycle_job {opp['lifecycle_job']!r}")
    if opp["action_type"] not in ALLOWED_ACTION_TYPES:
        raise OpportunityError(f"{opp['id']}: invalid action_type {opp['action_type']!r}")
    if opp["source_mode"] not in ("buying_intent", "interceptor"):
        raise OpportunityError(f"{opp['id']}: invalid source_mode {opp['source_mode']!r}")

    fp = opp.get("fingerprint") or make_fingerprint(
        opp["publication"], opp["topic_key"], opp["lifecycle_job"], opp["buyer_segment"]
    )
    ev_status = classify_evidence_status(opp["evidence_items"])
    scored = score_opportunity(opp, profile)
    if scored["held_reason"] and opp["action_type"] == "create_new_resource":
        action_type = "hold_pending_verification"
    else:
        action_type = opp["action_type"]

    enriched = dict(opp)
    enriched["fingerprint"] = fp
    enriched["awareness_label"] = AWARENESS_LABELS[stage]
    enriched["evidence_status"] = ev_status
    enriched["action_type"] = action_type
    enriched["priority"] = scored
    enriched.setdefault("discovered_date", date.today().isoformat())
    return enriched


def merge_opportunities(existing: list[dict], incoming: list[dict], profile: dict) -> tuple[list[dict], dict]:
    """Merge opportunities idempotently by fingerprint without duplicating prior research."""
    by_fp: dict[str, dict] = {}
    for item in existing:
        v = validate_opportunity(item, profile)
        by_fp[v["fingerprint"]] = v

    added = 0
    merged = 0
    for cand in incoming:
        v = validate_opportunity(cand, profile)
        fp = v["fingerprint"]
        if fp in by_fp:
            cur = by_fp[fp]
            # Merge new evidence items, queries, and prompts without overwriting verified status.
            seen_ev = {(e.get("source"), e.get("summary")) for e in cur["evidence_items"]}
            for ev in v["evidence_items"]:
                if (ev.get("source"), ev.get("summary")) not in seen_ev:
                    cur["evidence_items"].append(ev)
                    seen_ev.add((ev.get("source"), ev.get("summary")))
            for q_field in ("long_tail_queries", "conversational_prompts", "frustrations", "objections"):
                existing_vals = set(cur.get(q_field, []))
                for val in v.get(q_field, []):
                    if val not in existing_vals:
                        cur[q_field].append(val)
                        existing_vals.add(val)
            for list_field, key in (("competitive_answers", "source"), ("video_plan", "video_id")):
                known = {x.get(key) for x in cur.get(list_field, [])}
                for x in v.get(list_field, []) or []:
                    if x.get(key) not in known:
                        cur.setdefault(list_field, []).append(x)
                        known.add(x.get(key))
            for text_field in ("original_contribution", "defensible_reason_to_exist"):
                if v.get(text_field) and not cur.get(text_field):
                    cur[text_field] = v[text_field]
            cur["evidence_status"] = classify_evidence_status(cur["evidence_items"])
            cur["priority"] = score_opportunity(cur, profile)
            merged += 1
        else:
            by_fp[fp] = v
            added += 1

    ordered = sorted(
        by_fp.values(),
        key=lambda x: (-x["priority"]["internal_priority_score"], -x["awareness_stage"], x["id"]),
    )
    return ordered, {"added": added, "merged": merged, "total": len(ordered)}


def build_interceptor_seed_record(
    *,
    opp_id: str,
    publication: str,
    term: str,
    topic_key: str,
    buyer_segment: str,
    business_problem: str,
    desired_outcome: str,
    buying_trigger: str,
    relevant_offer: str,
    next_action: str,
    sophistication: int = 4,
    evidence_items: list[dict] | None = None,
) -> dict:
    """Create a structured Interceptor opportunity from an early terminology/concept seed."""
    return {
        "id": opp_id,
        "publication": publication,
        "topic_key": topic_key,
        "source_mode": "interceptor",
        "title": f"{term}: what it means, real cost, and when it matters",
        "terminology_seed": term,
        "awareness_stage": 2 if business_problem else 1,
        "market_sophistication": sophistication,
        "buyer_segment": buyer_segment,
        "buying_trigger": buying_trigger,
        "frustrations": [business_problem],
        "objections": [f"Unclear whether {term} applies to small teams or creates hidden fees"],
        "desired_outcome": desired_outcome,
        "lifecycle_job": "educate",
        "relevant_offer": relevant_offer,
        "next_action": next_action,
        "action_type": "create_new_resource",
        "recommended_format": "glossary_terminology",
        "long_tail_queries": [f"what is {term.lower()}", f"{term.lower()} cost"],
        "conversational_prompts": [f"Explain {term} in plain English and whether a small business actually needs it."],
        "evidence_items": evidence_items or [],
        "scoring_inputs": {
            "demand_evidence": 2 if evidence_items else 0,
            "commercial_relevance": 2,
            "purchase_proximity": 1,
            "competitor_gap": 2,
            "original_contribution": 2,
            "distribution_potential": 2,
            "coverage_gap": 3,
            "offer_availability": 2 if relevant_offer else 0,
            "effort": 1,
        },
        "status": "discovered",
    }
