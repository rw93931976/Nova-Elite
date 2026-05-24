#!/usr/bin/env python3
"""Blind market research: Ron's Art — print sales, channels, fulfillment economics."""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx

REPO = Path(__file__).resolve().parent.parent
CATALOG = Path(__file__).resolve().parent / "_rons_art_catalog.json"
OUT_DIR = REPO / "nova-data" / "research" / "rons-art-2026"
RAW_DIR = OUT_DIR / "raw"

QUERIES = [
    "independent artist selling fine art prints giclee pricing 2025 2026 reddit",
    "office corporate wall art prints budget not original interior designer",
    "art print fulfillment cost shipping tube flat poster canvas POD margin artist",
    "pinterest selling art prints independent artist what works 2025",
    "limited edition art print numbering pricing strategy independent artist",
    "giclee vs poster print vs canvas print pricing margin independent artist",
    "print on demand fine art vs self fulfillment quality control artist forum",
    "etsy art prints vs own website fulfillment economics 2025",
    "abstract cityscape art prints online market price range home decor",
    "jazz music art prints poster niche market collector home bar",
    "large format art print sizing pricing living room office standard sizes",
    "interior designer art print sourcing trade wholesale independent artist",
]

SYNTHESIS_PROMPT = """You are a blind market research analyst for "Ron's Art" — a PRINT-ONLY art brand.
All catalog pieces sell as prints (giclee, poster, canvas, etc.) from digital masters. NO originals, NO custom commissions unless evidence supports prints as the core offer.

Using ONLY the raw Tavily search evidence below — no training-memory filler.

Context: {catalog_summary}

Deliver:

1. **Buyer segments** for PRINT buyers (home decor, office, hospitality, designers, gift/niche).
   Budget bands for PRINTS not originals. Evidence URLs.

2. **Channel fit** — Pinterest, LinkedIn, X, Etsy/own-site for print sales.
   Which fits print discovery vs conversion; cite evidence.

3. **Print pricing bands** — by format (paper giclee, poster, canvas, metal if evidenced).
   Size tiers (e.g. 8x10, 16x20, 24x36). Mark gaps unverified.

4. **Fulfillment economics for PRINTS** — POD vs self-print/ship, packaging, shipping cost by size,
   returns, margin after COGS. Compare paths (POD platform vs local print shop batch).
   Tables where helpful. This is the critical section.

5. **Primary picks** — 2–3 print-first GTM angles (e.g. jazz series posters, cityscape office prints).
   Risks and falsifiers.

6. Do not recommend original-painting sales or commission-first models as primary.
   Do not invent URLs.

RAW EVIDENCE JSON:
{evidence}
"""


def load_env() -> None:
    for name in (".env", ".env.local"):
        p = REPO / name
        if not p.is_file():
            continue
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def tavily_search(client: httpx.Client, query: str) -> dict:
    key = (os.getenv("TAVILY_API_KEY") or "").strip()
    resp = client.post(
        "https://api.tavily.com/search",
        json={
            "api_key": key,
            "query": query,
            "search_depth": "advanced",
            "include_answer": False,
            "max_results": 5,
        },
        timeout=45.0,
    )
    resp.raise_for_status()
    data = resp.json()
    hits = []
    for hit in data.get("results") or []:
        hits.append(
            {
                "title": (hit.get("title") or "").strip(),
                "url": (hit.get("url") or "").strip(),
                "content": (hit.get("content") or "").strip()[:500],
            }
        )
    return {"query": query, "hits": hits}


def openai_synthesize(client: httpx.Client, evidence: list, catalog_summary: str) -> str:
    key = (os.getenv("OPENAI_API_KEY") or "").strip()
    if not key:
        raise RuntimeError("OPENAI_API_KEY missing")

    payload = {
        "model": "gpt-4o",
        "temperature": 0.3,
        "max_tokens": 4096,
        "messages": [
            {
                "role": "system",
                "content": "Blind art-market research. Evidence-only. Fulfillment economics required.",
            },
            {
                "role": "user",
                "content": SYNTHESIS_PROMPT.format(
                    catalog_summary=catalog_summary,
                    evidence=json.dumps(evidence, ensure_ascii=False)[:120000],
                ),
            },
        ],
    }
    resp = client.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json=payload,
        timeout=120.0,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def catalog_summary() -> str:
    if not CATALOG.is_file():
        return "31 print-ready masters (cityscapes, abstract, jazz series). PRINT-ONLY — no originals."
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    model = data.get("product_model", "prints_only")
    names = [p["file"] for p in data.get("pieces", [])[:8]]
    return (
        f"{data.get('piece_count', 31)} digital masters for {model.replace('_', ' ')}. "
        f"Sample: {', '.join(names)}; includes 8-piece jazz musician series."
    )


def main() -> int:
    load_env()
    if not (os.getenv("TAVILY_API_KEY") or "").strip():
        print("TAVILY_API_KEY missing — add to .env.local to run blind research", file=sys.stderr)
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    evidence: list = []
    with httpx.Client() as client:
        for q in QUERIES:
            print(f"search: {q[:70]}...")
            evidence.append(tavily_search(client, q))

        raw_json = RAW_DIR / "rons_art_tavily_raw.json"
        raw_json.write_text(json.dumps(evidence, indent=2), encoding="utf-8")

        print("synthesizing...")
        report = openai_synthesize(client, evidence, catalog_summary())

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = OUT_DIR / "Rons_Art_Blind_Market_Prints.md"
    body = (
        f"# Ron's Art — Blind Market Research (PRINT-ONLY)\n\n"
        f"**Generated:** {stamp}\n"
        f"**Assets:** `{CATALOG}`\n"
        f"**Method:** {len(QUERIES)} Tavily searches + GPT-4o synthesis (evidence only)\n\n---\n\n"
        f"{report}\n"
    )
    out.write_text(body, encoding="utf-8")
    print(f"Wrote {out}")
    print("\n--- REPORT ---\n")
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
