from pathlib import Path
import re,json
assert Path('dist/robots.txt').read_text() == 'User-agent: *\nDisallow: /\n'
assert not Path('dist/sitemap.xml').exists()
for path in [Path('Stack-Ledger.html'), *Path('dist').glob('*.html')]:
 s=path.read_text()
 assert s.count('<h1>')==1
 assert '<meta name="robots" content="noindex,nofollow">' in s
 assert 'rel="canonical"' not in s
 json.loads(re.search(r'<script type="application/ld\+json">(.+?)</script>',s).group(1))
 ids=re.findall(r' id="([^"]+)"',s); assert len(set(ids))==len(ids)
 for href in re.findall(r' href="([^"]+)"',s):
  if href.startswith('https://'):continue
  name,_,id=href.partition('#')
  target=(path.parent/name if name else path).read_text()
  assert not id or f'id="{id}"' in target
 print('Pass:',path)

