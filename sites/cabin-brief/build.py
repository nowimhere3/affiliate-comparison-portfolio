from pathlib import Path
from html import escape
import sys, json
from urllib.parse import urlparse
orig=sys.argv[1].rstrip("/") if len(sys.argv)==2 else None
if orig:
    p=urlparse(orig)
    assert p.scheme=="https" and p.hostname and not (p.username or p.password or p.query or p.fragment or p.path), "Production requires a clean HTTPS root, no path"
dist=Path("dist")
dist.mkdir(exist_ok=True)
data=json.loads(Path("content.json").read_text())
style=Path("style.css").read_text()
scene=Path('landscape.svg').read_text().replace('<svg ', '<svg preserveAspectRatio="xMidYMid slice" ')
script=Path("compare.js").read_text()
guides=data["guides"]
rows=""
for label,desc,a,b in [("Base price","Same currency",12000,12850),("Fee (%)","On base only",5,0),("Other charges","Fixed, incl. tax",500,0),("Possible extras","What if?",0,0)]:
    inputs="".join(f'<input type="text" inputmode="decimal" maxlength="10" value="{amt}" aria-label="{label}, quote {name}" autocomplete="off">' for name,amt in zip("AB",[a,b]))
    rows+=f'<div class="row"><b>{label}<small>{desc}</small></b>{inputs}</div>'
home=data["home"].replace("@SCENE",scene).replace("@ROWS",rows)
def wrap(title,summary,body,slug="",standalone=False):
    start="index.html" if slug else ""
    ld={"@context":"https://schema.org","@type":"Article" if slug else "WebPage","name":title,"description":summary,"inLanguage":"en-CA"}
    if slug:ld.update({"headline":title,"dateModified":"2026-12-16"})
    canonical='<meta name="robots" content="noindex,nofollow">'
    if orig and not standalone:
        addr=orig+"/"+(slug+".html" if slug else "")
        ld["url"]=addr
        canonical=f'<link rel="canonical" href="{addr}"><meta property="og:url" content="{addr}">'
    return f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} | Cabin Brief</title><meta name="description" content="{escape(summary)}">{canonical}
<meta name="theme-color" content="#0a0a09"><meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(summary)}"><meta property="og:type" content="{'article' if slug else 'website'}"><meta name="referrer" content="no-referrer"><script type="application/ld+json">{json.dumps(ld,ensure_ascii=False)}</script><style>{style}</style></head><body id="top">
<a class="skip" href="#content">Skip to main content</a><header><a class="brand" href="{start or '#top'}"><svg viewBox="0 0 42 36" aria-hidden="true"><path fill="currentColor" d="M0 28L41 2 26 32 20 23 33 10 16 22 7 22Z"/><path fill="#c38746" d="M3 31L20 25 17 31Z"/></svg>Cabin Brief <span class="brandmark" aria-hidden="true">Canada</span></a><nav aria-label="Main"><a href="{start}#compare">Worksheet</a><a href="{start}#options">Providers</a><a href="{start}#guides">Guides</a></nav></header>
<main id="content">{body}</main><footer><b>Cabin Brief / Canada</b><p>Independent research, not a carrier or broker. No flights arranged, no affiliate commissions on these links and no trip details collected by this tool. Providers set their own prices and terms. Source review: 16 December 2026.</p></footer>{'' if slug else '<script>'+script+'</script>'}</body></html>'''
def landing(standalone):
    links=""
    for slug,title,summary,html in guides:
        article=html if standalone else f'<p><a href="{slug}.html">Read the full guide →</a></p>'
        links+=f'<details><summary>{title}</summary><p>{summary}</p>{article}</details>'
    return wrap("Compare private jet charter quotes in Canada","Compare base prices, fees and potential extras for two charter offers. Review providers, prepare questions and test how much an unexpected charge would matter.",home.replace("@LINKS",links),standalone=standalone)
Path("Cabin_Brief.html").write_text(landing(True))
(dist/"index.html").write_text(landing(False))
for slug,title,summary,html in guides:
    (dist/(slug+".html")).write_text(wrap(title,summary,f'<article><div class="badge">Cabin Brief / Field notes</div><h1>{title}</h1><p><strong>{summary}</strong></p>{html}<a class="cta" href="index.html#compare">Compare two quotes →</a></article>',slug))
if orig:
    (dist/"robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {orig}/sitemap.xml\n")
    urls=[orig+"/"]+[orig+"/"+slug+".html" for slug,*_ in guides]
    (dist/"sitemap.xml").write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+url+'</loc></url>' for url in urls)+'</urlset>')
else:
    (dist/"sitemap.xml").unlink(missing_ok=True)
    (dist/"robots.txt").write_text("User-agent: *\nDisallow: /\n")
