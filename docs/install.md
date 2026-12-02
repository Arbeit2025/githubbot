# 導入手順（対象リポジトリ1件あたり）

1. `templates/workflows/` の YAML を対象リポジトリの `.github/workflows/` へコピー。`ci-summary.yml` は任意なので、導入する場合だけ下記の手順に従う（手順 4 はその場合のみ）。
   Dependabot の自動マージを使う場合は、[`templates/dependabot-auto-merge.yml`](../templates/dependabot-auto-merge.yml) を使用する。このファイルは `templates/workflows/` の外にある。配置前に [自動マージの前提条件と対象外](./dependabot-auto-merge.md) を確認する。
2. `templates/config/labeler.yml` を `.github/labeler.yml`、`templates/config/dependabot.yml` を `.github/dependabot.yml` へコピー
3. 対象リポジトリに、[`installer/labels.json`](../installer/labels.json) に定義されている標準ラベル 23 件を作成する。説明が空欄のラベルは、説明を設定しない。

   | ラベル名 | 色（16 進数） | 説明 |
   | --- | --- | --- |
   | `accessibility` | `#f143ab` | Barrier affecting people with disabilities |
   | `bug` | `#d73a4a` | Something isn't working |
   | `ci` | `#ededed` | |
   | `dependencies` | `#0366d6` | Pull requests that update a dependency file |
   | `documentation` | `#0075ca` | Improvements or additions to documentation |
   | `duplicate` | `#cfd3d7` | This issue or pull request already exists |
   | `enhancement` | `#a2eeef` | New feature or request |
   | `github_actions` | `#000000` | Pull requests that update GitHub Actions code |
   | `good first issue` | `#7057ff` | Good for newcomers |
   | `help wanted` | `#008672` | Extra attention is needed |
   | `invalid` | `#e4e669` | This doesn't seem right |
   | `needs-info` | `#ededed` | |
   | `performance` | `#ededed` | |
   | `pinned` | `#ededed` | |
   | `python` | `#2b67c6` | Pull requests that update python code |
   | `question` | `#d876e3` | Further information is requested |
   | `security` | `#ededed` | |
   | `size/L` | `#ededed` | |
   | `size/M` | `#ededed` | |
   | `size/S` | `#ededed` | |
   | `size/XL` | `#ededed` | |
   | `tests` | `#ededed` | |
   | `wontfix` | `#ffffff` | This will not be worked on |

4. `ci-summary.yml` の `workflows: ['CI']` を対象リポジトリの実際の CI ワークフロー名に合わせる
5. Issue を1件テストで作り、候補コメントが付くことを確認してから `APPLY_LABELS` を 'true' にする

## 任意: CI 失敗時に PR へコメントする

`ci-summary.yml` は標準セットに含まれず、インストーラでは配置されません。既存の GitHub Actions CI が失敗したときに、関連する PR に実行ログへのリンクを投稿したい場合だけ追加します。

1. [`templates/workflows/ci-summary.yml`](../templates/workflows/ci-summary.yml) を対象リポジトリのデフォルトブランチの `.github/workflows/ci-summary.yml` に配置する。
2. `workflow_run.workflows` の `CI` を、監視する既存ワークフローの `name` に合わせる。YAML ファイル名ではなく、ワークフローの表示名を指定する。
3. テンプレートの `pull-requests: write` を保持する。関連する PR がある場合に、その権限で失敗通知を投稿する。

`workflow_run` がデフォルトブランチを必要とする理由は [GitHub Actions のドキュメント](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_run)を参照。
