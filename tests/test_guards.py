"""守门测试(R5 + R12):把易漂移的约束用断言钉死。约束变,测试一起变。"""

from pathlib import Path

from qcdemo import prompt
from qcdemo.scope import Scope

SRC = Path(__file__).resolve().parent.parent / "src" / "qcdemo"

# prompt 模板体量上限(R5:防膨胀)。
PROMPT_MAX_CHARS = 800

# 样例块标记(R12:prompt 里不该出现成品样句)。
EXAMPLE_MARKERS = ["示例:", "示例：", "例如「", "例:", "样例:", "e.g.", "for example"]


def test_scope_enum_is_complete():
    """R5 枚举完整:取值集合必须与预期完全一致,防止悄悄增删。"""
    assert {s.value for s in Scope} == {"private", "group"}


def test_prompt_size_cap():
    """R5 体量上限:prompt 模板不得膨胀超过阈值。"""
    assert len(prompt.REPLY_TEMPLATE) <= PROMPT_MAX_CHARS, (
        f"prompt 模板 {len(prompt.REPLY_TEMPLATE)} 字符,超过上限 {PROMPT_MAX_CHARS}"
    )


def test_prompt_has_no_worked_examples():
    """R12:prompt 只放规则,不含成品样例块(样例会被模型复读固化)。"""
    text = prompt.REPLY_TEMPLATE
    hit = [m for m in EXAMPLE_MARKERS if m in text]
    assert not hit, f"prompt 不应包含样例标记,命中:{hit}"


def test_no_magic_status_both_in_src():
    """反回退(R3/R5):src 里不得残留 status=\"both\" 这类裸字符串。"""
    import re

    pat = re.compile(r"""status\s*=\s*['\"]both['\"]""")
    for py in SRC.rglob("*.py"):
        assert not pat.search(py.read_text(encoding="utf-8")), f"{py} 含被禁裸字符串"
