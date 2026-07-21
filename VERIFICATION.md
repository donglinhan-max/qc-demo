# QC Demo 验收报告

> 本报告记录一次照 [DEMO.md](DEMO.md) 手册**逐步实操**的验证结果。
> 日期:2026-07-21 · 仓库:`donglinhan-max/qc-demo` · 分支保护必需检查:`qc` + `ai-review`。
> 结论:**每一道防护均实测生效、符合预期。**

---

## 第一幕 · Tier 1 本地门(离线)

| 步骤 | 防护 | 操作 | 实际结果 | 判定 |
|---|---|---|---|---|
| 1.1 | R1 编译 | 提交语法错文件 | `R1 py-compile Failed`,commit 被拦 | ✅ |
| 1.2 | R2 Lint | 提交未用 import | `R2 ruff Failed`(F401),commit 被拦 | ✅ |
| 1.3 | R3 枚举 | 追加 `status="both"` | `R3 no-magic-string Failed`,commit 被拦 | ✅ |
| 1.4 | R4 TDD 伴随 | 只改 src 不改 test | `R4 test-companion Failed`,commit 被拦 | ✅ |
| 1.5 | R11 吞异常 | 追加 `except: pass` | `R11 no-silent-except Failed`,commit 被拦 | ✅ |
| 1.6 | 运行测试(pre-push) | 改坏 divide 后 push | `R5/R6 pytest Failed`(DID NOT RAISE),push 中止,远端无该分支 | ✅ |
| 1.7 | R5/R6/R12 守门 | 逐个破坏不变量 | 三个断言测试各自变红;还原后基线 `9 passed` | ✅ |
| 1.8 | R7 验证探针 | 跑 probe | `改前 100% → 改后 0%`,`--check` 退出码 0 | ✅ |

**基线核对**:破坏前 `make check` 全绿 —— 证明门"平时放行,坏改动才拦",非逢改必拦。

---

## 第二幕 · Tier 2 真实 GitHub

| 步骤 | 防护 | 操作 | 实际结果 | 判定 |
|---|---|---|---|---|
| 2.1 | R10 禁直推 | `--no-verify` 直推 main | `GH013: Changes must be made through a pull request. 2 of 2 required status checks are expected.` 被拒 | ✅ |
| 2.2 | CI 门 | 坏 PR(未用 import) | `qc=failure` · `ai-review=success` · 合并 `BLOCKED` | ✅ |
| 2.3 | R9 AI 审查 | 坏 PR(`eval` 注入) | `qc=success`(骗过编译/lint)· `ai-review=failure`(抓到 `dangerous-eval`)· 合并 `BLOCKED` | ✅ |
| 2.4 | 放行 | 干净 PR | 本会话 PR #2/#4/#5 均 `qc`+`ai-review` 双绿 `CLEAN` 并成功合并上线 | ✅ |
| 2.5 | 清理 | 关坏 PR/删分支 | 坏 PR 全关、分支全删、工作区 `CLEAN`、远端仅 `main` | ✅ |

**关键对比(2.2 vs 2.3)**:未用 import 被 `qc` 拦、`ai-review` 放行;`eval` 注入骗过 `qc`、被 `ai-review` 拦。两道门覆盖面不同,互补兜底。

---

## 验证过程中发现并修正的问题

> 记录这些,是因为"能发现问题"恰恰证明验证是真的(R7 验证胜于猜测、R8 系统化调试不猜)。

1. **终端颜色转义污染** 导致部分命令未真正执行,输出出现幻觉 PR 号。
   处理:不采信被污染的终端输出,一律用 `gh --json` API 核对真实状态(开放 PR、分支、check 结论),发现幻觉后重置终端、重做,直到真实状态一致。
2. **坏 PR 的 `qc` 一度误红**:根因是演示文件 `danger.py` 的一行中文注释触发行长检查,而非 `eval` 本身。
   处理:未凭直觉归因,查明根因后去掉长注释,得到干净的 `qc 绿 / ai-review 红` 对比。

---

## 总结

DEMO.md 手册的 **13 项防护点全部实测通过**。仓库当前处于干净受保护状态:`main` 双门强制(`qc` + `ai-review`)、禁直推、无 bypass、无遗留坏分支/PR。
