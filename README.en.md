# githubbot👁️👁️🎥

[![CI](https://github.com/Arbeit2025/githubbot/actions/workflows/ci.yml/badge.svg)](https://github.com/Arbeit2025/githubbot/actions/workflows/ci.yml) [![Release](https://img.shields.io/github/v/release/Arbeit2025/githubbot)](https://github.com/Arbeit2025/githubbot/releases) [![License: MIT](https://img.shields.io/github/license/Arbeit2025/githubbot)](LICENSE)

Languages: [日本語](README.md) | English | [简体中文](README.zh.md) | [한국어](README.ko.md)

> This is a companion translation. The [Japanese README](README.md) is the canonical version.

githubbot is a "standard set" for keeping your own GitHub repositories tidy, plus the tooling to apply it. There is no resident server: everything runs as GitHub Actions for issue triage, PR labeling, and Dependabot integration. The kit grew out of one person's repository operations and is in daily use across 100+ of the author's repositories.

![Installer demo (the dry-run execution plan)](docs/demo.gif)

*A demo of the execution plan shown by the installer's `--dry-run`. A real run follows the same plan.*

## What's in the standard set

The bundle applied to a target repository:

- Issue triage workflow — suggests labels from keywords and adds `needs-info` to issues with very short bodies
- PR labeler — labels based on changed files, plus PR size labels (size/S–XL)
- Stale management — closes after 60 + 14 days (`pinned` / `security` labels are exempt)
- Dependabot configuration — tracks pip and GitHub Actions updates
- Dependabot PR auto-merge — with retries and a daily sweep (see `docs/dependabot-auto-merge.md`)
- A set of 23 labels — `installer/labels.json` is the canonical list
- Standard starter files for new repositories — a minimal Flask skeleton, README / LICENSE / CONTRIBUTING / SECURITY templates, issue and PR templates, and more

## Quick start

The installer applies the whole set to a new repository in one go.

Prerequisites: Python 3, git, and the GitHub CLI (`gh`) installed and authenticated (`gh auth login`). Run the installer on your own machine — it uses your own git / gh credentials, so it can push `.github/workflows/` files too.
If you already have a local copy of this repository, the `--dry-run` preview itself needs neither git nor `gh` and does not require signing in.

```bash
git clone https://github.com/Arbeit2025/githubbot.git
cd githubbot
python installer/setup_repo.py my-new-repo --description "A small tool" --topics python,flask --dry-run
```

- Replace `my-new-repo` with your repository name. The example only previews the plan; remove `--dry-run` when you are ready to apply it.
- To apply the set to an existing repository, add `--existing`
- See `installer/README.md` for the available options and details

For a step-by-step manual install, see `docs/install.md`; for the auto-merge design, see the [English Dependabot auto-merge guide](docs/dependabot-auto-merge.en.md).

## Repository layout

- `bot/` — pure label-decision logic (`label_logic.py`) and a dry-run-only CLI (`triage.py`); no network access, and running it never changes a repository
- `templates/` — templates copied into target repositories (`workflows/`, `config/`, `dependabot-auto-merge.yml`)
- `installer/` — the installer that applies the standard set to new and existing repositories (`setup_repo.py`, `templates/`, `workflows/`, `labels.json`), including a verify mode (`--verify`) and canonical sync (`sync_canonical.py`)
- `docs/` — `design.md` (approach comparison and safety defaults), `install.md` (install steps), `dependabot-auto-merge.md`
- `tests/` — unit tests for `bot/`

## Contributing

Contributions are welcome — see `CONTRIBUTING.md` for how to take part. Issues labeled `good first issue` are a good place to start. Template and workflow improvements, installer features and bug reports, documentation fixes, and reports of your own rollout are all welcome.

## GitHub Action: githubbot triage labels

`githubbot` also ships as a GitHub Action. Add it to a workflow in your own
repository and it labels new issues and pull requests with the githubbot
standard rules — the same rules the `bot/` package computes and the installer
rolls out:

- **Keyword triage** for issues (and PR titles): `bug`, `enhancement`,
  `documentation`, `question`, `security`, `performance`
- **`needs-info`** for issues whose body is too short to act on
- **File-based labels** for PRs: `documentation`, `tests`, `ci`, `dependencies`
- **PR size labels**: `size/S` (≤50 lines), `size/M` (≤200), `size/L` (≤500),
  `size/XL` (>500)

> **Labels must already exist in your repository.** Applying a label that
> does not exist fails. The githubbot installer creates the full standard set
> of 23 labels (see `installer/labels.json`); if you use the Action on its
> own, create the labels you want first.

### Usage

```yaml
name: githubbot triage
on:
  issues:
    types: [opened, edited, reopened]
  pull_request:
    types: [opened, edited, reopened, synchronize]

permissions:
  issues: write
  pull-requests: write

jobs:
  triage:
    runs-on: ubuntu-latest
    steps:
      - uses: Arbeit2025/githubbot@v1
```

### Inputs

| Input | Required | Default | Description |
|---|---|---|---|
| `apply` | No | `"true"` | Apply the computed labels. Set to `"false"` for a dry-run that only computes and outputs the labels. |
| `github-token` | No | `${{ github.token }}` | Token used to read PR changed files and to apply labels. |

### Outputs

| Output | Description |
|---|---|
| `labels` | Comma-separated labels computed for the event (also set in dry-run mode). |

### Dry-run mode

Set `apply: "false"` to see what the Action *would* label without changing
anything. The computed labels are printed in the workflow log and exposed via
the `labels` output, so you can gate on them or just review them before
turning `apply` on:

```yaml
      - uses: Arbeit2025/githubbot@v1
        with:
          apply: "false"
```

### Notes

- The Action is the opt-in write path of githubbot: the `bot/` package itself
  never writes to GitHub — it only computes labels. Label application happens
  here, through the `gh` CLI, using the token your workflow provides.
- Label semantics (names, colors, and the full 23-label standard set) are
  defined in [`installer/labels.json`](installer/labels.json).
- Requires Python 3.12 (set up automatically) and the `gh` CLI (preinstalled
  on GitHub-hosted runners).

## License

MIT License (see `LICENSE`).
