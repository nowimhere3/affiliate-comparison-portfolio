"""Continuous site improvement and SEO/GEO/AEO/agentic search audit checks."""
from __future__ import annotations

from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class _AuditParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.h1 = 0
        self.title = False
        self.desc = False
        self.viewport = False
        self.canonical = False
        self.noindex = False
        self.ld_json = False
        self.tables = 0
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "title":
            self.title = True
        elif tag == "h1":
            self.h1 += 1
        elif tag == "table":
            self.tables += 1
        elif tag == "meta":
            name = (a.get("name") or "").lower()
            if name == "description" and a.get("content"):
                self.desc = True
            elif name == "viewport" and a.get("content"):
                self.viewport = True
            elif name == "robots" and "noindex" in (a.get("content") or "").lower():
                self.noindex = True
        elif tag == "link" and a.get("rel") == "canonical" and a.get("href"):
            self.canonical = True
        elif tag == "script" and a.get("type") == "application/ld+json":
            self.ld_json = True
        elif tag == "a" and a.get("href"):
            self.links.append((a["href"], a.get("rel") or ""))


def audit_seo_geo_practices() -> dict:
    """Return primary-source-grounded distinction between proven SEO/GEO practices and experiments."""
    return {
        "proven_practices": [
            "Crawlable static HTML with core content and tables visible without JavaScript",
            "Unique title, single H1, meta description, viewport, and clean canonical/noindex discipline",
            "Explicit primary-source citations, checked dates, and non-fabricated structured data",
            "Allow retrieval crawlers (Googlebot, Bingbot, OAI-SearchBot, Claude-SearchBot, PerplexityBot) separately from training crawlers",
            "Clear affiliate disclosures placed before links alongside rel='sponsored nofollow'",
        ],
        "experimental_hypotheses": [
            "Direct answer summary + comparison table near top of page (measure 8-week GSC CTR/AI citations)",
            "Companion YouTube walkthrough videos feeding Google AI Overviews citations",
            "Brave Search indexing checks for Claude web citation share",
            "IndexNow push cadence on factual price updates",
        ],
        "rejected_hacks": [
            "llms.txt as a ranking lever (ignored by Google; minimal crawler evidence)",
            "Mass programmatic keyword-permutation pages (scaled content abuse risk)",
            "Artificial fixed word-count chunking or fake review star ratings",
        ],
    }


def run_maintenance_audit(
    profile: dict,
    opportunities: list[dict],
    *,
    site_dist: Path | None = None,
    as_of_date: str | None = None,
    stale_after_days: int = 90,
) -> dict:
    """Identify site improvements, stale claims, missing links, and SEO/GEO issues.

    Explicitly avoids recommending automatic deletion of new low-traffic pages.
    """
    today = date.fromisoformat(as_of_date) if as_of_date else date.today()
    inventory = profile.get("content_inventory", [])
    by_slug = {item["slug"]: item for item in inventory}

    stale_claims: list[dict] = []
    weak_or_incomplete: list[dict] = []
    missing_internal_links: list[dict] = []
    duplicate_intent: list[dict] = []
    conversion_gaps: list[dict] = []
    strong_needing_support: list[dict] = []
    seo_issues: list[dict] = []

    seen_intents: dict[tuple[str, str], str] = {}
    inbound_counts = {item["slug"]: 0 for item in inventory}

    for item in inventory:
        slug = item["slug"]
        checked = item.get("claims_checked_date")
        if checked:
            age = (today - date.fromisoformat(checked)).days
            if age > stale_after_days:
                stale_claims.append({
                    "slug": slug,
                    "days_since_check": age,
                    "action": "refresh_outdated_info",
                    "note": "Recheck vendor/provider prices asynchronously; never block unrelated builds on transient fetch errors.",
                })

        if not item.get("has_static_comparison_or_tool") and item.get("awareness_stage", 0) >= 3:
            weak_or_incomplete.append({
                "slug": slug,
                "reason": "Commercial-stage page lacks static table or interactive calculator evidence.",
                "action": "add_original_evidence",
            })

        if item.get("awareness_stage", 0) >= 4 and not item.get("has_contextual_cta"):
            conversion_gaps.append({
                "slug": slug,
                "reason": "High-intent Stage 4-5 page lacks clear next-step CTA or trial checklist.",
                "action": "improve_existing_page",
            })

        intent_key = (item.get("topic_key", slug), item.get("lifecycle_job", "educate"))
        if intent_key in seen_intents:
            duplicate_intent.append({
                "slugs": [seen_intents[intent_key], slug],
                "topic_key": intent_key[0],
                "lifecycle_job": intent_key[1],
                "note": "Review for consolidation unless targeting distinct buyer units.",
            })
        else:
            seen_intents[intent_key] = slug

        for target in item.get("links_to", []):
            if target in inbound_counts:
                inbound_counts[target] += 1

        if item.get("is_anchor_pillar") and item.get("supporting_gaps"):
            strong_needing_support.append({
                "anchor_slug": slug,
                "missing_support_topics": item["supporting_gaps"],
                "action": "create_new_resource",
            })

    for slug, count in inbound_counts.items():
        if slug != "index" and count == 0:
            missing_internal_links.append({
                "slug": slug,
                "issue": "No inbound internal link from peer inventory records.",
                "action": "strengthen_internal_linking",
            })

    # Inspect live generated HTML in dist/ if a local site directory exists.
    html_checked = 0
    if site_dist and Path(site_dist).exists():
        dist_path = Path(site_dist)
        html_files = sorted(dist_path.glob("*.html"))
        for f in html_files:
            if f.name.startswith("embed-"):
                continue
            html_checked += 1
            raw = f.read_text(encoding="utf-8")
            p = _AuditParser()
            p.feed(raw)
            if not p.title or p.h1 != 1 or not p.desc or not p.viewport:
                seo_issues.append({"file": f.name, "issue": "Missing title/single-H1/description/viewport"})
            if not p.ld_json:
                seo_issues.append({"file": f.name, "issue": "Missing JSON-LD structured data"})
            # Check local links in HTML exist on disk.
            for href, _ in p.links:
                u = urlsplit(href)
                if u.scheme or u.netloc or u.path.startswith("/go/"):
                    continue
                q = unquote(u.path)
                target = f if not q else (dist_path / q.lstrip("/"))
                if not target.exists():
                    seo_issues.append({"file": f.name, "issue": f"Broken local link: {href}"})

            slug = f.stem
            if slug in by_slug and by_slug[slug].get("expected_links"):
                href_paths = {urlsplit(h).path for h, _ in p.links}
                for req_target in by_slug[slug]["expected_links"]:
                    if req_target not in href_paths:
                        missing_internal_links.append({
                            "slug": slug,
                            "issue": f"Missing recommended contextual internal link to {req_target}",
                            "action": "strengthen_internal_linking",
                        })

    missing_questions = [
        {
            "id": o["id"],
            "title": o["title"],
            "awareness_stage": o["awareness_stage"],
            "priority": (o.get("priority") or {}).get("internal_priority_score", 0),
            "action": o["action_type"],
        }
        for o in opportunities
        if o["action_type"] == "create_new_resource" and o.get("status") != "published"
    ]

    return {
        "publication": profile["id"],
        "as_of_date": today.isoformat(),
        "html_pages_audited": html_checked,
        "stale_claims": stale_claims,
        "weak_or_incomplete_answers": weak_or_incomplete,
        "missing_internal_links": missing_internal_links,
        "duplicate_intent_candidates": duplicate_intent,
        "conversion_opportunities": conversion_gaps,
        "strong_pages_needing_support": strong_needing_support,
        "missing_buying_questions": missing_questions,
        "seo_and_link_issues": seo_issues,
        "pruning_policy": "Do not auto-delete low-traffic pages on new domains; run Indexing & Distribution check at 180-270 days post-indexing.",
        "seo_geo_framework": audit_seo_geo_practices(),
    }
