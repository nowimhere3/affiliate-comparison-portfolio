"""Regression checks for the generated buying guides. Run after build.py."""
import json, re
from pathlib import Path
from catalog import catalogue

data=json.loads(Path("providers.json").read_text(encoding="utf-8"))
fields, providers, categories=catalogue(data)
dist=Path("dist")
stems=[p.stem for p in dist.glob("*.html")]
required={"index","best-private-jet-charter","compare-charter-quotes","calgary-vancouver-charter",
          "empty-leg-vs-charter","compare-charter-providers","jet-cards-and-memberships","charter-aircraft-guide",
          "about","method","disclosure","privacy","contact","embed-worksheet"}
assert required | {f'review-{p["slug"]}' for p in providers} <= set(stems)
assert not (dist/"Cabin_Brief.html").exists()
homepage=(dist/"index.html").read_text(encoding="utf-8")
standalone=Path("Cabin_Brief.html").read_text(encoding="utf-8")
assert homepage.index('id="picks"') < homepage.index('id="options"') < homepage.index('id="compare"')
assert homepage.count('data-provider=')==len(providers)
assert homepage.count('data-field=')==len(fields)*len(providers)
assert all(f'id="page-review-{p["slug"]}"' in standalone for p in providers)
assert all(f'id="trust-{s}"' in standalone for s in ("about","method","disclosure","privacy","contact"))
for page in dist.glob("*.html"):
    html=page.read_text(encoding="utf-8")
    assert 'content="noindex,nofollow"' in html, f'{page} preview is indexable'
    assert 'rel="canonical"' not in html, f'{page} unexpected canonical'
    assert '<meta name="referrer" content="strict-origin-when-cross-origin">' in html, f'{page} unexpected referrer policy'
    assert 'href="/go/' not in html, f'{page} unexpected /go/ link in preview'
    assert not re.search(r'<a\b[^>]*\brel="[^"]*sponsored', html), f'{page} unexpected sponsored link in preview'
assert (dist/"robots.txt").read_text(encoding="utf-8")=="User-agent: *\nDisallow: /\n"
assert not (dist/"sitemap.xml").exists()
assert all('?"' not in url for p in providers for _,url in p["sources"])
print(f'{len(providers)} providers × {len(fields)} source-backed fields; {len(stems)} non-indexable pages; standalone reviews present.')
