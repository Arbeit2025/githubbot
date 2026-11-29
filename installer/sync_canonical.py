#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""githubbot 標準セット・インストーラ: 正本同期

正本フォルダ（githubbot-std-2026-10-30）の標準セットが更新されたら、
このスクリプトでインストーラ内のコピーへ取り込む。

  - ワークフロー4本 → workflows/
  - dependabot.yml / labeler.yml → templates/.github/

各ファイルについて、コピー前後の git blob SHA と、変わったかどうかを表示する。
正本フォルダに対象6ファイルのどれか1つでも欠けていたら、何もせず終了する。

使い方:
  python sync_canonical.py <正本フォルダのパス> [--dry-run]

目次 (Units)
  Unit 0: 定数と対応表
  Unit 1: git blob SHA
  Unit 2: 正本フォルダの確認
  Unit 3: 同期の実行
  Unit 4: 引数処理とメイン
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# ---------------------------------------------------------------- Unit 0
BASE_DIR = Path(__file__).resolve().parent
FILE_MAP = [
    ("dependabot-auto-merge.yml", Path("workflows") / "dependabot-auto-merge.yml"),
    ("issue-triage.yml", Path("workflows") / "issue-triage.yml"),
    ("pr-labeler.yml", Path("workflows") / "pr-labeler.yml"),
    ("stale.yml", Path("workflows") / "stale.yml"),
    ("dependabot.yml", Path("templates") / ".github" / "dependabot.yml"),
    ("labeler.yml", Path("templates") / ".github" / "labeler.yml"),
]


# ---------------------------------------------------------------- Unit 1
def git_blob_sha(data):
    """バイト列の git blob SHA を計算する。"""
    header = b"blob " + str(len(data)).encode() + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def file_blob_sha(path):
    """ファイルの git blob SHA。ファイルが無ければ None。"""
    path = Path(path)
    if not path.is_file():
        return None
    return git_blob_sha(path.read_bytes())


# ---------------------------------------------------------------- Unit 2
def missing_canonical_files(canonical_dir):
    """正本フォルダに欠けている対象ファイル名の一覧（純粋関数）。"""
    canonical_dir = Path(canonical_dir)
    return [name for name, _rel in FILE_MAP
            if not (canonical_dir / name).is_file()]


# ---------------------------------------------------------------- Unit 3
def sync_files(canonical_dir, base_dir=BASE_DIR, dry_run=False):
    """正本から base_dir へコピーする。結果の dict リストを返す。

    各要素: {name, dest, before, after, changed, copied}
    before / after は git blob SHA（コピー先が無ければ before は None）。
    dry_run=True のときは実際にはコピーしない。
    """
    canonical_dir = Path(canonical_dir)
    base_dir = Path(base_dir)
    results = []
    for name, rel in FILE_MAP:
        src = canonical_dir / name
        dst = base_dir / rel
        before = file_blob_sha(dst)
        after = file_blob_sha(src)
        changed = before != after
        copied = False
        if changed and not dry_run:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(src.read_bytes())
            copied = True
        results.append({"name": name, "dest": str(rel), "before": before,
                        "after": after, "changed": changed,
                        "copied": copied})
    return results


def print_sync_report(results, dry_run):
    for r in results:
        before = r["before"] if r["before"] else "(なし)"
        mark = "変更" if r["changed"] else "同じ"
        action = ""
        if r["copied"]:
            action = "（コピーしました）"
        elif r["changed"] and dry_run:
            action = "（dry-run のためコピーしません）"
        print(f"  {r['name']}: {before} -> {r['after']} [{mark}]{action}")
    n = sum(1 for r in results if r["changed"])
    print(f"対象 {len(results)} 件中、変更 {n} 件")


# ---------------------------------------------------------------- Unit 4
def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="正本フォルダの標準セットをインストーラ内コピーへ同期する")
    p.add_argument("canonical", help="正本フォルダのパス")
    p.add_argument("--dry-run", action="store_true",
                   help="コピーせず、SHA と変更の有無だけ表示する")
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    canonical = Path(args.canonical)
    if not canonical.is_dir():
        print(f"!! 正本フォルダがありません: {canonical}", file=sys.stderr)
        return 2
    missing = missing_canonical_files(canonical)
    if missing:
        print("!! 正本フォルダに対象ファイルが欠けています: "
              + ", ".join(missing), file=sys.stderr)
        return 2
    results = sync_files(canonical, dry_run=args.dry_run)
    print_sync_report(results, args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
