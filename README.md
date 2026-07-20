# QC Demo

一个**能跑、每道质量门都能现场演示"拦住坏改动 / 放行好改动"**的最小仓库。

配套文档:
- [quality-control-standard.md](quality-control-standard.md) —— 规则 / 原理(每道门在防什么)。
- [qc-demo-blueprint.md](qc-demo-blueprint.md) —— 建什么 / 构建顺序 / 怎么演示。

## 快速开始

```bash
python3.11 -m venv .venv && source .venv/bin/activate
make setup     # 装 ruff/pytest/pre-commit,并安装 git hooks
make check     # 基线自检:全绿代表干净
make demo      # 逐门演示:每道门拦住坏改动后自动还原
```

## 三层防御

| 层 | 位置 | 能否被 `--no-verify` 跳过 |
|---|---|---|
| A 本地 pre-commit hook | 开发机 | 能(所以 B 兜底) |
| B GitHub Actions CI | 服务端每 PR 跑 | 不能 |
| C 分支保护 Ruleset | GitHub 平台 | 不能 |

A 与 B 跑**同一套检查**:本地跳过了,CI 仍拦。

## 质量门一览

| 规则 | 机制 | 文件 |
|---|---|---|
| R1 编译 | `py_compile` / `compileall` | pre-commit + CI |
| R2 Lint | `ruff check` | pre-commit + CI |
| R3 枚举 | grep 拦裸字符串 `status="both"` | `scripts/gate_magic_string.sh` |
| R4 TDD | 改 src 不改 test 则拦 | `scripts/gate_tdd.sh` |
| R5 守门 | 不变量断言 + 死链扫描 | `tests/test_guards.py` / `scripts/check_dead_links.py` |
| R6 回归 | 除零必须抛异常 | `tests/test_regression.py` |
| R7 验证 | 离线探针量化改前/改后指标 | `scripts/probe.py` |
| R11 吞异常 | AST 检测 `except: pass` | `scripts/gate_except_pass.sh` |
| R12 LLM QC | prompt 不含样例块 | `tests/test_guards.py` |
| R9/R10/CI | PR 审查 / 禁直推 main / CI 必绿 | GitHub Ruleset(Tier 2） |

## Tier 2(GitHub)

推到 GitHub 后,CI 会在每个 PR 上跑同一套检查,分支保护 Ruleset 强制:直推 `main` 被拒、CI 不绿不许合并、`--no-verify` 也绕不过。
