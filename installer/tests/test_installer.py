import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STD_DIR = Path.home() / "workspace" / "github" / "githubbot-std-2026-10-30"

sys.path.insert(0, str(ROOT))

import setup_repo as sr

EXPECTED_LABEL_COUNT = 23  # websheep の全23件を実地確認済み（2026-11-29、ラベルページ＋get_label照合）
CANONICAL_AUTO_MERGE_BLOB = "8142db2e68e831aa3cedfc072549f1b244fd9772"
WORKFLOW_NAMES = [
    "dependabot-auto-merge.yml",
    "issue-triage.yml",
    "pr-labeler.yml",
    "stale.yml",
]


def git_blob_sha(path):
    data = Path(path).read_bytes()
    header = b"blob " + str(len(data)).encode() + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def test_labels_json():
    labels = json.loads((ROOT / "labels.json").read_text(encoding="utf-8"))
    assert len(labels) == EXPECTED_LABEL_COUNT
    names = [l["name"] for l in labels]
    assert names == sorted(names)
    for l in labels:
        assert re.fullmatch(r"[0-9a-f]{6}", l["color"]), l
        assert set(l.keys()) == {"name", "color", "description"}


def test_auto_merge_blob():
    assert git_blob_sha(ROOT / "workflows" / "dependabot-auto-merge.yml") \
        == CANONICAL_AUTO_MERGE_BLOB


def test_workflows_byte_identical_to_canonical():
    for name in WORKFLOW_NAMES:
        assert (ROOT / "workflows" / name).read_bytes() \
            == (STD_DIR / name).read_bytes(), name


def test_github_configs_byte_identical_to_canonical():
    for name in ("dependabot.yml", "labeler.yml"):
        assert (ROOT / "templates" / ".github" / name).read_bytes() \
            == (STD_DIR / name).read_bytes(), name


def test_render_readme():
    cfg = sr.Config(repo="demo-tool", description="デモ用の説明文")
    text = (ROOT / "templates" / "README.md").read_text(encoding="utf-8")
    out = sr.render_text(text, cfg)
    assert "demo-tool" in out
    assert "デモ用の説明文" in out
    assert "{{" not in out


def test_emoji_check():
    assert sr.contains_emoji("新しいツール 🎉")
    assert sr.contains_emoji("星☆つき")
    assert not sr.contains_emoji("Flask製の小さなツール")
    assert not sr.contains_emoji("A small web tool for notes.")


def test_dry_run_plan_covers_all_steps():
    cfg = sr.Config(repo="demo-tool", description="デモ",
                    topics=["python", "flask"], dry_run=True)
    kinds = [s["kind"] for s in sr.build_plan(cfg)]
    assert kinds == ["prepare-repo", "write-files", "commit-push",
                     "labels", "settings", "verify"]


def test_dry_run_plan_existing_uses_clone():
    cfg = sr.Config(repo="demo-tool", description="デモ",
                    existing=True, dry_run=True)
    plan = sr.build_plan(cfg)
    assert "clone" in plan[0]["lines"][0]
    label_lines = plan[3]["lines"]
    assert len(label_lines) == EXPECTED_LABEL_COUNT
    assert all("gh label create" in ln for ln in label_lines)
