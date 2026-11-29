import hashlib
import json
import os
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
# 正本フォルダはメンテナのマシンにだけある。無い環境（CI・他人のクローン）では
# 正本比較テストを skip する。場所は環境変数 GITHUBBOT_CANONICAL_DIR で上書き可。
STD_DIR = Path(os.environ.get(
    "GITHUBBOT_CANONICAL_DIR",
    Path.home() / "workspace" / "github" / "githubbot-std-2026-10-30",
))
requires_canonical = pytest.mark.skipif(
    not STD_DIR.is_dir(),
    reason="canonical std folder not present on this machine",
)

sys.path.insert(0, str(ROOT))

import setup_repo as sr
import sync_canonical as sc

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


@requires_canonical
def test_workflows_byte_identical_to_canonical():
    for name in WORKFLOW_NAMES:
        assert (ROOT / "workflows" / name).read_bytes() \
            == (STD_DIR / name).read_bytes(), name


@requires_canonical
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


# ---------------------------------------------------------- 検証モード
def build_fixture_clone(base, repo="demo-tool", description="デモ用の説明文"):
    """インストーラ適用済み相当のフォルダを tmp に作る。"""
    cfg = sr.Config(repo=repo, description=description)
    root = base / repo
    for src, rel in sr.template_targets():
        dst = root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        text = src.read_text(encoding="utf-8")
        dst.write_bytes(sr.render_text(text, cfg).encode("utf-8"))
    wf_dir = root / ".github" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    for name in sr.WORKFLOW_NAMES:
        (wf_dir / name).write_bytes((ROOT / "workflows" / name).read_bytes())
    return root


def test_verify_complete_clone_is_ok(tmp_path):
    root = build_fixture_clone(tmp_path)
    cfg = sr.Config(repo="demo-tool", description="", verify=True)
    file_results = sr.compare_standard_files(root, "demo-tool")
    statuses = {name: status for name, status, _ in file_results}
    assert all(s in ("ok", "exists-only") for s in statuses.values())
    # 説明文プレースホルダを含む2件は内容未照合になる
    assert statuses["README.md"] == "exists-only"
    assert statuses["app.py"] == "exists-only"
    wf_results = sr.compare_workflows(root)
    assert all(s == "ok" for _n, s, _ in wf_results)
    # ラベルは fixture では gh が引けないため未確認 → 終了コードは 0
    assert sr.run_verify_at(cfg, root) == 0


def test_verify_detects_workflow_change(tmp_path):
    root = build_fixture_clone(tmp_path)
    target = root / ".github" / "workflows" / "stale.yml"
    data = bytearray(target.read_bytes())
    data[0] ^= 0xFF
    target.write_bytes(bytes(data))
    wf_results = dict((n, s) for n, s, _ in sr.compare_workflows(root))
    assert wf_results["stale.yml"] == "differs"
    cfg = sr.Config(repo="demo-tool", description="", verify=True)
    assert sr.run_verify_at(cfg, root) == 1


def test_verify_detects_missing_file(tmp_path):
    root = build_fixture_clone(tmp_path)
    (root / "LICENSE").unlink()
    statuses = {n: s for n, s, _ in sr.compare_standard_files(root, "demo-tool")}
    assert statuses["LICENSE"] == "missing"


def test_compare_labels_pure():
    expected = sr.load_labels()
    actual = [dict(l) for l in expected if l["name"] != "bug"]
    actual.append({"name": "random-label", "color": "000000",
                   "description": ""})
    missing, extra = sr.compare_labels(expected, actual)
    assert missing == ["bug"]
    assert extra == ["random-label"]


def test_summarize_verify_labels_not_checked():
    summary = sr.summarize_verify([], [], None)
    assert summary["labels"]["status"] == "not-checked"
    assert summary["has_problems"] is False


# ---------------------------------------------------------- 正本同期
CANONICAL_CONTENTS = {
    "dependabot-auto-merge.yml": b"# auto-merge v2\n",
    "issue-triage.yml": b"# triage v2\n",
    "pr-labeler.yml": b"# labeler v2\n",
    "stale.yml": b"# stale v2\n",
    "dependabot.yml": b"# dependabot v2\n",
    "labeler.yml": b"# labeler config v2\n",
}


def build_fake_canonical(base, contents=None):
    canon = base / "canonical"
    canon.mkdir(parents=True)
    for name, data in (contents or CANONICAL_CONTENTS).items():
        (canon / name).write_bytes(data)
    return canon


def build_fake_base(base):
    root = base / "installer"
    (root / "workflows").mkdir(parents=True)
    (root / "templates" / ".github").mkdir(parents=True)
    return root


def test_sync_copies_and_reports_sha(tmp_path):
    canon = build_fake_canonical(tmp_path)
    base = build_fake_base(tmp_path)
    results = sc.sync_files(canon, base)
    assert len(results) == 6
    assert all(r["changed"] and r["copied"] for r in results)
    by_name = {r["name"]: r for r in results}
    for name, data in CANONICAL_CONTENTS.items():
        r = by_name[name]
        assert r["before"] is None  # コピー先は空だった
        assert r["after"] == git_blob_sha(canon / name)
        dest = base / r["dest"]
        assert dest.read_bytes() == data
    # 2回目は全て「同じ」になる
    results2 = sc.sync_files(canon, base)
    assert all(not r["changed"] for r in results2)


def test_sync_dry_run_changes_nothing(tmp_path):
    canon = build_fake_canonical(tmp_path)
    base = build_fake_base(tmp_path)
    results = sc.sync_files(canon, base, dry_run=True)
    assert all(r["changed"] and not r["copied"] for r in results)
    assert list((base / "workflows").iterdir()) == []
    assert list((base / "templates" / ".github").iterdir()) == []


def test_sync_missing_canonical_refused(tmp_path):
    contents = dict(CANONICAL_CONTENTS)
    del contents["stale.yml"]
    canon = build_fake_canonical(tmp_path, contents)
    assert sc.missing_canonical_files(canon) == ["stale.yml"]
    assert sc.main([str(canon)]) == 2
