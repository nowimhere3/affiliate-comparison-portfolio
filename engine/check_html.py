from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json, sys
root = Path(sys.argv[1]).resolve()
class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.ids = set(); self.links = []; self.title = False; self.h1 = 0; self.desc = False; self.ld=False; self.err = []
    def handle_starttag(self,t,attrs):
        a=dict(attrs)
        if t=='title': self.title=True
        if t=='h1': self.h1+=1
        if t=='meta' and a.get('name')=='description': self.desc=bool(a.get('content'))
        if t=='script' and a.get('type')=='application/ld+json': self.ld=True
        if (v:=a.get('id')):
            if v in self.ids: self.err.append('duplicate ID: '+v)
            self.ids.add(v)
        if t=='script' and a.get('src','').startswith(('https:', 'http:', '//')): self.err.append('external script')
        for k in ('href','src'):
            if (v:=a.get(k)): self.links.append((t,k,v))
pages = {}
for f in sorted(root.rglob('*.html')):
    p=Page(); p.feed(f.read_text(encoding='utf-8'))
    if f.name in ('Stack-Ledger.html', 'Cabin_Brief.html'):
        p.err.append('standalone review file must not be in dist')
    if not p.title or p.h1!=1 or not p.desc: p.err.append(f'title/H1/description {p.title}/{p.h1}/{p.desc}')
    pages[f]=p
assert (root/'index.html') in pages, 'index.html missing'
for f,p in pages.items():
    for t,kind,v in p.links:
        url=urlsplit(v)
        if url.scheme in ('javascript','http'):p.err.append(f'unsafe URL scheme: {v}')
        if url.scheme or url.netloc:continue
        q=unquote(url.path)
        target=f if not q else (root/q.strip('/') if q.startswith('/') else f.parent/q).resolve()
        if target.is_dir():target=target/'index.html'
        if not target.exists():p.err.append(f'missing local link: {v}')
        elif url.fragment and target in pages and unquote(url.fragment) not in pages[target].ids:
            p.err.append(f'missing fragment: {v}')
    print(f'{f.relative_to(root)}: {len(p.links)} links, {len(p.ids)} IDs; '+('; '.join(p.err) or 'OK'))
sys.exit(any(p.err for p in pages.values()))
