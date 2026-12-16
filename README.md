# Affiliate Comparison Portfolio

Two independent comparison sites and a common place for publishing tooling. These are research previews, not live affiliate funnels. No active tracking links, bookings, lead collection or payments.

| Location | Purpose |
| --- | --- |
| `sites/stack-ledger/` | Software buying guides and reporting-cost calculator |
| `sites/cabin-brief/` | Private charter buying guides and quote worksheet |
| `engine/` | Shared HTML preflight today; proposed catalog and approval flow |
| [Hosting reference](docs/hosting-reference.md) | Paid hosting shortlist, renewal math, and launch boundaries |

## Build and check

From the repository root, with Python 3 and Node.js:

```sh
(cd sites/stack-ledger && python3 build.py && python3 check.py && node test.cjs)
(cd sites/cabin-brief && python3 build.py && node test.cjs)
python3 engine/check_html.py sites/stack-ledger/dist
python3 engine/check_html.py sites/cabin-brief/dist
```

Each site's `dist/index.html` opens locally. The default build is non-indexable. The generators accept a deployment origin argument for a future approved release; do not use it for staging. GitHub Pages isn't configured by this baseline.

Branch from `main`, keep one change per branch, and open a PR with the preview and checks. This repo is public: keep affiliate account details, tracking tokens, private research, raw notes and customer data outside it.
