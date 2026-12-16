from html import escape
from datetime import date
from pathlib import Path
import sys
from urllib.parse import urlparse

_ENGINE = Path(__file__).resolve().parent.parent.parent / "engine"
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

from offers import OfferAction, resolve_action  # noqa: E402

STATUS={"published":"Provider-stated", "conditional":"Confirm in quote", "plan":"Plan-specific", "unknown":"Not stated in source"}
AFFILIATE_CANDIDATES = {"privjet", "jettly"}
FALLBACK_URLS = {
    "chartright": "https://www.chartright.com/locations/calgary/",
    "victor": "https://www.flyvictor.com/en-gb/faq/chartering-flight/",
    "privjet": "https://www.privjet.net/en",
    "jettly": "https://jettly.com/",
    "airsprint": "https://www.airsprint.com/fractional-ownership",
}


def provider_action(p, *, page_id, cta_id, offers=None, production=False) -> OfferAction:
    slug = p["slug"]
    fallback = FALLBACK_URLS.get(slug) or p["sources"][0][1]
    if slug in AFFILIATE_CANDIDATES:
        return resolve_action(
            offers,
            slug,
            fallback_url=fallback,
            fallback_label=f"Visit {p['name']} official site",
            page_id=page_id,
            cta_id=cta_id,
            production=production,
        )
    return OfferAction(
        offer_id=slug,
        is_commercial=False,
        href=fallback,
        label=f"Visit {p['name']} official site",
        rel="noopener noreferrer",
        note="Independent reference · no affiliate commission",
        partner_code=None,
    )


def render_provider_action_link(action: OfferAction, cls="cta"):
    if action.is_commercial:
        return f'<a class="{cls}" href="{escape(action.href)}" rel="{escape(action.rel)}">{escape(action.label)} ↗</a>'
    if "Preview" in action.note:
        c = f"{cls} btn-alt" if cls else "btn-alt"
        return f'<a class="{c}" href="{escape(action.href)}" rel="{escape(action.rel)}">{escape(action.label)} ↗</a>'
    return f'<a href="{escape(action.href)}" rel="{escape(action.rel)}">{escape(action.label)} ↗</a>'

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

def provider_card(p, offers=None, production=False, page_id="index"):
    name=escape(p["name"])
    act=provider_action(p, page_id=page_id, cta_id="pick-card", offers=offers, production=production)
    return f'''<li class="pick">
<span class="mark" aria-hidden="true">{escape(p["mark"])}</span><div class="badge">{escape(p["fit"])}</div><h3>{name}</h3>
<p>{escape(p["why"])}</p><p class="caveat"><b>Watch for:</b> {escape(p["skip"])}</p>
<div class="card-links"><a href="review-{p["slug"]}.html">Read our {name} review <span aria-hidden="true">→</span></a>{render_provider_action_link(act, "card-action")}</div>
</li>'''

def matrix(data, offers=None, production=False, page_id="compare-charter-providers"):
    fields,all_providers,categories=catalogue(data)
    subs="".join(f'<option value="{v}">{escape(label)}</option>' for v,label in categories)
    name_options="".join(f'<option value="{p["slug"]}">{escape(p["name"])}</option>' for p in all_providers)
    cols="".join(f'<th scope="col" role="columnheader">{escape(label)}</th>' for _,label in fields)+'<th scope="col" role="columnheader">Next step</th>'
    body=[]
    for p in all_providers:
        name=escape(p["name"])
        tds="".join(f'<td role="cell" data-field="{f}" data-label="{escape(label,quote=True)}"><div class="fact-content">{cell(p,i)}</div></td>' for i,(f,label) in enumerate(fields))
        act=provider_action(p, page_id=page_id, cta_id="matrix-cell", offers=offers, production=production)
        tds+=f'<td role="cell" data-action="next-step" data-label="Next step"><div class="fact-content">{render_provider_action_link(act, "matrix-action")}<small class="fact-source">{escape(act.note)}</small></div></td>'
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

def review(p,data, offers=None, production=False):
    stats="".join(f'<div><dt>{escape(label)}</dt><dd>{cell(p,i)}</dd></div>' for i,(_,label) in enumerate(data["fields"]))
    act=provider_action(p, page_id=f'review-{p["slug"]}', cta_id="review-cta", offers=offers, production=production)
    disclosure_note=(
        '<p class="review-note"><b>Affiliate disclosure:</b> Cabin Brief may earn a commission on eligible bookings made through this referral link at no extra cost to you. <a href="disclosure.html">Read full disclosure</a>.</p>'
        if act.is_commercial else
        '<aside class="review-note"><b>Scope:</b> Research-based review. No trip booked, flight taken, carrier safety rating or performance test. Links in this edition carry no affiliate commission.</aside>'
    )
    action_box=f'<div class="action-panel"><div class="action-buttons">{render_provider_action_link(act)}<a class="btn-alt" href="index.html#options">Compare all providers →</a></div><small class="action-note">{escape(act.note)}</small></div>'
    return f'''<article><p class="crumb"><a href="index.html#options">Provider comparison</a> / {escape(p["name"])}</p>
<div class="badge">Provider review · Sources checked {data["checked"]}</div>
<h1>{escape(p["name"])} review</h1><p><strong>{escape(p["intro"])}</strong></p>
{disclosure_note}
<h2>Who should compare it?</h2><p>{escape(p["why"])}</p>
<h2>What could change the decision?</h2><p>{escape(p["skip"])}</p>
<h2>Features and conditions</h2><dl class="review-facts">{stats}</dl>
<h2>Ask before you pay</h2><ol>{''.join(f'<li>{escape(q)}</li>' for q in p['questions'])}</ol>
{action_box}</article>'''

def picks(data, offers=None, production=False, page_id="index"):
    return '<ul class="picks">'+''.join(provider_card(p, offers=offers, production=production, page_id=page_id) for p in data["providers"][:3])+'</ul>'

