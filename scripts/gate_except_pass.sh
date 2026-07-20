#!/usr/bin/env bash
# R11:禁止静默吞异常(except 后只有 pass / ...,没有任何处理或日志)。
# 用 Python AST 精确检测,避免正则漏判/误判;命中即拦。
set -euo pipefail

python3 - <<'PY'
import ast
import sys
from pathlib import Path

violations = []
for py in Path("src").rglob("*.py"):
    try:
        tree = ast.parse(py.read_text(encoding="utf-8"))
    except SyntaxError:
        continue  # 语法错交给 R1 去拦
    for node in ast.walk(tree):
        if not isinstance(node, ast.ExceptHandler):
            continue
        body = node.body
        only_noop = all(
            isinstance(s, ast.Pass)
            or (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant)
                and s.value.value is Ellipsis)
            for s in body
        )
        if only_noop:
            violations.append(f"{py}:{node.lineno}: except 静默吞异常(至少 log 一下)")

if violations:
    print("❌ R11: 检测到静默吞异常 except: pass")
    for v in violations:
        print("   " + v)
    sys.exit(1)

print("✓ R11 pass")
PY
