#!/usr/bin/env python3
"""Phase 2 eyes: OpenAI gpt-4o-mini vision on keyframes from an approved playlist item.

Requires: OPENAI_API_KEY, ffmpeg on PATH, approved transcript already ingested (phase 1).

Usage:
  python scripts/reception_vision_ingest.py --id 1 --video path/to/clip.mp4
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT_DIR = REPO / "nova-data" / "notebooks" / "reception_vision"
PROGRESS_PATH = REPO / "nova-data" / "schooling_progress.json"


def extract_frames(video: Path, count: int = 6) -> list[Path]:
    tmp = Path(tempfile.mkdtemp(prefix="nova-frames-"))
    pattern = tmp / "frame_%03d.jpg"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(video),
            "-vf",
            f"select=not(mod(n\\,{max(1, count)})),scale=768:-1",
            "-frames:v",
            str(count),
            str(pattern),
        ],
        check=True,
        capture_output=True,
    )
    return sorted(tmp.glob("frame_*.jpg"))


def analyze_frames(title: str, frames: list[Path], api_key: str) -> str:
    import urllib.request

    parts = [
        {
            "type": "text",
            "text": (
                f"Reception training analysis for: {title}. "
                "Describe caller emotional posture, agent pacing, de-escalation moves, "
                "and 3 do-this / never-do-this bullets for trades phone intake. Plain text."
            ),
        }
    ]
    for frame in frames[:8]:
        b64 = base64.standard_b64encode(frame.read_bytes()).decode("ascii")
        parts.append(
            {
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{b64}", "detail": "low"},
            }
        )

    body = json.dumps(
        {
            "model": "gpt-4o-mini",
            "messages": [{"role": "user", "content": parts}],
            "max_tokens": 1200,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"].strip()


def bump_vision() -> None:
    progress = {"summary": {"vision": {"done": 0, "total": 10}}}
    if PROGRESS_PATH.is_file():
        progress = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    vision = progress.setdefault("summary", {}).setdefault("vision", {"done": 0, "total": 10})
    vision["done"] = min(vision.get("total", 10), vision.get("done", 0) + 1)
    PROGRESS_PATH.write_text(json.dumps(progress, indent=2), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--id", type=int, required=True)
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--title", default="Reception vision clip")
    args = parser.parse_args()

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        print("OPENAI_API_KEY required", file=sys.stderr)
        return 1
    if not args.video.is_file():
        print(f"Video not found: {args.video}", file=sys.stderr)
        return 1

    frames = extract_frames(args.video)
    analysis = analyze_frames(args.title, frames, api_key)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    slug = f"vision_{args.id}"
    out = OUT_DIR / f"{slug}.md"
    out.write_text(
        f"# Vision study #{args.id} — {args.title}\n\n"
        f"**At:** {datetime.now(timezone.utc).isoformat()}\n\n{analysis}\n",
        encoding="utf-8",
    )
    bump_vision()
    print(f"Wrote {out.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
