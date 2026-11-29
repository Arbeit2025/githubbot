# 導入手順（対象リポジトリ1件あたり）

1. `templates/workflows/` の YAML を対象リポジトリの `.github/workflows/` へコピー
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
