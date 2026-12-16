"""Lightweight performance feedback schema supporting zero-traffic launch states."""
from __future__ import annotations

import csv
import json
from pathlib import Path


def empty_performance_snapshot(publication_id: str, as_of_date: str) -> dict:
    """Return an explicit unavailable/zero-traffic snapshot without fabricating numbers."""
    return {
        "publication": publication_id,
        "as_of_date": as_of_date,
        "launch_state": "pre_launch_or_zero_traffic",
        "gsc_web": {"status": "unavailable", "pages": {}},
        "gsc_generative_ai": {
            "status": "unavailable",
            "note": "GSC scope=generativeAi returns page/country/device/date only (no query dimension); do not sum with overall.",
            "pages": {},
        },
        "bing_search_and_ai": {"status": "unavailable", "grounding_queries": [], "pages": {}},
        "ai_referrals": {"status": "unavailable", "by_referrer": {}},
        "outbound_clicks": {"status": "unavailable", "by_page_cta": {}},
        "leads_and_trials": {"status": "unavailable", "count": 0},
        "merchant_conversions": {"status": "unavailable", "count": 0},
        "pending_commissions": {"status": "unavailable", "totals_by_currency": {}},
        "collected_revenue": {"status": "unavailable", "totals_by_currency": {}},
    }


def summarize_revenue_ledger(ledger_csv: Path, publication_id: str) -> dict:
    """Read a private revenue_ledger.csv cleanly while keeping estimated rows isolated."""
    path = Path(ledger_csv)
    if not path.exists():
        return {"status": "unavailable", "observed_clicks": 0, "trials_or_inquiries": 0, "measured_conversions": 0, "estimated_allocations": {}, "pending_commissions": {}, "collected_revenue": {}}

    clicks = 0
    trials = 0
    conversions = 0
    estimated: dict[str, float] = {}
    pending: dict[str, float] = {}
    collected: dict[str, float] = {}

    with path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row.get("site") != publication_id:
                continue
            stage = row.get("event_stage", "")
            cur = row.get("currency", "USD") or "USD"
            amt = float(row.get("amount") or 0.0)
            is_est = str(row.get("is_estimated", "")).lower() == "true"

            if stage == "observed_click":
                clicks += 1
            elif stage == "verified_trial_or_inquiry":
                trials += 1
            elif stage == "merchant_attributed_conversion" and not is_est:
                conversions += 1
            elif stage == "estimated_allocation" or is_est:
                estimated[cur] = round(estimated.get(cur, 0.0) + amt, 2)
            elif stage == "pending_commission":
                pending[cur] = round(pending.get(cur, 0.0) + amt, 2)
            elif stage == "collected_commission":
                collected[cur] = round(collected.get(cur, 0.0) + amt, 2)

    return {
        "status": "available",
        "observed_clicks": clicks,
        "trials_or_inquiries": trials,
        "measured_conversions": conversions,
        "estimated_allocations": estimated,
        "pending_commissions": pending,
        "collected_revenue": collected,
    }


def load_performance_feedback(snapshot_path: Path | None, ledger_path: Path | None, publication_id: str, as_of_date: str) -> dict:
    """Combine optional signal snapshots with ledger summaries, defaulting safely to unavailable."""
    base = empty_performance_snapshot(publication_id, as_of_date)
    if snapshot_path and Path(snapshot_path).exists():
        loaded = json.loads(Path(snapshot_path).read_text(encoding="utf-8"))
        base.update(loaded)
    if ledger_path:
        ledger = summarize_revenue_ledger(Path(ledger_path), publication_id)
        if ledger["status"] == "available":
            base["outbound_clicks"] = {"status": "available", "count": ledger["observed_clicks"]}
            base["leads_and_trials"] = {"status": "available", "count": ledger["trials_or_inquiries"]}
            base["merchant_conversions"] = {"status": "available", "count": ledger["measured_conversions"]}
            base["estimated_allocations"] = {"status": "available", "totals_by_currency": ledger["estimated_allocations"], "is_estimated": True}
            base["pending_commissions"] = {"status": "available", "totals_by_currency": ledger["pending_commissions"]}
            base["collected_revenue"] = {"status": "available", "totals_by_currency": ledger["collected_revenue"]}
    return base
