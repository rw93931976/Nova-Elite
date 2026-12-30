#!/usr/bin/env python3
"""Process approved reception playlist rows — one item per cron tick."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PLAYLIST = REPO / "nova-data" / "teaching" / "reception_training_playlist.md"
TRANSCRIPTS = REPO / "nova-data" / "teaching" / "transcripts"
VIDEOS = REPO / "nova-data" / "teaching" / "videos"
OUT_DIR = REPO / "nova-data" / "notebooks" / "reception_vision"
PROGRESS_PATH = REPO / "nova-data" / "schooling_progress.json"
INGEST_SCRIPT = REPO / "scripts" / "reception_transcript_ingest.py"
VISION_SCRIPT = REPO / "scripts" / "reception_vision_ingest.py"
STATE_PATH = REPO / "nova-data" / "reception_playlist_state.json"


def parse_playlist(text: str) -> list[dict]:
    rows: list[dict] = []
    for line in text.splitlines():
        if not line.startswith("|") or line.startswith("| #") or line.startswith("|---"):
            continue
        parts = [p.strip() for p in line.split("|")[1:-1]]
        if len(parts) < 5 or not parts[0].isdigit():
            continue
        rows.append(
            {
                "id": int(parts[0]),
                "title": parts[1],
                "why": parts[2],
                "source": parts[3],
                "status": parts[4].lower(),
            }
        )
    return rows


def transcript_for_row(row_id: int) -> Path | None:
    matches = sorted(TRANSCRIPTS.glob(f"{row_id}_*.txt")) + sorted(TRANSCRIPTS.glob(f"{row_id}.txt"))
    return matches[0] if matches else None


def video_for_row(row_id: int) -> Path | None:
    for ext in (".mp4", ".webm", ".mkv"):
        p = VIDEOS / f"{row_id}{ext}"
        if p.is_file():
            return p
    matches = sorted(VIDEOS.glob(f"{row_id}_*{ext}")) if False else []
    for p in sorted(VIDEOS.glob(f"{row_id}_*")):
        if p.suffix.lower() in {".mp4", ".webm", ".mkv"}:
            return p
    return None


def load_state() -> dict:
    if STATE_PATH.is_file():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {"last_id": 0}


def save_state(state: dict) -> None:
    STATE_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")


def next_row(rows: list[dict], approved_only: bool, row_id: int | None) -> dict | None:
    if row_id:
        return next((r for r in rows if r["id"] == row_id), None)
    pool = [r for r in rows if r["status"] not in ("skip",)]
    if approved_only:
        pool = [r for r in pool if r["status"] == "approved"]
    if not pool:
        pool = [r for r in rows if r["status"] == "ingested"]
    if not pool:
        return None
    state = load_state()
    last = int(state.get("last_id") or 0)
    pool.sort(key=lambda r: r["id"])
    for r in pool:
        if r["id"] > last and r["status"] == "approved":
            return r
    for r in pool:
        if r["status"] == "approved":
            return r
    return pool[0]


def bump_vision_progress(n: int = 1) -> None:
    progress = {"completed": [], "summary": {}}
    if PROGRESS_PATH.is_file():
        try:
            progress = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    summary = progress.setdefault("summary", {})
    vision = summary.setdefault("vision", {"done": 0, "total": 10})
    vision["total"] = max(10, vision.get("total", 10))
    vision["done"] = min(vision["total"], vision.get("done", 0) + n)
    progress["updated_at"] = datetime.now(timezone.utc).isoformat()
    PROGRESS_PATH.write_text(json.dumps(progress, indent=2), encoding="utf-8")


def mark_ingested(row_id: int) -> None:
    text = PLAYLIST.read_text(encoding="utf-8")
    text = re.sub(
        rf"(\| {row_id} \|[^\n]*\| )approved(\s*\|)",
        r"\1ingested\2",
        text,
        count=1,
    )
    PLAYLIST.write_text(text, encoding="utf-8")


def text_study(row: dict) -> str:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY missing for text-fallback study")

    prompt = (
        f"Reception training study for trades phone agents (HVAC/plumbing/electrical).\n"
        f"Topic: {row['title']}\n"
        f"Goal: {row['why']}\n\n"
        "Write a practical playbook: caller scenarios, sample phrases, de-escalation steps, "
        "what never to promise, when to escalate to the owner. End with do-this / never-do-this bullets."
    )
    body = json.dumps(
        {
            "model": "gpt-4o-mini",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 1400,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=body,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"].strip()


def write_notebook(row: dict, body: str, tag: str) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"\W+", "_", row["title"]).strip("_")[:70]
    out = OUT_DIR / f"playlist_{row['id']}_{slug}.md"
    out.write_text(
        f"# Playlist #{row['id']} — {row['title']}\n\n"
        f"**Tag:** {tag}\n"
        f"**At:** {datetime.now(timezone.utc).isoformat()}\n\n{body}\n",
        encoding="utf-8",
    )
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--approved-only", action="store_true")
    parser.add_argument("--text-fallback", action="store_true")
    parser.add_argument("--try-vision", action="store_true")
    parser.add_argument("--id", type=int)
    args = parser.parse_args()

    if not PLAYLIST.is_file():
        print(f"Missing playlist: {PLAYLIST}", file=sys.stderr)
        return 1

    TRANSCRIPTS.mkdir(parents=True, exist_ok=True)
    VIDEOS.mkdir(parents=True, exist_ok=True)
    rows = parse_playlist(PLAYLIST.read_text(encoding="utf-8"))
    row = next_row(rows, args.approved_only, args.id)
    if not row:
        print("No playlist rows to process.")
        return 0

    if row["status"] == "ingested" and not args.id:
        print(f"Cycle item #{row['id']} (already ingested — re-study ok)")
    elif row["status"] not in ("approved", "ingested"):
        print(f"No approved rows ready (next pending #{row['id']}).")
        return 0

    video = video_for_row(row["id"]) if args.try_vision else None
    if args.try_vision and not video:
        subprocess.run(
            [
                sys.executable,
                str(REPO / "scripts" / "reception_vision_ingest.py"),
                "--id",
                str(row["id"]),
                "--fetch",
                "--title",
                row["title"],
            ],
            check=False,
            env=os.environ.copy(),
        )
        save_state({"last_id": row["id"]})
        print(f"Vision ingest (fetch+analyze) for #{row['id']}")
        return 0
    if video and (REPO / "scripts" / "reception_vision_ingest.py").is_file() and os.getenv("OPENAI_API_KEY"):
        subprocess.run(
            [
                sys.executable,
                str(VISION_SCRIPT),
                "--id",
                str(row["id"]),
                "--video",
                str(video),
                "--title",
                row["title"],
            ],
            check=False,
        )
        save_state({"last_id": row["id"]})
        print(f"Vision ingest for #{row['id']}")
        return 0

    tx = transcript_for_row(row["id"])
    if tx:
        subprocess.run(
            [sys.executable, str(INGEST_SCRIPT), str(tx), "--title", row["title"]],
            check=True,
        )
        tag = "transcript"
    elif args.text_fallback:
        content = text_study(row)
        write_notebook(row, content, "text-fallback")
        tag = "text-fallback"
    else:
        print(f"[skip] #{row['id']} — no transcript; use --text-fallback")
        return 0

    if row["status"] == "approved":
        mark_ingested(row["id"])
    bump_vision_progress(1)
    save_state({"last_id": row["id"]})
    print(f"Processed #{row['id']} via {tag}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
