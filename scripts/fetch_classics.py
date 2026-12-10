#!/usr/bin/env python3
"""Fetch + verify classic landmark papers against real APIs.

- arXiv API  : canonical title, authors, published date
- OpenAlex   : real citation count (cited_by_count)

Nothing here is authoritative until verified against the APIs. The output
JSON is the single source of truth consumed by build.py.
"""
import json
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARXIV = "https://export.arxiv.org/api/query"
OPENALEX = "https://api.openalex.org/works/doi:10.48550/arXiv.{}"
NS = {"a": "http://www.w3.org/2005/Atom"}
UA = {"User-Agent": "ai-papers-digest/0.1 (build verification)"}

# Candidate landmark papers. arXiv IDs are CANDIDATES to be verified, not facts.
# (arxiv_id, topic_slug, one-line editorial angle used to pick; final why_it_matters authored later)
CANDIDATES = [
    ("1706.03762", "llm-reasoning", "transformer architecture"),
    ("1810.04805", "llm-reasoning", "bidirectional pretraining"),
    ("2005.14165", "llm-reasoning", "few-shot scaling"),
    ("2006.11239", "diffusion-video", "DDPM"),
    ("2203.02155", "ai-safety", "instruction following RLHF"),
    ("2201.11903", "llm-reasoning", "chain-of-thought"),
    ("2106.09685", "efficiency-optimization", "LoRA"),
    ("2005.11401", "agents", "retrieval augmented generation"),
    ("1512.03385", "efficiency-optimization", "ResNet"),
    ("1406.2661", "diffusion-video", "GAN"),
    ("1312.6114", "diffusion-video", "VAE"),
    ("1301.3781", "llm-reasoning", "word embeddings"),
    ("1412.6980", "efficiency-optimization", "Adam optimizer"),
    ("1207.0580", "efficiency-optimization", "dropout"),
    ("1502.03167", "efficiency-optimization", "batch normalization"),
    ("2010.11929", "multimodal", "vision transformer"),
    ("2103.00020", "multimodal", "CLIP"),
    ("2102.12092", "diffusion-video", "DALL-E zero-shot image"),
    ("2112.10752", "diffusion-video", "latent diffusion"),
    ("2205.11487", "diffusion-video", "Imagen"),
    ("2105.05233", "diffusion-video", "classifier diffusion guidance"),
    ("2207.12598", "diffusion-video", "classifier-free guidance"),
    ("2010.02502", "diffusion-video", "DDIM"),
    ("2011.13456", "diffusion-video", "score-based SDE"),
    ("2101.03961", "efficiency-optimization", "switch transformer MoE"),
    ("1701.06538", "efficiency-optimization", "mixture of experts"),
    ("2205.14135", "efficiency-optimization", "FlashAttention"),
    ("2307.08691", "efficiency-optimization", "FlashAttention-2"),
    ("1607.06450", "efficiency-optimization", "layer normalization"),
    ("2210.03629", "agents", "ReAct"),
    ("2305.10601", "llm-reasoning", "tree of thoughts"),
    ("2203.11171", "llm-reasoning", "self-consistency"),
    ("2205.10625", "llm-reasoning", "least-to-most prompting"),
    ("2305.18290", "ai-safety", "DPO"),
    ("2212.08073", "ai-safety", "constitutional AI"),
    ("1706.03741", "ai-safety", "RL from human preferences"),
    ("1707.06347", "reinforcement-learning", "PPO"),
    ("1502.05477", "reinforcement-learning", "TRPO"),
    ("1312.5602", "reinforcement-learning", "DQN"),
    ("1712.01815", "reinforcement-learning", "AlphaZero"),
    ("1911.08265", "reinforcement-learning", "MuZero"),
    ("2301.04104", "embodied-ai", "DreamerV3 world model"),
    ("1910.10683", "llm-reasoning", "T5"),
    ("1907.11692", "llm-reasoning", "RoBERTa"),
    ("1906.08237", "llm-reasoning", "XLNet"),
    ("2003.10555", "llm-reasoning", "ELECTRA"),
    ("1910.13461", "llm-reasoning", "BART"),
    ("1802.05365", "llm-reasoning", "ELMo"),
    ("1901.02860", "llm-reasoning", "Transformer-XL"),
    ("2004.05150", "efficiency-optimization", "Longformer"),
    ("2007.14062", "efficiency-optimization", "Big Bird"),
    ("2112.04426", "agents", "RETRO retrieval"),
    ("2302.04761", "agents", "Toolformer"),
    ("2204.02311", "llm-reasoning", "PaLM"),
    ("2203.15556", "llm-reasoning", "Chinchilla compute optimal"),
    ("2001.08361", "llm-reasoning", "scaling laws"),
    ("2206.07682", "llm-reasoning", "emergent abilities"),
    ("2302.13971", "llm-reasoning", "LLaMA"),
    ("2307.09288", "llm-reasoning", "Llama 2"),
    ("2310.06825", "llm-reasoning", "Mistral 7B"),
    ("2305.13245", "efficiency-optimization", "GQA"),
    ("2104.09864", "llm-reasoning", "RoPE"),
    ("2002.05202", "llm-reasoning", "SwiGLU"),
    ("2201.03545", "multimodal", "ConvNeXt"),
    ("2103.14030", "multimodal", "Swin Transformer"),
    ("2005.12872", "multimodal", "DETR"),
    ("1703.06870", "multimodal", "Mask R-CNN"),
    ("2304.02643", "multimodal", "Segment Anything"),
    ("2204.14198", "multimodal", "Flamingo"),
    ("2301.12597", "multimodal", "BLIP-2"),
    ("2304.08485", "multimodal", "LLaVA"),
    ("2003.08934", "multimodal", "NeRF"),
    ("2308.04079", "multimodal", "3D Gaussian Splatting"),
    ("2204.03458", "diffusion-video", "video diffusion"),
    ("1606.06565", "ai-safety", "concrete problems in AI safety"),
]

def http_get(url, retries=4):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read()
        except Exception as e:
            if i == retries - 1:
                raise
            time.sleep(2 * (i + 1))
    return None

def fetch_arxiv_batch(ids):
    """Return dict id-> {title, authors, published, summary} from arXiv API."""
    out = {}
    for start in range(0, len(ids), 25):
        chunk = ids[start:start + 25]
        q = urllib.parse.urlencode({
            "id_list": ",".join(chunk),
            "max_results": len(chunk),
        })
        data = http_get(ARXIV + "?" + q)
        root = ET.fromstring(data)
        for e in root.findall("a:entry", NS):
            raw_id = e.find("a:id", NS).text.strip().rsplit("/", 1)[-1]
            base = raw_id.split("v")[0]
            title = " ".join(e.find("a:title", NS).text.split())
            authors = [a.find("a:name", NS).text.strip() for a in e.findall("a:author", NS)]
            published = e.find("a:published", NS).text.strip()[:10]
            summary = " ".join(e.find("a:summary", NS).text.split())
            out[base] = {"title": title, "authors": authors, "published": published, "summary": summary}
        print(f"  arXiv batch {start//25+1}: got {len(out)} total")
        time.sleep(3)
    return out

def fetch_openalex(arxiv_id, retries=5):
    url = OPENALEX.format(arxiv_id)
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=40) as r:
                d = json.loads(r.read())
            return {
                "oa_title": d.get("title"),
                "citation_count": d.get("cited_by_count"),
                "year": d.get("publication_year"),
                "oa_id": d.get("id"),
            }
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {"oa_title": None, "citation_count": None, "year": None, "oa_id": None, "error": "404"}
            if i == retries - 1:
                return {"oa_title": None, "citation_count": None, "year": None, "oa_id": None, "error": str(e.code)}
            time.sleep(2 * (i + 1))
        except Exception as e:
            if i == retries - 1:
                return {"oa_title": None, "citation_count": None, "year": None, "oa_id": None, "error": str(e)}
            time.sleep(2 * (i + 1))
    return None

def main():
    out = ROOT / "data" / "classics_verified.json"
    # Resumable: load already-fetched records
    results = {}
    if out.exists():
        for r in json.loads(out.read_text(encoding="utf-8")):
            results[r["arxiv_id"]] = r
        print(f"Resumed {len(results)} existing records")

    todo = [(aid, topic, angle) for aid, topic, angle in CANDIDATES if aid not in results]
    print(f"Fetching arXiv metadata for {len(todo)} remaining candidates...")

    # arXiv in batches
    pending_ids = [c[0] for c in todo]
    arxiv = fetch_arxiv_batch(pending_ids)

    print("Fetching OpenAlex citation counts...")
    for idx, (aid, topic, angle) in enumerate(todo, 1):
        a = arxiv.get(aid)
        oa = fetch_openalex(aid)
        verified = bool(a and a.get("title"))
        results[aid] = {
            "arxiv_id": aid,
            "topic": topic,
            "editorial_angle": angle,
            "verified": verified,
            "arxiv": a,
            "openalex": oa,
        }
        # persist after every record for crash safety
        ordered = [results[c[0]] for c in CANDIDATES if c[0] in results]
        out.write_text(json.dumps(ordered, ensure_ascii=False, indent=2), encoding="utf-8")
        flag = "OK" if verified else "MISSING"
        cites = oa.get("citation_count") if oa else None
        print(f"  [{idx:>2}/{len(todo)}] {aid} {flag} cites={cites} :: {(a or {}).get('title','?')[:60]}", flush=True)
        time.sleep(0.1)

    print(f"\nWrote {out} ({len(results)} records, {sum(1 for r in results.values() if r['verified'])} verified)")

if __name__ == "__main__":
    main()
