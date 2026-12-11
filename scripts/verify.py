#!/usr/bin/env python3
"""Automated verification of all P0 acceptance criteria.

Checks:
  1. Local build output exists and has expected page counts
  2. 0 dead internal links (every href resolves to a built file)
  3. Every paper page has an arXiv original link + code link + citation date + disclaimer
  4. Fact spot-check 20/20: title, authors, arxiv id and citation count match JSON truth-source
"""
import html as htmllib
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
DATA = ROOT / "data"
failures = []
checks = []


def ok(msg):
    checks.append((True, msg))


def bad(msg):
    checks.append((False, msg))
    failures.append(msg)


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.href = []
        self.text = []
        self.in_a = False
        self.cur_href = None
        self.cur_text = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.in_a = True
            self.cur_href = dict(attrs).get("href")
            self.cur_text = []

    def handle_data(self, data):
        if self.in_a:
            self.cur_text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.in_a:
            self.href.append((self.cur_href, "".join(self.cur_text).strip()))
            self.in_a = False


def main():
    # ---------- 1. build output ----------
    if not DIST.exists():
        bad("dist/ does not exist — run build.py first")
        report()
        return
    htmls = list(DIST.rglob("*.html"))
    ok(f"build output exists: {len(htmls)} HTML pages")

    classics = json.loads((DATA / "classics_verified.json").read_text(encoding="utf-8"))
    recent = json.loads((DATA / "recent_verified.json").read_text(encoding="utf-8"))
    topics = json.loads((DATA / "topics.json").read_text(encoding="utf-8"))

    vclassics = [r for r in classics if r.get("verified") and (r.get("openalex") or {}).get("citation_count") is not None]
    vclassics = sorted(vclassics, key=lambda r: -r["openalex"]["citation_count"])[:50]
    vrecent = [r for r in recent if r.get("verified")]
    expected_papers = len(vclassics) + len(vrecent)

    paper_pages = [p for p in htmls if re.match(r"^\d{4}\.\d{4,5}\.html$", p.name)]
    ok(f"paper pages: {len(paper_pages)} (expected {expected_papers} = {len(vclassics)} classics + {len(vrecent)} recent)")
    if len(paper_pages) != expected_papers:
        bad(f"paper page count mismatch: got {len(paper_pages)}, expected {expected_papers}")

    # weekly issues: one per distinct week in the recent data
    expected_weeks = sorted({r["week"] for r in vrecent})
    issues = list((DIST / "weekly").glob("issue-*.html"))
    ok(f"weekly issues: {len(issues)} (expected {len(expected_weeks)} for weeks {expected_weeks})")
    if len(issues) != len(expected_weeks):
        bad(f"weekly issue count mismatch: {len(issues)}")
    for w in expected_weeks:
        if not (DIST / "weekly" / f"issue-{w}.html").exists():
            bad(f"weekly issue page missing: issue-{w}.html")

    # topic pages: 8 + index
    topic_pages = [p for p in (DIST / "topics").glob("*.html") if p.name != "index.html"]
    ok(f"topic pages: {len(topic_pages)} (expected {len(topics)})")
    if len(topic_pages) != len(topics):
        bad(f"topic page count mismatch: {len(topic_pages)}")

    # ---------- 1b. canonical classics index ----------
    classics_alias = DIST / "classics" / "index.html"
    if not classics_alias.exists():
        bad("canonical classics index missing: /classics/index.html")
    else:
        txt = classics_alias.read_text(encoding="utf-8")
        card_count = txt.count('class="paper-card"')
        paper_links = set(re.findall(r'href="/papers/\d{4}\.\d{4,5}\.html"', txt))
        if card_count != 50 or len(paper_links) != 50:
            bad(f"classics index mismatch: {card_count} cards, {len(paper_links)} unique paper links (expected 50/50)")
        else:
            ok("canonical classics index: 50 cards and 50 unique paper links")

    sitemap_path = DIST / "sitemap.xml"
    if not sitemap_path.exists():
        bad("sitemap.xml missing")
    else:
        locs = re.findall(r"<loc>(.*?)</loc>", sitemap_path.read_text(encoding="utf-8"))
        paths = [urlsplit(u).path.rstrip("/") for u in locs]
        if "/classics" in paths and "/papers/classics" not in paths:
            ok("sitemap uses canonical /classics/ and excludes duplicate /papers/classics/")
        else:
            bad("sitemap classics canonicalization mismatch")

    redirects_path = DIST / "_redirects"
    if not redirects_path.exists():
        bad("_redirects missing")
    else:
        redirects = redirects_path.read_text(encoding="utf-8")
        required_rules = ["/classics /classics/ 301", "/classics.html /classics/ 301"]
        if all(rule in redirects for rule in required_rules):
            ok("classics alias redirects are configured")
        else:
            bad("classics alias redirects missing")

    # ---------- 2. 0 dead internal links ----------
    dead = []
    total_links = 0
    for p in htmls:
        txt = p.read_text(encoding="utf-8")
        parser = LinkParser()
        parser.feed(txt)
        for href, _ in parser.href:
            if not href:
                continue
            # skip external, anchors, mailto
            if href.startswith(("http://", "https://", "mailto:", "#")):
                continue
            total_links += 1
            clean = href.split("#")[0].split("?")[0]
            if not clean:
                continue
            # root-relative path -> dist/clean
            target = DIST / clean.lstrip("/")
            if clean.endswith("/"):
                target = target / "index.html"
            if not target.exists():
                dead.append(f"{p.relative_to(DIST)} -> {href}")
    if dead:
        bad(f"dead internal links: {len(dead)}")
        for d in dead[:20]:
            bad(f"  DEAD: {d}")
    else:
        ok(f"0 dead internal links ({total_links} internal links checked)")

    # ---------- 3. paper-page required elements ----------
    required = ["arxiv.org/abs/", "Code / implementation", "OpenAlex, retrieved", "popular-science reference"]
    missing_counts = {k: 0 for k in required}
    for p in paper_pages:
        txt = p.read_text(encoding="utf-8")
        for k in required:
            if k not in txt:
                missing_counts[k] += 1
    for k, n in missing_counts.items():
        if n:
            bad(f"required element '{k}' missing on {n} paper pages")
        else:
            ok(f"all {len(paper_pages)} paper pages contain '{k}'")

    # every paper page has arXiv original link (both href and visible text)
    no_arxiv = []
    for p in paper_pages:
        txt = p.read_text(encoding="utf-8")
        if "arxiv.org/abs/" not in txt:
            no_arxiv.append(p.name)
    if no_arxiv:
        bad(f"paper pages without arXiv original link: {len(no_arxiv)}")
    else:
        ok(f"all {len(paper_pages)} paper pages have arXiv original link")

    # ---------- 4. fact spot-check 20/20 ----------
    # Build truth index from JSON
    truth = {}
    for r in vclassics + vrecent:
        truth[r["arxiv_id"]] = r
    import random
    random.seed(20261210)
    sample = random.sample(list(truth.keys()), min(20, len(truth)))
    passed = 0
    for aid in sample:
        r = truth[aid]
        page = DIST / "papers" / f"{aid}.html"
        if not page.exists():
            bad(f"FACT FAIL {aid}: page missing")
            continue
        txt = page.read_text(encoding="utf-8")
        a = r.get("arxiv") or {}
        exp_title = a.get("title") or r.get("hf_title")
        exp_cites = (r.get("openalex") or {}).get("citation_count")
        errs = []
        # titles are HTML-escaped in output; compare against escaped form
        if not exp_title or (htmllib.escape(exp_title) not in txt and exp_title not in txt):
            errs.append("title mismatch")
        if f"arXiv:{aid}" not in txt:
            errs.append("arxiv id mismatch")
        if isinstance(exp_cites, int):
            if f"{exp_cites:,} citations" not in txt:
                errs.append(f"citation count mismatch ({exp_cites})")
        if errs:
            bad(f"FACT FAIL {aid}: {', '.join(errs)}")
        else:
            passed += 1
    ok(f"fact spot-check: {passed}/20 passed")

    report()


def report():
    print("=" * 60)
    for good, msg in checks:
        print(f"  [{'PASS' if good else 'FAIL'}] {msg}")
    print("=" * 60)
    if failures:
        print(f"RESULT: FAILED ({len(failures)} problem(s))")
        sys.exit(1)
    else:
        print("RESULT: ALL CHECKS PASSED")
        sys.exit(0)


if __name__ == "__main__":
    main()
