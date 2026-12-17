"""Two source-checked HighLevel billing pages produced by the V2 publishing workflow.

Facts come from HighLevel help articles read on 2026-12-16. Every figure on the page is recomputed here from the
rates shown, so the arithmetic cannot drift from the table. Nothing on these pages is a hands-on test.
"""
from __future__ import annotations

import json
import math
import sys
from html import escape as e
from pathlib import Path

_ENGINE_INTEL = Path(__file__).resolve().parent.parent.parent / "engine" / "intelligence"
if str(_ENGINE_INTEL) not in sys.path:
    sys.path.insert(0, str(_ENGINE_INTEL))

import crm  # noqa: E402
from offers import resolve_action  # noqa: E402
from video import evaluate_video_candidate, render_video_card, render_video_link_list  # noqa: E402

CHECKED = "2026-12-16"
LIVE_SEEDS = _ENGINE_INTEL / "seeds" / "stack-ledger-live-2026-12-16.json"

# Rates as published on HighLevel's LC Phone pricing guide (modified 12 Oct 2026). USD. US/Canada.
# These must equal the constants in hl-calc.js. A test enforces it.
RATES = {
    "number_monthly": 1.15,
    "sms_list": 0.0083,
    "sms_segment": 0.00747,
    "voice_out": 0.0166,
    "voice_in": 0.01165,
    "email_per_thousand": 0.675,
    "recording_per_min": 0.0025,
    "storage_per_min_month": 0.0005,
    "transcription_per_min": 0.024,
}

SRC = {
    "wallet": "https://help.gohighlevel.com/support/solutions/articles/155000005620-wallet-auto-recharge-and-smart-adjustment-settings",
    "lcphone": "https://help.gohighlevel.com/support/solutions/articles/48001223556-lc-phone-pricing-structure",
    "pricing_guide": "https://help.gohighlevel.com/support/solutions/articles/155000001156-highlevel-pricing-guide",
    "a2p_reject": "https://help.gohighlevel.com/support/solutions/articles/155000007572",
    "intl_msg": "https://ideas.gohighlevel.com/changelog/messaging-and-phone-numbers-pricing-updates-effective-october-13-2026",
    "intl_voice": "https://ideas.gohighlevel.com/changelog/voice-pricing-updates-effective-october-13-2026",
}


def money(x: float) -> str:
    return f"${x:,.2f}"


def wallet_example() -> dict:
    """The 10-client agency month used by the calculator's 'growing agency' preset, rebuilt from the published rates."""
    rows = [
        ("Local numbers", "10 × $1.15", 10 * RATES["number_monthly"]),
        ("SMS segments, in and out", "15,000 × $0.00747", 15000 * RATES["sms_segment"]),
        ("Outbound voice", "300 min × $0.0166", 300 * RATES["voice_out"]),
        ("Inbound voice", "300 min × $0.01165", 300 * RATES["voice_in"]),
        ("LC Email", "60 × $0.675 per 1,000", 60 * RATES["email_per_thousand"]),
    ]
    total = sum(r[2] for r in rows)
    broadcast = 25000 * RATES["sms_segment"]
    return {"rows": rows, "total": total, "broadcast": broadcast,
            "topups_month": total / 50.0, "topups_broadcast": math.ceil(broadcast / 50.0),
            "week_trigger": 3 * 50.0}


def _videos(topic_key: str) -> tuple[list[tuple[dict, dict]], list[tuple[dict, dict]]]:
    data = json.loads(LIVE_SEEDS.read_text(encoding="utf-8"))
    embed, links = [], []
    for opp in data["opportunities"]:
        if opp["topic_key"] != topic_key:
            continue
        for vc in opp.get("video_plan", []):
            ev = evaluate_video_candidate(vc, as_of=CHECKED, max_age_days=vc.get("max_age_days", 548),
                                          relevant_change_date=vc.get("relevant_change_date"))
            (embed if ev["decision"] in ("embed", "embed_with_caveat") else links).append((vc, ev))
    return embed, links


def _video_section(topic_key: str, heading: str, intro: str) -> str:
    embed, links = _videos(topic_key)
    parts = [f"<h2>{e(heading)}</h2><p>{intro}</p>"]
    parts += [render_video_card(c, ev) for c, ev in embed]
    if links:
        parts.append("<p class=\"mini\">Other videos we found but did not embed:</p>" + render_video_link_list(links))
    return "".join(parts)


def _sources(keys: list[str]) -> str:
    labels = {
        "wallet": "Wallet auto-recharge and Smart Adjustment (modified 12 Aug 2026)",
        "lcphone": "LC Phone pricing guide (modified 12 Oct 2026)",
        "pricing_guide": "HighLevel pricing guide (modified 9 Dec 2026)",
        "a2p_reject": "A2P campaign rejections and required fixes (modified 17 Nov 2026)",
        "intl_msg": "Messaging and phone number price changes, international (posted 21 Sep 2026)",
        "intl_voice": "Voice price changes, international (posted 1 Oct 2026)",
    }
    return '<div class="sources">' + "".join(
        f'<a href="{e(SRC[k])}" rel="noopener noreferrer">{e(labels[k])} ↗</a>' for k in keys) + "</div>"


def build_wallet_page_content(*, offers, production: bool, disclosure: str, single: bool = False):
    slug = "highlevel-wallet-auto-recharge"
    title = "HighLevel Agency Wallet: how auto-recharge and Smart Adjustment bill you"
    desc = ("What HighLevel's own help pages say about wallet auto-recharge, Smart Adjustment, inbound texts, "
            "whole-minute voice billing and rebilling markup, with a worked monthly example and the gaps the docs leave open.")
    ex = wallet_example()

    def lnk(t: str) -> str:
        return ("#" + t) if single else (t + ".html")

    act = resolve_action(offers, "highlevel", fallback_url="https://www.gohighlevel.com/pricing",
                         fallback_label="Visit HighLevel pricing", page_id=slug, cta_id="wallet-hl-cta", production=production)
    calc_href = "#hl-calc" if single else "highlevel-real-cost.html#hl-calc"
    actions = crm.action_panel(act, f'<a class="cta ghost" href="{calc_href}">Model your own month</a>')

    ex_rows = "".join(f"<tr><th scope=\"row\">{e(a)}</th><td>{e(b)}</td><td>{money(c)}</td></tr>" for a, b, c in ex["rows"])
    body = f"""<article class="crm-page" id="{slug}">
<div class="eyebrow">HighLevel billing / usage wallet</div>
<h1>{e(title)}</h1>
<p class="lead">HighLevel's $97, $297 and $497 subscriptions do not pay for texts, calls, emails or carrier fees. Those come out of a prepaid Agency Wallet that refills itself from your card. The wallet help page says auto-recharge cannot be switched off, so the real decision is how you set it, not whether to use it.</p>
{disclosure}
<p class="mini">Documentation-based. Every rule below comes from a HighLevel help article read on {CHECKED} (checked {CHECKED}). We did not run a paid test account for this page. Where HighLevel's pages are silent, we say so.</p>

<p class="note"><strong>Short answer:</strong> Budget the subscription and the wallet separately. For a ten-client agency sending 15,000 text segments, the published rates give about <strong>{money(ex['total'])} a month</strong> of wallet usage on top of the plan, before A2P fees and add-ons. At a $50 recharge amount that is roughly {ex['topups_month']:.1f} top-ups a month. One 25,000-segment broadcast costs {money(ex['broadcast'])}, {ex['topups_broadcast']} top-ups of $50 inside one week. That is more than three, which is the pattern HighLevel says makes Smart Adjustment raise the recharge level.</p>

<h2>What HighLevel's help pages state</h2>
<div class="table-frame" role="region" tabindex="0" aria-label="Wallet and usage billing rules with their sources">
<table class="feature-table">
<caption>Wallet and usage billing rules (source-checked {CHECKED})</caption>
<thead><tr><th scope="col">Rule</th><th scope="col">What the page says</th><th scope="col">What it does not say</th></tr></thead>
<tbody>
<tr><th scope="row">Auto-recharge</th><td>“Wallet Auto Recharge cannot be disabled.” You choose a threshold balance and a recharge amount. The card saved on the agency account is charged.</td><td>The list of selectable thresholds and amounts. The article's example is $50 with a $25 threshold.</td></tr>
<tr><th scope="row">Smart Adjustment</th><td>If it triggers more than three times in seven days, HighLevel raises the recharge amount to the next level for future top-ups. It can be turned off with “Disable Auto-update”.</td><td>The ladder of levels. It mentions $500 only as an example.</td></tr>
<tr><th scope="row">What the wallet pays for</th><td>Usage such as phone, email and AI. It does not pay the agency's HighLevel subscription.</td><td>Which add-ons bill through the wallet and which bill on the subscription invoice.</td></tr>
<tr><th scope="row">US and Canada SMS</th><td>${RATES['sms_segment']} per segment, inbound and outbound. The page applies a 10% discount to a ${RATES['sms_list']} list price.</td><td>How a long message is split into segments.</td></tr>
<tr><th scope="row">Inbound texts</th><td>Billed at the same rate as outbound.</td><td>Any cap on inbound volume.</td></tr>
<tr><th scope="row">Undelivered texts</th><td>Charged once a delivery attempt is made. “Refunds will not be provided for undelivered SMS.”</td><td>Whether carrier-filtered messages are treated differently.</td></tr>
<tr><th scope="row">Voice</th><td>Billed in whole minutes, partial minutes round up. US and Canada total ${RATES['voice_out']}/min outbound and ${RATES['voice_in']}/min inbound local.</td><td>Rounding rules for calls that ring without connecting.</td></tr>
<tr><th scope="row">Call recording</th><td>${RATES['recording_per_min']}/min to record, ${RATES['storage_per_min_month']}/min a month to store, ${RATES['transcription_per_min']}/min to transcribe.</td><td>Retention limits.</td></tr>
<tr><th scope="row">5% markup</th><td>A fixed 5% applies at sub-account level “only when re-billing is enabled” to A2P registration fees, SMS and MMS carrier fees, Verified Caller ID and RCS carrier fees.</td><td>Whether it is included in the headline per-segment rate.</td></tr>
<tr><th scope="row">If the card fails</th><td>Not stated on either article.</td><td>Whether sending pauses, and for how long.</td></tr>
</tbody></table></div>
<p class="mini">One third-party guide says HighLevel's 5% markup applies “regardless” of rebilling. HighLevel's own LC Phone page, modified 12 Oct 2026, says it applies only when re-billing is enabled. We follow HighLevel's page. Compare your first invoice with the published rates before you trust either reading.</p>

<h2>A worked month for a ten-client agency</h2>
<p>This uses the same inputs as the “growing agency” preset in our <a href="{calc_href}">HighLevel cost calculator</a>, with voice split evenly between outbound and inbound. The split is our assumption, not HighLevel's.</p>
<div class="table-frame" role="region" tabindex="0" aria-label="Worked wallet usage example">
<table class="feature-table">
<caption>Illustrative wallet usage, US rates, before A2P fees and add-ons</caption>
<thead><tr><th scope="col">Item</th><th scope="col">Arithmetic</th><th scope="col">Monthly cost</th></tr></thead>
<tbody>{ex_rows}<tr><th scope="row">Wallet usage total</th><td>Sum of the rows above</td><td><strong>{money(ex['total'])}</strong></td></tr></tbody></table></div>
<ul>
<li><strong>Top-ups at a $50 recharge amount:</strong> {money(ex['total'])} ÷ $50 = {ex['topups_month']:.2f}, so three or four top-ups a month, about one a week.</li>
<li><strong>When Smart Adjustment is likely to fire:</strong> more than three top-ups in seven days means about {money(ex['week_trigger'])} or more of usage in a week at a $50 step. This follows from HighLevel's rule. It is not a documented guarantee.</li>
<li><strong>A single broadcast:</strong> 25,000 × $0.00747 = {money(ex['broadcast'])}, which needs {ex['topups_broadcast']} top-ups of $50 in one burst.</li>
</ul>

<h2>Questions agencies ask next</h2>
<h3>Why do other guides quote $0.0079 per segment?</h3>
<p>HighLevel's page shows a $0.0083 list price with a 10% discount applied for US and Canada, which gives $0.00747. Two of the guides we read quote “around $0.0079” or a range of $0.01 to $0.04 and do not show where the figure comes from. Use the vendor page and its modified date.</p>
<h3>Do replies cost money?</h3>
<p>Yes. HighLevel states inbound and outbound texts bill at the same rate, so a conversation costs twice a broadcast of the same length.</p>
<h3>Do the October 2026 price changes affect a US or Canadian agency?</h3>
<p>The two changelog posts effective 13 October 2026 list select international SMS destinations, international phone-number rentals and international voice routes. US and Canada rates are not in them. Customers with a fixed-price agreement keep that pricing for its term. Agencies with clients in countries such as Hong Kong, the Philippines or Switzerland should read the tables on the changelog pages.</p>
<h3>What should I check in the first week of a trial?</h3>
<ol>
<li>Set the threshold and recharge amount on purpose. You cannot avoid auto-recharge, so choose a step you can afford.</li>
<li>Decide whether to leave Smart Adjustment on. It protects delivery during a burst and raises what your card is charged.</li>
<li>Send 50 realistic texts and compare the wallet transactions with the published rates.</li>
<li>Ask HighLevel support what happens when the card on file declines, and write down the answer and the date.</li>
<li>Check whether re-billing is enabled on a sub-account before you read the 5% markup into an invoice.</li>
</ol>

<h2>Who should not worry about this</h2>
<p>A single business on Starter sending a few hundred texts will see one small top-up a month. The risk is a surprise charge, not a large one. If your prospects answer by email or phone, you may never need the wallet. See <a href="{lnk('a2p-10dlc-guide')}">the A2P 10DLC guide</a> for the carrier fees that sit beside it, and <a href="{lnk('highlevel-vs-pipedrive')}">HighLevel vs Pipedrive</a> if you are still deciding whether you need texting at all.</p>

{_video_section('hl-wallet-auto-recharge', 'Video: how HighLevel describes rebilling and wallets',
                'This is the vendor’s own walkthrough. It is useful for seeing the Agency View screens, and it is not independent testing. Load it only if you want it.')}

<h2>How this page was made</h2>
<p>We read the cited HighLevel help articles on {CHECKED} and recomputed every total from the rates shown. We read three existing English-language guides to see what they cover: one is a rival vendor's blog, one is an individual's post with no affiliate disclosure we could find, and one is a disclosed affiliate review. None states the three-top-ups-in-seven-days rule or says what happens when the card fails, and one implies you control whether auto-recharge runs. We did not open a HighLevel account for this page. Our commercial relationship is explained in the disclosure above.</p>
{actions}
{_sources(['wallet', 'lcphone', 'pricing_guide', 'intl_msg', 'intl_voice'])}
<p><a href="{lnk('highlevel-real-cost')}">HighLevel real cost calculator</a> · <a href="{lnk('a2p-10dlc-guide')}">A2P 10DLC guide</a> · <a href="{lnk('review-highlevel')}">HighLevel review</a></p>
</article>"""
    return title, desc, body


def build_a2p_rejection_content(*, offers, production: bool, disclosure: str, single: bool = False):
    slug = "highlevel-a2p-campaign-rejected"
    title = "HighLevel A2P campaign rejected: what you can resubmit, what needs a new campaign"
    desc = ("A triage table for rejected A2P 10DLC campaigns in HighLevel: which rejection families can be corrected and "
            "resubmitted, which cannot, what it costs while you wait, and where HighLevel's own pages disagree.")

    def lnk(t: str) -> str:
        return ("#" + t) if single else (t + ".html")

    act = resolve_action(offers, "highlevel", fallback_url="https://www.gohighlevel.com/pricing",
                         fallback_label="Visit HighLevel pricing", page_id=slug, cta_id="a2p-reject-hl-cta", production=production)
    actions = crm.action_panel(act, f'<a class="cta ghost" href="{lnk("a2p-10dlc-guide")}">A2P 10DLC fee guide</a>')
    clients = 10
    monthly_wait = clients * 10.50
    setup_high = clients * 64.00

    body = f"""<article class="crm-page" id="{slug}">
<div class="eyebrow">SMS compliance / troubleshooting</div>
<h1>{e(title)}</h1>
<p class="lead">A rejected A2P 10DLC campaign is not always a dead end. HighLevel groups rejection reasons into families you can correct and resubmit, and families you cannot. Knowing which one you have saves a week of retrying the wrong fix.</p>
{disclosure}
<p class="mini">Documentation-based (checked {CHECKED}). Built from HighLevel's rejection article, modified 17 Nov 2026, and its LC Phone pricing page, modified 12 Oct 2026. We did not submit a campaign. We cannot promise approval, and nobody outside the carriers can.</p>

<p class="note"><strong>Short answer:</strong> Read the carrier error code on the rejection first. Opt-in, website, business identity, use case and registration problems are listed as correctable. Content in the SHAFT, disallowed and high-risk families is listed as not eligible for resubmission, and the article's only route for those is an appeal to support. If the use case or opt-in message cannot be edited, you may need to create a new campaign.</p>

<h2>Triage by rejection family</h2>
<div class="table-frame" role="region" tabindex="0" aria-label="A2P rejection families and what to do">
<table class="feature-table">
<caption>Rejection families in HighLevel's article (source-checked {CHECKED})</caption>
<thead><tr><th scope="col">Family</th><th scope="col">Codes listed</th><th scope="col">Resubmit?</th><th scope="col">Check first</th></tr></thead>
<tbody>
<tr><th scope="row">Opt-in and consent</th><td>30909, 30913, 30924, 30932</td><td>Yes, after correcting</td><td>The wording and placement of the consent shown next to the phone field, and that it matches the campaign.</td></tr>
<tr><th scope="row">Website</th><td>30919–30922, 30891, 30907, 30908, 30888</td><td>Yes</td><td>That the site loads, names the business, and carries the privacy policy and terms the campaign cites.</td></tr>
<tr><th scope="row">Business identity</th><td>30914, 30915, 30918, 30926, 30971, 30972, 30881, 30894, 30903</td><td>Yes</td><td>That the legal name, entity type and tax ID match your registration documents exactly.</td></tr>
<tr><th scope="row">Campaign use case</th><td>30910, 30911, 30912, 30916, 30928, 30929, 30930, 30886, 30893, 30892, 30889</td><td>Yes, but the use case may be locked</td><td>That the description, use case and sample messages describe the same traffic.</td></tr>
<tr><th scope="row">Registration and brand</th><td>30895, 30898, 30995</td><td>Yes</td><td>Brand details against the registration record.</td></tr>
<tr><th scope="row">SHAFT content</th><td>30953–30958</td><td>No</td><td>Appeal to support if you believe it was misjudged.</td></tr>
<tr><th scope="row">Disallowed content</th><td>30940–30952</td><td>No</td><td>Appeal route only.</td></tr>
<tr><th scope="row">High risk</th><td>30959–30964</td><td>No</td><td>Appeal route only.</td></tr>
<tr><th scope="row">Older codes</th><td>30882–30885, 30897</td><td>See the article</td><td>HighLevel lists these as codes from before 23 March 2026 that still appear on old rejections.</td></tr>
</tbody></table></div>
<p>Two pointers from the same article. A campaign can carry several reasons, so fix all of them before you resubmit. The “Maximum 3 tries exhausted” message is described as failed attempts caused by mismatched or invalid business details, and the article points to the form and your IRS letter (CP 575 or 147c).</p>

<h2>What the wait costs</h2>
<p>HighLevel's LC Phone page says that submitting “starts both your one time registration fee and monthly campaign fee, regardless of the review outcome.” For an agency with {clients} client brands on high-volume campaigns at $10.50 a month, that is {clients} × $10.50 = <strong>{money(monthly_wait)} a month</strong> accruing while campaigns are stuck, plus {clients} × $64.00 = {money(setup_high)} of one-time registration fees. Sole-proprietor campaigns are listed at up to $2.10 a month and low-volume campaigns at $1.50 to $10.50. Texts over unregistered numbers may not deliver, so the cost of waiting is also lost follow-up.</p>

<h2>Where the pages disagree</h2>
<ul>
<li><strong>Resubmission fees:</strong> The LC Phone page says that from 1 February 2026 resubmissions are free and the $15 resubmission fee was removed. The rejection article says fee handling “can vary depending on the rejection type and current carrier requirements”. We treat free resubmission as stated but unconfirmed for every code. Ask support before you resubmit a campaign you cannot afford to have charged.</li>
<li><strong>Appeals:</strong> For ineligible codes the article tells you to contact support with the subject line “10DLC Campaign Appeal for [your business name or number]”. It gives no response time.</li>
</ul>

<h2>Questions agencies ask next</h2>
<h3>Do I edit the campaign or start a new one?</h3>
<p>Try editing first for the correctable families. HighLevel says the use case and opt-in message may not be editable during resubmission, and then you may need to create and submit a new campaign.</p>
<h3>Why was a campaign rejected when I only changed one thing?</h3>
<p>HighLevel tells you to check that the description, use case, sample messages, website, opt-in flow, privacy policy and terms are accurate and consistent with each other. A change in one place can break the match in another.</p>
<h3>I run many client brands. Can I share one campaign?</h3>
<p>Each separate legal business is registered on its own. Our <a href="{lnk('a2p-10dlc-guide')}">A2P 10DLC guide</a> explains the per-client fee structure.</p>
<h3>When should I stop and contact support?</h3>
<p>When the code is in a non-resubmittable family, when you see “Maximum 3 tries exhausted”, or when two reviews in a row give reasons you cannot reconcile with your submission.</p>

{_video_section('a2p-campaign-rejection-triage', 'Videos we found, and why none is embedded',
                'Several creators explain A2P rejections. We could verify that each video is embeddable. We could not verify upload dates or sponsorship from the video pages, and HighLevel changed its error codes on 23 March 2026, so older tutorials may describe codes that no longer match. Treat them as leads, and check anything they say against the table above.')}

<h2>How this page was made</h2>
<p>We read HighLevel's rejection article and pricing page, then read one competing vendor guide (JustCall's) to see what an alternative covers. It lists correctable and non-correctable families but gives no fee, appeal or new-campaign guidance and shows no absolute date. A second competing page returned a 404 and was not used. We did not register a brand or submit a campaign.</p>
{actions}
{_sources(['a2p_reject', 'lcphone'])}
<p><a href="{lnk('a2p-10dlc-guide')}">A2P 10DLC guide</a> · <a href="{lnk('highlevel-wallet-auto-recharge')}">Wallet and usage billing</a> · <a href="{lnk('highlevel-real-cost')}">HighLevel real cost calculator</a></p>
</article>"""
    return title, desc, body
