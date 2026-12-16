"""Regression checks for the generated buying guides. Run after build.py."""
import json
from pathlib import Path
from catalog import catalogue

data=json.loads(Path("providers.json").read_text())
fields, providers, categories=catalogue(data)
dist=Path("dist")
stems=[p.stem for p in dist.glob("*.html")]
required={"index","best-private-jet-charter","compare-charter-quotes","calgary-vancouver-charter",
          "empty-leg-vs-charter","compare-charter-providers","jet-cards-and-memberships","charter-aircraft-guide"}
assert required | {f'review-{p["slug"]}' for p in providers} <= set(stems)
homepage=(dist/"index.html").read_text()
standalone=Path("Cabin_Brief.html").read_text()
assert homepage.index('id="picks"') < homepage.index('id="options"') < homepage.index('id="compare"')
assert homepage.count('data-provider=')==len(providers)
assert homepage.count('data-field=')==len(fields)*len(providers)
assert all(f'id="page-review-{p["slug"]}"' in standalone for p in providers)
for page in dist.glob("*.html"):
    assert 'content="noindex,nofollow"' in page.read_text(), f'{page} preview is indexable'
    assert 'rel="canonical"' not in page.read_text(), f'{page} unexpected canonical'
assert (dist/"robots.txt").read_text()=="User-agent: *\nDisallow: /\n"
assert not (dist/"sitemap.xml").exists()
assert all('?"' not in url for p in providers for _,url in p["sources"])
print(f'{len(providers)} providers × {len(fields)} source-backed fields; {len(stems)} non-indexable pages; standalone reviews present.')
