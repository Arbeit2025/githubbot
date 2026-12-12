# githubbot 標準セット・インストーラ

新しいツール用リポジトリに「githubbot 標準セット」を一括で適用するスクリプトです。
projectops のような対話型インストーラの考え方を、自分の標準セット用に作り直したものです。

## 何をするか

`setup_repo.py` は、対象リポジトリに対して次を順に行います。

1. リポジトリを作成してクローン（`--existing` の場合は既存リポジトリをクローン）
2. `templates/` の標準ファイルを配置（`{{REPO_NAME}}` / `{{DESCRIPTION}}` を置換。
   既存ファイルと内容が違う場合は上書きするか聞き、既定では保持）
3. `workflows/` のワークフロー4本を `.github/workflows/` に配置
4. `git commit`（"Apply githubbot standard set"）して push
5. `labels.json` のラベル一式を作成（`gh label create --force` を使うため、同名の既存ラベルの色や説明文が更新されることがあります）
6. About（説明文・トピック・ホームページ）を設定し、自動マージを有効化
7. 読み戻しによる検証チェックリストを表示

About の説明文に絵文字が含まれているとエラーで止まります（説明文に絵文字を入れないルール）。

## 前提

- Python 3
- git
- GitHub CLI (`gh`) がインストールされ、`gh auth login` 済みであること
- **自分の PC で実行すること**。本人の git / gh 認証を使うため、
  GitHub App（コネクタ）では書けない `.github/workflows/` まで push できます

## 使い方

まず計画だけ確認（何も変更しません。`--dry-run` のみなら、git や GitHub CLI のインストール、`gh auth login` は不要です）:

```bash
python setup_repo.py my-new-tool --description "小さなツールの説明" --dry-run
```

新規リポジトリに適用:

```bash
python setup_repo.py my-new-tool --description "小さなツールの説明" --topics python,flask,web-app
```

`--topics` はカンマ区切りでトピックを追加します。省略すると既存のトピックは変更しません。

既存リポジトリに適用:

```bash
python setup_repo.py my-existing-tool --description "説明" --existing
```

Private で作る場合や、公開 URL が既にある場合:

```bash
python setup_repo.py my-tool --description "説明" --private --homepage https://example.onrender.com
```

新規作成時は `--private` を指定しないと公開リポジトリになります。`--existing` では `--private` を指定しても既存リポジトリの公開範囲は変わりません。

必須項目（リポジトリ名・説明文）を省略すると対話的に聞きます。
ただし、`--verify` では説明文は不要で、入力も求められません。
作業フォルダ（`./<repo-name>`）が既にある場合は、そのクローンを再利用します。
適用時には `git add -A` で作業ツリー全体の変更をステージするため、既存のクローンを再利用する場合は、実行前にそのクローン内で `git status --short` を実行し、未コミットの変更や未追跡のファイルがないことを確認してください。

適用済みリポジトリの照合（検証モード）。対象リポジトリは変更しませんが、再利用できるローカルクローンがなければ、一時フォルダ（`--dir` 指定時はそのフォルダの配下）にクローンを作成します。
`--verify` と `--dry-run` を同時に指定すると `--verify` が優先されるため、ローカルクローンがなければクローンを作成します。

`--dir` を指定せずに検証用の一時フォルダが作成された場合、そのフォルダは自動削除されません。不要になったら、表示されたパスのフォルダを削除できます。

```bash
python setup_repo.py my-existing-tool --verify
```

クローンが別の場所にある場合は、そのローカルパスを `--dir` に指定できます。
`--dir` は `--verify` 専用です。適用時は無視され、カレントディレクトリ直下の `./<repo-name>` が作業先になります。
既存のクローンを再利用する場合は `git fetch` や `git pull` を行わず、現在の作業ツリーのファイルを照合します。

```bash
python setup_repo.py my-existing-tool --verify --dir "../my-existing-tool"
```

標準ファイル13件の有無と内容、ワークフロー4本のバイト一致、ラベル一式
（`gh label list` が使える場合のみ）を正本と照合し、カテゴリ別に
OK / 不足 / 相違 / 未確認を表示します。不足や相違があれば終了コード 1、
確認できた範囲で問題なければ 0 です。説明文プレースホルダを含む
ファイル（README.md / app.py）は存在だけを確認します。
ラベルは名前だけを照合し、色や説明文は比較しません。

## しないこと

- Render へのデプロイ（サービス作成は Render 側の操作が必要）
- About のホームページ設定（`--homepage` で URL を渡した場合のみ設定。
  URL がまだ無い場合は後から `gh repo edit --homepage <URL>` で追加）
- 既存ファイルの無断上書き（内容が違う場合は必ず確認）

## 構成

- `setup_repo.py` — 本体（標準ライブラリのみ、Windows / Linux 対応）。適用と検証（`--verify`）
- `sync_canonical.py` — 正本フォルダからインストーラ内コピーへ同期する補助スクリプト
- `templates/` — 標準ファイルの雛形（`app.py` は Flask の最小スケルトン）
- `workflows/` — ワークフロー4本（正本のバイトコピー）
- `labels.json` — ラベル一式（websheep のセットを実地照合したもの）
- `tests/` — インストーラ自体のテスト（`python -m pytest tests/`）

## メンテナンス

`templates/` と `workflows/` の中身は、正本フォルダ
`~/workspace/github/githubbot-std-2026-10-30/` の標準セットが正です。
標準セットを変更したら、`sync_canonical.py` で正本から取り込んでください
（各ファイルのコピー前後の blob SHA と変更の有無を表示します。
`--dry-run` で確認だけも可能）。
同期対象は `workflows/` の4本と、`templates/.github/` の `dependabot.yml`・`labeler.yml` のみです。
正本フォルダに対象の6ファイルがすべてそろっていない場合は、何もコピーせず終了コード 2 を返します。

```bash
python sync_canonical.py ~/workspace/github/githubbot-std-2026-10-30
```

（テストがワークフローのバイト一致と blob を検証します）。
