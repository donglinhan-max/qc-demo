#!/usr/bin/env bash
# R4:测试伴随代码。src/ 有改动但 tests/ 没有 → 拦。
# 逃生阀:纯重构/文本改动可设 SKIP_TDD_CHECK=1(并在 commit message 说明原因)。
set -euo pipefail

if [ -n "${SKIP_TDD_CHECK:-}" ]; then
  echo "⏭ R4 skipped (SKIP_TDD_CHECK=1)"
  exit 0
fi

SRC=$(git diff --cached --name-only --diff-filter=ACM | grep -E '^src/.*\.py$' | grep -v __pycache__ | head -1 || true)
TST=$(git diff --cached --name-only --diff-filter=ACM | grep -E '^tests/.*\.py$' | head -1 || true)

if [ -n "$SRC" ] && [ -z "$TST" ]; then
  echo "❌ R4: src/ 改了但 tests/ 没动。先写测试,或 SKIP_TDD_CHECK=1 并在 message 说明"
  exit 1
fi

echo "✓ R4 pass"
