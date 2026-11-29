#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""githubbot 標準セット・インストーラ

新しいツール用リポジトリに「githubbot 標準セット」（標準ファイル群・
ワークフロー4本・ラベル一式・About 設定・自動マージ有効化）を一括で適用する。

自分の PC で実行すること。本人の git / gh 認証を使うので、
GitHub App では書けない .github/workflows/ まで含めて push できる。

使い方:
  python setup_repo.py <repo-name> [--description "..."] [--topics a,b,c]
                         [--private] [--homepage URL] [--existing] [--dry-run]

目次 (Units)
  Unit 0: 定数とパス
  Unit 1: コマンド実行とエラー処理
  Unit 2: 絵文字チェック
  Unit 3: テンプレート読み込みと描画
  Unit 4: 実行計画 (build_plan)
  Unit 5: リポジトリの用意（作成 / クローン）
  Unit 6: ファイル配置
  Unit 7: コミットとプッシュ
  Unit 8: ラベル作成
  Unit 9: About 設定と自動マージ有効化
  Unit 10: 検証チェックリスト
  Unit 11: 引数処理とメイン
"""
from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# ---------------------------------------------------------------- Unit 0
BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
WORKFLOWS_DIR = BASE_DIR / "workflows"
LABELS_JSON = BASE_DIR / "labels.json"
COMMIT_MESSAGE = "Apply githubbot standard set"
WORKFLOW_NAMES = [
    "dependabot-auto-merge.yml",
    "issue-triage.yml",
    "pr-labeler.yml",
    "stale.yml",
]


@dataclass
class Config:
    repo: str
    description: str
    topics: list = field(default_factory=list)
    private: bool = False
    homepage: str | None = None
    existing: bool = False
    dry_run: bool = False


# ---------------------------------------------------------------- Unit 1
def run(cmd, cwd=None, check=True):
    """コマンドを実行する。失敗したら出力を見せて即終了する。"""
    print("+ " + shlex.join([str(c) for c in cmd]))
    proc = subprocess.run(
        [str(c) for c in cmd],
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.stdout.strip():
        print(proc.stdout.rstrip())
    if check and proc.returncode != 0:
        print(f"!! コマンドが失敗しました (exit {proc.returncode}): "
              f"{shlex.join([str(c) for c in cmd])}", file=sys.stderr)
        if proc.stderr.strip():
            print(proc.stderr.rstrip(), file=sys.stderr)
        raise SystemExit(1)
    return proc


def ask(text):
    try:
        return input(text).strip().lower()
    except EOFError:
        return ""


# ---------------------------------------------------------------- Unit 2
_EMOJI_RANGES = [
    (0x1F000, 0x1FAFF),  # 記号・絵文字・旗など
    (0x2600, 0x27BF),    # 天気・星・丁バット類
    (0x2B00, 0x2BFF),    # 星・矢印類
    (0x3030, 0x3030),
    (0x303D, 0x303D),
    (0x3297, 0x3297),
    (0x3299, 0x3299),
    (0xFE0F, 0xFE0F),    # 絵文字バリエーションセレクタ
]


def contains_emoji(text):
    """GitHub About の説明文に絵文字が含まれていないか判定する。"""
    for ch in text:
        cp = ord(ch)
        for lo, hi in _EMOJI_RANGES:
            if lo <= cp <= hi:
                return True
    return False


# ---------------------------------------------------------------- Unit 3
def load_labels():
    return json.loads(LABELS_JSON.read_text(encoding="utf-8"))


def render_text(text, cfg):
    """{{REPO_NAME}} / {{DESCRIPTION}} の2つだけを置換する（Jinja 記法には触れない）。"""
    return text.replace("{{REPO_NAME}}", cfg.repo).replace(
        "{{DESCRIPTION}}", cfg.description)


def template_targets():
    """templates/ 配下の (元ファイル, リポジトリ内での相対パス) 一覧。"""
    pairs = []
    for src in sorted(TEMPLATES_DIR.rglob("*")):
        if src.is_file():
            pairs.append((src, src.relative_to(TEMPLATES_DIR)))
    return pairs


def label_command(label):
    cmd = ["gh", "label", "create", label["name"],
           "--color", label["color"], "--force"]
    if label.get("description"):
        cmd += ["--description", label["description"]]
    return cmd


# ---------------------------------------------------------------- Unit 4
def build_plan(cfg):
    """実行計画を組み立てる（--dry-run の表示とテストが使う）。"""
    steps = []
    if cfg.existing:
        create_cmd = ["gh", "repo", "clone", cfg.repo]
        title = "既存リポジトリをクローン"
    else:
        create_cmd = ["gh", "repo", "create", cfg.repo,
                      "--private" if cfg.private else "--public", "--clone"]
        title = "リポジトリを作成してクローン"
    steps.append({"kind": "prepare-repo", "title": title,
                  "lines": ["run: " + shlex.join(create_cmd),
                            f"作業フォルダ: ./{cfg.repo}（既にあれば再利用）"]})

    lines = [f"write: {rel} (templates/{rel})"
             for _src, rel in template_targets()]
    lines += [f"write: .github/workflows/{name} (workflows/{name})"
              for name in WORKFLOW_NAMES]
    steps.append({"kind": "write-files", "title": "標準ファイルを配置",
                  "lines": lines})

    steps.append({"kind": "commit-push", "title": "コミットして push",
                  "lines": ["run: git add -A",
                            f'run: git commit -m "{COMMIT_MESSAGE}"（変更がある場合）',
                            "run: git push -u origin HEAD"]})

    labels = load_labels()
    steps.append({"kind": "labels", "title": f"ラベルを作成（{len(labels)}件）",
                  "lines": ["run: " + shlex.join(label_command(l))
                            for l in labels]})

    lines = ["run: " + shlex.join(
        ["gh", "repo", "edit", "--description", cfg.description])]
    if cfg.topics:
        cmd = ["gh", "repo", "edit"]
        for t in cfg.topics:
            cmd += ["--add-topic", t]
        lines.append("run: " + shlex.join(cmd))
    if cfg.homepage:
        lines.append("run: " + shlex.join(
            ["gh", "repo", "edit", "--homepage", cfg.homepage]))
    lines.append("run: gh repo edit --enable-auto-merge"
                 "（失敗したら gh api PATCH allow_auto_merge=true で代替）")
    steps.append({"kind": "settings", "title": "About 設定と自動マージ有効化",
                  "lines": lines})

    steps.append({"kind": "verify", "title": "検証チェックリスト",
                  "lines": ["read-back: ラベル件数 / 説明文 / トピック / "
                            "自動マージ / ワークフロー配置"]})
    return steps


def print_plan(plan):
    print("=== 実行計画 (--dry-run) ===")
    for i, step in enumerate(plan, 1):
        print(f"\n[{i}] {step['title']}")
        for line in step["lines"]:
            print("    " + line)
    print("\n(dry-run のため、何も変更していません)")


# ---------------------------------------------------------------- Unit 5
def exec_prepare_repo(cfg, ctx):
    repo_dir = Path.cwd() / cfg.repo
    ctx["repo_dir"] = repo_dir
    if repo_dir.exists():
        print(f"フォルダ {repo_dir} が既にあるので再利用します。")
        return
    if cfg.existing:
        run(["gh", "repo", "clone", cfg.repo], cwd=Path.cwd())
    else:
        run(["gh", "repo", "create", cfg.repo,
             "--private" if cfg.private else "--public", "--clone"],
            cwd=Path.cwd())


# ---------------------------------------------------------------- Unit 6
def _place_file(dst, data, report):
    if dst.exists():
        if dst.read_bytes() == data:
            report.append(f"同じ（スキップ）: {dst.name}")
            return
        ans = ask(f"{dst} は既存の内容と違います。上書きしますか? [y/N] ")
        if ans not in ("y", "yes"):
            report.append(f"既存を保持（スキップ）: {dst}")
            return
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)
    report.append(f"配置: {dst}")


def exec_write_files(cfg, ctx):
    repo_dir = ctx["repo_dir"]
    report = []
    for src, rel in template_targets():
        text = src.read_text(encoding="utf-8")
        data = render_text(text, cfg).encode("utf-8")
        _place_file(repo_dir / rel, data, report)
    for name in WORKFLOW_NAMES:
        data = (WORKFLOWS_DIR / name).read_bytes()
        _place_file(repo_dir / ".github" / "workflows" / name, data, report)
    for line in report:
        print("  " + line)


# ---------------------------------------------------------------- Unit 7
def exec_commit_push(cfg, ctx):
    repo_dir = ctx["repo_dir"]
    run(["git", "add", "-A"], cwd=repo_dir)
    status = run(["git", "status", "--porcelain"], cwd=repo_dir).stdout.strip()
    if not status:
        print("変更がないため、コミットはスキップします。")
        return
    run(["git", "commit", "-m", COMMIT_MESSAGE], cwd=repo_dir)
    run(["git", "push", "-u", "origin", "HEAD"], cwd=repo_dir)


# ---------------------------------------------------------------- Unit 8
def exec_labels(cfg, ctx):
    repo_dir = ctx["repo_dir"]
    labels = load_labels()
    for label in labels:
        run(label_command(label), cwd=repo_dir)
    print(f"ラベル {len(labels)} 件を作成/更新しました。")


# ---------------------------------------------------------------- Unit 9
def exec_settings(cfg, ctx):
    repo_dir = ctx["repo_dir"]
    run(["gh", "repo", "edit", "--description", cfg.description], cwd=repo_dir)
    if cfg.topics:
        cmd = ["gh", "repo", "edit"]
        for t in cfg.topics:
            cmd += ["--add-topic", t]
        run(cmd, cwd=repo_dir)
    if cfg.homepage:
        run(["gh", "repo", "edit", "--homepage", cfg.homepage], cwd=repo_dir)
    proc = run(["gh", "repo", "edit", "--enable-auto-merge"],
               cwd=repo_dir, check=False)
    if proc.returncode != 0:
        print("gh repo edit での自動マージ有効化に失敗。API で代替します。")
        slug = run(["gh", "repo", "view", "--json", "nameWithOwner",
                    "-q", ".nameWithOwner"], cwd=repo_dir).stdout.strip()
        run(["gh", "api", "-X", "PATCH", f"repos/{slug}",
             "-f", "allow_auto_merge=true"], cwd=repo_dir)


# --------------------------------------------------------------- Unit 10
def exec_verify(cfg, ctx):
    repo_dir = ctx["repo_dir"]
    labels = load_labels()
    checks = []

    def check(name, fn):
        try:
            ok, detail = fn()
        except SystemExit:
            raise
        except Exception as e:  # 読み戻し失敗はチェックリストに落とす
            ok, detail = False, f"確認できず: {e}"
        checks.append((name, ok, detail))

    slug = run(["gh", "repo", "view", "--json", "nameWithOwner",
                "-q", ".nameWithOwner"], cwd=repo_dir).stdout.strip()
    ctx["slug"] = slug

    def c_workflows():
        wf = repo_dir / ".github" / "workflows"
        have = sorted(p.name for p in wf.glob("*.yml")) if wf.exists() else []
        return have == sorted(WORKFLOW_NAMES), f"{len(have)}/4 本"

    def c_labels():
        out = run(["gh", "label", "list", "--limit", "200"],
                  cwd=repo_dir).stdout
        n = len([ln for ln in out.splitlines() if ln.strip()])
        return n >= len(labels), f"{n} 件（標準セット {len(labels)} 件）"

    def c_description():
        out = run(["gh", "repo", "view", "--json", "description",
                   "-q", ".description"], cwd=repo_dir).stdout.strip()
        return out == cfg.description, out or "(空)"

    def c_topics():
        if not cfg.topics:
            return True, "指定なし"
        out = run(["gh", "repo", "view", "--json", "repositoryTopics",
                   "-q", ".repositoryTopics[].name"],
                  cwd=repo_dir).stdout
        have = {ln.strip() for ln in out.splitlines() if ln.strip()}
        return set(cfg.topics) <= have, ", ".join(sorted(have)) or "(なし)"

    def c_auto_merge():
        out = run(["gh", "api", f"repos/{slug}", "--jq", ".allow_auto_merge"],
                  cwd=repo_dir).stdout.strip()
        return out == "true", f"allow_auto_merge={out}"

    check("ワークフロー4本を配置", c_workflows)
    check("ラベルを作成", c_labels)
    check("About の説明文", c_description)
    check("トピック", c_topics)
    check("自動マージ有効化", c_auto_merge)

    print("\n=== 検証チェックリスト ===")
    all_ok = True
    for name, ok, detail in checks:
        all_ok = all_ok and ok
        print(f"  [{'✓' if ok else '✗'}] {name}: {detail}")
    print("すべて完了" if all_ok else "未完了の項目があります（上の ✗ を確認）")


EXECUTORS = {
    "prepare-repo": exec_prepare_repo,
    "write-files": exec_write_files,
    "commit-push": exec_commit_push,
    "labels": exec_labels,
    "settings": exec_settings,
    "verify": exec_verify,
}


# --------------------------------------------------------------- Unit 11
def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="githubbot 標準セットを新しいリポジトリに適用する")
    p.add_argument("repo", nargs="?", help="リポジトリ名")
    p.add_argument("--description", help="About の説明文（絵文字不可）")
    p.add_argument("--topics", default="", help="トピック（カンマ区切り）")
    p.add_argument("--private", action="store_true", help="Private で作成")
    p.add_argument("--homepage", help="About のホームページ URL")
    p.add_argument("--existing", action="store_true",
                   help="既存リポジトリに適用する")
    p.add_argument("--dry-run", action="store_true",
                   help="計画だけ表示して何もしない")
    return p.parse_args(argv)


def resolve_config(args):
    repo = args.repo or ask("リポジトリ名を入力してください: ")
    if not repo or "/" in repo or any(c.isspace() for c in repo):
        print("!! リポジトリ名が不正です。", file=sys.stderr)
        raise SystemExit(2)
    description = args.description
    if description is None:
        description = input("About の説明文を入力してください: ").strip()
    if not description:
        print("!! 説明文が空です。", file=sys.stderr)
        raise SystemExit(2)
    if contains_emoji(description):
        print("!! 説明文に絵文字が含まれています。"
              "GitHub About の説明文には絵文字を入れないルールです。", file=sys.stderr)
        raise SystemExit(2)
    topics = [t.strip() for t in args.topics.split(",") if t.strip()]
    return Config(repo=repo, description=description, topics=topics,
                  private=args.private, homepage=args.homepage,
                  existing=args.existing, dry_run=args.dry_run)


def main(argv=None):
    cfg = resolve_config(parse_args(argv))
    plan = build_plan(cfg)
    if cfg.dry_run:
        print_plan(plan)
        return 0
    ctx = {}
    for step in plan:
        print(f"\n=== {step['title']} ===")
        EXECUTORS[step["kind"]](cfg, ctx)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
