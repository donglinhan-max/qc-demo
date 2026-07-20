# QC Demo 搭建蓝图

> **配对文档**:本文件 + [`quality-control-standard.md`](quality-control-standard.md)。
> - QC 标准 = 规则 / 原理 / 为什么(读它理解每条门在防什么)。
> - 本蓝图 = 建什么、完整文件、构建顺序、**每条规则怎么演示拦截**。
>
> **给新 Claude Code 的指令**:在空目录里,按本蓝图创建全部文件、跑构建步骤、跑演示脚本,直到「§7 验收清单」全绿。目标是一个**能跑、每道质量门都能现场演示"拦住坏改动 / 放行好改动"**的最小仓库。

---

## 0. 角色分工

| 文档 | 回答 |
|---|---|
| quality-control-standard.md | 有哪些规则、好处、强制在 A/B/C 哪层 |
| **本蓝图** | 具体建哪些文件(完整内容)、什么顺序、怎么触发每道门看到红/绿 |

Demo 分两档,**Tier 1 离线全可演,Tier 2 需 GitHub**:
- **Tier 1(本地,无需网络)**:pre-commit 门 + pytest + 探针 —— 全部可离线演示。
- **Tier 2(GitHub,需 `gh auth login`)**:CI + 分支保护 —— 演示"CI 拦合并 / 禁直推 main"。没网也不影响 Tier 1 出效果。

---

## 1. Demo 目标 = 验收标准

建成后,以下每条都能**现场演示一次拦截 + 一次放行**:

| 规则 | 演示什么 | 档 |
|---|---|---|
| R1 编译 | 语法错文件 → pre-commit 拦 | T1 |
| R2 Lint | 未用 import → ruff 拦 | T1 |
| R3 枚举 | `status="both"` → grep 门拦 | T1 |
| R4 TDD | 改 src 不改 test → 拦 | T1 |
| R5 守门 | 违反不变量 → 守门测试红 | T1 |
| R6 回归 | 复现某 bug 的回归测试存在且守门 | T1 |
| R7 验证 | 探针量化指标(离线 mock 模型)| T1 |
| R11 吞异常 | `except: pass` → grep 门拦 | T1 |
| R12 LLM QC | "prompt 不含样例块"守门测试 | T1 |
| R9 审查 | PR 需 approval 才能合并 | T2 |
| R10 直推 | `git push origin main` 被拒 | T2 |
| CI 门 | 失败测试的 PR → 合并按钮禁用 | T2 |

---

## 2. 前置环境

```
python 3.11+ / pip / git / bash
pip install pre-commit ruff pytest
# Tier 2 额外:gh(GitHub CLI)已 `gh auth login`
```

---

## 3. 目标文件树

```
qc-demo/
├── README.md
├── requirements.txt
├── Makefile
├── .pre-commit-config.yaml
├── .github/workflows/ci.yml
├── src/qcdemo/
│   ├── __init__.py
│   ├── scope.py            # 枚举示例（R3 正例）
│   ├── calc.py             # 一点点业务逻辑（被测对象）
│   └── prompt.py           # 一个"prompt 模板"字符串（R12 对象）
├── tests/
│   ├── test_calc.py        # 常规单测
│   ├── test_regression.py  # R6 回归测试
│   └── test_guards.py      # R5/R12 守门测试
├── scripts/
│   ├── gate_magic_string.sh   # R3 grep 门
│   ├── gate_except_pass.sh    # R11 grep 门
│   ├── check_dead_links.py    # R5 死链扫描
│   └── probe.py               # R7 探针（离线 mock 模型）
└── demo/
    ├── run_demo.sh         # 演示驱动：逐门触发坏改动→捕获拦截→还原
    └── fixtures/           # 坏样本（演示用，不进正常构建）
        ├── bad_syntax.py
        ├── bad_lint.py
        └── bad_magic.py
```

---

## 4. QC 关键文件(完整内容,照抄)

> 业务文件(calc.py/scope.py)内容任意,Claude 自行生成最简版即可(见 §4.6 规格)。下面给的是**质量门本体**,要精确。

### 4.1 `.pre-commit-config.yaml`
```yaml
repos:
  - repo: local
    hooks:
      - id: compile
        name: R1 py-compile
        entry: python -m py_compile
        language: system
        files: \.py$
      - id: ruff
        name: R2 ruff
        entry: ruff check
        language: system
        files: \.py$
      - id: magic-string
        name: R3 no-magic-string
        entry: bash scripts/gate_magic_string.sh
        language: system
        pass_filenames: false
      - id: except-pass
        name: R11 no-silent-except
        entry: bash scripts/gate_except_pass.sh
        language: system
        pass_filenames: false
      - id: tdd
        name: R4 test-companion
        entry: bash scripts/gate_tdd.sh
        language: system
        pass_filenames: false
      - id: pytest
        name: R5/R6 pytest
        entry: pytest -q
        language: system
        pass_filenames: false
        stages: [pre-push]
```

### 4.2 `.github/workflows/ci.yml`
```yaml
name: qc
on:
  pull_request:
  push:
    branches: [main]
jobs:
  qc:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.11" }
      - run: pip install -r requirements.txt ruff pytest
      - run: python -m compileall -q src            # R1
      - run: ruff check .                           # R2
      - run: bash scripts/gate_magic_string.sh      # R3
      - run: bash scripts/gate_except_pass.sh       # R11
      - run: python scripts/check_dead_links.py     # R5 死链
      - run: pytest -q                              # R5/R6/R12
      - run: python scripts/probe.py --check        # R7（离线，返回码=达标与否）
```

### 4.3 `scripts/gate_magic_string.sh`（R3）
```bash
#!/usr/bin/env bash
# 禁止在该用枚举处用裸字符串。命中即拦。
set -euo pipefail
if git diff --cached -- '*.py' 2>/dev/null | grep -nE "\bstatus\s*=\s*['\"]both['\"]"; then
  echo "❌ R3: 用 Scope 枚举，别用 status=\"both\""; exit 1
fi
# 非 commit 场景（CI）扫全仓
if [ "${1:-}" = "--all" ] || [ -n "${CI:-}" ]; then
  if grep -rnE "\bstatus\s*=\s*['\"]both['\"]" src/ 2>/dev/null; then
    echo "❌ R3(CI): 裸字符串残留"; exit 1
  fi
fi
echo "✓ R3 pass"
```

### 4.4 `scripts/gate_except_pass.sh`（R11）
```bash
#!/usr/bin/env bash
set -euo pipefail
if grep -rnE "except[^:]*:\s*$" src/ | grep -A1 . 2>/dev/null | grep -qE "pass"; then
  : # 粗检占位
fi
# 精检：except 后紧跟 pass（无日志）
if grep -rnzoE "except[^\n]*:\n\s*pass" src/ 2>/dev/null | grep -q .; then
  echo "❌ R11: 静默吞异常 except: pass，至少 log"; exit 1
fi
echo "✓ R11 pass"
```

### 4.5 `scripts/gate_tdd.sh`（R4）
```bash
#!/usr/bin/env bash
set -euo pipefail
[ -n "${SKIP_TDD_CHECK:-}" ] && { echo "⏭ R4 skipped"; exit 0; }
SRC=$(git diff --cached --name-only --diff-filter=ACM | grep -E '^src/.*\.py$' | grep -v __pycache__ | head -1 || true)
TST=$(git diff --cached --name-only --diff-filter=ACM | grep -E '^tests/.*\.py$' | head -1 || true)
if [ -n "$SRC" ] && [ -z "$TST" ]; then
  echo "❌ R4: src 改了但 tests 没动。先写测试，或 SKIP_TDD_CHECK=1 并在 message 说明"; exit 1
fi
echo "✓ R4 pass"
```

### 4.6 守门测试 `tests/test_guards.py`（R5 + R12）
规格(Claude 写具体断言):
- **R5 体量上限**:断言 `src/qcdemo/prompt.py` 的模板字符串 ≤ N 字符(防膨胀)。
- **R5 枚举完整**:断言 `Scope` 枚举值 == 预期集合。
- **R12 prompt 无样例块**:断言 `prompt.py` 的模板**不含**样例标记(如不出现 `示例:` / `例如「`),证明"只放规则不放样句"。
- **R5 死链**由 `scripts/check_dead_links.py` 单独跑(rglob 所有 `.md`,解析 `](*.md)`,断言 target 存在)。

### 4.7 探针 `scripts/probe.py`（R7,离线）
规格:
- 内置一个**确定性 mock「模型」**(`fake_model(prompt)->str`,规则化产出,不联网),模拟"改 prompt 前后行为"。
- 跑一批代表性输入,量化一个指标(如"违规模式出现率")。
- `--check` 模式:指标达标 exit 0,否则 exit 1(供 CI 当门)。
- 演示要点:打印"改 prompt 前 X% → 后 Y%",体现**可量化验证**。真实项目把 `fake_model` 换成真实 LLM 调用即可。

### 4.8 业务文件规格(Claude 自由生成最简版)
- `scope.py`:`class Scope(str, Enum): PRIVATE="private"; GROUP="group"`。
- `calc.py`:两三个纯函数(如 `add/divide`),`divide` 对除零抛异常(给 R6 回归测试用)。
- `prompt.py`:一个多行字符串常量 `REPLY_TEMPLATE`,内容是"规则式"指令(不含样例),给 R12 守门。
- `test_calc.py`:覆盖 calc 正常路径。
- `test_regression.py`:一条"除零曾经返回 None 是 bug,现在必须抛 ValueError"的回归测试(R6)。

### 4.9 `Makefile`(一键入口)
```makefile
setup: ; pip install -r requirements.txt ruff pytest pre-commit && pre-commit install && pre-commit install --hook-type pre-push
check: ; pre-commit run --all-files && pytest -q && python scripts/probe.py --check
demo:  ; bash demo/run_demo.sh
```

---

## 5. 构建步骤(顺序有依赖)

**Tier 1(本地,必做)**
1. `mkdir qc-demo && cd qc-demo && git init`
2. 按 §3 创建全部文件(§4 关键文件照抄,业务文件按 §4.6/4.8 规格生成),`chmod +x scripts/*.sh demo/run_demo.sh`
3. `make setup`
4. `make check` —— 全绿(基线正常)
5. `make demo` —— 逐门演示拦截(见 §6),看到每道门亮红后自动还原

**Tier 2(GitHub,可选,需 `gh` 已认证)**
6. `gh repo create qc-demo --private --source=. --push`
7. 等第一次 Actions 跑完:`gh run watch`(拿到 check 名 `qc`)
8. 建分支保护 ruleset(引用 check 名 `qc`):
   ```bash
   gh api -X POST repos/{owner}/qc-demo/rulesets -f name=main -f target=branch -f enforcement=active \
     -F conditions='{"ref_name":{"include":["refs/heads/main"]}}' \
     -F rules='[{"type":"pull_request"},
                {"type":"required_status_checks","parameters":{"required_status_checks":[{"context":"qc"}]}},
                {"type":"non_fast_forward"}]'
   ```
9. 演示 Tier 2(见 §6 末三条)

---

## 6. 演示脚本 `demo/run_demo.sh` 要做的事(每门:触发→捕获红→还原)

对每道本地门,脚本应:①暂存一个坏改动 ②`git commit` 期望**失败** ③打印 `✓ 门X 成功拦截` ④`git reset` 还原。示例逻辑:

```bash
demo_gate () {  # $1=名称 $2=制造坏改动的命令
  echo "── 演示 $1 ──"
  eval "$2"; git add -A
  if git commit -m "试图提交坏改动" 2>/dev/null; then
    echo "✗ $1 没拦住（demo 失败）"; git reset --soft HEAD~1
  else
    echo "✓ $1 成功拦截"; fi
  git checkout -- . ; git clean -fdq
}
demo_gate "R1 编译"  "cp demo/fixtures/bad_syntax.py src/qcdemo/x.py"
demo_gate "R2 Lint"  "cp demo/fixtures/bad_lint.py  src/qcdemo/x.py"
demo_gate "R3 枚举"  "echo 's=\"\"; status=\"both\"' >> src/qcdemo/calc.py"
demo_gate "R4 TDD"   "echo '# tweak' >> src/qcdemo/calc.py"
demo_gate "R11 吞异常" "printf '\ntry:\n    pass\nexcept Exception:\n    pass\n' >> src/qcdemo/calc.py"
echo "── R5/R6/R12 守门(pytest)──"; pytest -q && echo "✓ 守门测试基线绿"
echo "── R7 探针 ──"; python scripts/probe.py   # 打印前后指标
```
坏样本 `demo/fixtures/`:`bad_syntax.py`(缺冒号)、`bad_lint.py`(未用 import)。

**Tier 2 演示(命令,人工看结果)**:
- `git push origin main` → 期望 **rejected(protected branch)**
- `git checkout -b feat && printf '\ndef f(): return 1/0  # noqa' && git commit --no-verify -am x && git push -u origin feat && gh pr create -f` → PR 的 CI **红**、合并按钮**禁用**
- 证明:`--no-verify` 跳过了本地,但 CI + Ruleset 仍拦。

---

## 7. 验收清单(全绿才算完成)

**Tier 1**
- [ ] `make setup` 成功,pre-commit 已装
- [ ] `make check` 全绿(基线干净)
- [ ] `make demo` 输出 R1/R2/R3/R4/R11 各「✓ 成功拦截」
- [ ] `pytest -q` 绿,且手动破坏一个守门不变量后**变红**(R5/R12)
- [ ] `test_regression.py` 存在且守 R6 的 bug
- [ ] `python scripts/probe.py` 打印"前 X% → 后 Y%"的可量化对比(R7)

**Tier 2(若做)**
- [ ] `git push origin main` 被拒
- [ ] 失败 CI 的 PR 无法合并
- [ ] `--no-verify` 提交仍被 CI 拦

**产出**:一个仓库 + 一条 `make demo` 命令,能对着任何人现场演示"每道质量门真的挡住坏代码"。

---

## 8. 给新 Claude 的执行提示(可直接粘)

> 读 `quality-control-standard.md`(规则/原理)+ 本蓝图(建什么/怎么演示)。在空目录建 `qc-demo`,按 §3 建文件、§4 照抄关键门、§4.6/4.8 生成业务文件、§5 构建、§6 写演示脚本,跑到 §7 验收全绿。业务代码保持最简,重点是**每道门可演示拦截**。先交付 Tier 1(离线全可演),Tier 2 若 `gh` 已认证再做。遇 gate 脚本在你环境跑不通,以「能拦住坏改动、放行好改动」为准调整实现,别改验收目标。
