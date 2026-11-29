#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""githubbot triage labels アクションの実行部

GitHub の issues / pull_request イベントを受け取り、bot/label_logic.py の
標準ルールでラベルを計算する。apply が有効でトークンがある場合だけ
gh CLI でラベルを付与する（bot 本体は従来どおり書き込みをしない。
このファイルが Marketplace アクションとしての「任意の書き込み経路」）。

入力は環境変数で受け取る:
  GITHUB_EVENT_PATH   イベント payload (JSON) のパス（Actions が設定）
  GITHUB_EVENT_NAME   イベント名（表示用）
  GITHUB_REPOSITORY   owner/repo（gh の対象指定用、Actions が設定）
  GITHUB_OUTPUT       labels 出力の書き込み先（Actions が設定）
  GITHUBBOT_APPLY     "true" で付与、"false" で dry-run（action.yml の input apply）
  GITHUBBOT_TOKEN     gh に渡すトークン（action.yml の input github-token）
  GITHUBBOT_FILES     テスト/ローカル用: PR の変更ファイル（カンマ区切り）で上書き
  GITHUBBOT_LINES     テスト/ローカル用: PR の変更行数で上書き

使い方（ローカル確認）:
  GITHUB_EVENT_PATH=event.json GITHUBBOT_APPLY=false python action/run_action.py

目次 (Units)
  Unit 0: 定数とパス
  Unit 1: 入力の読み取り（環境変数とイベント payload）
  Unit 2: イベント判定（issue / PR / 対象外）
  Unit 3: PR の変更ファイル取得（gh api / 上書き）
  Unit 4: ラベル計算（label_logic の呼び出し）
  Unit 5: ラベル付与（gh edit / dry-run）
  Unit 6: 出力（GITHUB_OUTPUT とサマリ表示）
  Unit 7: メイン
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# ---------------------------------------------------------------- Unit 0
# bot/ はリポジトリ直下（このファイルの親の親）にある
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bot.label_logic import triage_issue, triage_pr  # noqa: E402

TRUE_VALUES = {"1", "true", "yes", "on"}

# ---------------------------------------------------------------- Unit 1
def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def apply_requested() -> bool:
    """付与モードかどうか。GITHUBBOT_APPLY を優先し、なければ INPUT_APPLY。"""
    raw = env("GITHUBBOT_APPLY") or env("INPUT_APPLY") or "true"
    return raw.strip().lower() in TRUE_VALUES


def token() -> str:
    """gh に渡すトークン。GITHUBBOT_TOKEN を優先し、GH_TOKEN / INPUT_GITHUB-TOKEN も見る。"""
    return env("GITHUBBOT_TOKEN") or env("GH_TOKEN") or env("INPUT_GITHUB-TOKEN")


def load_event() -> dict | None:
    path = env("GITHUB_EVENT_PATH")
    if not path:
        return None
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception as e:
        print(f"::warning::イベント payload を読めませんでした: {e}")
        return None

# ---------------------------------------------------------------- Unit 2
def classify(event: dict) -> tuple[str, dict] | None:
    """(種別, 対象オブジェクト) を返す。対象外イベントは None。

    pull_request キーがあれば PR。issue キーがあれば issue
    （issue に pull_request リンクが付いている場合は PR のコメント系
    イベントなので、番号はそのまま PR として扱う）。
    """
    if "pull_request" in event:
        return "pr", event["pull_request"]
    issue = event.get("issue")
    if issue:
        if "pull_request" in issue:
            return "pr", issue
        return "issue", issue
    return None

# ---------------------------------------------------------------- Unit 3
def pr_files(repo: str, number: int, tok: str) -> list[str]:
    """PR の変更ファイル一覧。GITHUBBOT_FILES の上書きが最優先。

    次に gh api で取得する。取得できない場合は空リスト（ファイル由来の
    ラベルは付かないが、タイトルとサイズのラベルは計算できる）。
    """
    override = env("GITHUBBOT_FILES")
    if override:
        return [f.strip() for f in override.split(",") if f.strip()]
    if not tok or not repo:
        return []
    cmd = ["gh", "api", f"repos/{repo}/pulls/{number}/files",
           "--paginate", "--jq", ".[].filename"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           env={**os.environ, "GH_TOKEN": tok})
    except Exception as e:
        print(f"::warning::gh api の実行に失敗しました: {e}")
        return []
    if r.returncode != 0:
        print(f"::warning::変更ファイルを取得できませんでした: {r.stderr.strip()}")
        return []
    return [line.strip() for line in r.stdout.splitlines() if line.strip()]


def pr_lines(pr: dict) -> int:
    """PR の変更行数。GITHUBBOT_LINES の上書きが最優先、次に payload の値。"""
    override = env("GITHUBBOT_LINES")
    if override:
        try:
            return int(override)
        except ValueError:
            pass
    return int(pr.get("additions", 0)) + int(pr.get("deletions", 0))

# ---------------------------------------------------------------- Unit 4
def compute_labels(kind: str, obj: dict, repo: str, tok: str):
    """label_logic でラベルを計算し (labels, reasons) を返す。"""
    title = obj.get("title") or ""
    if kind == "issue":
        plan = triage_issue(title, obj.get("body") or "")
    else:
        number = int(obj.get("number", 0))
        files = pr_files(repo, number, tok)
        plan = triage_pr(title, files, pr_lines(obj))
    return plan.labels, plan.reasons

# ---------------------------------------------------------------- Unit 5
def apply_labels(kind: str, repo: str, number: int, labels: list[str], tok: str) -> bool:
    """gh でラベルを付与する。成功したら True。"""
    sub = "issue" if kind == "issue" else "pr"
    cmd = ["gh", sub, "edit", str(number), "--add-label", ",".join(labels)]
    if repo:
        cmd += ["-R", repo]
    r = subprocess.run(cmd, capture_output=True, text=True,
                       env={**os.environ, "GH_TOKEN": tok})
    if r.returncode != 0:
        print(f"::error::ラベル付与に失敗しました: {r.stderr.strip()}")
        print("対象リポジトリに同名のラベルが存在するか確認してください"
              "（標準ラベルは installer/labels.json で定義されています）。")
        return False
    return True

# ---------------------------------------------------------------- Unit 6
def write_output(labels: list[str]) -> None:
    out = env("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"labels={','.join(labels)}\n")


def print_summary(kind: str, number: int, labels: list[str],
                  reasons: dict, mode: str) -> None:
    print(f"githubbot triage: {kind} #{number} [{mode}]")
    if labels:
        for label in labels:
            reason = reasons.get(label, "")
            print(f"  - {label}" + (f" ({reason})" if reason else ""))
    else:
        print("  （付けるラベルはありません）")

# ---------------------------------------------------------------- Unit 7
def main() -> int:
    event = load_event()
    if event is None:
        print("::notice::イベント payload がないため、何もせず終了します。")
        return 0
    classified = classify(event)
    if classified is None:
        name = env("GITHUB_EVENT_NAME") or "unknown"
        print(f"::notice::対象外のイベントです（{name}）: issue / pull_request を含まないため終了します。")
        return 0
    kind, obj = classified
    number = int(obj.get("number", 0))
    repo = env("GITHUB_REPOSITORY")
    tok = token()

    labels, reasons = compute_labels(kind, obj, repo, tok)
    write_output(labels)

    if not labels:
        print_summary(kind, number, labels, reasons, "no labels")
        return 0
    if apply_requested() and tok:
        if not apply_labels(kind, repo, number, labels, tok):
            return 1
        print_summary(kind, number, labels, reasons, "applied")
    else:
        mode = "dry-run" if not apply_requested() else "dry-run (トークンなし)"
        print_summary(kind, number, labels, reasons, mode)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
