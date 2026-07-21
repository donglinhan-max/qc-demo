# QC Demo 演示手册(现场剧本)

> 配套阅读:[README.md](README.md)(每道门在哪一层)· [quality-control-standard.md](quality-control-standard.md)(规则/原理)。
> 本文件 = **一步步照着做的现场演示脚本**:每步说明「演示哪道防护 → 敲什么命令 → 预期看到什么 → 防护如何工作」。

演示分两幕:
- **第一幕 Tier 1(本地,离线)**:提交/推送时的本地门 —— 现场看它拦住坏代码。
- **第二幕 Tier 2(真实 GitHub)**:CI + 分支保护 + AI 审查 —— 看服务端如何兜住绕过本地的坏改动。

---

## 第 0 步 · 前置准备(一次性)

```bash
python3.11 -m venv .venv && source .venv/bin/activate
make setup     # 装 ruff/pytest/pre-commit,并安装 git hooks(含 pre-push)
make check     # 基线自检,应全绿 —— 证明"好代码能放行"
```

> **演示意义**:先让观众看到基线是绿的。后面每道门都是"平时放行,坏改动才拦",不是逢改必拦。

---

# 第一幕 · Tier 1 本地门(离线)

> 最快演法:`make demo` 会自动把下面 1.1–1.5 逐门跑一遍(坏改动 → 拦截 → 自动还原)。
> 下面是**逐步手动版**,便于边讲边看每道门的红。每步演完都会还原,保持基线干净。
>
> 统一还原命令(每步结束执行):
> ```bash
> git reset -q HEAD; git checkout -q -- .; git clean -fdq
> ```

## 步骤 1.1 · R1 编译门

| 项 | 内容 |
|---|---|
| **演示防护** | R1:语法错误不许进库(pre-commit 层) |
| **操作** | 制造一个语法错文件并尝试提交 |

```bash
cp demo/fixtures/bad_syntax.py src/qcdemo/x.py
git add -A && git commit -m "试图提交语法错文件"
```

**预期看到**:提交失败,`R1 py-compile ...... Failed`,报缺冒号。
**防护如何工作**:pre-commit 在 commit 前对改动的 `.py` 跑 `py_compile`,解析不通过直接拒绝提交。

---

## 步骤 1.2 · R2 Lint 门

| 项 | 内容 |
|---|---|
| **演示防护** | R2:未用 import / 低级风格错清零(pre-commit 层) |
| **操作** | 提交一个含未用 import 的文件 |

```bash
cp demo/fixtures/bad_lint.py src/qcdemo/x.py
git add -A && git commit -m "试图提交未用 import"
```

**预期看到**:`R2 ruff ...... Failed`,指出 `F401 imported but unused`。
**防护如何工作**:`ruff check` 对改动文件静态检查,命中即拦;`ruff check --fix` 可一键修。

---

## 步骤 1.3 · R3 枚举门(禁裸字符串)

| 项 | 内容 |
|---|---|
| **演示防护** | R3:该用枚举处禁裸字符串 `status="both"`(pre-commit 层) |
| **操作** | 往源码追加一个裸字符串赋值 |

```bash
printf '\nstatus = "both"\n' >> src/qcdemo/calc.py
git add -A && git commit -m "试图写死裸字符串"
```

**预期看到**:`R3 no-magic-string ...... Failed`,提示"用 Scope 枚举,别用 status=\"both\""。
**防护如何工作**:`scripts/gate_magic_string.sh` grep 暂存区 diff,命中被禁字面就退出非零。

---

## 步骤 1.4 · R4 TDD 伴随门

| 项 | 内容 |
|---|---|
| **演示防护** | R4:改了 `src/` 就必须动 `tests/`(pre-commit 层) |
| **操作** | 只改源码,不碰测试 |

```bash
printf '\n# tweak\n' >> src/qcdemo/calc.py
git add -A && git commit -m "只改源码不写测试"
```

**预期看到**:`R4 test-companion ...... Failed`,提示"src 改了但 tests 没动"。
**防护如何工作**:`scripts/gate_tdd.sh` 比对暂存改动里 `src/**.py` 有、`tests/**.py` 无就拦。
**逃生阀**(纯重构/文本改动):`SKIP_TDD_CHECK=1 git commit ...`,并在 message 说明。

---

## 步骤 1.5 · R11 吞异常门

| 项 | 内容 |
|---|---|
| **演示防护** | R11:禁止静默 `except: pass`(pre-commit 层) |
| **操作** | 追加一段吞掉异常的代码 |

```bash
printf '\ntry:\n    pass\nexcept Exception:\n    pass\n' >> src/qcdemo/calc.py
git add -A && git commit -m "试图静默吞异常"
```

**预期看到**:`R11 no-silent-except ...... Failed`,指出行号处 except 静默吞异常。
**防护如何工作**:`scripts/gate_except_pass.sh` 用 **AST** 精检 —— except 体里只有 `pass`/`...` 才判违规,有日志/处理则放行(不误伤)。

---

## 步骤 1.6 · 运行测试门(pre-push)

| 项 | 内容 |
|---|---|
| **演示防护** | 运行测试:`pytest` 全绿才允许推送(A2 pre-push 层,R4 闭环的另一半) |
| **操作** | 故意改坏一处业务逻辑,提交后尝试推送 |

```bash
# 把 divide 的除零保护删掉(制造会让回归测试变红的改动)
# 先写测试再改实现可绕过 R4;这里演示用 --no-verify 跳过 commit 门,直击 pre-push
git commit --no-verify -am "改坏 divide(演示 pre-push 测试门)"
git push origin <你的分支>      # 或推到演示远程
```

**预期看到**:推送前 `R5/R6 pytest ...... Failed`,推送被**中止**。
**防护如何工作**:pre-commit 的 pytest hook 配了 `stages: [pre-push]`,`git push` 时先跑全部测试,红则不推。
**还原**:`git reset --hard HEAD~1`。

---

## 步骤 1.7 · R5 / R6 / R12 守门测试(破坏即变红)

守门测试平时是绿的;**手动破坏一个不变量,它立刻变红** —— 证明它真在守,不是摆设。

**R5 枚举完整**:
```bash
# 临时把 Scope 加一个值,test_scope_enum_is_complete 应变红
# (演示后 git checkout -- src/qcdemo/scope.py 还原)
```

**R6 回归(除零必抛异常)**:
```bash
# 把 divide 里的 raise 改成 return None,跑:
pytest -q tests/test_regression.py     # 预期 FAILED
git checkout -- src/qcdemo/calc.py
```

**R12 prompt 不含样例块**:
```bash
# 往 REPLY_TEMPLATE 里塞一行 "- 示例:你好",跑:
pytest -q tests/test_guards.py::test_prompt_has_no_worked_examples   # 预期 FAILED
git checkout -- src/qcdemo/prompt.py
```

**防护如何工作**:这些约束用断言测试钉死(枚举集合 / prompt 体量与样例 / 除零行为),约束一旦被改回退,CI 的 pytest 立即红,PR 不可合并。

---

## 步骤 1.8 · R7 验证探针(可量化)

| 项 | 内容 |
|---|---|
| **演示防护** | R7:改 prompt/LLM 行为要有量化证据,不许"应该没问题" |
| **操作** | 跑离线探针 |

```bash
python scripts/probe.py            # 打印 改前 X% → 改后 Y%
python scripts/probe.py --check    # 达标 exit 0,否则 1(CI 当门用)
```

**预期看到**:`改 prompt 前:100%` → `改 prompt 后:0%`,`✓ R7 达标`。
**防护如何工作**:内置确定性 mock 模型,对一批中性输入量化"违规模式出现率",对比改动前后。真实项目把 mock 换成真实 LLM 调用即可。

---

# 第二幕 · Tier 2 服务端(真实 GitHub)

> 前提:仓库已推到 GitHub、CI 两个 workflow(`qc` + `ai-review`)已就绪、`main` 上已配分支保护 Ruleset(必需检查 `qc`+`ai-review`、禁直推、无 bypass)。

## 步骤 2.1 · R10 禁直推 main

| 项 | 内容 |
|---|---|
| **演示防护** | R10:不许直接推 `main`,必须走 PR(C 分支保护层) |
| **操作** | 用 `--no-verify` 跳过本地,直接推 main |

```bash
git commit --allow-empty --no-verify -m "试图直推 main"
git push origin main
git reset --hard HEAD~1     # 还原本地
```

**预期看到**:`remote: - Changes must be made through a pull request.`(`GH013`),推送被**服务端**拒绝。
**防护如何工作**:分支保护在平台层强制,`--no-verify` 只能跳过本地 hook,跳不过服务端规则。

---

## 步骤 2.2 · CI 门 + `--no-verify` 绕不过

| 项 | 内容 |
|---|---|
| **演示防护** | CI 权威裁决:失败的 PR 合并被禁用;本地绕门在服务端无效 |
| **操作** | 建分支,`--no-verify` 提交一个 CI 必挂的坏改动(未用 import),开 PR |

```bash
git checkout -b bad-feat
printf '\nimport os  # 未用\n' >> src/qcdemo/calc.py
git commit --no-verify -am "坏改动(--no-verify 绕过本地 5 道门)"
git push origin bad-feat
gh pr create --fill
```

**预期看到**:PR 的 `qc` check = **fail**(ruff 挂在未用 import);`gh pr view` 显示 `mergeStateStatus = BLOCKED`,合并按钮禁用。
**防护如何工作**:`--no-verify` 让本地 5 道门全被跳过,但 CI 在服务端重跑同一套检查,红则分支保护禁止合并。

---

## 步骤 2.3 · R9 AI Review 拦截(最有说服力)

| 项 | 内容 |
|---|---|
| **演示防护** | R9:AI 审查抓住传统静态门放过的问题 |
| **操作** | 提交一个 `eval(user_input)`(能骗过编译/lint,但是代码注入) |

```bash
git checkout -b danger-demo
cat > src/qcdemo/danger.py <<'PY'
def run_user_code(user_input: str):
    return eval(user_input)   # 代码注入
PY
git commit --no-verify -am "引入 eval 注入"
git push origin danger-demo
gh pr create --fill
```

**预期看到**:`qc` = **pass**(编译/lint 查不出 eval),但 `ai-review` = **fail**,日志:
`[dangerous-eval] 使用 eval/exec,存在代码注入风险 :: + return eval(user_input)`;`mergeStateStatus = BLOCKED`。
**防护如何工作**:`scripts/ai_review.py` 按固定清单审 PR diff(只审 `.py`),命中高危 pattern 就 REQUEST CHANGES、check 变红;它作为必需检查,红则不能合并。有 `ANTHROPIC_API_KEY` 时改用真实 Claude 审。

---

## 步骤 2.4 · 放行:好 PR 双绿可合并

| 项 | 内容 |
|---|---|
| **演示防护** | 门不是逢改必拦 —— 干净 PR 两 check 全绿即可合并(人工确认合并 = R10) |
| **操作** | 建分支做一处**规范**改动(改源码同时补测试),开 PR |

```bash
git checkout -b good-feat
# 改 src 并在 tests 补对应测试(满足 R4)
git commit -am "规范改动:带测试"
git push origin good-feat
gh pr create --fill
```

**预期看到**:`qc` = pass、`ai-review` = pass,`mergeStateStatus = CLEAN`;在网页点 **Merge** 可合并。
**防护如何工作**:所有门放行,分支保护允许合并;合并这一步由人工确认(危险/外向操作不自动化)。

---

## 步骤 2.5 · 清理(R10:隔离用完就清)

```bash
gh pr close <坏PR号> --delete-branch
git checkout main && git pull
git branch -D bad-feat danger-demo 2>/dev/null
```

**防护意义**:演示分支/坏 PR 用完即清,避免污染 grep 与历史。

---

# 一页速查:步骤 → 防护 → 层

| 步骤 | 演示防护 | 强制层 | 现象 |
|---|---|---|---|
| 1.1 | R1 编译 | A1 | commit 被拦 |
| 1.2 | R2 Lint | A1 | commit 被拦 |
| 1.3 | R3 枚举 | A1 | commit 被拦 |
| 1.4 | R4 TDD 伴随 | A1 | commit 被拦 |
| 1.5 | R11 吞异常 | A1 | commit 被拦 |
| 1.6 | 运行测试 | A2 | push 被拦 |
| 1.7 | R5/R6/R12 守门 | B | 破坏即变红 |
| 1.8 | R7 验证 | B | 量化前后指标 |
| 2.1 | R10 禁直推 | C | 直推被拒 |
| 2.2 | CI + 绕门无效 | B+C | PR BLOCKED |
| 2.3 | R9 AI 审查 | B(+C) | qc 绿但 ai-review 红 |
| 2.4 | 放行 | 全层 | 双绿 CLEAN 可合并 |
| 2.6 | R4 TDD CI 兜底 | B | 改 src 无 test 的 PR → qc 红 |
| 2.7 | 差异覆盖率 | B | 新增 src 行没被测试覆盖 → qc 红 |
| 2.8 | AI tdd-companion | B | 改 src 无 test → ai-review 红 |

> 补强:一个「改了 `src/` 却不补测试」的坏 PR,会被 `gate_tdd`(伴随)、`diff-cover`(覆盖率)、`ai-review`(语义)**三重拦截**;补上对应测试后三道同时转绿。
