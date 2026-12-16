# Engine Portability & Sideline Coach Authority Site Integration Guide

`engine/intelligence/` is publication-agnostic: all commercial assumptions, audience definitions, offers, monetization models (`affiliate`, `direct_lead`, or `hybrid`), editorial rules, and distribution channels live inside declarative JSON publication profiles rather than engine source code.

---

## 1. How Another Publication Consumes the Engine

Any independent website repository or local project can consume `engine/intelligence/` in four steps without modifying Python engine code:

1. **Create a Publication Profile JSON** (modeled on [sample-leadgen-saas.fixture.json](../../engine/intelligence/profiles/sample-leadgen-saas.fixture.json)):
   - Set `"monetization_model"` to `"direct_lead"`, `"affiliate"`, or `"hybrid"`.
   - Define `identity`, `business_objectives`, `products_and_offers`, `audiences`, `awareness_stages_priority`, `market_sophistication`, `conversion_objectives`, `content_inventory`, `evidence_sources`, `editorial_requirements`, `publishing_restrictions`, and `distribution_channels`.
   - Keep zero secrets, API tokens, or private revenue metrics inside the profile JSON (`validate_profile` rejects common secret token markers).
2. **Create a Seeds JSON** with `opportunities` (Stages 1–5) and `interceptor_seeds` (pre-solution concepts, acronyms, and workflow friction).
3. **Run `cli.py`** passing `--profile`, `--seeds`, and optionally `--site-dist`, `--perf-snapshot`, `--ledger`, and `--state-dir`:
   ```powershell
   python engine/intelligence/cli.py `
     --profile path/to/publication.profile.json `
     --seeds path/to/publication.seeds.json `
     --site-dist path/to/dist `
     --state-dir path/to/intelligence-state
   ```
4. **Consume Outputs:**
   - `state/<publication_id>/state.json` — deduplicated persistent opportunities, Interceptor records, scored priorities, content briefs, SEO/GEO maintenance findings, and distribution queue.
   - `state/<publication_id>/review_queue.md` — single compact human/editorial queue distinguishing automated actions from items requiring founder sign-off.

---

## 2. Demonstrated Direct-Lead Fixture (`sample-leadgen-saas-fixture`)

To prove portability beyond affiliate comparison sites without touching external codebases, this repository includes a clearly marked fixture:

- **Profile:** `engine/intelligence/profiles/sample-leadgen-saas.fixture.json` (`"is_fixture": true`, `"monetization_model": "direct_lead"`)
- **Seeds:** `engine/intelligence/seeds/sample-leadgen-saas-seeds.fixture.json`
- **Coverage:** Direct B2B lead generation (trial signup, benchmark calculator, booked architecture demo) plus Interceptor seeds for `vibe coding`, `AI agent harness`, and `MCP server`.
- **Verification:** Exercised end-to-end by `engine/test_intelligence.py` (`test_portability_direct_lead_fixture_runs_without_code_changes`) and confirmed in `engine/intelligence/state/sample-leadgen-saas-fixture/review_queue.md`.

---

## 3. Integrating the Future Sideline Coach Mega Authority Site

> **Boundary Reminder:** Do not modify Sideline Coach's application code or external repository from this workspace. Integrate strictly by configuration when that website workspace is ready.

When the Sideline Coach authority website is built in its own repository or folder, follow this exact pattern:

1. **Author `sideline-coach.profile.json` in that site's config directory:**
   - `"monetization_model": "hybrid"` or `"direct_lead"` (covering core Sideline Coach workflows, multi-agent play orchestration, plus any approved companion guides).
   - `"products_and_offers"`: Define first-party trial, interactive workflow demo, and documentation CTA targets instead of third-party affiliate links.
   - `"audiences"`: Solo builders, engineering team leads, multi-model AI practitioners, and operations founders.
   - `"interceptor_seeds"`: Pre-product concepts such as *What is an AI agent harness?*, *What is an MCP server?*, *Multi-model handoff drift*, and *Deterministic vs reasoning routing*.
2. **Consume `engine/intelligence/` cleanly:**
   - Either add this repository as a clean read-only submodule/package or copy `engine/intelligence/` into the authority site's tooling directory.
   - Point `--site-dist` at that site's generated HTML build directory so `maintenance.py` audits titles, semantic headings, internal links, direct answers, and stale dates automatically.
   - Point `--perf-snapshot` at that site's Search Console / lead-funnel export (handling `zero_traffic_launch` cleanly before launch).
3. **Preserve Trust & Evidence Separation:**
   - Attach primary documentation/benchmark links to every technical claim.
   - Never fabricate traffic, search volume, or unverified benchmark numbers in public briefs.
