"""Publication profile schema and validator supporting multi-site portability."""
from __future__ import annotations

import json
from pathlib import Path

ALLOWED_MONETIZATION_MODELS = frozenset({"affiliate", "direct_lead", "hybrid"})
REQUIRED_PROFILE_FIELDS = {
    "id",
    "name",
    "monetization_model",
    "is_fixture",
    "business_objectives",
    "products_and_offers",
    "target_audiences",
    "awareness_stages_enabled",
    "market_sophistication",
    "conversion_objectives",
    "content_inventory",
    "evidence_sources",
    "editorial_requirements",
    "publishing_restrictions",
    "distribution_channels",
}


class ProfileError(ValueError):
    """Raised when a publication profile violates required structure or safety rules."""


def validate_profile(raw: dict) -> dict:
    """Validate a publication profile dictionary without embedding site assumptions."""
    if not isinstance(raw, dict):
        raise ProfileError("Publication profile must be a JSON object")

    missing = REQUIRED_PROFILE_FIELDS - set(raw.keys())
    if missing:
        raise ProfileError(f"Profile {raw.get('id')!r} missing required fields: {sorted(missing)}")

    pid = raw["id"]
    if not isinstance(pid, str) or not pid.strip():
        raise ProfileError("Profile id must be a non-empty string")
    if raw["monetization_model"] not in ALLOWED_MONETIZATION_MODELS:
        raise ProfileError(f"Profile {pid} invalid monetization_model: {raw['monetization_model']!r}")
    if not isinstance(raw["is_fixture"], bool):
        raise ProfileError(f"Profile {pid} is_fixture must be boolean")

    stages = raw["awareness_stages_enabled"]
    if not isinstance(stages, list) or not stages or not all(s in (1, 2, 3, 4, 5) for s in stages):
        raise ProfileError(f"Profile {pid} awareness_stages_enabled must contain integers 1..5")

    soph = raw["market_sophistication"]
    if not isinstance(soph, int) or soph not in (1, 2, 3, 4, 5):
        raise ProfileError(f"Profile {pid} market_sophistication must be integer 1..5")

    for list_field in (
        "business_objectives",
        "products_and_offers",
        "target_audiences",
        "content_inventory",
        "evidence_sources",
        "editorial_requirements",
        "publishing_restrictions",
        "distribution_channels",
    ):
        if not isinstance(raw[list_field], list):
            raise ProfileError(f"Profile {pid}.{list_field} must be a list")

    if not isinstance(raw["conversion_objectives"], dict):
        raise ProfileError(f"Profile {pid}.conversion_objectives must be an object")

    # Guard against accidental private affiliate secrets in public profile files.
    serialized = json.dumps(raw).lower()
    for secret_marker in ("fp_ref=", "?sa=", "?kaid=", "secret", "api_key", "password"):
        if secret_marker in serialized:
            raise ProfileError(f"Profile {pid} appears to contain restricted token/secret marker {secret_marker!r}")

    return raw


def load_profile(path: Path) -> dict:
    """Load and validate a publication profile JSON file."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return validate_profile(raw)
