"""Shared Trust & Transparency page definitions for both publications.

Enforces strict separation of documentation research vs. hands-on testing,
accurate privacy disclosures, and explicit flags for founder-supplied details
without inventing fake names, credentials, emails, or legal entities.
"""
from __future__ import annotations

from html import escape

TRUST_SLUGS = ("about", "method", "disclosure", "privacy", "contact")


def trust_nav_links(single: bool = False) -> list[tuple[str, str]]:
    labels = {
        "about": "About",
        "method": "Method",
        "disclosure": "Disclosure",
        "privacy": "Privacy",
        "contact": "Contact",
    }
    return [(("#trust-" + s) if single else (s + ".html"), labels[s]) for s in TRUST_SLUGS]


def build_trust_pages(
    *,
    site_name: str,
    focus: str,
    checked_date: str,
    research_note: str,
    commercial_note: str,
    calculator_privacy_note: str,
    single: bool = False,
) -> dict[str, tuple[str, str, str]]:
    """Return {slug: (title, description, html_body)} for the 5 trust pages."""
    home = "#" if single else "index.html"
    pending_box = (
        '<aside class="note"><strong>Pending founder launch input:</strong> '
        'Before switching this site from preview to public indexing, the founder must supply '
        'the real publisher/editor name, contact address, and legal jurisdiction. '
        'No placeholder persona or unverified address is published here.</aside>'
    )

    pages: dict[str, tuple[str, str, str]] = {}

    pages["about"] = (
        f"About {site_name}",
        f"Editorial purpose, scope, and independence standards for {site_name}.",
        f"""<p class="eyebrow">Trust &amp; transparency / About</p>
<h1>About {escape(site_name)}</h1>
<p class="lead">{escape(focus)}</p>
{pending_box}
<h2>What we publish</h2>
<p>Every guide, matrix, and calculator on {escape(site_name)} models a specific buyer decision using primary vendor or provider documentation checked on {escape(checked_date)}. We highlight upgrade cliffs, usage charges, seat math, and situations where staying with your current option is cheaper or safer.</p>
<h2>Editorial independence</h2>
<p>Recommendations and calculator outputs are governed strictly by documented product rules and buyer constraints. Affiliate availability or commission terms never alter rankings, comparison tables, or calculator results.</p>
<p><a href="{home}">Back to {escape(site_name)} home</a> · <a href="{('#trust-method' if single else 'method.html')}">Read our editorial methodology</a></p>""",
    )

    pages["method"] = (
        f"Editorial methodology | {site_name}",
        f"How {site_name} researches, verifies, and updates comparisons and calculators.",
        f"""<p class="eyebrow">Trust &amp; transparency / Methodology</p>
<h1>How we research and verify</h1>
<p class="lead">Every figure and comparison cell traces back to primary vendor documentation and an explicit evidence state.</p>
<h2>Documentation-based research vs. hands-on testing</h2>
<p>{escape(research_note)} We never present documentation-derived plan analysis as firsthand product testing, user satisfaction scores, or independent safety certification.</p>
<h2>Evidence states and updates</h2>
<ul>
<li><strong>Primary-source verification:</strong> Plan prices, limits, and terms are checked directly against official vendor or provider pages (latest review: {escape(checked_date)}).</li>
<li><strong>Explicit unknowns:</strong> When official materials do not establish a feature or condition, we mark it <em>Not verified</em>, <em>Conditional</em>, or <em>Not stated in source</em> rather than guessing.</li>
<li><strong>No pay-for-placement:</strong> Outbound commercial links (when active in production) are isolated from editorial selection logic.</li>
</ul>
<p><a href="{('#trust-disclosure' if single else 'disclosure.html')}">Read our affiliate disclosure</a> · <a href="{home}">Return home</a></p>""",
    )

    pages["disclosure"] = (
        f"Affiliate disclosure | {site_name}",
        f"How {site_name} is funded and how outbound referral links are handled.",
        f"""<p class="eyebrow">Trust &amp; transparency / Disclosure</p>
<h1>Affiliate disclosure</h1>
<p class="lead">{escape(commercial_note)}</p>
<h2>How referral links work</h2>
<ul>
<li><strong>No cost to readers:</strong> If you use an active referral link or partner code and later purchase or book, we may earn a commission from the provider at no extra cost to you.</li>
<li><strong>Preview vs. production links:</strong> In non-indexed preview editions, links go directly to official vendor or provider informational pages without referral tracking. In approved production builds, eligible commercial links are clearly disclosed before the link and marked with <code>rel="sponsored nofollow"</code>.</li>
<li><strong>Editorial separation:</strong> Including or excluding a partner program does not change comparison verdicts, calculator formulas, or warnings about hidden fees and limitations.</li>
</ul>
<p><a href="{('#trust-method' if single else 'method.html')}">Editorial methodology</a> · <a href="{home}">Return home</a></p>""",
    )

    pages["privacy"] = (
        f"Privacy policy | {site_name}",
        f"Data handling, zero-cookie calculators, and outbound click logging for {site_name}.",
        f"""<p class="eyebrow">Trust &amp; transparency / Privacy</p>
<h1>Privacy policy</h1>
<p class="lead">Minimal data collection by design: no third-party analytics, no advertising pixels, and no client-side tracking cookies.</p>
{pending_box}
<h2>Interactive calculators and worksheets</h2>
<p>{escape(calculator_privacy_note)} Shared scenario links encode inputs only in the URL parameters you choose to copy.</p>
<h2>Cookies and third-party scripts</h2>
<p>{escape(site_name)} does not set tracking cookies or load third-party analytics scripts. When you follow an outbound link to a software vendor, aviation provider, or partner platform, that external website operates under its own privacy and cookie policies.</p>
<h2>First-party outbound link logging (production only)</h2>
<p>When production referral redirects (<code>/go/</code>) are enabled, the redirect handler records only minimal non-personal event metadata (timestamp, destination offer ID, originating page ID, and button placement) to measure link health and aggregate conversion performance. The application does not store raw visitor IP addresses or personal contact details in click logs. Standard web hosting or CDN infrastructure may maintain temporary operational access logs under the host provider's security policies.</p>
<p><a href="{('#trust-contact' if single else 'contact.html')}">Contact &amp; corrections</a> · <a href="{home}">Return home</a></p>""",
    )

    pages["contact"] = (
        f"Contact and corrections | {site_name}",
        f"How to report pricing changes, factual corrections, or partnership inquiries for {site_name}.",
        f"""<p class="eyebrow">Trust &amp; transparency / Contact</p>
<h1>Contact and factual corrections</h1>
<p class="lead">Report outdated pricing, plan limit changes, broken citations, or compliance questions.</p>
{pending_box}
<h2>Before reaching out</h2>
<ul>
<li><strong>Factual or pricing corrections:</strong> Include the page URL, the specific claim, and a link to the official vendor or provider documentation page.</li>
<li><strong>Affiliate compliance &amp; disclosures:</strong> Questions regarding referral terms or disclosure wording are reviewed directly against program agreements.</li>
<li><strong>Founder contact channel:</strong> <em>[Pending founder configuration: publish verified editorial email address or contact route before production launch.]</em></li>
</ul>
<p><a href="{('#trust-about' if single else 'about.html')}">About {escape(site_name)}</a> · <a href="{home}">Return home</a></p>""",
    )

    return pages


def render_robots_txt(origin: str = "", *, allow_indexing: bool = False) -> str:
    """Return conservative robots.txt keeping indexing off until explicitly authorized.

    When authorized (origin set and allow_indexing=True), permits traditional search
    engines and search-retrieval bots while disallowing /go/ redirect endpoints and
    uncompensated model-training scrapers.
    """
    if not origin:
        return "User-agent: *\nDisallow: /\n"
    if not allow_indexing:
        return (
            "# Pre-authorization production build (indexing disabled)\n"
            "User-agent: *\nDisallow: /\n"
        )

    return (
        "User-agent: GPTBot\nDisallow: /\n\n"
        "User-agent: ClaudeBot\nDisallow: /\n\n"
        "User-agent: Google-Extended\nDisallow: /\n\n"
        "User-agent: CCBot\nDisallow: /\n\n"
        "User-agent: OAI-SearchBot\nAllow: /\nDisallow: /go/\n\n"
        "User-agent: Claude-SearchBot\nAllow: /\nDisallow: /go/\n\n"
        "User-agent: PerplexityBot\nAllow: /\nDisallow: /go/\n\n"
        "User-agent: *\nAllow: /\nDisallow: /go/\n"
        f"Sitemap: {origin.rstrip('/')}/sitemap.xml\n"
    )
