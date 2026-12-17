"""Evidence register: the single source for which SEO/GEO/agentic practices are proven, promising, experimental or rejected."""
from __future__ import annotations

import json
from pathlib import Path

REGISTER_PATH = Path(__file__).resolve().parent / "evidence_register.json"
REQUIRED_FIELDS = (
    "id", "class", "practice", "source", "evidence_quality", "source_date",
    "expected_benefit", "effort", "evaluation_method",
)
EFFORT_LEVELS = frozenset({"low", "medium", "high"})


class RegisterError(ValueError):
    """Raised when the evidence register is malformed."""


def load_register(path: Path | None = None) -> dict:
    return json.loads(Path(path or REGISTER_PATH).read_text(encoding="utf-8"))


def validate_register(register: dict) -> list[str]:
    """Return a list of problems. An empty list means every recommendation records its evidence."""
    problems: list[str] = []
    classes = register.get("classes", {})
    qualities = register.get("evidence_quality_scale", {})
    seen: set[str] = set()
    for entry in register.get("entries", []):
        eid = entry.get("id", "?")
        for field in REQUIRED_FIELDS:
            if not str(entry.get(field, "")).strip():
                problems.append(f"{eid}: missing {field}")
        if entry.get("id") in seen:
            problems.append(f"{eid}: duplicate id")
        seen.add(entry.get("id"))
        if entry.get("class") not in classes:
            problems.append(f"{eid}: class {entry.get('class')!r} is not one of {sorted(classes)}")
        if entry.get("id", "").split("-")[0] != entry.get("class"):
            problems.append(f"{eid}: id prefix does not match class")
        if entry.get("evidence_quality") not in qualities:
            problems.append(f"{eid}: unknown evidence_quality {entry.get('evidence_quality')!r}")
        if entry.get("effort") not in EFFORT_LEVELS:
            problems.append(f"{eid}: effort must be low, medium or high")
        if entry.get("class") == "A" and entry.get("evidence_quality") in ("vendor_study", "secondary_reported"):
            problems.append(f"{eid}: class A rests on a secondary or vendor source. Downgrade it to B or cite the primary page")
    return problems


def practice_tiers(register: dict | None = None) -> dict:
    """Project the register onto the legacy proven / experimental / rejected lists used by the maintenance audit."""
    reg = register or load_register()
    out = {"proven_practices": [], "promising_practices": [], "experimental_hypotheses": [], "rejected_hacks": []}
    key = {"A": "proven_practices", "B": "promising_practices", "C": "experimental_hypotheses", "D": "rejected_hacks"}
    for entry in reg["entries"]:
        out[key[entry["class"]]].append(f"{entry['id']}: {entry['practice']}")
    return out


def render_register_markdown(register: dict | None = None) -> str:
    reg = register or load_register()
    lines = [
        "# Research evidence register",
        "",
        f"Generated from `engine/intelligence/evidence_register.json` (as of {reg['as_of']}). Edit the JSON, then run "
        "`python engine/intelligence/cli.py --render-register docs/intelligence/research-evidence-register.md`.",
        "",
        "## Classes",
    ]
    for cls, text in reg["classes"].items():
        lines.append(f"- **{cls}**: {text}")
    lines += ["", "## Evidence quality scale"]
    for q, text in reg["evidence_quality_scale"].items():
        lines.append(f"- `{q}`: {text}")
    for cls in reg["classes"]:
        lines += ["", f"## Class {cls}", ""]
        lines.append("| ID | Practice | Source | Evidence quality | Date | Expected benefit | Effort | Evaluation method |")
        lines.append("|---|---|---|---|---|---|---|---|")
        for e in reg["entries"]:
            if e["class"] != cls:
                continue
            cells = [e["id"], e["practice"], e["source"], f"`{e['evidence_quality']}`", e["source_date"],
                     e["expected_benefit"], e["effort"], e["evaluation_method"]]
            lines.append("| " + " | ".join(c.replace("|", "/") for c in cells) + " |")
    return "\n".join(lines) + "\n"
