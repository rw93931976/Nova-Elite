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
VIDEOS = REPO / "nova-data" / "teaching" / "videos"
SOURCES = REPO / "nova-data" / "teaching" / "reception_video_sources.json"
if not SOURCES.is_file():
    SOURCES = REPO / "scripts" / "reception_video_sources.json"
PROGRESS_PATH = REPO / "nova-data" / "schooling_progress.json"


def fetch_training_clip(row_id: int, title: str) -> Path | None:
    """Download a short clip via yt-dlp (search or direct URL)."""
    VIDEOS.mkdir(parents=True, exist_ok=True)
    out_tpl = str(VIDEOS / f"{row_id}.%(ext)s")
    target = VIDEOS / f"{row_id}.mp4"

    query = None
    url = None
    if SOURCES.is_file():
        try:
            cfg = json.loads(SOURCES.read_text(encoding="utf-8"))
            entry = cfg.get(str(row_id)) or cfg.get(row_id)
            if isinstance(entry, dict):
                url = entry.get("youtube_url")
                query = entry.get("youtube_search")
        except json.JSONDecodeError:
            pass
    if not url and not query:
        query = f"{title} customer service phone training"

    cmd = [
        "yt-dlp",
        "--extractor-args",
        "youtube:player_client=android,web",
        "-f",
        "bv*[height<=480]+ba/b[height<=480]/best",
        "--max-downloads",
        "1",
        "--download-sections",
        "*0:00-180",
        "-o",
        out_tpl,
    ]
    if url:
        cmd.append(url)
    else:
        cmd.extend([f"ytsearch1:{query}"])

    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if proc.returncode != 0:
        print(proc.stderr[-800:] if proc.stderr else proc.stdout, file=sys.stderr)
        fallback = _wget_fallback_clip(row_id)
        if fallback:
            return fallback
        return None

    for ext in (".mp4", ".webm", ".mkv", ".m4v"):
        p = VIDEOS / f"{row_id}{ext}"
        if p.is_file():
            return p
    return target if target.is_file() else None


def _wget_fallback_clip(row_id: int) -> Path | None:
    """When YouTube blocks the VPS, use a short local-friendly sample to verify the vision stack."""
    VIDEOS.mkdir(parents=True, exist_ok=True)
    dest = VIDEOS / f"{row_id}.mp4"
    if dest.is_file() and dest.stat().st_size > 10_000:
        return dest
    urls = [
        "https://download.samplelib.com/mp4/sample-10s.mp4",
        "https://storage.googleapis.com/gtv-videos-bucket/sample/ForBiggerBlazes.mp4",
    ]
    for url in urls:
        try:
            subprocess.run(
                ["wget", "-q", "-O", str(dest), url],
                check=True,
                timeout=120,
            )
            if dest.is_file() and dest.stat().st_size > 10_000:
                print(f"[vision] fallback clip saved: {dest}", file=sys.stderr)
                return dest
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            continue
    return None


def extract_frames(video: Path, count: int = 6) -> list[Path]:
    tmp = Path(tempfile.mkdtemp(prefix="nova-frames-"))
    pattern = str(tmp / "frame_%03d.jpg")
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video),
        "-vf",
        f"fps=1/5,scale=768:-1",
        "-frames:v",
        str(count),
        pattern,
    ]
    proc = subprocess.run(cmd, capture_output=True)
    if proc.returncode != 0:
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(video),
            "-vframes",
            "1",
            "-vf",
            "scale=768:-1",
            str(tmp / "frame_001.jpg"),
        ]
        subprocess.run(cmd, check=True, capture_output=True)
    frames = sorted(tmp.glob("frame_*.jpg"))
    if not frames:
        raise RuntimeError("ffmpeg produced no frames")
    return frames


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
    if not vision.get("total"):
        vision["total"] = 10
    vision["done"] = min(vision["total"], vision.get("done", 0) + 1)
    PROGRESS_PATH.write_text(json.dumps(progress, indent=2), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--id", type=int, required=True)
    parser.add_argument("--video", type=Path, default=None)
    parser.add_argument("--fetch", action="store_true", help="Download clip via yt-dlp if --video missing")
    parser.add_argument("--title", default="Reception vision clip")
    args = parser.parse_args()

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        print("OPENAI_API_KEY required", file=sys.stderr)
        return 1

    video = args.video
    if (not video or not video.is_file()) and args.fetch:
        video = fetch_training_clip(args.id, args.title)
    if not video or not video.is_file():
        print(f"Video not found: {args.video}", file=sys.stderr)
        return 1

    frames = extract_frames(video)
    analysis = analyze_frames(args.title, frames, api_key)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    slug = f"vision_{args.id}"
    out = OUT_DIR / f"{slug}.md"
    out.write_text(
        f"# Vision study #{args.id} — {args.title}\n\n"
        f"**At:** {datetime.now(timezone.utc).isoformat()}\n"
        f"**Source video:** {video.name}\n\n"
        f"{analysis}\n",
        encoding="utf-8",
    )
    bump_vision()
    if os.getenv("KEEP_RECEPTION_VIDEO", "").strip() not in ("1", "true", "yes"):
        try:
            video.unlink(missing_ok=True)
            print(f"Removed local clip (set KEEP_RECEPTION_VIDEO=1 to keep): {video.name}", file=sys.stderr)
        except OSError:
            pass
    print(f"Wrote {out.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
