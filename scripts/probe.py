#!/usr/bin/env python3
"""R7 验证探针(离线,确定性 mock 模型)。

模拟"改 prompt 前后行为",量化一个违规指标并对比。真实项目里把 fake_model
换成真实 LLM 调用即可。用法:
    python scripts/probe.py           # 打印 改前 X% → 改后 Y% 的对比
    python scripts/probe.py --check   # 达标 exit 0,否则 exit 1(供 CI 当门)
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from qcdemo.prompt import REPLY_TEMPLATE  # noqa: E402

# 改进前的旧 prompt:软指令、没有客观约束(会滑回训练众数)。
OLD_PROMPT = "你是客服助手,尽量把话说清楚一点,友好热情地帮助用户。"

# 代表性中性输入(不暗示答案,避免指标虚高)。
INPUTS = [
    "帮我查一下订单状态",
    "怎么申请退款",
    "你们的营业时间",
    "会员怎么升级",
    "发票能补开吗",
    "快递到哪了",
]

HTTP = re.compile(r"https?://")
THRESHOLD = 0.0  # 新 prompt 的违规率必须 <= 0%


def fake_model(system_prompt: str, user_msg: str) -> str:
    """确定性 mock「模型」:行为随 system_prompt 里的客观约束而变。

    - 含"不编造链接" → 不加链接;否则编造一个链接(违规)。
    - 含"三句话以内" → 简短;否则啰嗦成 5 句(违规)。
    """
    forbids_links = "不编造链接" in system_prompt
    concise = "三句话以内" in system_prompt

    reply = f"关于「{user_msg}」,我来帮你处理。"
    if not concise:
        reply += "请稍等。我这边看一下。我尽快给你答复。还有别的需要吗？"
    if not forbids_links:
        reply += " 详情见 http://example.com/help"
    return reply


def violation_rate(system_prompt: str) -> float:
    """违规输入占比:编造链接 或 超过三句话。"""
    bad = 0
    for msg in INPUTS:
        out = fake_model(system_prompt, msg)
        has_link = bool(HTTP.search(out))
        too_long = out.count("。") > 3
        if has_link or too_long:
            bad += 1
    return bad / len(INPUTS)


def main() -> int:
    before = violation_rate(OLD_PROMPT)
    after = violation_rate(REPLY_TEMPLATE)

    print("R7 探针 · 违规模式出现率(编造链接 / 超三句话)")
    print(f"  改 prompt 前:{before:.0%}")
    print(f"  改 prompt 后:{after:.0%}")
    print(f"  阈值:<= {THRESHOLD:.0%}")

    if "--check" in sys.argv:
        if after <= THRESHOLD:
            print("✓ R7 达标")
            return 0
        print("❌ R7 未达标")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
