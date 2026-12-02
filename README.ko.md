# githubbot👁️👁️🎥

[![CI](https://github.com/Arbeit2025/githubbot/actions/workflows/ci.yml/badge.svg)](https://github.com/Arbeit2025/githubbot/actions/workflows/ci.yml) [![Release](https://img.shields.io/github/v/release/Arbeit2025/githubbot)](https://github.com/Arbeit2025/githubbot/releases) [![License: MIT](https://img.shields.io/github/license/Arbeit2025/githubbot)](LICENSE)

언어: [日本語](README.md) | [English](README.en.md) | [简体中文](README.zh.md) | 한국어

> 이 문서는 함께 제공되는 번역본입니다. [일본어 README](README.md)가 정본입니다.

githubbot은 자신의 GitHub 리포지토리를 자동으로 정리하기 위한 “표준 세트”와 그 적용 도구입니다.
상주 서버 없이 GitHub Actions 방식으로 Issue 정리, PR 라벨, Dependabot 연동을 수행합니다.
개인의 리포지토리 운영에서 태어난 키트로, 작성자의 리포지토리 100개 이상에서 실제로 사용되고 있습니다.

![인스톨러 데모 (dry-run 실행 계획)](docs/demo.gif)

*인스톨러의 `--dry-run`으로 표시되는 실행 계획 데모. 실제 적용도 이 계획대로 진행됩니다.*

## 표준 세트의 내용

대상 리포지토리에 배치하는 일식입니다.

- Issue triage 워크플로 — 키워드로 라벨 후보를 제시하고, 본문이 짧은 Issue에는 `needs-info`를 붙입니다
- PR labeler — 변경 파일에 따른 라벨과 PR 크기 라벨(size/S~XL)을 붙입니다
- stale 관리 — 60일 + 14일 후 닫음(`pinned` / `security` 라벨은 면제)
- Dependabot 설정 — pip와 GitHub Actions의 업데이트를 추적합니다
- Dependabot PR 자동 병합 — 재시도와 일일 스윕 포함(아래 참조)
- 라벨 23개 세트 — `installer/labels.json`이 정본입니다
- 신규 리포지토리용 표준 파일 — Flask 최소 스켈레톤, README / LICENSE / CONTRIBUTING / SECURITY 템플릿, Issue / PR 템플릿 등

## 빠른 시작

신규 리포지토리에는 인스톨러로 한 번에 적용할 수 있습니다.

전제: Python 3, git, GitHub CLI(`gh`)가 설치되어 있고 `gh auth login`이 완료되어 있을 것.
인스톨러는 자신의 PC에서 실행합니다(본인의 git / gh 인증을 사용하므로 `.github/workflows/`까지 push할 수 있습니다).

```bash
git clone https://github.com/Arbeit2025/githubbot.git
cd githubbot
python installer/setup_repo.py my-new-repo --description "도구 설명" --topics python,flask --dry-run
```

- `my-new-repo`를 만들려는 리포지토리 이름으로 바꾸세요. 위 예시는 계획만 보여 주며, 적용할 때는 `--dry-run`을 빼세요.
- 기존 리포지토리에 적용할 때는 `--existing`
- 선택 가능한 항목과 자세한 동작은 `installer/README.md` 참조

수작업으로 하나씩 도입하는 절차는 `docs/install.md`, 자동 병합의 자세한 내용은 `docs/dependabot-auto-merge.md`에 있습니다.

## 구성

- `bot/` — 라벨 판정의 순수 로직(`label_logic.py`)과 dry-run 전용 CLI(`triage.py`). 네트워크 없음, 실행해도 리포지토리는 변경되지 않음
- `templates/` — 대상 리포지토리로 복사하는 템플릿(`workflows/`, `config/`, `dependabot-auto-merge.yml`)
- `installer/` — 표준 세트를 신규·기존 리포지토리에 한 번에 적용하는 인스톨러(`setup_repo.py`, `templates/`, `workflows/`, `labels.json`). 적용된 리포지토리의 대조(`--verify`)와 정본에서의 동기화(`sync_canonical.py`)도 여기에 있음
- `docs/` — `design.md`(방식 비교와 안전 기본값), `install.md`(도입 절차), `dependabot-auto-merge.md`
- `tests/` — `bot/`의 단위 테스트

## 로컬 검증

```bash
python -m unittest discover -s tests -v
python -m bot.triage --kind issue --title "로그인 오류" --body "재현 절차: 로그인하면 500 오류"
python -m bot.triage --kind pr --title "docs update" --files docs/a.md,.github/workflows/ci.yml --lines 120
python -m pytest installer/tests
```

## 도입 실적·운영

- 표준 세트는 작성자의 공개 리포지토리 100개 이상에 도입되어 있으며, 빠진 리포지토리가 없는지 매주 확인하고 있습니다
- 자동 병합 워크플로의 기본 동작은 PR 이벤트에서 auto-merge를 활성화하는 것입니다. GitHub API의 일시적 오류(502 등)로 활성화에 실패해도 조용히 끝나지 않고 30초 간격으로 최대 3회까지 재시도합니다. 또한 매일 1회 스윕으로 이벤트를 놓친 PR을 다시拾습니다(2026-11-28에 자동 병합 설정이 한 번의 실패로 멈춰 버린 사고를 받은 설계. 자세한 내용은 `docs/dependabot-auto-merge.md`)
- 안전 기본값: triage는 dry-run이 기본(라벨 후보를 코멘트로 제시할 뿐, `APPLY_LABELS`를 활성화해야 실제로 붙임), 워크플로의 permissions는 최소한으로, 도입은 하나씩 동작을 보면서 넓혀 갑니다

## 참여 방법

참여를 환영합니다. 진행 방법은 `CONTRIBUTING.md`에 정리되어 있습니다.
첫걸음으로는 `good first issue` 라벨의 Issue가 적합합니다. 템플릿이나 워크플로의 개선, 인스톨러의 기능 추가·버그 보고, 문서 수정, 자신의 리포지토리에 도입한 사례 등 무엇이든 환영합니다.

## 로드맵

아래는 예정이 아니라 아이디어 단계의 것입니다.

- 인스톨러의 실제 리포지토리 첫 적용과 그 기록
- doctor식 상세 점검(도입된 리포지토리의 건강 진단)
- 릴리스 자동화

## GitHub Action으로 사용하기

githubbot은 GitHub Action으로도 제공됩니다. 자신의 리포지토리 워크플로에組み込으면 새 Issue / PR에 표준 세트 규칙으로 라벨을 붙입니다(키워드 triage, 짧은 Issue에 대한 `needs-info`, PR의 파일별 라벨과 크기 라벨).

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

- 붙일 수 있는 것은 대상 리포지토리에 이미 존재하는 라벨뿐입니다. 표준 23개는 인스톨러로 한 번에 만들 수 있습니다
- `apply: "false"`로 dry-run(라벨 계산만)도 가능합니다
- 자세한 사용법(영어)은 [README.en.md](README.en.md)의 "GitHub Action" 절을 참조하세요

## 라이선스

MIT License(`LICENSE` 참조).
