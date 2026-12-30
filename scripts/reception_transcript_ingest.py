#!/usr/bin/env python3
"""Ingest CS training transcripts for Kate reception schooling (vision phase 1).

Usage:
  python scripts/reception_transcript_ingest.py path/to/transcript.txt --title "Angry HVAC caller"

Writes a notebook under nova-data/notebooks/reception_vision/ and prints JSON summary.
Phase 2: optional Gemini 2.5 Flash on short clips via separate sense-ingest function.
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT_DIR = REPO / "nova-data" / "notebooks" / "reception_vision"


def analyze_transcript(text: str, title: str) -> dict:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    anger_markers = re.findall(
        r"\b(angry|furious|upset|frustrated|yell|scream|ridiculous|unacceptable)\b",
        text,
        re.I,
    )
    calm_markers = re.findall(
        r"\b(understand|i hear|let me|help you|sorry|appreciate|thank you)\b",
        text,
        re.I,
    )
    return {
        "title": title,
        "line_count": len(lines),
        "char_count": len(text),
        "anger_markers": len(anger_markers),
        "calm_markers": len(calm_markers),
        "studied_at": datetime.now(timezone.utc).isoformat(),
        "notes": (
            "Transcript-only ingest. Extract de-escalation patterns, pacing, and phrase swaps "
            "for trades reception training."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Reception transcript ingest (phase 1 eyes)")
    parser.add_argument("transcript", type=Path, help="Plain text transcript file")
    parser.add_argument("--title", default="", help="Session title")
    args = parser.parse_args()

    text = args.transcript.read_text(encoding="utf-8", errors="replace")
    title = args.title or args.transcript.stem.replace("_", " ")
    summary = analyze_transcript(text, title)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"\W+", "_", title).strip("_")[:80] or "session"
    out_path = OUT_DIR / f"{slug}.md"
    out_path.write_text(
        f"# Reception vision study — {title}\n\n"
        f"**Ingested:** {summary['studied_at']}\n\n"
        f"## Metrics\n\n```json\n{json.dumps(summary, indent=2)}\n```\n\n"
        f"## Transcript\n\n{text.strip()}\n",
        encoding="utf-8",
    )
    print(json.dumps({**summary, "notebook": str(out_path.relative_to(REPO))}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
