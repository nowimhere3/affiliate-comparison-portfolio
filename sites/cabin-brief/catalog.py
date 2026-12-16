from html import escape
from datetime import date
from urllib.parse import urlparse

STATUS={"published":"Provider-stated", "conditional":"Confirm in quote", "plan":"Plan-specific", "unknown":"Not stated in source"}

def catalogue(data):
    assert date.fromisoformat(data["checked"])
    fields = data["fields"]
    all_providers = data["providers"]
    categories = data["categories"]
    cat_ids = {v for v,_ in categories}
    assert len(all_providers)==len({p["slug"] for p in all_providers})
    for p in all_providers:
        assert p["slug"].isascii() and p["slug"].isalpha()
        assert set(p["category"]) <= cat_ids
        assert len(p["cells"]) == len(fields)
        for _,url in p["sources"]:
            assert urlparse(url).scheme=="https" and urlparse(url).netloc
        for status,desc,refs in p["cells"]:
            assert status in STATUS and desc and refs and all(0<=i<len(p["sources"]) for i in refs)
    return fields, all_providers, categories

def source_link(p,i):
    label,url=p["sources"][i]
    return f'<a href="{escape(url,quote=True)}">{escape(label)} ↗</a>'

def cell(p,i):
    state,desc,refs=p["cells"][i]
    links=" · ".join(source_link(p,j) for j in refs)
    return f'<span class="fact-state {state}">{STATUS[state]}</span><p>{escape(desc)}</p><small class="fact-source">{links}</small>'

def provider_card(p):
    name=escape(p["name"])
    return f'''<li class="pick">
<span class="mark" aria-hidden="true">{escape(p["mark"])}</span><div class="badge">{escape(p["fit"])}</div><h3>{name}</h3>
<p>{escape(p["why"])}</p><p class="caveat"><b>Watch for:</b> {escape(p["skip"])}</p>
<a href="review-{p["slug"]}.html">Read our {name} review <span aria-hidden="true">→</span></a>
</li>'''

def matrix(data):
    fields,all_providers,categories=catalogue(data)
    subs="".join(f'<option value="{v}">{escape(label)}</option>' for v,label in categories)
    name_options="".join(f'<option value="{p["slug"]}">{escape(p["name"])}</option>' for p in all_providers)
    cols="".join(f'<th scope="col" role="columnheader">{escape(label)}</th>' for _,label in fields)
    body=[]
    for p in all_providers:
        name=escape(p["name"])
        tds="".join(f'<td role="cell" data-field="{f}" data-label="{escape(label,quote=True)}"><div class="fact-content">{cell(p,i)}</div></td>' for i,(f,label) in enumerate(fields))
        body.append(f'''<tr data-provider="{p["slug"]}" data-kind="{' '.join(p["category"])}" data-name="{name}" role="row">
<th scope="row" role="rowheader"><a href="review-{p["slug"]}.html">{name}</a><span class="marker">{escape(p["fit"])}</span></th>{tds}</tr>''')
    return f'''<div id="matrix-controls" hidden>
<div class="filters"><label for="provider-search">Find a provider<input type="search" id="provider-search" placeholder="e.g. Victor" autocomplete="off"></label>
<label for="provider-type">Buying model<select id="provider-type"><option value="">All models</option>{subs}</select></label>
<label for="provider-sort">Sort<select id="provider-sort"><option value="editor">Editorial order</option><option value="az">Name: A to Z</option><option value="za">Name: Z to A</option></select></label>
<button class="btn-alt" type="button" id="filter-reset">Clear filters</button></div>
<p id="provider-count" class="help" role="status" aria-live="polite"></p>
<div class="pair-picker"><div><b>Compare two providers</b><p class="help">Choose from the full directory, even when filters are applied.</p></div>
<label>First<select id="pair-a"><option value="">Choose provider</option>{name_options}</select></label>
<label>Second<select id="pair-b"><option value="">Choose provider</option>{name_options}</select></label>
<button type="button" id="compare-pair">Compare pair</button></div>
<p id="pair-message" class="help" role="status" aria-live="polite"></p>
<section id="pair-result" aria-label="Two-provider comparison" hidden></section></div>
<div class="matrix-frame" role="region" aria-label="Provider feature matrix" tabindex="0">
<table class="comparison matrix-table" role="table"><caption>Provider facts · Sources checked {data["checked"]}</caption>
<thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader">Provider</th>{cols}</tr></thead>
<tbody id="provider-rows" role="rowgroup">{''.join(body)}</tbody></table></div>'''

def review(p,data):
    stats="".join(f'<div><dt>{escape(label)}</dt><dd>{cell(p,i)}</dd></div>' for i,(_,label) in enumerate(data["fields"]))
    return f'''<article><p class="crumb"><a href="index.html#options">Provider comparison</a> / {escape(p["name"])}</p>
<div class="badge">Provider review · Sources checked {data["checked"]}</div>
<h1>{escape(p["name"])} review</h1><p><strong>{escape(p["intro"])}</strong></p>
<aside class="review-note"><b>Scope:</b> Research-based review. No trip booked, flight taken, carrier safety rating or performance test. No affiliate commission on these links.</aside>
<h2>Who should compare it?</h2><p>{escape(p["why"])}</p>
<h2>What could change the decision?</h2><p>{escape(p["skip"])}</p>
<h2>Features and conditions</h2><dl class="review-facts">{stats}</dl>
<h2>Ask before you pay</h2><ol>{''.join(f'<li>{escape(q)}</li>' for q in p['questions'])}</ol>
<a class="cta" href="index.html#options">Compare all providers →</a></article>'''

def picks(data):
    return '<ul class="picks">'+''.join(provider_card(p) for p in data["providers"][:3])+'</ul>'

