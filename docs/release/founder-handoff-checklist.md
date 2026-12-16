# Founder Launch Handoff & Dot Browser Delegation Checklist

This checklist isolates **only genuinely required human actions** to take Stack Ledger and Cabin Brief live on zero-cost Cloudflare Workers Static Assets, plus clear instructions delegable to **Dot** through an authorized browser session.

---

## Part 1: Minimal Founder Setup Checklist

### 1. Domains & Cloudflare Account Access
- [ ] Own / verify DNS control for the **Stack Ledger** domain and **Cabin Brief** domain (Cloudflare Registrar / existing registrar pointed to Cloudflare DNS).
- [ ] Ensure GitHub repository `nowimhere3/affiliate-comparison-portfolio` is connected to your Cloudflare account under **Workers & Pages -> Workers Builds**.

### 2. Required Trust Page Legal & Contact Info (Required Before Enabling Search Indexing)
Update `sites/stack-ledger/build.py`, `sites/cabin-brief/build.py`, and shared trust copy before setting `ALLOW_INDEXING=1`:
- [ ] **Publisher / Legal Entity Name** (replacing `[Pending founder configuration]` notices in `About`, `Privacy`, `Contact`).
- [ ] **Verified Editorial Contact Email or Form Endpoint** (for factual corrections & affiliate compliance).
- [ ] **Governing Legal Jurisdiction** for Privacy & Disclosure notices.

### 3. Affiliate Program Access & Pre-Activation Gates
Do **not** enable commercial `/go/` links until each partner's approval and restriction checks pass:
- [ ] **HighLevel (`highlevel`):** Confirm live FirstPromoter referral link (`?fp_ref=...`, `link_mode: "direct"` only) and schedule HighLevel's mandatory live video/email engagement check immediately after your **2nd referred customer**.
- [ ] **Stack Ledger Redirect Candidates:** Apply (after live domain + Trust pages deploy) and paste approved URLs into private `.private/offers.json` / Cloudflare `OFFERS_JSON` & `GO_ROUTES_JSON` for: `pipedrive` (PartnerStack), `hubspot` (Impact), `systeme-io` (no `www.`), `zoho-crm`, `dashthis`, `kinsta`, `search-atlas`.
- [ ] **AgencyAnalytics Hold:** Keep `agencyanalytics` (`approval_status: "on_hold"`, `active: false`) inactive until written permission clarifies branded-content restrictions.
- [ ] **Cabin Brief Candidates & Aviation Compliance:** Confirm `privjet` (`partner_code` / `?ref=`) and `jettly` (FlexOffers) approvals. Keep PrivJet's JS empty-leg widget disabled until Canadian Transportation Agency (CTA) all-inclusive air-price advertising rules are cleared.

### 4. Merge & Launch Sequence
- [ ] Review & merge PRs cleanly in order: `#6` -> `#7` -> `#8` -> `#9` -> `#10`.
- [ ] Confirm both Workers deploy cleanly with `ALLOW_INDEXING=0` first (verify live domain layouts, calculators, `/go/` fallback redirects, and zero console errors on `*.workers.dev` or custom domains).
- [ ] Commit final Trust page identity info, add approved `OFFERS_JSON` / `GO_ROUTES_JSON` secrets in Cloudflare Dashboard, flip `ALLOW_INDEXING=1` for both Workers, trigger redeploy, and verify `/sitemap.xml` & `/robots.txt` live.
- [ ] Submit sitemaps in Google Search Console & Bing Webmaster Tools.

---

## Part 2: Instructions Suitable for Delegation to Dot (Authorized Browser Session)

> **Scope Guardrail for Dot:** Use only already-signed-in founder browser sessions (Cloudflare Dashboard, GitHub PR UI, Domain Registrar, Google Search Console, Bing Webmaster Tools). Never register new accounts on founder's behalf, never spend money, never bypass 2FA/CAPTCHA gates (pause and ask founder directly), and never paste private secrets into public GitHub files or issue comments.

### Task Group 1 — Merge Verified PR Stack on GitHub
1. Open `https://github.com/nowimhere3/affiliate-comparison-portfolio/pulls`.
2. Confirm CI checks (`verify (ubuntu-latest)` and `verify (windows-latest)`) are green across `#6`, `#7`, `#8`, `#9`, and `#10`.
3. Only after Founder confirms readiness to merge: merge sequentially in exact order `#6 -> #7 -> #8 -> #9 -> #10` (do NOT close archival upstream PRs `#1–#5` unless Founder asks).

### Task Group 2 — Provision Zero-Cost Cloudflare Workers Builds (Two Projects)
1. In Cloudflare Dashboard -> **Workers & Pages -> Create -> Import a repository** (`nowimhere3/affiliate-comparison-portfolio`).
2. **Project 1 (`stack-ledger`):**
   - Root directory: `deploy/stack-ledger`
   - Build command: `python ../../engine/release.py --site stack-ledger`
   - Deploy command: `npx wrangler deploy`
   - Build environment variables: `SITE_ORIGIN=https://<stack-ledger-domain>`, `ALLOW_INDEXING=0`
3. **Project 2 (`cabin-brief`):**
   - Root directory: `deploy/cabin-brief`
   - Build command: `python ../../engine/release.py --site cabin-brief`
   - Deploy command: `npx wrangler deploy`
   - Build environment variables: `SITE_ORIGIN=https://<cabin-brief-domain>`, `ALLOW_INDEXING=0`
4. Attach custom domains to each Worker (**Settings -> Domains & Routes -> Add Custom Domain**) and verify HTTPS certificates issue cleanly.

### Task Group 3 — Post-Launch Indexing & Search Console Setup (After Founder Authorization Only)
1. Confirm Trust page identity details have been merged to `main`.
2. Paste Founder-provided `OFFERS_JSON` (Build Secret) and `GO_ROUTES_JSON` (Worker Runtime Secret) into each Worker project's Settings.
3. Change `ALLOW_INDEXING` from `0` to `1` on both Workers and trigger **Retry deployment**.
4. Verify live browser checks:
   - `https://<domain>/robots.txt` shows `Allow: /`, `Disallow: /go/`, `Disallow: /` for `GPTBot`, and `Sitemap: https://<domain>/sitemap.xml`.
   - `https://<domain>/embed-calculator.html` (and `embed-highlevel-calculator.html` / `embed-worksheet.html`) retain `<meta name="robots" content="noindex,nofollow">`.
5. In **Google Search Console** and **Bing Webmaster Tools**, add both URL-prefix/domain properties and submit `https://<domain>/sitemap.xml`.
