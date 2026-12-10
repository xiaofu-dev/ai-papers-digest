#!/usr/bin/env python3
"""Fetch the last 4 weeks of AI papers from Hugging Face Daily Papers.

The daily feed already carries real upvotes, githubRepo, githubStars, ai_summary
and ai_keywords — no per-paper detail calls needed. We group by ISO week and
pick top-10 by upvotes, then verify arXiv metadata + OpenAlex citations.
Resumable and fast.
"""
import json
import time
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NS = {"a": "http://www.w3.org/2005/Atom"}
UA = {"User-Agent": "ai-papers-digest/0.1 (build verification)"}
TODAY = date(2026, 12, 10)  # fixed build date for reproducibility

HF_DAILY = "https://huggingface.co/api/daily_papers?date={}&limit=100"
ARXIV = "https://export.arxiv.org/api/query"
OPENALEX = "https://api.openalex.org/works/doi:10.48550/arXiv.{}"


def http_get(url, retries=4, timeout=40):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if i == retries - 1:
                return None
            time.sleep(1.5 * (i + 1))
        except Exception:
            if i == retries - 1:
                return None
            time.sleep(1.5 * (i + 1))
    return None


def daily_papers(day):
    raw = http_get(HF_DAILY.format(day.isoformat()))
    if not raw:
        return []
    try:
        return json.loads(raw)
    except Exception:
        return []


def fetch_arxiv_batch(ids):
    out = {}
    ids = list(dict.fromkeys(ids))
    for start in range(0, len(ids), 25):
        chunk = ids[start:start + 25]
        q = "&".join(["id_list=" + ",".join(chunk), "max_results=" + str(len(chunk))])
        raw = http_get(ARXIV + "?" + q)
        if not raw:
            continue
        try:
            root = ET.fromstring(raw)
        except Exception:
            continue
        for e in root.findall("a:entry", NS):
            raw_id = e.find("a:id", NS).text.strip().rsplit("/", 1)[-1]
            base = raw_id.split("v")[0]
            out[base] = {
                "title": " ".join(e.find("a:title", NS).text.split()),
                "authors": [a.find("a:name", NS).text.strip() for a in e.findall("a:author", NS)],
                "published": e.find("a:published", NS).text.strip()[:10],
                "summary": " ".join(e.find("a:summary", NS).text.split()),
            }
        print(f"    arXiv batch {start//25+1}: {len(out)} total", flush=True)
        time.sleep(3)
    return out


def fetch_openalex(aid):
    raw = http_get(OPENALEX.format(aid))
    if not raw:
        return {"oa_title": None, "citation_count": None, "year": None, "oa_id": None}
    d = json.loads(raw)
    return {
        "oa_title": d.get("title"),
        "citation_count": d.get("cited_by_count"),
        "year": d.get("publication_year"),
        "oa_id": d.get("id"),
    }


def main():
    out = ROOT / "data" / "recent_verified.json"
    weeks = []
    for w in range(4):
        end = TODAY - timedelta(weeks=w)
        start = end - timedelta(days=6)
        weeks.append((start, end))
    weeks.reverse()

    all_papers = {}
    for wi, (start, end) in enumerate(weeks, 1):
        day = start
        print(f"[Week {wi}] {start} .. {end}", flush=True)
        while day <= end:
            entries = daily_papers(day)
            for e in entries:
                p = e.get("paper", {}) or {}
                aid = p.get("id")
                if not aid:
                    continue
                rec = all_papers.setdefault(aid, {
                    "arxiv_id": aid,
                    "hf_title": p.get("title") or e.get("title"),
                    "hf_authors": [a.get("name") for a in (p.get("authors") or []) if a.get("name")],
                    "hf_published": (p.get("publishedAt") or "")[:10],
                    "upvotes": p.get("upvotes") or 0,
                    "github_repo": p.get("githubRepo"),
                    "github_stars": p.get("githubStars"),
                    "ai_summary": p.get("ai_summary"),
                    "ai_keywords": p.get("ai_keywords") or [],
                    "days_seen": set(),
                })
                # keep the max upvotes seen across days
                rec["upvotes"] = max(rec["upvotes"], p.get("upvotes") or 0)
                if not rec["github_repo"] and p.get("githubRepo"):
                    rec["github_repo"] = p.get("githubRepo")
                if not rec["ai_summary"] and p.get("ai_summary"):
                    rec["ai_summary"] = p.get("ai_summary")
                rec["days_seen"].add(day.isoformat())
            time.sleep(0.1)
            day += timedelta(days=1)

    print(f"Collected {len(all_papers)} unique papers from HF daily feeds", flush=True)

    def week_index(pub):
        try:
            pd = date.fromisoformat(pub)
        except Exception:
            return 3
        for i, (s, e) in enumerate(weeks):
            if s <= pd <= e:
                return i
        return 3

    by_week = {0: [], 1: [], 2: [], 3: []}
    for rec in all_papers.values():
        by_week[week_index(rec.get("hf_published") or "")].append(rec)

    selected = {}
    for wi in range(4):
        ranked = sorted(by_week[wi], key=lambda r: (-r["upvotes"], -len(r["days_seen"]), r["arxiv_id"]))
        top = ranked[:10]
        print(f"  Week {wi+1}: {len(by_week[wi])} candidates -> top {len(top)} "
              f"upvotes={[r['upvotes'] for r in top]}", flush=True)
        for r in top:
            selected[r["arxiv_id"]] = (wi + 1, r)

    print(f"Fetching arXiv metadata for {len(selected)} papers...", flush=True)
    arxiv = fetch_arxiv_batch(list(selected.keys()))

    print("Fetching OpenAlex citations...", flush=True)
    results = []
    ordered = sorted(selected.items(), key=lambda kv: (kv[1][0], -kv[1][1]["upvotes"]))
    for i, (aid, (wi, r)) in enumerate(ordered, 1):
        oa = fetch_openalex(aid)
        a = arxiv.get(aid) or {}
        results.append({
            "arxiv_id": aid,
            "week": wi,
            "upvotes": r["upvotes"],
            "days_seen": sorted(r["days_seen"]),
            "github_repo": r["github_repo"],
            "github_stars": r["github_stars"],
            "ai_summary": r["ai_summary"],
            "ai_keywords": r["ai_keywords"],
            "verified": bool(a.get("title")),
            "arxiv": a or None,
            "hf_title": r["hf_title"],
            "hf_authors": r["hf_authors"],
            "openalex": oa,
        })
        out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  [{i}/{len(selected)}] {aid} cites={oa.get('citation_count')}", flush=True)
        time.sleep(0.1)

    print(f"\nWrote {out} ({len(results)} papers)", flush=True)


if __name__ == "__main__":
    main()
