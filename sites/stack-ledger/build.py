from pathlib import Path
from html import escape
import json, os, sys
from urllib.parse import urlparse

here=Path(__file__).resolve().parent
repo_root=here.parent.parent
engine_dir=repo_root/'engine'
if str(engine_dir) not in sys.path:
 sys.path.insert(0,str(engine_dir))

import crm
from highlevel_page import build_a2p_guide_content, build_highlevel_calculator_widget, build_highlevel_page_content
from billing_pages import build_a2p_rejection_content, build_wallet_page_content
from offers import load_offers, resolve_action
from trust import build_trust_pages, render_robots_txt, trust_nav_links

out=here/'dist'
out.mkdir(exist_ok=True)
cli_args=[a for a in sys.argv[1:] if a!='--allow-indexing']
if len(cli_args)>1: raise SystemExit('Usage: build.py [https://origin] [--allow-indexing]')
base=cli_args[0].rstrip('/') if cli_args else ''
if base and (not base.startswith('https://') or not urlparse(base).hostname or urlparse(base).path or any(c in base for c in ['?', '#', '"','<','@',' '])): raise SystemExit('Use a bare approved HTTPS origin')
production=bool(base)
allow_indexing=bool(base) and (('--allow-indexing' in sys.argv[1:]) or (os.environ.get('ALLOW_INDEXING')=='1'))
offers_path=Path(os.environ['OFFERS_CONFIG']) if os.environ.get('OFFERS_CONFIG') else (repo_root/'.private'/'offers.json')
active_offers=load_offers(offers_path,allow_test_hosts=(os.environ.get('ALLOW_TEST_HOSTS')=='1')) if offers_path.exists() else {}
css=(here/'theme.css').read_text(encoding='utf-8')
js=(here/'lab.js').read_text(encoding='utf-8')+'\n'+(here/'hl-calc.js').read_text(encoding='utf-8')+'\n'+(here/'video-facade.js').read_text(encoding='utf-8')
date='2026-12-16'
p={'HighLevel':'https://www.gohighlevel.com/pricing','Pipedrive':'https://www.pipedrive.com/en/pricing','Systeme.io':'https://systeme.io/pricing','DashThis':'https://dashthis.com/pricing/','AgencyAnalytics':'https://agencyanalytics.com/pricing','Client definition':'https://help.agencyanalytics.com/en/articles/10344666-create-and-manage-clients','Search Atlas':'https://searchatlas.com/pricing/','Kinsta':'https://kinsta.com/pricing/'}
offer_ids={'HighLevel':'highlevel','Pipedrive':'pipedrive','Systeme.io':'systeme-io','DashThis':'dashthis','AgencyAnalytics':'agencyanalytics','Search Atlas':'search-atlas','Kinsta':'kinsta'}
def refs(*names): return '<div class="sources">' + ''.join(f'<a href="{p[n]}">{n} ↗</a>' for n in names)+'</div>'
def table(head,rows):
 return '<table><thead><tr>'+''.join(f'<th scope="col">{x}</th>' for x in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{x}</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table>'
def art(i):
 s='<svg viewBox="0 0 300 113" aria-hidden="true">'
 if i==1:
  s+=''.join(f'<rect x="{46+n*42}" y="{89-h}" width="30" height="{h}" rx="3" fill="{c}"/>' for n,(h,c) in enumerate([(28,"#83b590"),(43,"#9fae9d"),(43,"#83b590"),(70,"#9fae9d"),(70,"#83b590")]))
  s+='<path d="M31 89H269M61 41L106 20H149" fill="none" stroke="#9fae9d" stroke-width="2"/><circle cx="61" cy="41" r="6" fill="#d5ff48" stroke="#9fae9d"/>'
 elif i==2:
  s+='<path d="M30 57H140Q150 57 150 47V34Q150 25 159 25H269M150 48V79Q150 88 160 88H269" stroke="#9fae9d" stroke-width="3" fill="none"/><circle cx="70" cy="57" r="21" fill="#83b590"/><rect x="199" y="8" width="34" height="34" rx="4" fill="#9fae9d"/><circle cx="215" cy="88" r="16" fill="#d5ff48" stroke="#9fae9d" stroke-width="2"/>'
 else:
  s+='<path d="M60 20H240L209 47H91Z M100 55H200L171 79H129Z" fill="#83b590"/><path d="M132 87H168L150 103Z" fill="#9fae9d"/><circle cx="152" cy="34" r="10" fill="#d5ff48"/>'
 return '<div class="figureRail">'+s+'</svg></div>'
hero="""<div class="hero"><div><div class="eyebrow">Business software for agencies</div><h1>Find your fit.<br><i>Know the cost.</i></h1><p class="lead">Compare the software behind your sales, follow-up and reporting. See what changes when you add a client, a seat or one extra dashboard.</p><div class="tools"><a class="cta" href="#directory">Compare software</a><a class="cta ghost" href="#calc">Run a cost scenario</a></div></div>
<div class="figure"><div class="figure-head"><strong>Cost case 01</strong> The 11th dashboard</div><svg viewBox="0 0 500 250" role="img" aria-label="With ten clients and twenty sources, ten DashThis dashboards cost $139 monthly and eleven cost $279. AgencyAnalytics stays at $200. Annual billing.">
<defs><pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#aabd9c" opacity=".24"/></pattern></defs>
<rect width="500" height="250" fill="url(#dots)"/>
<g fill="#d9e4d3"><text x="23" y="30" font-size="13">MONTHLY USD · PAID ANNUALLY</text><path d="M23 47H477M23 210H477" stroke="#596856"/>
<path d="M30 184H249V86H469" stroke="#d5ff48" stroke-width="4" fill="none" stroke-linejoin="round"/><path d="M30 140H469" stroke="#b0bbb0" opacity=".9" stroke-width="2" stroke-dasharray="6 6"/>
<g fill="#d5ff48" font-size="18" font-weight="700"><text x="31" y="173">DashThis $139</text><text x="271" y="75">DashThis $279</text><circle cx="249" cy="86" r="5"/><circle cx="249" cy="184" r="5"/></g>
<text x="31" y="130" font-size="15">AgencyAnalytics $200</text>
<text x="31" y="232" font-size="15">10 dashboards</text><text x="469" y="232" text-anchor="end" font-size="15">11 dashboards</text></g></svg><div class="figure-foot"><p>Same 10 clients. Same 20 sources.</p><a href="#calc">Test it ↓</a></div></div></div>
<dl class="metric"><div><dt>Software directory</dt><dd>7 tools</dd></div><div><dt>Head-to-head</dt><dd>3 buying guides</dd></div><div><dt>Evidence type</dt><dd>Vendor plans</dd></div></dl>"""
disclosure_live=any(resolve_action(active_offers,oid,fallback_url=p_url,fallback_label=oid,page_id='check',cta_id='check',production=production).is_commercial for oid,p_url in [('highlevel',p['HighLevel']),('pipedrive',p['Pipedrive']),('systeme-io',p['Systeme.io']),('dashthis',p['DashThis'])])
disclosure_note='Active affiliate links on approved programs are marked with <code>rel="sponsored nofollow"</code> and disclosed before each link.' if (production and disclosure_live) else 'The links in this edition go directly to vendor information without referral tracking.'
disclosure=f"""<p class="note"><strong>How we’re funded:</strong> We have affiliate relationships or active applications with software vendors reviewed on this site and may earn a commission on eligible referrals at no extra cost to you. {disclosure_note} <a href="disclosure.html">Read full disclosure</a>.</p>"""
dash_calc_action=resolve_action(active_offers,'dashthis',fallback_url=p['DashThis'],fallback_label='Visit DashThis pricing',page_id='reporting-calc',cta_id='calc-box-a',production=production)
aa_calc_action=resolve_action(active_offers,'agencyanalytics',fallback_url=p['AgencyAnalytics'],fallback_label='Visit AgencyAnalytics pricing',page_id='reporting-calc',cta_id='calc-box-b',production=production)
embed_src=f'{base}/embed-calculator.html' if base else 'embed-calculator.html'
embed_snippet=escape(f'<iframe src="{embed_src}" title="DashThis vs AgencyAnalytics Cost Calculator — Stack Ledger" width="100%" height="560" style="border:1px solid #313b30;border-radius:10px" loading="lazy"></iframe>')
calc=f"""<section id="calc"><div class="eyebrow">Interactive cost comparison</div><h2>Price your reporting setup.</h2><p>DashThis vs AgencyAnalytics · USD monthly equivalents, billed annually</p>{disclosure}
<div class="tools"><button data-shape="3,3,9">3 clients</button><button data-shape="10,10,20">10 dashboards</button><button data-shape="10,11,20">Add an 11th</button><button data-shape="10,10,41">41 sources</button></div>
<div class="inputs">"""+''.join(f'<div><label for="{id}">{name} <b id="{id}Value">{v}</b></label><input id="{id}" type="range" min="1" max="{m}" value="{v}"><small>{note}</small></div>' for id,name,v,m,note in [('clients','Billable clients',10,30,'Count client slots, not staff. A multi-site client may need more than one.'),('boards','Dashboards',10,40,'Count separate reports, not the number of charts inside each.'),('sources','Connected sources',20,120,'Count each distinct connected data account once, even if reused.')])+f"""
</div><div aria-live="polite"><div class="results">
<div class="result win" id="boxA">DashThis<strong id="dash">$139/mo</strong><small id="dashDetail">Professional · $1,668/yr</small><div class="result-cta">{crm.render_action_link(dash_calc_action,'calc-link')}</div></div>
<div class="result" id="boxB">AgencyAnalytics<strong id="aa">$200/mo</strong><small id="aaDetail">Core · $2,400/yr</small><div class="result-cta">{crm.render_action_link(aa_calc_action,'calc-link')}</div></div></div>
<p id="verdict">DashThis costs $732 less per year on these inputs.</p><p id="why">10 dashboards, 20 sources and 10 client slots.</p></div>
<div class="tools share-bar"><button type="button" class="ghost" id="copyScenario">Copy scenario link</button><button type="button" class="ghost" id="printScenario">Print results</button><span id="scenarioStatus" class="mini" role="status" aria-live="polite"></span></div>
<details class="share-embed"><summary>Share or embed this calculator</summary><p class="mini">Newsletters and ops teams can share a pre-filled scenario link using <code>?c=&amp;d=&amp;s=</code> (for example <code>?c=10&amp;d=11&amp;s=20#calc</code>), or embed the compact view below:</p><pre class="embed-code"><code>{embed_snippet}</code></pre></details>
<noscript>The example above is fixed. Enable JavaScript to change it.</noscript><p class="mini">Base subscriptions only. US pricing, before tax, optional extras, special quotes or implementation. Confirm connector support and billable client slots before buying. <a href="method.html">Sources &amp; methodology</a>.</p>"""+refs('DashThis','AgencyAnalytics','Client definition')+'</section>'
method="""<section id="method"><div class="text"><div class="eyebrow">Editorial method</div><h2>How we compare.</h2><p>We start with one job and one practical constraint, then check the vendor’s plan limits and calculate the base bill. Our picks are editorial judgments. These are documentation comparisons, not hands-on reviews or performance tests. Commission rates do not enter the calculator.</p><p>Last price review: 16 December 2026. Published prices can vary by region, promotion and billing cycle. Check the linked plan details before committing. Our calculator runs here in your browser and sends no inputs to us. <a href="method.html">Read full methodology</a> · <a href="privacy.html">Privacy policy</a>.</p>"""+disclosure+'</div></section>'
offers=[
('reporting','DashThis','Client reports','From $44/mo annually','Count unique data accounts as well as dashboards.'),
('reporting','AgencyAnalytics','Client portals','$20/client/mo annually','Check whether several sites need separate client slots.'),
('sales','HighLevel','Two-way follow-up','$97/mo Starter','Price message usage and add-ons separately.'),
('sales','Pipedrive','Deal tracking','$14/seat/mo annually, Lite','Use Growth for automated sequences at $39/seat/mo annually.'),
('sales','Systeme.io','First funnel','Free or $17/mo Startup','Check workflow limits before paying for more contacts.'),
('infra','Search Atlas','SEO execution','$99/mo Starter','One project, one seat. Check refresh and credit limits.'),
('infra','Kinsta','Managed WordPress','$35/mo after the introductory month','Single 20GB: one install, 20 GB server bandwidth, 10 GB storage.')]
tradeoffs={
'DashThis':('Reusing a connected account across reports does not consume a new source each time.','A new report or source can push you into a higher subscription tier.','DT'),
'AgencyAnalytics':('Core allows unlimited reports and data sources for each client slot.','A multi-site client can need additional slots; some integrations limit accounts per slot.','AA'),
'HighLevel':('Starter includes unlimited users, workflows and two-way SMS.','Budget separately for usage and optional extras.','HL'),
'Pipedrive':('The entry tier helps a team share a pipeline and keep track of the next step.','Automation sequences and full email sync need Growth. Price all seats.','PD'),
'Systeme.io':('The free plan includes up to 2,000 contacts and three funnels.','The free plan includes just one automation rule and one email campaign.','SI'),
'Search Atlas':('Starter includes site SEO and content tools for one brand.','Check whether your refreshes and other tasks fit the included credit allowance.','SA'),
'Kinsta':('The Single 20GB option covers one managed WordPress install.','Check storage and monthly server bandwidth against your expected use.','KI'),
}
def toolrow(i, offer):
 j,v,job,amount,tip=offer
 strength,tradeoff,initials=tradeoffs[v]
 act=resolve_action(active_offers,offer_ids[v],fallback_url=p[v],fallback_label=v,page_id='index',cta_id=f'dir-{offer_ids[v]}',production=production)
 rel_attr=f' rel="{escape(act.rel)}"' if act.is_commercial else ' rel="noopener noreferrer"'
 return f'<tr data-job="{j}" data-offer="{i}"><td><div class="tool-name"><span class="tool-icon" aria-hidden="true">{initials}</span><a href="{escape(act.href)}"{rel_attr}>{v} ↗</a></div><small>{job}</small><label class="compare-option" data-enhance hidden><input aria-label="Compare {v}" type="checkbox" data-pick="{i}">Compare</label></td><td><strong>{amount}</strong></td><td>{tip}<details><summary>Pros and cons</summary><ul><li><b>Pro:</b> {strength}</li><li><b>Trade-off:</b> {tradeoff}</li></ul></details></td></tr>'
comparison_data=[(v,job,amount,*tradeoffs[v][:2]) for j,v,job,amount,tip in offers]
directory="""<section id="directory"><div class="eyebrow">Software discovery</div><h2>Shop by the job.</h2><p class="lead">Find a tool by the work you need it to do. Then compare how each plan is priced and where you could outgrow it.</p>"""+disclosure+"""
<div id="rack"><div class="filterbar" data-enhance hidden><div><label for="toolSearch">Find a tool or task</label><input id="toolSearch" type="search" placeholder="Try reports, funnels or SMS"></div><div class="tools" role="group" aria-label="Filter by job"><button data-topic="all" aria-pressed="true">All tools</button><button data-topic="reporting" aria-pressed="false">Reporting</button><button data-topic="sales" aria-pressed="false">Sales & funnels</button><button data-topic="infra" aria-pressed="false">SEO & hosting</button></div></div>
<div class="row"><p id="resultCount" role="status" data-enhance hidden></p><a href="#compareHeading" id="jumpCompare" hidden>View selection ↓</a></div><table aria-label="Software plans and trade-offs"><thead><tr><th scope="col">Tool / job</th><th scope="col">Listed plan</th><th scope="col">Check first</th></tr></thead><tbody>"""+''.join(toolrow(i,o) for i,o in enumerate(offers))+"""
</tbody></table><p id="noMatches" class="mini" hidden>No matching tools. Try changing the search or choose All tools.</p>
<div class="compare-panel" data-enhance hidden><div class="row"><div><h3 tabindex="-1" id="compareHeading">Your comparison</h3><p id="compareStatus" class="mini" role="status">Choose up to three tools.</p></div><button type="button" id="resetPicks" class="ghost" hidden>Clear comparison</button></div><div id="comparePanel"></div></div>
</div><small>USD reference market. “Annually” means a monthly equivalent for annual billing. No tax or optional usage fees included.</small></section>"""
demo="""<section id="demo" class="demo"><div><div class="eyebrow">Workflow walkthrough</div><h2>Follow one lead.</h2><p class="lead">Can the next rep tell where an enquiry stands, and will a scheduled follow-up stop when the prospect replies?</p><span class="demo-rule">Illustrated test plan · no product video yet</span><p class="mini">This is a fictional scenario to recreate in a trial, not a live product test or an assertion of what either tool does.</p><a id="crmGuideLink" href="highlevel-vs-pipedrive.html">See the CRM comparison ↗</a></div><div class="runbook"><details open><summary>01 / Capture the enquiry</summary><p>Submit the same fictional request twice. Note whether you get one lead or two, and whether duplicate messages enter the queue.</p></details><details><summary>02 / Hand it to a colleague</summary><p>Assign a next action and hand the lead to a second rep. Ask them to find the owner and next action without help.</p></details><details><summary>03 / Reply before the follow-up</summary><p>Send a test reply before the next message is due. Check the queue and log what happens rather than assuming the follow-up stopped.</p></details></div></section>"""
chapters=[
('dashthis-vs-agencyanalytics','DashThis vs AgencyAnalytics: the cost of one extra dashboard','With ten clients and twenty sources, DashThis wins on ten dashboards. AgencyAnalytics costs less on eleven.','Reporting',
"""<h3>Why does one extra dashboard matter?</h3><p>At ten dashboards, DashThis Professional costs $139 per month on annual billing, or $1,668 per year. AgencyAnalytics Core costs $20 per client per month on annual billing. Ten client slots cost $2,400 per year. That leaves a $732 gap.</p><p>Give one client a separate executive report as an eleventh dashboard. DashThis Business now costs $279 per month, or $3,348 per year. If the same ten client slots still work, AgencyAnalytics now costs <strong>$948 less per year</strong>. Adding a chart to an existing report would not trigger that same jump.</p>"""+table(['DashThis tier','Dashboards / sources','USD per month, annual'],[['Individual','3 / 15','$44'],['Professional','10 / 40','$139'],['Business','25 / 100','$279']])+"""<h3>Which number should I count first?</h3><p>Count the active data accounts in last month’s reports. Reusing one ad account on three dashboards still counts as one DashThis source. With ten dashboards and 41 distinct sources, the source limit alone pushes you beyond Professional.</p><p>For AgencyAnalytics, count billable client slots. Core includes unlimited reports and data sources, but some integrations limit multi-account connections. A customer with several properties can need more than one slot. Rebuild the most complicated account in a trial before moving every client.</p><p><strong>Skip both for now</strong> if your existing report already answers the client’s questions and takes little work to maintain. A tool is worth paying for when it removes more recurring work than it creates.</p>"""+refs('DashThis','AgencyAnalytics','Client definition')),
('highlevel-vs-pipedrive','HighLevel vs Pipedrive: who actually needs a seat?','Start with Pipedrive for a shared deal pipeline. Shortlist HighLevel when your team also runs two-way SMS and automated follow-up.','Sales CRM',
"""<h3>What does a three-person sales team pay?</h3><p>One owner and two reps need to assign leads and see the next action on every deal. Pipedrive Lite is $14 per seat per month billed annually. For three seats that’s $504 upfront for the year. If all three need automated nurturing sequences and email sync, Growth is $39 per seat per month billed annually, or $1,404 for the year.</p>"""+table(['Plan','Three users / year','Relevant distinction'],[['Pipedrive Lite','$504 prepaid','Pipeline and contact tracking'],['Pipedrive Growth','$1,404 prepaid','Email sync and sequences'],['HighLevel Starter','$1,164 over 12 months','Unlimited users, workflows and two-way SMS']])+"""<p>HighLevel Starter at $97 month to month is $240 below the three-seat Growth subscription over twelve months, <strong>before</strong> extras. An extra $20 per month in usage would erase that difference if Growth needed no extras. HighLevel also lists $970 prepaid annually. Neither comparison assumes identical features. <a href="highlevel-real-cost.html">Model HighLevel’s full monthly bill with SMS, voice, and A2P fees</a>.</p><h3>What would change the answer?</h3><p>For two reps using Growth, the same yearly commitment is $936. Count real logins rather than employees. Then price any calling, texting, campaign add-ons and migration work required on both sides. If nobody needs a sequence, compare Lite again.</p><p><strong>Trial exercise:</strong> Create a fictional enquiry, assign the next call, hand it to a colleague and check what stops after the lead replies. If your team cannot see who owns the next step, a cheaper plan won’t solve the problem.</p>"""+refs('HighLevel','Pipedrive')),
('systeme-io-vs-highlevel','Systeme.io vs HighLevel: do you need to pay for a first funnel?','A single download and follow-up campaign can fit Systeme.io Free. A team handling replies by text needs a different test.','Funnels',
"""<h3>Will the free plan work?</h3><p>Imagine a consultant with 1,200 contacts, one guide to give away and one email campaign. Systeme.io Free lists 2,000 contacts, three funnels, one automation rule and one email campaign. Map the signup to a single trigger and campaign. If that fits, start free rather than prepaying for a sales suite.</p>"""+table(['Systeme.io plan','Contact ceiling','Funnels'],[['Free · $0','2,000','3'],['Startup · $17/mo','5,000','10'],['Webinar · $47/mo','10,000','50']])+"""<h3>Where does the free plan stop?</h3><p>A second independent campaign can break the fit before contact 2,001 ever arrives. Count how many separate actions the business needs after a signup, and check both rules and campaigns. When only contact volume changes, Startup is the next tier to inspect.</p><p>If the follow-up starts with a text conversation and a rep has to take over, compare HighLevel Starter at $97 per month plus use-based costs. Its listed workflow builder and two-way SMS make it relevant for this job. Don’t judge the products solely on the difference between $0 and $97. <a href="highlevel-real-cost.html">Calculate HighLevel usage and A2P costs here</a>.</p><p><strong>Before migrating:</strong> map where permission, unsubscribes and replies go. Test with your own address and a dummy contact. Keep the current tool if it already handles the handoff reliably.</p>"""+refs('Systeme.io','HighLevel'))]


def roundup(single=False):
 return '<section id="guides"><div class="eyebrow">Buying guides</div><h2>Choose by the job.</h2><div class="deck">'+''.join(f'<a class="card" href="{("#"+slug) if single else slug+".html"}">{art(i+1)}<div class="eyebrow">{cat}</div><h3>{title}</h3><p>{intro}</p><u>Read comparison →</u></a>' for i,(slug,title,intro,cat,_) in enumerate(chapters))+'</div></section>'
def article(i,single=False):
 slug,title,intro,cat,body=chapters[i]
 h='h2' if single else 'h1'
 extra_note='<p class="mini">Plan research · Untracked vendor references · USD / annual billing</p>' if (i==0 and not (production and disclosure_live)) else ''
 guide_action=''
 if i==0:
  act=resolve_action(active_offers,'dashthis',fallback_url=p['DashThis'],fallback_label='Visit DashThis pricing',page_id=slug,cta_id='guide-cta',production=production)
  guide_action=crm.action_panel(act,'<a class="cta ghost" href="#calc">Model your dashboards ↓</a>')
 elif i==1:
  act_hl=resolve_action(active_offers,'highlevel',fallback_url=p['HighLevel'],fallback_label='Visit HighLevel pricing',page_id=slug,cta_id='guide-cta',production=production)
  act_pd=resolve_action(active_offers,'pipedrive',fallback_url=p['Pipedrive'],fallback_label='Visit Pipedrive pricing',page_id=slug,cta_id='guide-cta',production=production)
  guide_action=f'<div class="action-panel"><div class="action-buttons">{crm.render_action_link(act_hl)}{crm.render_action_link(act_pd)}<a class="cta ghost" href="{"#highlevel-real-cost" if single else "highlevel-real-cost.html"}">HighLevel real cost calculator</a></div><small class="action-note">{escape(act_hl.note)}</small></div>'
 else:
  act_si=resolve_action(active_offers,'systeme-io',fallback_url=p['Systeme.io'],fallback_label='Visit Systeme.io pricing',page_id=slug,cta_id='guide-cta',production=production)
  act_hl=resolve_action(active_offers,'highlevel',fallback_url=p['HighLevel'],fallback_label='Visit HighLevel pricing',page_id=slug,cta_id='guide-cta',production=production)
  guide_action=f'<div class="action-panel"><div class="action-buttons">{crm.render_action_link(act_si)}{crm.render_action_link(act_hl)}<a class="cta ghost" href="{"#highlevel-real-cost" if single else "highlevel-real-cost.html"}">HighLevel real cost calculator</a></div><small class="action-note">{escape(act_si.note)}</small></div>'
 return f'<article id="{slug}"><div class="text"><div class="eyebrow">{cat} / Comparison 0{i+1}</div><{h}>{title}</{h}><p class="lead">{intro}</p>{disclosure}{extra_note}'+(body if single else body.replace('<h3>','<h2 class="question">').replace('</h3>','</h2>'))+guide_action+'</div></article>'

def render(slug,title,desc,body,standalone=False,embed=False):
 if slug and 'id="crm-shortlist"' not in body: home_crm='index.html'
 else: home_crm=''
 payload=json.dumps(comparison_data)
 demo_link='index.html' if slug else ''
 home='' if not slug else 'index.html'
 link=(base+'/'+( 'highlevel-real-cost.html#hl-calc' if slug=='embed-highlevel-calculator' else 'index.html#calc')) if (base and embed) else (base+'/'+(slug+'.html' if slug else ''))
 schema={'@context':'https://schema.org','@type':'Article' if slug else 'WebPage','headline':title,'name':title,'description':desc,'inLanguage':'en','dateModified':date}
 if slug.startswith('review-'):
  vendor=next(v for v in crm.products if 'review-'+v['id']==slug)
  schema['about']={'@type':'SoftwareApplication','name':vendor['name'],'url':vendor['url']}
 if base and not standalone: schema['url']=link
 if embed:
  canonical=(f'<meta name="robots" content="noindex,nofollow"><link rel="canonical" href="{link}">' if allow_indexing else '<meta name="robots" content="noindex,nofollow">')
 else:
  canonical=f'<link rel="canonical" href="{link}">' if (allow_indexing and not standalone) else '<meta name="robots" content="noindex,nofollow">'
 if embed:
  foot_target=('highlevel-real-cost.html#hl-calc' if slug=='embed-highlevel-calculator' else 'index.html#calc')
  return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)} | Stack Ledger</title><meta name="description" content="{escape(desc)}">{canonical}<meta name="theme-color" content="#090b09"><style>{css}</style></head><body class="embed-view"><main id="main" class="wrap embed-wrap">{body}<p class="mini embed-foot"><a href="{base+'/' if base else ''}{foot_target}" target="_top" rel="noopener noreferrer">Open full Stack Ledger guide ↗</a> · <a href="{base+'/' if base else ''}method.html" target="_top" rel="noopener noreferrer">Methodology</a></p></main><script type="application/json" id="compareData">{payload}</script><script>{js}</script></body></html>"""
 trust_links=''.join(f'<a href="{href}">{label}</a>' for href,label in trust_nav_links(standalone))
 m_section=method.replace('href="method.html"','href="#trust-method"').replace('href="privacy.html"','href="#trust-privacy"').replace('href="disclosure.html"','href="#trust-disclosure"') if standalone else method
 body_out=body.replace('href="disclosure.html"','#trust-disclosure' if standalone else 'disclosure.html').replace('href="method.html"','#trust-method' if standalone else 'method.html')
 if standalone:
  body_out=body_out.replace('href="highlevel-real-cost.html"','href="#highlevel-real-cost"').replace('href="a2p-10dlc-guide.html"','href="#a2p-10dlc-guide"')
 return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)} | Stack Ledger</title><meta name="description" content="{escape(desc)}">{canonical}<meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(desc)}"><meta name="theme-color" content="#090b09"><script type="application/ld+json">{json.dumps(schema)}</script><style>{css}</style></head><body><a class="skip" href="#main">Skip to content</a><div class="wrap" id="top"><header><a class="brand" href="{home}#top" aria-label="Stack Ledger home"><svg width="39" height="39" viewBox="0 0 40 40" aria-hidden="true"><path d="M1 27L20 18L39 27L20 37Z" fill="#13283b"/><path d="M1 20L20 11L39 20L20 30Z" fill="#d5ff48" stroke="#13283b"/><path d="M1 13L20 4L39 13L20 23Z" fill="#83b590"/></svg>Stack Ledger</a>
<nav aria-label="Main"><a href="{home_crm}#crm-shortlist">CRM picks</a><a href="{home}#directory">All tools</a><a href="{home}#guides">Guides</a><a href="{home}#calc">Calculator</a><a href="{demo_link}#demo">Walkthrough</a><a href="{home}#method">Method</a></nav></header>
<div class="meta"><span>Business software field guide &nbsp; / &nbsp; 01</span><span>Pricing checked · 16 Dec 2026</span></div><main id="main" tabindex="-1">{body_out}{m_section}</main>
<footer class="row foot"><small>Stack Ledger &nbsp; / &nbsp; December 2026 edition</small><nav class="trust-nav" aria-label="Trust and legal">{trust_links}<a href="#top">Back to top ↑</a></nav></footer></div><script type="application/json" id="compareData">{payload}</script><script>{js}</script></body></html>"""

title='Software costs for small agencies: CRM, funnels and reporting'
desc='Compare four CRMs by sales job, starting price, billing basis and feature limits. Explore software buying guides and model client reporting costs.'
crm_pages=crm.topics(disclosure,False,active_offers,production)
trust_pages=build_trust_pages(
 site_name='Stack Ledger',
 focus='Independent, documentation-based buying guides and cost calculators for small agencies and service businesses.',
 checked_date=date,
 research_note='All tool comparisons, feature matrices, and cost models on Stack Ledger are compiled from official vendor pricing and documentation pages.',
 commercial_note='Stack Ledger evaluates software independently. When approved affiliate offers are active in production, outbound commercial links are disclosed before the link and tagged rel="sponsored nofollow". AgencyAnalytics remains held from affiliate linking pending clarification of branded-content restrictions.',
 calculator_privacy_note='The reporting cost calculator and tool comparison selectors execute entirely inside your browser and transmit no inputs to Stack Ledger.',
 single=False,
)
trust_single=build_trust_pages(
 site_name='Stack Ledger',
 focus='Independent, documentation-based buying guides and cost calculators for small agencies and service businesses.',
 checked_date=date,
 research_note='All tool comparisons, feature matrices, and cost models on Stack Ledger are compiled from official vendor pricing and documentation pages.',
 commercial_note='Stack Ledger evaluates software independently. When approved affiliate offers are active in production, outbound commercial links are disclosed before the link and tagged rel="sponsored nofollow". AgencyAnalytics remains held from affiliate linking pending clarification of branded-content restrictions.',
 calculator_privacy_note='The reporting cost calculator and tool comparison selectors execute entirely inside your browser and transmit no inputs to Stack Ledger.',
 single=True,
)
hl_title,hl_desc,hl_body=build_highlevel_page_content(offers=active_offers,production=production,disclosure=disclosure,base=base,single=False)
hl_single_title,hl_single_desc,hl_single_body=build_highlevel_page_content(offers=active_offers,production=production,disclosure=disclosure,base=base,single=True)
hl_single_body=hl_single_body.replace('<h1>','<h2>').replace('</h1>','</h2>')
a2p_title,a2p_desc,a2p_body=build_a2p_guide_content(offers=active_offers,production=production,disclosure=disclosure,single=False)
a2p_single_title,a2p_single_desc,a2p_single_body=build_a2p_guide_content(offers=active_offers,production=production,disclosure=disclosure,single=True)
a2p_single_body=a2p_single_body.replace('<h1>','<h2>').replace('</h1>','</h2>')
wallet_title,wallet_desc,wallet_body=build_wallet_page_content(offers=active_offers,production=production,disclosure=disclosure,single=False)
wallet_single_body=build_wallet_page_content(offers=active_offers,production=production,disclosure=disclosure,single=True)[2].replace('<h1>','<h2>').replace('</h1>','</h2>')
rej_title,rej_desc,rej_body=build_a2p_rejection_content(offers=active_offers,production=production,disclosure=disclosure,single=False)
rej_single_body=build_a2p_rejection_content(offers=active_offers,production=production,disclosure=disclosure,single=True)[2].replace('<h1>','<h2>').replace('</h1>','</h2>')
(out/'index.html').write_text(render('',title,desc,crm.homepage()+disclosure+crm.shortlist(False,True,active_offers,production)+directory+calc+roundup()+demo),encoding='utf-8')
for slug,(t,d,b) in crm_pages.items(): (out/(slug+'.html')).write_text(render(slug,t,d,b),encoding='utf-8')
for i,(slug,t,d,*_) in enumerate(chapters): (out/(slug+'.html')).write_text(render(slug,t,d,article(i)+(calc if not i else '')+roundup()),encoding='utf-8')
(out/'highlevel-real-cost.html').write_text(render('highlevel-real-cost',hl_title,hl_desc,hl_body),encoding='utf-8')
(out/'a2p-10dlc-guide.html').write_text(render('a2p-10dlc-guide',a2p_title,a2p_desc,a2p_body),encoding='utf-8')
(out/'highlevel-wallet-auto-recharge.html').write_text(render('highlevel-wallet-auto-recharge',wallet_title,wallet_desc,wallet_body),encoding='utf-8')
(out/'highlevel-a2p-campaign-rejected.html').write_text(render('highlevel-a2p-campaign-rejected',rej_title,rej_desc,rej_body),encoding='utf-8')
for slug,(t,d,b) in trust_pages.items(): (out/(slug+'.html')).write_text(render(slug,t,d,f'<article class="crm-page text">{b}</article>'),encoding='utf-8')
embed_calc_body=calc.replace('<h2>','<h1>').replace('</h2>','</h1>').replace('<details class="share-embed">', '<details class="share-embed" hidden>')
(out/'embed-calculator.html').write_text(render('embed-calculator','Reporting Cost Calculator','Model DashThis vs AgencyAnalytics costs by clients, dashboards, and sources.',embed_calc_body,embed=True),encoding='utf-8')
embed_hl_body=build_highlevel_calculator_widget(base=base,disclosure=disclosure,embed=True)
(out/'embed-highlevel-calculator.html').write_text(render('embed-highlevel-calculator','HighLevel Real Monthly Cost Calculator','Model HighLevel Starter, Unlimited, and Agency Pro costs including LC Phone, LC Email, A2P 10DLC, and AI add-ons.',embed_hl_body,embed=True),encoding='utf-8')
(out/'Stack-Ledger.html').unlink(missing_ok=True)
if base:
 (here/'Stack-Ledger.html').unlink(missing_ok=True)
else:
 trust_inline='<section id="trust-pages"><div class="eyebrow">Trust &amp; transparency</div>'+''.join(f'<details id="trust-{s}"><summary>{escape(t)}</summary><div class="text">{b.replace("<h1>","<h3>").replace("</h1>","</h3>").replace("<h2>","<h4>").replace("</h2>","</h4>")}</div></details>' for s,(t,d,b) in trust_single.items())+'</section>'
 (here/'Stack-Ledger.html').write_text(render('',title,desc,crm.homepage(True)+disclosure+crm.shortlist(True,True,active_offers,production)+directory+calc+roundup(True)+demo.replace('href="highlevel-vs-pipedrive.html"','href="#highlevel-vs-pipedrive"')+''.join(article(i,True) for i in range(len(chapters)))+hl_single_body+a2p_single_body+wallet_single_body+rej_single_body+''.join(b for t,d,b in crm.topics(disclosure,True,active_offers,production).values())+trust_inline,standalone=True),encoding='utf-8')
(out/'robots.txt').write_text(render_robots_txt(base,allow_indexing=allow_indexing),encoding='utf-8')
if allow_indexing:
 sitemap_slugs=['']+[v[0]+'.html' for v in chapters]+['highlevel-real-cost.html','a2p-10dlc-guide.html','highlevel-wallet-auto-recharge.html','highlevel-a2p-campaign-rejected.html']+[slug+'.html' for slug in crm_pages]+[slug+'.html' for slug in trust_pages]
 (out/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+base+'/'+s+'</loc><lastmod>'+date+'</lastmod></url>' for s in sitemap_slugs)+'</urlset>',encoding='utf-8')
else:
 (out/'sitemap.xml').unlink(missing_ok=True)
