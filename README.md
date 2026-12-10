# githubbot👁️👁️🎥

[![CI](https://github.com/Arbeit2025/githubbot/actions/workflows/ci.yml/badge.svg)](https://github.com/Arbeit2025/githubbot/actions/workflows/ci.yml) [![Release](https://img.shields.io/github/v/release/Arbeit2025/githubbot)](https://github.com/Arbeit2025/githubbot/releases) [![License: MIT](https://img.shields.io/github/license/Arbeit2025/githubbot)](LICENSE)

言語: 日本語 | [English](README.en.md) | [简体中文](README.zh.md) | [한국어](README.ko.md)

自分の GitHub リポジトリを自動整理するための「標準セット」と、その適用ツール。
常駐サーバーは持たず、GitHub Actions 式で Issue 整理・PR ラベル・Dependabot 連携を行う。
個人のリポジトリ運用から生まれたキットで、作者のリポジトリ 100 件超で実際に使われている。

![インストーラのデモ（dry-run の実行計画）](docs/demo.gif)

*インストーラの `--dry-run` で表示される実行計画のデモ。実際の適用もこの計画どおりに進みます。*

## 標準セットの中身

対象リポジトリに配置する一式。

- Issue triage ワークフロー — キーワードからラベル候補を提示し、本文が短い Issue には `needs-info` を付ける
- PR labeler — 変更ファイルに応じたラベルと、PR サイズのラベル（size/S〜XL）を付ける
- stale 管理 — 60 日 + 14 日でクローズ（`pinned` / `security` ラベルは免除）
- Dependabot 設定 — pip と GitHub Actions の更新を追う
- Dependabot PR 自動マージ — リトライと日次スイープ付き（下記）
- ラベル 23 件のセット — `installer/labels.json` が正本
- 新規リポジトリ向けの標準ファイル — Flask の最小スケルトン、README / LICENSE / CONTRIBUTING / SECURITY の雛形、Issue / PR テンプレートなど

## クイックスタート

新規リポジトリへはインストーラで一括適用できる。

前提: Python 3、git、GitHub CLI（`gh`）がインストールされ `gh auth login` 済みであること。
インストーラは自分の PC で実行する（本人の git / gh 認証を使うため、`.github/workflows/` まで push できる）。

```bash
git clone https://github.com/Arbeit2025/githubbot.git
cd githubbot
python installer/setup_repo.py my-new-repo --description "ツールの説明" --topics python,flask --dry-run
```

- `my-new-repo` を作成したいリポジトリ名に置き換える。上の例は計画を表示するだけなので、適用するときは `--dry-run` を外す
- 既存リポジトリへ適用するときは `--existing`
- 選べる項目や詳しい挙動は `installer/README.md` を参照

手作業で 1 件ずつ導入する手順は [導入ガイド](docs/install.md)、自動マージの詳細は [Dependabot 自動マージ](docs/dependabot-auto-merge.md) にある。

## 構成

- `bot/` — ラベル判定の純粋ロジック（`label_logic.py`）と、dry-run 専用 CLI（`triage.py`）。ネットワークなし、実行してもリポジトリは変更されない
- `templates/` — 対象リポジトリへコピーする雛形（`workflows/`、`config/`、`dependabot-auto-merge.yml`）
- `installer/` — 標準セットを新規・既存リポジトリへ一括適用するインストーラ（`setup_repo.py`、`templates/`、`workflows/`、`labels.json`）。適用済みリポジトリの照合（`--verify`）と、正本からの同期（`sync_canonical.py`）もここ
- `docs/` — `design.md`（方式比較と安全の既定値）、`install.md`（導入手順）、`dependabot-auto-merge.md`
- `tests/` — `bot/` の単体テスト

## ローカル検証

```bash
python -m unittest discover -s tests -v
python -m bot.triage --kind issue --title "ログインでエラー" --body "再現手順: ログインすると500エラー"
python -m bot.triage --kind pr --title "docs update" --files docs/a.md,.github/workflows/ci.yml --lines 120
python -m pytest installer/tests
```

ローカルの PR 判定で `--lines` を省略すると、変更行数は 0 として扱われ、サイズラベルは `size/S` になります。

## 導入実績・運用

- 標準セットは作者の公開リポジトリ 100 件超に導入済みで、欠けているリポジトリがないか週次で確認している
- 自動マージワークフローは、PR イベントで auto-merge を有効化するのが基本動作。GitHub API の一時エラー（502 等）で有効化に失敗しても黙って終わらず、30 秒間隔で最大 3 回まで再試行する。さらに毎日 1 回のスイープで、イベントを取り逃した PR を拾い直す（2026-11-28 に自動マージ設定が一発失敗で滞留した事故を受けた設計。詳細は `docs/dependabot-auto-merge.md`）
- 安全の既定値: triage は dry-run が既定（ラベル候補をコメントで提示するだけ。`APPLY_LABELS` を有効化して初めて実際に付ける）、ワークフローの permissions は必要最小限、導入は 1 件ずつ挙動を見てから広げる

## 参加するには

参加歓迎。進め方は `CONTRIBUTING.md` にまとめてある。
最初の一歩には `good first issue` ラベルの Issue が向いている。テンプレートやワークフローの改善、インストーラの機能追加・バグ報告、ドキュメントの修正、自分のリポジトリへの導入事例など、どれも歓迎する。

## ロードマップ

以下は予定ではなく、アイデア段階のもの。

- インストーラの実リポジトリでの初回適用と、その記録
- doctor 式の詳細チェック（導入済みリポジトリの健康診断）
- リリース自動化

## GitHub Action として使う

githubbot は GitHub Action としても提供しています。自分のリポジトリのワークフローに組み込むと、新しい Issue / PR に標準セットのルールでラベルを付けます（キーワード triage、短文 Issue への `needs-info`、PR のファイル別ラベルとサイズラベル）。

```yaml
name: Triage labels
on:
  issues:
    types: [opened]
  pull_request:
    types: [opened]
permissions:
  issues: write
  pull-requests: write
jobs:
  triage:
    runs-on: ubuntu-latest
    steps:
      - uses: Arbeit2025/githubbot@v1
```

- 付けられるのは、対象リポジトリに既に存在するラベルだけです。標準の23件はインストーラで一括作成できます
- `apply: "false"` で dry-run（ラベル計算だけ）もできます
- 詳しい使い方（英語）は [README.en.md](README.en.md) の "GitHub Action" の節を見てください

## ライセンス

MIT License（`LICENSE` を参照）。
