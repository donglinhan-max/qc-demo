#!/usr/bin/env bash
# R4:测试伴随代码。改了 src/*.py 但没动 tests/*.py → 拦。
# 本地(pre-commit):比对暂存区。CI:比对 PR 的 base 分支(补上 B 层兜底)。
# 逃生阀:纯重构/文本改动可设 SKIP_TDD_CHECK=1(并在 commit message 说明原因)。
set -euo pipefail

if [ -n "${SKIP_TDD_CHECK:-}" ]; then
  echo "⏭ R4 skipped (SKIP_TDD_CHECK=1)"
  exit 0
fi

# 决定"改了什么"的比对范围。
if [ -n "${CI:-}" ]; then
  # CI:与 PR base 分支比对(拿到本次 PR 引入的全部改动)。
  BASE="${GITHUB_BASE_REF:-main}"
  git fetch -q origin "$BASE" 2>/dev/null || true
  CHANGED=$(git diff --name-only "origin/${BASE}...HEAD" 2>/dev/null || true)
else
  # 本地:比对暂存区。
  CHANGED=$(git diff --cached --name-only --diff-filter=ACM 2>/dev/null || true)
fi

SRC=$(echo "$CHANGED" | grep -E '^src/.*\.py$' | grep -v __pycache__ | head -1 || true)
TST=$(echo "$CHANGED" | grep -E '^tests/.*\.py$' | head -1 || true)

if [ -n "$SRC" ] && [ -z "$TST" ]; then
  echo "❌ R4: src/ 改了但 tests/ 没动。先写测试,或 SKIP_TDD_CHECK=1 并在 message 说明"
  exit 1
fi

echo "✓ R4 pass"
