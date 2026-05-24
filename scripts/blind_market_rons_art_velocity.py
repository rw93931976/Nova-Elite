#!/usr/bin/env python3
"""Blind research: Ron's Art — velocity (what sells fastest) vs margin by product tier."""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx

REPO = Path(__file__).resolve().parent.parent
OUT_DIR = REPO / "nova-data" / "research" / "rons-art-2026"
RAW_DIR = OUT_DIR / "raw"

QUERIES = [
    "what art prints sell fastest online etsy pinterest poster vs canvas 2025 data",
    "print on demand profit margin poster canvas which product highest margin artist",
    "large format canvas print ship unstretched roll installer commercial wall art",
    "office lobby art procurement timeline budget print vs original decorator forum",
    "interior designer art specification stretched canvas vs rolled for installation",
    "cityscape wall art best seller home decor print size 24x36 demand",
    "jazz art prints sales velocity niche etsy poster limited edition",
    "multi panel canvas office wall art vs single large format cost margin",
    "giclee paper print profit margin vs canvas POD independent artist reddit",
    "hotel hospital corporate art installation print fulfillment vendor stretched on site",
    "art print size sells fastest 16x20 24x36 consumer data",
    "wall art margin comparison poster canvas framed metal acrylic print seller",
]

SYNTHESIS_PROMPT = """Blind market analyst for Ron's Art (PRINT-ONLY from digital masters).

Business models on the table:
A) Standard POD — stretched canvas / poster / framed, consumer ships ready-to-hang
B) Large format — print 8ft-10ft (rolled or unstretched), ship to LOCAL installer who stretches and installs (commercial/office)
C) Limited edition jazz series (numbered)
D) Small premium (glass/acrylic) — accent only

Using ONLY Tavily evidence below. No training-memory filler.

Deliver:

## 1. Velocity ranking (fastest to first sale / highest turnover)
Rank product tiers and buyer types by evidence of speed-to-sale (consumer impulse, designer spec cycles, etc.).
Include: poster, stretched canvas POD, multi-panel, large-format install, jazz niche, office/corporate.

## 2. Margin ranking (best profit after COGS + fulfillment + returns)
Rank same tiers. Include POD base costs, shipping, installer margin if large-format, who captures margin.

## 3. Large-format installer model (8-10 ft)
What evidence exists for: print house → rolled/unstretched → local framer/installer → site install?
Typical price chain, timelines, who buys (designer, GC, facility manager). Risks.

## 4. PRIMARY PICK — one fastest-margin combo for Ron to lead with NOW
One clear recommendation: product format + subject line (cityscape / jazz / abstract) + channel.
Secondary pick if evidence supports.

## 5. What NOT to lead with (slow or thin margin)

Real URLs only. Mark unknowns.

RAW EVIDENCE:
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


def openai_synthesize(client: httpx.Client, evidence: list) -> str:
    key = (os.getenv("OPENAI_API_KEY") or "").strip()
    if not key:
        raise RuntimeError("OPENAI_API_KEY missing")
    payload = {
        "model": "gpt-4o",
        "temperature": 0.25,
        "max_tokens": 4500,
        "messages": [
            {
                "role": "system",
                "content": "Evidence-only blind research. Velocity and margin focus.",
            },
            {
                "role": "user",
                "content": SYNTHESIS_PROMPT.format(
                    evidence=json.dumps(evidence, ensure_ascii=False)[:120000]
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


def main() -> int:
    load_env()
    if not (os.getenv("TAVILY_API_KEY") or "").strip():
        print("TAVILY_API_KEY missing", file=sys.stderr)
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    evidence: list = []
    with httpx.Client() as client:
        for q in QUERIES:
            print(f"search: {q[:70]}...")
            evidence.append(tavily_search(client, q))
        (RAW_DIR / "rons_art_velocity_raw.json").write_text(
            json.dumps(evidence, indent=2), encoding="utf-8"
        )
        print("synthesizing...")
        report = openai_synthesize(client, evidence)

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = OUT_DIR / "Rons_Art_Velocity_Margin.md"
    out.write_text(
        f"# Ron's Art — Velocity vs Margin (blind)\n\n**Generated:** {stamp}\n\n---\n\n{report}\n",
        encoding="utf-8",
    )
    print(f"Wrote {out}\n\n--- REPORT ---\n\n{report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
