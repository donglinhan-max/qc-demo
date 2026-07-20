"""受控取值用枚举表达(R3 的正面示例)。

该用枚举的地方就不该出现裸字符串字面(参见 R3 门拦截的反例)。
"""

from enum import Enum


class Scope(str, Enum):
    """消息可见范围。取值集合被 tests/test_guards.py 钉死(R5)。"""

    PRIVATE = "private"
    GROUP = "group"


def normalize(scope: Scope) -> str:
    """把 Scope 规范化为其字符串值;非法取值在最早的位置暴露(R6)。"""
    if scope not in Scope:
        raise ValueError(f"bad scope {scope!r}")
    return scope.value
