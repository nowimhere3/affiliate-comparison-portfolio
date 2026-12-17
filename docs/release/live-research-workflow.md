# Live Distribution Intelligence Research Cycle Runbook

Use this workflow when running the **next genuine live research cycle** on `stack-ledger` or `cabin-brief` (after deployment or before writing new pages). Do not mistake initial pre-populated seed records for live measured traffic or search demand.

---

## 1. Live Research vs. Seeded Baseline Records

| Category | Seeded Baseline (`seeds/*.json`) | Genuine Live Cycle (`observed` Evidence) |
| :--- | :--- | :--- |
| **Opportunity origin** | Curated pre-launch hypotheses & initial primary doc audits | Real user questions from vendor changelogs, live SERP / AI answer audits, public forums, YouTube Q&A, GSC, Bing Webmaster, and `/go/` logs |
| **`evidence_status`** | Mixed (`hypothesis` or doc-verified `observed`) | Backed by timestamped primary URLs (`is_observed: true`), live search exports, or measured click/revenue events |
| **Performance metrics** | Explicit `zero_traffic_launch` (`unavailable`) | Actual exported snapshots (`--perf-snapshot`) and private `.private/revenue_ledger.csv` (`--ledger`) |

---

## 2. Step-by-Step Live Research Cycle

### Step A — Export Available Live Telemetry (When Traffic Exists; Optional at Zero Traffic)
Export JSON/CSV from external sources into `.private/` (gitignored):
- `.private/perf_stack_ledger.json`: GSC `searchAnalytics` (keeping `scope=generativeAi` separate without synthetic queries), Bing Webmaster & AI Performance exports, observable AI referrers, and anonymized `/go/` click counts.
- `.private/revenue_ledger.csv`: Updated from `.private/offers` network reports using `engine/templates/revenue_ledger.csv` (`is_estimated=true` separated cleanly from `collected_commission`).

### Step B — Run Live Discovery Scopes (Scout + Interceptor)
1. Prompt your research session (**Buying Intent Scout** + **Interceptor Scout** per [agent-workflows.md](../intelligence/agent-workflows.md)) to inspect live vendor pricing/help-center updates, public community threads, and YouTube comments **without** violating consumer subscription automation rules or fabricating volume/KD metrics.
2. Append newly discovered candidate objects cleanly to `engine/intelligence/seeds/<site>-seeds.json` (or a new timestamped batch JSON passed via `--seeds`), marking primary-source citations with `"is_observed": true` and unverified ideas `"is_observed": false`.

### Step C — Execute the Deterministic Pipeline Locally
Build current site HTML first, then run `engine/intelligence/cli.py` (with `--resume` supported cleanly if interrupted):

```powershell
# 1. Build current preview/production output for static HTML & link auditing
cd sites/stack-ledger
python build.py
cd ../..

# 2. Run deterministic deduplication, scoring, SEO/GEO maintenance & math verification
python engine/intelligence/cli.py `
  --profile engine/intelligence/profiles/stack-ledger.json `
  --seeds engine/intelligence/seeds/stack-ledger-seeds.json `
  --site-dist sites/stack-ledger/dist `
  --perf-snapshot .private/perf_stack_ledger.json `
  --ledger .private/revenue_ledger.csv
```
*(Omit `--perf-snapshot` and `--ledger` before traffic exists; `feedback.py` records `pre_launch_or_zero_traffic` safely without inventing figures.)*

---

## 3. How a Discovered Opportunity Becomes a Live Published Asset

1. **Triage (`review_queue.md`):** Open `engine/intelligence/state/<site>/review_queue.md`. Confirm top-scored opportunities are not `hold_pending_verification` (e.g., `AgencyAnalytics` remains held until written brand policy clarification).
2. **Evidence & Fact Verification (`Content Researcher`):** Confirm primary URLs, dates, pricing, and "when NOT to buy" trade-offs cleanly in `state/<site>/briefs.json`. If calculator numbers appear, verify against live JS via `verify_calculator_claim(...)`.
3. **Static HTML Authoring (`Publishing Agent`):** Add/update the resource inside `sites/<site>/`, connect contextual L2 `resolve_action(...)` links and natural internal links from peer pages, add the slug to `<site>/build.py` `sitemap_slugs`, and update `<site>/check.py` + `profiles/<site>.json` `content_inventory`.
4. **Verification Gate:** Run `python engine/test_monetization.py -v`, `python engine/test_intelligence.py -v`, site `check*.py`, `node test.cjs`, and `python engine/check_html.py`.
5. **Review & Automated Publish (`Founder Approval`):** Open a PR on a clean branch; verify CI green on `ubuntu-latest` and `windows-latest`. Once merged to `main`, Cloudflare Workers Builds automatically rebuilds and publishes via `engine/release.py`.

---

## V2 addendum: live evidence rules

- Prefer the vendor's help article or changelog, and record the article's own "modified" date next to your read date.
- When two vendor pages disagree, show both and hold the claim. Do not pick one.
- Treat a secondary report of a price change as a lead until the vendor's page confirms it. Record the lead as `is_observed: false`.
- Automated page fetches may return only navigation text (this happened for YouTube watch pages) or HTTP 403/404. Record the failure in `docs/intelligence/experiments-log.md` and do not fill the gap from memory.
- Examine competing answers by reading them, and record `examined_via` honestly.
- The proof cycle for V2 is the batch `engine/intelligence/seeds/stack-ledger-live-2026-12-16.json`: 12 new records, two built pages and four held questions.
