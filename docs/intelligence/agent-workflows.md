# Distribution Intelligence Engine — Agent Operating Workflows (V1 core, V2 publishing standard)

This document defines the portable operating responsibilities, provider routing, scheduling boundaries, and human-approval controls for `engine/intelligence/`.

These are **operating responsibilities**, not separate always-on services or custom databases. They can be executed locally by a single CLI invocation, by an editorial session, or via an approved recurring Play.

---

## 1. The Eight Operating Responsibilities

| Role | Primary Responsibility | Primary Outputs | Execution Tier |
| :--- | :--- | :--- | :--- |
| **Buying Intent Scout** | Discovers long-tail search queries, conversational AI prompts, comparisons, pricing/renewal questions, migration triggers, objections, and frustrations from primary docs and permitted public discussions. | Candidate opportunities in `seeds/*` -> merged into `state.json` | Research AI (`flash` / `sonnet` / `Codex`) |
| **Interceptor Scout** | Finds early-stage acronyms, concepts, and workflow blockers people encounter *before* realizing which tool or provider they need (Breakthrough Advertising Stages 1–2). | `interceptor_seeds` converted to Stage 1–2 records (`build_interceptor_seed_record`) | Research AI (`flash` / `sonnet` / `Grok Free` for real-time vendor chatter) |
| **SEO/GEO Specialist** | Runs technical crawlability, metadata, single-`h1`, direct-answer framing, canonical/sitemap, schema, citation, and mobile checks (`audit_seo_geo_practices` + `check_html.py`). Distinguishes proven practices from experiments. | SEO/GEO checklist findings in `maintenance_audit` | Deterministic Python first; AI only for qualitative answer gaps |
| **Content Researcher** | Verifies primary documentation, pricing schedules, API/compliance rules, and numerical calculator claims (`verify_calculator_claim`). Separates observed facts (`observed`) from hypotheses (`hypothesis`). | Verified `content_briefs` + claim source citations + `verification_date` | Research AI with web/primary-doc verification |
| **Publishing Agent** | Reuses site builders (`sites/*/build.py`), shared templates, and L2 `offers.py` compliance guards to produce crawlable HTML + non-indexed standalone previews. | Generated HTML pages, updated inventory, verified `dist/` build | Deterministic Python + Node tests (`build.py`, `check.py`, `test.cjs`) |
| **Content Maintenance Agent** | Audits existing pages (`run_maintenance_audit`) for missing questions, weak answers, stale `verification_date` claims, broken links, internal-link gaps, duplicate intent, and missing CTAs. Never auto-prunes new pages from early zero/low traffic. | Prioritized update / internal-link / refresh actions | Deterministic audit + targeted AI refresh |
| **Distribution Scout** | Generates queue-ready YouTube briefs, verified calculator scripts, shareable URL presets, embeddable snippets, vendor fact-check targets, newsletter placements, and legitimate link prospects. | Prioritized `distribution_queue` (zero outreach sent automatically) | Deterministic calculator math + AI editorial framing |
| **Conversion Analyst** | Ingests exported GSC, Bing, observable AI referral logs, `/go/` click summaries, and private `.private/revenue_ledger.csv` metrics while keeping `is_estimated=true` allocations isolated from collected revenue. | `performance_snapshot` (`zero_traffic_launch` safe) | Deterministic Python (`feedback.py`) |

---

## 2. Supported AI Providers & Cost-Efficient Routing

Routine deterministic operations **never require reasoning models**:

1. **Deterministic Python & Node scripts (Free, zero tokens):**
   - `python engine/intelligence/cli.py ...` (deduplication, scoring, brief scaffolding, SEO/maintenance audits, HTML checks, calculator math reconciliation, distribution queue generation, review queue compilation, SHA256 checkpointing).
   - `python sites/<site>/build.py`, `check.py`, `check_catalogue.py`, `node test.cjs`, `python engine/check_html.py`.
2. **AntiGravity (`Gemini 4` / `Flash` / `Carbon` / `Hydrogen`)**:
   - Local codebase integration, HTML/JS calculator implementation, site builds, verification, and cross-file engineering.
3. **Claude (`Sonnet` / `Opus`)**:
   - Deep structured synthesis, comparative editorial drafting, Breakthrough Advertising messaging analysis, and nuanced methodology updates.
4. **Codex**:
   - Focused PR reviews, test expansion, refactoring, and repository automation.
5. **Dot / Local Utilities**:
   - Lightweight triage, formatting, changelog summaries, and local file checks.
6. **Grok Free (interactive, manual only when helpful)**:
   - Ad-hoc public X / real-time vendor announcement checks (pricing changes, feature launches, outage/policy chatter) pasted manually into research notes with primary URLs verified afterward.

### Consumer Subscription Compliance Rule

- **Never automate unattended logins, headless browser scraping, or token extraction against consumer AI subscriptions** (Claude.ai, ChatGPT web, Gemini web, Grok consumer web, etc.) where prohibited by terms of service.
- Use authorized interactive sessions, manual Sideline Plays, or explicitly authorized API/automation channels only.

---

## 3. SEO, GEO, AEO & Agentic Search Guardrails

The single source of truth is `engine/intelligence/evidence_register.json`, rendered in `docs/intelligence/research-evidence-register.md`. `maintenance.audit_seo_geo_practices` reads it, so the lists below cannot drift from the evidence.

- **Class A, established (mandatory):** static crawlable HTML, one H1 and clear headings, consistent visible and structured dates that move only on substantive change, disclosure before affiliate links with `rel="sponsored"`, semantic and labelled controls, primary-source citations with dates, an explanation of how the page was made, official YouTube embeds left unmodified.
- **Class B, promising (adopt cheaply, measure):** answer-first blocks, exact figures with named sources, adjacent-question coverage, scheduled re-verification of volatile facts, IndexNow, the Bing AI Performance export, click-to-load video.
- **Class C, experimental (label, do not claim):** WebMCP, structured data for citation lift, topical authority as a ranking lever, video as a citation lever, the Search Console `generativeAi` API scope.
- **Class D, rejected:** `llms.txt` as a lever, date re-stamping and month-labelled copies, keyword-permutation pages, word-count or quota rules, invented GEO scores or volumes, downloading or re-hosting third-party video.

Preview `noindex,nofollow` safeguards stay on for every unapproved build, and for utility embeds.

---

## 4. One-Click Manual Play & Approved-Only Scheduling

### Default: Manual One-Click Cycle (Recommended at Zero / Early Traffic)

Run the full deterministic cycle safely anytime with interrupt/resume support:

```powershell
python engine/intelligence/cli.py `
  --profile engine/intelligence/profiles/stack-ledger.json `
  --seeds engine/intelligence/seeds/stack-ledger-seeds.json engine/intelligence/seeds/stack-ledger-live-2026-12-16.json `
  --site-dist sites/stack-ledger/dist
```

If interrupted (Ctrl+C or simulated via `--simulate-interrupt-after <stage>`), resume cleanly from the last SHA256-verified checkpoint:

```powershell
python engine/intelligence/cli.py `
  --profile engine/intelligence/profiles/stack-ledger.json `
  --seeds engine/intelligence/seeds/stack-ledger-seeds.json `
  --site-dist sites/stack-ledger/dist `
  --resume
```

### Supported Recurring Scheduling Pathway (Do NOT Activate Without Approval)

Schedules stay **inactive** by default. Only after founder approval should a recurring cadence be enabled:

1. **Deterministic weekly site/opportunity audit (authorized when ready):**
   - Antigravity `/schedule` or Codex Automations running `engine/intelligence/cli.py` + `engine/check_html.py` against local state, emitting one updated `review_queue.md` file per publication.
2. **Optional bi-weekly Research Play (manual trigger or approved schedule):**
   - Launches a Play for `Buying Intent Scout` + `Content Researcher` only when candidate queue depth drops below 5 actionable briefs or a vendor pricing alert appears.

---

## 5. Task Classification: Founder Independence Matrix

| Classification | Examples in This System | Current Status |
| :--- | :--- | :--- |
| **A. Fully automatable** | Opportunity deduplication, 9-factor explainable scoring, SEO/HTML validation, calculator math verification (`verify_calculator_claim`), internal-link & stale-date audits, state checkpointing, single `review_queue.md` compilation. | **Implemented in Python** (`engine/intelligence/`) |
| **B. AI-assisted within permitted limits** | Discovering long-tail buying questions, drafting source-backed comparison briefs, writing YouTube calculator walkthrough scripts, updating existing pages via PRs. | **Ready via manual Play** |
| **C. Automatable with standing authorization** | Weekly deterministic intelligence + maintenance runs (`cli.py`) updating local `state/<site>/review_queue.md` and opening local draft notes. | **Documented; inactive pending approval** |
| **D. Requires genuine human involvement** | Supplying publisher legal identity & contact info, applying to affiliate networks, completing HighLevel 2nd-customer live check, approving `/go/` activation, reviewing & publishing external outreach/videos, selecting production hosting, merging PRs. | **Flagged explicitly in `review_queue.md`** |
| **E. Eliminated unnecessary chores** | Daily traffic-dashboard checking at zero traffic, manual keyword spreadsheets, arbitrary 90-day page deletion on new domains, manual cross-referencing of calculator video numbers. | **Removed by design** |

---

## 6. V2 Publishing Excellence: Instructions for Any Agent

Read `docs/intelligence/publishing-standard.md` first. Then:

1. **Discover from live evidence.** Read primary vendor pages, changelogs and help articles. Record every fact with its URL, the page's own modified date, and the date you read it. Search-result listings are context. They are not proof of a vendor fact. Never record search volume, difficulty, traffic or conversion rates. The engine rejects those keys.
2. **Examine competing answers before choosing a page.** Fill `competitive_answers` (source, observed date, what it answers well, what it overlooks, how you examined it), `original_contribution` and `defensible_reason_to_exist`. If you cannot, hold the record.
3. **Hold what you cannot verify.** Use `hold_pending_verification` and write the question that would resolve it. A page that guesses is a defect.
4. **Evaluate video separately.** Record candidates in `video_plan` with only what you verified. Leave `published_date` null if you did not read it. Never infer sponsorship from tone.
5. **Merge, do not overwrite.** Run `cli.py --seeds <old> <new> --site-dist <dist>`. The merge is idempotent by fingerprint.
6. **Build through the existing site builder.** Generate figures from the same constants the calculator uses. Add a test that they match.
7. **Run the gates.** Fix blocking defects. Decide advisories as an editor. Do not weaken a gate to pass a build. If a gate is wrong, change the rule and add a test that shows why.
8. **Log experiments.** Add a row to `docs/intelligence/experiments-log.md` when you test something. Record failures and unreadable sources.
9. **Stay inside the limits.** No spending, deployment, merge to main, outreach, account registration or affiliate tracking without explicit authorisation. Distribution queue items are drafts and are never sent.
10. **Report plainly.** Separate source-checked facts, calculated figures, hands-on tests (none unless recorded) and strategy. Say what was not verified.

To refresh the register after editing the JSON:

```powershell
python engine/intelligence/cli.py --profile engine/intelligence/profiles/stack-ledger.json --render-register docs/intelligence/research-evidence-register.md
```
