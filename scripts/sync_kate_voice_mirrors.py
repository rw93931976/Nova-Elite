#!/usr/bin/env python3
"""Keep Kate voice Python mirrors identical before deploy.

SSOT:
  - Agent spine: repo root ``agent-droplet.py`` → ``src/agent.py`` + ``src/agent-droplet.py``
  - Voice bundle modules (same 16 as ``deploy-voice-droplet.sh`` VOICE_PY):
    **root wins** — edit root, then this script copies root → src.
    (Ray Dec 13: old src→root direction could wipe Nov 27 mail-intent fixes.)

Run from repo root:
  python scripts/sync_kate_voice_mirrors.py
  python scripts/sync_kate_voice_mirrors.py --check   # exit 1 if drift
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"

VOICE_PY = (
    "memory.py",
    "hotline_relay.py",
    "archive_query.py",
    "archive_upload.py",
    "web_search.py",
    "syllabus_append.py",
    "voice_grounding.py",
    "voice_ops_router.py",
    "voice_turn_router.py",
    "street_lab_intent.py",
    "study_tracks_intent.py",
    "voice_brand_guard.py",
    "msah_site_assistant_lib.py",
    "voice_truth_layer.py",
    "mail_deliverability_intent.py",
    "mail_send_calendar_intent.py",
    "msah_mail_ops_intent.py",
)

AGENT_ROOT = ROOT / "agent-droplet.py"
AGENT_SRC = SRC / "agent.py"
AGENT_SRC_ALT = SRC / "agent-droplet.py"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _sync_agent(*, check_only: bool) -> list[str]:
    issues: list[str] = []
    if not AGENT_ROOT.is_file():
        issues.append("missing agent-droplet.py at repo root")
        return issues
    root_h = _sha(AGENT_ROOT)
    for dest in (AGENT_SRC, AGENT_SRC_ALT):
        if not dest.is_file():
            issues.append(f"missing {dest.relative_to(ROOT)}")
            continue
        if _sha(dest) != root_h:
            issues.append(f"drift {dest.relative_to(ROOT)} != agent-droplet.py")
            if not check_only:
                shutil.copy2(AGENT_ROOT, dest)
    return issues


def _sync_voice_module(name: str, *, check_only: bool) -> list[str]:
    issues: list[str] = []
    root_p = ROOT / name
    src_p = SRC / name
    if root_p.is_file() and src_p.is_file():
        if _sha(root_p) != _sha(src_p):
            issues.append(f"drift {name} root vs src")
            if not check_only:
                shutil.copy2(root_p, src_p)
    elif src_p.is_file() and not root_p.is_file():
        if not check_only:
            shutil.copy2(src_p, root_p)
    elif root_p.is_file() and not src_p.is_file():
        if not check_only:
            shutil.copy2(root_p, src_p)
    else:
        issues.append(f"missing {name} in root and src")
    return issues


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="Report drift only; exit 1 if any")
    args = ap.parse_args()
    all_issues: list[str] = []
    all_issues.extend(_sync_agent(check_only=args.check))
    for name in VOICE_PY:
        all_issues.extend(_sync_voice_module(name, check_only=args.check))

    if args.check:
        if all_issues:
            for line in all_issues:
                print(line, file=sys.stderr)
            return 1
        print("Kate voice mirrors OK")
        return 0

    fixed = [i for i in all_issues if i.startswith("drift") or i.startswith("missing")]
    if fixed:
        print("synced:", ", ".join(fixed))
    else:
        print("Kate voice mirrors already aligned")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
