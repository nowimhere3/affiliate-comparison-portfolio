from pathlib import Path
from html import escape
import json, os, sys
from urllib.parse import urlparse

here=Path(__file__).resolve().parent
repo_root=here.parent.parent
engine_dir=repo_root/"engine"
if str(engine_dir) not in sys.path:
    sys.path.insert(0, str(engine_dir))

from catalog import catalogue, matrix, picks, provider_card, review
from offers import load_offers, resolve_action
from trust import build_trust_pages, render_robots_txt, trust_nav_links

cli_args=[a for a in sys.argv[1:] if a!="--allow-indexing"]
if len(cli_args)>1: raise SystemExit("Usage: build.py [https://origin] [--allow-indexing]")
orig=cli_args[0].rstrip("/") if cli_args else None
if orig:
    p=urlparse(orig)
    assert p.scheme=="https" and p.hostname and not (p.username or p.password or p.query or p.fragment or p.path), "Production requires a clean HTTPS root, no path"
production=bool(orig)
allow_indexing=bool(orig) and (("--allow-indexing" in sys.argv[1:]) or (os.environ.get("ALLOW_INDEXING")=="1"))
offers_path=Path(os.environ["OFFERS_CONFIG"]) if os.environ.get("OFFERS_CONFIG") else (repo_root/".private"/"offers.json")
active_offers=load_offers(offers_path, allow_test_hosts=(os.environ.get("ALLOW_TEST_HOSTS")=="1")) if offers_path.exists() else {}
dist=Path("dist")
dist.mkdir(exist_ok=True)
data=json.loads(Path("content.json").read_text(encoding="utf-8"))
style=Path("style.css").read_text(encoding="utf-8")
provider_data=json.loads(Path("providers.json").read_text(encoding="utf-8"))
_, providers, _=catalogue(provider_data)
scene=Path('landscape.svg').read_text(encoding="utf-8").replace('<svg ', '<svg preserveAspectRatio="xMidYMid slice" ')
script=Path("compare.js").read_text(encoding="utf-8")+"\n"+Path("provider-compare.js").read_text(encoding="utf-8")
guides=data["guides"]
rows=""
for label,desc,a,b in [("Base price","Same currency",12000,12850),("Fee (%)","On base only",5,0),("Other charges","Fixed, incl. tax",500,0),("Possible extras","What if?",0,0)]:
    inputs="".join(f'<input type="text" inputmode="decimal" maxlength="10" value="{amt}" aria-label="{label}, quote {name}" autocomplete="off">' for name,amt in zip("AB",[a,b]))
    rows+=f'<div class="row"><b>{label}<small>{desc}</small></b>{inputs}</div>'
embed_src=f"{orig}/embed-worksheet.html" if orig else "embed-worksheet.html"
embed_snippet=escape(f'<iframe src="{embed_src}" title="Private Charter Quote Worksheet — Cabin Brief" width="100%" height="620" style="border:1px solid #39342b" loading="lazy"></iframe>')
embed_share=f'''<details class="share-embed"><summary>Share or embed this worksheet</summary><p class="help">Executive assistants and finance reviewers can share a pre-filled quote comparison using <code>?cur=CAD&amp;a=12000,5,500,0&amp;b=12850,0,0,0#compare</code>, or embed the compact view below:</p><pre class="embed-code"><code>{embed_snippet}</code></pre></details>'''
pj_action=resolve_action(active_offers,"privjet",fallback_url="https://www.privjet.net/en",fallback_label="PrivJet",page_id="worksheet",cta_id="partner-code",production=production)
jt_action=resolve_action(active_offers,"jettly",fallback_url="https://jettly.com/",fallback_label="Jettly",page_id="worksheet",cta_id="check",production=production)
cb_live=pj_action.is_commercial or jt_action.is_commercial
partner_code_note=f'''<p class="help tip"><b>Requesting a quote through PrivJet?</b> Partner code: <code>{escape(pj_action.partner_code)}</code> (affiliate code — Cabin Brief may earn a commission at no extra cost to you; <a href="disclosure.html">read disclosure</a>).</p>''' if (production and pj_action.is_commercial and pj_action.partner_code) else ""
home=data["home"].replace("@SCENE",scene).replace("@ROWS",rows).replace("@PICKS",picks(provider_data,offers=active_offers,production=production,page_id="index")).replace("@MATRIX",matrix(provider_data,offers=active_offers,production=production,page_id="index")).replace("@EMBED_SHARE",embed_share).replace("@PARTNER_CODE_NOTE",partner_code_note)
footer_note=(
    "Independent research, not a carrier or broker. No flights arranged and no trip details collected by this tool. Approved affiliate links are disclosed before each link and tagged rel=\"sponsored nofollow\"."
    if (production and cb_live)
    else "Independent research, not a carrier or broker. No flights arranged, no affiliate commissions on these links and no trip details collected by this tool."
)
def wrap(title,summary,body,slug="",standalone=False,embed=False):
    start="index.html" if slug else ""
    ld={"@context":"https://schema.org","@type":"Article" if slug else "WebPage","name":title,"description":summary,"inLanguage":"en-CA"}
    if slug:ld.update({"headline":title,"dateModified":"2026-12-16"})
    canonical='<meta name="robots" content="noindex,nofollow">'
    if embed:
        if allow_indexing:
            canonical=f'<meta name="robots" content="noindex,nofollow"><link rel="canonical" href="{orig}/index.html#compare">'
    elif allow_indexing and not standalone:
        addr=orig+"/"+(slug+".html" if slug else "")
        ld["url"]=addr
        canonical=f'<link rel="canonical" href="{addr}"><meta property="og:url" content="{addr}">'
    if embed:
        return f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} | Cabin Brief</title><meta name="description" content="{escape(summary)}">{canonical}
<meta name="theme-color" content="#0a0a09"><meta name="referrer" content="strict-origin-when-cross-origin"><style>{style}</style></head><body id="top" class="embed-view"><main id="content" class="embed-wrap">{body}<p class="help embed-foot"><a href="{orig+'/' if orig else 'index.html'}#compare" target="_top" rel="noopener noreferrer">Open full Cabin Brief worksheet ↗</a> · <a href="{orig+'/' if orig else ''}method.html" target="_top" rel="noopener noreferrer">Methodology</a></p></main><script>{script}</script></body></html>'''
    trust_links="".join(f'<a href="{href}">{label}</a>' for href,label in trust_nav_links(standalone))
    body_out=body.replace('href="method.html"','#trust-method' if standalone else 'method.html').replace('href="disclosure.html"','#trust-disclosure' if standalone else 'disclosure.html')
    return f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} | Cabin Brief</title><meta name="description" content="{escape(summary)}">{canonical}
<meta name="theme-color" content="#0a0a09"><meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(summary)}"><meta property="og:type" content="{'article' if slug else 'website'}"><meta name="referrer" content="strict-origin-when-cross-origin"><script type="application/ld+json">{json.dumps(ld,ensure_ascii=False)}</script><style>{style}</style></head><body id="top">
<a class="skip" href="#content">Skip to main content</a><header><a class="brand" href="{start or '#top'}"><svg viewBox="0 0 42 36" aria-hidden="true"><path fill="currentColor" d="M0 28L41 2 26 32 20 23 33 10 16 22 7 22Z"/><path fill="#c38746" d="M3 31L20 25 17 31Z"/></svg>Cabin Brief <span class="brandmark" aria-hidden="true">Canada</span></a><nav aria-label="Main"><a href="{("#options" if standalone else "compare-charter-providers.html")}">Providers</a><a href="{start}#compare">Worksheet</a><a href="{start}#browse">Fly by need</a></nav></header>
<main id="content">{body_out}</main><footer><div><b>Cabin Brief / Canada</b><p>{escape(footer_note)} Providers set their own prices and terms. Source review: 16 December 2026.</p></div><nav class="trust-nav" aria-label="Trust and legal">{trust_links}</nav></footer>{'<script>'+script+'</script>' if not slug or slug=='compare-charter-providers' else ''}</body></html>'''
best_slug="best-private-jet-charter"
best_title="Best private jet charter options for five buying needs"
best_summary="Compare five private aviation providers by what you need, from a Calgary trip to recurring prepaid access. No overall ranking or paid placement."
best_body=f'''<article class="wide-article"><div class="badge">Cabin Brief / Independent shortlist</div>
<h1>{best_title}</h1><p>{best_summary}</p>
<p>Start with the job you’re hiring the service to do. These recommendations identify useful starting points based on their published materials; they’re not verified prices, safety judgements or firsthand ratings.</p>
<ul class="picks">{''.join(provider_card(p,offers=active_offers,production=production,page_id=best_slug) for p in providers)}</ul>
<p><a href="index.html#method">Read how we chose and what we verified.</a> If two providers fit, request written terms for the same trip and compare the final costs.</p>
<a class="cta" href="compare-charter-providers.html">Open the full comparison →</a></article>'''
def guide_body(title,summary,html):
    return f'''<article><div class="badge">Cabin Brief / Field notes</div><h1>{title}</h1><p><strong>{summary}</strong></p>{html}<a class="cta" href="index.html#compare">Compare two quotes →</a></article>'''
def landing(standalone):
    links=""
    for slug,title,summary,html in guides:
        extra=html if standalone else f'<p><a href="{slug}.html">Read the full guide →</a></p>'
        links+=f'<details id="guide-{slug}"><summary>{title}</summary><p>{summary}</p>{extra}</details>'
    body=home.replace("@LINKS",links)
    if not standalone:
        extra='<p><a href="compare-charter-providers.html">Open the full provider comparison →</a></p>'
        body=body.replace('<div id="matrix-controls"',extra+'<div id="matrix-controls"',1)
    if standalone:
        offline=[(best_slug,best_title,best_body)]+[(f'review-{p["slug"]}',p["name"]+" review",review(p,provider_data,offers=active_offers,production=False)) for p in providers]
        body+="<section aria-label='Offline reviews and shortlist'>"
        for slug,title,content in offline:
            content=content.replace("<article", "<div").replace("</article>", "</div>").replace("<h1>", "<h2>").replace("</h1>","</h2>")
            body+=f'<details id="page-{slug}" class="offline-review"><summary>{title}</summary>{content}</details>'
        body+="</section>"
        trust_single=build_trust_pages(
            site_name="Cabin Brief",
            focus="Independent Canadian private charter buying guides, provider term comparisons, and quote-normalization worksheets.",
            checked_date=provider_data["checked"],
            research_note="All provider comparisons, buying-model guides, and worksheets on Cabin Brief are compiled from public provider terms and FAQ documents.",
            commercial_note="Cabin Brief operates independently and is not an air carrier or broker. Chartright, Victor, and AirSprint links carry no affiliate commissions. PrivJet and Jettly are candidate referral partners; when active in approved production builds, referral links and codes are clearly disclosed before each link and tagged rel=\"sponsored nofollow\".",
            calculator_privacy_note="The quote comparison worksheet runs locally in your browser and collects no trip dates, passenger names, or flight inputs.",
            single=True,
        )
        body+="<section id='trust-pages' aria-label='Trust and legal'>"
        for s,(t,d,b) in trust_single.items():
            b_clean=b.replace("<h1>","<h3>").replace("</h1>","</h3>").replace("<h2>","<h4>").replace("</h2>","</h4>")
            body+=f'<details id="trust-{s}" class="offline-review"><summary>{escape(t)}</summary>{b_clean}</details>'
        body+="</section>"
        for slug,*_ in guides:
            body=body.replace(f'href="{slug}.html"',f'href="#guide-{slug}"')
        for slug,*_ in offline:
            body=body.replace(f'href="{slug}.html"',f'href="#page-{slug}"')
        body=body.replace('href="index.html#','href="#').replace('href="compare-charter-providers.html"','href="#options"')
    return wrap("Compare private jet charter providers in Canada","Find charter, empty-leg, jet card and fractional options. Compare provider terms and full costs with an independent Canadian buying guide.",body,standalone=standalone)

trust_pages=build_trust_pages(
    site_name="Cabin Brief",
    focus="Independent Canadian private charter buying guides, provider term comparisons, and quote-normalization worksheets.",
    checked_date=provider_data["checked"],
    research_note="All provider comparisons, buying-model guides, and worksheets on Cabin Brief are compiled from public provider terms and FAQ documents.",
    commercial_note="Cabin Brief operates independently and is not an air carrier or broker. Chartright, Victor, and AirSprint links carry no affiliate commissions. PrivJet and Jettly are candidate referral partners; when active in approved production builds, referral links and codes are clearly disclosed before each link and tagged rel=\"sponsored nofollow\".",
    calculator_privacy_note="The quote comparison worksheet runs locally in your browser and collects no trip dates, passenger names, or flight inputs.",
    single=False,
)

(dist/"Cabin_Brief.html").unlink(missing_ok=True)
if orig:
    Path("Cabin_Brief.html").unlink(missing_ok=True)
else:
    Path("Cabin_Brief.html").write_text(landing(True), encoding="utf-8")
(dist/"index.html").write_text(landing(False), encoding="utf-8")
for slug,title,summary,html in guides:
    (dist/(slug+".html")).write_text(wrap(title,summary,guide_body(title,summary,html),slug), encoding="utf-8")
for provider in providers:
    slug="review-"+provider["slug"]
    (dist/(slug+".html")).write_text(wrap(provider["name"]+" review",provider["intro"],review(provider,provider_data,offers=active_offers,production=production),slug), encoding="utf-8")
(dist/(best_slug+".html")).write_text(wrap(best_title,best_summary,best_body,best_slug), encoding="utf-8")
matrix_slug="compare-charter-providers"
matrix_title="Compare private jet charter providers side by side"
matrix_summary="Compare five private aviation providers by pricing basis, carrier disclosure, access, Canadian fit and commitment. Filter by buying model or compare any pair."
matrix_body=f'''<section aria-labelledby="matrix-title"><p class="crumb"><a href="index.html">Cabin Brief</a> / Provider directory</p><div class="badge">Independent directory</div><h1 id="matrix-title">{matrix_title}</h1><p class="matrix-lead">{matrix_summary}</p>{matrix(provider_data,offers=active_offers,production=production,page_id=matrix_slug)}
<p class="help tip">Sources checked {provider_data['checked']}. <a href="index.html#method">See what Provider-stated, Plan-specific, Confirm in quote and Not stated in source mean.</a> No bookings, safety ratings or provider payments.</p><p class="help tip"><a href="best-private-jet-charter.html">See the shortlist by trip type</a> · <a href="index.html#compare">Compare the cost of two quotes</a></p></section>'''
(dist/(matrix_slug+".html")).write_text(wrap(matrix_title,matrix_summary,matrix_body,matrix_slug), encoding="utf-8")
for slug,(title,summary,html) in trust_pages.items():
    (dist/(slug+".html")).write_text(wrap(title,summary,f'<article>{html}</article>',slug), encoding="utf-8")

embed_compare_start=home.index('<section id="compare">')
embed_compare_end=home.index('</section>',embed_compare_start)+len('</section>')
embed_worksheet_body=home[embed_compare_start:embed_compare_end].replace('<h2>','<h1>').replace('</h2>','</h1>').replace('<details class="share-embed">','<details class="share-embed" hidden>')
(dist/"embed-worksheet.html").write_text(wrap("Charter quote comparison worksheet","Compare two private jet charter quotes line by line in your browser.",embed_worksheet_body,embed=True), encoding="utf-8")

(dist/"robots.txt").write_text(render_robots_txt(orig or "", allow_indexing=allow_indexing), encoding="utf-8")
if allow_indexing:
    slugs=[slug for slug,*_ in guides]+["review-"+p["slug"] for p in providers]+[best_slug,matrix_slug]+list(trust_pages.keys())
    urls=[orig+"/"]+[orig+"/"+slug+".html" for slug in slugs]
    (dist/"sitemap.xml").write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+url+'</loc></url>' for url in urls)+'</urlset>', encoding="utf-8")
else:
    (dist/"sitemap.xml").unlink(missing_ok=True)
