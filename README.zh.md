# githubbot👁️👁️🎥

[![CI](https://github.com/Arbeit2025/githubbot/actions/workflows/ci.yml/badge.svg)](https://github.com/Arbeit2025/githubbot/actions/workflows/ci.yml) [![Release](https://img.shields.io/github/v/release/Arbeit2025/githubbot)](https://github.com/Arbeit2025/githubbot/releases) [![License: MIT](https://img.shields.io/github/license/Arbeit2025/githubbot)](LICENSE)

语言：[日本語](README.md) | [English](README.en.md) | 简体中文 | [한국어](README.ko.md)

> 本文档为配套翻译。[日文 README](README.md) 为官方版本。

githubbot 是用于自动整理自己 GitHub 仓库的“标准套件”，以及应用该套件的工具。
它没有常驻服务器，全部以 GitHub Actions 的方式运行，负责 Issue 整理、PR 标签和 Dependabot 集成。
这套工具源于作者个人的仓库运维实践，已在作者的 100 多个仓库中实际使用。

![安装器演示（dry-run 执行计划）](docs/demo.gif)

*安装器 `--dry-run` 显示的执行计划演示。实际应用也按此计划进行。*

## 标准套件包含什么

应用到目标仓库的一整套内容。

- Issue 分类工作流 — 根据关键词提示候选标签，并为正文过短的 Issue 添加 `needs-info`
- PR 标签器 — 根据变更文件添加标签，并添加 PR 规模标签（size/S〜XL）
- stale 管理 — 60 天 + 14 天后关闭（`pinned` / `security` 标签除外）
- Dependabot 配置 — 跟踪 pip 和 GitHub Actions 的更新
- Dependabot PR 自动合并 — 带重试和每日清扫（见下文）
- 23 个标签的套件 — `installer/labels.json` 为官方版本
- 面向新仓库的标准文件 — Flask 最小骨架、README / LICENSE / CONTRIBUTING / SECURITY 模板、Issue / PR 模板等

## 快速开始

新仓库可以用安装器一次性应用。

前提：已安装 Python 3、git、GitHub CLI（`gh`），并已完成 `gh auth login`。
安装器在你自己的 PC 上运行（因为它使用你本人的 git / gh 凭据，所以可以推送 `.github/workflows/`）。

```bash
git clone https://github.com/Arbeit2025/githubbot.git
cd githubbot
python installer/setup_repo.py my-new-repo --description "工具的说明" --topics python,flask --dry-run
```

- 将 `my-new-repo` 换成你要创建的仓库名。示例只预览计划；确认要应用时，去掉 `--dry-run`。
- 应用到现有仓库时用 `--existing`
- 可选项和详细行为请参阅 `installer/README.md`

手动逐个导入的步骤见 `docs/install.md`，自动合并的细节见 `docs/dependabot-auto-merge.md`。

## 结构

- `bot/` — 标签判断的纯逻辑（`label_logic.py`）和仅支持 dry-run 的 CLI（`triage.py`）。无网络访问，运行也不会修改仓库
- `templates/` — 复制到目标仓库的模板（`workflows/`、`config/`、`dependabot-auto-merge.yml`）
- `installer/` — 将标准套件一次性应用到新仓库或现有仓库的安装器（`setup_repo.py`、`templates/`、`workflows/`、`labels.json`）。还包含对已应用仓库的核对（`--verify`）和从官方版本同步（`sync_canonical.py`）
- `docs/` — `design.md`（方式比较与安全默认值）、`install.md`（导入步骤）、`dependabot-auto-merge.md`
- `tests/` — `bot/` 的单元测试

## 本地验证

```bash
python -m unittest discover -s tests -v
python -m bot.triage --kind issue --title "登录时出错" --body "复现步骤: 登录时出现500错误"
python -m bot.triage --kind pr --title "docs update" --files docs/a.md,.github/workflows/ci.yml --lines 120
python -m pytest installer/tests
```

## 使用实绩与运维

- 标准套件已导入作者 100 多个公开仓库，并每周检查是否有遗漏的仓库
- 自动合并工作流的基本行为是：在 PR 事件时启用 auto-merge。即使启用时遇到 GitHub API 临时错误（如 502）也不会静默结束，而是以 30 秒间隔最多重试 3 次。此外每天清扫一次，找回错过事件的 PR（这是吸取了 2026-11-28 自动合并设置一次失败后滞留事故的教训而设计的。详情见 `docs/dependabot-auto-merge.md`）
- 安全默认值：triage 默认为 dry-run（仅在评论中提示候选标签，启用 `APPLY_LABELS` 后才真正添加），工作流的 permissions 保持最小必要，导入时逐个确认行为后再扩大范围

## 参与贡献

欢迎参与。参与方式汇总在 `CONTRIBUTING.md` 中。
第一步推荐从带有 `good first issue` 标签的 Issue 开始。模板和工作流的改进、安装器的功能添加与 bug 报告、文档修正、在自己的仓库中导入的案例等，都非常欢迎。

## 路线图

以下不是承诺的计划，而是想法阶段的内容。

- 安装器在真实仓库中的首次应用及其记录
- doctor 式详细检查（已导入仓库的健康诊断）
- 发布自动化

## 作为 GitHub Action 使用

githubbot 也作为 GitHub Action 提供。将其加入自己仓库的工作流后，它会按照标准套件的规则为新的 Issue / PR 添加标签（关键词分类、为简短 Issue 添加 `needs-info`、PR 的按文件标签和规模标签）。

```yaml
name: Triage labels
on:
  issues:
    types: [opened]
  pull_request:
    types: [opened]
permissions:
  issues: write
  pull-requests: write
jobs:
  triage:
    runs-on: ubuntu-latest
    steps:
      - uses: Arbeit2025/githubbot@v1
```

- 只能添加目标仓库中已存在的标签。标准的 23 个标签可以用安装器一次性创建
- 使用 `apply: "false"` 可以进行 dry-run（仅计算标签）
- 详细用法（英文）请参阅 [README.en.md](README.en.md) 的 "GitHub Action" 一节

## 许可证

MIT License（见 `LICENSE`）。
