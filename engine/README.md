# Shared Search Intelligence Engine

Implemented: shared static HTML preflight (`check_html.py`), Trust page generator (`trust.py`), private affiliate offer registry and allowlist validator (`offers.py`), portable `/go/` redirect resolver and Cloudflare Pages / cPanel PHP / Nginx exporters (`go_redirect.py`), fixture tests (`test_monetization.py`), and templates (`templates/offers.example.json`, `templates/revenue_ledger.csv`).

Not implemented: live external affiliate links, automated publishing, analytics dashboards, or scheduled price scrapers.

Private setup: copy `engine/templates/offers.example.json` to `.private/offers.json` (gitignored) and `engine/templates/revenue_ledger.csv` to `.private/revenue_ledger.csv` before activating approved offers in an authorized production build. Keep private agreements, approval credentials, referral tokens, and personally identifiable information outside version control. Site releases require owner approval and should use the relevant host under its terms.
