# githubbot👁️👁️🎥

[![CI](https://github.com/Arbeit2025/githubbot/actions/workflows/ci.yml/badge.svg)](https://github.com/Arbeit2025/githubbot/actions/workflows/ci.yml) [![Release](https://img.shields.io/github/v/release/Arbeit2025/githubbot)](https://github.com/Arbeit2025/githubbot/releases) [![License: MIT](https://img.shields.io/github/license/Arbeit2025/githubbot)](LICENSE)

> This is a companion translation. The [Japanese README](README.md) is the canonical version.

githubbot is a "standard set" for keeping your own GitHub repositories tidy, plus the tooling to apply it. There is no resident server: everything runs as GitHub Actions for issue triage, PR labeling, and Dependabot integration. The kit grew out of one person's repository operations and is in daily use across 100+ of the author's repositories.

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

```bash
git clone https://github.com/Arbeit2025/githubbot.git
cd githubbot
python installer/setup_repo.py <new-repo> --description "A small tool" --topics python,flask
```

- To see the plan without changing anything, add `--dry-run`
- To apply the set to an existing repository, add `--existing`
- See `installer/README.md` for the available options and details

For a step-by-step manual install, see `docs/install.md`; for the auto-merge design, see `docs/dependabot-auto-merge.md`.

## Repository layout

- `bot/` — pure label-decision logic (`label_logic.py`) and a dry-run-only CLI (`triage.py`); no network access, and running it never changes a repository
- `templates/` — templates copied into target repositories (`workflows/`, `config/`, `dependabot-auto-merge.yml`)
- `installer/` — the installer that applies the standard set to new and existing repositories (`setup_repo.py`, `templates/`, `workflows/`, `labels.json`), including a verify mode (`--verify`) and canonical sync (`sync_canonical.py`)
- `docs/` — `design.md` (approach comparison and safety defaults), `install.md` (install steps), `dependabot-auto-merge.md`
- `tests/` — unit tests for `bot/`

## Contributing

Contributions are welcome — see `CONTRIBUTING.md` for how to take part. Issues labeled `good first issue` are a good place to start. Template and workflow improvements, installer features and bug reports, documentation fixes, and reports of your own rollout are all welcome.

## License

MIT License (see `LICENSE`).
