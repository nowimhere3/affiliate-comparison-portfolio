"""Quality gates over built HTML. Genuine defects block. Editorial suggestions stay advisory.

Rule of thumb used throughout: a gate may block only when a reader, a platform policy or a stated project
rule is actually harmed. Style, length and taste are advisory and never stop a build.
"""
from __future__ import annotations

from datetime import date
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

TRUST_SLUGS = frozenset({"about", "method", "disclosure", "privacy", "contact", "terms", "index"})
DISCLOSURE_MARKERS = ("how we’re funded", "how we're funded", "affiliate", "commission", "sponsored")
EVIDENCE_BASIS_MARKERS = ("hands-on", "documentation", "source-checked", "vendor page", "help article", "checked ")
GUARANTEE_RE = re.compile(r"\b(guaranteed (?:approval|income|results|rankings?|savings)|risk[- ]free|you will earn|get rich)\b", re.I)
SUPERLATIVE_RE = re.compile(r"\b(cheapest|unbeatable|the best (?:crm|tool|platform)|#1|number one)\b", re.I)
DATE_RE = re.compile(
    r"(?:checked|verified|updated|modified)\b[^0-9A-Za-z]{0,6}"
    r"(\d{4}-\d{2}-\d{2}|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4})", re.I)
MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
ALLOWED_EMBED_HOSTS = frozenset({"www.youtube-nocookie.com", "www.youtube.com"})


def _to_iso(raw: str) -> str:
    raw = raw.strip()
    if re.match(r"\d{4}-\d{2}-\d{2}$", raw):
        return raw
    d, mon, y = raw.split()
    return f"{int(y):04d}-{MONTHS[mon[:3].lower()]:02d}-{int(d):02d}"


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lang = None
        self.h1 = 0
        self.h2 = 0
        self.title = ""
        self._in_title = False
        self.noindex = False
        self.canonical = False
        self.ld: list[str] = []
        self._in_ld = False
        self.text_parts: list[str] = []
        self._skip = 0
        self.links: list[dict] = []
        self.iframes: list[dict] = []
        self.imgs_no_alt = 0
        self.buttons_no_name = 0
        self._button: dict | None = None
        self.inputs_unlabelled = 0
        self.label_for: set[str] = set()
        self._label_depth = 0
        self.input_ids: list[tuple[str | None, bool]] = []
        self.structure = 0
        self.video_cards: list[dict] = []
        self._card: dict | None = None
        self._card_depth = 0
        self._cur_a: dict | None = None
        self.ids: set[str] = set()

    @property
    def text(self) -> str:
        return " ".join(self.text_parts)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "title":
            self._in_title = True
        elif tag in ("script", "style"):
            self._skip += 1
            if tag == "script" and a.get("type") == "application/ld+json":
                self._in_ld = True
        elif tag == "h1":
            self.h1 += 1
        elif tag == "h2":
            self.h2 += 1
        elif tag in ("table", "ul", "ol", "details"):
            self.structure += 1
        elif tag == "meta" and (a.get("name") or "").lower() == "robots" and "noindex" in (a.get("content") or "").lower():
            self.noindex = True
        elif tag == "link" and a.get("rel") == "canonical":
            self.canonical = True
        elif tag == "a" and a.get("href") is not None:
            self._cur_a = {"href": a["href"], "rel": a.get("rel") or "", "offset": len(self.text), "text": ""}
            self.links.append(self._cur_a)
            if self._card is not None:
                self._card["links"].append(a["href"])
        elif tag == "iframe":
            self.iframes.append({"src": a.get("src", ""), "loading": a.get("loading"), "title": a.get("title")})
        elif tag == "img" and a.get("alt") is None and a.get("role") != "presentation":
            self.imgs_no_alt += 1
        elif tag == "button":
            self._button = {"label": bool(a.get("aria-label")), "text": ""}
        elif tag == "label":
            self._label_depth += 1
            if a.get("for"):
                self.label_for.add(a["for"])
        elif tag == "input" and a.get("type") not in ("hidden", "submit", "button"):
            self.input_ids.append((a.get("id"), bool(a.get("aria-label") or a.get("aria-labelledby") or self._label_depth)))
        elif tag == "figure" and "video-card" in (a.get("class") or ""):
            self._card = {"id": a.get("data-yt-id"), "category": a.get("data-yt-category"), "links": [], "caption": False, "text": ""}
            self._card_depth = 1
            return
        if self._card is not None and tag == "figcaption":
            self._card["caption"] = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag in ("script", "style"):
            self._skip -= 1
            self._in_ld = False
        elif tag == "a":
            self._cur_a = None
        elif tag == "button" and self._button is not None:
            if not (self._button["label"] or self._button["text"].strip()):
                self.buttons_no_name += 1
            self._button = None
        elif tag == "label":
            self._label_depth = max(0, self._label_depth - 1)
        elif tag == "figure" and self._card is not None:
            self.video_cards.append(self._card)
            self._card = None

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._in_ld:
            self.ld.append(data)
            return
        if self._skip:
            return
        if data.strip():
            self.text_parts.append(data.strip())
            if self._cur_a is not None:
                self._cur_a["text"] += data
            if self._button is not None:
                self._button["text"] += data
            if self._card is not None:
                self._card["text"] += " " + data


def _defect(gate: str, file: str, detail: str) -> dict:
    return {"gate": gate, "file": file, "detail": detail}


def _title_tokens(t: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", t.lower()) if len(w) > 2}


def run_quality_gates(dist: Path, *, profile: dict | None = None, as_of_date: str | None = None) -> dict:
    """Run every gate over dist/*.html. Returns blocking defects and advisories separately."""
    dist = Path(dist)
    today = as_of_date or date.today().isoformat()
    blocking: list[dict] = []
    advisory: list[dict] = []
    pages: dict[str, _Page] = {}
    for f in sorted(dist.glob("*.html")):
        p = _Page()
        p.feed(f.read_text(encoding="utf-8"))
        pages[f.name] = p

    content_pages = {n: p for n, p in pages.items() if not n.startswith("embed-")}

    # Preview and indexing consistency.
    noindex_all = all(p.noindex and not p.canonical for p in content_pages.values()) if content_pages else True
    indexable_all = all((not p.noindex) and p.canonical for p in content_pages.values()) if content_pages else True
    if not noindex_all and not indexable_all:
        blocking.append(_defect("preview_noindex", "(site)", "Pages mix noindex and indexable states. A build must be wholly preview or wholly production."))
    robots = dist / "robots.txt"
    sitemap = dist / "sitemap.xml"
    if noindex_all:
        if robots.exists() and "Disallow: /" not in robots.read_text(encoding="utf-8"):
            blocking.append(_defect("preview_noindex", "robots.txt", "Preview pages are noindex but robots.txt does not disallow crawling."))
        if sitemap.exists():
            blocking.append(_defect("preview_noindex", "sitemap.xml", "A preview build must not publish a sitemap."))

    seen_titles: dict[str, str] = {}
    for name, p in pages.items():
        slug = name[:-5]
        embed = name.startswith("embed-")
        if not p.lang:
            blocking.append(_defect("accessibility_basics", name, "Missing <html lang>."))
        if p.imgs_no_alt:
            blocking.append(_defect("accessibility_basics", name, f"{p.imgs_no_alt} image(s) without alt text."))
        if p.buttons_no_name:
            blocking.append(_defect("accessibility_basics", name, f"{p.buttons_no_name} button(s) without an accessible name."))
        for iid, labelled in p.input_ids:
            if not labelled and not (iid and iid in p.label_for):
                advisory.append(_defect("accessibility_basics", name, f"Form control {iid or '(no id)'} has no visible label or aria-label."))
        if embed:
            continue
        if p.h1 != 1:
            blocking.append(_defect("accessibility_basics", name, f"Expected one h1, found {p.h1}."))

        text = p.text
        low = text.lower()
        if len(text) < 300:
            blocking.append(_defect("static_answer_present", name, "Almost no readable text without JavaScript."))

        # Commercial links and disclosure.
        commercial = [l for l in p.links if urlsplit(l["href"]).path.startswith("/go/") or "sponsored" in l["rel"]]
        for l in commercial:
            if "sponsored" not in l["rel"]:
                blocking.append(_defect("commercial_link_rel", name, f"Commercial link {l['href']} lacks rel=sponsored."))
        if commercial:
            first = min(l["offset"] for l in commercial)
            before = low[: max(first, 0)]
            if not any(m in before for m in DISCLOSURE_MARKERS):
                blocking.append(_defect("disclosure_before_commercial_link", name, "Commercial link appears before any disclosure."))

        # Videos.
        for fr in p.iframes:
            host = urlsplit(fr["src"]).netloc
            path = urlsplit(fr["src"]).path
            if host not in ALLOWED_EMBED_HOSTS or not path.startswith("/embed/"):
                blocking.append(_defect("video_embed_safety", name, f"Iframe source is not an official YouTube embed: {fr['src']}"))
            if not fr["title"]:
                blocking.append(_defect("video_embed_safety", name, "Embedded iframe has no title."))
            if fr["loading"] != "lazy":
                advisory.append(_defect("video_embed_safety", name, "Iframe is not lazy-loaded. Prefer a click-to-load card."))
        for card in p.video_cards:
            if not card["caption"] or not card["text"].strip():
                blocking.append(_defect("video_embed_safety", name, f"Video {card['id']} has no visible attribution."))
            if not any("youtube.com/watch" in h for h in card["links"]):
                blocking.append(_defect("video_embed_safety", name, f"Video {card['id']} has no working link without JavaScript."))
            if not card["category"]:
                blocking.append(_defect("video_embed_safety", name, f"Video {card['id']} has no category."))

        # Claims.
        dollars = len(re.findall(r"\$\d", text))
        external = [l for l in p.links if l["href"].startswith("https://")]
        if dollars >= 3 and not external:
            blocking.append(_defect("unsupported_claims", name, f"{dollars} price figures and no outbound source link."))
        for m in GUARANTEE_RE.finditer(text):
            blocking.append(_defect("misleading_commercial_claim", name, f"Guarantee or earnings language: {m.group(0)!r}."))
        for m in SUPERLATIVE_RE.finditer(text):
            advisory.append(_defect("misleading_commercial_claim", name, f"Superlative needs a stated basis: {m.group(0)!r}."))
        if dollars >= 3 and not any(k in low for k in EVIDENCE_BASIS_MARKERS):
            advisory.append(_defect("evidence_basis_statement", name, "Prices shown without saying how they were checked."))

        # Dates.
        modified = None
        for blob in p.ld:
            m = re.search(r'"dateModified":\s*"([^"]+)"', blob)
            if m:
                modified = m.group(1)[:10]
        visible = {_to_iso(m.group(1)) for m in DATE_RE.finditer(text)}
        for d in visible | ({modified} if modified else set()):
            if d > today:
                blocking.append(_defect("date_integrity", name, f"Date {d} is after the as-of date {today}."))
        if modified and visible and modified not in visible:
            blocking.append(_defect("date_integrity", name, f"Visible date(s) {sorted(visible)} differ from structured dateModified {modified}."))
        if dollars and not visible:
            advisory.append(_defect("date_integrity", name, "Prices shown without a visible checked date."))

        # Structure (advisory only, never length).
        if slug not in TRUST_SLUGS and (p.h2 < 3 or p.structure == 0):
            advisory.append(_defect("thin_or_unstructured", name, "Fewer than three sections or no table, list or disclosure block."))

        # Duplicate intent.
        key = re.sub(r"\W+", " ", p.title.lower()).strip()
        if key in seen_titles:
            blocking.append(_defect("duplicate_intent", name, f"Same title as {seen_titles[key]}."))
        seen_titles[key] = name

        # Links.
        for l in p.links:
            u = urlsplit(l["href"])
            if u.scheme or u.netloc or u.path.startswith("/go/") or l["href"].startswith(("mailto:", "tel:")):
                continue
            q = unquote(u.path)
            target_name = name if not q else q.lstrip("/")
            target = pages.get(target_name)
            if target is None:
                if not (dist / target_name).exists():
                    blocking.append(_defect("broken_links", name, f"Broken local link {l['href']}."))
                continue
            if u.fragment and u.fragment not in target.ids:
                blocking.append(_defect("broken_links", name, f"Missing anchor {l['href']}."))

    names = sorted(content_pages)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ta, tb = _title_tokens(pages[a].title), _title_tokens(pages[b].title)
            if ta and tb and len(ta & tb) / len(ta | tb) >= 0.8 and pages[a].title.strip() != pages[b].title.strip():
                advisory.append(_defect("duplicate_intent", f"{a} / {b}", "Titles are near-identical. Confirm the search intents differ."))

    if profile:
        for item in profile.get("content_inventory", []):
            checked = item.get("claims_checked_date")
            if checked and (date.fromisoformat(today) - date.fromisoformat(checked)).days > 90:
                advisory.append(_defect("stale_pricing", item["slug"], f"Claims last checked {checked}."))

    return {
        "pages_checked": len(pages),
        "blocking_defects": blocking,
        "advisory": advisory,
        "policy": "Blocking defects harm a reader, breach a platform policy or break a project rule. Advisories are editorial and never fail a build.",
    }
