"""Video enrichment: score YouTube candidates, then render official click-to-load embeds with attribution.

Nothing here downloads, re-hosts or transcribes video. The scorer only rates metadata that a human or agent
recorded, and records what it could not verify so an unknown never counts as a pass.
"""
from __future__ import annotations

from datetime import date
from html import escape as e
import re

VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")

CATEGORIES = {
    "vendor_walkthrough": "Vendor-produced walkthrough (not independent)",
    "independent_tutorial": "Independent tutorial",
    "independent_review": "Independent review or comparison",
    "official_documentation_video": "Official documentation video",
    "case_study": "Case study",
}

SPONSORSHIP_VALUES = frozenset({"none_found", "disclosed", "undisclosed_suspected", "unknown"})
CREDIBILITY_VALUES = frozenset({"vendor_official", "practitioner", "promotional", "unknown"})
VERSION_VALUES = frozenset({"matches", "unknown", "outdated"})
POLICY_FLAGS_REJECT = frozenset({"circumvents_platform_rules", "misleading_claims", "reuploaded_third_party_content"})

# Maximum 14 points: seven criteria scored 0..2.
EMBED_THRESHOLD = 10


class VideoCandidateError(ValueError):
    """Raised when a candidate record is structurally invalid."""


def _days_between(later: str, earlier: str) -> int:
    return (date.fromisoformat(later) - date.fromisoformat(earlier)).days


def evaluate_video_candidate(candidate: dict, *, as_of: str, max_age_days: int | None = 548,
                             relevant_change_date: str | None = None) -> dict:
    """Score a candidate on relevance, date and contextual freshness, version, creator, sponsorship, education, embeddability.

    * ``max_age_days``: age beyond which a video no longer counts as fresh. Use None for topics that do not decay.
    * ``relevant_change_date``: the date the underlying product or rule last changed. A video published before it
      scores 0 for contextual freshness, however recent it looks.
    """
    vid = candidate.get("video_id", "")
    if not VIDEO_ID_RE.match(vid or ""):
        raise VideoCandidateError(f"invalid YouTube video id: {vid!r}")
    for key, allowed in (("sponsorship", SPONSORSHIP_VALUES), ("creator_credibility", CREDIBILITY_VALUES),
                         ("version_match", VERSION_VALUES)):
        if candidate.get(key) not in allowed:
            raise VideoCandidateError(f"{vid}: {key} must be one of {sorted(allowed)}")
    if candidate.get("category") not in CATEGORIES:
        raise VideoCandidateError(f"{vid}: category must be one of {sorted(CATEGORIES)}")
    published = candidate.get("published_date")
    if published:
        date.fromisoformat(published)

    reasons: list[str] = []
    rejects: list[str] = []

    relevance = int(candidate.get("relevance", 0))
    education = int(candidate.get("educational_value", 0))
    for name, value in (("relevance", relevance), ("educational_value", education)):
        if value not in (0, 1, 2):
            raise VideoCandidateError(f"{vid}: {name} must be 0, 1 or 2")

    # Date and contextual freshness.
    if not published:
        freshness = 0
        reasons.append("Upload date not verified, so freshness scores 0.")
    elif relevant_change_date and published < relevant_change_date:
        freshness = 0
        reasons.append(f"Published {published}, before the relevant change on {relevant_change_date}.")
    elif max_age_days is not None and _days_between(as_of, published) > max_age_days:
        freshness = 0
        reasons.append(f"Published {published}, older than {max_age_days} days.")
    elif max_age_days is not None and _days_between(as_of, published) > max_age_days // 2:
        freshness = 1
    else:
        freshness = 2

    version = {"matches": 2, "unknown": 1, "outdated": 0}[candidate["version_match"]]
    if candidate["version_match"] == "outdated":
        rejects.append("Shows an outdated product version.")

    credibility = {"vendor_official": 2, "practitioner": 2, "unknown": 1, "promotional": 0}[candidate["creator_credibility"]]

    sponsorship = {"none_found": 2, "disclosed": 1, "unknown": 0, "undisclosed_suspected": 0}[candidate["sponsorship"]]
    if candidate["sponsorship"] == "undisclosed_suspected":
        rejects.append("Suspected undisclosed sponsorship or affiliate promotion.")
    elif candidate["sponsorship"] == "unknown":
        reasons.append("Sponsorship and affiliate status not verified.")

    embeddable = candidate.get("embeddable")
    if embeddable is False:
        rejects.append("Embedding is disabled or the video is unavailable.")
    embed_score = 2 if embeddable is True else 0
    if embeddable is None:
        reasons.append("Embeddability not checked.")

    for flag in candidate.get("policy_flags", []):
        if flag in POLICY_FLAGS_REJECT:
            rejects.append(f"Policy flag: {flag}.")

    scores = {
        "relevance": relevance, "freshness": freshness, "version": version, "creator": credibility,
        "sponsorship": sponsorship, "educational_value": education, "embeddability": embed_score,
    }
    total = sum(scores.values())

    vendor_official = candidate["creator_credibility"] == "vendor_official"
    if rejects or relevance == 0:
        decision = "reject"
    elif total >= EMBED_THRESHOLD and published and embeddable is True and candidate["sponsorship"] in ("none_found", "disclosed"):
        decision = "embed"
    elif embeddable is True and vendor_official and candidate["sponsorship"] != "undisclosed_suspected" and not published and relevance == 2:
        decision = "embed_with_caveat"
        reasons.append("Vendor-produced and relevant. Embedded with a visible note that the upload date is unverified.")
    else:
        decision = "link_only"
    return {
        "video_id": vid,
        "decision": decision,
        "scores": scores,
        "total": total,
        "max": 14,
        "reject_reasons": rejects,
        "notes": reasons,
        "scoring_note": "Internal editorial rubric, not a measured quality or performance metric.",
    }


def watch_url(video_id: str) -> str:
    return f"https://www.youtube.com/watch?v={video_id}"


def render_video_card(candidate: dict, evaluation: dict) -> str:
    """Render one official click-to-load embed. Without JavaScript the reader still gets a working YouTube link."""
    if evaluation["decision"] not in ("embed", "embed_with_caveat"):
        raise VideoCandidateError(f"{candidate['video_id']}: decision {evaluation['decision']} is not embeddable")
    cat = CATEGORIES[candidate["category"]]
    when = f"Published {e(candidate['published_date'])}" if candidate.get("published_date") else "Upload date not verified by us"
    caveat = ""
    if evaluation["decision"] == "embed_with_caveat" or not candidate.get("published_date"):
        caveat = (f'<p class="mini video-caveat">Check the date and on-screen product version before relying on it. '
                  f'{e(candidate.get("caveat", ""))}</p>')
    if candidate["category"] == "vendor_walkthrough":
        sponsor = "Produced by the vendor. This is the vendor describing its own product, not independent testing."
    elif candidate["sponsorship"] == "disclosed":
        sponsor = "The creator discloses a sponsorship or affiliate relationship."
    else:
        sponsor = "We found no sponsorship or affiliate disclosure on the video page."
    return (
        f'<figure class="video-card" data-yt-id="{e(candidate["video_id"])}" data-yt-category="{e(candidate["category"])}">'
        f'<figcaption><strong>{e(candidate["title"])}</strong><br>'
        f'{e(candidate["channel"])} · {e(cat)} · {when}</figcaption>'
        f'<div class="video-slot" aria-live="polite"></div>'
        f'<div class="video-actions"><a class="read-signal" href="{e(watch_url(candidate["video_id"]))}" rel="noopener noreferrer">Watch on YouTube ↗</a>'
        f'<button type="button" class="ghost video-load" hidden>Load video here</button></div>'
        f'<p class="mini">{e(sponsor)} We did not make this video and have not tested what it shows. '
        f'Loading it contacts YouTube.</p>{caveat}</figure>'
    )


def render_video_link_list(candidates_with_eval: list[tuple[dict, dict]]) -> str:
    """Render candidates that were not embedded, with the reason, so readers can still find them."""
    items = []
    for cand, ev in candidates_with_eval:
        why = " ".join(ev["reject_reasons"] + ev["notes"]) or "Not embedded."
        when = cand.get("published_date") or "date not verified"
        items.append(
            f'<li><a href="{e(watch_url(cand["video_id"]))}" rel="noopener noreferrer">{e(cand["title"])} ↗</a> '
            f'<span class="mini">{e(cand["channel"])} · {e(CATEGORIES[cand["category"]])} · {e(when)}. Not embedded: {e(why)}</span></li>'
        )
    return '<ul class="video-links">' + "".join(items) + "</ul>"
