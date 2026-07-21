#!/usr/bin/env python3
"""R9 AI 代码审查门(review bot)。

按**固定清单**审查 PR diff 的新增行,发现高风险反 pattern 就 request changes(exit 1),
干净则 approve(exit 0)。作为 GitHub required status check 强制:审查不过 → 合并禁用。

双模式:
- 若设置了 ANTHROPIC_API_KEY,调真实 Claude(haiku)按同一份清单审 diff;
- 否则回退到内置确定性规则清单(离线可跑,和 probe.py 的 mock 模型同理念)。

用法:
    python scripts/ai_review.py --diff-file pr.diff
    git diff origin/main...HEAD | python scripts/ai_review.py
"""

import argparse
import os
import re
import sys

# 固定审查清单(只放规则/方向,不放样例 —— 自洽遵守 R12)。
# 每条:(标记, 匹配新增行的正则, 说明)
CHECKLIST = [
    ("silent-except", re.compile(r"^\+\s*except[^:]*:\s*$"),
     "疑似静默吞异常(except 后无处理)"),
    ("broad-except", re.compile(r"^\+\s*except\s*(Exception)?\s*:"),
     "过宽的异常捕获,应捕获具体异常类型"),
    ("magic-scope", re.compile(r"""^\+.*\bstatus\s*=\s*['"]both['"]"""),
     "该用 Scope 枚举处出现裸字符串 status=\"both\"(R3)"),
    ("dangerous-eval", re.compile(r"^\+.*\b(eval|exec)\s*\("),
     "使用 eval/exec,存在代码注入风险"),
    ("bare-pass-guard", re.compile(r"^\+\s*pass\s*(#.*)?$"),
     "新增裸 pass,确认不是在吞掉错误/占位遗留"),
]

SYSTEM_PROMPT = """\
你是独立代码审查助手。只依据以下固定清单审查给定的 diff,逐条判断新增代码是否命中:
- 静默吞异常(except 后只有 pass / 无日志)
- 过宽的异常捕获(裸 except / except Exception)
- 该用枚举处写死受控字符串字面(参见 R3 门拦截的反例)
- 使用 eval/exec 等高危调用
- 明显的逻辑回退(如出错静默返回 None)
输出严格 JSON:{"verdict":"approve"|"request_changes","issues":["..."]}。
只报清单内的问题,不发散、不臆测。"""


def extract_code_diff(diff: str) -> str:
    """只保留代码文件(.py,排除 demo/fixtures)的 diff 段。

    代码审查器不该审文档/配置里的示例文字(例如 README 里为讲解 R3 而写的
    status 裸字符串示例),否则会把"讲解反例"误判成"引入反例"。
    """
    kept, keep = [], False
    for line in diff.splitlines(keepends=True):
        if line.startswith("+++ "):
            m = re.match(r"\+\+\+ b/(.*)", line.rstrip("\n"))
            path = m.group(1) if m else ""
            keep = path.endswith(".py") and not path.startswith("demo/fixtures/")
        if keep:
            kept.append(line)
    return "".join(kept)


def tdd_companion_issue(raw_diff: str):
    """R4 语义兜底:改了 src/*.py 却没有配套 tests/*.py 改动 → 提示补测试。"""
    files = re.findall(r"^\+\+\+ b/(.*)$", raw_diff, re.M)
    changed_src = any(f.startswith("src/") and f.endswith(".py") for f in files)
    changed_test = any(f.startswith("tests/") and f.endswith(".py") for f in files)
    if changed_src and not changed_test:
        return "[tdd-companion] 改了 src/ 但没有配套 tests/ 改动,请补对应测试(R4)"
    return None


def rule_review(diff: str):
    """确定性清单审查:返回 (verdict, issues)。"""
    issues = []
    for line in diff.splitlines():
        if line.startswith("+++"):
            continue
        for tag, pat, desc in CHECKLIST:
            if pat.search(line):
                issues.append(f"[{tag}] {desc} :: {line.strip()[:80]}")
    # broad-except 会连带命中 silent-except,去重保留信息即可。
    verdict = "request_changes" if issues else "approve"
    return verdict, issues


def llm_review(diff: str):
    """真实 Claude 审查;任何失败都抛出,由调用方决定是否回退。"""
    import json

    import anthropic

    client = anthropic.Anthropic()
    msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"审查这个 diff:\n\n{diff}"}],
    )
    text = msg.content[0].text
    data = json.loads(re.search(r"\{.*\}", text, re.DOTALL).group(0))
    return data.get("verdict", "request_changes"), data.get("issues", [])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--diff-file", help="diff 文件路径;缺省从 stdin 读")
    args = ap.parse_args()

    if args.diff_file:
        raw = open(args.diff_file, encoding="utf-8").read()
    else:
        raw = sys.stdin.read()

    diff = extract_code_diff(raw)
    tdd_issue = tdd_companion_issue(raw)

    if not diff.strip() and not tdd_issue:
        print("✓ AI Review:本次改动不含需审查的代码文件(仅文档/配置),放行")
        return 0

    mode = "规则清单(离线)"
    issues = []
    if diff.strip():
        if os.environ.get("ANTHROPIC_API_KEY"):
            mode = "Claude(haiku)"
            try:
                _, code_issues = llm_review(diff)
            except Exception as e:  # LLM 不可用时回退规则清单,明确报因(不静默)
                print(f"⚠ Claude 审查失败,回退规则清单:{e}", file=sys.stderr)
                mode = "规则清单(回退)"
                _, code_issues = rule_review(diff)
        else:
            _, code_issues = rule_review(diff)
        issues += code_issues
    if tdd_issue:
        issues.append(tdd_issue)

    print(f"R9 AI Review · 模式:{mode}")
    if not issues:
        print("✓ APPROVE:未发现清单内的高风险问题")
        return 0

    print("❌ REQUEST CHANGES:发现以下问题")
    for it in issues:
        print("   " + it)
    return 1


if __name__ == "__main__":
    sys.exit(main())
