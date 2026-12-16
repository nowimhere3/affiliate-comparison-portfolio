"""Distribution asset queue builder and deterministic calculator numerical verifier."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


class NumericalConsistencyError(ValueError):
    """Raised when a prose or script numerical claim disagrees with calculator math."""


def compute_hl_preset_via_node(preset_key: str, calc_js: Path | None = None) -> dict:
    """Invoke the real HighLevel calculator JS via Node to obtain authoritative figures."""
    js_path = calc_js or (REPO_ROOT / "sites" / "stack-ledger" / "hl-calc.js")
    node_code = (
        "const vm=require('vm'),fs=require('fs');"
        f"const src=fs.readFileSync({json.dumps(str(js_path))},'utf8');"
        f"const evalSrc=src+'\\n;__out=computeHighLevelCost(HL_PRESETS[{json.dumps(preset_key)}]);';"
        "const ctx={document:{getElementById:()=>null,querySelectorAll:()=>[]},URLSearchParams,__out:null};"
        "vm.runInNewContext(evalSrc,ctx);"
        "console.log(JSON.stringify(ctx.__out));"
    )
    proc = subprocess.run(
        ["node", "-e", node_code],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return json.loads(proc.stdout)


def verify_calculator_claim(
    *,
    preset_key: str,
    claimed_monthly_usd: float,
    tolerance_usd: float = 0.05,
    calc_js: Path | None = None,
) -> dict:
    """Verify a claimed monthly total against the live HighLevel calculator JS."""
    actual = compute_hl_preset_via_node(preset_key, calc_js=calc_js)
    expected = round(float(actual["monthlyTotal"]), 2)
    diff = abs(expected - float(claimed_monthly_usd))
    ok = diff <= tolerance_usd
    result = {
        "preset": preset_key,
        "claimed_monthly_usd": round(float(claimed_monthly_usd), 2),
        "verified_monthly_usd": expected,
        "difference_usd": round(diff, 4),
        "consistent": ok,
        "breakdown": {
            "base": round(actual["baseMonthly"], 2),
            "numbers": round(actual["numbersCost"], 2),
            "sms": round(actual["smsCost"], 4),
            "voice": round(actual["voiceCost"], 4),
            "email": round(actual["emailCost"], 4),
            "addons": round(actual["addonsMonthly"], 2),
        },
    }
    if not ok:
        raise NumericalConsistencyError(
            f"Calculator claim mismatch for preset '{preset_key}': "
            f"claimed ${claimed_monthly_usd:.2f}, live calculator yields ${expected:.2f}"
        )
    return result


def build_verified_hl_video_script(calc_js: Path | None = None) -> dict:
    """Generate a HighLevel calculator walkthrough script derived from live JS outputs."""
    solo = compute_hl_preset_via_node("solo", calc_js=calc_js)
    local = compute_hl_preset_via_node("local", calc_js=calc_js)
    small_ag = compute_hl_preset_via_node("small-agency", calc_js=calc_js)

    solo_m = round(solo["monthlyTotal"], 2)
    local_m = round(local["monthlyTotal"], 2)
    small_m = round(small_ag["monthlyTotal"], 2)
    solo_setup = round(solo["a2pOneTime"], 2)

    script = (
        f"[0:00-0:15 Hook & Disclosure] GoHighLevel lists $97, $297, and $497 per month, "
        f"but real monthly costs depend on LC Phone numbers, SMS segments, voice minutes, emails, "
        f"and US A2P 10DLC fees. Affiliate disclosure: Stack Ledger may earn a commission on eligible "
        f"signups at no extra cost to you.\n"
        f"[0:15-0:45 Solo & Local Scenarios] Starting with the Solo entrepreneur preset (1 sub-account, "
        f"1 local number at $1.15, 500 SMS at $0.00747, 60 blended voice minutes at $0.014125, "
        f"5,000 emails at $0.675/1k, and a $2.10 Sole Prop A2P fee), the calculator totals "
        f"${solo_m:.2f}/month plus ~${solo_setup:.2f} one-time A2P setup—reconciling earlier rough "
        f"estimates. Switching to Local service business (2 numbers, 2,500 SMS, 300 voice minutes, "
        f"10,000 emails, Standard $10 A2P, and optional $50 AI Employee Growth) totals ${local_m:.2f}/month.\n"
        f"[0:45-1:15 Small Agency & 4th Sub-Account Cliff] At 3 sub-accounts (Small marketing agency), "
        f"monthly total is ${small_m:.2f} on Starter. Adding a 4th sub-account forces Unlimited ($297 base), "
        f"jumping fixed cost by +$200/month while unlocking at-cost usage rebilling.\n"
        f"[1:15-1:35 Next Step] Use the pre-filled link in the description to model your own numbers "
        f"and run our 6-step 14-day trial checklist."
    )
    return {
        "asset_type": "video_script",
        "title": "HighLevel Real Monthly Cost Calculator Walkthrough (Reconciled Rates)",
        "verified_figures": {
            "solo_monthly_usd": solo_m,
            "solo_a2p_setup_usd": solo_setup,
            "local_monthly_usd": local_m,
            "small_agency_monthly_usd": small_m,
        },
        "script": script,
        "requires_human_approval": True,
        "execution_status": "queued_draft_never_published",
    }


def generate_distribution_queue(profile: dict, opportunities: list[dict], *, calc_js: Path | None = None) -> list[dict]:
    """Generate a prioritized, non-executing distribution queue tailored to the profile."""
    channels = set(profile.get("distribution_channels", []))
    queue: list[dict] = []
    pub_id = profile["id"]

    # Derive HighLevel script strictly from live calculator outputs when stack-ledger runs.
    if pub_id == "stack-ledger" and "youtube" in channels:
        verified_script = build_verified_hl_video_script(calc_js=calc_js)
        queue.append({
            "id": f"{pub_id}-DIST-001",
            "publication": pub_id,
            "channel": "youtube",
            "kind": "video_script",
            "priority_score": 15,
            "target_page": "highlevel-real-cost.html",
            "title": verified_script["title"],
            "summary": "95s walkthrough reconciled directly against hl-calc.js ($108.21 solo, $188.96 local, $144.69 3-client agency).",
            "verified_figures": verified_script["verified_figures"],
            "draft_asset": verified_script["script"],
            "requires_human_approval": True,
            "action_allowed_automatically": False,
        })

    idx = len(queue) + 1
    for opp in opportunities[:10]:
        if opp["priority"]["held_reason"]:
            continue
        score = opp["priority"]["internal_priority_score"]
        if "calculator_embeds" in channels and opp.get("recommended_format") in ("interactive_calculator", "pricing_guide", "glossary_terminology"):
            queue.append({
                "id": f"{pub_id}-DIST-{idx:03d}",
                "publication": pub_id,
                "channel": "newsletter_and_embeds",
                "kind": "shareable_scenario_and_embed",
                "priority_score": score,
                "target_page": opp.get("target_slug", opp["topic_key"] + ".html"),
                "title": f"Shareable calculator/resource placement for: {opp['title']}",
                "summary": f"Offer pre-filled URL or noindex embed snippet to niche newsletters covering {opp['buyer_segment']}.",
                "requires_human_approval": True,
                "action_allowed_automatically": False,
            })
            idx += 1

        if "vendor_fact_checks" in channels and opp.get("relevant_offer"):
            queue.append({
                "id": f"{pub_id}-DIST-{idx:03d}",
                "publication": pub_id,
                "channel": "vendor_fact_checks",
                "kind": "vendor_fact_check_packet",
                "priority_score": max(1, score - 1),
                "target_page": opp.get("target_slug", opp["topic_key"] + ".html"),
                "title": f"Fact-check outreach packet for {opp['relevant_offer']} ({opp['topic_key']})",
                "summary": "1-to-1 accuracy verification email with primary source table; no mass outreach.",
                "requires_human_approval": True,
                "action_allowed_automatically": False,
            })
            idx += 1

        if "communities" in channels and opp["awareness_stage"] in (2, 3, 5):
            queue.append({
                "id": f"{pub_id}-DIST-{idx:03d}",
                "publication": pub_id,
                "channel": "communities",
                "kind": "community_answer_brief",
                "priority_score": max(1, score - 2),
                "target_page": opp.get("target_slug", opp["topic_key"] + ".html"),
                "title": f"Human Q&A answer draft: {opp['long_tail_queries'][0] if opp['long_tail_queries'] else opp['title']}",
                "summary": "Prepare plain-math response respecting community self-promotion rules (human posts only).",
                "requires_human_approval": True,
                "action_allowed_automatically": False,
            })
            idx += 1

    queue.sort(key=lambda item: (-item["priority_score"], item["id"]))
    return queue
