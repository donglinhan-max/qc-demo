#!/usr/bin/env bash
# R3:禁止在该用枚举处使用裸字符串字面(如 status="both")。命中即拦。
set -euo pipefail

PATTERN="\bstatus[[:space:]]*=[[:space:]]*['\"]both['\"]"

# 本地场景:只查暂存区改动(快)。
if git rev-parse --git-dir >/dev/null 2>&1; then
  if git diff --cached -- '*.py' ':!demo/fixtures' 2>/dev/null | grep -nE "$PATTERN"; then
    echo "❌ R3: 用 Scope 枚举,别用 status=\"both\""
    exit 1
  fi
fi

# CI 场景(或 --all):扫全仓 src/。
if [ "${1:-}" = "--all" ] || [ -n "${CI:-}" ]; then
  if grep -rnE --include='*.py' "$PATTERN" src/ 2>/dev/null; then
    echo "❌ R3(CI): 裸字符串残留"
    exit 1
  fi
fi

echo "✓ R3 pass"
