from pathlib import Path
from html import escape
import json, sys
from urllib.parse import urlparse
here=Path(__file__).resolve().parent
out=here/'dist'
out.mkdir(exist_ok=True)
base=sys.argv[1].rstrip('/') if len(sys.argv)>1 else ''
if base and (not base.startswith('https://') or not urlparse(base).hostname or urlparse(base).path or any(c in base for c in ['?', '#', '"','<','@',' '])): raise SystemExit('Use a bare approved HTTPS origin')
css=(here/'theme.css').read_text()
js=(here/'lab.js').read_text()
date='2026-12-16'
p={'HighLevel':'https://www.gohighlevel.com/pricing','Pipedrive':'https://www.pipedrive.com/en/pricing','Systeme.io':'https://systeme.io/pricing','DashThis':'https://dashthis.com/pricing/','AgencyAnalytics':'https://agencyanalytics.com/pricing','Client definition':'https://help.agencyanalytics.com/en/articles/10344666-create-and-manage-clients','Search Atlas':'https://searchatlas.com/pricing/','Kinsta':'https://kinsta.com/pricing/'}
def refs(*names): return '<div class="sources">' + ''.join(f'<a href="{p[n]}">{n} ↗</a>' for n in names)+'</div>'
def table(head,rows):
 return '<table><thead><tr>'+''.join(f'<th scope="col">{x}</th>' for x in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{x}</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table>'
def art(i):
 s='<svg viewBox="0 0 300 113" aria-hidden="true">'
 if i==1:
  s+=''.join(f'<rect x="{46+n*42}" y="{89-h}" width="30" height="{h}" rx="3" fill="{c}"/>' for n,(h,c) in enumerate([(28,"#2447d3"),(43,"#122634"),(43,"#2447d3"),(70,"#122634"),(70,"#2447d3")]))
  s+='<path d="M31 89H269M61 41L106 20H149" fill="none" stroke="#122634" stroke-width="2"/><circle cx="61" cy="41" r="6" fill="#d9fa73" stroke="#122634"/>'
 elif i==2:
  s+='<path d="M30 57H140Q150 57 150 47V34Q150 25 159 25H269M150 48V79Q150 88 160 88H269" stroke="#122634" stroke-width="3" fill="none"/><circle cx="70" cy="57" r="21" fill="#2447d3"/><rect x="199" y="8" width="34" height="34" rx="4" fill="#122634"/><circle cx="215" cy="88" r="16" fill="#d9fa73" stroke="#122634" stroke-width="2"/>'
 else:
  s+='<path d="M60 20H240L209 47H91Z M100 55H200L171 79H129Z" fill="#234bda"/><path d="M132 87H168L150 103Z" fill="#122634"/><circle cx="152" cy="34" r="10" fill="#d9fa73"/>'
 return '<div class="figureRail">'+s+'</svg></div>'
hero="""<div class="hero"><div><div class="eyebrow">Software for small agencies</div><h1>What will your <i>next client</i> cost?</h1><p class="lead">One extra report can change which tool is cheaper. Compare the software behind your sales, follow-up and reporting before you add another subscription.</p><a class="cta" href="#calc">Run the numbers &nbsp; ↓</a></div>
<div class="figure"><svg viewBox="0 0 500 322" role="img" aria-label="With ten clients and twenty sources, ten dashboards cost $139 a month on DashThis and eleven cost $279. AgencyAnalytics stays at $200. Annual billing.">
<defs><pattern id="dots" width="14" height="14" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r=".85" fill="white" opacity=".25"/></pattern></defs>
<rect width="500" height="322" fill="url(#dots)"/>
<g fill="white"><text x="30" y="38" font-size="14" letter-spacing="2" font-weight="700">THE 11TH DASHBOARD</text><text x="468" y="38" text-anchor="end" font-size="14">USD / mo</text>
<path d="M30 63H470M30 268H470" stroke="#fff" opacity=".6"/>
<path d="M48 220H249V111H449" stroke="#d9fa73" stroke-width="5" fill="none" stroke-linejoin="round"/><path d="M48 167H452" stroke="#fff" stroke-width="3" stroke-dasharray="6 6"/>
<g fill="#d9fa73" font-size="22" font-weight="720"><text x="45" y="207">DashThis $139</text><text x="269" y="98">DashThis $279</text><circle cx="249" cy="111" r="7"/><circle cx="249" cy="220" r="7"/></g>
<text x="46" y="152" font-size="18" font-weight="600">AgencyAnalytics $200</text><text x="453" y="152" text-anchor="end" font-size="18">$200</text>
<text x="46" y="296" font-size="16">10 dashboards</text><text x="450" y="296" text-anchor="end" font-size="16">11 dashboards</text></g></svg><p>Same 10 clients. Same 20 sources. Annual billing. Only the number of dashboards changed.</p></div></div>"""
calc="""<section id="calc"><div class="eyebrow">Interactive cost comparison</div><h2>Price your reporting setup.</h2><p>DashThis vs AgencyAnalytics · USD monthly equivalents, billed annually</p>
<div class="tools"><button data-shape="3,3,9">3 clients</button><button data-shape="10,10,20">10 dashboards</button><button data-shape="10,11,20">Add an 11th</button><button data-shape="10,10,41">41 sources</button></div>
<div class="inputs">"""+''.join(f'<div><label for="{id}">{name} <b id="{id}Value">{v}</b></label><input id="{id}" type="range" min="1" max="{m}" value="{v}"><small>{note}</small></div>' for id,name,v,m,note in [('clients','Billable clients',10,30,'Count client slots, not staff. A multi-site client may need more than one.'),('boards','Dashboards',10,40,'Count separate reports, not the number of charts inside each.'),('sources','Connected sources',20,120,'Count each distinct connected data account once, even if reused.')])+"""
</div><div aria-live="polite"><div class="results">
<div class="result win" id="boxA">DashThis<strong id="dash">$139/mo</strong><small id="dashDetail">Professional · $1,668/yr</small></div>
<div class="result" id="boxB">AgencyAnalytics<strong id="aa">$200/mo</strong><small id="aaDetail">Core · $2,400/yr</small></div></div>
<p id="verdict">DashThis costs $732 less per year on these inputs.</p><p id="why">10 dashboards, 20 sources and 10 client slots.</p></div>
<noscript>The example above is fixed. Enable JavaScript to change it.</noscript><p class="mini">Base subscriptions only. US pricing, before tax, optional extras, special quotes or implementation. Confirm connector support and billable client slots before buying.</p>"""+refs('DashThis','AgencyAnalytics','Client definition')+'</section>'
disclosure="""<p class="note"><strong>How we’re funded:</strong> We have a HighLevel affiliate relationship and can earn a commission on eligible referrals. The links in this edition go directly to vendor information without referral tracking.</p>"""
method="""<section id="method"><div class="text"><div class="eyebrow">Editorial method</div><h2>How we compare.</h2><p>We start with one job and one practical constraint, then check the vendor’s plan limits and calculate the base bill. Our picks are editorial judgments. These are documentation comparisons, not hands-on reviews or performance tests. Commission rates do not enter the calculator.</p><p>Last price review: 16 December 2026. Published prices can vary by region, promotion and billing cycle. Check the linked plan details before committing. Our calculator runs here in your browser and sends no inputs to us.</p>"""+disclosure+'</div></section>'
offers=[
('reporting','DashThis','Client reports','From $44/mo annually','Count unique data accounts as well as dashboards.'),
('reporting','AgencyAnalytics','Client portals','$20/client/mo annually','Check whether several sites need separate client slots.'),
('sales','HighLevel','Two-way follow-up','$97/mo Starter','Price message usage and add-ons separately.'),
('sales','Pipedrive','Deal tracking','$14/seat/mo annually, Lite','Use Growth for automated sequences at $39/seat/mo annually.'),
('sales','Systeme.io','First funnel','Free or $17/mo Startup','Check workflow limits before paying for more contacts.'),
('infra','Search Atlas','SEO execution','$99/mo Starter','One project, one seat. Check refresh and credit limits.'),
('infra','Kinsta','Managed WordPress','$35/mo after the introductory month','Single 20GB: one install, 20 GB server bandwidth, 10 GB storage.')]
directory="""<section id="directory"><div class="eyebrow">Price directory</div><h2>Seven tools, seven different bills.</h2><p class="lead">Use the unit each vendor actually charges for. The prices below are starting points, not a ranking.</p>"""+disclosure+"""<div class="tools"><button data-topic="all" aria-pressed="true">All tools</button><button data-topic="reporting" aria-pressed="false">Reporting</button><button data-topic="sales" aria-pressed="false">Sales & funnels</button><button data-topic="infra" aria-pressed="false">SEO & hosting</button></div><table><thead><tr><th>Vendor / job</th><th>Plan snapshot</th><th>Check first</th></tr></thead><tbody>"""+''.join(f'<tr data-job="{j}"><td><a href="{p[v]}">{v} ↗</a><br><small>{job}</small></td><td>{amount}</td><td>{tip}</td></tr>' for j,v,job,amount,tip in offers)+'</tbody></table><small>USD reference market. “Annually” means a monthly equivalent for annual billing. No tax or optional usage fees included.</small></section>'
chapters=[
('dashthis-vs-agencyanalytics','DashThis vs AgencyAnalytics: the cost of one extra dashboard','With ten clients and twenty sources, DashThis wins on ten dashboards. AgencyAnalytics costs less on eleven.','Reporting',
"""<h3>Why does one extra dashboard matter?</h3><p>At ten dashboards, DashThis Professional costs $139 per month on annual billing, or $1,668 per year. AgencyAnalytics Core costs $20 per client per month on annual billing. Ten client slots cost $2,400 per year. That leaves a $732 gap.</p><p>Give one client a separate executive report as an eleventh dashboard. DashThis Business now costs $279 per month, or $3,348 per year. If the same ten client slots still work, AgencyAnalytics now costs <strong>$948 less per year</strong>. Adding a chart to an existing report would not trigger that same jump.</p>"""+table(['DashThis tier','Dashboards / sources','USD per month, annual'],[['Individual','3 / 15','$44'],['Professional','10 / 40','$139'],['Business','25 / 100','$279']])+"""<h3>Which number should I count first?</h3><p>Count the active data accounts in last month’s reports. Reusing one ad account on three dashboards still counts as one DashThis source. With ten dashboards and 41 distinct sources, the source limit alone pushes you beyond Professional.</p><p>For AgencyAnalytics, count billable client slots. Core includes unlimited reports and data sources, but some integrations limit multi-account connections. A customer with several properties can need more than one slot. Rebuild the most complicated account in a trial before moving every client.</p><p><strong>Skip both for now</strong> if your existing report already answers the client’s questions and takes little work to maintain. A tool is worth paying for when it removes more recurring work than it creates.</p>"""+refs('DashThis','AgencyAnalytics','Client definition')),
('highlevel-vs-pipedrive','HighLevel vs Pipedrive: who actually needs a seat?','Start with Pipedrive for a shared deal pipeline. Shortlist HighLevel when your team also runs two-way SMS and automated follow-up.','Sales CRM',
"""<h3>What does a three-person sales team pay?</h3><p>One owner and two reps need to assign leads and see the next action on every deal. Pipedrive Lite is $14 per seat per month billed annually. For three seats that’s $504 upfront for the year. If all three need automated nurturing sequences and email sync, Growth is $39 per seat per month billed annually, or $1,404 for the year.</p>"""+table(['Plan','Three users / year','Relevant distinction'],[['Pipedrive Lite','$504 prepaid','Pipeline and contact tracking'],['Pipedrive Growth','$1,404 prepaid','Email sync and sequences'],['HighLevel Starter','$1,164 over 12 months','Unlimited users, workflows and two-way SMS']])+"""<p>HighLevel Starter at $97 month to month is $240 below the three-seat Growth subscription over twelve months, <strong>before</strong> extras. An extra $20 per month in usage would erase that difference if Growth needed no extras. HighLevel also lists $970 prepaid annually. Neither comparison assumes identical features.</p><h3>What would change the answer?</h3><p>For two reps using Growth, the same yearly commitment is $936. Count real logins rather than employees. Then price any calling, texting, campaign add-ons and migration work required on both sides. If nobody needs a sequence, compare Lite again.</p><p><strong>Trial exercise:</strong> Create a fictional enquiry, assign the next call, hand it to a colleague and check what stops after the lead replies. If your team cannot see who owns the next step, a cheaper plan won’t solve the problem.</p>"""+refs('HighLevel','Pipedrive')),
('systeme-io-vs-highlevel','Systeme.io vs HighLevel: do you need to pay for a first funnel?','A single download and follow-up campaign can fit Systeme.io Free. A team handling replies by text needs a different test.','Funnels',
"""<h3>Will the free plan work?</h3><p>Imagine a consultant with 1,200 contacts, one guide to give away and one email campaign. Systeme.io Free lists 2,000 contacts, three funnels, one automation rule and one email campaign. Map the signup to a single trigger and campaign. If that fits, start free rather than prepaying for a sales suite.</p>"""+table(['Systeme.io plan','Contact ceiling','Funnels'],[['Free · $0','2,000','3'],['Startup · $17/mo','5,000','10'],['Webinar · $47/mo','10,000','50']])+"""<h3>Where does the free plan stop?</h3><p>A second independent campaign can break the fit before contact 2,001 ever arrives. Count how many separate actions the business needs after a signup, and check both rules and campaigns. When only contact volume changes, Startup is the next tier to inspect.</p><p>If the follow-up starts with a text conversation and a rep has to take over, compare HighLevel Starter at $97 per month plus use-based costs. Its listed workflow builder and two-way SMS make it relevant for this job. Don’t judge the products solely on the difference between $0 and $97.</p><p><strong>Before migrating:</strong> map where permission, unsubscribes and replies go. Test with your own address and a dummy contact. Keep the current tool if it already handles the handoff reliably.</p>"""+refs('Systeme.io','HighLevel'))]


def roundup(single=False):
 return '<section id="guides"><div class="eyebrow">Buying guides</div><h2>Choose by the job.</h2><div class="deck">'+''.join(f'<a class="card" href="{("#"+slug) if single else slug+".html"}">{art(i+1)}<div class="eyebrow">{cat}</div><h3>{title}</h3><p>{intro}</p><u>Read comparison →</u></a>' for i,(slug,title,intro,cat,_) in enumerate(chapters))+'</div></section>'
def article(i,single=False):
 slug,title,intro,cat,body=chapters[i]
 h='h2' if single else 'h1'
 return f'<article id="{slug}"><div class="text"><div class="eyebrow">{cat} / Comparison 0{i+1}</div><{h}>{title}</{h}><p class="lead">{intro}</p>'+ (disclosure if i>0 else '<p class="mini">Plan research · Untracked vendor references · USD / annual billing</p>')+body+('<a class="cta" href="#calc">Check your own costs ↓</a>' if i==0 else '')+'</div></article>'
def render(slug,title,desc,body):
 home='' if not slug else 'index.html'
 link=base+'/'+(slug+'.html' if slug else '')
 schema={'@context':'https://schema.org','@type':'Article' if slug else 'WebPage','headline':title,'name':title,'description':desc,'inLanguage':'en','dateModified':date}
 if base: schema['url']=link
 canonical=f'<link rel="canonical" href="{link}">' if base else '<meta name="robots" content="noindex,nofollow">'
 return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)} | Stack Ledger</title><meta name="description" content="{escape(desc)}">{canonical}<meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(desc)}"><meta name="theme-color" content="#234bda"><script type="application/ld+json">{json.dumps(schema)}</script><style>{css}</style></head><body><div class="wrap" id="top"><header><a class="brand" href="{home}#top" aria-label="Stack Ledger home"><svg width="39" height="39" viewBox="0 0 40 40" aria-hidden="true"><path d="M1 27L20 18L39 27L20 37Z" fill="#13283b"/><path d="M1 20L20 11L39 20L20 30Z" fill="#d9fa73" stroke="#13283b"/><path d="M1 13L20 4L39 13L20 23Z" fill="#234bda"/></svg>Stack Ledger</a>
<nav aria-label="Main"><a href="{home}#calc">Calculator</a><a href="{home}#guides">Guides</a><a href="{home}#directory">Tools</a><a href="#method">Method</a></nav></header>
<div class="meta"><span>Business software field guide &nbsp; / &nbsp; 01</span><span>Pricing checked · 16 Dec 2026</span></div><main>{body}{method}</main>
<footer class="row foot"><small>Stack Ledger &nbsp; / &nbsp; December 2026 edition</small><a href="#top">Back to top ↑</a></footer></div><script>{js}</script></body></html>"""
title='Software costs for small agencies: CRM, funnels and reporting'
desc='Compare seven business tools. Model DashThis vs AgencyAnalytics costs by dashboards, clients and sources, then compare sales follow-up and funnel plans.'
(out/'index.html').write_text(render('',title,desc,hero+calc+roundup()+directory))
for i,(slug,t,d,*_) in enumerate(chapters): (out/(slug+'.html')).write_text(render(slug,t,d,article(i)+(calc if not i else '')+roundup()))
(here/'Stack-Ledger.html').write_text(render('',title,desc,hero+calc+roundup(True)+directory+''.join(article(i,True) for i in range(len(chapters)))))
if base:
 (out/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+base+'/sitemap.xml\n')
 (out/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+base+'/'+s+'</loc><lastmod>'+date+'</lastmod></url>' for s in ['']+[v[0]+'.html' for v in chapters])+'</urlset>')
else:
 (out/'robots.txt').write_text('User-agent: *\nDisallow: /\n')
 (out/'sitemap.xml').unlink(missing_ok=True)
