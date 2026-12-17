"""Build the source-backed HighLevel Real Monthly Cost Calculator and buying guide."""
from __future__ import annotations

from html import escape as e

from offers import resolve_action
import crm

HL_SOURCES = {
    "HighLevel Pricing": "https://www.gohighlevel.com/pricing",
    "LC Phone Pricing": "https://help.gohighlevel.com/support/solutions/articles/48001223556-lc-phone-pricing-structure",
    "LC Email Pricing": "https://help.gohighlevel.com/support/solutions/articles/48001220605-what-is-lc-email-",
    "A2P 10DLC Fees": "https://help.gohighlevel.com/support/solutions/articles/155000000575-a2p-10dlc-messaging-fees-registration-monthly-carrier-costs",
    "AI Employee Pricing": "https://help.gohighlevel.com/support/solutions/articles/155000003908-how-to-enable-and-bill-ai-employee",
    "HIPAA Add-On": "https://help.gohighlevel.com/support/solutions/articles/48001213863-hipaa-compliance-add-on",
    "WhatsApp Pricing": "https://help.gohighlevel.com/support/solutions/articles/48001238509-whatsapp-pricing-and-billing",
}


def _calc_scenario(
    *,
    label: str,
    sub_accounts: int,
    billing: str = "monthly",
    saas_mode: bool = False,
    numbers: int,
    sms: int,
    voice: int,
    emails: int,
    a2p: str,
    ai: str = "none",
    dedicated_ip: bool = False,
    whatsapp: int = 0,
    hipaa: bool = False,
    preset_slug: str,
) -> dict:
    if saas_mode:
        tier_name, base_m, base_y = "Agency Pro ($497)", 497.0, 4970.0
    elif sub_accounts > 3 or dedicated_ip:
        tier_name, base_m, base_y = "Unlimited ($297)", 297.0, 2970.0
    else:
        tier_name, base_m, base_y = "Starter ($97)", 97.0, 970.0

    base = (base_y / 12.0) if billing == "annual" else base_m
    usage = numbers * 1.15 + sms * 0.00747 + voice * 0.014125 + (emails / 1000.0) * 0.675
    a2p_rate = {"none": 0.0, "sole": 2.10, "standard": 10.00}[a2p]
    a2p_m = (sub_accounts if a2p != "none" else 0) * a2p_rate
    ai_m = {"none": 0.0, "growth": 50.0, "unlimited": 97.0}[ai]
    ip_m = 59.0 if (dedicated_ip and tier_name != "Starter ($97)") else 0.0
    addons = a2p_m + ai_m + ip_m + whatsapp * 10.0 + (297.0 if hipaa else 0.0)
    total_m = base + usage + addons
    total_y = (base_y if billing == "annual" else base_m * 12.0) + (usage + addons) * 12.0
    return {
        "label": label,
        "slug": preset_slug,
        "sub_accounts": sub_accounts,
        "tier": tier_name,
        "base": base,
        "usage": usage,
        "addons": addons,
        "monthly": total_m,
        "annual": total_y,
    }


STATIC_SCENARIOS = [
    _calc_scenario(
        label="Solo entrepreneur",
        preset_slug="solo",
        sub_accounts=1,
        numbers=1,
        sms=500,
        voice=60,
        emails=5000,
        a2p="sole",
    ),
    _calc_scenario(
        label="Local service business",
        preset_slug="local",
        sub_accounts=1,
        numbers=2,
        sms=2500,
        voice=300,
        emails=10000,
        a2p="standard",
        ai="growth",
    ),
    _calc_scenario(
        label="Small marketing agency (3 clients)",
        preset_slug="small-agency",
        sub_accounts=3,
        numbers=3,
        sms=4500,
        voice=240,
        emails=25000,
        a2p="standard",
    ),
    _calc_scenario(
        label="Growing multi-client agency (10 clients)",
        preset_slug="growing-agency",
        sub_accounts=10,
        numbers=10,
        sms=15000,
        voice=600,
        emails=60000,
        a2p="standard",
    ),
    _calc_scenario(
        label="Agency reselling software (SaaS Mode, 15 clients)",
        preset_slug="saas-agency",
        sub_accounts=15,
        saas_mode=True,
        numbers=15,
        sms=25000,
        voice=1000,
        emails=100000,
        a2p="standard",
        dedicated_ip=True,
    ),
]


def _hl_sources_html() -> str:
    return '<div class="sources">' + "".join(
        f'<a href="{e(url)}" rel="noopener noreferrer">{e(name)} ↗</a>'
        for name, url in HL_SOURCES.items()
    ) + "</div>"


def build_highlevel_calculator_widget(*, base: str = "", disclosure: str = "", embed: bool = False) -> str:
    embed_src = f"{base}/embed-highlevel-calculator.html" if base else "embed-highlevel-calculator.html"
    embed_snippet = e(
        f'<iframe src="{embed_src}" title="HighLevel Real Monthly Cost Calculator — Stack Ledger" '
        f'width="100%" height="760" style="border:1px solid #313b30;border-radius:10px" loading="lazy"></iframe>'
    )
    heading_tag = "h1" if embed else "h2"
    share_details = (
        ""
        if embed
        else f"""<details class="share-embed"><summary>Share or embed this HighLevel calculator</summary>
<p class="mini">Send a pre-filled scenario URL to a business partner or newsletter audience (for example <code>?sub=3&amp;bill=monthly&amp;saas=0&amp;num=3&amp;sms=4500&amp;min=240&amp;em=25000&amp;a2p=standard&amp;ai=none&amp;ip=0&amp;wa=0&amp;hipaa=0#hl-calc</code>), or embed the compact view below:</p>
<pre class="embed-code"><code>{embed_snippet}</code></pre></details>"""
    )

    presets_html = "".join(
        f'<button type="button" data-hl-preset="{s["slug"]}" aria-pressed="{"true" if s["slug"] == "small-agency" else "false"}">{e(s["label"].split(" (")[0])}</button>'
        for s in STATIC_SCENARIOS
    )
    d = STATIC_SCENARIOS[2]  # Small marketing agency default matching JS initial preset

    return f"""<section id="hl-calc" class="hl-calc-box">
<div class="eyebrow">Interactive total cost model</div>
<{heading_tag}>Model your real HighLevel monthly bill.</{heading_tag}>
<p>US &amp; Canada LC Phone / LC Email reference rates · Base subscription + variable usage + compliance &amp; add-ons.</p>
{disclosure}
<div class="tools" role="group" aria-label="Business scenario presets">{presets_html}</div>
<div class="hl-grid">
  <div><label for="hlSub">Sub-accounts (locations) <b id="hlSubValue">{d['sub_accounts']}</b></label><input id="hlSub" type="range" min="1" max="50" value="{d['sub_accounts']}"><small>Starter allows 3; sub-account #4 triggers Unlimited ($297/mo).</small></div>
  <div><label for="hlNum">Local phone numbers <b id="hlNumValue">3</b></label><input id="hlNum" type="range" min="0" max="50" value="3"><small>$1.15/mo per US/CA local number ($2.15/mo toll-free).</small></div>
  <div><label for="hlSms">Monthly SMS segments <b id="hlSmsValue">4,500</b></label><input id="hlSms" type="range" min="0" max="50000" step="250" value="4500"><small>$0.00747 per segment (inbound &amp; outbound, before carrier surcharges).</small></div>
  <div><label for="hlVoice">Monthly voice minutes <b id="hlVoiceValue">240</b></label><input id="hlVoice" type="range" min="0" max="5000" step="30" value="240"><small>Blended $0.0141/min (50% outbound $0.0166 + 50% inbound $0.01165).</small></div>
  <div><label for="hlEmail">Monthly emails <b id="hlEmailValue">25,000</b></label><input id="hlEmail" type="range" min="0" max="250000" step="1000" value="25000"><small>LC Email: $0.675 per 1,000 emails sent across all tiers.</small></div>
  <div><label for="hlWa">WhatsApp sub-accounts <b id="hlWaValue">0</b></label><input id="hlWa" type="range" min="0" max="20" value="0"><small>Optional $10/mo per enabled location (Meta fees + 5% separate).</small></div>
</div>
<div class="hl-selects">
  <div><label for="hlBill">Billing cycle</label><select id="hlBill"><option value="monthly">Monthly list price</option><option value="annual">Annual prepaid (~17% off base)</option></select></div>
  <div><label for="hlA2p">A2P 10DLC US SMS campaign</label><select id="hlA2p"><option value="none">None / Email-only ($0/mo)</option><option value="sole">Sole Proprietor (~$2.10/mo per brand)</option><option value="standard" selected>Standard Campaign (~$10.00/mo per brand)</option></select></div>
  <div><label for="hlAi">AI Employee (1 active location)</label><select id="hlAi"><option value="none" selected>Pay-per-use only ($0 fixed)</option><option value="growth">AI Employee Growth ($50/mo)</option><option value="unlimited">AI Employee Unlimited ($97/mo)</option></select></div>
</div>
<div class="hl-toggles">
  <label><input type="checkbox" id="hlSaas"> Enable SaaS Mode &amp; custom markup rebilling (requires $497 Agency Pro)</label>
  <label><input type="checkbox" id="hlIp"> Add Dedicated Email IP ($59/mo, requires Unlimited or Pro)</label>
  <label><input type="checkbox" id="hlHipaa"> Add HIPAA Compliance ($297/mo account-wide)</label>
</div>
<div aria-live="polite">
  <div class="results hl-results">
    <div class="result win"><span class="signal-type">Estimated monthly total</span><strong id="hlMonthlyTotal">${d['monthly']:,.2f}/mo</strong><small id="hlTierName">{d['tier']} · Monthly</small></div>
    <div class="result"><span class="signal-type">Estimated annual run-rate</span><strong id="hlAnnualTotal">${round(d['annual']):,}/yr</strong><small id="hlBaseValue">Base: ${d['base']:,.2f}/mo</small></div>
    <div class="result"><span class="signal-type">Variable LC Phone + Email</span><strong id="hlUsageValue">${d['usage']:,.2f}/mo</strong><small>Metered from Agency Wallet</small></div>
    <div class="result"><span class="signal-type">A2P &amp; optional add-ons</span><strong id="hlAddonsValue">${d['addons']:,.2f}/mo</strong><small>Pass-through + optional packs</small></div>
  </div>
  <p id="hlThresholdNote" class="hl-threshold">At Starter’s 3-sub-account ceiling. Adding a 4th sub-account jumps your base plan by +$200/mo to Unlimited.</p>
  <p id="hlBreakdown" class="mini">Breakdown: Base ${d['base']:,.2f} + Variable usage ${d['usage']:,.2f} + Compliance/Add-ons ${d['addons']:,.2f}.</p>
  <p id="hlSetupNote" class="mini">Estimated one-time A2P 10DLC registration (~$67.50 for 3 campaigns) billed separately at setup.</p>
</div>
<div class="tools share-bar"><button type="button" class="ghost" id="hlCopyScenario">Copy scenario link</button><button type="button" class="ghost" id="hlPrintScenario">Print estimate</button><span id="hlScenarioStatus" class="mini" role="status" aria-live="polite"></span></div>
{share_details}
<noscript><p class="mini">JavaScript is disabled. See the static five-scenario breakdown table below for fixed itemized monthly and annual totals.</p></noscript>
</section>"""


def build_highlevel_page_content(
    *,
    offers: dict | None,
    production: bool,
    disclosure: str,
    base: str = "",
    single: bool = False,
) -> tuple[str, str, str]:
    slug = "highlevel-real-cost"
    title = "HighLevel real monthly cost: base tiers, LC Phone, A2P & AI fees"
    desc = "Calculate what GoHighLevel actually costs per month across Starter ($97), Unlimited ($297), and Agency Pro ($497) once LC Phone SMS, voice, LC Email, A2P 10DLC, and AI add-ons are included."

    def lnk(target: str) -> str:
        return ("#" + target) if single else (target + ".html")

    hl_action = resolve_action(
        offers,
        "highlevel",
        fallback_url="https://www.gohighlevel.com/pricing",
        fallback_label="Visit HighLevel pricing",
        page_id=slug,
        cta_id="hl-cost-cta",
        production=production,
    )
    pd_action = resolve_action(
        offers,
        "pipedrive",
        fallback_url="https://www.pipedrive.com/en/pricing",
        fallback_label="Visit Pipedrive pricing",
        page_id=slug,
        cta_id="hl-alt-pipedrive",
        production=production,
    )
    si_action = resolve_action(
        offers,
        "systeme-io",
        fallback_url="https://systeme.io/pricing",
        fallback_label="Visit Systeme.io pricing",
        page_id=slug,
        cta_id="hl-alt-systeme",
        production=production,
    )

    scenario_rows = "".join(
        f"<tr><th scope='row'>{e(s['label'])}</th><td>{s['sub_accounts']}</td><td>{e(s['tier'])}</td>"
        f"<td>${s['base']:,.2f}</td><td>${s['usage']:,.2f}</td><td>${s['addons']:,.2f}</td>"
        f"<td><strong>${s['monthly']:,.2f}/mo</strong></td><td>${round(s['annual']):,}/yr</td></tr>"
        for s in STATIC_SCENARIOS
    )

    calc_html = build_highlevel_calculator_widget(base=base, disclosure=disclosure, embed=False)
    trial_cta = crm.action_panel(
        hl_action,
        f'<a class="cta ghost" href="{lnk("review-highlevel")}">Read HighLevel review</a>'
        f'<a class="cta ghost" href="{lnk("highlevel-vs-pipedrive")}">HighLevel vs Pipedrive</a>',
    )

    body = f"""<article class="crm-page" id="{slug}">
<div class="eyebrow">HighLevel total cost analysis / Stage 5 decision</div>
<h1>{e(title)}</h1>
<p class="lead">HighLevel’s advertised $97, $297, and $497 subscriptions do not include text messages, phone numbers, voice calls, emails, or A2P 10DLC carrier fees. Model your real monthly wallet spend before starting a trial.</p>
{disclosure}
<p class="note"><strong>Short answer:</strong> A single business on Starter ($97/mo) sending 500–2,500 texts typically pays <strong>$110–$145/mo</strong> before optional AI add-ons. A small agency hitting a <strong>4th sub-account</strong> jumps automatically from $97 to <strong>$297/mo Unlimited</strong> (+$200/mo), while automated SaaS Mode rebilling with markup requires <strong>$497/mo Agency Pro</strong>.</p>
{calc_html}
<h2>Five static real-world cost scenarios (no JavaScript required)</h2>
<p class="mini">Computed with US/Canada LC Phone 10%-discounted rates, LC Email ($0.675/1k), and Standard A2P 10DLC campaign pass-through (~$10/mo per registered client location) before one-time setup fees or taxes.</p>
<div class="table-frame" role="region" tabindex="0" aria-label="Five HighLevel monthly cost scenarios">
<table class="feature-table">
<caption>Representative monthly and annual HighLevel budgets (monthly billing, gross spend before client rebilling)</caption>
<thead><tr><th scope="col">Business profile</th><th scope="col">Sub-accounts</th><th scope="col">Required tier</th><th scope="col">Base plan</th><th scope="col">LC Phone &amp; Email</th><th scope="col">A2P &amp; add-ons</th><th scope="col">Monthly total</th><th scope="col">Annual total</th></tr></thead>
<tbody>{scenario_rows}</tbody>
</table></div>

<h2>Mandatory vs. variable vs. optional HighLevel charges</h2>
<div class="table-frame" role="region" tabindex="0" aria-label="HighLevel fee structure by category">
<table class="feature-table">
<caption>Official HighLevel subscription, usage, compliance, and optional add-on schedule (checked 2026-12-16)</caption>
<thead><tr><th scope="col">Cost item</th><th scope="col">Category</th><th scope="col">Published US/CA rate</th><th scope="col">What triggers it / region caveats</th></tr></thead>
<tbody>
<tr><th scope="row">Starter / Unlimited / Agency Pro</th><td>Mandatory base</td><td>$97 / $297 / $497 per month ($970 / $2,970 / $4,970 annual)</td><td>Starter caps at 3 sub-accounts; Unlimited unlocks unlimited sub-accounts &amp; at-cost rebilling; Pro unlocks SaaS Mode &amp; markup rebilling.</td></tr>
<tr><th scope="row">LC Phone local / toll-free number</th><td>Variable (per number)</td><td>$1.15/mo local · $2.15/mo toll-free</td><td>Required to send SMS or place/receive calls through LC Phone; international number rates vary by country.</td></tr>
<tr><th scope="row">LC Phone SMS &amp; MMS</th><td>Variable (per segment)</td><td>$0.00747/SMS segment · $0.0220/MMS</td><td>Applies to both outbound and inbound texts; messages over 160 GSM characters (or with emojis) split into multiple segments. Carrier surcharges apply separately.</td></tr>
<tr><th scope="row">LC Phone voice calls</th><td>Variable (per minute)</td><td>$0.0166/min outbound · $0.01165/min inbound local ($0.0198 toll-free)</td><td>Billed from prepaid Agency Wallet across all tiers; Voice AI calls still incur LC Phone telephony minutes separately.</td></tr>
<tr><th scope="row">LC Email sending &amp; verification</th><td>Variable</td><td>$0.675 per 1,000 emails · $2.50 per 1,000 verifications</td><td>Same rate on Starter, Unlimited, and Pro. Dedicated IP is optional at $59/mo (Unlimited/Pro only).</td></tr>
<tr><th scope="row">A2P 10DLC Brand &amp; Campaign</th><td>Mandatory for US SMS (region-specific)</td><td>~$22.50–$64.00 one-time · ~$2.10–$10.50/mo recurring</td><td>Direct pass-through from The Campaign Registry (TCR) for US 10DLC texting; separate per distinct client EIN/brand.</td></tr>
<tr><th scope="row">AI Employee bundles</th><td>Optional (per location)</td><td>$0 pay-per-use · $50/mo Growth · $97/mo Unlimited</td><td>Growth includes 1,000 Conversation AI responses + 100 Voice AI minutes; Unlimited covers fair-use AI engines (telephony billed separately). Workflow Premium AI actions cost $0.01/execution.</td></tr>
<tr><th scope="row">WhatsApp &amp; HIPAA add-ons</th><td>Optional</td><td>WhatsApp $10/mo per location (+ Meta fees + 5%) · HIPAA $297/mo agency-wide</td><td>HIPAA compliance cannot be turned off once enabled and must be activated per covered sub-account.</td></tr>
</tbody>
</table></div>

<h2>Three hidden cost cliffs buyers miss</h2>
<ol>
<li><strong>The 4th sub-account cliff ($97 → $297):</strong> Starter includes unlimited users and contacts, which makes solo and single-location buyers assume they will stay at $97. The moment you onboard a fourth client or separate business brand, you must upgrade to Unlimited ($297/mo)—a +$200/mo fixed jump.</li>
<li><strong>Multi-segment SMS &amp; A2P compliance delays:</strong> Long appointment reminders or texts containing emojis split into 2–3 billed segments on both outbound and inbound replies. For US numbers, each distinct client brand requires A2P 10DLC approval (~$22.50+ setup and ~$2.10–$10.50/mo) before reliable delivery begins. See our <a href="{lnk('a2p-10dlc-guide')}">A2P 10DLC fees and setup guide</a>.</li>
<li><strong>Agency Wallet rebilling vs. SaaS Mode ($297 vs. $497):</strong> Unlimited lets you rebill clients for LC Phone/Email <em>at cost</em>, offsetting variable wallet spend. Only Agency Pro ($497/mo) unlocks automated Stripe SaaS provisioning and custom usage markups. Do not pay an extra $200/mo for SaaS Mode until active client sub-accounts generate at least $200/mo in net software margin. HighLevel’s pricing page lists the $497 tier as “Founder” while its FAQ calls it “Pro”, and this page keeps the calculator label “Agency Pro”. For how the wallet charges your card, see <a href="{lnk('highlevel-wallet-auto-recharge')}">the Agency Wallet guide</a>.</li>
</ol>

<h2>When HighLevel is NOT the best choice</h2>
<p>Skip HighLevel if your business does not actively sell or confirm appointments via two-way SMS and automated multi-channel workflows:</p>
<ul>
<li><strong>Pure deal pipeline, no SMS workflows:</strong> <a href="{lnk('highlevel-vs-pipedrive')}">Pipedrive Lite ($14/seat/mo annual)</a> gives a 3-person sales team clean deal ownership for $42/mo—less than half of HighLevel Starter before usage fees. ({crm.render_action_link(pd_action, 'inline-ref')})</li>
<li><strong>Solo creator or first lead magnet:</strong> <a href="{lnk('systeme-io-vs-highlevel')}">Systeme.io Free ($0 up to 2,000 contacts)</a> covers a basic funnel and email sequence without A2P registration or wallet top-ups. ({crm.render_action_link(si_action, 'inline-ref')})</li>
<li><strong>Small 2–3 person team on a zero-dollar budget:</strong> <a href="{lnk('review-hubspot')}">HubSpot Free (2 users)</a> or <a href="{lnk('review-zoho-crm')}">Zoho CRM Free (3 users)</a> avoid recurring software bills entirely until paid automation is actually justified.</li>
</ul>

<h2>HighLevel 14-day trial evaluation checklist</h2>
<p>Run these six verification checks inside a trial before migrating real client contacts or phone numbers:</p>
<ol>
<li><strong>Count real sub-accounts needed:</strong> Verify whether every business entity or client requires an isolated sub-account (Starter caps strictly at 3).</li>
<li><strong>Submit A2P 10DLC documentation early:</strong> Confirm EIN/business details in Trust Center on Day 1 so carrier vetting does not stall live SMS testing.</li>
<li><strong>Test two-way SMS reply-stop logic:</strong> Send a test sequence to your own phone, reply before step 2 fires, and confirm the workflow pauses as expected.</li>
<li><strong>Measure real wallet burn on 50 test messages:</strong> Check <em>Billing &amp; Usage</em> after sending realistic multi-sentence texts and 5 minutes of test calls to confirm segment counts.</li>
<li><strong>Verify email authentication &amp; LC Email deliverability:</strong> Configure SPF/DKIM on a test subdomain and confirm inbox placement before importing lists.</li>
<li><strong>Test CSV export reversibility:</strong> Export one test contact with notes, tags, and opportunity stages to confirm what leaves cleanly if you ever switch away.</li>
</ol>

{trial_cta}
{_hl_sources_html()}
<p><a href="{lnk('a2p-10dlc-guide')}">What is A2P 10DLC? Registration fees &amp; timeline</a> · <a href="{lnk('crm-pricing')}">Compare 2- and 3-rep CRM pricing</a> · <a href="{lnk('crm-for-service-businesses')}">CRM for local service businesses</a> · <a href="{lnk('dashthis-vs-agencyanalytics')}">Model client reporting costs (DashThis vs AgencyAnalytics)</a></p>
</article>"""
    return title, desc, body


def build_a2p_guide_content(
    *,
    offers: dict | None,
    production: bool,
    disclosure: str,
    single: bool = False,
) -> tuple[str, str, str]:
    """Build the Interceptor + Stage 2/5 guide produced from SL-OPP-001."""
    slug = "a2p-10dlc-guide"
    title = "What is A2P 10DLC? HighLevel SMS registration fees, timelines, and when you can skip it"
    desc = "Understand A2P 10DLC business texting rules, TCR setup and recurring monthly fees inside HighLevel, approval timelines, and email-first alternatives that avoid carrier vetting."

    def lnk(target: str) -> str:
        return ("#" + target) if single else (target + ".html")

    hl_action = resolve_action(
        offers,
        "highlevel",
        fallback_url="https://www.gohighlevel.com/pricing",
        fallback_label="Visit HighLevel pricing",
        page_id=slug,
        cta_id="a2p-hl-cta",
        production=production,
    )
    pd_action = resolve_action(
        offers,
        "pipedrive",
        fallback_url="https://www.pipedrive.com/en/pricing",
        fallback_label="Visit Pipedrive pricing",
        page_id=slug,
        cta_id="a2p-alt-pipedrive",
        production=production,
    )

    hl_calc_href = "#hl-calc" if single else "highlevel-real-cost.html#hl-calc"
    actions = crm.action_panel(
        hl_action,
        f'<a class="cta ghost" href="{hl_calc_href}">Model A2P in HighLevel cost calculator</a>'
        f'<a class="cta ghost" href="{lnk("crm-for-service-businesses")}">CRM for local service firms</a>',
    )

    body = f"""<article class="crm-page" id="{slug}">
<div class="eyebrow">SMS compliance / A2P 10DLC guide</div>
<h1>{e(title)}</h1>
<p class="lead"><strong>A2P 10DLC</strong> stands for Application-to-Person 10-Digit Long Code—the US mobile carrier system requiring businesses to register their brand identity and texting campaigns before sending automated CRM text messages over standard local numbers.</p>
{disclosure}
<p class="mini">Research-based compliance &amp; pricing summary (checked 2026-12-16). Carrier registration fees are direct pass-throughs from The Campaign Registry (TCR) and are subject to third-party carrier updates.</p>

<p class="note"><strong>Short answer:</strong> If a local service firm or agency uses US 10-digit numbers inside HighLevel (LC Phone) for automated appointment reminders or lead follow-up, budget <strong>~$22.50–$64.00 one-time</strong> in TCR registration/vetting fees plus <strong>~$2.10–$10.50/mo</strong> per distinct brand/campaign on top of your base subscription and per-segment SMS rates. If your sales team closes deals by phone and email without automated texting, a traditional pipeline CRM avoids A2P registration altogether.</p>

<h2>Published A2P 10DLC fee structure (LC Phone pass-through rates)</h2>
<div class="table-frame" role="region" tabindex="0" aria-label="A2P 10DLC registration and monthly campaign fees">
<table class="feature-table">
<caption>HighLevel LC Phone US A2P 10DLC TCR registration schedule (checked 2026-12-16)</caption>
<thead><tr><th scope="col">Registration path</th><th scope="col">Who qualifies</th><th scope="col">Estimated setup fees</th><th scope="col">Recurring monthly campaign fee</th></tr></thead>
<tbody>
<tr><th scope="row">Sole Proprietor Brand</th><td>US/CA sole proprietors without an EIN, capped at low daily volume and 1 local number</td><td>~$4.50 brand + ~$15.00 campaign vetting (~$22.50 with standard pass-through buffer)</td><td>~$2.10/mo per campaign</td></tr>
<tr><th scope="row">Low-Volume Standard</th><td>Registered businesses with an EIN/Tax ID sending under 6,000 SMS segments/day</td><td>~$4.50 brand + ~$15.00 campaign vetting (+ ~$44.00 optional secondary vetting)</td><td>~$1.50–$2.00/mo (~$2.00–$10.00/mo depending on mixed/marketing use case)</td></tr>
<tr><th scope="row">Standard Campaign</th><td>Registered businesses with an EIN running multi-purpose marketing, booking &amp; two-way workflows</td><td>~$4.50–$44.00 brand + ~$15.00 vetting (~$64.00 typical vetted setup)</td><td>~$10.00–$10.50/mo per approved campaign</td></tr>
</tbody>
</table></div>

<h2>Why agencies misprice A2P across client sub-accounts</h2>
<ol>
<li><strong>Each separate legal business needs its own Brand &amp; EIN:</strong> An agency on HighLevel Unlimited ($297/mo) managing 10 distinct plumbing or dental clinics cannot legally share one brand campaign across all 10 businesses. Plan roughly <strong>$10/mo × 10 = $100/mo</strong> in carrier campaign fees plus separate setup charges unless billed directly to clients via SaaS Mode or wallet rebilling.</li>
<li><strong>Approval waits delay live texting campaigns:</strong> Submitting mismatched legal entity names, missing privacy/opt-in disclosures on web forms, or broken STOP/HELP keyword language triggers carrier rejections that add days or weeks to client launches. HighLevel says resubmissions have been free since 1 February 2026, but the monthly campaign fee starts when you submit, whatever the outcome. See <a href="{lnk('highlevel-a2p-campaign-rejected')}">what to do when a campaign is rejected</a>.</li>
<li><strong>Per-segment rates still bill separately:</strong> Paying TCR monthly campaign fees only authorizes delivery; every inbound and outbound SMS segment still draws $0.00747 (plus carrier surcharges) from your prepaid Agency Wallet.</li>
</ol>

<h2>Five A2P checklist items before running a CRM trial</h2>
<ul>
<li>Confirm the exact legal business name, entity type (LLC/Corp/Sole Prop), and 9-digit EIN matching IRS CP-575 / tax records.</li>
<li>Publish visible SMS opt-in consent text next to any phone field on lead forms (unchecked consent checkbox recommended; state message frequency and STOP/HELP instructions).</li>
<li>Include a dedicated privacy policy statement noting mobile opt-in data will not be sold or shared with third parties for marketing.</li>
<li>Prepare two real-world sample messages mirroring actual appointment confirmations or conversational replies with your brand name included.</li>
<li>Run your full subscriber and SMS volume inside our <a href="{hl_calc_href}">HighLevel real monthly cost calculator</a> before choosing between Starter ($97) and Unlimited ($297).</li>
</ul>

<h2>When to skip A2P 10DLC entirely</h2>
<p>Do not pay for carrier compliance or SMS wallet top-ups if your prospects respond via email quotes, scheduled calls, or web forms:</p>
<ul>
<li><strong>Pure B2B sales pipeline:</strong> <a href="{lnk('highlevel-vs-pipedrive')}">Pipedrive</a> focuses on stage movement, call logging, and email sync without requiring automated SMS registration ({crm.render_action_link(pd_action, 'inline-ref')}).</li>
<li><strong>Early-stage email funnel &amp; lead magnets:</strong> <a href="{lnk('systeme-io-vs-highlevel')}">Systeme.io Free</a> covers landing pages and email automation with zero telephony carrier fees.</li>
<li><strong>Comparing all four entry CRMs:</strong> Check <a href="{lnk('compare-crm-software')}">the full CRM feature matrix</a> and <a href="{lnk('crm-pricing')}">2- and 3-rep CRM pricing breakdown</a> before committing to a texting workflow.</li>
</ul>

{actions}
{_hl_sources_html()}
<p><a href="{lnk('highlevel-real-cost')}">Open HighLevel real cost calculator</a> · <a href="{lnk('review-highlevel')}">Read full HighLevel review</a> · <a href="{lnk('crm-for-service-businesses')}">CRM for local service businesses</a></p>
</article>"""
    return title, desc, body
