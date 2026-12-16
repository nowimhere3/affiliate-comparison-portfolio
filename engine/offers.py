"""Lightweight affiliate offer registry loader, validator, and attribution builder.

Keeps private affiliate credentials out of version control while giving static
site generators a deterministic, editorial-independent link resolution API.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import json
from pathlib import Path
import re
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

ALLOWED_APPROVAL_STATUSES = frozenset({
    "not_applied",
    "applied",
    "approved",
    "on_hold",
    "rejected",
})
ALLOWED_LINK_MODES = frozenset({"redirect", "direct"})
ALLOWED_SITES = frozenset({"stack-ledger", "cabin-brief"})
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
SUB_ID_RE = re.compile(r"[^A-Za-z0-9_-]+")
FORBIDDEN_COMMISSION_KEYS = frozenset({
    "commission",
    "commission_rate",
    "payout",
    "payout_rate",
    "epc",
    "revenue_weight",
})


class OfferConfigError(ValueError):
    """Raised when an affiliate offer record violates schema or safety rules."""


@dataclass(frozen=True)
class OfferAction:
    """Resolved public-facing CTA metadata consumed by site generators."""

    offer_id: str
    is_commercial: bool
    href: str
    label: str
    rel: str
    note: str
    partner_code: str | None = None


def _sanitize_token(value: str, max_len: int) -> str:
    cleaned = SUB_ID_RE.sub("-", (value or "").strip()).strip("-")
    if not cleaned:
        return "unknown"
    return cleaned[:max_len]


def _validate_https_url(url: str, label: str, allow_invalid_tld: bool = False) -> urlparse:
    if not isinstance(url, str) or not url.strip():
        raise OfferConfigError(f"{label} must be a non-empty HTTPS URL")
    parsed = urlparse(url.strip())
    if parsed.scheme != "https" or not parsed.netloc or not parsed.hostname:
        raise OfferConfigError(f"{label} must use https:// with a valid host: {url}")
    if parsed.username or parsed.password:
        raise OfferConfigError(f"{label} must not embed credentials: {url}")
    if not allow_invalid_tld and parsed.hostname.endswith(".invalid"):
        raise OfferConfigError(f"{label} uses test-only .invalid host outside fixtures: {url}")
    return parsed


def validate_offer(raw: dict, *, allow_test_hosts: bool = False) -> dict:
    """Validate one offer record against safety, attribution, and independence rules."""
    if not isinstance(raw, dict):
        raise OfferConfigError("Offer record must be an object")
    if FORBIDDEN_COMMISSION_KEYS & set(raw.keys()):
        raise OfferConfigError(
            f"Offer {raw.get('id')!r} contains commission/payout keys; "
            "commission data must never enter generator config"
        )

    required = {
        "id",
        "site",
        "name",
        "approval_status",
        "active",
        "link_mode",
        "redirect_permitted",
        "destination_url",
        "fallback_url",
        "allowlisted_hosts",
        "tracking",
        "terms_url",
        "verified_date",
        "restrictions",
        "cta_label",
    }
    missing = required - set(raw.keys())
    if missing:
        raise OfferConfigError(f"Offer {raw.get('id')!r} missing fields: {sorted(missing)}")

    offer_id = raw["id"]
    if not isinstance(offer_id, str) or not SLUG_RE.match(offer_id):
        raise OfferConfigError(f"Invalid offer id: {offer_id!r}")
    if raw["site"] not in ALLOWED_SITES:
        raise OfferConfigError(f"Offer {offer_id} invalid site: {raw['site']!r}")
    if raw["approval_status"] not in ALLOWED_APPROVAL_STATUSES:
        raise OfferConfigError(f"Offer {offer_id} invalid approval_status: {raw['approval_status']!r}")
    if not isinstance(raw["active"], bool):
        raise OfferConfigError(f"Offer {offer_id} active must be boolean")
    if raw["link_mode"] not in ALLOWED_LINK_MODES:
        raise OfferConfigError(f"Offer {offer_id} invalid link_mode: {raw['link_mode']!r}")
    if not isinstance(raw["redirect_permitted"], bool):
        raise OfferConfigError(f"Offer {offer_id} redirect_permitted must be boolean")
    if raw["link_mode"] == "redirect" and not raw["redirect_permitted"]:
        raise OfferConfigError(
            f"Offer {offer_id} sets link_mode='redirect' while redirect_permitted is False"
        )

    date.fromisoformat(raw["verified_date"])
    _validate_https_url(raw["terms_url"], f"{offer_id}.terms_url", allow_invalid_tld=allow_test_hosts)
    fb_parsed = _validate_https_url(
        raw["fallback_url"], f"{offer_id}.fallback_url", allow_invalid_tld=allow_test_hosts
    )

    hosts = raw["allowlisted_hosts"]
    if not isinstance(hosts, list) or not hosts or not all(isinstance(h, str) and h.strip() for h in hosts):
        raise OfferConfigError(f"Offer {offer_id} must define a non-empty allowlisted_hosts list")
    normalized_hosts = {h.strip().lower() for h in hosts}
    if fb_parsed.hostname.lower() not in normalized_hosts:
        raise OfferConfigError(
            f"Offer {offer_id} fallback_url host {fb_parsed.hostname} is not in allowlisted_hosts"
        )

    dest = raw["destination_url"]
    if dest is not None:
        dest_parsed = _validate_https_url(
            dest, f"{offer_id}.destination_url", allow_invalid_tld=allow_test_hosts
        )
        if dest_parsed.hostname.lower() not in normalized_hosts:
            raise OfferConfigError(
                f"Offer {offer_id} destination_url host {dest_parsed.hostname} is not in allowlisted_hosts"
            )

    if raw["active"] and raw["approval_status"] != "approved":
        raise OfferConfigError(
            f"Offer {offer_id} cannot be active=True unless approval_status=='approved'"
        )
    if raw["active"] and not dest:
        raise OfferConfigError(f"Offer {offer_id} is active=True but destination_url is empty")

    tracking = raw["tracking"]
    if not isinstance(tracking, dict):
        raise OfferConfigError(f"Offer {offer_id}.tracking must be an object")
    sub_param = tracking.get("sub_id_param")
    if sub_param is not None and not re.match(r"^[A-Za-z0-9_.-]{1,32}$", sub_param):
        raise OfferConfigError(f"Offer {offer_id} invalid tracking.sub_id_param: {sub_param!r}")
    max_len = tracking.get("sub_id_max_len", 64)
    if not isinstance(max_len, int) or max_len < 8 or max_len > 255:
        raise OfferConfigError(f"Offer {offer_id} invalid tracking.sub_id_max_len: {max_len!r}")

    if not isinstance(raw["restrictions"], list):
        raise OfferConfigError(f"Offer {offer_id}.restrictions must be a list")
    if not isinstance(raw["cta_label"], str) or not raw["cta_label"].strip():
        raise OfferConfigError(f"Offer {offer_id}.cta_label must be a non-empty string")
    return raw


def load_offers(path: Path, *, allow_test_hosts: bool = False) -> dict[str, dict]:
    """Load and validate an offers JSON file keyed by offer id."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    records = payload.get("offers", payload) if isinstance(payload, dict) else payload
    if not isinstance(records, list):
        raise OfferConfigError("Offers config must contain a list of offer objects")
    by_id: dict[str, dict] = {}
    for item in records:
        validated = validate_offer(item, allow_test_hosts=allow_test_hosts)
        oid = validated["id"]
        if oid in by_id:
            raise OfferConfigError(f"Duplicate offer id: {oid}")
        by_id[oid] = validated
    return by_id


def is_offer_live(offer: dict | None) -> bool:
    """Return True only when an offer is approved, active, and configured."""
    if not offer:
        return False
    return bool(
        offer.get("active")
        and offer.get("approval_status") == "approved"
        and offer.get("destination_url")
    )


def build_destination_url(offer: dict, page_id: str = "", cta_id: str = "") -> str:
    """Build the final outbound URL, preserving existing query parameters.

    Appends a sanitized sub-ID only when the offer supports sub_id_param.
    Always returns fallback_url if the offer is inactive or destination is invalid.
    """
    if not is_offer_live(offer):
        return offer["fallback_url"]

    parsed = urlparse(offer["destination_url"])
    allowed_hosts = {h.strip().lower() for h in offer["allowlisted_hosts"]}
    if parsed.scheme != "https" or not parsed.hostname or parsed.hostname.lower() not in allowed_hosts:
        return offer["fallback_url"]

    tracking = offer.get("tracking") or {}
    sub_param = tracking.get("sub_id_param")
    query_pairs = parse_qsl(parsed.query, keep_blank_values=True)

    if sub_param and (page_id or cta_id):
        max_len = int(tracking.get("sub_id_max_len", 64))
        sub_val = _sanitize_token(f"{page_id}__{cta_id}".strip("_"), max_len)
        filtered = [(k, v) for (k, v) in query_pairs if k != sub_param]
        filtered.append((sub_param, sub_val))
        query_pairs = filtered

    new_query = urlencode(query_pairs)
    return urlunparse(parsed._replace(query=new_query))


def resolve_action(
    offers: dict[str, dict] | None,
    offer_id: str,
    *,
    fallback_url: str,
    fallback_label: str,
    page_id: str,
    cta_id: str,
    production: bool,
) -> OfferAction:
    """Resolve the exact CTA link for a page without ever leaking fake live tracking."""
    offer = (offers or {}).get(offer_id)
    if not production or not is_offer_live(offer):
        safe_href = offer["fallback_url"] if offer else fallback_url
        note = (
            "Preview edition · untracked vendor link"
            if not production
            else "Official vendor site · no active affiliate tracking"
        )
        return OfferAction(
            offer_id=offer_id,
            is_commercial=False,
            href=safe_href,
            label=fallback_label,
            rel="noopener noreferrer",
            note=note,
            partner_code=None,
        )

    assert offer is not None
    if offer["link_mode"] == "redirect" and offer["redirect_permitted"]:
        params = urlencode({"p": _sanitize_token(page_id, 48), "c": _sanitize_token(cta_id, 32)})
        href = f"/go/{offer_id}?{params}"
    else:
        # Merchant requires direct link (e.g. GoHighLevel policy prohibits link redirection/cloaking).
        href = build_destination_url(offer, page_id=page_id, cta_id=cta_id)

    partner_code = offer.get("partner_code")
    if isinstance(partner_code, str) and partner_code.strip():
        code_clean = partner_code.strip()
    else:
        code_clean = None

    return OfferAction(
        offer_id=offer_id,
        is_commercial=True,
        href=href,
        label=offer["cta_label"],
        rel="sponsored nofollow noopener noreferrer",
        note="Affiliate link · disclosed above",
        partner_code=code_clean,
    )
