# QC Demo

一个**能跑、每道质量门都能现场演示"拦住坏改动 / 放行好改动"**的最小仓库。

配套文档:
- [quality-control-standard.md](quality-control-standard.md) —— 规则 / 原理(每道门在防什么)。
- [qc-demo-blueprint.md](qc-demo-blueprint.md) —— 建什么 / 构建顺序 / 怎么演示。

## 快速开始

```bash
python3.11 -m venv .venv && source .venv/bin/activate
make setup     # 装 ruff/pytest/pre-commit,并安装 git hooks(含 pre-push)
make check     # 基线自检:全绿代表干净
make demo      # 逐门演示:每道门拦住坏改动后自动还原
```

## 三层防御:每一层做哪些防护

核心理念:**能自动挡的不靠自觉**。同一批检查在多层重复,越往后越挡不住地强制。

| 层 | 位置 | 时机 | 能否绕过 |
|---|---|---|---|
| **A 本地 hook** | 开发机 | commit / push 时 | 能(`--no-verify` 或没装)→ 靠 B/C 兜底 |
| **B CI(Actions)** | 服务端 | 每个 PR | **不能** |
| **C 分支保护** | GitHub 平台 | 合并 / 推送时 | **不能**(含管理员,无 bypass) |

---

### A 层 · 本地 hook —— 秒级反馈,提交/推送前就挡

**A1｜pre-commit(每次 `git commit` 时跑,只查改动文件,快):**

| 门 | 防护 | 实现 |
|---|---|---|
| R1 编译 | 语法/解析错不许进库 | `python -m py_compile` |
| R2 Lint | 风格 + 未用变量/import 清零 | `ruff check` |
| R3 枚举 | 该用枚举处禁裸字符串 `status="both"` | `scripts/gate_magic_string.sh` |
| R11 吞异常 | 禁静默 `except: pass`(AST 精检) | `scripts/gate_except_pass.sh` |
| R4 TDD 伴随 | 改了 `src/` 就必须动 `tests/`(逃生阀 `SKIP_TDD_CHECK=1`) | `scripts/gate_tdd.sh` |

**A2｜pre-push(每次 `git push` 时跑):**

| 门 | 防护 | 实现 |
|---|---|---|
| **运行测试** | **`pytest` 全绿才允许推送**(R4 闭环的另一半:不只要求"有测试",还要求"测试真跑过") | `pytest -q`,`.pre-commit-config.yaml` 里 `stages: [pre-push]` |

> A 层可被 `--no-verify` 跳过 —— 这是**故意保留**的口子,由 B/C 层在服务端兜住。

---

### B 层 · CI(GitHub Actions)—— 服务端权威裁决,每个 PR 必跑

**`qc` workflow**(镜像 A 层全部检查 + 额外的全量/离线检查):

| 门 | 防护 | 实现 |
|---|---|---|
| R1 编译 | 全量编译 `src/` | `python -m compileall -q src` |
| R2 Lint | 全量 lint | `ruff check .` |
| R3 枚举 | 全仓扫裸字符串 | `scripts/gate_magic_string.sh` |
| R11 吞异常 | 全仓扫吞异常 | `scripts/gate_except_pass.sh` |
| **R4 测试伴随(CI 兜底)** | 改了 `src/` 却没动 `tests/` → 拦(对比 PR base 分支) | `scripts/gate_tdd.sh` |
| R5 死链 | 所有 `.md` 的相对链接 target 必须存在 | `scripts/check_dead_links.py` |
| **运行测试** | **`pytest` 全绿**(权威强制;含下方守门/回归测试) | `pytest -q --cov=src` |
| **差异覆盖率** | 本次新增的 `src/` 代码行必须被测试覆盖(≥90%) | `diff-cover`(对比 base) |
| R5 守门 | 枚举完整 / 体量上限 / 反回退不变量 | `tests/test_guards.py` |
| R6 回归 | 除零必抛异常,永不回退 | `tests/test_regression.py` |
| R12 LLM QC | prompt 模板不含样例块 | `tests/test_guards.py` |
| R7 验证 | 离线探针量化改前/改后指标达标 | `scripts/probe.py --check` |

**`ai-review` workflow**:

| 门 | 防护 | 实现 |
|---|---|---|
| R9 AI 审查 | 按固定清单审 PR diff(吞异常/宽捕获/裸字符串/`eval`·`exec`)。有 `ANTHROPIC_API_KEY` 走真实 Claude,否则规则清单 | `scripts/ai_review.py` |
| R4 测试伴随(语义) | 改了 `src/` 却无配套 `tests/` → REQUEST CHANGES | `scripts/ai_review.py` |

---

### C 层 · 分支保护 Ruleset —— 平台层,谁都绕不过

作用在 `main` 分支上,GitHub 平台强制:

| 防护 | 效果 |
|---|---|
| R10 禁直推 | 必须走 PR,`git push origin main` 被拒(`GH013`) |
| 必需检查 | **`qc` + `ai-review` 两个 check 都绿**才能合并 |
| 禁 force-push | 不许 `push --force` 改写 `main` 历史 |
| 禁删除 | 不许删 `main` |
| 无 bypass | 管理员 / token 一律不能绕 |

> 效果:`--no-verify` 能跳过 A 层本地门,但 B 层 CI 照跑、C 层不绿不许合并 —— **绕了也没用**。

---

## 规则 → 机制 → 强制层(速查)

| 规则 | 机制 | 强制层 |
|---|---|---|
| R1 编译 | py_compile / compileall | A1 + B |
| R2 Lint | ruff | A1 + B |
| R3 枚举 | grep 门 | A1 + B |
| R4 TDD | 伴随门(A1 + **B 兜底**)+ 运行测试(A2/B)+ AI 审查兜底 | A1 + A2 + B |
| 覆盖率 | 差异覆盖率:新增 src 行须被测试覆盖 | B |
| R5 守门 | 断言测试 + 死链扫描 | B |
| R6 回归 | 回归测试 | A2 + B |
| R7 验证 | 离线探针 | B |
| R9 审查 | AI Review 门 | B(+ C 设为必需检查) |
| R10 直推 | 禁直推 + 必需 PR | C |
| R11 吞异常 | AST 门 | A1 + B |
| R12 LLM QC | 守门测试 | A2 + B |

## Tier 2 已部署

仓库已上线并逐条验证:分支保护(必需检查 `qc` + `ai-review`)、直推 `main` 被拒、失败 CI 的 PR 合并被禁用、`--no-verify` 绕不过 CI、`eval()` 骗过 `qc` 却被 `ai-review` 拦下。
