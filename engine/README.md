# Shared Search Intelligence Engine

Implemented:
- Shared static HTML preflight (`check_html.py`), Trust page generator (`trust.py`) with shared Search/AI `robots.txt` guard (`render_robots_txt`), private affiliate offer registry and allowlist validator (`offers.py`), portable `/go/` redirect resolver and Cloudflare Workers / Pages / cPanel PHP / Nginx exporters (`go_redirect.py`), release packager (`release.py`), and monetization fixture tests (`test_monetization.py`).
- Reusable Distribution Intelligence Engine (`intelligence/`): profile validator (`profiles.py`), deduplicating Buying Intent + Interceptor discovery and 9-factor prioritization (`discovery.py`), SEO/GEO/site maintenance auditor (`maintenance.py`), zero-traffic feedback & isolated ledger reader (`feedback.py`), live-JS calculator numerical verifier & distribution queue builder (`distribution.py`), checkpointed interrupt/resume pipeline (`pipeline.py`), CLI (`cli.py`), persistent non-secret state (`intelligence/state/`), and tests (`test_intelligence.py`).

Not implemented: live external affiliate links, automated publishing, external outreach execution, analytics dashboards, or scheduled price scrapers.

Private setup: copy `engine/templates/offers.example.json` to `.private/offers.json` (gitignored) and `engine/templates/revenue_ledger.csv` to `.private/revenue_ledger.csv` before activating approved offers in an authorized production build. Keep private agreements, approval credentials, referral tokens, and personally identifiable information outside version control. Site releases require owner approval and should use the relevant host under its terms.
