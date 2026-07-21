"""一点点纯业务逻辑,作为被测对象。"""


def add(a: float, b: float) -> float:
    """两数相加。"""
    return a + b


def divide(a: float, b: float) -> float:
    """两数相除。

    历史 bug:除零曾经静默返回 None,下游拿到 None 继续算导致更隐蔽的错误。
    现在必须抛 ValueError(见 tests/test_regression.py,R6)。
    """
    if b == 0:
        raise ValueError("division by zero")
    return a / b

import os  # 故意:未用 import,CI 的 ruff 会拦
