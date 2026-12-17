#!/usr/bin/env python3
"""Static site generator for the AI Papers Digest.

Reads JSON truth-sources in data/ and emits a fully static site into dist/.
No third-party dependencies. Every generated page includes:
  - arXiv original link
  - code link
  - citation count + statistics date
  - "interpretation is a popular-science reference; the original paper prevails" disclaimer
"""
import html
import json
import os
import shutil
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DIST = ROOT / "dist"
# Absolute origin for canonical/sitemap/robots. Internal links are root-absolute
# canonical (extensionless) addresses, never relative or .html.
SITE_URL = os.environ.get("SITE_URL", "https://ai-papers.x-f.ai").rstrip("/")
def _stats_date():
    """Citation statistics date, derived from the data itself.

    Fetch scripts stamp each record with `stats_retrieved` (the day its
    OpenAlex citation count was pulled). The site shows the newest stamp.
    Records fetched before stamping existed fall back to the original
    2026-12-10 pull, so the date only moves when data is actually refreshed.
    """
    stamps = []
    for name in ("recent_verified.json", "classics_verified.json"):
        try:
            recs = json.loads((DATA / name).read_text(encoding="utf-8"))
        except Exception:
            continue
        stamps += [r["stats_retrieved"] for r in recs if r.get("stats_retrieved")]
    return max(stamps) if stamps else "2026-12-10"


SITE = {
    "name": "AI Papers Digest",
    "tagline": "Ten papers worth your time, every week.",
    "base": "",  # root-absolute canonical links
    "stats_date": _stats_date(),
    "source": "OpenAlex",
}
DISCLAIMER = ("Interpretation is a popular-science reference only — the original paper prevails. "
              "Citation counts from OpenAlex, retrieved {date}.")


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def esc(s):
    return html.escape(str(s) if s is not None else "")


def arxiv_url(aid):
    return f"https://arxiv.org/abs/{aid}"


def code_url(p):
    """Best-effort code link: curated > HF github_repo > PwC search by arxiv id."""
    return (
        p.get("code_url")
        or p.get("github_repo")
        or f"https://paperswithcode.com/search?q_meta=&q_type=&q={p['arxiv_id']}"
    )


def authors_str(p, limit=6):
    a = p.get("arxiv", {}).get("authors") or p.get("hf_authors") or []
    if not a:
        return "Authors unavailable"
    s = ", ".join(a[:limit])
    if len(a) > limit:
        s += f", et al. ({len(a)} authors)"
    return s


def title_of(p):
    return (p.get("arxiv") or {}).get("title") or p.get("hf_title") or p.get("title") or p.get("arxiv_id")


def published_of(p):
    return (p.get("arxiv") or {}).get("published") or p.get("hf_published") or p.get("published_date") or ""


def citations_of(p):
    oa = p.get("openalex") or {}
    c = oa.get("citation_count")
    return c


def topic_name(slug, topics):
    for t in topics:
        if t["slug"] == slug:
            return t["name"]
    return slug.replace("-", " ").title()


def markdown_inline(text):
    """Minimal inline formatting: escape then handle **bold** and `code`."""
    if not text:
        return ""
    s = esc(text)
    import re
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    return s


def page_shell(title, body, active=None, path=None):
    # Shared navigation uses root-absolute canonical addresses only.
    # Relative hrefs resolved against inner pages (e.g. /weekly/weekly/...)
    # and 404'd; extensionless paths are the final served addresses.
    nav = [
        ("Home", "/"),
        ("Weekly Top 10", "/weekly/"),
        ("Classics", "/classics/"),
        ("Topics", "/topics/"),
        ("About", "/about"),
    ]
    nav_html = "\n".join(
        f'<a href="{href}" class="nav-link{" active" if active == label else ""}">{label}</a>'
        for label, href in nav
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · {SITE['name']}</title>
<meta name="description" content="{esc(SITE['tagline'])}">
{f'<link rel="canonical" href="{esc(SITE_URL + path)}">' if path else ''}
<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@graph":[{"@type":"WebSite","name":SITE["name"],"url":SITE_URL+"/","description":SITE["tagline"],"dateModified":date.today().isoformat()},{"@type":"Dataset","name":"AI Papers Digest curated paper selection","description":"Weekly curated AI papers with citation counts from OpenAlex; interpretations are a popular-science reference, the original paper prevails.","url":SITE_URL+"/","dateModified":SITE["stats_date"],"creator":{"@type":"Organization","name":"AI Papers Digest"},"isAccessibleForFree":True}]})}</script>
<link rel="stylesheet" href="/assets/style.css">
</head>
<body>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="/"><span class="brand-mark">◉</span> {SITE['name']}</a>
    <nav class="nav">{nav_html}</nav>
  </div>
</header>
<main class="wrap">
{body}
</main>
<footer class="site-footer">
  <div class="wrap">
    <p>{SITE['name']} — curated paper reading, not a full arXiv mirror.</p>
    <p class="muted">Interpretations are a popular-science reference; always consult the original paper. © 2026</p>
    <p><a href="/about">About</a> · <a href="/privacy/">Privacy</a> · <a href="/contact/">Contact</a></p>
  </div>
</footer>
<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{{"token": "fb65e6765cc14681ae58536ad2ee1f9e"}}'></script>
</body>
</html>
"""


def paper_card(p, topics, issue=False):
    title = title_of(p)
    aid = p["arxiv_id"]
    cites = citations_of(p)
    cite_txt = f"{cites:,} citations" if isinstance(cites, int) else "citations n/a"
    up = p.get("upvotes")
    up_html = f'<span class="badge">▲ {up} HF upvotes</span>' if up else ""
    topic = p.get("topic")
    topic_html = f'<span class="badge badge-topic">{esc(topic_name(topic, topics))}</span>' if topic else ""
    tldr = markdown_inline(p.get("tldr"))
    why = markdown_inline(p.get("why_it_matters"))
    href = f"/papers/{aid}"
    return f"""<article class="paper-card">
  <div class="card-top">
    <span class="arxiv-id">arXiv:{esc(aid)}</span>
    <div class="badges">{topic_html}{up_html}</div>
  </div>
  <h3><a href="{href}">{esc(title)}</a></h3>
  <p class="authors">{esc(authors_str(p))}</p>
  <p class="tldr">{tldr}</p>
  {f'<p class="why"><strong>Why read it:</strong> {why}</p>' if why else ''}
  <div class="card-foot">
    <span class="cite">{esc(cite_txt)} <span class="muted">· OpenAlex {SITE['stats_date']}</span></span>
    <a class="read" href="{href}">Read →</a>
  </div>
</article>"""


def paper_page(p, topics):
    title = title_of(p)
    aid = p["arxiv_id"]
    cites = citations_of(p)
    cite_txt = f"{cites:,}" if isinstance(cites, int) else "n/a"
    tldr = p.get("tldr") or ""
    why = p.get("why_it_matters") or ""
    findings = p.get("key_findings") or []
    findings_html = "\n".join(f"<li>{markdown_inline(f)}</li>" for f in findings) or "<li>See original paper for key results.</li>"
    topic = p.get("topic")
    topic_html = f'<a class="badge badge-topic" href="/topics/{esc(topic)}">{esc(topic_name(topic, topics))}</a>' if topic else ""
    up = p.get("upvotes")
    up_html = f'<span class="badge">▲ {up} HF upvotes</span>' if up else ""
    tldr_html = "\n".join(f"<p>{markdown_inline(line)}</p>" for line in tldr.split("\n") if line.strip())
    why_html = markdown_inline(why)
    disclaimer = DISCLAIMER.format(date=SITE["stats_date"])
    codelink = code_url(p)
    return page_shell(title, f"""<nav class="crumbs"><a href="/">Home</a> / <a href="/classics/">Papers</a> / arXiv:{esc(aid)}</nav>
<article class="paper-detail">
  <div class="detail-head">
    <span class="arxiv-id">arXiv:{esc(aid)}</span>
    <div class="badges">{topic_html}{up_html}</div>
    <h1>{esc(title)}</h1>
    <p class="authors">{esc(authors_str(p))}</p>
    <p class="meta">Published {esc(published_of(p))} · <span class="cite">{cite_txt} citations</span>
      <span class="muted">(OpenAlex, retrieved {SITE['stats_date']})</span></p>
  </div>

  <section class="prose">
    <h2>TL;DR</h2>
    {tldr_html or '<p>See original paper.</p>'}

    <h2>Why it matters</h2>
    <p class="why">{why_html or 'See original paper.'}</p>

    <h2>Key findings</h2>
    <ul class="findings">{findings_html}</ul>
  </section>

  <aside class="links-box">
    <h3>Links</h3>
    <a class="btn btn-primary" href="{esc(arxiv_url(aid))}" target="_blank" rel="noopener">arXiv original paper ↗</a>
    <a class="btn" href="{esc(codelink)}" target="_blank" rel="noopener">Code / implementation ↗</a>
    <p class="disclaimer">{esc(disclaimer)}</p>
  </aside>
</article>""", path=f"/papers/{aid}")


def not_found_page():
    """Custom 404 page. Cloudflare Pages serves this with HTTP 404 for unknown paths.
    Uses the same page_shell/classes as every other page so styling is identical.
    """
    return page_shell("Page Not Found", f"""<nav class="crumbs"><a href="/">Home</a> / 404</nav>
<section class="prose not-found">
  <h1>404 — Page not found</h1>
  <p>That page doesn't exist, or it has moved. The address may be misspelled, or the paper may no longer be in this week's digest.</p>
  <p>Try the homepage, this week's top 10, or browse the classics.</p>
  <p class="hero-actions"><a class="btn btn-primary" href="/">← Back to home</a>
  <a class="btn" href="/weekly/">This week's top 10</a>
  <a class="btn" href="/classics/">50 classic papers</a></p>
</section>""")


def main():
    # idempotent clean rebuild
    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "assets").mkdir(parents=True)
    (DIST / "papers" / "classics").mkdir(parents=True)
    (DIST / "weekly").mkdir(parents=True)
    (DIST / "topics").mkdir(parents=True)

    shutil.copy(DATA / "style.css", DIST / "assets" / "style.css")

    topics = load("topics.json")
    curated = {}
    if (DATA / "curated.json").exists():
        curated.update(load("curated.json"))
    if (DATA / "recent_curated.json").exists():
        curated.update(load("recent_curated.json"))
    classics = load("classics_verified.json")
    recent = load("recent_verified.json")

    # merge curated interpretations into records
    def enrich(p):
        c = curated.get(p["arxiv_id"], {})
        m = dict(p)
        for k in ("tldr", "why_it_matters", "key_findings", "code_url", "topic"):
            if k in c and c[k]:
                m[k] = c[k]
        return m

    classics = [enrich(p) for p in classics if p.get("verified")]
    recent = [enrich(p) for p in recent if p.get("verified")]

    # limit classics to 50 by citation count (real, verifiable ranking)
    classics_sorted = sorted(
        classics,
        key=lambda p: (p.get("openalex") or {}).get("citation_count") or 0,
        reverse=True,
    )[:50]

    # ---------- paper detail pages ----------
    all_papers = []
    for p in classics_sorted:
        p = dict(p); p["topic"] = p.get("topic") or "llm-reasoning"
        all_papers.append(p)
        (DIST / "papers" / f"{p['arxiv_id']}.html").write_text(
            paper_page(p, topics), encoding="utf-8")
    for p in recent:
        p = dict(p); p["topic"] = p.get("topic") or infer_topic(p)
        all_papers.append(p)
        (DIST / "papers" / f"{p['arxiv_id']}.html").write_text(
            paper_page(p, topics), encoding="utf-8")

    # ---------- classics index ----------
    # Keep the original /papers/classics/ page byte-for-byte stable for existing
    # links, and also publish the canonical /classics/ alias requested by users.
    cards = "\n".join(paper_card(p, topics) for p in classics_sorted)
    classics_index = page_shell("Classic Papers", f"""<nav class="crumbs"><a href="/">Home</a> / Classics</nav>
<header class="page-head"><h1>50 Classic Papers</h1>
<p>Landmark papers that shaped modern AI, ranked by real citation counts. Every entry links to the arXiv original and its code.</p></header>
<div class="card-grid">{cards}</div>""", active="Classics", path="/classics/")
    (DIST / "papers" / "classics" / "index.html").write_text(classics_index, encoding="utf-8")
    (DIST / "classics").mkdir(parents=True, exist_ok=True)
    (DIST / "classics" / "index.html").write_text(classics_index, encoding="utf-8")

    # ---------- weekly issues ----------
    issues = {}
    for p in recent:
        issues.setdefault(p.get("week", 1), []).append(p)

    def issue_window(wi):
        """HF Daily Papers fetch window recorded on the issue's records.

        Only issues fetched with window recording carry it (Issue 5 onward);
        older seeded issues return None and are described without dates
        rather than with invented ones.
        """
        for p in issues.get(wi, []):
            w = p.get("issue_window")
            if w and len(w) == 2:
                return w
        return None

    def window_text(wi):
        w = issue_window(wi)
        return f" featured on Hugging Face Daily Papers from {w[0]} to {w[1]}" if w else ""
    for wi in sorted(issues):
        ps = sorted(issues[wi], key=lambda x: -x.get("upvotes", 0))
        cards = "\n".join(paper_card(p, topics, issue=True) for p in ps)
        (DIST / "weekly" / f"issue-{wi}.html").write_text(
            page_shell(f"Weekly Top 10 · Issue {wi}", f"""<nav class="crumbs"><a href="/">Home</a> / <a href="/weekly/">Weekly</a> / Issue {wi}</nav>
<header class="page-head"><h1>Weekly Top 10 · Issue {wi}</h1>
<p>Ten papers{window_text(wi)}, ranked by Hugging Face Daily Papers upvotes (highest first), then human-reviewed for a one-line "why read it".</p></header>
<div class="card-grid">{cards}</div>""", active="Weekly Top 10", path=f"/weekly/issue-{wi}"), encoding="utf-8")

    # weekly index = hot ranking across latest issue
    latest = max(issues) if issues else 1
    hot = sorted(issues.get(latest, []), key=lambda x: -x.get("upvotes", 0))
    hot_rows = "\n".join(
        f'<tr><td class="rank">{i}</td><td><a href="/papers/{esc(p["arxiv_id"])}">{esc(title_of(p))}</a></td>'
        f'<td class="num">▲ {p.get("upvotes",0)}</td><td class="num">{citations_of(p) if isinstance(citations_of(p),int) else "n/a"}</td></tr>'
        for i, p in enumerate(hot, 1))
    (DIST / "weekly" / "index.html").write_text(
        page_shell("Weekly Top 10", f"""<nav class="crumbs"><a href="/">Home</a> / Weekly</nav>
<header class="page-head"><h1>Weekly Top 10 &amp; Hot Ranking</h1>
<p>The latest weekly issue only, ranked by community upvotes. Not a full arXiv dump, and not the homepage editor's picks, which span all issues.</p></header>
<section class="prose"><h2>Issue {latest} — this week's ranking</h2>
<p>Statistical window: papers{window_text(latest)}. Ranking basis: Hugging Face Daily Papers upvotes, highest first (▲ column). Citation counts (OpenAlex, retrieved {SITE['stats_date']}) are shown for reference and do not affect the order.</p>
<table class="rank-table"><thead><tr><th>#</th><th>Paper</th><th>HF ▲</th><th>Citations</th></tr></thead>
<tbody>{hot_rows}</tbody></table>
<p><a href="/weekly/issue-{latest}">View full issue →</a></p></section>""", active="Weekly Top 10", path="/weekly/"), encoding="utf-8")

    # ---------- topic pages ----------
    for t in topics:
        ps = [p for p in all_papers if p.get("topic") == t["slug"]]
        cards = "\n".join(paper_card(p, topics) for p in ps)
        (DIST / "topics" / f"{t['slug']}.html").write_text(
            page_shell(t["name"], f"""<nav class="crumbs"><a href="/">Home</a> / <a href="/topics/">Topics</a> / {esc(t['name'])}</nav>
<header class="page-head"><span class="topic-icon">{esc(t['icon'])}</span><h1>{esc(t['name'])}</h1><p>{esc(t['description'])}</p></header>
<div class="card-grid">{cards}</div>""", active="Topics", path=f"/topics/{t['slug']}"), encoding="utf-8")

    topic_cards = "\n".join(
        f'<a class="topic-card" href="/topics/{esc(t["slug"])}"><span class="topic-icon">{esc(t["icon"])}</span>'
        f'<h3>{esc(t["name"])}</h3><p>{esc(t["description"])}</p></a>' for t in topics)
    (DIST / "topics" / "index.html").write_text(
        page_shell("Topics", f"""<nav class="crumbs"><a href="/">Home</a> / Topics</nav>
<header class="page-head"><h1>Browse by Topic</h1><p>Eight themes, from agents to efficiency.</p></header>
<div class="topic-grid">{topic_cards}</div>""", active="Topics", path="/topics/"), encoding="utf-8")

    # ---------- home ----------
    featured = sorted(recent, key=lambda x: -x.get("upvotes", 0))[:10]
    feat_cards = "\n".join(paper_card(p, topics) for p in featured)
    (DIST / "index.html").write_text(
        page_shell("Home", f"""<section class="hero">
  <h1>{esc(SITE['tagline'])}</h1>
  <p>A weekly curated digest of AI papers. Each week we pick ten papers worth your time, explain them in plain English, and link to the original paper and code. No arXiv dump — just editorial selection with a stated reason.</p>
  <div class="hero-actions"><a class="btn btn-primary" href="/weekly/">This week's top 10 →</a>
  <a class="btn" href="/classics/">50 classic papers</a></div>
</section>
<section class="section"><header class="section-head"><h2>Editor's picks</h2><a href="/weekly/">All issues →</a></header>
<p class="section-note">Editorial selection across Issues 1–{latest}: the ten most-upvoted papers on Hugging Face Daily Papers from all issues so far, each human-reviewed with a "why read it" note. This is a cross-issue shortlist, not this week's ranking — for the latest issue alone, see the <a href="/weekly/">Weekly Top 10</a>. Data updated {SITE['stats_date']} (citation counts retrieved from OpenAlex on that date).</p>
<div class="card-grid">{feat_cards}</div></section>
<section class="section"><header class="section-head"><h2>Explore topics</h2><a href="/topics/">All topics →</a></header>
<div class="topic-grid compact">{''.join(f'<a class="topic-card" href="/topics/{esc(t["slug"])}"><span class="topic-icon">{esc(t["icon"])}</span><h3>{esc(t["name"])}</h3></a>' for t in topics)}</div></section>""", active="Home", path="/"), encoding="utf-8")

    # ---------- about ----------
    (DIST / "about.html").write_text(
        page_shell("About", f"""<nav class="crumbs"><a href="/">Home</a> / About</nav>
<section class="prose"><h1>About {SITE['name']}</h1>
<p>We publish one issue per week: ten AI papers selected for real community signal (Hugging Face Daily Papers upvotes, citation growth from OpenAlex) and reviewed by a human who writes a one-line reason each paper is worth reading. If we can't write that line, the paper doesn't make the issue.</p>
<h2>How we handle facts</h2>
<p>Numbers — citation counts, parameter counts, accuracy figures — are taken from the cited source and never invented. Citation counts come from OpenAlex, retrieved {SITE['stats_date']}. Every paper page links to the arXiv original and to code, and carries a disclaimer: interpretations are a popular-science reference; the original paper prevails.</p>
<h2>What this is not</h2>
<p>This is not a full mirror of arXiv. It is an editorial digest: structured summaries plus links, not full-text reprints.</p>
<h2>Contact</h2>
<p>Questions or corrections? Email <a href="mailto:ai-papers@x-f.ai">ai-papers@x-f.ai</a>.</p>
<h2>Privacy</h2>
<p>We use Cloudflare Web Analytics for anonymous, aggregate visit statistics. It does not use cookies and does not track individual visitors.</p></section>""", active="About", path="/about"), encoding="utf-8")

    # ---------- privacy & contact ----------
    (DIST / "privacy").mkdir(parents=True, exist_ok=True)
    (DIST / "privacy" / "index.html").write_text(
        page_shell("Privacy", f"""<nav class="crumbs"><a href="/">Home</a> / Privacy</nav>
<section class="prose"><h1>Privacy</h1>
<p>{SITE['name']} is a static site. We do not require accounts and do not collect names, email addresses or payment details from visitors.</p>
<h2>Analytics</h2>
<p>We use Cloudflare Web Analytics for anonymous, aggregate visit statistics (page views, referrers, country-level geography). It does not use cookies and does not track individual visitors across sites.</p>
<h2>External links</h2>
<p>Paper pages link to arXiv, code repositories and other external sites, which have their own privacy policies.</p>
<h2>Contact</h2>
<p>Privacy questions: <a href="mailto:ai-papers@x-f.ai">ai-papers@x-f.ai</a>.</p></section>""", path="/privacy/"), encoding="utf-8")
    (DIST / "contact").mkdir(parents=True, exist_ok=True)
    (DIST / "contact" / "index.html").write_text(
        page_shell("Contact", f"""<nav class="crumbs"><a href="/">Home</a> / Contact</nav>
<section class="prose"><h1>Contact</h1>
<p>Questions, corrections or paper suggestions? Email <a href="mailto:ai-papers@x-f.ai">ai-papers@x-f.ai</a>.</p>
<p>Citation counts come from OpenAlex (retrieved {SITE['stats_date']}); interpretations are a popular-science reference and the original paper prevails.</p></section>""", path="/contact/"), encoding="utf-8")

    # ---------- llms.txt ----------
    (DIST / "llms.txt").write_text(f"""# {SITE['name']}

> {SITE['tagline']} A weekly curated digest of AI papers: ten papers per issue, selected by Hugging Face Daily Papers upvotes and human review, plus 50 classic papers ranked by citation count.

## Data sources
- Paper metadata and originals: arXiv (each paper page links to the arXiv original).
- Citation counts: OpenAlex, retrieved {SITE['stats_date']}.
- Community signal: Hugging Face Daily Papers upvotes.

## Citation guidance
- Interpretations (TL;DR, why it matters, key findings) are a popular-science reference only; always cite the original paper for claims.
- Citation counts are OpenAlex figures as of {SITE['stats_date']}, not live counts.

## Key pages
- Home: {SITE_URL}/
- Weekly Top 10: {SITE_URL}/weekly/
- 50 classic papers: {SITE_URL}/classics/
- Topics: {SITE_URL}/topics/
- About: {SITE_URL}/about
- Privacy: {SITE_URL}/privacy/
- Contact: {SITE_URL}/contact/
- Sitemap: {SITE_URL}/sitemap.xml
""", encoding="utf-8")

    # ---------- custom 404 (Pages serves this with HTTP 404 for unknown paths) ----------
    (DIST / "404.html").write_text(not_found_page(), encoding="utf-8")

    # ---------- sitemap & robots ----------
    urls = []
    for p in DIST.rglob("*.html"):
        rel = p.relative_to(DIST).as_posix()
        if rel == "404.html":  # error page must not be indexed
            continue
        if rel == "papers/classics/index.html":
            # /classics/ is the canonical index; avoid duplicate sitemap entries.
            continue
        if rel == "index.html":
            urls.append("/")
        elif rel.endswith("/index.html"):
            urls.append("/" + rel[:-11] + "/")
        else:
            # Final served address is extensionless (Cloudflare Pages
            # redirects .html -> extensionless); sitemap must list the
            # final address, matching canonical and internal links.
            urls.append("/" + rel[:-len(".html")])
    urls = sorted(set(urls))
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + \
         "".join(f"  <url><loc>{esc(SITE_URL + u)}</loc></url>\n" for u in urls) + "</urlset>\n"
    (DIST / "sitemap.xml").write_text(sm, encoding="utf-8")
    (DIST / "4b45d04cd6804a4e9bd4900afc752e22.txt").write_text("4b45d04cd6804a4e9bd4900afc752e22", encoding="utf-8")
    (DIST / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")

    # Legacy .html addresses keep working as redirects to the canonical
    # extensionless addresses (specific index rules before splats).
    (DIST / "_redirects").write_text(
        "/index.html / 301\n"
        "/about.html /about 301\n"
        "/weekly/index.html /weekly/ 301\n"
        "/topics/index.html /topics/ 301\n"
        "/papers/classics/index.html /classics/ 301\n"
        "/papers/classics/ /classics/ 301\n"
        "/classics /classics/ 301\n"
        "/classics.html /classics/ 301\n"
        "/papers/*.html /papers/:splat 301\n"
        "/weekly/*.html /weekly/:splat 301\n"
        "/topics/*.html /topics/:splat 301\n", encoding="utf-8")

    print(f"Built {len(list(DIST.rglob('*.html')))} HTML pages into {DIST}")
    print(f"  classics: {len(classics_sorted)}, recent: {len(recent)}, topics: {len(topics)}")


def infer_topic(p):
    text = ((p.get("arxiv") or {}).get("title", "") + " " + (p.get("arxiv") or {}).get("summary", "")).lower()
    rules = [
        ("diffusion-video", ["diffusion", "video", "image generation", "text-to-image"]),
        ("multimodal", ["vision", "image", "clip", "multimodal", "3d", "nerf"]),
        ("reinforcement-learning", ["reinforcement", "policy", "rl ", "reward"]),
        ("agents", ["agent", "tool", "retrieval", "planning"]),
        ("efficiency-optimization", ["efficient", "attention", "quantiz", "lora", "fine-tun", "inference"]),
        ("ai-safety", ["safety", "alignment", "preference", "human feedback", "harm"]),
    ]
    for slug, kws in rules:
        if any(k in text for k in kws):
            return slug
    return "llm-reasoning"


if __name__ == "__main__":
    main()
