# Dependabot PR auto-merge

`templates/dependabot-auto-merge.yml` is a template for a GitHub Actions workflow that
auto-merges pull requests created by Dependabot. Place it in the target repository's `.github/workflows/`.

## Scope

- Every **non-draft** PR authored by `dependabot[bot]` (including major updates).
  Same rule as the morning unmerged-PR check.
- Draft PRs are left untouched (they come into scope once they are marked Ready for review).
- PRs authored by anyone other than Dependabot are never touched.

## Out of scope (never install it here)

Do not place this workflow in the following Studylog repositories:

- `studylog`
- `studylog-dev-private`
- `Studylog_dev_close`
- `studylogcorporatesite`
- `studylog_private_app`

## Prerequisites

1. Dependabot update PRs are being created in the target repository
   (i.e. `.github/dependabot.yml` is configured).
2. **"Allow auto-merge"** must be enabled in the target repository under
   **Settings > General > Pull Requests**.
   If it is off, `gh pr merge --auto` fails and the workflow errors out.
3. If branch protection defines required status checks, the PR is auto-merged
   once those checks pass (it stays in a waiting state until the checks finish).

## Installation steps

1. Enable "Allow auto-merge" under the target repository's **Settings > General > Pull Requests**.
2. Place the contents of `templates/dependabot-auto-merge.yml` in the target repository as
   `.github/workflows/dependabot-auto-merge.yml`.
   - The GitHub App (Muse connector) cannot write to `.github/workflows/`, so the file must be placed
     **through GitHub's web editor**.
3. When the next Dependabot PR is created, confirm that the workflow enables auto-merge
   and that the PR is merged as soon as all conditions are met.

## Behavior

- Runs on `pull_request` events (opened / reopened / synchronize / ready_for_review).
- The job's `if` condition restricts execution to PRs authored by `dependabot[bot]` that are not drafts.
- After confirming with `dependabot/fetch-metadata` that the PR is a Dependabot PR, it enables
  auto-merge with `gh pr merge --auto --merge` (`GH_TOKEN` = the workflow's `GITHUB_TOKEN`).
  The actual merge is performed by GitHub.
- **Retry (added 2026-11-28)**: enabling auto-merge no longer fails silently on transient API
  errors (e.g. 502 Bad Gateway); it is retried up to 3 times at 30-second intervals.
  Added in response to an incident on 2026-11-25 in which plotbox #5 failed once with a 502
  and sat unmerged for 3 days.
- **Daily sweep (added 2026-11-28)**: a `sweep` job, triggered by `schedule`
  (daily at 04:23 UTC = 13:23 JST) and `workflow_dispatch` (manual runs), picks up the open
  Dependabot PRs in that repository that are non-draft and do not yet have auto-merge enabled,
  and re-enables auto-merge on them. It self-heals missed `pull_request` triggers and PRs that
  were opened before the workflow was placed (this happened across 9 new repositories on 2026-11-26).

## Notes

- PRs whose `pull_request` trigger was missed are picked up again by the daily sweep with at most
  about a one-day delay. If you are in a hurry, run this workflow manually (workflow_dispatch)
  from the Actions tab.
- PRs with merge conflicts are not auto-merged and remain as they are (manual handling is required).
  The sweep only goes as far as enabling auto-merge; it does not resolve the conflicts themselves.
- To stop it, delete `.github/workflows/dependabot-auto-merge.yml` from the target repository
  or disable the workflow from the Actions tab.
