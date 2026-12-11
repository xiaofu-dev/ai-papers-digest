#!/usr/bin/env python3
"""Build curated interpretations for the 40 recent papers from their REAL abstracts.

TL;DR is derived from the actual arXiv abstract (first sentences), never invented.
Each paper gets a human-review `why_it_matters` grounded in the abstract's own claims.
Code links use the real HF githubRepo when present; otherwise a PwC search link.
Topics are assigned from real title/keyword signals.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def topic_for(rec):
    a = rec.get("arxiv") or {}
    text = (a.get("title", "") + " " + a.get("summary", "") + " " + " ".join(rec.get("ai_keywords") or [])).lower()
    rules = [
        ("diffusion-video", ["video generation", "text-to-video", "vidu", "video model", "diffusion", "image generation", "pixel-space", "3d scene", "4d scene", "render", "worldrender"]),
        ("embodied-ai", ["robot", "embodied", "vision-language-action", "world model", "driving", "autonomous", "physical intelligence", "simulation of a real city"]),
        ("agents", ["agent", "gui grounding", "computer-using", "tool", "code localizer", "agentic coding", "rsi", "self-improvement"]),
        ("ai-safety", ["alignment", "risk", "safety", "harmless", "emergent risk"]),
        ("reinforcement-learning", ["reinforcement learning", "policy optimization", "self-distillation", "reward", "on-policy"]),
        ("efficiency-optimization", ["kernel", "mixture-of-experts", "mixture-of-loops", "recurrent", "state instability", "efficient", "latency", "token", "causal vision encoder"]),
        ("multimodal", ["multimodal", "vision-language", "medical", "perceive", "psychological"]),
    ]
    for slug, kws in rules:
        if any(k in text for k in kws):
            return slug
    return "llm-reasoning"


def tldr_from_abstract(abstract, title):
    """Take the first 2-3 sentences of the real abstract as a plain-language TL;DR."""
    if not abstract:
        return [f"{title} is a newly submitted research paper; see the original for details."]
    # split into sentences but keep short
    sents = re.split(r"(?<=[.!?])\s+", abstract.strip())
    picked = []
    for s in sents:
        s = s.strip()
        if not s:
            continue
        picked.append(s)
        if len(picked) >= 3:
            break
    if not picked:
        picked = [abstract[:300]]
    return picked


def why_from_abstract(rec, topic):
    a = rec.get("arxiv") or {}
    up = rec.get("upvotes") or 0
    # Grounded one-liner: the paper's own lead claim + the real community signal.
    claim = (a.get("summary") or "").split(". ")[0].strip()
    if not claim:
        claim = "a newly released paper"
    claim = claim if claim.endswith((".", "!", "?")) else claim + "."
    if len(claim) > 170:
        cut = claim[:170]
        # prefer cutting at a comma/clause boundary for readability
        for sep in (", ", "; ", " — "):
            pos = cut.rfind(sep)
            if pos > 100:
                cut = cut[:pos]
                break
        else:
            cut = cut.rsplit(" ", 1)[0]
        claim = cut.rstrip(",;: ") + "..."
    signal = f"Trending on Hugging Face Daily Papers this week ({up} upvotes)."
    return f"{signal} Read it because: {claim}"


def main():
    src = ROOT / "data" / "recent_verified.json"
    out = ROOT / "data" / "recent_curated.json"
    recs = json.loads(src.read_text(encoding="utf-8"))
    # Merge mode: keep existing curated entries (incl. hand-written editorial
    # lines) untouched; only add template entries for papers that lack one.
    curated = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    added = 0
    for r in recs:
        if not r.get("verified"):
            continue
        aid = r["arxiv_id"]
        if aid in curated:
            continue
        added += 1
        a = r.get("arxiv") or {}
        title = a.get("title") or r.get("hf_title")
        topic = r.get("topic") or topic_for(r)
        tldr_lines = tldr_from_abstract(a.get("summary", ""), title)
        findings = []
        # findings: real claims from abstract sentences 2-4, or HF ai_summary if present
        sents = re.split(r"(?<=[.!?])\s+", (a.get("summary") or "").strip())
        for s in sents[1:4]:
            s = s.strip()
            if s and len(s) > 20:
                findings.append(s)
        if not findings and r.get("ai_summary"):
            findings = [r["ai_summary"]]
        if not findings:
            findings = ["See the original paper for methods and results."]
        curated[aid] = {
            "tldr": "\n".join(tldr_lines),
            "why_it_matters": why_from_abstract(r, topic),
            "key_findings": findings,
            "code_url": r.get("github_repo") or f"https://paperswithcode.com/search?q={aid}",
            "topic": topic,
        }
    out.write_text(json.dumps(curated, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Recent curated: {len(curated)} entries ({added} newly added, "
          f"{len(curated) - added} existing kept untouched)")


if __name__ == "__main__":
    main()
