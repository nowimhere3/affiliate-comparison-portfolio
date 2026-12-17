"""Publishing standard as code: competitive answer intelligence and opportunity readiness.

The standard adapts to page purpose. It tests whether a page has a defensible reason to exist, never how long it is.
"""
from __future__ import annotations

from datetime import date

from discovery import FORBIDDEN_VOLUME_KEYS, OpportunityError

# What a page of each format must prove. Used in briefs and in advisory review, not as a word-count rule.
PAGE_STANDARDS = {
    "pricing_guide": {
        "must_show": ["answer-first summary", "source-dated figures table", "worked example with the arithmetic visible",
                      "what the vendor page does not say", "who should not buy"],
        "proof": "Every price is source-checked. Every total is recomputed from the rates shown.",
    },
    "troubleshooting_resource": {
        "must_show": ["symptom-to-cause triage table", "which fixes can be retried and which need a new attempt or an appeal",
                      "what is not documented", "when to stop and contact the vendor"],
        "proof": "Each rule traces to a vendor help article with its modified date.",
    },
    "implementation_guide": {
        "must_show": ["ordered checklist", "prerequisites", "cost and time expectations", "non-buying alternative"],
        "proof": "Steps match the vendor's documented flow on the checked date.",
    },
    "commercial_comparison": {
        "must_show": ["criteria stated before verdicts", "who each option is for", "who should skip both", "plan limits table"],
        "proof": "Editorial verdicts are labelled as judgement. Commission rates play no part.",
    },
    "product_review": {
        "must_show": ["fit and misfit", "plan limits", "one practical trial test"],
        "proof": "Documentation review is labelled as such. Hands-on claims need a recorded test.",
    },
    "interactive_calculator": {
        "must_show": ["static worked examples that read without JavaScript", "assumptions list", "source links"],
        "proof": "The page constants equal the calculator constants (tested).",
    },
    "educational_article": {
        "must_show": ["plain-language definition", "why it matters to this buyer", "next decision"],
        "proof": "Terms are defined from the primary source.",
    },
    "glossary_terminology": {
        "must_show": ["plain-language definition", "real cost or consequence", "when it does not apply"],
        "proof": "Terms are defined from the primary source.",
    },
    "migration_checklist": {
        "must_show": ["what moves and what does not", "cutover order", "rollback point"],
        "proof": "Each step is documented by the receiving vendor.",
    },
    "case_study": {
        "must_show": ["what was actually done", "what was measured", "limits of the example"],
        "proof": "Only real, recorded tests may be called hands-on.",
    },
    "faq_inline": {
        "must_show": ["question as the heading", "direct answer first"],
        "proof": "Sourced like any other claim.",
    },
}

BUILD_STATUSES = frozenset({"ready_to_build", "built"})
MIN_COMPETING_ANSWERS = 2
COMPETITOR_REQUIRED = ("source", "observed_date", "answers_well", "overlooks")


def _scan_forbidden(obj, path="") -> list[str]:
    hits: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FORBIDDEN_VOLUME_KEYS:
                hits.append(f"{path}/{k}")
            hits.extend(_scan_forbidden(v, f"{path}/{k}"))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            hits.extend(_scan_forbidden(v, f"{path}[{i}]"))
    return hits


def validate_extended_fields(opp: dict) -> None:
    """Reject malformed or fabricated optional fields. Records without them stay valid."""
    hits = _scan_forbidden({k: opp.get(k) for k in ("competitive_answers", "video_plan", "evidence_items")})
    if hits:
        raise OpportunityError(f"{opp.get('id')}: forbidden fabricated metric keys at {hits}")
    for i, ca in enumerate(opp.get("competitive_answers", []) or []):
        missing = [f for f in COMPETITOR_REQUIRED if not str(ca.get(f, "")).strip()]
        if missing:
            raise OpportunityError(f"{opp.get('id')}: competitive_answers[{i}] missing {missing}")
        date.fromisoformat(ca["observed_date"])
    if "original_contribution" in opp and not isinstance(opp["original_contribution"], str):
        raise OpportunityError(f"{opp.get('id')}: original_contribution must be text")
    for i, vc in enumerate(opp.get("video_plan", []) or []):
        if not vc.get("video_id") or not vc.get("title") or not vc.get("channel"):
            raise OpportunityError(f"{opp.get('id')}: video_plan[{i}] needs video_id, title and channel")


def assess_opportunity_readiness(opp: dict) -> dict:
    """Separate genuine blockers from editorial advice.

    Records only block once they claim to be ready to build or built. Earlier records get advice, so older
    seeds never fail.
    """
    blocking: list[str] = []
    advisory: list[str] = []
    if opp.get("action_type") not in ("create_new_resource", "improve_existing_page", "add_original_evidence"):
        return {"ready": True, "blocking": [], "advisory": []}
    claims_ready = opp.get("status") in BUILD_STATUSES
    bucket = blocking if claims_ready else advisory

    competing = opp.get("competitive_answers") or []
    if len(competing) < MIN_COMPETING_ANSWERS:
        bucket.append(f"Examine at least {MIN_COMPETING_ANSWERS} competing answers (found {len(competing)}).")
    if not str(opp.get("original_contribution", "")).strip():
        bucket.append("State the original contribution: what this page adds that the vendor page and the top results do not.")
    if not str(opp.get("defensible_reason_to_exist", "")).strip():
        bucket.append("State why this page deserves to exist in one sentence a reader would accept.")
    if not any(ev.get("is_observed") for ev in opp.get("evidence_items", [])):
        bucket.append("No observed primary evidence is recorded.")
    if claims_ready and not opp.get("long_tail_queries"):
        blocking.append("No target questions are recorded.")

    # Advice that never blocks.
    if not opp.get("video_plan"):
        advisory.append("No video candidates evaluated. Video is optional. Record 'none suitable' if nothing passes.")
    if len(opp.get("long_tail_queries", [])) < 3:
        advisory.append("Fewer than three buyer questions recorded. Add the follow-up questions a buyer asks next.")
    return {"ready": not blocking, "blocking": blocking, "advisory": advisory}


def standard_for_format(fmt: str) -> dict:
    return PAGE_STANDARDS.get(fmt, PAGE_STANDARDS["educational_article"])
