# {{REPO_NAME}} - {{DESCRIPTION}}
# 単一ファイル Flask アプリの雛形。機能はこのファイルに足していく。
from flask import Flask, jsonify, render_template_string

app = Flask(__name__)

CSS = """
* { box-sizing: border-box; }
body {
  margin: 0; padding: 2rem 1rem;
  font-family: "Hiragino Kaku Gothic ProN", "Yu Gothic", sans-serif;
  background: #f7f7f5; color: #222;
}
main { max-width: 720px; margin: 0 auto; }
button { padding: 0.5rem 1.2rem; cursor: pointer; }
"""

SCRIPT = """
function ping() {
  fetch('/healthz')
    .then(function (r) { return r.json(); })
    .then(function (d) {
      document.getElementById('msg').textContent = 'status: ' + d.status;
    });
}
"""

BASE = """<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{REPO_NAME}}</title>
<style>{{ css|safe }}</style>
</head>
<body>
<main>
<h1>{{REPO_NAME}}</h1>
<p>{{DESCRIPTION}}</p>
<p id="msg">準備中</p>
<button onclick="ping()">ping</button>
</main>
<script>{{ script|safe }}</script>
</body>
</html>
"""


@app.route("/healthz")
def healthz():
    return jsonify({"status": "ok"})


@app.route("/")
def index():
    return render_template_string(BASE, css=CSS, script=SCRIPT)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
