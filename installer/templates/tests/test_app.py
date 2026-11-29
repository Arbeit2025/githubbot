import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as m


client = m.app.test_client()


def test_healthz():
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"


def test_index():
    r = client.get("/")
    assert r.status_code == 200
    assert "<h1>" in r.get_data(as_text=True)


def test_script_not_escaped():
    # render_template_string で JS が HTML エスケープされると画面が死ぬ（過去の事故）。
    html = client.get("/").get_data(as_text=True)
    assert "&#39;" not in html
    assert "getElementById('msg')" in html
