#!/usr/bin/env python3
"""One-time backfill: embed nova_memories rows missing vectors (voice recall / query_memory)."""

from __future__ import annotations

import argparse
import asyncio
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src") if (ROOT / "src" / "memory.py").is_file() else str(ROOT))

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env.local")
except ImportError:
    pass

from memory import (  # noqa: E402
    DEFAULT_USER_ID,
    _client_configured,
    _rest,
    embed_text,
)

BACKFILL_CATEGORIES = ("session_summary", "fact", "preference")
PAGE_SIZE = 100
EMBED_DELAY_SEC = 0.15


def fetch_null_embedding_rows(
    user_id: str,
    *,
    categories: tuple[str, ...] = BACKFILL_CATEGORIES,
    limit: int = 500,
) -> list[dict]:
    rows: list[dict] = []
    for cat in categories:
        batch = _rest(
            "nova_memories",
            params={
                "select": "id,category,content,metadata,created_at",
                "category": f"eq.{cat}",
                "embedding": "is.null",
                "order": "created_at.desc",
                "limit": str(min(limit, PAGE_SIZE)),
            },
        )
        if isinstance(batch, list):
            for row in batch:
                if not isinstance(row, dict):
                    continue
                meta = row.get("metadata") or {}
                uid = meta.get("user_id") if isinstance(meta, dict) else None
                if uid and uid != user_id:
                    continue
                content = (row.get("content") or "").strip()
                if len(content) >= 8:
                    rows.append(row)
    return rows


def patch_embedding(row_id: str, embedding: list[float]) -> None:
    _rest(
        "nova_memories",
        method="PATCH",
        params={"id": f"eq.{row_id}"},
        body={"embedding": embedding},
    )


async def run_backfill(*, dry_run: bool, user_id: str, limit: int) -> int:
    if not _client_configured():
        print("FAIL: Supabase not configured")
        return 1

    total_ok = 0
    total_skipped = 0
    total_failed = 0
    pass_num = 0

    while True:
        pass_num += 1
        rows = fetch_null_embedding_rows(user_id, limit=limit)
        if not rows:
            if pass_num == 1:
                print("Nothing to backfill.")
            break
        print(
            f"Pass {pass_num}: {len(rows)} row(s) without embeddings "
            f"(categories: {', '.join(BACKFILL_CATEGORIES)})"
        )

        for row in rows:
            rid = row.get("id")
            cat = row.get("category") or "?"
            content = (row.get("content") or "").strip()
            preview = content[:72].replace("\n", " ")
            if dry_run:
                print(f"  [dry-run] {cat} {rid}: {preview}...")
                total_ok += 1
                continue

            emb = await embed_text(content)
            if not emb:
                print(f"  SKIP embed failed {cat} {rid}")
                total_skipped += 1
                continue
            try:
                patch_embedding(str(rid), emb)
                total_ok += 1
                print(f"  OK {cat} {rid}: {preview}...")
            except Exception as e:
                total_failed += 1
                print(f"  FAIL {cat} {rid}: {e}")

            await asyncio.sleep(EMBED_DELAY_SEC)

        if dry_run:
            break

    print(
        f"Done: embedded={total_ok} skipped={total_skipped} failed={total_failed} "
        f"dry_run={dry_run}"
    )
    return 0 if total_failed == 0 else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Backfill Supabase memory embeddings")
    parser.add_argument("--dry-run", action="store_true", help="List rows only, no API writes")
    parser.add_argument("--user-id", default=DEFAULT_USER_ID)
    parser.add_argument("--limit", type=int, default=500, help="Max rows per category")
    args = parser.parse_args()
    return asyncio.run(run_backfill(dry_run=args.dry_run, user_id=args.user_id, limit=args.limit))


if __name__ == "__main__":
    raise SystemExit(main())
