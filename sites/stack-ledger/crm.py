"""Build source-backed CRM route bodies and browser discovery components."""
from html import escape as e
from pathlib import Path
import json
import sys

_ENGINE = Path(__file__).resolve().parent.parent.parent / 'engine'
if str(_ENGINE) not in sys.path:
 sys.path.insert(0, str(_ENGINE))

from offers import OfferAction, resolve_action  # noqa: E402

products=json.loads(Path(__file__).with_name('crm.json').read_text(encoding='utf-8'))
labels={'yes':'Listed on entry tier','other':'Different plan','conditional':'Conditional','unknown':'Not verified'}
keys=['Contact and deal tracking','Full email inbox sync','Automation','Native two-way SMS','Permanent free option']
assert len({v['id'] for v in products}) == len(products)
assert all(len(v['claims'])==len(keys) and all(x[0] in labels for x in v['claims']) for v in products)
linked={
'best-crm-software':('CRM shortlist','Best CRM software for small teams'),
'compare-crm-software':('Feature matrix','Compare CRM software side by side'),
'crm-software':('Category guide','CRM software buying guide'),
'crm-pricing':('Pricing guide','CRM pricing for a two- or three-person team'),
'pipedrive-alternatives':('Alternatives','Pipedrive alternatives for three different jobs'),
'crm-for-service-businesses':('Industry guide','CRM for local service businesses'),
}
def route(slug,single=False):
 return ('#'+slug) if single else (slug+'.html')
def review_link(v,single=False):
 return route('review-'+v['id'],single)
def jump(single=False):
 return '<nav class="quick-nav" aria-label="CRM buying paths">' + ''.join(f'<a href="{route(slug,single)}">{e(short)}</a>' for slug,(short,title) in linked.items())+'</nav>'
def linked_table(head,rows,caption):
 return f'<div class="table-frame" role="region" tabindex="0" aria-label="{e(caption)}"><table class="feature-table"><caption>{e(caption)}</caption><thead><tr>'+''.join(f'<th scope="col">{x}</th>' for x in head)+'</tr></thead><tbody>'+''.join(f'<tr><th scope="row">{row[0]}</th>'+''.join(f'<td>{x}</td>' for x in row[1:])+'</tr>' for row in rows)+'</tbody></table></div>'
def render_action_link(action: OfferAction, extra_class='cta'):
 if action.is_commercial:
  return f'<a class="{extra_class}" href="{e(action.href)}" rel="{e(action.rel)}">{e(action.label)} ↗</a>'
 if 'Preview' in action.note:
  cls=f'{extra_class} ghost' if extra_class else 'ghost'
  return f'<a class="{cls}" href="{e(action.href)}" rel="{e(action.rel)}">{e(action.label)} ↗</a>'
 return f'<a class="read-signal" href="{e(action.href)}" rel="{e(action.rel)}">{e(action.label)} ↗</a>'

def action_panel(action: OfferAction, secondary_html=''):
 cls='action-panel commercial' if action.is_commercial else 'action-panel'
 return f'<div class="{cls}"><div class="action-buttons">{render_action_link(action)}{secondary_html}</div><small class="action-note">{e(action.note)}</small></div>'

def card(v,single=False,controls=False,offers=None,production=False):
 chooser=f'<label class="compare-option" data-crm-enhance hidden><input type="checkbox" data-crm-pick="{v['id']}" aria-label="Select {e(v['name'])} for CRM comparison">Select for comparison</label>' if controls else ''
 page_id='index' if controls else 'best-crm-software'
 act=resolve_action(offers,v['id'],fallback_url=v['url'],fallback_label=f"Visit {v['name']} pricing",page_id=page_id,cta_id='shortlist-card',production=production)
 card_action=render_action_link(act,'card-action')
 return f"""<article class="signal-card" data-crm-card data-group="{v['group']}" data-cost="{v['usd']}" data-title="{e(v['name'])}"><div class="product-label"><span class="monogram" aria-hidden="true">{v['mark']}</span><div><div class="signal-type">{e(v['tag'])}</div><h3><a href="{review_link(v,single)}">{e(v['name'])}</a></h3></div></div><p>{e(v['pitch'])}</p><div class="plan"><b>{e(v['price'])}</b><small>{e(v['basis'])}</small></div><details><summary>Fit and trade-off</summary><p><b>Fit:</b> {e(v['reason'])}</p><p><b>Check:</b> {e(v['risk'])}</p></details><div class="card-links"><a class="read-signal" href="{review_link(v,single)}">Read the plan review</a>{card_action}</div>{chooser}</article>"""
def signals(single=False, controls=False, offers=None, production=False):
 controls_html="""<div class="signal-controls" data-crm-enhance hidden><div><label for="crmQuery">Search by tool or task</label><input id="crmQuery" type="search" placeholder="Try SMS, pipeline, or HubSpot"></div><div><label for="crmFit">Filter by priority</label><select id="crmFit"><option value="">All priorities</option><option value="pipeline">Shared deal tracking</option><option value="automation">Two-way SMS &amp; workflows</option><option value="free">A usable free option</option></select></div><div><label for="crmSort">Sort shortlist</label><select id="crmSort"><option value="fit">Editorial shortlist</option><option value="name">Name A–Z</option><option value="basis">Displayed base price</option></select></div></div><p id="crmCount" class="mini" role="status" data-crm-enhance hidden></p>""" if controls else ''
 pick_tray=f'<div class="crm-tray" data-crm-enhance hidden><p id="crmSelected" role="status">Select at least two tools for a focused matrix.</p><a id="crmCompareGo" class="cta" href="{route("compare-crm-software",single)}">Open full feature matrix</a><button class="ghost" id="crmClear" type="button" hidden>Clear selection</button></div>' if controls else ''
 return controls_html+pick_tray+'<div class="signal-grid">'+''.join(card(v,single,controls,offers,production) for v in products)+'</div>'+('<p id="crmEmpty" class="mini" hidden>No tools match. Try a different search or choose All priorities.</p><p class="mini">Price sorting uses the displayed starting figure, not your total bill. A seat and an account are not equivalent. Zoho’s displayed amount is for Standard, with a separate Free edition.</p>' if controls else '')
def homepage(single=False):
 return f"""<div class="comparison-hero"><div><div class="eyebrow">Independent software buying guides</div><h1>Compare CRMs.<br><i>Buy for the job.</i></h1><p class="lead">Price the actual workflow, not the longest feature list. Start with four documented CRM picks for small teams.</p><div class="tools"><a class="cta" href="{route('compare-crm-software',single)}">Compare features</a><a class="cta ghost" href="{route('best-crm-software',single)}">See best picks by job</a></div></div><aside class="price-signal"><div class="signal-type"><span aria-hidden="true">●</span> THE 3-REP COST CASE</div><p>When does buying seats cost more?</p><dl><div><dt>Pipedrive Growth</dt><dd>$117<small> / mo</small></dd></div><div><dt>HighLevel Starter</dt><dd>$97<small> / mo</small></dd></div></dl><p class="mini">USD base prices. Growth figures are annual equivalents. HighLevel is monthly before usage. Features differ.</p><a href="{route('crm-pricing',single)}">See how the bill changes</a> · <a href="{route('highlevel-real-cost',single)}">Model HighLevel real cost</a></aside></div>{jump(single)}"""
def shortlist(single=False,with_heading=True,offers=None,production=False):
 tag='h2' if with_heading else 'h1'
 return f'<section id="crm-shortlist" class="shortlist"><div class="eyebrow">CRM shortlist / Four small-team jobs</div><{tag}>Which CRM fits?</{tag}><p class="lead">These are editorial fit picks, not scores. Start with your deal volume, how you talk to customers, and how many people need to log in.</p>'+signals(single,True,offers,production)+'</section>'
def matrix(disclosure='',single=False,offers=None,production=False):
 def status(claim):
  t,description=claim
  return f'<p class="status status-{t}"><span class="status-icon" aria-hidden="true"></span>{labels[t]}</p>{e(description)}'
 rows=[['Base price shown']+[f'<b>{e(v["price"])}</b><br><small>{e(v["basis"])}</small>' for v in products]]
 rows+= [[name]+[status(v['claims'][i]) for v in products] for i,name in enumerate(keys)]
 rows+= [['Third teammate on Free','<b>Not applicable:</b> no permanent free plan confirmed','<b>Not applicable:</b> no permanent free plan confirmed','<p class="status status-no"><span class="status-icon" aria-hidden="true"></span>Not included:</p> Two users is the published Free limit','<p class="status status-yes"><span class="status-icon" aria-hidden="true"></span>Included:</p> Free is listed for three users']]
 rows+= [['Model the full cost']+[e(v['driver']) for v in products]]
 rows+= [['Next step']+[render_action_link(resolve_action(offers,v['id'],fallback_url=v['url'],fallback_label=f"Visit {v['name']}",page_id='compare-crm-software',cta_id='matrix-cell',production=production),'matrix-action') for v in products]]
 return disclosure+'<p class="mini matrix-hint">On phones, swipe the table left for more tools. Keyboard users can tab to the table and use arrow keys.</p><div id="crmMatrixScope" hidden><p id="crmMatrixStatus" role="status"></p><button type="button" class="ghost" id="crmMatrixAll">Show all four CRMs</button></div>'+linked_table(['Feature / price basis']+[f'<a href="{review_link(v,single)}">{e(v["name"])}</a>' for v in products],rows,'CRM plan evidence and limits')+"""<p class="mini">Not verified means the cited evidence does not establish availability; it does not mean unsupported. Conditional features depend on usage or plan limits. Contributions from tiers are named in each cell.</p>"""
def crm_page(kind,title,desc,content,single=False,url=''):
 tag='h2' if single else 'h1'
 return f'<article class="crm-page" id="{url or kind}"><div class="eyebrow">{e(kind)}</div><{tag}>{e(title)}</{tag}><p class="lead">{e(desc)}</p>{content}</article>'
def references(v):
 primary=f'<a href="{v["url"]}">Official {e(v["name"])} plan details</a>'
 if v['id']=='pipedrive': primary+='<a href="https://learn.pipedrive.com/app/courses/f6246955-f620-4afe-b7fa-b9256624d4af">Pipedrive Academy walkthrough (sign-in may be required)</a>'
 if 'alt' in v: primary+=f'<a href="{v["alt"]}">Standard edition features and pricing</a>'
 return '<div class="sources">'+primary+'</div>'
def topics(disclosure,single=False,offers=None,production=False):
 def pair(v): return f'<a href="{review_link(v,single)}">{e(v["name"])}</a>'
 pd,hl,hs,z=products
 articles={}
 intro={k: v[1] for k,v in linked.items()}
 def add(slug,desc,content):
  kind=linked[slug][0];title=intro[slug]
  articles[slug]=(title,desc,crm_page(kind,title,desc,content+jump(single),single,slug))
 add('best-crm-software','Four useful CRM picks, chosen by job rather than by a universal score.',disclosure+"""<h2>How we chose</h2><p>We gave each tool one job it appears to fit based on first-party plan evidence: pipeline ownership, messaging workflows, a two-person free start, or a three-person free start. We checked entry price, the unit being billed, and the first likely constraint. We did not test these products or measure setup time, reliability or satisfaction. Commercial relationships do not decide placement.</p>"""+signals(single,False,offers,production)+f'<p>See <a href="{route("compare-crm-software",single)}">the source-backed feature matrix</a> before buying on price alone.</p>')
 add('compare-crm-software','Compare entry plans, upgrade gates and what still needs checking across four CRMs.',matrix(disclosure,single,offers,production)+''.join(references(v) for v in products))
 add('crm-software','A small-team checklist for choosing a CRM before you move your contacts.',disclosure+f"""<h2>Choose the job first</h2><ol><li><b>Who owns the next step?</b> Start with {pair(pd)} when a visible pipeline is the priority.</li><li><b>Where do leads answer?</b> If SMS is part of normal selling, compare {pair(hl)} and price messaging separately.</li><li><b>How many people need to log in?</b> Compare {pair(hs)} for up to two users or {pair(z)} Free for up to three.</li></ol><h2>Before moving your database</h2><p>Use a fictional lead to check tasks, duplicate handling and permission boundaries. Test one exported record with notes and next actions. A CSV export with missing history is not a painless migration.</p><p>Keep your existing tool if it can assign the next action reliably and show you where each lead is stuck. Revisit when the workarounds begin eating time.</p>""")
 pricing_hl=resolve_action(offers,'highlevel',fallback_url=hl['url'],fallback_label='Visit HighLevel pricing',page_id='crm-pricing',cta_id='pricing-panel',production=production)
 pricing_pd=resolve_action(offers,'pipedrive',fallback_url=pd['url'],fallback_label='Visit Pipedrive pricing',page_id='crm-pricing',cta_id='pricing-panel',production=production)
 pricing_actions=f'<div class="action-panel"><div class="action-buttons">{render_action_link(pricing_hl)}{render_action_link(pricing_pd)}<a class="cta ghost" href="{route("highlevel-real-cost",single)}">Calculate HighLevel usage &amp; A2P cost</a></div><small class="action-note">Compare official plans directly after sizing seat count and messaging usage.</small></div>'
 add('crm-pricing','Compare the base bill at two and three users. Annual seat prices and monthly account pricing are not interchangeable.',disclosure+linked_table(['Plan / billing basis','2 people / monthly equivalent','3 people / monthly equivalent','What’s outside the figure'],[['Pipedrive Lite / annual seats','$28','$42','No Growth email sync and sequence features'],['Pipedrive Growth / annual seats','$78','$117','Optional add-ons'],['HighLevel Starter / monthly account','$97','$97','Usage, setup and optional extras'],['HubSpot CRM Free','$0','Outside Free limit','Up to 2 users and 1,000 contacts'],['Zoho CRM Standard / annual seats','$28','$42','Free edition separately supports three users']],'USD base-plan illustrations')+"""<h2>What actually flips the bill?</h2><p>With two Growth seats the annual equivalent is $78 per month. With three it’s $117, or $20 above HighLevel’s monthly base. That $20 gap disappears if HighLevel adds $20 per month in usage and Growth needs no extras. This is a billing example, not a claim that either tier includes identical features.</p><p>Annual seat amounts assume a full year paid at the listed annual unit price. Check local currency, taxes and any one-time setup before purchase.</p>"""+pricing_actions+''.join(references(v) for v in products))
 add('pipedrive-alternatives','Healthier alternatives depend on why you’d leave Pipedrive. Keep the one thing you need each tool to do.',disclosure+f"""<h2>If the problem is three seats on a tight budget</h2><p>{pair(z)} Free lists three seats; {pair(hs)} Free lists two. Recreate your lead and deal steps on Free before depending on advanced automation. Keep Pipedrive if it already handles handoffs reliably and migration would cost more time than you can save.</p><h2>If the team follows up by SMS</h2><p>{pair(hl)} Starter lists two-way SMS plus Workflow Builder. Price usage, sending setup, separate tools it would replace and the number of client sub-accounts. A flat base isn’t a flat bill.</p><h2>If you’re just getting organized</h2><p>{pair(hs)} Free can cover basic contacts, deals and tasks. If a third login is already needed or there are more than 1,000 contacts, skip it as a free solution.</p>""")
 add('crm-for-service-businesses','Choose a CRM around the enquiry-to-booking handoff at a local service firm.',disclosure+f"""<h2>Start with the working week</h2><p>Take one fictional Tuesday enquiry. Record when it arrived, who should call back, which job type it is, and what should happen when the prospect replies. Confirm the next team member can find that information without a separate text.</p><h2>Shortlist around your weakest handoff</h2><p>For calls and quotations followed manually, consider {pair(pd)} for the shared pipeline. If follow-up regularly happens by text, consider {pair(hl)}, review <a href="{route('a2p-10dlc-guide',single)}">A2P 10DLC SMS registration fees</a>, and <a href="{route('highlevel-real-cost',single)}">model the sender setup and usage bill</a>. A two-person office can start evaluation with {pair(hs)} Free. Compare {pair(z)} Free when a third real login matters.</p><p>Before migrating, test weekend routing, opt-outs and permissions with dummy leads. There is no reason to collect real customer data for a software trial.</p>""")
 for v in products:
  slug='review-'+v['id'];title=v['name']+' review: plan fit, pricing and limits';desc=v['pitch']
  act=resolve_action(offers,v['id'],fallback_url=v['url'],fallback_label=f"Visit {v['name']} pricing",page_id=slug,cta_id='review-cta',production=production)
  hl_cost_btn=f'<a class="cta ghost" href="{route("highlevel-real-cost",single)}">Model real monthly cost</a><a class="cta ghost" href="{route("a2p-10dlc-guide",single)}">A2P 10DLC fees guide</a>' if v['id']=='highlevel' else ''
  secondary=f'<a class="cta ghost" href="{route("compare-crm-software",single)}">Compare four CRMs</a>{hl_cost_btn}'
  content=disclosure+f"""<div class="review-fact"><span class="monogram" aria-hidden="true">{v['mark']}</span><div><strong>{e(v['price'])}</strong><small>{e(v['basis'])}</small></div></div><p class="mini">Research-based plan review. No firsthand use, customer ratings, product benchmarks or earnings claims.</p><h2>Who should shortlist it?</h2><p>{e(v['reason'])}</p><h2>Where does the fit break?</h2><p>{e(v['risk'])} {e(v['limit'])}</p><h2>One practical test before you buy</h2><p>{e(v['test'])}</p>"""+action_panel(act,secondary)+references(v)+f'<p><a href="{route("compare-crm-software",single)}">Compare plan evidence across four CRMs</a> · <a href="{route("crm-pricing",single)}">See two- and three-rep pricing</a></p>'
  if single: content=content.replace('<h2>','<h3>').replace('</h2>','</h3>')
  articles[slug]=(title,desc,crm_page('Research-based software review',title,desc,content,single,slug))
 return articles

