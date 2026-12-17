# Publishing standard (V2)

A reusable standard for deciding whether a page should exist, what it must contain, and when it may be published. It applies to any publication profile in `engine/intelligence/profiles/`. It tests evidence and usefulness. It never tests word count.

Practices cited here are classed A (established), B (promising), C (experimental) or D (rejected) in [`research-evidence-register.md`](research-evidence-register.md). Only class A items are mandatory.

## 1. Before writing: earn the page

An opportunity record may move to `ready_to_build` only when it carries these fields (checked by `standards.assess_opportunity_readiness`):

| Field | What it must say |
|---|---|
| `competitive_answers` (at least two) | For each competing answer: source, date observed, what it answers well, what it overlooks. Add `examined_via` (`page_read`, `search_result_summary` or `oembed_only`) so thin examination is visible. |
| `original_contribution` | What this page adds that the vendor page and the top results do not: a decision table, a recomputed example, a reconciliation of conflicting figures, or a documented gap. |
| `defensible_reason_to_exist` | One sentence a reader would accept. If you cannot write it, do not build the page. |
| `evidence_items` | At least one observed primary source with a date. Search-result listings are context, not proof of a vendor fact. |
| `long_tail_queries` | The questions a buyer asks next. Do not record search volume, difficulty or traffic. The engine rejects those keys, including nested ones. |

Records still at `discovered` or `researched` receive advice, not blocks. Older seeds therefore never fail.

If a source cannot be read, the record is held (`hold_pending_verification`). Publishing a guess is fabrication.

## 2. Adapt the page to its purpose

`standards.PAGE_STANDARDS` lists what each format must show. The short form:

| Purpose | Must show |
|---|---|
| Pricing guide | Answer-first summary, source-dated figures, a worked example with visible arithmetic, what the vendor page does not say, who should not buy. |
| Troubleshooting | Symptom-to-cause triage, what can be retried versus needs a new attempt or an appeal, documented gaps, when to stop and contact the vendor. |
| Implementation guide | Ordered checklist, prerequisites, cost and time, a non-buying alternative. |
| Commercial comparison | Criteria before verdicts, who each option is for, who should skip both, plan limits. |
| Review | Fit and misfit, plan limits, one practical trial test. Documentation review is labelled as such. |
| Calculator | Static worked examples that read without JavaScript, assumptions, sources. Page constants equal calculator constants (tested). |

Match depth to buyer awareness. Stage 1–2 pages define the problem and its cost. Stage 3 pages compare ways to solve it. Stage 4–5 pages price, verify and de-risk a specific product. A Stage 4–5 page without a next action is incomplete. A Stage 1–2 page that pushes a product is mismatched.

## 3. Page anatomy

1. A direct answer in the first screen, in plain HTML.
2. A table of rules or figures, each tied to a source and its modified date.
3. A worked example whose arithmetic is recomputed in code from the rates shown.
4. A short "what the source does not say" section. Gaps are content, not shame.
5. Next-question headings that match how buyers phrase follow-ups.
6. Who should not do this.
7. Video, only if it passes section 5.
8. "How this page was made": what was source-checked, what was calculated, what was not hands-on tested, which competing answers were read.
9. One commercial next action, after the disclosure, with the non-buying alternative visible.

## 4. Search, answer-engine and agent practice

Required (class A): crawlable static HTML, one H1 and clear headings, visible and structured dates that agree, disclosure before affiliate links with `rel="sponsored"`, semantic buttons and labelled controls, primary-source links.

Adopt cheaply and measure (class B): answer-first blocks, exact figures with named sources, adjacent-question coverage, IndexNow for real changes, Bing Webmaster Tools AI Performance export.

Do not build (class C or D): WebMCP, extra schema for citation lift, `llms.txt`, topical-authority theatre, GEO scores, keyword-permutation pages, date re-stamping.

Nothing here promises a ranking or a citation. The measured outcome is a record in the experiments log, not a claim.

## 5. Video enrichment

Video is optional and must help a reader. Candidates are recorded in the opportunity's `video_plan` and scored by `video.evaluate_video_candidate` on seven criteria, each 0–2: relevance, freshness (date, and contextual freshness against a `relevant_change_date`), product-version match, creator credibility, sponsorship, educational value, embeddability.

Decisions:

- **embed**: all checks pass, upload date verified, sponsorship none found or disclosed, embeddable, score at least 10 of 14.
- **embed_with_caveat**: vendor-produced, relevant, embeddable, date unverified. It is labelled vendor-produced and the date caveat is shown.
- **link_only**: relevant but something is unverified. The page lists it with the reason it was not embedded.
- **reject**: embedding disabled, outdated product version, suspected undisclosed sponsorship, or a policy flag.

An unknown never counts as a pass. A video published before the product or rule last changed scores 0 for contextual freshness however recent it looks.

Rendering (`video.render_video_card`): official YouTube embed only, click to load, no iframe in the page until the reader asks, a plain watch link that works without JavaScript, channel, category, date and sponsorship note beside it, and a statement that we did not make or test it. Never download, re-host or transcribe third-party video. Never present a third-party demo as our own hands-on test.

Verification limit observed on 2026-12-16: YouTube's oEmbed endpoint confirms title, channel and embeddability. Automated page fetches did not return upload date, view count or description. A human check of those fields is what upgrades `link_only` to `embed`.

## 6. Quality gates

`quality_gates.run_quality_gates` runs over built HTML and separates two lists.

**Blocking defects** (a reader is harmed, a platform policy is breached or a project rule is broken): mixed preview and indexable pages, preview with a sitemap or open robots, commercial link without `rel="sponsored"`, commercial link before disclosure, iframe not from an official YouTube embed, video card without attribution or without a no-JavaScript link, future or mismatched dates, guarantee or earnings language, prices with no source link, broken links or anchors, duplicate titles, missing `lang`, images without alt, unnamed buttons, pages with almost no readable text without JavaScript.

**Advisories** (editorial, never fail a build): thin or unstructured pages, superlatives without a stated basis, near-identical titles, prices without a visible checked date, eager iframes, unlabelled form controls, stale pricing claims.

Length is never tested. Add a gate only when it is tied to harm. The gates found no blocking defect on the 25 built Stack Ledger pages and flagged 11 advisories. They did not find the outdated A2P fee sentence, which a live source read did. Gates check form and policy. Fact checking still needs primary sources.

## 7. Publishing frequency and freshness

- Publish when a page passes section 1. There is no quota. One page that earns its place beats four that restate the vendor.
- Update a page when a fact changes, a vendor changelog or price page shows a change, or a source check fails. Check volatile prices every 90 days (the maintenance audit lists the stale ones). Structural guidance can wait longer.
- Move the visible and structured date only when the substance changed. A check that finds nothing new is recorded in the profile's `claims_checked_date`, not by re-stamping the page.
- Never publish month-labelled copies of the same page. One page per intent, updated in place.
- Prefer event-driven work (a vendor price change, a rule change, a reader question) over calendar-driven rewrites.
- Do not delete new low-traffic pages automatically. Review indexing and distribution at 180 to 270 days.

## 8. Monetisation modes

- **Affiliate** (Stack Ledger): editorial verdicts never depend on commission. Disclosure comes before the link. Programme rules for disclosure and claims are copied into the profile's restrictions. Restricted offers are held, not linked.
- **Direct lead generation** (an authority site for a product such as Sideline Coach): the commercial action is the product's own trial or contact route. The same standard applies. Replace "vendor facts" with "our product's documented behaviour" and label hands-on claims only when a recorded test exists. Never present marketing claims as independent evidence.

Switching modes means swapping the profile (`monetization_model`, offers, restrictions). The gates, scoring and standard are unchanged. See [`portability-and-sideline-integration.md`](portability-and-sideline-integration.md).

## 9. What is proven, experimental and unproven here

| Capability | Status |
|---|---|
| Register validation, readiness checks, video scoring, quality gates, idempotent merge of seed batches | Proven by 44 unit and integration tests in `engine/test_publishing_v2.py`. |
| Live research cycle producing 12 new opportunities and two pages | Demonstrated once, on 2026-12-16, for one publication. |
| Click-to-load video card in a real browser | Not tested in a browser. The markup and script exist and are unit-tested only for structure. |
| Whether answer-first blocks, video blocks or fan-out coverage change impressions, clicks or citations | Unproven. See `experiments-log.md`. |
| Fully unattended research | Not built and not allowed for consumer AI subscriptions. Research remains an attended Play. |
