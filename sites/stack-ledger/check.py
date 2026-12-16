from pathlib import Path
import re,json
assert Path('dist/robots.txt').read_text(encoding='utf-8') == 'User-agent: *\nDisallow: /\n'
assert not Path('dist/sitemap.xml').exists()
assert not Path('dist/Stack-Ledger.html').exists()
for trust_slug in ['about','method','disclosure','privacy','contact']:
 assert Path('dist',trust_slug+'.html').exists(), trust_slug
assert Path('dist/embed-calculator.html').exists()
assert Path('dist/highlevel-real-cost.html').exists()
assert Path('dist/a2p-10dlc-guide.html').exists()
assert Path('dist/embed-highlevel-calculator.html').exists()
for path in [Path('Stack-Ledger.html'), *Path('dist').glob('*.html')]:
 s=path.read_text(encoding='utf-8')
 assert s.count('<h1>')==1
 assert '<meta name="robots" content="noindex,nofollow">' in s
 assert 'rel="canonical"' not in s
 assert 'href="/go/' not in s, f'unexpected /go/ link in preview {path}'
 assert not re.search(r'<a\b[^>]*\brel="[^"]*sponsored',s), f'unexpected sponsored link in preview {path}'
 if not path.name.startswith('embed-'):
  json.loads(re.search(r'<script type="application/ld\+json">(.+?)</script>',s).group(1))
 ids=re.findall(r' id="([^"]+)"',s); assert len(set(ids))==len(ids)
 for href in re.findall(r' href="([^"]+)"',s):
  if href.startswith('https://'):continue
  name,_,id=href.partition('#')
  target=(path.parent/name if name else path).read_text(encoding='utf-8')
  assert not id or f'id="{id}"' in target
 print('Pass:',path)

from html.parser import HTMLParser
class Rendered(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip=0
        self.text=[]
        self.links=[]
    def handle_starttag(self, tag, attrs):
        if tag in ('script','style'): self.skip+=1
        if tag=='a' and not self.skip: self.links.append(dict(attrs).get('href',''))
    def handle_endtag(self,tag):
        if tag in ('script','style'): self.skip-=1
    def handle_data(self,data):
        if not self.skip and data.strip(): self.text.append(data.strip())
def no_js(path, descriptions, links):
    doc=Rendered()
    doc.feed(Path(path).read_text(encoding='utf-8'))
    assert all(x in ' '.join(doc.text) for x in descriptions), path
    assert all(x in doc.links for x in links), path
no_js('dist/index.html',['Compare CRMs.','Four small-team jobs','Price your reporting setup.'],['best-crm-software.html','compare-crm-software.html','review-pipedrive.html'])
no_js('dist/compare-crm-software.html',['Not verified','Different plan','Conditional','Not included:','Check mailbox integration'],['review-zoho-crm.html','review-highlevel.html','review-hubspot.html','review-pipedrive.html'])
no_js('dist/review-pipedrive.html',['Who should shortlist it?','Where does the fit break?','One practical test before you buy'],['https://www.pipedrive.com/en/pricing'])
for slug in ['dashthis-vs-agencyanalytics','highlevel-vs-pipedrive','systeme-io-vs-highlevel']:
    html=Path('dist',slug+'.html').read_text(encoding='utf-8')
    assert 'How we’re funded:' in html.split('<h2 class="question">',1)[0], slug
no_js('dist/highlevel-real-cost.html',['Starter ($97)','Unlimited ($297)','Agency Pro ($497)','A2P 10DLC','When HighLevel is NOT the best choice','HighLevel 14-day trial evaluation checklist'],['review-highlevel.html','highlevel-vs-pipedrive.html','systeme-io-vs-highlevel.html','a2p-10dlc-guide.html'])
no_js('dist/a2p-10dlc-guide.html',['A2P 10DLC','Sole Proprietor Brand','Standard Campaign','When to skip A2P 10DLC entirely'],['highlevel-real-cost.html','review-highlevel.html','crm-for-service-businesses.html'])
assert 'How we’re funded:' in Path('dist/a2p-10dlc-guide.html').read_text(encoding='utf-8')
print('Core comparison and review evidence present as HTML without JavaScript')
