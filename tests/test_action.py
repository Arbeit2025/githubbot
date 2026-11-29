"""Tests for the Marketplace action runner (action/run_action.py).

The runner is configured entirely through environment variables, so each
test sets env, points GITHUB_EVENT_PATH at a fixture payload, and fakes
subprocess.run to observe (or rule out) gh invocations.
"""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"

spec = importlib.util.spec_from_file_location(
    "run_action", ROOT / "action" / "run_action.py"
)
run_action = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_action)

ENV_KEYS = [
    "GITHUB_EVENT_PATH", "GITHUB_EVENT_NAME", "GITHUB_REPOSITORY",
    "GITHUB_OUTPUT", "GITHUBBOT_APPLY", "GITHUBBOT_TOKEN",
    "GITHUBBOT_FILES", "GITHUBBOT_LINES", "GH_TOKEN",
    "INPUT_APPLY", "INPUT_GITHUB-TOKEN",
]


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)


@pytest.fixture
def gh_calls(monkeypatch):
    """Fake subprocess.run: records calls, serves gh api file lists."""
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append((cmd, kwargs))
        if cmd[:2] == ["gh", "api"]:
            return SimpleNamespace(
                returncode=0,
                stdout="docs/guide.md\n.github/workflows/ci.yml\n",
                stderr="",
            )
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(run_action.subprocess, "run", fake_run)
    return calls


def run_main(monkeypatch, tmp_path, fixture, **env):
    out_file = tmp_path / "github_output.txt"
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(FIXTURES / fixture))
    monkeypatch.setenv("GITHUB_REPOSITORY", "octo/example")
    monkeypatch.setenv("GITHUB_OUTPUT", str(out_file))
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    rc = run_action.main()
    output = out_file.read_text(encoding="utf-8") if out_file.exists() else ""
    return rc, output


def labels_from(output: str) -> list[str]:
    for line in output.splitlines():
        if line.startswith("labels="):
            csv = line[len("labels="):]
            return [x for x in csv.split(",") if x]
    return []


# (a) issue with a bug keyword gets the expected label
def test_issue_bug_keyword(monkeypatch, tmp_path, gh_calls):
    rc, output = run_main(monkeypatch, tmp_path, "issue_bug.json",
                          GITHUBBOT_APPLY="false")
    assert rc == 0
    labels = labels_from(output)
    assert "bug" in labels
    assert "needs-info" not in labels  # body is long enough


# (b) very short issue body -> needs-info
def test_issue_short_body_needs_info(monkeypatch, tmp_path, gh_calls):
    rc, output = run_main(monkeypatch, tmp_path, "issue_short.json",
                          GITHUBBOT_APPLY="false")
    assert rc == 0
    assert "needs-info" in labels_from(output)


# (c) PR touching docs + workflows, 120 changed lines
#     -> documentation + ci (the workflow label in the standard set) + size/M
def test_pr_docs_and_workflows(monkeypatch, tmp_path, gh_calls):
    rc, output = run_main(
        monkeypatch, tmp_path, "pr_docs.json",
        GITHUBBOT_APPLY="false",
        GITHUBBOT_FILES="docs/guide.md,.github/workflows/ci.yml",
    )
    assert rc == 0
    labels = labels_from(output)
    assert "documentation" in labels
    assert "ci" in labels
    assert "size/M" in labels  # 90 additions + 30 deletions = 120 lines
    assert "size/S" not in labels


# (c2) without the files override, changed files come from gh api
def test_pr_files_via_gh_api(monkeypatch, tmp_path, gh_calls):
    rc, output = run_main(monkeypatch, tmp_path, "pr_docs.json",
                          GITHUBBOT_APPLY="false", GITHUBBOT_TOKEN="t")
    assert rc == 0
    labels = labels_from(output)
    assert "documentation" in labels
    assert "ci" in labels
    assert len(gh_calls) == 1
    assert gh_calls[0][0][:2] == ["gh", "api"]


# (d) dry-run never invokes gh; apply=true invokes it with the right args
def test_dry_run_never_calls_gh(monkeypatch, tmp_path, gh_calls):
    rc, _ = run_main(monkeypatch, tmp_path, "issue_bug.json",
                     GITHUBBOT_APPLY="false", GITHUBBOT_TOKEN="secret-token")
    assert rc == 0
    assert gh_calls == []


def test_apply_calls_gh_issue_edit(monkeypatch, tmp_path, gh_calls):
    rc, _ = run_main(monkeypatch, tmp_path, "issue_bug.json",
                     GITHUBBOT_APPLY="true", GITHUBBOT_TOKEN="secret-token")
    assert rc == 0
    assert len(gh_calls) == 1
    cmd, kwargs = gh_calls[0]
    assert cmd[:4] == ["gh", "issue", "edit", "1"]
    assert "--add-label" in cmd
    added = cmd[cmd.index("--add-label") + 1]
    assert "bug" in added.split(",")
    assert "-R" in cmd and cmd[cmd.index("-R") + 1] == "octo/example"
    assert kwargs["env"]["GH_TOKEN"] == "secret-token"


# (e) unsupported event exits 0 and produces no labels
def test_unsupported_event(monkeypatch, tmp_path, gh_calls):
    rc, output = run_main(monkeypatch, tmp_path, "ping.json",
                          GITHUBBOT_APPLY="true", GITHUBBOT_TOKEN="t")
    assert rc == 0
    assert "labels=" not in output
    assert gh_calls == []
