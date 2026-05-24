#!/usr/bin/env python3
"""Run A: blind SMB market discovery via Tavily + synthesis."""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx

REPO = Path(__file__).resolve().parent.parent
OUT_DIR = REPO / "nova-data" / "research" / "blind-rerun-2026"
RAW_DIR = OUT_DIR / "raw"

LOW_QUERIES = [
    "small business owner missed calls after hours forum 2025 2026",
    "service business dispatch scheduling nightmare reddit owner",
    "local service business Google LSA lead cost complaining owner",
    "SMB owner overwhelmed admin tasks which business",
    "mobile service business owner biggest operational headache",
    "after hours answering service too expensive small business owner",
]

HIGH_QUERIES = [
    "high ticket service business missed inquiry cost owner",
    "complex sales cycle small business intake bottleneck forum",
    "professional services firm front desk overwhelmed owner",
    "high average project value SMB owner operational pain",
    "white glove service business client communication failures",
    "small business long sales cycle lead follow up falling through",
]

SYNTHESIS_PROMPT = """You are a market research analyst. Using ONLY the raw Tavily search evidence below (no training-memory filler), complete Phase 3 of a blind SMB niche study.

Rules:
- Cluster industries only from the evidence provided.
- Score top 5 per tier on M1-M7 (0-3 each).
- Output ONLY: Deliverable 1 summary count, Deliverable 2 summary count, LOW TIER TOP 5 table, HIGH TIER TOP 5 table, PRIMARY PICKS block.
- Real URLs from evidence only; mark gaps as unverified.
- Do not recommend products to sell. Do not mention prior studies.

Markers: M1 pain frequency, M2 secretary/after-hours gap, M3 help-seeking, M4 ability to pay $500-2k/mo, M5 ad/lead friction, M6 AI readiness gap, M7 inquiry complexity.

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


def openai_synthesize(client: httpx.Client, evidence: dict) -> str:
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
                "content": "Blind market research synthesis. Evidence-only. Structured tables required.",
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


def format_raw_markdown(evidence: dict) -> str:
    lines = ["# Run A — Raw Tavily evidence", ""]
    for tier, block in evidence.items():
        lines.append(f"## {tier}")
        lines.append("")
        for entry in block:
            lines.append(f"### Query: {entry['query']}")
            for i, hit in enumerate(entry["hits"], 1):
                snippet = hit["content"].replace("\n", " ")[:200]
                lines.append(f"- **{i}** [{hit['title']}]({hit['url']}): \"{snippet}\"")
            lines.append("")
    return "\n".join(lines)


def main() -> int:
    load_env()
    if not (os.getenv("TAVILY_API_KEY") or "").strip():
        print("TAVILY_API_KEY missing", file=sys.stderr)
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    evidence = {"low_tier": [], "high_tier": []}
    with httpx.Client() as client:
        for q in LOW_QUERIES:
            print(f"search low: {q[:60]}...")
            evidence["low_tier"].append(tavily_search(client, q))
        for q in HIGH_QUERIES:
            print(f"search high: {q[:60]}...")
            evidence["high_tier"].append(tavily_search(client, q))

        raw_json = RAW_DIR / "Run_A_tavily_raw.json"
        raw_json.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
        (RAW_DIR / "Run_A_tavily_raw.md").write_text(format_raw_markdown(evidence), encoding="utf-8")

        print("synthesizing...")
        report = openai_synthesize(client, evidence)

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = OUT_DIR / "Run_A_Cursor_Nova.md"
    body = f"# Run A — Blind Market Discovery (Cursor/Nova stack)\n\n**Generated:** {stamp}\n**Method:** 12 Tavily searches (advanced) + GPT-4o synthesis from evidence only\n\n---\n\n{report}\n\n---\n\nSee raw evidence: `raw/Run_A_tavily_raw.md`\n"
    out.write_text(body, encoding="utf-8")
    print(f"Wrote {out}")
    print("\n--- REPORT ---\n")
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
