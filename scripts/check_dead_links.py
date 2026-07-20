#!/usr/bin/env python3
"""R5 死链扫描:rglob 所有 .md,解析 Markdown 里指向 .md 的相对链接,断言 target 存在。

编造引用/断链是 R11 反 pattern 之一;这里在 CI 里机器守门。
"""

import re
import sys
from pathlib import Path

# 匹配 ](path.md) 或 ](path.md#anchor),排除 http(s):// 外链。
LINK = re.compile(r"\]\(\s*(?!https?://)([^)\s#]+\.md)(?:#[^)]*)?\s*\)")

# 代码块(```fenced```)与行内代码(`code`)里的内容是示例文字,不是真链接,先剥离。
FENCED = re.compile(r"```.*?```", re.DOTALL)
INLINE_CODE = re.compile(r"`[^`]*`")

ROOT = Path(__file__).resolve().parent.parent


def strip_code(text: str) -> str:
    text = FENCED.sub("", text)
    return INLINE_CODE.sub("", text)


def main() -> int:
    broken = []
    for md in ROOT.rglob("*.md"):
        if ".venv" in md.parts or ".git" in md.parts:
            continue
        text = strip_code(md.read_text(encoding="utf-8"))
        for m in LINK.finditer(text):
            target = (md.parent / m.group(1)).resolve()
            if not target.exists():
                broken.append(f"{md.relative_to(ROOT)} -> {m.group(1)} (不存在)")

    if broken:
        print("❌ R5: 检测到 Markdown 死链")
        for b in broken:
            print("   " + b)
        return 1

    print("✓ R5 dead-link pass")
    return 0


if __name__ == "__main__":
    sys.exit(main())
