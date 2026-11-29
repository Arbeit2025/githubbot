# インストーラ初回適用ウォークスルー（導入事例1号: BeCoco）

`installer/` のインストーラを実リポジトリへ初めて適用した記録です。初めて使う人が同じ手順を再現できるよう、実行したコマンド、所要時間、つまずいた点と対処、適用後の検証結果を残します。

## 実施概要

- 実施日: 2026-11-30
- 対象リポジトリ: Arbeit2025/BeCoco（Private。単一ファイル Flask の Web ツール）
- 実行環境: Windows / Windows PowerShell 5.1 / Python 3 / git / GitHub CLI 2.106.0
- 所要時間: 環境準備（GitHub CLI の導入とログイン）約15分、ドライラン確認 約2分、本実行 約3分

## 手順と実行したコマンド

作業フォルダで githubbot をクローンし、インストーラの場所へ移動します。

```bat
git clone https://github.com/Arbeit2025/githubbot.git
cd githubbot\installer
```

GitHub CLI の導入とログイン（後述の「つまずき1」のため追加で必要になった手順）。

```bat
winget install --id GitHub.cli -e
gh auth login
```

`gh auth login` では GitHub.com / HTTPS / git 認証 Yes / Login with a web browser を選び、ブラウザでデバイスコードを入力して許可します。`gh auth status` で `Logged in as Arbeit2025` を確認しました。

まず計画だけを表示します（何も変更されません）。対象は既存リポジトリなので `--existing` を付けます。

```bat
python setup_repo.py BeCoco --existing --dry-run
```

計画に問題がなければ本実行します。About の説明文は対話で聞かれるので、その場で入力しました（`--description` で渡すこともできます）。

```bat
python setup_repo.py BeCoco --existing
```

## つまずいた点と対処

1. **GitHub CLI（gh）が未インストールだった**
   `gh auth status` が「用語 'gh' は認識されません」というエラーになりました。インストーラはラベル作成と About 設定に gh を使うため、先に `winget install --id GitHub.cli -e` で導入しました。導入後は PowerShell を開き直さないと `gh` が認識されませんでした。
2. **2つのコマンドを同じ行に続けて入力してしまった**
   `cd` と `winget` が連結して実行され、Set-Location のパラメータエラーになりました。コマンドは1行ずつ分けて実行します。
3. **対象リポジトリの選定**
   当初の候補だった AIhealing は README のみの空リポジトリだったため、実ファイルのある BeCoco に変更しました。
4. **既存ファイルの上書き確認が複数回出た**
   app.py / CONTRIBUTING.md / README.md / SECURITY.md など、既存ファイルがテンプレートと異なるものは「上書きしますか？ [y/N]」と1件ずつ聞かれます。すべて N（保持）を選んだため、既存ファイルは変更されませんでした。既定が N なので、Enter だけでも保持されます。

## 適用結果

- コミット `00e309fd`「Apply githubbot standard set」が BeCoco の main へ push されました
- ワークフロー4本を配置、ラベル23件を作成、About の説明文（「BeReal の発想をココア仕様にした、利用者1名専用の Web ツール（単一ファイル Flask）」）を設定しました
- インストーラの検証チェックリスト（読み戻し確認）の結果:
  - [✓] ワークフロー 4本を配置: 4/4 本
  - [✓] ラベルを作成: 23 件（標準セット 23 件）
  - [✓] About の説明文
  - [✓] トピック: 指定なし
  - [X] 自動マージ有効化: `allow_auto_merge=false`（Private リポジトリでは有効化できませんでした）

## 適用直後に起きたこと（自動マージの実地確認）

適用の直後、Dependabot が新規配置されたワークフロー内の `dependabot/fetch-metadata` を v2 から v3 へ上げる PR #1 を作成し、dependabot-auto-merge ワークフローが自動マージしました（マージ実行者は github-actions[bot]、PR 作成から約14秒後にマージコミット `95c0497e` が main に入りました）。リポジトリ設定の読み戻しは `allow_auto_merge=false` のままでしたが、ワークフロー経由の PR 自動マージは動作しました。

このため、BeCoco の `.github/workflows/dependabot-auto-merge.yml` は fetch-metadata の行（v3）だけ正本と異なります。これは不整合ではなく、適用直後の Dependabot 更新によるものです。
