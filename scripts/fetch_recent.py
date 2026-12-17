#!/usr/bin/env python3
"""Append one new weekly issue of AI papers from Hugging Face Daily Papers.

Append mode: existing issues in data/recent_verified.json are never touched.
Each run fetches the last complete Mon-Sun week (override with --end/--days),
drops papers already published in earlier issues, ranks the rest by real
upvotes, verifies arXiv metadata (unverified candidates are skipped and the
next-ranked paper takes their place) and pulls OpenAlex citation counts.
The new issue is appended as week = max(existing weeks) + 1.

Usage:
    python3 scripts/fetch_recent.py              # last complete week
    python3 scripts/fetch_recent.py --end 2026-12-13 --days 7
    python3 scripts/fetch_recent.py --week 5 --force   # redo issue 5
"""
import argparse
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
TODAY = date.today()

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
        root = None
        for attempt in range(8):
            raw = http_get(ARXIV + "?" + q)
            if raw:
                try:
                    root = ET.fromstring(raw)
                    break
                except Exception:
                    # arXiv returns plain-text "Rate exceeded." when throttled;
                    # that is not "paper not found", so back off and retry
                    # instead of silently skipping the whole batch.
                    print(f"    arXiv throttled/unparseable (attempt {attempt+1}), "
                          f"backing off", flush=True)
            time.sleep(30 * (attempt + 1))
        if root is None:
            raise SystemExit("arXiv API unreachable/throttled after retries; "
                             "nothing appended, rerun later")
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


def last_complete_week(today):
    """(start, end) of the most recent complete Mon-Sun week before today."""
    end = today - timedelta(days=today.weekday() + 1)  # last Sunday
    return end - timedelta(days=6), end


def collect_candidates(start, end, exclude_ids):
    all_papers = {}
    day = start
    while day <= end:
        for e in daily_papers(day):
            p = e.get("paper", {}) or {}
            aid = p.get("id")
            if not aid or aid in exclude_ids:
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
            rec["upvotes"] = max(rec["upvotes"], p.get("upvotes") or 0)
            if not rec["github_repo"] and p.get("githubRepo"):
                rec["github_repo"] = p.get("githubRepo")
            if not rec["ai_summary"] and p.get("ai_summary"):
                rec["ai_summary"] = p.get("ai_summary")
            rec["days_seen"].add(day.isoformat())
        time.sleep(0.1)
        day += timedelta(days=1)
    return sorted(all_papers.values(),
                  key=lambda r: (-r["upvotes"], -len(r["days_seen"]), r["arxiv_id"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--end", help="last day of the fetch window (YYYY-MM-DD); "
                                  "default: last Sunday (complete Mon-Sun week)")
    ap.add_argument("--days", type=int, default=7, help="window length in days")
    ap.add_argument("--week", type=int, help="issue number to write; "
                                             "default: max existing week + 1")
    ap.add_argument("--force", action="store_true",
                    help="replace records of --week if they already exist")
    args = ap.parse_args()

    out = ROOT / "data" / "recent_verified.json"
    existing = json.loads(out.read_text(encoding="utf-8")) if out.exists() else []
    existing_weeks = sorted({r["week"] for r in existing})
    week = args.week or (max(existing_weeks) + 1 if existing_weeks else 1)
    if week in existing_weeks:
        if not args.force:
            raise SystemExit(f"week {week} already exists in {out.name}; "
                             "use --force to replace it")
        existing = [r for r in existing if r["week"] != week]
    exclude_ids = {r["arxiv_id"] for r in existing}

    if args.end:
        end = date.fromisoformat(args.end)
        start = end - timedelta(days=args.days - 1)
    else:
        start, end = last_complete_week(TODAY)
    print(f"[Issue {week}] fetching HF Daily Papers {start} .. {end}", flush=True)

    ranked = collect_candidates(start, end, exclude_ids)
    print(f"Collected {len(ranked)} new candidates "
          f"(excluded {len(exclude_ids)} already-published)", flush=True)
    if not ranked:
        raise SystemExit("no candidates in window; nothing appended")

    # Verify arXiv in ranked order until 10 verified; unverified are skipped
    # and the next-ranked candidate takes their place.
    selected = []
    tried = 0
    while len(selected) < 10 and tried < min(len(ranked), 40):
        batch = ranked[tried:tried + 15]
        tried += len(batch)
        arxiv = fetch_arxiv_batch([r["arxiv_id"] for r in batch])
        for r in batch:
            a = arxiv.get(r["arxiv_id"]) or {}
            if a.get("title"):
                selected.append((r, a))
                if len(selected) == 10:
                    break
            else:
                print(f"  skip unverified {r['arxiv_id']} "
                      f"(upvotes={r['upvotes']})", flush=True)
    print(f"Selected {len(selected)} verified papers, "
          f"upvotes={[r['upvotes'] for r, _ in selected]}", flush=True)
    if not selected:
        raise SystemExit("no verified papers; nothing appended")

    print("Fetching OpenAlex citations...", flush=True)
    new_records = []
    for i, (r, a) in enumerate(selected, 1):
        oa = fetch_openalex(r["arxiv_id"])
        new_records.append({
            "arxiv_id": r["arxiv_id"],
            "week": week,
            "issue_window": [start.isoformat(), end.isoformat()],
            "upvotes": r["upvotes"],
            "days_seen": sorted(r["days_seen"]),
            "github_repo": r["github_repo"],
            "github_stars": r["github_stars"],
            "ai_summary": r["ai_summary"],
            "ai_keywords": r["ai_keywords"],
            "verified": True,
            "arxiv": a,
            "hf_title": r["hf_title"],
            "hf_authors": r["hf_authors"],
            "openalex": oa,
            "stats_retrieved": TODAY.isoformat(),
        })
        print(f"  [{i}/{len(selected)}] {r['arxiv_id']} "
              f"cites={oa.get('citation_count')}", flush=True)
        time.sleep(0.1)

    merged = existing + new_records
    merged.sort(key=lambda r: (r["week"], -r["upvotes"]))
    out.write_text(json.dumps(merged, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    print(f"\nAppended issue {week} ({len(new_records)} papers); "
          f"{out} now holds {len(merged)} papers across "
          f"{len({r['week'] for r in merged})} issues", flush=True)
    print("Next: write curated entries for the new papers "
          "(make_recent_curated.py only adds missing ones), then build+verify.",
          flush=True)


if __name__ == "__main__":
    main()
