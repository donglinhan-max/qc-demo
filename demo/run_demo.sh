#!/usr/bin/env bash
# Tier 1 演示驱动:对每道本地门,制造一个坏改动 → 期望 commit 被拦 → 还原。
# 前置:已 git init、已 pre-commit install。请在激活了 .venv 的 shell 里跑。

RED=$'\033[31m'; GRN=$'\033[32m'; DIM=$'\033[2m'; RST=$'\033[0m'

restore() {
  # 还原到干净基线:取消暂存、还原已跟踪文件、删掉新增的未跟踪文件(.venv 已被 gitignore 保护)。
  git reset -q HEAD >/dev/null 2>&1
  git checkout -q -- . >/dev/null 2>&1
  git clean -fdq >/dev/null 2>&1
}

demo_gate() {  # $1=门名称  $2=制造坏改动的命令
  echo "── 演示 $1 ──"
  eval "$2"
  git add -A
  if git commit -q -m "试图提交坏改动($1)" >/dev/null 2>&1; then
    echo "${RED}✗ $1 没拦住(demo 失败)${RST}"
    git reset -q --soft HEAD~1
  else
    echo "${GRN}✓ $1 成功拦截${RST}"
  fi
  restore
  echo
}

echo "========== Tier 1 本地质量门演示 =========="
echo "${DIM}(每道门:制造坏改动 → git commit 期望失败 → 自动还原)${RST}"
echo

demo_gate "R1 编译"   "cp demo/fixtures/bad_syntax.py src/qcdemo/x.py"
demo_gate "R2 Lint"   "cp demo/fixtures/bad_lint.py  src/qcdemo/x.py"
demo_gate "R3 枚举"   "printf '\nstatus = \"both\"\n' >> src/qcdemo/calc.py"
demo_gate "R4 TDD"    "printf '\n# tweak\n' >> src/qcdemo/calc.py"
demo_gate "R11 吞异常" "printf '\ntry:\n    pass\nexcept Exception:\n    pass\n' >> src/qcdemo/calc.py"

echo "── R5/R6/R12 守门(pytest)──"
if pytest -q >/dev/null 2>&1; then
  echo "${GRN}✓ 守门测试基线全绿${RST}"
else
  echo "${RED}✗ 守门测试基线失败${RST}"
fi
echo

echo "── R7 探针(离线 mock 模型)──"
python scripts/probe.py
echo

echo "========== 演示结束,工作区已还原 =========="
git status --short
